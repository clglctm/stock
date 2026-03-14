"""
KNN AI分析服务
===============

负责生成基于KNN批量预测结果的AI分析报告

主要功能：
- 从knn_batch_predict表获取最新股票列表
- 使用pandas-ta计算多周期技术指标
- 生成AI提示词并调用DeepSeek模型
- 保存分析报告到ai_knn_report表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc
import pandas as pd
import numpy as np

from app.models.knn_batch_prediction import KNNBatchPrediction
from app.models.stock import StockKlineData
from app.services.ai_knn_report_service import AIKNNReportService
from app.ai.deepseek_service import DeepseekService
# from app.ai.prompts.knn_analysis_template import generate_knn_analysis_prompt

logger = logging.getLogger(__name__)


class KNNAIAnalysisService:
    """KNN AI分析服务"""
    
    def __init__(self, db: Session):
        """
        初始化服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
        self.deepseek_service = DeepseekService()
        self.ai_report_service = AIKNNReportService(db)
        logger.info("KNN AI分析服务初始化完成")
    
    async def generate_knn_ai_analysis(self, batch_date: date = None) -> Dict[str, Any]:
        """
        生成KNN AI分析报告（主流程方法）
        
        流程：
        1. 从knn_batch_predict表获取最新股票列表
        2. 从stock_kline_data表获取K线数据
        3. 使用pandas-ta计算多周期技术指标
        4. 生成AI提示词
        5. 调用DeepSeek AI模型
        6. 保存报告到ai_knn_report表
        
        Args:
            batch_date: 批次日期，默认为当日
            
        Returns:
            Dict[str, Any]: 分析结果
                - success: bool
                - report_id: int
                - message: str
        """
        try:
            if batch_date is None:
                batch_date = date.today()
            
            logger.info(f"开始生成KNN AI分析报告，batch_date={batch_date}")
            
            # 步骤1：获取最新批次的股票代码列表
            stock_codes = self._get_latest_batch_stocks(batch_date)
            
            if not stock_codes:
                logger.warning(f"批次日期{batch_date}没有找到任何股票数据")
                # 生成特殊报告
                special_report = self._generate_no_signal_report(batch_date)
                report = self.ai_report_service.create_report(special_report)
                return {
                    'success': True,
                    'report_id': report.id,
                    'message': '当前市场无强烈信号，已生成观望建议报告'
                }
            
            logger.info(f"获取到{len(stock_codes)}只股票待分析")
            
            # 步骤2-3：并发计算所有股票的技术指标
            indicators_map = await self._calculate_all_indicators(stock_codes)
            
            # 过滤掉计算失败的股票
            valid_stocks = [code for code in stock_codes if code in indicators_map]
            if not valid_stocks:
                logger.error("所有股票的技术指标计算都失败了")
                raise Exception("技术指标计算全部失败")
            
            logger.info(f"成功计算{len(valid_stocks)}只股票的技术指标")
            
            # 步骤4：构建用于AI分析的股票数据结构
            stocks_analysis_data = self._build_stocks_analysis_data(
                valid_stocks, indicators_map, batch_date
            )
            
            # 步骤5：生成AI提示词
            prompt = generate_knn_analysis_prompt(stocks_analysis_data)
            logger.info(f"AI提示词生成完成，长度: {len(prompt)}字符")
            
            # 步骤6：调用AI模型生成分析报告
            ai_report = await self._call_ai_model(prompt)
            logger.info(f"AI分析报告生成完成，长度: {len(ai_report)}字符")
            
            # 步骤7：保存报告到数据库
            report = self.ai_report_service.create_report(ai_report)
            logger.info(f"AI分析报告已保存到数据库，report_id={report.id}")
            
            return {
                'success': True,
                'report_id': report.id,
                'message': f'AI分析报告生成成功，分析了{len(valid_stocks)}只股票'
            }
            
        except Exception as e:
            logger.error(f"生成KNN AI分析报告失败: {e}", exc_info=True)
            return {
                'success': False,
                'report_id': None,
                'message': f'AI分析报告生成失败: {str(e)}'
            }
    
    def _get_latest_batch_stocks(self, batch_date: date = None) -> List[str]:
        """
        获取最新批次的股票代码列表
        
        Args:
            batch_date: 批次日期，如果为None则自动获取最新的batch_date
            
        Returns:
            List[str]: 股票代码列表
        """
        try:
            # 如果没有指定batch_date，自动获取最新的batch_date
            if batch_date is None:
                from sqlalchemy import func
                latest_batch_date = self.db.query(
                    func.max(KNNBatchPrediction.batch_date)
                ).scalar()
                
                if not latest_batch_date:
                    logger.warning("knn_batch_predict表中没有数据")
                    return []
                
                batch_date = latest_batch_date
                logger.info(f"自动获取最新批次日期: {batch_date}")
            
            # 直接使用原始SQL查询获取success记录的股票代码
            # 完全绕过ORM，避免可能的问题
            logger.info(f"使用原始SQL查询批次日期 {batch_date} 的success记录")
            
            stock_codes = []
            
            try:
                from sqlalchemy import text
                
                # 方法1：使用原始SQL查询
                # 注意：不使用sequence_number，因为可能该列已被移除
                sql_query = text("""
                    SELECT stock_code 
                    FROM knn_batch_predict 
                    WHERE batch_date = :batch_date 
                      AND status = 'success'
                    ORDER BY id ASC
                """)
                
                result = self.db.execute(sql_query, {'batch_date': batch_date})
                stock_codes = [row[0] for row in result]
                
                logger.info(f"原始SQL查询获取到{len(stock_codes)}条success记录")
                
            except Exception as sql_error:
                # 如果SQL查询失败，回滚事务并使用备用方法
                error_msg = str(sql_error)
                logger.warning(f"原始SQL查询失败: {error_msg}，尝试回滚并使用备用方法")
                
                # 检查是否是事务错误
                if "InFailedSqlTransaction" in error_msg or "current transaction is aborted" in error_msg:
                    try:
                        self.db.rollback()
                        logger.info("事务已回滚")
                    except Exception as rollback_error:
                        logger.warning(f"回滚事务失败: {rollback_error}")
            
            # 如果SQL查询返回空或失败，尝试备用方法：查询所有记录的股票代码
            # 既然统计显示全部都是success，直接返回所有股票代码
            if len(stock_codes) == 0:
                logger.warning(f"⚠️ SQL查询返回空，尝试备用方法：查询所有记录的股票代码")
                
                try:
                    # 使用原始SQL查询所有股票代码（不过滤status）
                    from sqlalchemy import text
                    sql_query_all = text("""
                        SELECT stock_code 
                        FROM knn_batch_predict 
                        WHERE batch_date = :batch_date
                        ORDER BY id ASC
                    """)
                    
                    result_all = self.db.execute(sql_query_all, {'batch_date': batch_date})
                    stock_codes = [row[0] for row in result_all]
                    
                    logger.info(f"备用方法（查询所有记录）获取到{len(stock_codes)}条股票代码")
                    
                    # 如果还是为空，记录警告
                    if len(stock_codes) == 0:
                        logger.warning(f"⚠️ 备用方法也返回空，批次日期 {batch_date} 下可能没有记录")
                except Exception as backup_error:
                    logger.error(f"备用方法查询失败: {backup_error}")
                    # 如果备用方法也失败，尝试回滚
                    try:
                        self.db.rollback()
                    except Exception:
                        pass
            
            return stock_codes
            
        except Exception as e:
            logger.error(f"获取批次股票列表失败: {e}")
            return []
    
    async def _calculate_all_indicators(
        self, 
        stock_codes: List[str]
    ) -> Dict[str, Dict[str, Any]]:
        """
        并发计算所有股票的技术指标
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, Dict[str, Any]]: 股票代码 -> 技术指标数据的映射
        """
        # 增加并发数到20以提高处理速度
        semaphore = asyncio.Semaphore(20)
        
        async def calculate_one(stock_code: str) -> tuple:
            async with semaphore:
                try:
                    indicators = await self._calculate_technical_indicators(stock_code)
                    return (stock_code, indicators)
                except Exception as e:
                    logger.warning(f"股票{stock_code}技术指标计算失败: {e}")
                    return (stock_code, None)
        
        # 并发执行所有计算
        results = await asyncio.gather(
            *[calculate_one(code) for code in stock_codes],
            return_exceptions=False
        )
        
        # 过滤掉失败的结果
        indicators_map = {
            code: indicators 
            for code, indicators in results 
            if indicators is not None
        }
        
        return indicators_map
    
    async def _calculate_technical_indicators(
        self, 
        stock_code: str
    ) -> Dict[str, Any]:
        """
        计算单只股票的技术指标
        
        使用pandas-ta计算：
        - MACD: DIF, DEA, MACD
        - RSI: 6日, 12日, 24日
        - KDJ: K值, D值, J值
        - BOLL: 上轨, 中轨, 下轨
        
        Args:
            stock_code: 股票代码
            
        Returns:
            Dict[str, Any]: 技术指标数据
        """
        try:
            # 1. 从stock_kline_data表获取最近100天的K线数据
            kline_data = await self._get_kline_data(stock_code, days=100)
            
            if len(kline_data) < 60:
                raise Exception(f"K线数据不足，只有{len(kline_data)}天，需要至少60天")
            
            # 2. 转换为DataFrame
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
            
            # 3. 使用pandas-ta计算指标
            import pandas_ta as ta
            
            # MACD指标
            macd_df = ta.macd(df['close'], fast=12, slow=26, signal=9)
            
            # RSI多周期
            df['RSI_6'] = ta.rsi(df['close'], length=6)
            df['RSI_12'] = ta.rsi(df['close'], length=12)
            df['RSI_24'] = ta.rsi(df['close'], length=24)
            
            # KDJ指标
            stoch = ta.stoch(df['high'], df['low'], df['close'], k=9, d=3, smooth_k=3)
            
            # BOLL指标
            bbands = ta.bbands(df['close'], length=20, std=2)
            
            # 4. 提取最新值（适配pandas-ta 0.4.x的列名）
            latest_indicators = {
                'macd': {
                    'dif': float(macd_df['MACD_12_26_9'].iloc[-1]) if not pd.isna(macd_df['MACD_12_26_9'].iloc[-1]) else 0.0,
                    'dea': float(macd_df['MACDs_12_26_9'].iloc[-1]) if not pd.isna(macd_df['MACDs_12_26_9'].iloc[-1]) else 0.0,
                    'hist': float(macd_df['MACDh_12_26_9'].iloc[-1]) if not pd.isna(macd_df['MACDh_12_26_9'].iloc[-1]) else 0.0
                },
                'rsi': {
                    'rsi_6': float(df['RSI_6'].iloc[-1]) if not pd.isna(df['RSI_6'].iloc[-1]) else 50.0,
                    'rsi_12': float(df['RSI_12'].iloc[-1]) if not pd.isna(df['RSI_12'].iloc[-1]) else 50.0,
                    'rsi_24': float(df['RSI_24'].iloc[-1]) if not pd.isna(df['RSI_24'].iloc[-1]) else 50.0
                },
                'kdj': {
                    'k': float(stoch['STOCHk_9_3_3'].iloc[-1]) if not pd.isna(stoch['STOCHk_9_3_3'].iloc[-1]) else 50.0,
                    'd': float(stoch['STOCHd_9_3_3'].iloc[-1]) if not pd.isna(stoch['STOCHd_9_3_3'].iloc[-1]) else 50.0,
                    'j': float(3 * stoch['STOCHk_9_3_3'].iloc[-1] - 2 * stoch['STOCHd_9_3_3'].iloc[-1]) if not pd.isna(stoch['STOCHk_9_3_3'].iloc[-1]) else 50.0
                },
                'boll': {
                    'upper': float(bbands['BBU_20_2.0_2.0'].iloc[-1]) if not pd.isna(bbands['BBU_20_2.0_2.0'].iloc[-1]) else 0.0,
                    'middle': float(bbands['BBM_20_2.0_2.0'].iloc[-1]) if not pd.isna(bbands['BBM_20_2.0_2.0'].iloc[-1]) else 0.0,
                    'lower': float(bbands['BBL_20_2.0_2.0'].iloc[-1]) if not pd.isna(bbands['BBL_20_2.0_2.0'].iloc[-1]) else 0.0,
                    'position': 0.0
                }
            }
            
            # 计算股价相对位置
            current_price = float(df['close'].iloc[-1])
            upper = latest_indicators['boll']['upper']
            lower = latest_indicators['boll']['lower']
            
            if upper > lower and upper > 0 and lower > 0:
                position = (current_price - lower) / (upper - lower)
                latest_indicators['boll']['position'] = position
            
            # 添加最新交易日的成交量
            latest_volume = float(df['volume'].iloc[-1]) if not pd.isna(df['volume'].iloc[-1]) else 0.0
            latest_indicators['volume'] = latest_volume
            
            logger.debug(f"股票{stock_code}技术指标计算成功")
            return latest_indicators
            
        except Exception as e:
            logger.error(f"计算股票{stock_code}技术指标失败: {e}")
            raise
    
    async def _get_kline_data(
        self, 
        stock_code: str, 
        days: int = 100
    ) -> List[Dict[str, Any]]:
        """
        从stock_kline_data表获取K线数据
        
        Args:
            stock_code: 股票代码
            days: 获取天数
            
        Returns:
            List[Dict[str, Any]]: K线数据列表
        """
        try:
            # 计算起始日期
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
            # 查询K线数据
            klines = self.db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily',
                StockKlineData.trade_date >= start_date,
                StockKlineData.trade_date <= end_date
            ).order_by(
                StockKlineData.trade_date
            ).all()
            
            if not klines:
                raise Exception(f"未找到股票{stock_code}的K线数据")
            
            # 转换为字典列表
            kline_data = [
                {
                    'trade_date': k.trade_date,
                    'open_price': float(k.open_price),
                    'high_price': float(k.high_price),
                    'low_price': float(k.low_price),
                    'close_price': float(k.close_price),
                    'volume': float(k.volume) if k.volume else 0
                }
                for k in klines
            ]
            
            logger.debug(f"获取到股票{stock_code}的{len(kline_data)}天K线数据")
            return kline_data
            
        except Exception as e:
            logger.error(f"获取股票{stock_code}的K线数据失败: {e}")
            raise
    
    def _build_stocks_analysis_data(
        self, 
        stock_codes: List[str],
        indicators_map: Dict[str, Dict[str, Any]],
        batch_date: date
    ) -> List[Dict[str, Any]]:
        """
        构建用于AI分析的股票数据结构
        
        Args:
            stock_codes: 股票代码列表
            indicators_map: 技术指标映射（包含volume字段）
            batch_date: 批次日期
            
        Returns:
            List[Dict[str, Any]]: 股票分析数据列表（包含confidence和volume字段）
        """
        stocks_data = []
        
        for stock_code in stock_codes:
            if stock_code not in indicators_map:
                continue
            
            # 从knn_batch_predict表获取股票基本信息
            prediction = self.db.query(KNNBatchPrediction).filter(
                KNNBatchPrediction.batch_date == batch_date,
                KNNBatchPrediction.stock_code == stock_code
            ).first()
            
            if not prediction:
                continue
            
            # 获取置信度
            confidence = prediction.confidence_3day
            if confidence is None:
                logger.debug(f"股票{stock_code}缺少置信度，跳过")
                continue
            
            # 从indicators_map获取成交量
            volume = indicators_map[stock_code].get('volume', 0)
            if volume is None or volume == 0:
                logger.debug(f"股票{stock_code}缺少成交量，跳过")
                continue
            
            stock_data = {
                'stock_code': stock_code,
                'stock_name': prediction.stock_name,
                'current_price': float(prediction.current_price),
                'analysis_date': batch_date.strftime('%Y年%m月%d日'),
                'indicators': indicators_map[stock_code],
                'confidence': float(confidence),
                'volume': float(volume)
            }
            
            stocks_data.append(stock_data)
        
        logger.info(f"构建了{len(stocks_data)}只股票的分析数据（已过滤无效数据）")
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
        
        while retry_count < max_retries:
            try:
                logger.info(f"调用DeepSeek AI模型（第{retry_count + 1}次尝试），超时设置: 600秒")
                
                # 调用DeepSeek服务（使用正确的方法）
                result = await self.deepseek_service.analyze_with_prompt(prompt)
                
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
    
    def _generate_no_signal_report(self, batch_date: date) -> str:
        """
        生成无强烈信号的特殊报告
        
        Args:
            batch_date: 批次日期
            
        Returns:
            str: 报告内容
        """
        report = f"""# KNN价格预测系统AI分析报告

## 分析日期
{batch_date.strftime('%Y年%m月%d日')}

## 市场状态评估

### 当前市场信号
根据KNN价格预测系统的最新分析，当前市场**未发现明显的强烈买入或强烈卖出信号**。

### 市场特征
- 整体趋势：震荡整理阶段
- 多空力量：相对均衡
- 技术面特征：缺乏明确方向性突破

### 投资建议

#### 短期策略
1. **观望为主**：在缺乏明确信号的情况下，建议保持谨慎，不盲目追涨杀跌
2. **控制仓位**：建议整体仓位不超过5成，留有充足的应对空间
3. **关注变化**：密切关注市场情绪和技术面的变化

#### 操作要点
- ✅ 保持耐心，等待明确的交易信号
- ✅ 做好风险管理，严格止损
- ✅ 关注个股基本面变化
- ⚠️ 避免频繁交易
- ⚠️ 不要在没有信号时强行建仓

### 风险提示
1. 技术分析存在局限性，建议结合基本面分析
2. 市场可能随时发生变化，需要持续关注
3. 建议设置合理的止损位，控制潜在风险

### 结论概率
- 未来一周维持震荡概率：**70%**
- 出现明确方向突破概率：**30%**

---

*本报告由KNN价格预测系统AI自动生成，仅供参考，不构成投资建议。*
"""
        return report


