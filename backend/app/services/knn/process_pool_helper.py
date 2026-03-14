"""
KNN批量预测进程池辅助函数
==============================

提供进程池并发预测的功能，每个进程处理一只股票的完整预测。
由于CPU密集型任务，使用进程池可以真正利用多核CPU。

注意：
- 在macOS上使用spawn启动方法（避免fork问题）
- 使用pickle进行进程间通信
- 每个进程独立创建数据库连接

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-13
"""

import os
import sys
import logging
import pickle
import multiprocessing as mp
from typing import Dict, Any, List, Optional
from datetime import datetime, date

logger = logging.getLogger(__name__)


# macOS上使用spawn启动方法（避免fork问题）
if sys.platform == 'darwin':
    mp.set_start_method('spawn', force=True)


def predict_single_stock_worker(args: tuple) -> Dict[str, Any]:
    """
    单只股票预测工作函数（在子进程中运行）
    注意：子进程中不能使用async/await，需要同步版本

    Args:
        args: (stock_code, stock_name, prediction_days, config, ...) 元组

    Returns:
        预测结果字典
    """
    # 解包参数
    stock_code, stock_name, prediction_days, config = args

    try:
        # 导入模块（在子进程中重新导入）
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

        # 创建独立的数据库引擎（避免进程间冲突）
        from app.core.database_manager import database_manager
        from app.core.config_manager import config_manager
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        database_url = config_manager.get_database_url()
        engine = create_engine(database_url, pool_pre_ping=True, pool_size=1, max_overflow=0)
        SessionFactory = sessionmaker(bind=engine)
        db = SessionFactory()

        try:
            from app.services.knn.enhanced_knn_service import EnhancedKNNPredictionService

            # 创建预测服务
            knn_service = EnhancedKNNPredictionService()

            # 执行预测（同步版本）
            result = knn_service.predict_with_ensemble_sync(
                stock_code=stock_code,
                stock_name=stock_name,
                prediction_days=prediction_days,
                use_feature_selection=config.get('use_feature_selection', True),
                n_features=config.get('n_features', 30),
                db=db,
                skip_save=True
            )

            # 添加股票信息
            result['stock_code'] = stock_code
            result['stock_name'] = stock_name
            result['status'] = 'success'

            return result

        finally:
            db.close()
            engine.dispose()

    except Exception as e:
        logger.error(f"子进程预测失败 {stock_code}: {e}")
        return {
            'stock_code': stock_code,
            'stock_name': stock_name,
            'status': 'failed',
            'error_message': str(e)
        }


class ProcessPoolPredictor:
    """进程池预测器"""

    def __init__(self, max_workers: Optional[int] = None):
        """
        初始化进程池预测器

        Args:
            max_workers: 最大工作进程数，None则自动设置为CPU核心数-1
        """
        self.max_workers = max_workers or (os.cpu_count() - 1)
        logger.info(f"进程池预测器初始化: max_workers={self.max_workers}")

    async def predict_batch(
        self,
        stocks: List[tuple],  # [(stock_code, stock_name), ...]
        prediction_days: int = 3,
        config: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        使用进程池批量预测

        Args:
            stocks: 股票列表，每个元素是 (stock_code, stock_name)
            prediction_days: 预测天数
            config: 预测配置

        Returns:
            预测结果列表
        """
        try:
            import asyncio
            import concurrent.futures

            logger.info(f"开始进程池批量预测: {len(stocks)}只股票, 进程数={self.max_workers}")

            # 准备参数
            args_list = [(code, name, prediction_days, config or {}) for code, name in stocks]

            # 使用ThreadPoolExecutor的run_in_executor来运行进程池
            # 注意：这里使用ThreadPoolExecutor包装ProcessPoolExecutor，因为asyncio本身是单线程事件循环
            loop = asyncio.get_event_loop()

            # 使用ProcessPoolExecutor
            with mp.Pool(processes=self.max_workers) as pool:
                # 异步执行
                futures = [loop.run_in_executor(None, pool.apply_async, predict_single_stock_worker, args) for args in args_list]

                # 等待所有任务完成
                results = await asyncio.gather(*futures, return_exceptions=True)

            # 处理异常
            valid_results = []
            for result in results:
                if isinstance(result, Exception):
                    logger.error(f"预测任务异常: {result}")
                else:
                    valid_results.append(result)

            logger.info(f"进程池批量预测完成: 成功{len(valid_results)}/{len(stocks)}")
            return valid_results

        except Exception as e:
            logger.error(f"进程池批量预测失败: {e}")
            raise

    def predict_batch_sync(
        self,
        stocks: List[tuple],
        prediction_days: int = 3,
        config: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        使用进程池批量预测（同步版本）

        Args:
            stocks: 股票列表
            prediction_days: 预测天数
            config: 预测配置

        Returns:
            预测结果列表
        """
        try:
            logger.info(f"开始进程池批量预测(同步): {len(stocks)}只股票, 进程数={self.max_workers}")

            # 准备参数
            args_list = [(code, name, prediction_days, config or {}) for code, name in stocks]

            # 使用ProcessPoolExecutor
            with mp.Pool(processes=self.max_workers) as pool:
                results = pool.map(predict_single_stock_worker, args_list)

            # 过滤异常
            valid_results = [r for r in results if not isinstance(r, Exception)]

            logger.info(f"进程池批量预测完成: 成功{len(valid_results)}/{len(stocks)}")
            return valid_results

        except Exception as e:
            logger.error(f"进程池批量预测失败: {e}")
            raise
