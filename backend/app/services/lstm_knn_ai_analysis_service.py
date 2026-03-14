"""
LSTM-KNN AI分析服务
===================

负责生成基于LSTM-KNN交叉比对结果的AI分析报告

主要功能：
- 从lstm_knn_all表获取股票列表
- 从stock_kline_data表获取所有K线数据
- 使用pandas-ta计算技术指标（MA、RSI、MACD、BOLL、ATR）
- 生成AI提示词并调用AI模型
- 保存分析报告到lstm_knn_ai表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

import logging
import re
import asyncio
from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
import pandas as pd
import numpy as np

from app.models.lstm_knn_all import LstmKnnAll
from app.models.lstm_knn_ai import LstmKnnAI
from app.models.stock import StockKlineData
from app.models.today_stock import TodayStock
from app.ai.deepseek_service import DeepseekService
from app.ai.qwen_service import QwenService
from app.core.config_manager import ConfigManager
# from app.ai.prompts.lstm_knn_ai_template import generate_lstm_knn_ai_prompt

logger = logging.getLogger(__name__)


class LstmKnnAIAnalysisService:
    """LSTM-KNN AI分析服务"""
    
    def __init__(self, db: Session):
        """
        初始化服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
        self.deepseek_service = DeepseekService()
        self.qwen_service = QwenService()
        self.config_manager = ConfigManager()
        logger.info("LSTM-KNN AI分析服务初始化完成")
    
    async def generate_ai_analysis(self) -> Dict[str, Any]:
        """
        生成LSTM-KNN AI分析报告（主流程方法）
        
        流程：
        1. 从lstm_knn_all表获取股票列表
        2. 从stock_kline_data表获取所有K线数据
        3. 使用pandas-ta计算技术指标
        4. 生成AI提示词
        5. 调用AI模型
        6. 保存报告到lstm_knn_ai表
        
        Returns:
            Dict[str, Any]: 分析结果
                - success: bool
                - report_id: Optional[int]
                - message: str
                - created_at: Optional[datetime]
        """
        try:
            logger.info("开始生成LSTM-KNN AI分析报告")
            
            # 步骤1：从lstm_knn_all表获取股票列表
            stock_list = self._get_stock_list_from_comparison()
            
            if not stock_list:
                logger.warning("lstm_knn_all表中没有找到任何股票数据")
                return {
                    'success': False,
                    'report_id': None,
                    'message': '请先执行交叉比对，再进行分析',
                    'created_at': None
                }
            
            logger.info(f"获取到{len(stock_list)}只股票待分析")
            
            # 步骤2：并发获取所有股票的K线数据
            stock_codes = [stock['stock_code'] for stock in stock_list]
            kline_data_map = await self._get_all_kline_data(stock_codes)
            
            # 过滤掉没有K线数据的股票
            valid_stocks = [
                stock for stock in stock_list 
                if stock['stock_code'] in kline_data_map
            ]
            
            if not valid_stocks:
                logger.error("所有股票的K线数据获取都失败了")
                return {
                    'success': False,
                    'report_id': None,
                    'message': '无法获取股票K线数据',
                    'created_at': None
                }
            
            logger.info(f"成功获取{len(valid_stocks)}只股票的K线数据")
            
            # 步骤3：并发计算所有股票的技术指标
            indicators_map = await self._calculate_all_indicators(
                [stock['stock_code'] for stock in valid_stocks],
                kline_data_map
            )
            
            # 过滤掉计算失败的股票
            final_stocks = [
                stock for stock in valid_stocks
                if stock['stock_code'] in indicators_map
            ]
            
            if not final_stocks:
                # 统计失败原因
                failed_stocks = [
                    stock for stock in valid_stocks
                    if stock['stock_code'] not in indicators_map
                ]
                
                # 检查每只失败股票的K线数据量
                failure_details = []
                for stock in failed_stocks[:10]:  # 只显示前10只
                    stock_code = stock['stock_code']
                    kline_count = len(kline_data_map.get(stock_code, []))
                    failure_details.append(f"{stock_code}({kline_count}天)")
                
                failure_summary = f"共{len(failed_stocks)}只股票失败"
                if failure_details:
                    failure_summary += f"，示例: {', '.join(failure_details)}"
                
                logger.error(f"所有股票的技术指标计算都失败了。{failure_summary}")
                logger.error(f"有效股票数: {len(valid_stocks)}, 成功计算: {len(indicators_map)}")
                
                return {
                    'success': False,
                    'report_id': None,
                    'message': f'技术指标计算失败: {failure_summary}',
                    'created_at': None
                }
            
            logger.info(f"成功计算{len(final_stocks)}只股票的技术指标")
            
            # 步骤4：构建用于AI分析的股票数据结构
            stocks_analysis_data = self._build_stocks_analysis_data(
                final_stocks, kline_data_map, indicators_map
            )
            
            # 步骤5：生成AI提示词
            prompt = generate_lstm_knn_ai_prompt(stocks_analysis_data)
            logger.info(f"AI提示词生成完成，长度: {len(prompt)}字符")
            
            # 步骤6：调用AI模型生成分析报告
            ai_report = await self._call_ai_model(prompt)
            logger.info(f"AI分析报告生成完成，长度: {len(ai_report)}字符")
            
            # 步骤7：保存报告到数据库
            report = self._save_report(ai_report)
            logger.info(f"AI分析报告已保存到数据库，report_id={report.id}")

            # === 新增步骤8：提取推荐股票并保存到 today_stocks 表 ===
            try:
                logger.info(f"[步骤8] 开始提取推荐股票并保存到 today_stocks 表")
                logger.info(f"[步骤8] AI 报告长度: {len(ai_report)} 字符")

                # 先清空 today_stocks 表
                deleted_count = self._clear_today_stock()
                logger.info(f"[步骤8] 已清空 today_stocks 表，删除了 {deleted_count} 条记录")

                # 从 AI 报告中提取推荐的股票列表
                recommended_stocks = self._extract_stocks_from_report(ai_report)
                logger.info(f"[步骤8] 从 AI 报告中提取到 {len(recommended_stocks)} 支推荐股票")

                if recommended_stocks:
                    # 记录每支股票的详细信息
                    for i, stock in enumerate(recommended_stocks, 1):
                        logger.info(f"[步骤8] 推荐股票第{i}支: 代码={stock['stock_code']}, 名称={stock['stock_name']}, 方向={stock['direction']}, 九转信号={stock.get('nine_turn_signal')}")

                    # 保存到 today_stocks 表
                    saved_count = self._save_to_today_stock(recommended_stocks, report.created_at)
                    logger.info(f"[步骤8] AI 推荐的 {saved_count} 只股票已成功保存到 today_stocks 表")
                else:
                    logger.warning("[步骤8] 从 AI 报告中未提取到推荐的股票信息")
            except Exception as e:
                logger.error(f"[步骤8] 更新 today_stocks 表失败: {e}", exc_info=True)
                # 不影响主流程，记录错误后继续
            # === 新增步骤结束 ===

            return {
                'success': True,
                'report_id': report.id,
                'message': f'AI分析报告生成成功，分析了{len(final_stocks)}只股票',
                'created_at': report.created_at
            }
            
        except Exception as e:
            logger.error(f"生成LSTM-KNN AI分析报告失败: {e}", exc_info=True)
            return {
                'success': False,
                'report_id': None,
                'message': f'AI分析报告生成失败: {str(e)}',
                'created_at': None
            }
    
    async def generate_prompt_only(self) -> Dict[str, Any]:
        """
        仅生成AI提示词（不调用AI模型）
        
        流程：
        1. 从lstm_knn_all表获取股票列表
        2. 从stock_kline_data表获取所有K线数据
        3. 使用pandas-ta计算技术指标
        4. 生成AI提示词（不调用AI）
        
        Returns:
            Dict[str, Any]: 提示词生成结果
                - success: bool
                - prompt: Optional[str] - 提示词内容
                - total_stocks: int - 股票数量
                - message: str
        """
        try:
            logger.info("开始生成LSTM-KNN AI分析提示词（不调用AI）")
            
            # 步骤1：从lstm_knn_all表获取股票列表
            stock_list = self._get_stock_list_from_comparison()
            
            if not stock_list:
                logger.warning("lstm_knn_all表中没有找到任何股票数据")
                return {
                    'success': False,
                    'prompt': None,
                    'total_stocks': 0,
                    'message': '请先执行交叉比对，再进行分析'
                }
            
            logger.info(f"获取到{len(stock_list)}只股票待分析")
            
            # 步骤2：并发获取所有股票的K线数据
            stock_codes = [stock['stock_code'] for stock in stock_list]
            kline_data_map = await self._get_all_kline_data(stock_codes)
            
            # 过滤掉没有K线数据的股票
            valid_stocks = [
                stock for stock in stock_list 
                if stock['stock_code'] in kline_data_map
            ]
            
            if not valid_stocks:
                logger.error("所有股票的K线数据获取都失败了")
                return {
                    'success': False,
                    'prompt': None,
                    'total_stocks': 0,
                    'message': '无法获取股票K线数据'
                }
            
            logger.info(f"成功获取{len(valid_stocks)}只股票的K线数据")
            
            # 步骤3：并发计算所有股票的技术指标
            indicators_map = await self._calculate_all_indicators(
                [stock['stock_code'] for stock in valid_stocks],
                kline_data_map
            )
            
            # 过滤掉计算失败的股票
            final_stocks = [
                stock for stock in valid_stocks
                if stock['stock_code'] in indicators_map
            ]
            
            if not final_stocks:
                logger.error("所有股票的技术指标计算都失败了")
                return {
                    'success': False,
                    'prompt': None,
                    'total_stocks': 0,
                    'message': '技术指标计算全部失败'
                }
            
            logger.info(f"成功计算{len(final_stocks)}只股票的技术指标")
            
            # 步骤4：构建用于AI分析的股票数据结构
            stocks_analysis_data = self._build_stocks_analysis_data(
                final_stocks, kline_data_map, indicators_map
            )
            
            # 步骤5：生成AI提示词（不调用AI）
            prompt = generate_lstm_knn_ai_prompt(stocks_analysis_data)
            logger.info(f"AI提示词生成完成，长度: {len(prompt)}字符")
            
            return {
                'success': True,
                'prompt': prompt,
                'total_stocks': len(final_stocks),
                'message': f'提示词生成成功，包含{len(final_stocks)}只股票'
            }
            
        except Exception as e:
            logger.error(f"生成提示词失败: {e}", exc_info=True)
            return {
                'success': False,
                'prompt': None,
                'total_stocks': 0,
                'message': f'生成提示词失败: {str(e)}'
            }
    
    def _get_stock_list_from_comparison(self) -> List[Dict[str, str]]:
        """
        从lstm_knn_all表获取股票列表
        
        Returns:
            List[Dict[str, str]]: 股票列表，每个元素包含stock_code和stock_name
        """
        try:
            records = self.db.query(LstmKnnAll).all()
            
            if not records:
                return []
            
            # 去重，保留每个股票代码的最新记录
            stock_dict = {}
            for record in records:
                if record.stock_code not in stock_dict:
                    stock_dict[record.stock_code] = {
                        'stock_code': record.stock_code,
                        'stock_name': record.stock_name,
                        'current_price': float(record.current_price)
                    }
            
            stock_list = list(stock_dict.values())
            logger.info(f"从lstm_knn_all表获取到{len(stock_list)}只股票")
            return stock_list
            
        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return []
    
    async def _get_all_kline_data(
        self, 
        stock_codes: List[str]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        并发获取所有股票的K线数据
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, List[Dict]]: 股票代码 -> K线数据列表的映射
        """
        semaphore = asyncio.Semaphore(20)
        
        async def get_one(stock_code: str) -> tuple:
            async with semaphore:
                try:
                    kline_data = await self._get_kline_data(stock_code)
                    return (stock_code, kline_data)
                except Exception as e:
                    logger.warning(f"股票{stock_code}K线数据获取失败: {e}")
                    return (stock_code, None)
        
        # 并发执行所有查询
        results = await asyncio.gather(
            *[get_one(code) for code in stock_codes],
            return_exceptions=False
        )
        
        # 过滤掉失败的结果
        kline_data_map = {
            code: kline_data 
            for code, kline_data in results 
            if kline_data is not None
        }
        
        return kline_data_map
    
    async def _get_kline_data(
        self, 
        stock_code: str
    ) -> List[Dict[str, Any]]:
        """
        从stock_kline_data表获取股票的所有K线数据
        
        Args:
            stock_code: 股票代码
            
        Returns:
            List[Dict[str, Any]]: K线数据列表
        """
        try:
            # 查询所有K线数据（不限制天数）
            klines = self.db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily'
            ).order_by(
                StockKlineData.trade_date
            ).all()
            
            logger.info(f"[K线数据查询] 股票{stock_code}: 查询到{len(klines)}条原始记录")
            
            if not klines:
                raise Exception(f"未找到股票{stock_code}的K线数据")
            
            # 检查数据日期范围
            if len(klines) > 0:
                first_date = klines[0].trade_date
                last_date = klines[-1].trade_date
                logger.info(f"[K线数据查询] 股票{stock_code}: 日期范围 {first_date} 到 {last_date}")
            
            # 转换为字典列表，过滤掉无效数据
            kline_data = []
            invalid_count = 0
            for k in klines:
                # 检查关键字段是否为空
                if k.close_price is None:
                    invalid_count += 1
                    logger.warning(f"[K线数据] 股票{stock_code} 日期{k.trade_date}: close_price为NULL，跳过")
                    continue
                
                kline_data.append({
                    'trade_date': k.trade_date.strftime('%Y-%m-%d'),
                    'open_price': float(k.open_price) if k.open_price else 0.0,
                    'high_price': float(k.high_price) if k.high_price else 0.0,
                    'low_price': float(k.low_price) if k.low_price else 0.0,
                    'close_price': float(k.close_price) if k.close_price else 0.0,
                    'volume': float(k.volume) if k.volume else 0.0
                })
            
            if invalid_count > 0:
                logger.warning(f"[K线数据] 股票{stock_code}: 过滤掉{invalid_count}条无效记录")
            
            logger.info(f"[K线数据查询] 股票{stock_code}: 最终有效数据{len(kline_data)}天（原始{len(klines)}条，无效{invalid_count}条）")
            
            if len(kline_data) < 200:
                logger.warning(f"[K线数据] 股票{stock_code}: 数据不足200天，只有{len(kline_data)}天")
            
            return kline_data
            
        except Exception as e:
            logger.error(f"获取股票{stock_code}的K线数据失败: {e}", exc_info=True)
            raise
    
    async def _calculate_all_indicators(
        self, 
        stock_codes: List[str],
        kline_data_map: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Dict[str, Any]]:
        """
        并发计算所有股票的技术指标
        
        Args:
            stock_codes: 股票代码列表
            kline_data_map: K线数据映射
            
        Returns:
            Dict[str, Dict[str, Any]]: 股票代码 -> 技术指标数据的映射
        """
        semaphore = asyncio.Semaphore(20)
        
        # 记录每只股票的数据量
        for stock_code in stock_codes:
            kline_count = len(kline_data_map.get(stock_code, []))
            logger.info(f"[技术指标计算] 股票{stock_code}: K线数据量={kline_count}天")
        
        async def calculate_one(stock_code: str) -> tuple:
            async with semaphore:
                try:
                    kline_data = kline_data_map.get(stock_code, [])
                    if not kline_data:
                        logger.warning(f"[技术指标计算] 股票{stock_code}: 没有K线数据")
                        return (stock_code, None)
                    
                    indicators = await self._calculate_technical_indicators(
                        stock_code, kline_data
                    )
                    logger.info(f"[技术指标计算] 股票{stock_code}: 计算成功")
                    return (stock_code, indicators)
                except Exception as e:
                    logger.error(f"[技术指标计算] 股票{stock_code}技术指标计算失败: {e}", exc_info=True)
                    return (stock_code, None)
        
        # 并发执行所有计算
        results = await asyncio.gather(
            *[calculate_one(code) for code in stock_codes],
            return_exceptions=False
        )
        
        # 统计成功和失败的数量
        success_count = sum(1 for _, indicators in results if indicators is not None)
        fail_count = len(results) - success_count
        
        logger.info(f"[技术指标计算] 总计: 成功{success_count}只，失败{fail_count}只")
        
        # 过滤掉失败的结果
        indicators_map = {
            code: indicators 
            for code, indicators in results 
            if indicators is not None
        }
        
        return indicators_map
    
    async def _calculate_technical_indicators(
        self, 
        stock_code: str,
        kline_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        计算单只股票的技术指标
        
        使用pandas-ta计算：
        - MA: 50日、200日移动平均线
        - RSI: 14日RSI
        - MACD: MACD线、信号线
        - BOLL: 20日布林带
        - ATR: 平均真实范围
        - Volume MA: 20日成交量移动平均
        
        Args:
            stock_code: 股票代码
            kline_data: K线数据列表
            
        Returns:
            Dict[str, Any]: 技术指标数据
        """
        try:
            logger.info(f"[技术指标计算] 股票{stock_code}: 开始计算，K线数据量={len(kline_data)}天")
            
            if len(kline_data) < 200:
                error_msg = f"K线数据不足，只有{len(kline_data)}天，需要至少200天"
                logger.error(f"[技术指标计算] 股票{stock_code}: {error_msg}")
                raise Exception(error_msg)
            
            # 转换为DataFrame
            df = pd.DataFrame(kline_data)
            
            # 确保列名正确
            if 'close_price' in df.columns:
                df = df.rename(columns={
                    'close_price': 'close',
                    'open_price': 'open',
                    'high_price': 'high',
                    'low_price': 'low'
                })
            
            # 转换为数值类型
            for col in ['open', 'high', 'low', 'close', 'volume']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # 检查关键列是否存在且有效
            required_cols = ['open', 'high', 'low', 'close', 'volume']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                raise Exception(f"缺少必需的列: {missing_cols}")
            
            # 检查是否有足够的有效数据（非NaN）
            valid_close_count = df['close'].notna().sum()
            if valid_close_count < 200:
                raise Exception(f"有效收盘价数据不足，只有{valid_close_count}天，需要至少200天")
            
            logger.info(f"[技术指标计算] 股票{stock_code}: 有效数据量={valid_close_count}天")
            
            # 使用pandas-ta计算指标
            import pandas_ta as ta
            
            try:
                # MA指标（10日、20日、30日、50日、200日）
                df['MA_10'] = ta.sma(df['close'], length=10)
                df['MA_20'] = ta.sma(df['close'], length=20)
                df['MA_30'] = ta.sma(df['close'], length=30)
                df['MA_50'] = ta.sma(df['close'], length=50)
                df['MA_200'] = ta.sma(df['close'], length=200)
                logger.debug(f"[技术指标计算] 股票{stock_code}: MA指标计算完成")
                
                # RSI指标（14日）
                df['RSI_14'] = ta.rsi(df['close'], length=14)
                logger.debug(f"[技术指标计算] 股票{stock_code}: RSI指标计算完成")
                
                # MACD指标
                macd_df = ta.macd(df['close'], fast=12, slow=26, signal=9)
                if macd_df is None or macd_df.empty:
                    raise Exception("MACD指标计算返回空结果")
                logger.debug(f"[技术指标计算] 股票{stock_code}: MACD指标计算完成，列: {list(macd_df.columns)}")
                
                # BOLL指标
                bbands = ta.bbands(df['close'], length=20, std=2)
                if bbands is None or bbands.empty:
                    raise Exception("BOLL指标计算返回空结果")
                logger.debug(f"[技术指标计算] 股票{stock_code}: BOLL指标计算完成，列: {list(bbands.columns)}")
                
                # ATR指标
                df['ATR'] = ta.atr(df['high'], df['low'], df['close'], length=14)
                logger.debug(f"[技术指标计算] 股票{stock_code}: ATR指标计算完成")
                
                # 成交量移动平均
                df['Volume_MA_20'] = ta.sma(df['volume'], length=20)
                # 量比计算（当日成交量/20日均量）
                df['Volume_Ratio'] = df['volume'] / df['Volume_MA_20'].replace(0, np.nan)
                df['Volume_Ratio'] = df['Volume_Ratio'].fillna(1.0)  # 除零错误时默认为1.0
                logger.debug(f"[技术指标计算] 股票{stock_code}: 成交量MA指标和量比计算完成")
                
            except Exception as calc_error:
                logger.error(f"[技术指标计算] 股票{stock_code}: pandas-ta计算失败: {calc_error}", exc_info=True)
                raise Exception(f"技术指标计算失败: {str(calc_error)}")
            
            # 提取最新值，添加错误处理
            try:
                # 检查MACD列名
                macd_cols = list(macd_df.columns)
                macd_dif_col = None
                macd_dea_col = None
                for col in macd_cols:
                    if 'MACD_12_26_9' in col and 'MACDs' not in col:
                        macd_dif_col = col
                    elif 'MACDs_12_26_9' in col:
                        macd_dea_col = col
                
                if not macd_dif_col or not macd_dea_col:
                    logger.warning(f"[技术指标计算] 股票{stock_code}: MACD列名不匹配，可用列: {macd_cols}")
                    # 尝试使用默认列名
                    macd_dif_col = macd_dif_col or 'MACD_12_26_9'
                    macd_dea_col = macd_dea_col or 'MACDs_12_26_9'
                
                # 检查BOLL列名
                boll_cols = list(bbands.columns)
                boll_upper_col = None
                boll_middle_col = None
                boll_lower_col = None
                for col in boll_cols:
                    if 'BBU' in col:
                        boll_upper_col = col
                    elif 'BBM' in col:
                        boll_middle_col = col
                    elif 'BBL' in col:
                        boll_lower_col = col
                
                if not all([boll_upper_col, boll_middle_col, boll_lower_col]):
                    logger.warning(f"[技术指标计算] 股票{stock_code}: BOLL列名不匹配，可用列: {boll_cols}")
                    # 尝试使用默认列名
                    boll_upper_col = boll_upper_col or 'BBU_20_2.0'
                    boll_middle_col = boll_middle_col or 'BBM_20_2.0'
                    boll_lower_col = boll_lower_col or 'BBL_20_2.0'
                
                latest_indicators = {
                    'ma': {
                        'ma_10': float(df['MA_10'].iloc[-1]) if 'MA_10' in df.columns and not pd.isna(df['MA_10'].iloc[-1]) else 0.0,
                        'ma_20': float(df['MA_20'].iloc[-1]) if 'MA_20' in df.columns and not pd.isna(df['MA_20'].iloc[-1]) else 0.0,
                        'ma_30': float(df['MA_30'].iloc[-1]) if 'MA_30' in df.columns and not pd.isna(df['MA_30'].iloc[-1]) else 0.0,
                        'ma_50': float(df['MA_50'].iloc[-1]) if 'MA_50' in df.columns and not pd.isna(df['MA_50'].iloc[-1]) else 0.0,
                        'ma_200': float(df['MA_200'].iloc[-1]) if 'MA_200' in df.columns and not pd.isna(df['MA_200'].iloc[-1]) else 0.0
                    },
                    'rsi': {
                        'rsi_14': float(df['RSI_14'].iloc[-1]) if 'RSI_14' in df.columns and not pd.isna(df['RSI_14'].iloc[-1]) else 50.0
                    },
                    'macd': {
                        'dif': float(macd_df[macd_dif_col].iloc[-1]) if macd_dif_col in macd_df.columns and not pd.isna(macd_df[macd_dif_col].iloc[-1]) else 0.0,
                        'dea': float(macd_df[macd_dea_col].iloc[-1]) if macd_dea_col in macd_df.columns and not pd.isna(macd_df[macd_dea_col].iloc[-1]) else 0.0,
                        'signal': float(macd_df[macd_dea_col].iloc[-1]) if macd_dea_col in macd_df.columns and not pd.isna(macd_df[macd_dea_col].iloc[-1]) else 0.0
                    },
                    'boll': {
                        'upper': float(bbands[boll_upper_col].iloc[-1]) if boll_upper_col in bbands.columns and not pd.isna(bbands[boll_upper_col].iloc[-1]) else 0.0,
                        'middle': float(bbands[boll_middle_col].iloc[-1]) if boll_middle_col in bbands.columns and not pd.isna(bbands[boll_middle_col].iloc[-1]) else 0.0,
                        'lower': float(bbands[boll_lower_col].iloc[-1]) if boll_lower_col in bbands.columns and not pd.isna(bbands[boll_lower_col].iloc[-1]) else 0.0,
                        'position': 0.0
                    },
                    'atr': {
                        'atr': float(df['ATR'].iloc[-1]) if 'ATR' in df.columns and not pd.isna(df['ATR'].iloc[-1]) else 0.0
                    },
                    'volume_ma': {
                        'volume_ma_20': float(df['Volume_MA_20'].iloc[-1]) if 'Volume_MA_20' in df.columns and not pd.isna(df['Volume_MA_20'].iloc[-1]) else 0.0,
                        'volume_ratio': float(df['Volume_Ratio'].iloc[-1]) if 'Volume_Ratio' in df.columns and not pd.isna(df['Volume_Ratio'].iloc[-1]) else 1.0
                    }
                }
                
            except Exception as extract_error:
                logger.error(f"[技术指标计算] 股票{stock_code}: 提取指标值失败: {extract_error}", exc_info=True)
                raise Exception(f"提取技术指标值失败: {str(extract_error)}")
            
            # 计算股价相对布林带位置
            current_price = float(df['close'].iloc[-1])
            upper = latest_indicators['boll']['upper']
            lower = latest_indicators['boll']['lower']
            
            if upper > lower and upper > 0 and lower > 0:
                position = (current_price - lower) / (upper - lower)
                latest_indicators['boll']['position'] = position
            
            logger.debug(f"股票{stock_code}技术指标计算成功")
            return latest_indicators
            
        except Exception as e:
            logger.error(f"计算股票{stock_code}技术指标失败: {e}")
            raise
    
    def _build_stocks_analysis_data(
        self, 
        stock_list: List[Dict[str, Any]],
        kline_data_map: Dict[str, List[Dict[str, Any]]],
        indicators_map: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        构建用于AI分析的股票数据结构
        
        Args:
            stock_list: 股票列表
            kline_data_map: K线数据映射
            indicators_map: 技术指标映射
            
        Returns:
            List[Dict[str, Any]]: 股票分析数据列表
        """
        stocks_data = []
        
        for stock in stock_list:
            stock_code = stock['stock_code']
            
            if stock_code not in kline_data_map or stock_code not in indicators_map:
                continue
            
            # 从kline_data_map获取最新日期的收盘价
            kline_data = kline_data_map[stock_code]
            latest_close_price = None
            
            if kline_data and len(kline_data) > 0:
                try:
                    # kline_data已按trade_date升序排列，最后一个元素是最新的
                    latest_kline = kline_data[-1]
                    latest_close_price = float(latest_kline.get('close_price', 0.0))
                    if latest_close_price <= 0:
                        raise ValueError(f"最新收盘价无效: {latest_close_price}")
                    logger.debug(f"股票{stock_code}: 从K线数据提取最新收盘价 {latest_close_price}")
                except (ValueError, TypeError, KeyError) as e:
                    logger.warning(f"股票{stock_code}提取最新收盘价失败: {e}，使用备用价格")
                    latest_close_price = None
            
            # 如果无法从K线数据获取，回退到使用stock中的价格
            if latest_close_price is None:
                latest_close_price = stock.get('current_price', 0.0)
                logger.warning(f"股票{stock_code}没有有效的K线数据，使用备用价格: {latest_close_price}")
            
            # 使用完整的K线数据用于提示词生成
            full_kline_data = kline_data_map[stock_code]
            logger.debug(f"股票{stock_code}: 提示词使用完整K线数据{len(full_kline_data)}条")
            
            stock_data = {
                'stock_code': stock_code,
                'stock_name': stock['stock_name'],
                'current_price': latest_close_price,  # 使用从stock_kline_data表获取的最新收盘价
                'kline_data': full_kline_data,  # 包含全部历史K线数据
                'indicators': indicators_map[stock_code]
            }
            
            stocks_data.append(stock_data)
        
        logger.info(f"构建了{len(stocks_data)}只股票的分析数据")
        return stocks_data
    
    async def _call_ai_model(self, prompt: str) -> str:
        """
        调用AI模型生成分析报告
        
        Args:
            prompt: 提示词
            
        Returns:
            str: AI生成的分析报告
        """
        max_retries = 3
        retry_count = 0
        
        # 获取默认AI模型
        default_model = self.config_manager.get_config('ai_models', {}).get('selected_model', 'deepseek')
        
        while retry_count < max_retries:
            try:
                logger.info(f"调用AI模型（第{retry_count + 1}次尝试），模型: {default_model}")
                
                # 根据模型选择服务
                if default_model == 'qwen':
                    service = self.qwen_service
                else:
                    service = self.deepseek_service
                
                # 调用AI服务
                result = await service.analyze_with_prompt(prompt=prompt)
                
                if result and result.get('success'):
                    ai_report = result['content']
                    logger.info(f"AI模型调用成功，报告长度: {len(ai_report)}字符")
                    return ai_report
                else:
                    raise Exception("AI模型返回结果格式错误")
                
            except Exception as e:
                retry_count += 1
                logger.error(f"AI模型调用失败（第{retry_count}次）: {e}")
                
                if retry_count >= max_retries:
                    logger.error(f"AI模型调用失败，已重试{max_retries}次")
                    raise Exception(f"AI模型调用失败: {str(e)}")
                
                # 等待后重试
                await asyncio.sleep(2 * retry_count)
        
        raise Exception("AI模型调用失败")
    
    def _save_report(self, ai_report: str) -> LstmKnnAI:
        """
        保存报告到数据库
        
        如果当天已有记录，则更新该记录；否则插入新记录
        保证数据库中每一天只有一条记录
        
        Args:
            ai_report: AI生成的分析报告
            
        Returns:
            LstmKnnAI: 保存的报告对象
        """
        try:
            # 获取当前日期（只比较日期部分，不考虑时间）
            # 使用 func.date() 来提取日期部分，确保时区正确
            today = datetime.now().date()
            
            # 查询当天是否已有记录（使用 DATE() 函数比较日期部分）
            existing_report = self.db.query(LstmKnnAI).filter(
                func.date(LstmKnnAI.created_at) == today
            ).first()
            
            if existing_report:
                # 如果当天已有记录，更新该记录
                logger.info(f"发现当天已有报告记录，ID: {existing_report.id}，将更新该记录")
                existing_report.ai_report = ai_report
                existing_report.created_at = datetime.now()  # 更新创建时间为当前时间
                self.db.commit()
                self.db.refresh(existing_report)
                
                logger.info(f"报告已更新，ID: {existing_report.id}")
                return existing_report
            else:
                # 如果当天没有记录，插入新记录
                report = LstmKnnAI(ai_report=ai_report)
                self.db.add(report)
                self.db.commit()
                self.db.refresh(report)
                
                logger.info(f"报告已保存，ID: {report.id}")
                return report
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"保存报告失败: {e}")
            raise

    def _extract_stocks_from_report(self, ai_report: str) -> List[Dict[str, Any]]:
        """
        从 AI 分析报告中提取推荐的股票列表

        支持多种提取格式：
        - 模式1：标准格式 **第X名：股票名称（股票代码）**
        - 模式2：中文括号格式 **第X名：股票名称(股票代码)**
        - 模式3：表格格式 | 股票代码 | 股票名称 |

        Args:
            ai_report: AI 生成的 Markdown 报告

        Returns:
            List[Dict]: 提取的股票信息列表
        """
        stocks = []

        # ===== 模式1：标准格式 **第X名：股票名称（股票代码）** =====
        pattern1 = r'\*\*第(\d+)名[：:](.+?)（([0-9]{6})）\*\*'
        matches1 = re.findall(pattern1, ai_report)
        logger.info(f"[股票提取] 模式1（标准格式）匹配到 {len(matches1)} 支股票")

        for match in matches1:
            rank = match[0]
            stock_name = match[1].strip()
            stock_code = match[2].strip()

            # 提取操作建议（从该股票的后续内容中查找）
            direction = self._extract_direction_from_report(ai_report, stock_code)

            # 尝试从报告中提取九转信号（如果有）
            nine_turn_match = re.search(rf'{stock_code}.*?九转信号[：:]\s*(\d+)', ai_report)
            nine_turn_signal = int(nine_turn_match.group(1)) if nine_turn_match else None

            stock_info = {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'direction': direction,
                'nine_turn_signal': nine_turn_signal
            }
            stocks.append(stock_info)
            logger.debug(f"[股票提取] 模式1提取: {stock_code} - {stock_name} - {direction}")

        # ===== 模式2：中文括号格式 **第X名：股票名称(股票代码)** =====
        if len(stocks) < 10:
            pattern2 = r'\*\*第(\d+)名[：:](.+?)\(([0-9]{6})\)\*\*'
            matches2 = re.findall(pattern2, ai_report)
            logger.info(f"[股票提取] 模式2（中文括号格式）匹配到 {len(matches2)} 支股票")

            for match in matches2:
                stock_code = match[2].strip()

                # 避免重复添加
                if any(s['stock_code'] == stock_code for s in stocks):
                    continue

                stock_name = match[1].strip()
                direction = self._extract_direction_from_report(ai_report, stock_code)

                # 尝试从报告中提取九转信号（如果有）
                nine_turn_match = re.search(rf'{stock_code}.*?九转信号[：:]\s*(\d+)', ai_report)
                nine_turn_signal = int(nine_turn_match.group(1)) if nine_turn_match else None

                stock_info = {
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'direction': direction,
                    'nine_turn_signal': nine_turn_signal
                }
                stocks.append(stock_info)
                logger.debug(f"[股票提取] 模式2提取: {stock_code} - {stock_name} - {direction}")

        # ===== 模式3：表格格式 | 股票代码 | 股票名称 | =====
        if len(stocks) < 10:
            pattern3 = r'\|([0-9]{6})\|(.+?)\|'
            matches3 = re.findall(pattern3, ai_report)
            logger.info(f"[股票提取] 模式3（表格格式）匹配到 {len(matches3)} 支股票")

            for match in matches3:
                stock_code = match[0].strip()

                # 避免重复添加
                if any(s['stock_code'] == stock_code for s in stocks):
                    continue

                stock_name = match[1].strip()
                direction = "持有"  # 表格格式默认值

                stock_info = {
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'direction': direction,
                    'nine_turn_signal': None
                }
                stocks.append(stock_info)
                logger.debug(f"[股票提取] 模式3提取: {stock_code} - {stock_name} - {direction}")

        # ===== 模式4：简单格式 股票名称（股票代码）=====（不带排名）
        if len(stocks) < 10:
            pattern4 = r'(.+?)（([0-9]{6})）'
            matches4 = re.findall(pattern4, ai_report)
            logger.info(f"[股票提取] 模式4（简单格式）匹配到 {len(matches4)} 个候选")

            for match in matches4:
                stock_code = match[1].strip()

                # 验证是否为有效的股票代码
                if not stock_code or len(stock_code) != 6 or not stock_code.isdigit():
                    continue

                # 避免重复添加
                if any(s['stock_code'] == stock_code for s in stocks):
                    continue

                stock_name = match[0].strip()
                direction = "持有"  # 简单格式默认值

                stock_info = {
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'direction': direction,
                    'nine_turn_signal': None
                }
                stocks.append(stock_info)
                logger.debug(f"[股票提取] 模式4提取: {stock_code} - {stock_name} - {direction}")

        # 记录最终提取结果
        logger.info(f"[股票提取] 最终提取到 {len(stocks)} 支推荐股票")
        for i, stock in enumerate(stocks, 1):
            logger.info(f"[股票提取] 第{i}支: {stock['stock_code']} - {stock['stock_name']} - {stock['direction']}")

        return stocks[:10]  # 只取前10支

    def _extract_direction_from_report(self, ai_report: str, stock_code: str) -> str:
        """
        从报告中提取股票的操作建议

        Args:
            ai_report: AI 生成的报告
            stock_code: 股票代码

        Returns:
            str: 操作建议（买入/持有/卖出）
        """
        # 在报告中查找该股票的操作建议
        # 查找格式：- 操作建议：买入/持有/卖出
        pattern = rf'{stock_code}.*?操作建议[：:]\s*(买入|持有|卖出)'
        match = re.search(pattern, ai_report, re.IGNORECASE | re.DOTALL)

        if match:
            direction = match.group(1)
            # 确保是标准的三种选项
            if direction in ['买入', '持有', '卖出']:
                return direction

        # 如果找不到，返回默认值"持有"
        return "持有"

    def _clear_today_stock(self) -> int:
        """
        清空 today_stocks 表的所有记录

        Returns:
            int: 被删除的记录数量
        """
        try:
            deleted_count = self.db.query(TodayStock).delete()
            self.db.commit()
            logger.info(f"已清空 today_stocks 表，删除了 {deleted_count} 条记录")
            return deleted_count
        except Exception as e:
            self.db.rollback()
            logger.error(f"清空 today_stocks 表失败: {e}")
            raise

    def _save_to_today_stock(
        self,
        stocks: List[Dict[str, Any]],
        report_date: datetime
    ) -> int:
        """
        将推荐股票保存到 today_stocks 表
        注意：调用前应先调用 _clear_today_stock() 清空表

        Args:
            stocks: 股票信息列表
            report_date: 报告日期

        Returns:
            int: 成功保存的股票数量
        """
        saved_count = 0

        try:
            for stock_info in stocks:
                # 插入新记录（表已清空，无需检查是否存在）
                # 注意：direction 字段不写入，由 DQN 方向预测后填写
                new_stock = TodayStock(
                    stock_code=stock_info['stock_code'],
                    stock_name=stock_info['stock_name'],
                    nine_turn_signal=stock_info.get('nine_turn_signal'),
                    created_at=report_date  # 使用报告日期作为创建时间
                )
                self.db.add(new_stock)
                saved_count += 1

            self.db.commit()
            logger.info(f"成功保存 {saved_count} 只股票到 today_stocks 表")

        except Exception as e:
            self.db.rollback()
            logger.error(f"保存到 today_stocks 表失败: {e}")
            raise

        return saved_count

    def get_latest_report(self) -> Optional[LstmKnnAI]:
        """
        获取最新的AI分析报告
        
        Returns:
            Optional[LstmKnnAI]: 最新的报告对象，如果没有则返回None
        """
        try:
            report = self.db.query(LstmKnnAI).order_by(
                LstmKnnAI.created_at.desc()
            ).first()
            
            return report
            
        except Exception as e:
            logger.error(f"获取最新报告失败: {e}")
            return None
    
    def get_available_dates(self) -> List[str]:
        """
        获取所有可用的报告日期列表（去重，倒序）
        
        Returns:
            List[str]: 日期字符串列表，格式为 "YYYY-MM-DD"
        """
        try:
            # 使用 func.date() 提取日期部分，去重并按日期倒序排列
            date_results = self.db.query(
                func.date(LstmKnnAI.created_at).label('date')
            ).distinct().order_by(
                func.date(LstmKnnAI.created_at).desc()
            ).all()
            
            # 转换为字符串列表，格式为 "YYYY-MM-DD"
            # date_results 是 Row 对象列表，需要访问 .date 属性
            date_list = []
            for row in date_results:
                if hasattr(row, 'date') and row.date:
                    date_list.append(row.date.strftime('%Y-%m-%d'))
            
            logger.info(f"获取到 {len(date_list)} 个可用日期")
            return date_list
            
        except Exception as e:
            logger.error(f"获取可用日期列表失败: {e}")
            return []
    
    def get_report_by_date(self, target_date: str) -> Optional[LstmKnnAI]:
        """
        根据日期获取AI分析报告
        
        Args:
            target_date: 目标日期，格式为 "YYYY-MM-DD"
            
        Returns:
            Optional[LstmKnnAI]: 报告对象，如果不存在则返回None
        """
        try:
            # 解析日期字符串
            try:
                date_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
            except ValueError:
                logger.error(f"日期格式错误: {target_date}")
                return None
            
            # 使用 func.date() 匹配日期部分，获取该日期的最新报告
            report = self.db.query(LstmKnnAI).filter(
                func.date(LstmKnnAI.created_at) == date_obj
            ).order_by(
                LstmKnnAI.created_at.desc()
            ).first()
            
            if report:
                logger.info(f"找到日期 {target_date} 的报告，ID: {report.id}")
            else:
                logger.info(f"日期 {target_date} 没有找到报告")

            return report

        except Exception as e:
            logger.error(f"根据日期获取报告失败: {e}")
            return None


# ============= 占位函数（替代 app.ai.prompts.lstm_knn_ai_template）============

def generate_lstm_knn_ai_prompt(stocks_analysis_data: List[Dict[str, Any]]) -> str:
    """
    生成LSTM-KNN AI分析提示词

    Args:
        stocks_analysis_data: 股票分析数据列表，每只股票包含：
            - stock_code: 股票代码
            - stock_name: 股票名称
            - current_price: 当前价格
            - kline_data: K线数据（完整历史）
            - indicators: 技术指标数据

    Returns:
        str: AI提示词
    """
    # 构建股票详细信息
    stocks_detail = []
    for stock in stocks_analysis_data:
        stock_code = stock.get('stock_code', '')
        stock_name = stock.get('stock_name', '')
        current_price = stock.get('current_price', 0)

        # 获取最近30天的K线数据（用于趋势分析）
        kline_data = stock.get('kline_data', [])
        recent_klines = kline_data[-30:] if len(kline_data) > 30 else kline_data

        # 获取技术指标
        indicators = stock.get('indicators', {})
        ma = indicators.get('ma', {})
        rsi = indicators.get('rsi', {})
        macd = indicators.get('macd', {})
        boll = indicators.get('boll', {})
        atr = indicators.get('atr', {})
        volume_ma = indicators.get('volume_ma', {})

        # 构建K线数据字符串
        kline_str = ""
        if recent_klines:
            kline_str = "\n      ".join([
                f"        {k['trade_date']}: 开{k['open_price']:.2f} 高{k['high_price']:.2f} 低{k['low_price']:.2f} 收{k['close_price']:.2f} 量{int(k['volume'])}"
                for k in recent_klines
            ])

        # 构建技术指标字符串
        indicators_str = f"""
      MA指标:
        MA_10: {ma.get('ma_10', 0):.2f}
        MA_20: {ma.get('ma_20', 0):.2f}
        MA_50: {ma.get('ma_50', 0):.2f}
        MA_200: {ma.get('ma_200', 0):.2f}
      RSI指标:
        RSI_14: {rsi.get('rsi_14', 50):.2f}
      MACD指标:
        DIF: {macd.get('dif', 0):.2f}
        DEA: {macd.get('dea', 0):.2f}
      布林带指标:
        上轨: {boll.get('upper', 0):.2f}
        中轨: {boll.get('middle', 0):.2f}
        下轨: {boll.get('lower', 0):.2f}
        位置: {boll.get('position', 0):.2f}
      ATR指标:
        ATR: {atr.get('atr', 0):.2f}
      成交量指标:
        20日均量: {int(volume_ma.get('volume_ma_20', 0))}
        量比: {volume_ma.get('volume_ratio', 1):.2f}
"""

        stocks_detail.append(f"""
    **股票 {stock_code} - {stock_name}**
    - 当前价格: {current_price:.2f}元
    - K线数据（最近{len(recent_klines)}天）:
      {kline_str}
    - 技术指标:{indicators_str}
""")

    # 组合所有股票信息
    all_stocks_info = "\n".join(stocks_detail)

    # 构建完整提示词
    prompt = f"""# LSTM-KNN股票智能分析系统

## 背景说明

你是一位专业的股票分析师，正在分析基于LSTM-KNN混合模型交叉比对的股票预测结果。系统通过结合LSTM深度学习模型和KNN近邻算法，对多只股票进行了价格预测和技术分析。

## 待分析股票数据

共{len(stocks_analysis_data)}只股票待分析：

{all_stocks_info}

## 分析任务

请基于以上股票数据，完成以下分析任务：

### 1. 整体市场分析
- 评估当前市场整体趋势
- 分析技术指标的整体信号强度
- 总结市场热点和风险点

### 2. 个股深度分析
- 对每只股票进行技术面分析（MA、RSI、MACD、BOLL、ATR等）
- 评估K线形态和价格趋势
- 分析成交量变化和市场情绪

### 3. 推荐股票排名

**请从以上股票中精选10只最有投资价值的股票，按照以下格式输出：**

### 推荐股票排名

**第1名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第2名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第3名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第4名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第5名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第6名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第7名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第8名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第9名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

**第10名：股票名称（股票代码）**
- 推荐理由：[简要说明推荐理由，50字以内]
- 操作建议：[买入/持有/卖出]
- 风险等级：[低/中/高]
- 目标涨幅：[例如：3-5%]

### 4. 风险提示
- 列出当前市场的主要风险因素
- 给出风险控制建议

## 输出要求

1. 推荐股票排名部分必须严格按上述格式输出
2. 股票名称必须是原始的中文股票名称
3. 股票代码必须使用准确的6位数字代码
4. 操作建议只能是"买入"、"持有"或"卖出"三选一
5. 风险等级只能是"低"、"中"或"高"三选一
6. 推荐理由要简明扼要，不超过50字
7. 目标涨幅要给出合理的范围预测

请开始你的专业分析：
"""

    return prompt