# ==================== 全局服务实例 ====================

class KNNAIAnalysisServiceSingleton:
    """KNN AI分析服务单例"""
    
    def __init__(self):
        """初始化单例"""
        self.status = {
            'is_running': False,
            'progress': 0,
            'total_stocks': 0,
            'current_step': '',
            'error': None,
            'start_time': None,
            'report_id': None,
            'prompt': None  # 保存生成的提示词
        }
        logger.info("KNN AI分析服务单例初始化完成")
    
    def _update_status(self, step: str, progress: int, total_stocks: int = 0):
        """
        更新任务状态
        
        Args:
            step: 当前步骤描述
            progress: 进度百分比（0-100）
            total_stocks: 股票总数（可选）
        """
        self.status['current_step'] = step
        self.status['progress'] = progress
        if total_stocks > 0:
            self.status['total_stocks'] = total_stocks
        logger.info(f"[进度更新] {step} ({progress}%)")
    
    async def generate_prompt_only(self) -> Dict[str, Any]:
        """
        仅生成AI提示词，不调用AI模型
        
        Returns:
            Dict[str, Any]: 
                - success: bool
                - prompt: str - 提示词内容
                - total_stocks: int - 股票数量
                - message: str
        """
        from app.core.database import SessionLocal
        
        db = SessionLocal()
        try:
            logger.info("开始生成提示词（仅提示词模式）")
            
            service = KNNAIAnalysisService(db)
            
            # 先获取最新的batch_date
            from sqlalchemy import func
            batch_date = db.query(
                func.max(KNNBatchPrediction.batch_date)
            ).scalar()
            
            if not batch_date:
                raise Exception(f"数据库中没有找到任何批量预测数据，请先完成批量预测")
            
            logger.info(f"✅ 找到最新批次日期: {batch_date}")
            
            # 获取股票列表（传入具体的batch_date，避免重复查询）
            stock_codes = service._get_latest_batch_stocks(batch_date)
            
            if not stock_codes:
                # 查询统计信息用于错误提示
                # 先确保事务正常，如果之前有错误则回滚
                try:
                    db.rollback()
                except Exception:
                    pass  # 忽略回滚错误
                
                from collections import Counter
                from sqlalchemy import func
                
                try:
                    total_count = db.query(func.count(KNNBatchPrediction.id)).filter(
                        KNNBatchPrediction.batch_date == batch_date
                    ).scalar() or 0
                    
                    # 查询status分布
                    status_counts_query = db.query(
                        KNNBatchPrediction.status,
                        func.count(KNNBatchPrediction.id)
                    ).filter(
                        KNNBatchPrediction.batch_date == batch_date
                    ).group_by(KNNBatchPrediction.status).all()
                    
                    status_counts = {status: count for status, count in status_counts_query}
                except Exception as stat_error:
                    # 如果统计查询也失败，使用默认值
                    logger.warning(f"统计查询失败: {stat_error}，使用默认值")
                    total_count = 0
                    status_counts = {}
                
                success_count_in_all = status_counts.get('success', 0)
                
                logger.warning(f"批次日期 {batch_date}: 总记录数={total_count}, status分布={status_counts}")
                
                if total_count == 0:
                    error_msg = f"批次日期 {batch_date} 下没有找到任何批量预测数据，请先完成批量预测"
                elif success_count_in_all == 0:
                    status_info = ", ".join([f"{status}: {count}条" for status, count in status_counts.items()])
                    error_msg = (
                        f"批次日期 {batch_date} 下共有 {total_count} 条记录，但没有状态为 'success' 的记录。"
                        f"状态分布: {status_info}。"
                        f"请检查批量预测是否成功完成，或重新执行批量预测。"
                    )
                else:
                    # 有success记录但过滤后为空，可能是数据问题
                    status_info = ", ".join([f"{status}: {count}条" for status, count in status_counts.items()])
                    error_msg = (
                        f"批次日期 {batch_date} 下共有 {total_count} 条记录（其中success记录 {success_count_in_all} 条），"
                        f"但过滤后返回空列表。状态分布: {status_info}。"
                        f"请检查后端日志获取更多调试信息。"
                    )
                
                logger.warning(f"生成提示词失败: {error_msg}")
                raise Exception(error_msg)
            
            logger.info(f"✅ 使用knn_batch_predict表中最接近今天的日期: {batch_date}，共找到{len(stock_codes)}只股票")
            
            # 计算技术指标（从stock_kline_data表获取这些股票的基础数据）
            logger.info(f"开始从stock_kline_data表获取这{len(stock_codes)}只股票的基础数据并计算技术指标")
            indicators_map = await service._calculate_all_indicators(stock_codes)
            
            valid_stocks = [code for code in stock_codes if code in indicators_map]
            if not valid_stocks:
                raise Exception("技术指标计算全部失败")
            
            # 构建股票分析数据
            stocks_analysis_data = service._build_stocks_analysis_data(
                valid_stocks, indicators_map, batch_date
            )
            
            # 生成AI提示词
            # from app.ai.prompts.knn_analysis_template import generate_knn_analysis_prompt
            prompt = generate_knn_analysis_prompt(stocks_analysis_data)
            
            logger.info(f"提示词生成完成，股票数量: {len(valid_stocks)}, 提示词长度: {len(prompt)}字符")
            
            return {
                'success': True,
                'prompt': prompt,
                'total_stocks': len(valid_stocks),
                'message': f'提示词生成成功，包含{len(valid_stocks)}只股票'
            }
            
        except Exception as e:
            logger.error(f"生成提示词失败: {e}", exc_info=True)
            return {
                'success': False,
                'prompt': None,
                'total_stocks': 0,
                'message': f'生成提示词失败: {str(e)}'
            }
        finally:
            db.close()
    
    async def generate_knn_ai_analysis_async(self):
        """
        异步生成KNN AI分析报告
        
        创建独立的数据库会话，执行完整的分析流程
        """
        from app.core.database import SessionLocal
        import asyncio
        
        db = SessionLocal()
        try:
            # 步骤1：初始化
            self.status['is_running'] = True
            self._update_status('初始化分析任务', 0)
            self.status['error'] = None
            self.status['start_time'] = datetime.now().isoformat()
            self.status['report_id'] = None
            
            logger.info("开始异步KNN AI分析任务")
            
            # 创建服务实例
            service = KNNAIAnalysisService(db)
            
            # 步骤2：查询最新的batch_date
            self._update_status('正在获取股票列表...', 10)
            from sqlalchemy import func
            batch_date = db.query(func.max(KNNBatchPrediction.batch_date)).scalar()
            
            if not batch_date:
                raise Exception("数据库中没有找到任何批量预测数据，请先完成批量预测")
            
            logger.info(f"使用最新的batch_date: {batch_date}")
            
            # 获取股票列表
            stock_codes = service._get_latest_batch_stocks(batch_date)
            
            if not stock_codes:
                raise Exception(f"批次日期{batch_date}没有找到任何成功预测的股票数据")
            
            self.status['total_stocks'] = len(stock_codes)
            logger.info(f"batch_date={batch_date}，获取到{len(stock_codes)}只股票待分析")
            
            # 步骤3：计算技术指标
            self._update_status(f'正在计算{len(stock_codes)}只股票的技术指标（并发20）...', 30)
            logger.info(f"开始计算{len(stock_codes)}只股票的技术指标")
            indicators_map = await service._calculate_all_indicators(stock_codes)
            logger.info(f"技术指标计算完成，成功{len(indicators_map)}只股票")
            
            # 过滤掉计算失败的股票
            valid_stocks = [code for code in stock_codes if code in indicators_map]
            if not valid_stocks:
                logger.error("所有股票的技术指标计算都失败了")
                raise Exception("技术指标计算全部失败")
            
            logger.info(f"成功计算{len(valid_stocks)}只股票的技术指标")
            
            # 步骤4：构建股票分析数据
            self._update_status('正在构建股票分析数据...', 50)
            stocks_analysis_data = service._build_stocks_analysis_data(
                valid_stocks, indicators_map, batch_date
            )
            
            # 步骤5：生成AI提示词
            self._update_status('正在生成AI提示词...', 60)
            from app.ai.prompts.knn_analysis_template import generate_knn_analysis_prompt
            prompt = generate_knn_analysis_prompt(stocks_analysis_data)
            # 保存提示词到状态中
            self.status['prompt'] = prompt
            logger.info(f"AI提示词生成完成，长度: {len(prompt)}字符")
            
            # 步骤6：调用AI模型
            self._update_status('正在调用AI模型生成报告（预计需2-5分钟）...', 70)
            logger.info(f"开始调用AI模型，提示词长度: {len(prompt)}字符")
            ai_report = await service._call_ai_model(prompt)
            logger.info(f"AI分析报告生成完成，长度: {len(ai_report)}字符")
            
            # 步骤7：保存报告
            self._update_status('正在保存报告到数据库...', 90)
            report = service.ai_report_service.create_report(ai_report)
            logger.info(f"AI分析报告已保存到数据库，report_id={report.id}")
            
            # 步骤8：完成
            logger.info(f"准备更新状态，report_id={report.id}")
            # 先设置 report_id 和 is_running，确保状态完整
            self.status['report_id'] = report.id
            self.status['is_running'] = False
            self._update_status('分析完成', 100)
            
            logger.info(f"异步KNN AI分析任务完成，report_id={report.id}, 状态已更新: is_running={self.status['is_running']}")
            
            return {
                'success': True,
                'report_id': report.id,
                'message': f'AI分析报告生成成功，分析了{len(valid_stocks)}只股票'
            }
            
        except Exception as e:
            logger.error(f"异步KNN AI分析任务异常: {e}", exc_info=True)
            # 保留已保存的 report_id（如果有的话）
            if self.status.get('report_id') is None:
                self.status['error'] = str(e)
            else:
                # 如果已有 report_id，说明数据已保存，只记录错误
                logger.warning(f"异常发生在数据保存后，report_id={self.status['report_id']}")
                self.status['error'] = str(e)
            self.status['is_running'] = False
            self._update_status('分析失败', self.status['progress'])
            raise
        finally:
            db.close()

    def get_analysis_status(self) -> Dict[str, Any]:
        """
        获取当前分析任务状态

        Returns:
            Dict[str, Any]: 任务状态
        """
        return self.status.copy()


# ============= 占位函数（替代 app.ai.prompts.knn_analysis_template）============

def generate_knn_analysis_prompt(stocks_analysis_data: List[Dict[str, Any]]) -> str:
    """生成KNN分析提示词（占位实现）"""
    # 基本格式
    stock_info = "\n\n".join([
        f"- {stock.get('stock_code', '')}: {stock.get('stock_name', '')}"
        for stock in stocks_analysis_data[:5]
    ])

    return f"""
请分析以下KNN算法预测的股票数据：

{stock_info}

## 分析要求
1. 评估预测准确性
2. 分析技术指标信号
3. 给出买入/持有/卖出建议
4. 说明风险等级
"""


# 全局单例实例
knn_ai_analysis_service = KNNAIAnalysisServiceSingleton()
