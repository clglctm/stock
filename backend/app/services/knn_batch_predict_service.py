"""
KNN批量预测服务
================

负责执行Magic_sort股票的批量KNN预测，并管理预测结果。

主要功能：
- 执行批量预测：对所有Magic_sort股票进行1/2/3天预测
- 智能优先级：按股票代码排序，优先预测重要股票
- 并发控制：使用信号量限制并发数，避免资源耗尽
- 结果管理：保存、查询和验证预测结果

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, and_, or_, desc, insert
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models.knn_batch_prediction import KNNBatchPrediction
from app.models.financial import MagicSort
# 导入新 KNN 模块 (knn_new)
from app.services.knn_new.knn_engine import get_knn_engine, PredictionRequest, PredictionStatus
from app.services.knn_new.features.core_features import CoreFeatureCalculator
from app.services.knn_new.model_registry import ModelType
import numpy as np
import pandas as pd

# 自定义异常类（替代已删除的 InsufficientSampleError）
class InsufficientSampleError(Exception):
    """样本不足异常"""
    pass
from app.services.kline_cache_service import kline_cache_service  # 新增：K线缓存服务
from app.core.exceptions import DataSourceError
from app.core.database import SessionLocal
from app.utils.trading_calendar import get_valid_trading_days, count_trading_days_between

logger = logging.getLogger(__name__)


class KNNBatchPredictService:
    """KNN批量预测服务"""

    def __init__(self, use_hybrid: bool = False):
        # 性能优化：从5提升到12并发数（从performance_config读取）
        try:
            from app.core.performance_config import performance_config
            self.max_concurrent = performance_config.max_concurrent
            self.use_process_pool = performance_config.use_process_pool
        except Exception:
            self.max_concurrent = 12  # 默认值
            self.use_process_pool = False  # 默认使用asyncio

        self.use_hybrid = use_hybrid  # 是否使用混合集成服务

        # 批量保存器（性能优化）
        self.batch_save_enabled = True
        self.batch_save_size = 100  # 每100条批量提交一次
        self.pending_saves = []  # 待保存的预测结果
        self.save_lock = asyncio.Lock()

        # 进度跟踪
        self.prediction_progress = {
            'is_running': False,
            'total': 0,
            'current': 0,
            'current_stock': '',
            'success_count': 0,
            'failed_count': 0,
            'start_time': None
        }
        logger.info(f"KNN批量预测服务初始化完成 (use_hybrid={use_hybrid}, max_concurrent={self.max_concurrent})")
    
    async def execute_batch_prediction(
        self,
        db: Session,
        force: bool = False,
        use_hybrid: bool = False
    ) -> Dict[str, Any]:
        """
        执行批量预测

        Args:
            db: 数据库会话（将被忽略，使用独立的数据库会话）
            force: 是否强制重新预测（True=手动触发，False=系统自动）
                  注意：强制模式下会清空knn_batch_predict表的所有历史数据
            use_hybrid: 是否使用混合集成服务（默认False使用增强KNN服务）
                  True=使用KNN+Transformer+TCN混合集成服务
                  False=使用增强KNN服务（默认，向后兼容）

        Returns:
            Dict[str, Any]: 预测统计信息
                - total: 总股票数
                - success: 成功数
                - failed: 失败数
                - batch_date: 批次日期
        """
        # 创建独立的数据库会话，避免事务冲突
        independent_db = SessionLocal()
        try:
            batch_date = date.today()
            logger.info(f"开始批量预测: batch_date={batch_date}, force={force}")
            
            # 初始化进度（is_running 将在获取股票列表后设为 True，total 也在那时更新）
            self.prediction_progress = {
                'is_running': False,  # 修复 1: 初始为 False，避免 shell 脚本过早打印进度
                'total': 0,
                'current': 0,
                'current_stock': '',
                'success_count': 0,
                'failed_count': 0,
                'skipped_count': 0,
                'saved_count': 0,
                'filtered_count': 0,
                'start_time': datetime.now().isoformat()
            }
            
            # 如果不是强制模式，检查是否已完成
            if not force:
                existing_count = independent_db.query(KNNBatchPrediction).filter(
                    KNNBatchPrediction.batch_date == batch_date
                ).count()
                
                if existing_count > 0:
                    logger.info(f"当日批量预测已存在{existing_count}条记录，跳过执行")
                    # 更新进度显示
                    self.prediction_progress['total'] = existing_count
                    self.prediction_progress['is_running'] = False
                    self.prediction_progress['success_count'] = existing_count
                    return {
                        'total': existing_count,
                        'success': existing_count,
                        'failed': 0,
                        'batch_date': batch_date.isoformat(),
                        'skipped': True
                    }
            else:
                # 强制模式：清空所有历史数据
                batch_date = date.today()
                
                # 记录清空前的总数
                total_before = independent_db.query(KNNBatchPrediction).count()
                
                # 删除所有历史预测数据
                deleted = independent_db.query(KNNBatchPrediction).delete()
                independent_db.commit()
                
                logger.info(f"强制模式：清空knn_batch_predict表所有历史数据，删除{deleted}条记录（共{total_before}条）")
            
            # 获取 stocks 表中的股票列表（权威来源，包含所有有效 A 股）
            from app.models.stock import Stock

            # 查询 stocks 表中所有股票代码
            stock_list = independent_db.query(Stock.code, Stock.name).all()
            stock_codes = [stock.code for stock in stock_list]

            logger.info(f"从 stocks 表获取到{len(stock_codes)}只股票")

            # 跳过无意义的指数代码（用户指定）
            # 支持多种写法：如 sh000001 / sz399001 / 399001 / 1A0001 / 1B0300 等
            skip_index_set = {"1A0001", "399001", "399006", "1B0300"}

            def normalize_base(code: str) -> str:
                if not code:
                    return ""
                c = str(code).strip()
                c_lower = c.lower()
                # 处理前缀 sh/sz
                if c_lower.startswith("sh") or c_lower.startswith("sz"):
                    c = c[2:]
                # 处理带点的形式 000001.SH / 000300.SH
                if "." in c:
                    parts = c.split(".")
                    if parts:
                        c = parts[0]
                return c.upper()

            before_count = len(stock_codes)
            stock_codes = [c for c in stock_codes if normalize_base(c) not in skip_index_set]
            skipped_count = before_count - len(stock_codes)
            if skipped_count > 0:
                logger.info(f"根据配置跳过{skipped_count}个指数代码的预测（已排除：{', '.join(sorted(list(skip_index_set)))}）")
            else:
                logger.info(f"指数代码过滤完成：保留{len(stock_codes)}只股票")

            # 性能优化：股票筛选（只预测高价值股票）
            try:
                from app.core.performance_config import performance_config
                top_n = performance_config.top_n_stocks
                if top_n is not None and top_n > 0 and len(stock_codes) > top_n:
                    # 按 MagicSort 分数筛选前 N 只股票
                    logger.info(f"启用股票筛选：从{len(stock_codes)}只筛选前{top_n}只")

                    # 查询 MagicSort 分数
                    magic_sort_list = independent_db.query(MagicSort).filter(
                        MagicSort.stock_code.in_(stock_codes)
                    ).order_by(MagicSort.magic_score.asc()).limit(top_n).all()

                    filtered_codes = [magic.stock_code for magic in magic_sort_list]
                    filtered_count = len(stock_codes) - len(filtered_codes)

                    stock_codes = filtered_codes
                    logger.info(f"股票筛选完成：保留{len(stock_codes)}只，跳过{filtered_count}只（基于 MagicSort 分数）")
            except Exception as e:
                logger.debug(f"股票筛选跳过：{e}")

            if not stock_codes:
                logger.warning("stocks 表中没有股票数据")
                return {
                    'total': 0,
                    'success': 0,
                    'failed': 0,
                    'batch_date': batch_date.isoformat(),
                    'error': 'stocks 表中没有股票数据'
                }
            
            self.prediction_progress["total"] = len(stock_codes)  # 立即更新总数，让 shell 脚本能正确显示进度
            self.prediction_progress['is_running'] = True  # 修复 1: 股票列表获取完成，开始预测
            logger.info(f"从 stocks 表获取到{len(stock_codes)}只股票，开始 KNN 集成学习算法预测")
            print(f"[KNN] 初始化中（{len(stock_codes)}只股票）...")

            # 批量查询股票名称映射（优化性能，减少数据库查询）
            from app.models.stock import Stock

            # 1. 批量查询stocks表，构建股票名称映射字典
            stock_name_map = {}
            try:
                print(f"[KNN] 正在查询股票名称...")
                stock_list = independent_db.query(Stock.code, Stock.name).filter(
                    Stock.code.in_(stock_codes)
                ).all()
                stock_name_map = {stock.code: stock.name for stock in stock_list if stock.name}
                logger.debug(f"批量查询stocks表，获取到{len(stock_name_map)}个股票名称")
            except Exception as e:
                logger.warning(f"批量查询stocks表失败: {e}，将使用默认名称")
            
            # 2. 批量查询MagicSort表，构建MagicSort信息映射字典
            magic_sort_map = {}
            try:
                magic_sort_list = independent_db.query(MagicSort).filter(
                    MagicSort.stock_code.in_(stock_codes)
                ).all()
                magic_sort_map = {
                    magic.stock_code: {
                        'stock_name': magic.stock_name,
                        'magic_score': magic.magic_score,
                        'roc_rank': magic.roc_rank,
                        'roe_rank': magic.roe_rank
                    }
                    for magic in magic_sort_list
                }
                logger.debug(f"批量查询MagicSort表，获取到{len(magic_sort_map)}条记录")
            except Exception as e:
                logger.warning(f"批量查询MagicSort表失败: {e}")
            
            # 3. 常见指数代码名称映射
            INDEX_NAME_MAP = {
                'sh000001': '上证指数',
                'sz399001': '深证成指',
                'sh000300': '沪深300',
                'sz399006': '创业板指'
            }
            
            # 构建股票信息列表（模拟MagicSort结构）
            magic_stocks = []
            for i, stock_code in enumerate(stock_codes):
                # 优先级1: 从MagicSort表获取（如果存在）
                if stock_code in magic_sort_map:
                    magic_info = magic_sort_map[stock_code]
                    stock_name = magic_info['stock_name']
                    magic_score = magic_info['magic_score']
                    roc_rank = magic_info['roc_rank']
                    roe_rank = magic_info['roe_rank']
                else:
                    # 优先级2: 从stocks表映射获取
                    if stock_code in stock_name_map:
                        stock_name = stock_name_map[stock_code]
                    # 优先级3: 从指数代码映射获取
                    elif stock_code in INDEX_NAME_MAP:
                        stock_name = INDEX_NAME_MAP[stock_code]
                    # 优先级4: 使用默认名称（静默处理，不记录警告）
                    else:
                        stock_name = f"股票{stock_code}"

                    magic_score = i + 1
                    roc_rank = 0
                    roe_rank = 0

                # 创建MagicSort对象（用于兼容现有预测逻辑）
                magic_stock = MagicSort(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    magic_score=magic_score,
                    roc_rank=roc_rank,
                    roe_rank=roe_rank,
                    sequence_number=i + 1
                )
                magic_stocks.append(magic_stock)

            # 性能优化：批量预加载K线数据
            try:
                cache_stats_before = kline_cache_service.get_cache_stats()
                logger.info(f"预加载K线数据前缓存状态: {cache_stats_before}")
                print(f"[KNN] 正在预加载K线数据（{len(stock_codes)}只股票，预计需要30-60秒）...")

                import time
                preload_start = time.time()

                # 预加载所有股票的K线数据（取最长预测天数）
                # _accurate_check_sample_count 需要 800 天数据，设置 1000 天提供缓冲
                max_lookback_days = 1000  # 调整到1000天以满足样本检查的800天要求
                await kline_cache_service.preload_all_kline_data(
                    stock_codes=stock_codes,
                    lookback_days=max_lookback_days,
                    db=independent_db
                )

                preload_elapsed = time.time() - preload_start
                cache_stats_after = kline_cache_service.get_cache_stats()
                logger.info(f"预加载K线数据后缓存状态: {cache_stats_after}")
                print(f"[KNN] K线数据预加载完成（耗时{preload_elapsed:.1f}秒）")
            except Exception as e:
                logger.warning(f"预加载K线数据失败: {e}，将逐个查询")
                print(f"[KNN] K线数据预加载失败: {e}")

            # 预加载交易日历（避免在处理第一只股票时因网络请求卡住）
            try:
                from app.utils.trading_calendar import get_trading_calendar
                print(f"[KNN] 正在预加载交易日历...")
                logger.info("预加载交易日历...")
                calendar = get_trading_calendar()
                if calendar is not None:
                    logger.info(f"交易日历预加载成功，共{len(calendar)}个交易日")
                    print(f"[KNN] 交易日历预加载完成")
                else:
                    logger.warning("交易日历预加载失败，将在处理股票时逐个获取")
                    print(f"[KNN] 交易日历预加载失败")
            except Exception as e:
                logger.warning(f"预加载交易日历失败: {e}，将在处理股票时逐个获取")
                print(f"[KNN] 交易日历预加载失败: {e}")

            # 更新总数
            self.prediction_progress['total'] = len(magic_stocks)

            # 日志输出：开始预测
            logger.info(f"开始 KNN 批量预测：总共{len(magic_stocks)}只股票")
            print(f"[KNN] 股票列表构建完成：总共{len(magic_stocks)}只股票，开始预测...")

            # 智能优先级并发预测
            results = await self._predict_with_priority(magic_stocks, independent_db)

            # 统计结果
            success_count = sum(1 for r in results if r.get('status') == 'success')
            failed_count = len(results) - success_count

            logger.info(f"批量预测完成: 成功{success_count}/{len(results)}, 失败{failed_count}")

            # 性能优化：完成批量保存（保存剩余的待保存数据）
            if self.batch_save_enabled:
                await self.finalize_batch_save(independent_db)

            # 记录预测完成后的数据统计
            total_after = independent_db.query(KNNBatchPrediction).count()
            logger.info(f"批量预测完成后: knn_batch_predict表共有{total_after}条预测记录")

            # 标记完成
            self.prediction_progress['is_running'] = False
            self.prediction_progress['success_count'] = success_count
            self.prediction_progress['failed_count'] = failed_count
            
            return {
                'total': len(results),
                'success': success_count,
                'failed': failed_count,
                'saved_count': self.prediction_progress['saved_count'],
                'batch_date': batch_date.isoformat(),
                'results': results
            }
            
        except Exception as e:
            logger.error(f"批量预测失败: {e}")
            # 标记失败
            self.prediction_progress['is_running'] = False
            raise DataSourceError("knn_batch_predict", f"批量预测失败: {e}")
        finally:
            independent_db.close()
    
    def _get_current_trade_date(
        self,
        stock_code: str,
        pred_result: Optional[Dict[str, Any]] = None,
        db: Optional[Session] = None
    ) -> Optional[date]:
        """
        获取当前价格所在的交易日期
        
        优先从预测结果中提取，如果失败则查询数据库
        
        Args:
            stock_code: 股票代码
            pred_result: 预测结果字典（可选）
            db: 数据库会话（可选）
            
        Returns:
            date: 当前交易日期，如果无法获取返回None
        """
        from datetime import datetime
        
        # 方案1: 优先从预测结果提取
        if pred_result:
            try:
                # 检查data_quality中的latest_data_date
                if 'data_quality' in pred_result and 'latest_data_date' in pred_result['data_quality']:
                    date_str = pred_result['data_quality']['latest_data_date']
                    if date_str:
                        if isinstance(date_str, str):
                            return datetime.strptime(date_str, '%Y-%m-%d').date()
                        elif hasattr(date_str, 'date'):
                            return date_str.date() if hasattr(date_str, 'date') else date_str
                        elif hasattr(date_str, 'strftime'):
                            # 已经是date对象
                            return date_str
            except Exception as e:
                logger.debug(f"从预测结果提取交易日期失败: {e}")
        
        # 方案2: 降级查询数据库
        if db:
            try:
                from app.models.stock import StockKlineData
                latest_kline = db.query(StockKlineData.trade_date).filter(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == 'daily'
                ).order_by(StockKlineData.trade_date.desc()).first()
                
                if latest_kline:
                    return latest_kline[0]
            except Exception as e:
                logger.debug(f"从数据库查询交易日期失败: {e}")
        
        return None
    
    async def _predict_with_priority(
        self,
        magic_stocks: List[MagicSort],
        db: Session
    ) -> List[Dict[str, Any]]:
        """
        智能优先级并发预测（支持进程池模式）

        进程池模式：使用multiprocessing.ProcessPoolExecutor，每个进程处理一只股票
        asyncio模式：使用信号量限制并发数

        Args:
            magic_stocks: Magic_sort股票列表（已排序）
            db: 数据库会话（用于保存结果）

        Returns:
            List[Dict[str, Any]]: 预测结果列表
        """
        # 性能优化：进程池模式（CPU密集型任务）
        if self.use_process_pool:
            logger.info("使用进程池模式进行批量预测")
            from app.services.knn.process_pool_helper import ProcessPoolPredictor

            # 准备股票列表
            stocks = [(stock.stock_code, stock.stock_name) for stock in magic_stocks]

            # 创建进程池预测器
            predictor = ProcessPoolPredictor(max_workers=self.max_concurrent)

            # 准备配置
            try:
                from app.core.performance_config import performance_config
                config = {
                    'use_feature_selection': True,
                    'n_features': performance_config.n_features
                }
            except Exception:
                config = {'use_feature_selection': True, 'n_features': 30}

            # 使用进程池预测（同步版本，因为进程池本身就是异步的）
            results = predictor.predict_batch_sync(
                stocks=stocks,
                prediction_days=3,
                config=config
            )

            # 保存结果到数据库
            batch_date = date.today()
            for result in results:
                if result.get('status') == 'success':
                    if self.batch_save_enabled:
                        await self.add_to_batch_save(db, result, batch_date)
                    else:
                        await self.save_prediction_result(db, result, batch_date)

            return results

        # asyncio模式（原有逻辑）
        semaphore = asyncio.Semaphore(self.max_concurrent)
        batch_date = date.today()
        
        async def predict_one_stock(stock: MagicSort) -> Dict[str, Any]:
            async with semaphore:
                # 为每个股票创建独立的数据库会话
                stock_db = SessionLocal()
                try:
                    # 更新当前进度
                    self.prediction_progress['current_stock'] = f"{stock.stock_code} {stock.stock_name}"
                    logger.debug(f"预测股票: {stock.stock_code} {stock.stock_name}")
                    
                    # 规则一：近5日不连续则跳过本次预测
                    # 先查询最近交易日期，供后续检查使用
                    from app.models.stock import StockKlineData as SKD
                    recent_rows = stock_db.query(SKD.trade_date).filter(
                        and_(
                            SKD.stock_code == stock.stock_code,
                            SKD.period == 'daily'
                        )
                    ).order_by(SKD.trade_date.desc()).limit(6).all()

                    recent_dates = [r[0] for r in recent_rows] if recent_rows else []
                    
                    try:
                        if len(recent_dates) < 5:
                            logger.warning(f"跳过股票{stock.stock_code}: 近5个交易日数据不足 ({len(recent_dates)}天)")
                            self.prediction_progress['current'] += 1
                            self.prediction_progress['failed_count'] += 1
                            return {
                                'stock_code': stock.stock_code,
                                'stock_name': stock.stock_name,
                                'status': 'skipped',
                                'error_message': f"近5个交易日数据不足: {len(recent_dates)}天"
                            }

                        # 计算相邻记录的日期间隔（按升序）
                        recent_dates_sorted = sorted(recent_dates[:5])
                        max_missing_trading_days = 0
                        max_calendar_days = 0  # 用于降级判断
                        trading_calendar_available = True  # 交易日历是否可用

                        for i in range(1, len(recent_dates_sorted)):
                            start_date = recent_dates_sorted[i-1]
                            end_date = recent_dates_sorted[i]
                            
                            # 计算日历天数（用于降级判断）
                            calendar_delta = (end_date - start_date).days
                            if calendar_delta > max_calendar_days:
                                max_calendar_days = calendar_delta
                            
                            # 优先使用交易日数量判断
                            if trading_calendar_available:
                                try:
                                    missing_trading_days = count_trading_days_between(start_date, end_date)
                                    if missing_trading_days == -1:
                                        # 交易日历获取失败，使用降级策略
                                        trading_calendar_available = False
                                        logger.debug(f"股票{stock.stock_code}: 交易日历获取失败，降级为日历天数判断")
                                    else:
                                        if missing_trading_days > max_missing_trading_days:
                                            max_missing_trading_days = missing_trading_days
                                except Exception as trading_cal_error:
                                    # 交易日历不可用，降级为日历天数判断
                                    trading_calendar_available = False
                                    logger.debug(f"股票{stock.stock_code}: 交易日历不可用，使用日历天数判断: {trading_cal_error}")

                        # 判断是否不连续
                        is_discontinuous = False
                        error_message = ""

                        if trading_calendar_available and max_missing_trading_days > 0:
                            # 使用交易日数量判断（优先）
                            if max_missing_trading_days > 2:
                                is_discontinuous = True
                                error_message = f"近5日不连续: 最大缺失交易日={max_missing_trading_days}个"
                        elif not trading_calendar_available and max_calendar_days > 0:
                            # 降级：使用日历天数判断（交易日历不可用时）
                            if max_calendar_days > 7:
                                is_discontinuous = True
                                error_message = f"近5日不连续: 最大间隔={max_calendar_days}天（交易日历不可用，使用日历天数）"

                        if is_discontinuous:
                            logger.warning(f"跳过股票{stock.stock_code}: {error_message}")
                            self.prediction_progress['current'] += 1
                            self.prediction_progress['failed_count'] += 1
                            return {
                                'stock_code': stock.stock_code,
                                'stock_name': stock.stock_name,
                                'status': 'skipped',
                                'error_message': error_message
                            }
                    except Exception as continuity_error:
                        # 连续性检查失败不应中断整体，记录调试信息后继续走后续检查                                                                              
                        logger.debug(f"连续性检查失败 {stock.stock_code}: {continuity_error}")                                                                  

                                        # 新增：最新交易日数据检查
                    # 要求：股票的最新交易日期必须是最新交易日（今天，如果是交易日）或前一个交易日（不包括周末和节假日）
                    # 注意：此检查使用上面查询得到的recent_dates，如果没有数据则跳过此检查
                    if recent_dates:
                        try:
                            # 获取最新交易日和前一个交易日
                            latest_trading_day, previous_trading_day = get_valid_trading_days()
                            
                            # 获取股票的最新交易日期（recent_dates[0]是最新的日期，因为按降序排序）
                            stock_latest_date = recent_dates[0]
                        
                            if latest_trading_day and previous_trading_day:
                                # 检查股票的最新交易日期是否满足条件
                                if stock_latest_date != latest_trading_day and stock_latest_date != previous_trading_day:
                                    logger.warning(
                                        f"股票{stock.stock_code}数据新鲜度检查不通过：最新数据日期={stock_latest_date}, "
                                        f"最新交易日={latest_trading_day}, 前一个交易日={previous_trading_day}"
                                    )
                                    self.prediction_progress['current'] += 1
                                    self.prediction_progress['failed_count'] += 1
                                    return {
                                        'stock_code': stock.stock_code,
                                        'stock_name': stock.stock_name,
                                        'status': 'skipped',
                                        'error_message': (
                                            f"股票最新交易日期 ({stock_latest_date}) 不等于最新交易日 ({latest_trading_day}) "
                                            f"或前一个交易日{previous_trading_day}"
                                        )
                                    }
                                else:
                                    logger.debug(
                                        f"股票{stock.stock_code}数据新鲜度检查通过: "
                                        f"最新数据日期={stock_latest_date}, "
                                        f"最新交易日={latest_trading_day}, "
                                        f"前一个交易日={previous_trading_day}"
                                    )
                            elif not latest_trading_day or not previous_trading_day:
                                # 交易日历获取失败，记录警告但继续后续流程（容错处理）
                                logger.warning(
                                    f"股票{stock.stock_code}: 无法获取有效交易日 "
                                    f"(最新交易日={latest_trading_day}, 前一个交易日={previous_trading_day}), "
                                                                        f"跳过该检查，继续后续流程"
                                )
                        except Exception as trading_calendar_error:
                            # 交易日历检查失败不应中断整体流程，记录警告后继续（容错处理）
                            logger.warning(
                                f"交易日历检查失败 {stock.stock_code}: {trading_calendar_error}, "
                                f"跳过该检查，继续后续流程"
                            )

                    # 预测前准确检查样本数量（预防层：提前跳过样本不足的股票）
                    # 使用简化样本检查：直接查询数据库中的 K 线数据条数
                    try:
                        from app.models.stock import StockKlineData as SKD
                        sample_count = stock_db.query(SKD).filter(
                            and_(
                                SKD.stock_code == stock.stock_code,
                                SKD.period == 'daily'
                            )
                        ).count()

                        # 最少需要 200 天数据用于训练
                        minimum_samples = 200

                        if sample_count < minimum_samples:
                            # 静默跳过，只更新计数
                            self.prediction_progress['current'] += 1
                            self.prediction_progress['skipped_count'] = self.prediction_progress.get('skipped_count', 0) + 1
                            return {
                                'stock_code': stock.stock_code,
                                'stock_name': stock.stock_name,
                                'status': 'skipped',
                                'skip_reason': f'训练样本不足 ({sample_count}/{minimum_samples})'
                            }

                        logger.debug(f"样本检查通过：{stock.stock_code}, 可用样本={sample_count}")
                    except Exception as sample_error:
                        logger.debug(f"样本检查失败 {stock.stock_code}: {sample_error}")
                    
                    # 样本数检查通过，继续预测流程
                    
                    # 预测1天、2天、3天 - 每个预测都使用独立的数据库会话
                    predictions = await asyncio.gather(
                        self._predict_with_independent_session(
                            stock.stock_code, stock.stock_name, 1, stock_db
                        ),
                        self._predict_with_independent_session(
                            stock.stock_code, stock.stock_name, 2, stock_db
                        ),
                        self._predict_with_independent_session(
                            stock.stock_code, stock.stock_name, 3, stock_db
                        ),
                        return_exceptions=True
                    )
                    
                    # 检查是否有异常
                    for i, pred in enumerate(predictions):
                        if isinstance(pred, Exception):
                            logger.error(f"股票{stock.stock_code}的{[1,2,3][i]}天预测失败: {pred}")
                            raise pred
                    
                    pred_1day, pred_2day, pred_3day = predictions
                    
                    # 获取当前交易日期（优先从预测结果提取）
                    current_trade_date = self._get_current_trade_date(
                        stock.stock_code,
                        pred_result=pred_3day,
                        db=db
                    )
                    
                    # 生成操作建议
                    from app.utils.recommendationEngine import generate_recommendation, get_recommendation_color
                    # 统一单位：generate_recommendation 接受百分数（5 表示 5%）；predicted_change_percent 为小数
                    percent_for_reco = float(pred_3day.get('predicted_change_percent', 0)) * 100.0
                    confidence_for_reco = float(pred_3day.get('confidence_score', 0))

                    # 波动自适应：用近20日日收益率标准差作为ATR%的替代
                    volatility_pct = 0.0
                    try:
                        from sqlalchemy import text as _text
                        vol_rows = db.execute(_text(
                            """
                            SELECT close_price FROM stock_kline_data
                            WHERE stock_code = :code AND period = 'daily'
                            ORDER BY trade_date DESC LIMIT 20
                            """
                        ), { 'code': stock.stock_code }).fetchall()
                        closes = [float(r[0]) for r in vol_rows][::-1]
                        if len(closes) >= 2:
                            rets = []
                            prev = closes[0]
                            for c in closes[1:]:
                                if prev > 0:
                                    rets.append((c - prev) / prev)
                                prev = c
                            if rets:
                                import math
                                mean = sum(rets) / len(rets)
                                var = sum((x - mean) ** 2 for x in rets) / len(rets)
                                std = math.sqrt(var)
                                volatility_pct = std * 100.0
                    except Exception as _e:
                        logger.debug(f"计算波动阈值失败: {_e}")

                    # winsorize/clip 去极值（±15%），自适应修正
                    cleaned_change = max(min(percent_for_reco, 15.0), -15.0)
                    effective_change = cleaned_change - 0.5 * volatility_pct

                    # 固化强烈买入/谨慎强烈买入规则：
                    # - 强烈买入：预测涨幅 > 5% 且 置信度 ≥ 60%
                    # - 谨慎强烈买入：预测涨幅 > 5% 且 置信度 < 60%
                    # 其余区间维持原 buy/hold/sell 规则（使用默认阈值：5/2/-2/-5 与 60%谨慎）
                    if percent_for_reco > 5.0:
                        if confidence_for_reco >= 0.60:
                            recommendation = '强烈买入'
                        else:
                            recommendation = '谨慎强烈买入'
                    else:
                        recommendation = generate_recommendation(
                            effective_change,
                            confidence_for_reco
                        )
                    logger.debug(
                        f"Reco inputs => raw%={percent_for_reco:.3f}, vol%={volatility_pct:.3f}, eff%={effective_change:.3f}, conf={confidence_for_reco:.3f}, reco='{recommendation}'"
                    )
                    recommendation_color = get_recommendation_color(recommendation)
                    
                    # 构建预测结果
                    result = {
                        'stock_code': stock.stock_code,
                        'stock_name': stock.stock_name,
                        'current_price': pred_3day['current_price'],
                        'current_trade_date': current_trade_date.isoformat() if current_trade_date else None,
                        'prediction_1day': pred_1day['predicted_price'],
                        'prediction_2day': pred_2day['predicted_price'],
                        'prediction_3day': pred_3day['predicted_price'],
                        'change_percent_1day': pred_1day['predicted_change_percent'],
                        'change_percent_2day': pred_2day['predicted_change_percent'],
                        'change_percent_3day': pred_3day['predicted_change_percent'],
                        'confidence_3day': pred_3day['confidence_score'],
                        'recommendation': recommendation,
                        'recommendation_color': recommendation_color,
                        'status': 'success',
                        'prediction_ids': {
                            'day1': pred_1day.get('prediction_id'),
                            'day2': pred_2day.get('prediction_id'),
                            'day3': pred_3day.get('prediction_id')
                        },
                        'individual_predictions_3day': pred_3day.get('individual_predictions')
                    }

                    # 性能优化：使用批量保存
                    if self.batch_save_enabled:
                        await self.add_to_batch_save(db, result, batch_date)
                    else:
                        # 降级为单条保存
                        await self.save_prediction_result(db, result, batch_date)

                    # 更新成功计数
                    self.prediction_progress['current'] += 1
                    self.prediction_progress['success_count'] += 1

                    return result
                    
                except Exception as e:
                    # 检查是否是样本不足异常
                    if isinstance(e, InsufficientSampleError):
                        # 静默跳过，只更新计数
                        self.prediction_progress['current'] += 1
                        self.prediction_progress['skipped_count'] = self.prediction_progress.get('skipped_count', 0) + 1
                        # 样本不足的股票不保存到数据库
                        return {
                            'stock_code': stock.stock_code,
                            'stock_name': stock.stock_name,
                            'status': 'skipped',
                            'skip_reason': '训练样本不足'
                        }
                    else:
                        logger.error(f"预测股票{stock.stock_code}失败: {e}")
                        error_result = {
                            'stock_code': stock.stock_code,
                            'stock_name': stock.stock_name,
                            'status': 'failed',
                            'error_message': str(e)
                        }
                        # 其他类型的异常：不落库，直接跳过（仅计入失败统计）
                        
                        # 更新失败计数
                        self.prediction_progress['current'] += 1
                        self.prediction_progress['failed_count'] += 1
                        
                        return error_result
                    
                finally:
                    # 确保独立数据库会话被正确关闭
                    try:
                        stock_db.close()
                    except Exception as close_error:
                        logger.warning(f"关闭股票数据库会话时出错: {close_error}")
        
        # 并发执行所有预测
        results = await asyncio.gather(
            *[predict_one_stock(stock) for stock in magic_stocks],
            return_exceptions=False
        )
        
        return results
    
    async def _predict_with_independent_session(
        self,
        stock_code: str,
        stock_name: str,
        prediction_days: int,
        db: Session
    ) -> Dict[str, Any]:
        """
        使用新 KNN 模块 (knn_new) 进行预测

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_days: 预测天数
            db: 数据库会话

        Returns:
            预测结果字典
        """
        # 使用新 KNN 模块 (knn_new) 进行预测
        from app.services.knn_new.knn_engine import get_knn_engine, PredictionRequest, PredictionStatus
        from app.services.knn_new.features.core_features import CoreFeatureCalculator
        from app.services.knn_new.model_registry import ModelType
        from app.models.stock import StockKlineData as SKD
        import numpy as np
        import pandas as pd

        # 从数据库直接查询 K 线数据
        kline_rows = db.query(SKD).filter(
            and_(
                SKD.stock_code == stock_code,
                SKD.period == 'daily'
            )
        ).order_by(SKD.trade_date.desc()).limit(200).all()

        if not kline_rows or len(kline_rows) < 100:
            raise InsufficientSampleError(f"数据不足：{len(kline_rows) if kline_rows else 0}条")

        # 转换为字典列表（升序排列）
        kline_data = []
        for row in reversed(kline_rows):
            kline_data.append({
                'trade_date': row.trade_date,
                'open': row.open_price,
                'high': row.high_price,
                'low': row.low_price,
                'close': row.close_price,
                'volume': row.volume,
            })

        # 转换为 DataFrame 并提取特征
        try:
            df = pd.DataFrame(kline_data)
            calculator = CoreFeatureCalculator()
            feature_set = calculator.calculate_all(df, include_all=True)
            features_df = feature_set.to_dataframe().dropna()

            if len(features_df) < 50:
                raise InsufficientSampleError(f"特征数据不足：{len(features_df)}条")

            # 转换为 numpy 数组
            features = features_df.values
        except Exception as feature_error:
            raise InsufficientSampleError(f"特征提取失败：{feature_error}")

        # 准备训练数据
        X_train = features[:-1]
        y_train = []
        for i in range(len(features) - 1):
            close_price = kline_data[i].get("close", 0) if isinstance(kline_data[i], dict) else getattr(kline_data[i], "close", 0)
            next_close = kline_data[i + 1].get("close", 0) if isinstance(kline_data[i + 1], dict) else getattr(kline_data[i + 1], "close", 0)
            if close_price > 0:
                change = (next_close - close_price) / close_price
                y_train.append(change)
            else:
                y_train.append(0)
        y_train = np.array(y_train, dtype=np.float32)
        X_train = X_train[:-1]  # 对齐

        if len(X_train) < 50:
            raise InsufficientSampleError(f"训练数据不足：{len(X_train)}条")

        # 获取 KNN 引擎并执行预测
        knn_engine = get_knn_engine()
        current_price = kline_data[-1].get("close", 0) if isinstance(kline_data[-1], dict) else getattr(kline_data[-1], "close", 0)

        request = PredictionRequest(
            stock_code=stock_code,
            stock_name=stock_name,
            prediction_days=prediction_days,
            use_cache=True,
            model_type=ModelType.LIGHTWEIGHT_KNN,
        )

        result_obj = knn_engine.predict(
            request=request,
            X_train=X_train,
            y_train=y_train,
            current_price=current_price,
        )

        # 转换为旧格式兼容
        # knn_engine 返回的是百分比形式（如 5.0 表示 5%），需要转换为小数形式（0.05）
        return {
            'stock_code': stock_code,
            'stock_name': stock_name,
            'current_price': result_obj.current_price,
            'predicted_price': result_obj.predicted_price,
            'predicted_change_percent': result_obj.predicted_change_percent / 100.0,
            'confidence_score': result_obj.confidence_score,
            'status': 'success' if result_obj.status == PredictionStatus.SUCCESS else 'failed',
            'error_message': result_obj.error_message,
        }

    async def save_prediction_result(
        self,
        db: Session,
        result: Dict[str, Any],
        batch_date: date
    ) -> None:
        """
        保存单个预测结果到knn_batch_predict表（使用 upsert）

        Args:
            db: 数据库会话
            result: 预测结果字典
            batch_date: 批次日期
        """
        try:
            if result['status'] == 'success':
                # 筛选条件：任意一天预测涨幅 >= 5% 即可（1 天、2 天或 3 天）
                cp1 = float(result.get('change_percent_1day', 0))
                cp2 = float(result.get('change_percent_2day', 0))
                cp3 = float(result.get('change_percent_3day', 0))

                # 检查是否有任何一天涨幅 >= 5%
                has_high_potential = cp1 >= 0.05 or cp2 >= 0.05 or cp3 >= 0.05

                if not has_high_potential:
                    logger.info(
                        f"跳过股票{result['stock_code']}: 1/2/3 天预测涨幅均 < 5% (0.05) (cp1={cp1:.2f}%, cp2={cp2:.2f}%, cp3={cp3:.2f}%)"
                    )
                    return

                logger.info(f"股票{result['stock_code']}: 满足涨幅条件 - 1 天={cp1:.2f}%, 2 天={cp2:.2f}%, 3 天={cp3:.2f}%")

                # 入库数据准备（预测结果已为小数形式，无需转换）
                result_for_db = dict(result)

                # 处理current_trade_date：如果是字符串，转换为date对象
                current_trade_date = None
                if 'current_trade_date' in result_for_db and result_for_db['current_trade_date']:
                    trade_date_val = result_for_db['current_trade_date']
                    if isinstance(trade_date_val, str):
                        from datetime import datetime
                        try:
                            current_trade_date = datetime.strptime(trade_date_val, '%Y-%m-%d').date()
                        except Exception:
                            current_trade_date = None
                    elif hasattr(trade_date_val, 'date'):
                        current_trade_date = trade_date_val.date() if hasattr(trade_date_val, 'date') else trade_date_val

                # 如果结果中没有current_trade_date，尝试从数据库获取
                if current_trade_date is None:
                    current_trade_date = self._get_current_trade_date(
                        result['stock_code'],
                        pred_result=result,
                        db=db
                    )

                result_for_db['current_trade_date'] = current_trade_date

                # 构建 JSON 字段（需要序列化）
                import json
                prediction_ids = result.get('prediction_ids')
                attention_weights = result.get('attention_weights')

                # 构建插入字典
                insert_dict = {
                    'batch_date': batch_date,
                    'stock_code': result['stock_code'],
                    'stock_name': result['stock_name'],
                    'current_price': result.get('current_price', 0),
                    'current_trade_date': current_trade_date,
                    'prediction_1day': result.get('prediction_1day'),
                    'prediction_2day': result.get('prediction_2day'),
                    'prediction_3day': result.get('prediction_3day'),
                    'change_percent_1day': result.get('change_percent_1day'),
                    'change_percent_2day': result.get('change_percent_2day'),
                    'change_percent_3day': result.get('change_percent_3day'),
                    'confidence_3day': result.get('confidence_3day'),
                    'recommendation': result.get('recommendation'),
                    'recommendation_color': result.get('recommendation_color'),
                    'status': result.get('status', 'success'),
                    'error_message': result.get('error_message'),
                    'prediction_ids': json.dumps(prediction_ids, ensure_ascii=False) if prediction_ids else None,
                    'optimization_enabled': result.get('optimization_enabled', False),
                    'feature_dim': result.get('feature_dim'),
                    'attention_weights': json.dumps(attention_weights, ensure_ascii=False) if attention_weights else None,
                    'selected_k': result.get('selected_k'),
                    'sample_quality': result.get('sample_quality'),
                    'time_decay_applied': result.get('time_decay_applied', False),
                    'created_at': datetime.now(),
                    'updated_at': datetime.now()
                }

                # 使用原生 SQL upsert 语法
                sql = text("""
                    INSERT INTO knn_batch_predict (
                        batch_date, stock_code, stock_name, current_price, current_trade_date,
                        prediction_1day, prediction_2day, prediction_3day,
                        change_percent_1day, change_percent_2day, change_percent_3day,
                        confidence_3day, recommendation, recommendation_color, status, error_message,
                        prediction_ids, optimization_enabled, feature_dim, attention_weights,
                        selected_k, sample_quality, time_decay_applied, created_at, updated_at
                    ) VALUES (
                        :batch_date, :stock_code, :stock_name, :current_price, :current_trade_date,
                        :prediction_1day, :prediction_2day, :prediction_3day,
                        :change_percent_1day, :change_percent_2day, :change_percent_3day,
                        :confidence_3day, :recommendation, :recommendation_color, :status, :error_message,
                        :prediction_ids, :optimization_enabled, :feature_dim, :attention_weights,
                        :selected_k, :sample_quality, :time_decay_applied, :created_at, :updated_at
                    )
                    ON CONFLICT (batch_date, stock_code)
                    DO UPDATE SET
                        stock_name = EXCLUDED.stock_name,
                        current_price = EXCLUDED.current_price,
                        current_trade_date = EXCLUDED.current_trade_date,
                        prediction_1day = EXCLUDED.prediction_1day,
                        prediction_2day = EXCLUDED.prediction_2day,
                        prediction_3day = EXCLUDED.prediction_3day,
                        change_percent_1day = EXCLUDED.change_percent_1day,
                        change_percent_2day = EXCLUDED.change_percent_2day,
                        change_percent_3day = EXCLUDED.change_percent_3day,
                        confidence_3day = EXCLUDED.confidence_3day,
                        recommendation = EXCLUDED.recommendation,
                        recommendation_color = EXCLUDED.recommendation_color,
                        status = EXCLUDED.status,
                        error_message = EXCLUDED.error_message,
                        prediction_ids = EXCLUDED.prediction_ids,
                        optimization_enabled = EXCLUDED.optimization_enabled,
                        feature_dim = EXCLUDED.feature_dim,
                        attention_weights = EXCLUDED.attention_weights,
                        selected_k = EXCLUDED.selected_k,
                        sample_quality = EXCLUDED.sample_quality,
                        time_decay_applied = EXCLUDED.time_decay_applied,
                        updated_at = EXCLUDED.updated_at
                """)
                db.execute(sql, insert_dict)
                db.commit()
                self.prediction_progress["saved_count"] += 1
                logger.info(f"成功保存预测结果：{result['stock_code']} (saved_count={self.prediction_progress['saved_count']})")

            else:
                # 失败的预测也使用 upsert
                current_trade_date = self._get_current_trade_date(
                    result['stock_code'],
                    pred_result=None,
                    db=db
                )

                insert_dict = {
                    'batch_date': batch_date,
                    'stock_code': result['stock_code'],
                    'stock_name': result['stock_name'],
                    'current_price': 0,
                    'current_trade_date': current_trade_date,
                    'status': 'failed',
                    'error_message': result.get('error_message', '预测失败'),
                    'created_at': datetime.now(),
                    'updated_at': datetime.now()
                }

                sql = text("""
                    INSERT INTO knn_batch_predict (
                        batch_date, stock_code, stock_name, current_price, current_trade_date,
                        status, error_message, created_at, updated_at
                    ) VALUES (
                        :batch_date, :stock_code, :stock_name, :current_price, :current_trade_date,
                        :status, :error_message, :created_at, :updated_at
                    )
                    ON CONFLICT (batch_date, stock_code)
                    DO UPDATE SET
                        status = EXCLUDED.status,
                        error_message = EXCLUDED.error_message,
                        updated_at = EXCLUDED.updated_at
                """)
                db.execute(sql, insert_dict)
                db.commit()
                self.prediction_progress["saved_count"] += 1
                logger.info(f"成功保存失败预测：{result['stock_code']} (saved_count={self.prediction_progress['saved_count']})")

        except Exception as e:
            db.rollback()
            logger.error(f"保存预测结果失败: {e}")
            raise
    
    def get_progress(self) -> Dict[str, Any]:
        """
        获取当前批量预测进度
        
        Returns:
            Dict[str, Any]: 进度信息
        """
        return self.prediction_progress.copy()
    
    async def get_today_predictions(self, db: Session) -> List[Dict[str, Any]]:
        """
        获取当日批量预测结果
        
        Args:
            db: 数据库会话
            
        Returns:
            List[Dict[str, Any]]: 预测结果列表，按confidence_3day降序排序
        """
        try:
            today = date.today()
            
            predictions = db.query(KNNBatchPrediction).filter(
                KNNBatchPrediction.batch_date == today
            ).order_by(
                KNNBatchPrediction.confidence_3day.desc().nullslast()
            ).all()
            
            return [p.to_dict() for p in predictions]
            
        except Exception as e:
            logger.error(f"获取当日预测结果失败: {e}")
            raise DataSourceError("knn_batch_predict", f"获取当日预测结果失败: {e}")
    
    async def get_latest_predictions(self, db: Session) -> List[Dict[str, Any]]:
        """
        获取最近一次的批量预测结果
        
        Args:
            db: 数据库会话
            
        Returns:
            List[Dict[str, Any]]: 最近一次的预测结果列表，按confidence_3day降序排序
        """
        try:
            # 先找到最新的batch_date
            latest_batch_date = db.query(KNNBatchPrediction.batch_date).order_by(
                KNNBatchPrediction.batch_date.desc()
            ).first()
            
            if not latest_batch_date:
                logger.info("knn_batch_predict表中没有预测数据")
                return []
            
            latest_date = latest_batch_date[0]
            logger.info(f"找到最新预测日期: {latest_date}")
            
            # 获取该日期的所有预测结果
            predictions = db.query(KNNBatchPrediction).filter(
                KNNBatchPrediction.batch_date == latest_date
            ).order_by(
                KNNBatchPrediction.confidence_3day.desc().nullslast()
            ).all()
            
            logger.info(f"获取到{len(predictions)}条{latest_date}的预测结果")
            return [p.to_dict() for p in predictions]
            
        except Exception as e:
            logger.error(f"获取最新预测结果失败: {e}")
            raise DataSourceError("knn_batch_predict", f"获取最新预测结果失败: {e}")
    
    async def get_latest_predictions_paginated(
        self, 
        db: Session, 
        page: int = 1, 
        page_size: int = 50,
        recommendation_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取最近一次的批量预测结果（分页）
        
        Args:
            db: 数据库会话
            page: 页码，从1开始
            page_size: 每页数据条数
            recommendation_filter: 建议筛选条件
            
        Returns:
            List[Dict[str, Any]]: 最近一次的预测结果列表，按confidence_3day降序排序
        """
        try:
            # 先找到最新的batch_date
            latest_batch_date = db.query(KNNBatchPrediction.batch_date).order_by(
                KNNBatchPrediction.batch_date.desc()
            ).first()
            
            if not latest_batch_date:
                logger.info("knn_batch_predict表中没有预测数据")
                return []
            
            latest_date = latest_batch_date[0]
            logger.info(f"找到最新预测日期: {latest_date}")
            
            # 构建查询
            query = db.query(KNNBatchPrediction).filter(
                KNNBatchPrediction.batch_date == latest_date
            )
            
            # 应用筛选条件
            if recommendation_filter:
                logger.info(f"服务层: 应用建议筛选: '{recommendation_filter}', 类型: {type(recommendation_filter)}")
                
                # 支持模糊匹配（仅针对"强烈买入"和"强烈卖出"）
                if recommendation_filter == "强烈买入":
                    # 包含"强烈买入"的所有建议（如"谨慎强烈买入"）
                    query = query.filter(
                        KNNBatchPrediction.recommendation.like(f"%{recommendation_filter}%")
                    )
                elif recommendation_filter == "强烈卖出":
                    # 包含"强烈卖出"的所有建议（如"谨慎强烈卖出"）
                    query = query.filter(
                        KNNBatchPrediction.recommendation.like(f"%{recommendation_filter}%")
                    )
                else:
                    # 其他建议精确匹配
                    query = query.filter(
                        KNNBatchPrediction.recommendation == recommendation_filter
                    )
                
                logger.info(f"应用建议筛选: {recommendation_filter}")
            
            # 计算总数（用于分页）
            total_count = query.count()
            
            # 计算偏移量
            offset = (page - 1) * page_size
            
            # 获取该日期的预测结果（分页）
            predictions = query.order_by(
                KNNBatchPrediction.confidence_3day.desc().nullslast()
            ).offset(offset).limit(page_size).all()
            
            logger.info(f"获取到{len(predictions)}条{latest_date}的预测结果（第{page}页，每页{page_size}条，筛选后总数{total_count}）")
            
            # 过滤掉包含无效值的预测结果
            valid_predictions = []
            invalid_count = 0
            
            for p in predictions:
                try:
                    # 尝试转换为字典，如果失败则跳过
                    prediction_dict = p.to_dict()
                    valid_predictions.append(prediction_dict)
                except (ValueError, OverflowError, TypeError, Exception) as e:
                    invalid_count += 1
                    logger.warning(f"跳过无效预测: {p.stock_code} - {e}")
            
            if invalid_count > 0:
                logger.warning(f"过滤掉{invalid_count}条无效预测记录")
            
            logger.info(f"返回{len(valid_predictions)}条有效预测结果")
            return valid_predictions
            
        except Exception as e:
            logger.error(f"获取最新预测结果失败: {e}")
            raise DataSourceError("knn_batch_predict", f"获取最新预测结果失败: {e}")
    
    async def get_latest_predictions_count(self, db: Session, recommendation_filter: Optional[str] = None) -> int:
        """
        获取最近一次批量预测结果的总数
        
        Args:
            db: 数据库会话
            recommendation_filter: 建议筛选条件
            
        Returns:
            int: 预测结果总数
        """
        try:
            # 先找到最新的batch_date
            latest_batch_date = db.query(KNNBatchPrediction.batch_date).order_by(
                KNNBatchPrediction.batch_date.desc()
            ).first()
            
            if not latest_batch_date:
                return 0
            
            latest_date = latest_batch_date[0]
            
            # 构建查询
            query = db.query(KNNBatchPrediction).filter(
                KNNBatchPrediction.batch_date == latest_date
            )
            
            # 应用筛选条件
            if recommendation_filter:
                logger.info(f"服务层: 应用建议筛选: '{recommendation_filter}', 类型: {type(recommendation_filter)}")
                
                # 支持模糊匹配（仅针对"强烈买入"和"强烈卖出"）
                if recommendation_filter == "强烈买入":
                    # 包含"强烈买入"的所有建议（如"谨慎强烈买入"）
                    query = query.filter(
                        KNNBatchPrediction.recommendation.like(f"%{recommendation_filter}%")
                    )
                elif recommendation_filter == "强烈卖出":
                    # 包含"强烈卖出"的所有建议（如"谨慎强烈卖出"）
                    query = query.filter(
                        KNNBatchPrediction.recommendation.like(f"%{recommendation_filter}%")
                    )
                else:
                    # 其他建议精确匹配
                    query = query.filter(
                        KNNBatchPrediction.recommendation == recommendation_filter
                    )
                
                logger.info(f"应用建议筛选: {recommendation_filter}")
            
            # 获取该日期的预测结果总数
            count = query.count()
            
            logger.info(f"最新预测日期{latest_date}共有{count}条预测结果")
            return count
            
        except Exception as e:
            logger.error(f"获取预测结果总数失败: {e}")
            raise DataSourceError("knn_batch_predict", f"获取预测结果总数失败: {e}")
    
    async def get_predictions_by_date(
        self, 
        db: Session, 
        target_date: date
    ) -> List[Dict[str, Any]]:
        """
        获取指定日期的预测结果
        
        Args:
            db: 数据库会话
            target_date: 目标日期
            
        Returns:
            List[Dict[str, Any]]: 预测结果列表，按confidence_3day降序排序
        """
        try:
            predictions = db.query(KNNBatchPrediction).filter(
                KNNBatchPrediction.batch_date == target_date
            ).order_by(
                KNNBatchPrediction.confidence_3day.desc().nullslast()
            ).all()
            
            return [p.to_dict() for p in predictions]
            
        except Exception as e:
            logger.error(f"获取{target_date}的预测结果失败: {e}")
            raise DataSourceError("knn_batch_predict", f"获取预测结果失败: {e}")
    
    async def get_relevant_predictions(
        self, 
        db: Session, 
        data_type: str, 
        data_code: str
    ) -> List[Dict[str, Any]]:
        """
        根据数据类型和代码获取相关的预测结果
        
        Args:
            db: 数据库会话
            data_type: 数据类型 ('index' 或 'stock')
            data_code: 数据代码 (指数代码或股票代码)
            
        Returns:
            List[Dict[str, Any]]: 相关预测结果列表
        """
        try:
            today = date.today()
            logger.info(f"获取相关预测结果: data_type={data_type}, data_code={data_code}")
            
            if data_type == 'index':
                # 指数类型：通过映射关系获取相关股票的预测结果
                from app.models.index_stock_mapping import IndexStockMapping
                
                # 获取指数相关的股票代码
                mappings = db.query(IndexStockMapping).filter(
                    and_(
                        IndexStockMapping.index_code == data_code,
                        IndexStockMapping.is_active == True
                    )
                ).all()
                
                if not mappings:
                    logger.warning(f"未找到指数{data_code}的股票映射关系")
                    return []
                
                stock_codes = [mapping.stock_code for mapping in mappings]
                logger.info(f"指数{data_code}关联{len(stock_codes)}只股票")
                
                # 查询这些股票的预测结果
                predictions = db.query(KNNBatchPrediction).filter(
                    and_(
                        KNNBatchPrediction.batch_date == today,
                        KNNBatchPrediction.stock_code.in_(stock_codes)
                    )
                ).order_by(
                    KNNBatchPrediction.confidence_3day.desc().nullslast()
                ).all()
                
            elif data_type == 'stock':
                # 股票类型：直接查询该股票的预测结果
                predictions = db.query(KNNBatchPrediction).filter(
                    and_(
                        KNNBatchPrediction.batch_date == today,
                        KNNBatchPrediction.stock_code == data_code
                    )
                ).order_by(
                    KNNBatchPrediction.confidence_3day.desc().nullslast()
                ).all()
                
            else:
                logger.error(f"不支持的数据类型: {data_type}")
                return []
            
            # 转换为字典格式
            results = [p.to_dict() for p in predictions]
            logger.info(f"获取到{len(results)}条相关预测结果")
            
            return results
            
        except Exception as e:
            logger.error(f"获取相关预测结果失败: {e}")
            raise DataSourceError("knn_batch_predict", f"获取相关预测结果失败: {e}")
    
    async def add_to_batch_save(
        self,
        db: Session,
        result: Dict[str, Any],
        batch_date: date
    ) -> bool:
        """
        添加到批量保存队列（性能优化）

        Args:
            db: 数据库会话
            result: 预测结果字典
            batch_date: 批次日期

        Returns:
            bool: 是否达到批量保存阈值
        """
        async with self.save_lock:
            self.pending_saves.append((result, batch_date))

            # 达到批量保存阈值
            if len(self.pending_saves) >= self.batch_save_size:
                await self._flush_batch_save(db)
                return True

            return False

    async def _flush_batch_save(self, db: Session) -> None:
        """
        执行批量保存（性能优化）
        使用 PostgreSQL ON CONFLICT DO UPDATE (upsert) 语法

        Args:
            db: 数据库会话
        """
        if not self.pending_saves:
            return

        try:
            logger.info(f"批量保存 {len(self.pending_saves)} 条预测结果")

            # 准备批量保存的数据（字典格式）
            data_to_save = []
            for result, batch_date in self.pending_saves:
                if result['status'] == 'success':
                    # 筛选条件：任意一天预测涨幅 >= 5% 即可
                    cp1 = float(result.get('change_percent_1day', 0))
                    cp2 = float(result.get('change_percent_2day', 0))
                    cp3 = float(result.get('change_percent_3day', 0))

                    # 检查是否有任何一天涨幅 >= 5%
                    if not (cp1 >= 0.05 or cp2 >= 0.05 or cp3 >= 0.05):
                        continue  # 不符合条件，跳过

                    # 准备数据（预测结果已为小数形式，无需转换）
                    result_for_db = dict(result)

                    # 处理current_trade_date
                    current_trade_date = None
                    if 'current_trade_date' in result_for_db and result_for_db['current_trade_date']:
                        trade_date_val = result_for_db['current_trade_date']
                        if isinstance(trade_date_val, str):
                            from datetime import datetime
                            try:
                                current_trade_date = datetime.strptime(trade_date_val, '%Y-%m-%d').date()
                            except Exception:
                                pass
                        elif hasattr(trade_date_val, 'date'):
                            current_trade_date = trade_date_val.date() if hasattr(trade_date_val, 'date') else trade_date_val

                    if current_trade_date is None:
                        current_trade_date = self._get_current_trade_date(
                            result['stock_code'],
                            pred_result=result,
                            db=db
                        )

                    # 构建 JSON 字段（需要序列化）
                    import json
                    prediction_ids = result.get('prediction_ids')
                    attention_weights = result.get('attention_weights')

                    # 构建插入字典
                    insert_dict = {
                        'batch_date': batch_date,
                        'stock_code': result['stock_code'],
                        'stock_name': result['stock_name'],
                        'current_price': result.get('current_price', 0),
                        'current_trade_date': current_trade_date,
                        'prediction_1day': result.get('prediction_1day'),
                        'prediction_2day': result.get('prediction_2day'),
                        'prediction_3day': result.get('prediction_3day'),
                        'change_percent_1day': result.get('change_percent_1day'),
                        'change_percent_2day': result.get('change_percent_2day'),
                        'change_percent_3day': result.get('change_percent_3day'),
                        'confidence_3day': result.get('confidence_3day'),
                        'recommendation': result.get('recommendation'),
                        'recommendation_color': result.get('recommendation_color'),
                        'status': result.get('status', 'success'),
                        'error_message': result.get('error_message'),
                        'prediction_ids': json.dumps(prediction_ids, ensure_ascii=False) if prediction_ids else None,
                        'optimization_enabled': result.get('optimization_enabled', False),
                        'feature_dim': result.get('feature_dim'),
                        'attention_weights': json.dumps(attention_weights, ensure_ascii=False) if attention_weights else None,
                        'selected_k': result.get('selected_k'),
                        'sample_quality': result.get('sample_quality'),
                        'time_decay_applied': result.get('time_decay_applied', False),
                        'created_at': datetime.now(),
                        'updated_at': datetime.now()
                    }
                    data_to_save.append(insert_dict)

            # 批量 upsert（插入或更新）- 使用原生 SQL
            if data_to_save:
                # 构建原生 SQL INSERT ... ON CONFLICT DO UPDATE 语句
                for insert_dict in data_to_save:
                    sql = text("""
                        INSERT INTO knn_batch_predict (
                            batch_date, stock_code, stock_name, current_price, current_trade_date,
                            prediction_1day, prediction_2day, prediction_3day,
                            change_percent_1day, change_percent_2day, change_percent_3day,
                            confidence_3day, recommendation, recommendation_color, status, error_message,
                            prediction_ids, optimization_enabled, feature_dim, attention_weights,
                            selected_k, sample_quality, time_decay_applied, created_at, updated_at
                        ) VALUES (
                            :batch_date, :stock_code, :stock_name, :current_price, :current_trade_date,
                            :prediction_1day, :prediction_2day, :prediction_3day,
                            :change_percent_1day, :change_percent_2day, :change_percent_3day,
                            :confidence_3day, :recommendation, :recommendation_color, :status, :error_message,
                            :prediction_ids, :optimization_enabled, :feature_dim, :attention_weights,
                            :selected_k, :sample_quality, :time_decay_applied, :created_at, :updated_at
                        )
                        ON CONFLICT (batch_date, stock_code)
                        DO UPDATE SET
                            stock_name = EXCLUDED.stock_name,
                            current_price = EXCLUDED.current_price,
                            current_trade_date = EXCLUDED.current_trade_date,
                            prediction_1day = EXCLUDED.prediction_1day,
                            prediction_2day = EXCLUDED.prediction_2day,
                            prediction_3day = EXCLUDED.prediction_3day,
                            change_percent_1day = EXCLUDED.change_percent_1day,
                            change_percent_2day = EXCLUDED.change_percent_2day,
                            change_percent_3day = EXCLUDED.change_percent_3day,
                            confidence_3day = EXCLUDED.confidence_3day,
                            recommendation = EXCLUDED.recommendation,
                            recommendation_color = EXCLUDED.recommendation_color,
                            status = EXCLUDED.status,
                            error_message = EXCLUDED.error_message,
                            prediction_ids = EXCLUDED.prediction_ids,
                            optimization_enabled = EXCLUDED.optimization_enabled,
                            feature_dim = EXCLUDED.feature_dim,
                            attention_weights = EXCLUDED.attention_weights,
                            selected_k = EXCLUDED.selected_k,
                            sample_quality = EXCLUDED.sample_quality,
                            time_decay_applied = EXCLUDED.time_decay_applied,
                            updated_at = EXCLUDED.updated_at
                    """)
                    db.execute(sql, insert_dict)
                db.commit()
                logger.info(f"批量 upsert 成功: {len(data_to_save)} 条预测")

            # 清空待保存队列
            self.pending_saves.clear()

        except Exception as e:
            db.rollback()
            logger.error(f"批量保存失败: {e}")
            # 降级为逐条保存
            await self._fallback_individual_save(db)

    async def _fallback_individual_save(self, db: Session) -> None:
        """降级为逐条保存"""
        for result, batch_date in self.pending_saves:
            try:
                await self.save_prediction_result(db, result, batch_date)
            except Exception as e:
                logger.error(f"降级保存失败 {result['stock_code']}: {e}")
        self.pending_saves.clear()

    async def finalize_batch_save(self, db: Session) -> None:
        """
        完成批量保存（保存剩余的待保存数据）

        Args:
            db: 数据库会话
        """
        if self.pending_saves:
            await self._flush_batch_save(db)
            logger.info("批量保存完成，剩余数据已全部保存")

    async def validate_predictions(
        self,
        db: Session,
        validation_date: date
    ) -> Dict[str, Any]:
        """
        回测/验证功能已禁用，直接返回占位响应
        """
        logger.info("验证功能已关闭（无回测需求），跳过处理")
        return {
            'total': 0,
            'validated': 0,
            'validation_date': validation_date.isoformat(),
            'message': 'validation disabled'
        }


# 全局服务实例（标准版 - 使用增强KNN服务）
knn_batch_predict_service = KNNBatchPredictService(use_hybrid=False)

# 全局服务实例（混合版 - 使用KNN+Transformer+TCN混合服务）
knn_batch_predict_hybrid_service = KNNBatchPredictService(use_hybrid=True)

