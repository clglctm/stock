"""
AI智能选股服务
==============

核心功能：
1. 从magic_sort表获取所有股票代码
2. 从stock_kline_data表获取股票基础数据并计算技术指标（MACD、RSI、KDJ、BOLL）
3. 将股票数据整理成表格格式并替换到提示词模板的【第二部分】
4. 调用AI大模型进行智能选股分析
5. 将AI推荐内容存储到ai_stocks表
6. 提供读取最新AI推荐内容的接口

作者: 股票分析大师团队
版本: v2.1
创建时间: 2025-01-15
更新时间: 2025-10-27
"""

import logging
import asyncio
import time
import psutil
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, desc
import pandas as pd
import numpy as np

# from app.ai.prompts.hot_stocks_template import get_hot_stocks_template, replace_template_section
from app.models.stock import StockKlineData
from app.models.ai_stocks import AIStocks
from app.services.technical_service import TechnicalIndicatorService
from app.ai.unified_ai_service import unified_ai_service

logger = logging.getLogger(__name__)

class AIStockSelectionService:
    """AI智能选股服务"""
    
    def __init__(self):
        self.technical_service = TechnicalIndicatorService()
        self.unified_ai_service = unified_ai_service
        logger.info("AI智能选股服务初始化完成")
    
    async def get_all_stocks_data(self, db: Session) -> List[Dict[str, Any]]:
        """从magic_sort表获取所有股票数据并计算技术指标（支持并发和进度追踪）"""
        try:
            logger.info("开始从magic_sort表获取所有股票数据")
            
            # 从magic_sort表获取所有股票代码
            stock_codes_query = text("""
                SELECT stock_code
                FROM magic_sort 
                ORDER BY sequence_number ASC
            """)
            result = db.execute(stock_codes_query)
            stock_codes = [row[0] for row in result.fetchall()]
            
            if not stock_codes:
                logger.warning("magic_sort表中没有找到任何股票数据")
                return []
            
            logger.info(f"找到 {len(stock_codes)} 只股票，开始计算技术指标")
            
            # 使用并发处理提升性能
            max_concurrent = 8  # 并发数，可根据实际情况调整
            semaphore = asyncio.Semaphore(max_concurrent)
            
            async def process_with_semaphore(stock_code: str):
                """带信号量控制的处理函数"""
                async with semaphore:
                    try:
                        stock_data = await self._get_stock_with_indicators(db, stock_code)
                        return stock_data
                    except Exception as e:
                        logger.warning(f"获取股票 {stock_code} 数据失败: {e}")
                        return None
            
            # 并发处理所有股票
            tasks = [process_with_semaphore(stock_code) for stock_code in stock_codes]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 过滤有效结果
            stocks_data = []
            for result in results:
                if isinstance(result, Exception):
                    logger.warning(f"处理股票失败: {result}")
                    continue
                if result is not None:
                    stocks_data.append(result)
            
            logger.info(f"成功获取 {len(stocks_data)} 只股票的技术指标数据（并发处理完成）")
            return stocks_data
            
        except Exception as e:
            logger.error(f"获取股票数据失败: {e}")
            return []
    
    async def get_all_stocks_data_with_progress(
        self, 
        db: Session, 
        ai_record, 
        update_callback=None,
        industry_filter: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """从magic_sort表获取所有股票数据并计算技术指标（带进度追踪）"""
        try:
            logger.info("开始从magic_sort表获取所有股票数据（带进度追踪）")
            
            # 从magic_sort表获取股票代码（忽略筛选条件，统一使用magic_sort表）
            stock_codes_query = text("""
                SELECT stock_code
                FROM magic_sort 
                ORDER BY sequence_number ASC
            """)
            result = db.execute(stock_codes_query)
            stock_codes = [row[0] for row in result.fetchall()]
            
            # 如果指定了limit，只取前N个
            if limit and len(stock_codes) > limit:
                stock_codes = stock_codes[:limit]
            
            if not stock_codes:
                logger.warning("magic_sort表中没有找到任何股票数据")
                return []
            
            total_stocks = len(stock_codes)
            logger.info(f"找到 {total_stocks} 只股票，开始计算技术指标")
            
            # 初始化进度
            ai_record.total_stocks = total_stocks
            ai_record.processed_stocks = 0
            ai_record.progress_percentage = 0
            db.commit()
            
            # 使用并发处理提升性能
            max_concurrent = 8  # 并发数
            semaphore = asyncio.Semaphore(max_concurrent)
            processed_count = [0]  # 使用列表来在闭包中修改计数
            
            async def process_with_progress(stock_code: str):
                """带进度更新的处理函数"""
                async with semaphore:
                    try:
                        stock_data = await self._get_stock_with_indicators(db, stock_code)
                        processed_count[0] += 1
                        
                        # 每处理50只股票更新一次进度
                        if processed_count[0] % 50 == 0 or processed_count[0] == total_stocks:
                            progress = int((processed_count[0] / total_stocks) * 100)
                            ai_record.processed_stocks = processed_count[0]
                            ai_record.progress_percentage = progress
                            db.commit()
                            logger.info(f"进度: {progress}% ({processed_count[0]}/{total_stocks})")
                        
                        return stock_data
                    except Exception as e:
                        logger.warning(f"获取股票 {stock_code} 数据失败: {e}")
                        processed_count[0] += 1
                        return None
            
            # 并发处理所有股票
            tasks = [process_with_progress(stock_code) for stock_code in stock_codes]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 过滤有效结果
            stocks_data = []
            for result in results:
                if isinstance(result, Exception):
                    logger.warning(f"处理股票失败: {result}")
                    continue
                if result is not None:
                    stocks_data.append(result)
            
            # 最终进度更新
            ai_record.processed_stocks = total_stocks
            ai_record.progress_percentage = 100
            db.commit()
            
            logger.info(f"成功获取 {len(stocks_data)} 只股票的技术指标数据（并发处理完成）")
            return stocks_data
            
        except Exception as e:
            logger.error(f"获取股票数据失败: {e}")
            return []
    
    async def get_stock_codes_with_filters(
        self, 
        db: Session,
        industry_filter: Optional[List[str]] = None,
        min_cap: Optional[float] = None,
        max_cap: Optional[float] = None,
        limit: Optional[int] = None
    ) -> List[str]:
        """根据筛选条件获取股票代码列表"""
        try:
            query = text("""
                SELECT DISTINCT s.code as stock_code
                FROM stocks s
                WHERE 1=1
            """)
            
            params = {}
            
            # 行业筛选
            if industry_filter:
                industry_placeholders = ', '.join([f':industry_{i}' for i in range(len(industry_filter))])
                query = text(f"""
                    SELECT DISTINCT s.code as stock_code
                    FROM stocks s
                    WHERE s.industry IN ({industry_placeholders})
                """)
                for i, industry in enumerate(industry_filter):
                    params[f'industry_{i}'] = industry
            
            # 市值筛选（需要从其他表获取市值数据，这里简化处理）
            # 在实际应用中，可能需要关联市值表
            
            result = db.execute(query, params)
            stock_codes = [row[0] for row in result.fetchall()]
            
            # 如果有限制，只取前N个
            if limit and len(stock_codes) > limit:
                stock_codes = stock_codes[:limit]
            
            logger.info(f"筛选结果：找到 {len(stock_codes)} 只股票")
            return stock_codes
            
        except Exception as e:
            logger.error(f"筛选股票代码失败: {e}")
            # 如果筛选失败，返回所有股票代码
            result = db.execute(text("SELECT DISTINCT stock_code FROM stock_kline_data ORDER BY stock_code"))
            return [row[0] for row in result.fetchall()]
    
    async def _get_stock_with_indicators(self, db: Session, stock_code: str) -> Optional[Dict[str, Any]]:
        """获取单只股票的技术指标数据"""
        try:
            # 获取股票名称
            stock_name = await self._get_stock_name(db, stock_code)
            
            # 获取股票K线数据（获取尽可能多的数据，而不是限制100条）
            kline_query = text("""
                SELECT stock_code, trade_date, open_price, close_price, high_price, low_price, volume
                FROM stock_kline_data 
                WHERE stock_code = :stock_code 
                ORDER BY trade_date DESC
            """)
            result = db.execute(kline_query, {'stock_code': stock_code})
            kline_data = result.fetchall()
            
            if not kline_data:
                logger.debug(f"股票 {stock_code} 没有数据，跳过")
                return None
            
            # 最少需要2条数据才能计算价格
            if len(kline_data) < 2:
                logger.debug(f"股票 {stock_code} 数据太少（少于2条），跳过")
                return None
            
            # 转换为DataFrame，重命名列以匹配TechnicalIndicatorService期望的格式
            df = pd.DataFrame(kline_data, columns=['stock_code', 'trade_date', 'open', 'close', 'high', 'low', 'volume'])
            df['open'] = pd.to_numeric(df['open'])
            df['close'] = pd.to_numeric(df['close'])
            df['high'] = pd.to_numeric(df['high'])
            df['low'] = pd.to_numeric(df['low'])
            df['volume'] = pd.to_numeric(df['volume'])
            df = df.sort_values('trade_date')
            
            # 计算技术指标（允许部分指标缺失）
            indicators = {}
            try:
                indicators = self.technical_service.calculate_indicators(
                    df, 
                    indicators=['MACD', 'RSI', 'KDJ', 'BOLL']
                )
            except Exception as e:
                logger.debug(f"股票 {stock_code} 技术指标计算部分失败: {e}")
                # 即使计算失败，只要有基础K线数据，仍然返回
                indicators = {}
            
            # 获取最新数据
            latest_data = df.iloc[-1]
            
            # 提取技术指标的最新值
            macd_data = {}
            rsi_data = {}
            kdj_data = {}
            boll_data = {}
            
            if 'MACD' in indicators:
                macd_result = indicators['MACD']
                if macd_result and macd_result.values:
                    # MACD返回的是多个值列表，取最后一个
                    macd_values = macd_result.values[-1] if macd_result.values else []
                    if len(macd_values) >= 3:
                        macd_data = {
                            'dif': macd_values[0],
                            'dea': macd_values[1], 
                            'hist': macd_values[2]
                        }
            
            if 'RSI' in indicators:
                rsi_result = indicators['RSI']
                if rsi_result and rsi_result.values:
                    # RSI values是一个包含所有RSI值的数组，取最后一个有效值
                    rsi_values = rsi_result.values[0] if rsi_result.values else []
                    if rsi_values:
                        # 找到最后一个非None值
                        valid_rsi_values = [v for v in rsi_values if v is not None]
                        if valid_rsi_values:
                            rsi_data = {'rsi6': valid_rsi_values[-1]}
            
            if 'KDJ' in indicators:
                kdj_result = indicators['KDJ']
                if kdj_result and kdj_result.values:
                    kdj_values = kdj_result.values[-1] if kdj_result.values else []
                    if len(kdj_values) >= 3:
                        kdj_data = {
                            'k': kdj_values[0],
                            'd': kdj_values[1],
                            'j': kdj_values[2]
                        }
            
            if 'BOLL' in indicators:
                boll_result = indicators['BOLL']
                if boll_result and boll_result.values:
                    # BOLL values包含三个数组：[上轨, 中轨, 下轨]
                    upper_values = boll_result.values[0] if len(boll_result.values) > 0 else []
                    middle_values = boll_result.values[1] if len(boll_result.values) > 1 else []
                    lower_values = boll_result.values[2] if len(boll_result.values) > 2 else []
                    
                    if upper_values and middle_values and lower_values:
                        # 找到最后一个非NaN值
                        valid_upper = [v for v in upper_values if not pd.isna(v)]
                        valid_middle = [v for v in middle_values if not pd.isna(v)]
                        valid_lower = [v for v in lower_values if not pd.isna(v)]
                        
                        if valid_upper and valid_middle and valid_lower:
                            boll_data = {
                                'upper': valid_upper[-1],
                                'middle': valid_middle[-1],
                                'lower': valid_lower[-1]
                            }
            
            return {
                'stock_code': stock_code,
                'stock_name': stock_name,  # 使用真实的股票名称
                'current_price': float(latest_data['close']),
                'macd': macd_data,
                'rsi': rsi_data,
                'kdj': kdj_data,
                'boll': boll_data,
                'volume': float(latest_data['volume']),
                'trade_date': latest_data['trade_date'].strftime('%Y-%m-%d') if hasattr(latest_data['trade_date'], 'strftime') else str(latest_data['trade_date'])
            }
            
        except Exception as e:
            logger.warning(f"计算股票 {stock_code} 技术指标失败: {e}")
            return None
    
    async def _get_stock_name(self, db: Session, stock_code: str) -> str:
        """获取股票名称（优先从magic_sort表获取）"""
        try:
            # 优先从magic_sort表获取股票名称
            magic_sort_query = text("""
                SELECT stock_name
                FROM magic_sort 
                WHERE stock_code = :stock_code 
                LIMIT 1
            """)
            result = db.execute(magic_sort_query, {'stock_code': stock_code})
            row = result.fetchone()
            
            if row and row[0]:
                return row[0]
            
            # 如果magic_sort表中没有，从股票基础信息表获取股票名称
            query = text("""
                SELECT name FROM stocks 
                WHERE code = :stock_code 
                LIMIT 1
            """)
            
            result = db.execute(query, {'stock_code': stock_code})
            row = result.fetchone()
            
            if row and row[0]:
                return row[0]
            else:
                # 使用股票代码到名称的映射
                stock_name_mapping = {
                    '000001': '平安银行',
                    '000002': '万科A',
                    '000063': '中兴通讯',
                    '000333': '美的集团',
                    '000338': '潍柴动力',
                    '000538': '云南白药',
                    '000568': '泸州老窖',
                    '000617': '中油资本',
                    '000665': '湖北广电',
                    '000858': '五粮液',
                    '600036': '招商银行',
                    '600519': '贵州茅台',
                    '601088': '中国神华',
                    '601318': '中国平安',
                    '601398': '工商银行',
                    '601939': '建设银行',
                    '601988': '中国银行',
                    '002188': '中天科技',
                    '002415': '海康威视',
                    '002594': '比亚迪'
                }
                
                if stock_code in stock_name_mapping:
                    return stock_name_mapping[stock_code]
                else:
                    # 如果没有找到名称，返回股票代码
                    logger.warning(f"未找到股票 {stock_code} 的名称，使用代码作为名称")
                    return stock_code
                
        except Exception as e:
            logger.warning(f"获取股票名称失败: {e}")
            return stock_code
    
    def format_stocks_data_to_table(self, stocks_data: List[Dict[str, Any]]) -> str:
        """将股票数据格式化为表格"""
        try:
            if not stocks_data:
                return "暂无股票数据"
            
            # 构建表格头部
            table_lines = [
                "| 股票代码 | 股票名称 | 当前价 | MACD | RSI | KDJ | BOLL |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
            ]
            
            # 添加数据行
            for stock in stocks_data:
                try:
                    # 格式化MACD（允许缺失）
                    macd_data = stock.get('macd', {})
                    if macd_data and any(v != 0 for v in [macd_data.get('dif', 0), macd_data.get('dea', 0), macd_data.get('hist', 0)]):
                        dif = macd_data.get('dif', 0) or 0
                        dea = macd_data.get('dea', 0) or 0
                        hist = macd_data.get('hist', 0) or 0
                        macd_str = f"DIF:{dif:.3f}, DEA:{dea:.3f}, Hist:{hist:.3f}"
                    else:
                        macd_str = "数据不足"
                    
                    # 格式化RSI（允许缺失）
                    rsi_data = stock.get('rsi', {})
                    if rsi_data and rsi_data.get('rsi6', 0) != 0:
                        rsi6 = rsi_data.get('rsi6', 0) or 0
                        rsi_str = f"RSI6:{rsi6:.2f}"
                    else:
                        rsi_str = "数据不足"
                    
                    # 格式化KDJ（允许缺失）
                    kdj_data = stock.get('kdj', {})
                    if kdj_data and any(v != 0 for v in [kdj_data.get('k', 0), kdj_data.get('d', 0), kdj_data.get('j', 0)]):
                        k = kdj_data.get('k', 0) or 0
                        d = kdj_data.get('d', 0) or 0
                        j = kdj_data.get('j', 0) or 0
                        kdj_str = f"K:{k:.2f}, D:{d:.2f}, J:{j:.2f}"
                    else:
                        kdj_str = "数据不足"
                    
                    # 格式化BOLL（允许缺失）
                    boll_data = stock.get('boll', {})
                    if boll_data and any(v != 0 for v in [boll_data.get('upper', 0), boll_data.get('middle', 0), boll_data.get('lower', 0)]):
                        upper = boll_data.get('upper', 0) or 0
                        middle = boll_data.get('middle', 0) or 0
                        lower = boll_data.get('lower', 0) or 0
                        boll_str = f"上轨:{upper:.2f}, 中轨:{middle:.2f}, 下轨:{lower:.2f}"
                    else:
                        boll_str = "数据不足"
                    
                    table_line = f"| {stock['stock_code']} | {stock['stock_name']} | {stock['current_price']:.2f} | {macd_str} | {rsi_str} | {kdj_str} | {boll_str} |"
                    table_lines.append(table_line)
                    
                except Exception as e:
                    logger.warning(f"格式化股票 {stock.get('stock_code', 'unknown')} 数据失败: {e}")
                    continue
            
            return "\n".join(table_lines)
            
        except Exception as e:
            logger.error(f"格式化股票数据表格失败: {e}")
            return f"数据格式化失败: {str(e)}"
    
    async def generate_ai_recommendation(
        self, 
        db: Session,
        industry_filter: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """生成AI智能选股推荐（支持筛选）"""
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        
        try:
            filter_info = ""
            if industry_filter:
                filter_info = f"，行业筛选: {', '.join(industry_filter)}"
            if limit:
                filter_info += f"，限制数量: {limit}"
            logger.info(f"开始生成AI智能选股推荐{filter_info}")
            
            # 创建分析记录
            ai_record = AIStocks(
                ai_recommendation_content="",  # 提供默认空字符串
                status="processing",
                analysis_type="comprehensive",
                model_used="deepseek",
                data_source="magic_sort"
            )
            db.add(ai_record)
            db.commit()
            db.refresh(ai_record)
            
            # 从magic_sort表获取当前要分析的股票代码列表
            stock_codes_query = text("""
                SELECT stock_code
                FROM magic_sort 
                ORDER BY sequence_number ASC
            """)
            result = db.execute(stock_codes_query)
            current_stock_codes = [row[0] for row in result.fetchall()]
            
            # 如果指定了limit，只取前N个
            if limit and len(current_stock_codes) > limit:
                current_stock_codes = current_stock_codes[:limit]
            
            # 保存当前分析的股票代码列表
            ai_record.cached_stock_codes = ",".join(current_stock_codes)
            db.commit()
            
            # 获取所有股票数据（使用带进度追踪的方法）
            stocks_data = await self.get_all_stocks_data_with_progress(
                db, 
                ai_record,
                update_callback=None,
                industry_filter=industry_filter,
                limit=limit
            )
            
            if not stocks_data:
                ai_record.status = "failed"
                ai_record.error_message = "未能获取到任何股票数据"
                db.commit()
                return {
                    "success": False,
                    "error": "未能获取到任何股票数据"
                }
            
            # 更新分析记录：使用实际查询到的股票代码总数
            ai_record.stocks_analyzed = len(current_stock_codes)
            db.commit()
            
            # 构建分析提示词
            stocks_table = self.format_stocks_data_to_table(stocks_data)
            template = get_hot_stocks_template()
            prompt = replace_template_section(template, "stocks_data_table", stocks_table)
            
            logger.info(f"开始AI分析，共 {len(stocks_data)} 只股票")
            
            # 调用AI服务进行分析
            from app.ai.deepseek_service import deepseek_service
            # 重新加载配置，确保使用最新的系统设置
            deepseek_service.reload_config()
            logger.info(f"开始调用AI服务进行分析，提示词长度: {len(prompt)} 字符")
            
            ai_result = deepseek_service.analyze_with_prompt_stream(prompt)
            
            # 收集AI分析结果
            ai_content = ""
            chunk_count = 0
            try:
                async for chunk in ai_result:
                    if chunk:
                        ai_content += chunk
                        chunk_count += 1
                        # 每100个chunk记录一次进度
                        if chunk_count % 100 == 0:
                            logger.info(f"已接收 {chunk_count} 个chunk，当前内容长度: {len(ai_content)} 字符")
                
                logger.info(f"AI流式分析完成，共接收 {chunk_count} 个chunk，内容长度: {len(ai_content)} 字符")
                
                # 检查AI返回内容是否为空
                if not ai_content or len(ai_content.strip()) == 0:
                    error_msg = "AI返回内容为空，可能是API调用失败或超时"
                    logger.error(error_msg)
                    ai_record.status = "failed"
                    ai_record.error_message = error_msg
                    ai_record.ai_recommendation_content = ""
                    db.commit()
                    return {
                        "success": False,
                        "error": error_msg
                    }
                
            except Exception as ai_error:
                error_msg = f"AI流式分析异常: {str(ai_error)}"
                logger.error(error_msg)
                ai_record.status = "failed"
                ai_record.error_message = error_msg
                ai_record.ai_recommendation_content = ai_content if ai_content else ""
                db.commit()
                return {
                    "success": False,
                    "error": error_msg
                }
            
            # 计算分析耗时和内存使用
            end_time = time.time()
            end_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            
            # 更新分析记录（处理可能的会话过期问题）
            try:
                # 刷新对象以确保它在会话中
                db.refresh(ai_record)
                
                ai_record.ai_recommendation_content = ai_content
                ai_record.status = "completed"
                ai_record.analysis_duration_ms = int((end_time - start_time) * 1000)
                ai_record.memory_usage_mb = round(end_memory - start_memory, 2)
                
                db.commit()
                
                logger.info(f"AI智能选股分析完成，耗时: {ai_record.analysis_duration_ms}ms，内存使用: {ai_record.memory_usage_mb}MB，内容长度: {len(ai_content)} 字符")
                
                return {
                    "success": True,
                    "ai_record_id": ai_record.id,
                    "stocks_analyzed": len(stocks_data),
                    "analysis_duration_ms": ai_record.analysis_duration_ms,
                    "memory_usage_mb": ai_record.memory_usage_mb,
                    "status": "completed"
                }
            except Exception as save_error:
                logger.error(f"保存AI分析结果失败: {save_error}")
                db.rollback()
                
                # 尝试使用新查询重新保存
                try:
                    record_id = ai_record.id
                    db.expire_all()  # 清除所有对象的缓存
                    ai_record = db.query(AIStocks).filter(AIStocks.id == record_id).first()
                    
                    if ai_record:
                        ai_record.ai_recommendation_content = ai_content
                        ai_record.status = "completed"
                        ai_record.analysis_duration_ms = int((end_time - start_time) * 1000)
                        ai_record.memory_usage_mb = round(end_memory - start_memory, 2)
                        db.commit()
                        
                        logger.info(f"AI智能选股分析已重新保存，耗时: {ai_record.analysis_duration_ms}ms")
                        
                        return {
                            "success": True,
                            "ai_record_id": ai_record.id,
                            "stocks_analyzed": len(stocks_data),
                            "analysis_duration_ms": ai_record.analysis_duration_ms,
                            "memory_usage_mb": ai_record.memory_usage_mb,
                            "status": "completed"
                        }
                    else:
                        raise Exception("无法找到AI分析记录")
                except Exception as retry_error:
                    logger.error(f"重试保存AI分析结果仍然失败: {retry_error}")
                    return {
                        "success": False,
                        "error": f"保存AI分析结果失败: {str(save_error)}"
                    }
            
        except Exception as e:
            logger.error(f"AI智能选股分析失败: {e}")
            
            # 更新分析记录状态
            if 'ai_record' in locals():
                try:
                    db.rollback()
                    db.expire_all()
                    record_id = ai_record.id
                    ai_record = db.query(AIStocks).filter(AIStocks.id == record_id).first()
                    
                    if ai_record:
                        ai_record.status = "failed"
                        ai_record.error_message = str(e)
                        db.commit()
                except Exception as update_error:
                    logger.error(f"更新失败状态时出错: {update_error}")
            
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_latest_ai_recommendation(self, db: Session) -> Optional[Dict[str, Any]]:
        """获取最新的AI推荐内容"""
        try:
            # 查询最新的成功分析记录
            ai_record = db.query(AIStocks).filter(
                AIStocks.status == "completed"
            ).order_by(desc(AIStocks.created_at)).first()
            
            if not ai_record:
                logger.info("没有找到已完成的AI推荐记录")
                return None
            
            return ai_record.to_dict()
            
        except Exception as e:
            logger.error(f"获取最新AI推荐内容失败: {e}")
            return None
    
    async def get_ai_recommendation_history(self, db: Session, limit: int = 10) -> List[Dict[str, Any]]:
        """获取AI推荐历史记录"""
        try:
            records = db.query(AIStocks).filter(
                AIStocks.status == "completed"
            ).order_by(desc(AIStocks.created_at)).limit(limit).all()
            
            return [record.to_dict() for record in records]
            
        except Exception as e:
            logger.error(f"获取AI推荐历史失败: {e}")
            return []

# 全局服务实例
ai_stock_selection_service = AIStockSelectionService()


# ============= 占位函数（替代 app.ai.prompts.hot_stocks_template）============

def get_hot_stocks_template() -> str:
    """获取热门股票分析模板（占位实现）"""
    return """
请分析以下热门股票数据：

{stocks_data_table}

## 分析要求
1. 对每只股票进行技术分析
2. 给出买入/持有/卖出建议
3. 提供目标价位
4. 说明风险等级
"""

def replace_template_section(template: str, section_name: str, replacement: str) -> str:
    """替换模板中的指定部分（占位实现）"""
    return template.replace(f"{{{section_name}}}", replacement)
