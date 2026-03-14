"""
神奇排序进度跟踪器
================

专门用于神奇排序批量更新的进度跟踪：
1. 四阶段进度跟踪
2. 实时统计信息收集
3. 错误信息分类整理
4. 性能指标监控

特点：
- 独立的进度跟踪系统
- 支持四阶段进度监控
- 详细的统计信息
- 内存高效存储

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import threading

logger = logging.getLogger(__name__)


@dataclass
class StageProgress:
    """阶段进度数据类"""
    name: str
    description: str
    icon: str
    order: int
    progress_percentage: float
    status: str  # 'pending', 'active', 'completed', 'error'
    processed_stocks: int
    total_stocks: int
    success_count: int
    error_count: int
    current_stock: Optional[str] = None
    estimated_time_remaining: Optional[int] = None
    error_message: Optional[str] = None
    recent_errors: Optional[List[Dict[str, Any]]] = None
    execution_time: Optional[float] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class FourStageProgress:
    """四阶段进度数据类"""
    task_id: str
    status: str
    total_stocks: int
    initial_total_stocks: int  # 权威初始总数
    processed_stocks: int
    success_count: int
    error_count: int
    progress_percentage: float
    active_stage: Optional[str] = None
    stage_progress: Dict[str, StageProgress] = None
    processing_stats: Optional[Dict[str, Any]] = None
    created_at: datetime = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class MagicSortProgressTracker:
    """
    神奇排序进度跟踪器
    
    专门用于跟踪神奇排序批量更新的四阶段进度
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._progress_storage = {}  # 存储进度数据
        self._lock = threading.Lock()  # 线程锁
        
        # 四阶段定义
        self.stages = {
            'stock_data_update': {
                'name': '股票数据更新',
                'description': '从外部数据源获取19项核心财务指标的最新数据',
                'icon': '📊',
                'order': 1
            },
            'roc_table_update': {
                'name': 'ROC计算',
                'description': '计算有形资本回报率并更新ROC排序表',
                'icon': '📈',
                'order': 2
            },
            'roe_table_update': {
                'name': 'ROE计算',
                'description': '计算企业收益率并更新ROE排序表',
                'icon': '📉',
                'order': 3
            },
            'magic_sort_update': {
                'name': '神奇排序更新',
                'description': '计算神奇得分并更新综合排序表',
                'icon': '🎯',
                'order': 4
            }
        }
        
        self.logger.info("神奇排序进度跟踪器初始化完成")

    def initialize_task_progress(self, task_id: str, total_stocks: int) -> None:
        """
        初始化任务进度
        
        Args:
            task_id: 任务ID
            total_stocks: 总股票数量
        """
        try:
            with self._lock:


                # 初始化四阶段进度
                stage_progress = {}
                for stage_key, stage_info in self.stages.items():
                    stage_progress[stage_key] = StageProgress(
                        name=stage_info['name'],
                        description=stage_info['description'],
                        icon=stage_info['icon'],
                        order=stage_info['order'],
                        progress_percentage=0.0,
                        status='pending',
                        processed_stocks=0,
                        total_stocks=total_stocks,
                        success_count=0,
                        error_count=0
                    )
                
                # 创建四阶段进度对象
                four_stage_progress = FourStageProgress(
                    task_id=task_id,
                    status='pending',
                    total_stocks=total_stocks,
                    initial_total_stocks=total_stocks,  # 权威初始总数
                    processed_stocks=0,
                    success_count=0,
                    error_count=0,
                    progress_percentage=0.0,
                    stage_progress=stage_progress,
                    processing_stats={
                        'avg_execution_time': 0.0,
                        'total_execution_time': 0.0,
                        'data_quality_score': 0.0,
                        'memory_usage': 0
                    },
                    created_at=datetime.utcnow()
                )
                
                self._progress_storage[task_id] = four_stage_progress
                
                self.logger.info(f"初始化任务进度: {task_id}, 股票数量: {total_stocks}")
                
        except Exception as e:
            self.logger.error(f"初始化任务进度失败: {e}")

    def update_stage_progress(
        self,
        task_id: str,
        stage_key: str,
        status: Optional[str] = None,
        progress_percentage: Optional[float] = None,
        processed_stocks: Optional[int] = None,
        success_count: Optional[int] = None,
        error_count: Optional[int] = None,
        current_stock: Optional[str] = None,
        estimated_time_remaining: Optional[int] = None,
        error_message: Optional[str] = None
    ) -> None:
        """
        更新阶段进度
        
        Args:
            task_id: 任务ID
            stage_key: 阶段键
            status: 状态
            progress_percentage: 进度百分比
            processed_stocks: 已处理股票数
            success_count: 成功数量
            error_count: 失败数量
            current_stock: 当前处理股票
            estimated_time_remaining: 预计剩余时间
            error_message: 错误信息
        """
        try:
            with self._lock:
                if task_id not in self._progress_storage:
                    self.logger.warning(f"任务 {task_id} 不存在，跳过进度更新")
                    return
                
                progress = self._progress_storage[task_id]
                
                if stage_key not in progress.stage_progress:
                    self.logger.warning(f"阶段 {stage_key} 不存在，跳过进度更新")
                    return
                
                stage = progress.stage_progress[stage_key]
                
                # 更新阶段信息
                if status is not None:
                    stage.status = status
                    if status == 'active':
                        stage.start_time = datetime.utcnow()
                        progress.active_stage = stage_key
                    elif status in ['completed', 'error']:
                        stage.end_time = datetime.utcnow()
                        if stage.start_time:
                            stage.execution_time = (stage.end_time - stage.start_time).total_seconds()
                
                if progress_percentage is not None:
                    stage.progress_percentage = progress_percentage
                
                if processed_stocks is not None:
                    stage.processed_stocks = processed_stocks
                
                if success_count is not None:
                    stage.success_count = success_count
                
                if error_count is not None:
                    stage.error_count = error_count
                
                if current_stock is not None:
                    stage.current_stock = current_stock
                
                if estimated_time_remaining is not None:
                    stage.estimated_time_remaining = estimated_time_remaining
                
                if error_message is not None:
                    stage.error_message = error_message
                
                # 更新总体进度
                self._update_overall_progress(progress)
                
                self.logger.debug(f"更新阶段进度: {task_id}/{stage_key}, 状态: {stage.status}, 进度: {stage.progress_percentage:.1f}%")
                
        except Exception as e:
            self.logger.error(f"更新阶段进度失败: {e}")

    def _update_overall_progress(self, progress: FourStageProgress) -> None:
        """
        更新总体进度
        
        Args:
            progress: 四阶段进度对象
        """
        try:
            # 计算总体进度
            total_stages = len(self.stages)
            completed_stages = 0
            
            total_processed = 0
            total_success = 0
            total_error = 0
            
            for stage in progress.stage_progress.values():
                if stage.status == 'completed':
                    completed_stages += 1
                elif stage.status == 'active':
                    # 当前活跃阶段的进度按比例计算
                    stage_weight = 1.0 / total_stages
                    total_processed += int(stage.processed_stocks * stage_weight)
                    total_success += int(stage.success_count * stage_weight)
                    total_error += int(stage.error_count * stage_weight)
                elif stage.status in ['completed', 'error']:
                    # 已完成阶段的全部计算
                    stage_weight = 1.0 / total_stages
                    total_processed += int(stage.processed_stocks * stage_weight)
                    total_success += int(stage.success_count * stage_weight)
                    total_error += int(stage.error_count * stage_weight)
            
            # 计算总体进度百分比
            if total_stages > 0:
                progress.progress_percentage = (completed_stages / total_stages) * 100
            
            # 更新总体统计
            progress.processed_stocks = total_processed
            progress.success_count = total_success
            progress.error_count = total_error
            
            # 更新处理统计
            self._update_processing_stats(progress)
            
        except Exception as e:
            self.logger.error(f"更新总体进度失败: {e}")

    def _update_processing_stats(self, progress: FourStageProgress) -> None:
        """
        更新处理统计信息
        
        Args:
            progress: 四阶段进度对象
        """
        try:
            if not progress.processing_stats:
                progress.processing_stats = {}
            
            # 计算平均执行时间
            total_time = 0.0
            active_stages = 0
            
            for stage in progress.stage_progress.values():
                if stage.execution_time:
                    total_time += stage.execution_time
                if stage.status == 'active':
                    active_stages += 1
            
            if active_stages > 0:
                progress.processing_stats['avg_execution_time'] = total_time / active_stages
            
            progress.processing_stats['total_execution_time'] = total_time
            
            # 计算数据质量评分
            if progress.total_stocks > 0:
                success_rate = progress.success_count / progress.total_stocks
                progress.processing_stats['data_quality_score'] = success_rate
            
            # 模拟内存使用（实际应该从系统获取）
            progress.processing_stats['memory_usage'] = len(str(progress)) * 1024  # 简单估算
            
        except Exception as e:
            self.logger.error(f"更新处理统计失败: {e}")

    def add_stage_error(
        self,
        task_id: str,
        stage_key: str,
        stock_code: str,
        error_message: str
    ) -> None:
        """
        添加阶段错误
        
        Args:
            task_id: 任务ID
            stage_key: 阶段键
            stock_code: 股票代码
            error_message: 错误信息
        """
        try:
            with self._lock:
                if task_id not in self._progress_storage:
                    return
                
                progress = self._progress_storage[task_id]
                
                if stage_key not in progress.stage_progress:
                    return
                
                stage = progress.stage_progress[stage_key]
                
                # 初始化错误列表
                if not stage.recent_errors:
                    stage.recent_errors = []
                
                # 添加错误
                error_info = {
                    'stock_code': stock_code,
                    'message': error_message,
                    'timestamp': datetime.utcnow().isoformat()
                }
                
                stage.recent_errors.append(error_info)
                
                # 保持最近20个错误
                if len(stage.recent_errors) > 20:
                    stage.recent_errors = stage.recent_errors[-20:]
                
                self.logger.debug(f"添加阶段错误: {task_id}/{stage_key}/{stock_code}")
                
        except Exception as e:
            self.logger.error(f"添加阶段错误失败: {e}")

    def complete_task(self, task_id: str) -> None:
        """
        完成任务
        
        Args:
            task_id: 任务ID
        """
        try:
            with self._lock:
                if task_id not in self._progress_storage:
                    return
                
                progress = self._progress_storage[task_id]
                progress.status = 'completed'
                progress.completed_at = datetime.utcnow()
                
                # 确保所有阶段都标记为完成
                for stage in progress.stage_progress.values():
                    if stage.status == 'active':
                        stage.status = 'completed'
                        stage.end_time = datetime.utcnow()
                        if stage.start_time:
                            stage.execution_time = (stage.end_time - stage.start_time).total_seconds()
                
                # 最终更新总体进度
                progress.progress_percentage = 100.0
                self._update_overall_progress(progress)
                
                self.logger.info(f"任务完成: {task_id}")
                
        except Exception as e:
            self.logger.error(f"完成任务失败: {e}")

    def fail_task(self, task_id: str, error_message: str) -> None:
        """
        任务失败
        
        Args:
            task_id: 任务ID
            error_message: 错误信息
        """
        try:
            with self._lock:
                if task_id not in self._progress_storage:
                    return
                
                progress = self._progress_storage[task_id]
                progress.status = 'failed'
                progress.completed_at = datetime.utcnow()
                
                # 标记当前活跃阶段为错误
                if progress.active_stage:
                    stage = progress.stage_progress[progress.active_stage]
                    stage.status = 'error'
                    stage.error_message = error_message
                    stage.end_time = datetime.utcnow()
                    if stage.start_time:
                        stage.execution_time = (stage.end_time - stage.start_time).total_seconds()
                
                self.logger.info(f"任务失败: {task_id}, 错误: {error_message}")
                
        except Exception as e:
            self.logger.error(f"任务失败处理失败: {e}")

    def get_task_progress(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务进度
        
        Args:
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 进度信息
        """
        try:
            with self._lock:
                if task_id not in self._progress_storage:
                    return None
                
                progress = self._progress_storage[task_id]
                
                # 转换为字典格式
                progress_dict = {
                    'task_id': progress.task_id,
                    'status': progress.status,
                    'total_stocks': progress.total_stocks,
                    'initial_total_stocks': progress.initial_total_stocks,  # 权威初始总数
                    'processed_stocks': progress.processed_stocks,
                    'success_count': progress.success_count,
                    'error_count': progress.error_count,
                    'progress_percentage': progress.progress_percentage,
                    'active_stage': progress.active_stage,
                    'stage_progress': {},
                    'processing_stats': progress.processing_stats,
                    'is_four_stage_mode': True,
                    'created_at': progress.created_at.isoformat() if progress.created_at else None,
                    'started_at': progress.started_at.isoformat() if progress.started_at else None,
                    'completed_at': progress.completed_at.isoformat() if progress.completed_at else None
                }
                
                # 转换阶段进度
                for stage_key, stage in progress.stage_progress.items():
                    progress_dict['stage_progress'][stage_key] = {
                        'name': stage.name,
                        'description': stage.description,
                        'icon': stage.icon,
                        'order': stage.order,
                        'progress_percentage': stage.progress_percentage,
                        'status': stage.status,
                        'processed_stocks': stage.processed_stocks,
                        'total_stocks': stage.total_stocks,
                        'success_count': stage.success_count,
                        'error_count': stage.error_count,
                        'current_stock': stage.current_stock,
                        'estimated_time_remaining': stage.estimated_time_remaining,
                        'error_message': stage.error_message,
                        'recent_errors': stage.recent_errors,
                        'execution_time': stage.execution_time
                    }
                
                return progress_dict
                
        except Exception as e:
            self.logger.error(f"获取任务进度失败: {e}")
            return None

    def get_task_statistics(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务统计信息
        
        Args:
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            with self._lock:
                if task_id not in self._progress_storage:
                    return {}
                
                progress = self._progress_storage[task_id]
                
                statistics = {
                    'task_id': task_id,
                    'status': progress.status,
                    'total_stocks': progress.total_stocks,
                    'success_count': progress.success_count,
                    'error_count': progress.error_count,
                    'success_rate': (progress.success_count / progress.total_stocks * 100) if progress.total_stocks > 0 else 0,
                    'execution_time': progress.processing_stats.get('total_execution_time', 0) if progress.processing_stats else 0,
                    'data_quality_score': progress.processing_stats.get('data_quality_score', 0) if progress.processing_stats else 0,
                    'stage_statistics': {}
                }
                
                # 各阶段统计
                for stage_key, stage in progress.stage_progress.items():
                    statistics['stage_statistics'][stage_key] = {
                        'name': stage.name,
                        'status': stage.status,
                        'success_count': stage.success_count,
                        'error_count': stage.error_count,
                        'execution_time': stage.execution_time,
                        'success_rate': (stage.success_count / stage.total_stocks * 100) if stage.total_stocks > 0 else 0
                    }
                
                return statistics
                
        except Exception as e:
            self.logger.error(f"获取任务统计信息失败: {e}")
            return {}

    def cleanup_old_tasks(self, max_age_hours: int = 24) -> None:
        """
        清理旧任务数据
        
        Args:
            max_age_hours: 最大保留时间（小时）
        """
        try:
            with self._lock:
                current_time = datetime.utcnow()
                cutoff_time = current_time - timedelta(hours=max_age_hours)
                
                tasks_to_remove = []
                
                for task_id, progress in self._progress_storage.items():
                    if progress.created_at and progress.created_at < cutoff_time:
                        tasks_to_remove.append(task_id)
                
                for task_id in tasks_to_remove:
                    del self._progress_storage[task_id]
                
                if tasks_to_remove:
                    self.logger.info(f"清理了 {len(tasks_to_remove)} 个旧任务数据")
                
        except Exception as e:
            self.logger.error(f"清理旧任务数据失败: {e}")


# 创建单例实例
magic_sort_progress_tracker = MagicSortProgressTracker()
