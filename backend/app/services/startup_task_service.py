"""
系统启动任务服务
==================

负责系统启动时的自动化任务：
1. 检查并下载Magic_sort股票的当日K线数据
2. 检查并执行当日的批量KNN预测

使用状态机管理任务流程，支持状态查询和错误恢复。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

import logging
import os
import asyncio
from typing import Dict, Any, Optional
from datetime import date, datetime
from enum import Enum

from app.core.database import SessionLocal
from app.services.kline_data_checker import kline_data_checker
from app.services.knn_batch_predict_service import knn_batch_predict_service
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


class StartupTaskStatus(str, Enum):
    """启动任务状态枚举"""
    IDLE = "idle"
    CHECKING_KLINE = "checking_kline"
    DOWNLOADING_KLINE = "downloading_kline"
    CHECKING_PREDICTION = "checking_prediction"
    PREDICTING = "predicting"
    COMPLETED = "completed"
    FAILED = "failed"


class StartupTaskService:
    """系统启动任务服务"""
    
    def __init__(self):
        self.current_status = StartupTaskStatus.IDLE
        self.last_run_time: Optional[datetime] = None
        self.last_run_date: Optional[date] = None
        self.last_result: Optional[Dict[str, Any]] = None
        self.is_running = False
        
        logger.info("启动任务服务初始化完成")
    
    async def run_startup_tasks(self) -> Dict[str, Any]:
        """
        运行启动任务主方法
        
        协调整个启动流程：
        1. 检查K线数据 → 2. 下载缺失数据 → 3. 检查预测状态 → 4. 执行预测
        
        可通过环境变量 SKIP_STARTUP_TASKS=true 跳过（极简启动/开发模式下避免长时间外部拉取）。
        
        Returns:
            Dict[str, Any]: 执行结果统计
        """
        # 允许通过环境变量跳过
        if os.getenv('SKIP_STARTUP_TASKS', '').lower() == 'true':
            logger.info("检测到 SKIP_STARTUP_TASKS=true，启动任务被跳过")
            self.current_status = StartupTaskStatus.COMPLETED
            self.last_result = {
                'started_at': datetime.now().isoformat(),
                'overall_status': 'completed',
                'skipped': True,
            }
            self.last_run_time = datetime.now()
            self.last_run_date = date.today()
            return self.last_result
        # 防止重复执行（同一天只执行一次）
        today = date.today()
        if self.last_run_date == today and self.last_result:
            logger.info(f"今日启动任务已执行过，跳过。上次执行时间: {self.last_run_time}")
            return self.last_result
        
        if self.is_running:
            logger.warning("启动任务正在运行中，跳过重复执行")
            return {'status': 'already_running', 'message': '任务正在运行中'}
        
        self.is_running = True
        self.current_status = StartupTaskStatus.IDLE
        start_time = datetime.now()
        
        result = {
            'started_at': start_time.isoformat(),
            'kline_check': None,
            'kline_download': None,
            'prediction_check': None,
            'prediction_execute': None,
            'overall_status': 'unknown'
        }
        
        db = SessionLocal()
        
        try:
            logger.info("=" * 60)
            logger.info("开始执行系统启动任务")
            logger.info("=" * 60)
            
            # 阶段1：检查K线数据
            kline_result = await self.check_and_download_kline_data(db)
            result['kline_check'] = kline_result
            
            # 阶段2：检查并执行批量预测
            prediction_result = await self.check_and_execute_batch_prediction(db)
            result['prediction_check'] = prediction_result
            
            # 完成
            self.current_status = StartupTaskStatus.COMPLETED
            result['overall_status'] = 'completed'
            result['completed_at'] = datetime.now().isoformat()
            result['duration_seconds'] = (datetime.now() - start_time).total_seconds()
            
            logger.info("=" * 60)
            logger.info(f"启动任务执行完成，耗时{result['duration_seconds']:.2f}秒")
            logger.info("=" * 60)
            
        except Exception as e:
            self.current_status = StartupTaskStatus.FAILED
            result['overall_status'] = 'failed'
            result['error'] = str(e)
            result['failed_at'] = datetime.now().isoformat()
            
            logger.error(f"启动任务执行失败: {e}", exc_info=True)
            
        finally:
            db.close()
            self.is_running = False
            self.last_run_time = datetime.now()
            self.last_run_date = today
            self.last_result = result
        
        return result
    
    async def check_and_download_kline_data(self, db) -> Dict[str, Any]:
        """
        检查并下载K线数据
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: K线数据处理结果
        """
        try:
            self.current_status = StartupTaskStatus.CHECKING_KLINE
            logger.info("阶段1: 检查K线数据完整性")
            
            today = date.today()
            
            # 检查是否完整
            is_complete, missing_stocks = await self._is_kline_data_complete(db, today)
            
            if is_complete:
                logger.info("✓ K线数据检查通过，所有股票数据完整")
                return {
                    'status': 'complete',
                    'missing_count': 0,
                    'message': 'K线数据完整'
                }
            
            # 下载缺失数据
            self.current_status = StartupTaskStatus.DOWNLOADING_KLINE
            logger.info(f"发现{len(missing_stocks)}只股票缺失K线数据，开始下载")
            
            download_result = await kline_data_checker.download_kline_batch(
                db, missing_stocks, today
            )
            
            logger.info(f"✓ K线数据下载完成: 成功{download_result['success']}/{download_result['total']}")
            
            return {
                'status': 'downloaded',
                'missing_count': len(missing_stocks),
                'download_result': download_result
            }
            
        except Exception as e:
            logger.error(f"K线数据检查/下载失败: {e}")
            # K线下载失败不阻塞后续预测（可以用已有数据预测）
            return {
                'status': 'failed',
                'error': str(e),
                'message': 'K线数据处理失败，但不影响预测执行'
            }
    
    async def check_and_execute_batch_prediction(self, db) -> Dict[str, Any]:
        """
        检查并执行批量预测
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 预测执行结果
        """
        try:
            self.current_status = StartupTaskStatus.CHECKING_PREDICTION
            logger.info("阶段2: 检查批量预测状态")
            
            today = date.today()
            
            # 检查是否已完成
            is_complete = await self._is_batch_prediction_complete(db, today)
            
            if is_complete:
                logger.info("✓ 批量预测检查通过，当日预测已存在")
                return {
                    'status': 'already_complete',
                    'message': '当日批量预测已完成'
                }
            
            # 执行批量预测
            self.current_status = StartupTaskStatus.PREDICTING
            logger.info("开始执行批量预测")
            
            prediction_result = await knn_batch_predict_service.execute_batch_prediction(
                db, force=False  # 系统自动触发，不强制
            )
            
            logger.info(f"✓ 批量预测完成: 成功{prediction_result['success']}/{prediction_result['total']}")
            
            return {
                'status': 'executed',
                'prediction_result': prediction_result
            }
            
        except Exception as e:
            logger.error(f"批量预测执行失败: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    async def _is_kline_data_complete(self, db, target_date: date) -> tuple[bool, list[str]]:
        """
        判断当日K线数据是否完整
        
        Args:
            db: 数据库会话
            target_date: 目标日期
            
        Returns:
            tuple: (是否完整, 缺失股票列表)
        """
        try:
            missing_stocks = await kline_data_checker.get_missing_stocks(db, target_date)
            is_complete = len(missing_stocks) == 0
            return is_complete, missing_stocks
        except Exception as e:
            logger.error(f"检查K线数据完整性失败: {e}")
            # 出错时假设不完整，返回空列表
            return False, []
    
    async def _is_batch_prediction_complete(self, db, target_date: date) -> bool:
        """
        判断当日批量预测是否已完成
        
        Args:
            db: 数据库会话
            target_date: 目标日期
            
        Returns:
            bool: 是否已完成
        """
        try:
            from app.models.knn_batch_prediction import KNNBatchPrediction
            
            # 查询当日预测记录数
            count = db.query(KNNBatchPrediction).filter(
                KNNBatchPrediction.batch_date == target_date
            ).count()
            
            # 如果有记录，认为已完成
            is_complete = count > 0
            
            if is_complete:
                logger.info(f"发现{count}条当日预测记录")
            
            return is_complete
            
        except Exception as e:
            logger.error(f"检查批量预测状态失败: {e}")
            # 出错时假设未完成
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """
        获取当前任务状态
        
        Returns:
            Dict[str, Any]: 状态信息
        """
        return {
            'current_status': self.current_status.value,
            'is_running': self.is_running,
            'last_run_time': self.last_run_time.isoformat() if self.last_run_time else None,
            'last_run_date': self.last_run_date.isoformat() if self.last_run_date else None,
            'last_result': self.last_result
        }


# 全局服务实例
startup_task_service = StartupTaskService()

