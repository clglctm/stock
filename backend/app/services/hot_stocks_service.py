"""
热门股票分析服务
================

核心功能：
1. 从数据库获取股票基础数据
2. 计算技术指标（MACD、RSI、KDJ、BOLL）
3. 调用AI大模型进行智能选股分析
4. 提供流式输出功能

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional, AsyncGenerator
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
import pandas as pd
import numpy as np

# 注释掉从 app.ai.prompts.hot_stocks_template 的导入，使用本地占位函数
# from app.ai.prompts.hot_stocks_template import get_hot_stocks_template, replace_template_section

from app.models.stock import StockKlineData
from app.models.financial import MagicSort
from app.services.technical_service import TechnicalIndicatorService
from app.ai.unified_ai_service import unified_ai_service
from app.core.database import get_db

logger = logging.getLogger(__name__)

class HotStocksService:
    """热门股票分析服务"""
    
    def __init__(self):
        self.technical_service = TechnicalIndicatorService()
        self.unified_ai_service = unified_ai_service
        logger.info("热门股票分析服务初始化完成")
    
    async def get_hot_stocks_data(
        self, 
        db: Session,
        limit: Optional[int] = None,
        days_back: int = 30,
        use_magic_sort: bool = True
    ) -> List[Dict[str, Any]]:
        """获取热门股票数据"""
        try:
            logger.info(f"开始获取热门股票数据，限制: {limit}, 天数: {days_back}, 使用Magic_sort: {use_magic_sort}")
            
            # 优先从Magic_sort表获取股票列表
            if use_magic_sort:
                stock_codes = await self._get_magic_sort_stocks(db, limit)
                if stock_codes:
                    logger.info(f"从Magic_sort表获取到 {len(stock_codes)} 只股票")
                else:
                    logger.warning("Magic_sort表无数据，回退到stock_kline_data表")
                    stock_codes = await self._get_kline_stocks(db, limit, days_back)
            else:
                stock_codes = await self._get_kline_stocks(db, limit, days_back)
            
            if not stock_codes:
                logger.error("未能获取到任何股票代码")
                return []
            
            logger.info(f"找到 {len(stock_codes)} 只股票")
            
            # 获取每只股票的K线数据和技术指标
            stocks_data = []
            for stock_code in stock_codes:
                try:
                    stock_data = await self._get_stock_with_indicators(db, stock_code)
                    if stock_data:
                        stocks_data.append(stock_data)
                except Exception as e:
                    logger.warning(f"获取股票 {stock_code} 数据失败: {e}")
                    continue
            
            logger.info(f"成功获取 {len(stocks_data)} 只股票的数据")
            return stocks_data
            
        except Exception as e:
            logger.error(f"获取热门股票数据失败: {e}")
            return []
    
    async def _get_magic_sort_stocks(self, db: Session, limit: Optional[int] = None) -> List[str]:
        """从Magic_sort表获取股票代码列表"""
        try:
            if limit is not None:
                query = text("""
                    SELECT stock_code
                    FROM magic_sort 
                    ORDER BY magic_score ASC, sequence_number ASC
                    LIMIT :limit
                """)
                result = db.execute(query, {'limit': limit})
            else:
                query = text("""
                    SELECT stock_code
                    FROM magic_sort 
                    ORDER BY magic_score ASC, sequence_number ASC
                """)
                result = db.execute(query)
            
            stock_codes = [row[0] for row in result.fetchall()]
            logger.info(f"从Magic_sort表获取到 {len(stock_codes)} 只股票")
            return stock_codes
            
        except Exception as e:
            logger.error(f"从Magic_sort表获取股票失败: {e}")
            return []
    
    async def _get_kline_stocks(self, db: Session, limit: Optional[int] = None, days_back: int = 30) -> List[str]:
        """从stock_kline_data表获取股票代码列表（备用方案）"""
        try:
            # 计算日期范围
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_back)
            
            # 查询最近有交易数据的股票
            if limit is not None:
                query = text("""
                    SELECT DISTINCT stock_code
                    FROM stock_kline_data 
                    WHERE period = 'daily' 
                    AND trade_date >= :start_date 
                    AND trade_date <= :end_date
                    ORDER BY stock_code
                    LIMIT :limit
                """)
                result = db.execute(query, {
                    'start_date': start_date,
                    'end_date': end_date,
                    'limit': limit
                })
            else:
                query = text("""
                    SELECT DISTINCT stock_code
                    FROM stock_kline_data 
                    WHERE period = 'daily' 
                    AND trade_date >= :start_date 
                    AND trade_date <= :end_date
                    ORDER BY stock_code
                """)
                result = db.execute(query, {
                    'start_date': start_date,
                    'end_date': end_date
                })
            
            stock_codes = [row[0] for row in result.fetchall()]
            logger.info(f"从stock_kline_data表获取到 {len(stock_codes)} 只股票")
            return stock_codes
            
        except Exception as e:
            logger.error(f"从stock_kline_data表获取股票失败: {e}")
            return []
    
    async def _get_stock_with_indicators(
        self, 
        db: Session, 
        stock_code: str,
        days_back: int = 100
    ) -> Optional[Dict[str, Any]]:
        """获取单只股票的数据和技术指标"""
        try:
            # 计算日期范围
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_back)
            
            # 获取K线数据
            query = text("""
                SELECT trade_date, open_price, close_price, high_price, low_price, volume
                FROM stock_kline_data 
                WHERE stock_code = :stock_code 
                AND period = 'daily'
                AND trade_date >= :start_date 
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
            """)
            
            result = db.execute(query, {
                'stock_code': stock_code,
                'start_date': start_date,
                'end_date': end_date
            })
            
            kline_data = []
            for row in result.fetchall():
                kline_data.append({
                    'trade_date': row[0].strftime('%Y-%m-%d'),
                    'open': float(row[1]) if row[1] else 0,
                    'close': float(row[2]) if row[2] else 0,
                    'high': float(row[3]) if row[3] else 0,
                    'low': float(row[4]) if row[4] else 0,
                    'volume': int(row[5]) if row[5] else 0
                })
            
            if len(kline_data) < 50:  # 需要足够的数据计算技术指标（增加到50以确保指标准确性）
                logger.warning(f"股票 {stock_code} 数据不足，跳过")
                return None
            
            # 转换为DataFrame
            df = pd.DataFrame(kline_data)
            df.set_index('trade_date', inplace=True)
            
            # 计算技术指标
            indicators = self.technical_service.calculate_indicators(
                df, 
                indicators=['MACD', 'RSI', 'KDJ', 'BOLL']
            )
            
            # 手动计算多周期RSI（6, 12, 24），与KNN分析保持一致
            import pandas_ta as ta
            df['RSI_6'] = ta.rsi(df['close'], length=6)
            df['RSI_12'] = ta.rsi(df['close'], length=12)
            df['RSI_24'] = ta.rsi(df['close'], length=24)
            
            # 获取最新数据
            latest_data = kline_data[-1]
            
            # 构建股票数据
            stock_data = {
                'stock_code': stock_code,
                'stock_name': await self._get_stock_name(db, stock_code),
                'current_price': latest_data['close'],
                'indicators': {
                    'MACD': self._format_macd_data(indicators.get('MACD')),
                    'RSI': self._format_rsi_data_multi_period(df),
                    'KDJ': self._format_kdj_data(indicators.get('KDJ')),
                    'BOLL': self._format_boll_data(indicators.get('BOLL'))
                },
                'kline_data': kline_data[-10:],  # 最近10天的数据
                'data_quality': len(kline_data)
            }
            
            return stock_data
            
        except Exception as e:
            logger.error(f"获取股票 {stock_code} 技术指标失败: {e}")
            return None
    
    async def _get_stock_name(self, db: Session, stock_code: str) -> str:
        """获取股票名称"""
        try:
            # 从股票基础信息表获取股票名称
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
                    '600036': '招商银行',
                    '600519': '贵州茅台'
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
    
    def _format_macd_data(self, macd_result) -> Dict[str, Any]:
        """格式化MACD数据"""
        if not macd_result or not macd_result.values:
            return {'dif': 0, 'dea': 0, 'hist': 0}
        
        values = macd_result.values
        if len(values) >= 3:
            return {
                'dif': round(values[0][-1], 3),
                'dea': round(values[1][-1], 3),
                'hist': round(values[2][-1], 3)
            }
        return {'dif': 0, 'dea': 0, 'hist': 0}
    
    def _format_rsi_data(self, rsi_result) -> Dict[str, Any]:
        """格式化RSI数据（单周期，旧版本兼容）"""
        if not rsi_result or not rsi_result.values:
            return {'rsi': 0}
        
        values = rsi_result.values
        if len(values) > 0:
            return {'rsi': round(values[0][-1], 2)}
        return {'rsi': 0}
    
    def _format_rsi_data_multi_period(self, df: pd.DataFrame) -> Dict[str, Any]:
        """格式化多周期RSI数据（6, 12, 24），与KNN分析保持一致"""
        try:
            # 获取最新的RSI值
            rsi_6 = df['RSI_6'].iloc[-1] if 'RSI_6' in df.columns else 50.0
            rsi_12 = df['RSI_12'].iloc[-1] if 'RSI_12' in df.columns else 50.0
            rsi_24 = df['RSI_24'].iloc[-1] if 'RSI_24' in df.columns else 50.0
            
            # 处理NaN值
            rsi_6 = float(rsi_6) if not pd.isna(rsi_6) else 50.0
            rsi_12 = float(rsi_12) if not pd.isna(rsi_12) else 50.0
            rsi_24 = float(rsi_24) if not pd.isna(rsi_24) else 50.0
            
            return {
                'rsi_6': round(rsi_6, 0),
                'rsi_12': round(rsi_12, 0),
                'rsi_24': round(rsi_24, 0)
            }
        except Exception as e:
            logger.warning(f"格式化多周期RSI数据失败: {e}")
            return {'rsi_6': 50, 'rsi_12': 50, 'rsi_24': 50}
    
    def _format_kdj_data(self, kdj_result) -> Dict[str, Any]:
        """格式化KDJ数据"""
        if not kdj_result or not kdj_result.values:
            return {'k': 0, 'd': 0, 'j': 0}
        
        values = kdj_result.values
        if len(values) >= 3:
            return {
                'k': round(values[0][-1], 2),
                'd': round(values[1][-1], 2),
                'j': round(values[2][-1], 2)
            }
        return {'k': 0, 'd': 0, 'j': 0}
    
    def _format_boll_data(self, boll_result) -> Dict[str, Any]:
        """格式化BOLL数据"""
        if not boll_result or not boll_result.values:
            return {'upper': 0, 'middle': 0, 'lower': 0}
        
        values = boll_result.values
        if len(values) >= 3:
            return {
                'upper': round(values[0][-1], 3),
                'middle': round(values[1][-1], 3),
                'lower': round(values[2][-1], 3)
            }
        return {'upper': 0, 'middle': 0, 'lower': 0}
    
    def build_analysis_prompt(self, stocks_data: List[Dict[str, Any]]) -> str:
        """构建分析提示词，使用用户提供的模板"""
        try:
            # 获取基础模板
            template = get_hot_stocks_template()
            
            # 格式化股票数据为表格
            stocks_table = self._format_stocks_data_to_table(stocks_data)
            
            # 替换模板中的股票数据部分
            prompt = replace_template_section(template, "stocks_data_table", stocks_table)
            
            logger.info(f"构建分析提示词完成，包含 {len(stocks_data)} 只股票")
            return prompt
            
        except Exception as e:
            logger.error(f"构建分析提示词失败: {e}")
            return f"分析提示词构建失败: {str(e)}"
    
    def _format_stocks_data_to_table(self, stocks_data: List[Dict[str, Any]]) -> str:
        """将股票数据格式化为表格格式"""
        try:
            if not stocks_data:
                return "暂无股票数据"
            
            # 构建表格头部（更新RSI列为多周期格式）
            table_lines = [
                "| 股票代码 | 名称 | 收盘价 | MACD (DIF, DEA, Hist) | RSI (6,12,24) | KDJ (K, D, J) | BOLL (上轨, 中轨, 下轨) |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
            ]
            
            # 添加每只股票的数据
            for stock in stocks_data:
                try:
                    # 获取技术指标数据
                    macd = stock.get('indicators', {}).get('MACD', {})
                    rsi = stock.get('indicators', {}).get('RSI', {})
                    kdj = stock.get('indicators', {}).get('KDJ', {})
                    boll = stock.get('indicators', {}).get('BOLL', {})
                    
                    # 格式化MACD数据
                    macd_str = f"({macd.get('dif', 0):.3f}, {macd.get('dea', 0):.3f}, {macd.get('hist', 0):.3f})"
                    
                    # 格式化RSI数据（多周期格式，与KNN分析保持一致）
                    rsi_6 = rsi.get('rsi_6', rsi.get('rsi', 0))
                    rsi_12 = rsi.get('rsi_12', rsi.get('rsi', 0))
                    rsi_24 = rsi.get('rsi_24', rsi.get('rsi', 0))
                    rsi_str = f"({rsi_6:.0f},{rsi_12:.0f},{rsi_24:.0f})"
                    
                    # 格式化KDJ数据
                    kdj_str = f"({kdj.get('k', 0):.1f}, {kdj.get('d', 0):.1f}, {kdj.get('j', 0):.1f})"
                    
                    # 格式化BOLL数据
                    boll_str = f"({boll.get('upper', 0):.3f}, {boll.get('middle', 0):.3f}, {boll.get('lower', 0):.3f})"
                    
                    # 构建表格行
                    table_line = f"| {stock.get('stock_code', 'N/A')} | {stock.get('stock_name', 'N/A')} | {stock.get('current_price', 0):.2f} | {macd_str} | {rsi_str} | {kdj_str} | {boll_str} |"
                    table_lines.append(table_line)
                    
                except Exception as e:
                    logger.warning(f"格式化股票 {stock.get('stock_code', 'unknown')} 数据失败: {e}")
                    continue
            
            return "\n".join(table_lines)
            
        except Exception as e:
            logger.error(f"格式化股票数据表格失败: {e}")
            return f"数据格式化失败: {str(e)}"
    
    async def analyze_hot_stocks_stream(
        self, 
        db: Session,
        limit: Optional[int] = None,
        use_magic_sort: bool = True
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式分析热门股票"""
        try:
            logger.info(f"开始热门股票流式分析，限制: {limit}, 使用Magic_sort: {use_magic_sort}")
            
            # 发送开始信号
            yield {
                "type": "analysis_start",
                "message": "开始获取热门股票数据...",
                "timestamp": datetime.now().isoformat()
            }
            
            # 获取股票数据 - 优先从Magic_sort表获取所有股票
            stocks_data = await self.get_hot_stocks_data(db, limit, use_magic_sort=use_magic_sort)
            
            if not stocks_data:
                yield {
                    "type": "analysis_error",
                    "message": "未能获取到股票数据",
                    "timestamp": datetime.now().isoformat()
                }
                return
            
            # 发送数据加载完成信号，显示实际分析的股票数量
            data_source = "Magic_sort表" if use_magic_sort else "stock_kline_data表"
            yield {
                "type": "data_loaded",
                "message": f"成功从{data_source}获取 {len(stocks_data)} 只股票数据",
                "stock_count": len(stocks_data),
                "data_source": data_source,
                "timestamp": datetime.now().isoformat()
            }
            
            # 构建分析提示词
            yield {
                "type": "prompt_building",
                "message": "构建AI分析提示词...",
                "timestamp": datetime.now().isoformat()
            }
            
            prompt = self.build_analysis_prompt(stocks_data)
            
            yield {
                "type": "prompt_ready",
                "message": "开始AI分析...",
                "timestamp": datetime.now().isoformat()
            }
            
            # 调用AI服务进行流式分析
            async for chunk in self.unified_ai_service.analyze_stock_stream_with_prompt(prompt):
                yield {
                    "type": "analysis_content",
                    "content": chunk,
                    "timestamp": datetime.now().isoformat()
                }
            
            # 发送完成信号
            yield {
                "type": "analysis_complete",
                "message": f"热门股票分析完成，共分析 {len(stocks_data)} 只股票",
                "stock_count": len(stocks_data),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"热门股票流式分析失败: {e}")
            yield {
                "type": "analysis_error",
                "message": f"分析失败: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }

# 全局服务实例
hot_stocks_service = HotStocksService()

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
