"""
批量更新性能监控器
==================

监控批量更新任务的性能指标，包括：
1. 任务执行时间
2. 数据获取成功率
3. 计算成功率
4. 数据库更新性能
5. 内存使用情况
6. 系统资源监控

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

import logging
import time
import psutil
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """性能指标数据类"""
    task_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_stocks: int = 0
    processed_stocks: int = 0
    success_count: int = 0
    error_count: int = 0
    
    # 时间指标
    total_execution_time: float = 0.0
    avg_time_per_stock: float = 0.0
    data_fetch_time: float = 0.0
    calculation_time: float = 0.0
    database_update_time: float = 0.0
    
    # 成功率指标
    data_fetch_success_rate: float = 0.0
    calculation_success_rate: float = 0.0
    database_update_success_rate: float = 0.0
    overall_success_rate: float = 0.0
    
    # 系统资源指标
    peak_memory_usage: float = 0.0
    avg_cpu_usage: float = 0.0
    peak_cpu_usage: float = 0.0
    
    # 详细统计
    stage_stats: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    error_stats: Dict[str, int] = field(default_factory=dict)


class BatchUpdatePerformanceMonitor:
    """批量更新性能监控器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 性能数据存储
        self.active_tasks: Dict[str, PerformanceMetrics] = {}
        self.completed_tasks: Dict[str, PerformanceMetrics] = {}
        self.performance_history: deque = deque(maxlen=100)  # 保留最近100个任务
        
        # 系统监控
        self.system_monitor_active = False
        self.system_monitor_thread: Optional[threading.Thread] = None
        self.system_metrics: Dict[str, List[float]] = defaultdict(list)
        
        # 监控配置
        self.monitor_interval = 5.0  # 监控间隔（秒）
        self.max_history_size = 1000
        
        self.logger.info("批量更新性能监控器初始化完成")
    
    def start_task_monitoring(self, task_id: str, total_stocks: int) -> PerformanceMetrics:
        """
        开始任务监控
        
        Args:
            task_id: 任务ID
            total_stocks: 总股票数
            
        Returns:
            PerformanceMetrics: 性能指标对象
        """
        try:
            metrics = PerformanceMetrics(
                task_id=task_id,
                start_time=datetime.now(),
                total_stocks=total_stocks
            )
            
            self.active_tasks[task_id] = metrics
            
            # 启动系统监控（如果未启动）
            if not self.system_monitor_active:
                self._start_system_monitoring()
            
            self.logger.info(f"开始监控任务 {task_id}，总股票数: {total_stocks}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"开始任务监控失败: {str(e)}")
            return PerformanceMetrics(task_id=task_id, start_time=datetime.now(), total_stocks=total_stocks)
    
    def update_task_progress(self, task_id: str, processed_stocks: int, 
                           success_count: int, error_count: int):
        """
        更新任务进度
        
        Args:
            task_id: 任务ID
            processed_stocks: 已处理股票数
            success_count: 成功数量
            error_count: 错误数量
        """
        try:
            if task_id not in self.active_tasks:
                return
            
            metrics = self.active_tasks[task_id]
            metrics.processed_stocks = processed_stocks
            metrics.success_count = success_count
            metrics.error_count = error_count
            
            # 计算平均时间
            if processed_stocks > 0:
                elapsed_time = (datetime.now() - metrics.start_time).total_seconds()
                metrics.avg_time_per_stock = elapsed_time / processed_stocks
            
            # 计算成功率
            if processed_stocks > 0:
                metrics.overall_success_rate = (success_count / processed_stocks) * 100
            
        except Exception as e:
            self.logger.error(f"更新任务进度失败: {str(e)}")
    
    def record_stage_performance(self, task_id: str, stage: str, 
                               execution_time: float, success: bool, 
                               error_type: Optional[str] = None):
        """
        记录阶段性能
        
        Args:
            task_id: 任务ID
            stage: 阶段名称
            execution_time: 执行时间
            success: 是否成功
            error_type: 错误类型
        """
        try:
            if task_id not in self.active_tasks:
                return
            
            metrics = self.active_tasks[task_id]
            
            # 初始化阶段统计
            if stage not in metrics.stage_stats:
                metrics.stage_stats[stage] = {
                    'total_count': 0,
                    'success_count': 0,
                    'error_count': 0,
                    'total_time': 0.0,
                    'avg_time': 0.0,
                    'success_rate': 0.0
                }
            
            stage_stat = metrics.stage_stats[stage]
            stage_stat['total_count'] += 1
            stage_stat['total_time'] += execution_time
            stage_stat['avg_time'] = stage_stat['total_time'] / stage_stat['total_count']
            
            if success:
                stage_stat['success_count'] += 1
            else:
                stage_stat['error_count'] += 1
                if error_type:
                    metrics.error_stats[error_type] = metrics.error_stats.get(error_type, 0) + 1
            
            stage_stat['success_rate'] = (stage_stat['success_count'] / stage_stat['total_count']) * 100
            
            # 更新总体时间统计
            if stage == 'stock_data_update':
                metrics.data_fetch_time += execution_time
            elif stage == 'roc_table_update':
                metrics.calculation_time += execution_time
            elif stage == 'magic_sort_update':
                metrics.database_update_time += execution_time
            
        except Exception as e:
            self.logger.error(f"记录阶段性能失败: {str(e)}")
    
    def complete_task_monitoring(self, task_id: str) -> Optional[PerformanceMetrics]:
        """
        完成任务监控
        
        Args:
            task_id: 任务ID
            
        Returns:
            Optional[PerformanceMetrics]: 完成的性能指标
        """
        try:
            if task_id not in self.active_tasks:
                return None
            
            metrics = self.active_tasks[task_id]
            metrics.end_time = datetime.now()
            metrics.total_execution_time = (metrics.end_time - metrics.start_time).total_seconds()
            
            # 计算最终成功率
            if metrics.processed_stocks > 0:
                metrics.overall_success_rate = (metrics.success_count / metrics.processed_stocks) * 100
            
            # 计算各阶段成功率
            for stage, stats in metrics.stage_stats.items():
                if stage == 'stock_data_update':
                    metrics.data_fetch_success_rate = stats['success_rate']
                elif stage == 'roc_table_update':
                    metrics.calculation_success_rate = stats['success_rate']
                elif stage == 'magic_sort_update':
                    metrics.database_update_success_rate = stats['success_rate']
            
            # 获取系统资源指标
            self._update_system_metrics(metrics)
            
            # 移动到已完成任务
            self.completed_tasks[task_id] = metrics
            del self.active_tasks[task_id]
            
            # 添加到历史记录
            self.performance_history.append(metrics)
            
            self.logger.info(f"任务 {task_id} 监控完成，总耗时: {metrics.total_execution_time:.2f}秒")
            return metrics
            
        except Exception as e:
            self.logger.error(f"完成任务监控失败: {str(e)}")
            return None
    
    def _start_system_monitoring(self):
        """启动系统监控"""
        try:
            if self.system_monitor_active:
                return
            
            self.system_monitor_active = True
            self.system_monitor_thread = threading.Thread(target=self._system_monitor_loop, daemon=True)
            self.system_monitor_thread.start()
            
            self.logger.info("系统监控已启动")
            
        except Exception as e:
            self.logger.error(f"启动系统监控失败: {str(e)}")
    
    def _system_monitor_loop(self):
        """系统监控循环"""
        try:
            while self.system_monitor_active:
                # 获取系统指标
                memory_usage = psutil.virtual_memory().percent
                cpu_usage = psutil.cpu_percent(interval=1)
                
                # 存储指标
                self.system_metrics['memory'].append(memory_usage)
                self.system_metrics['cpu'].append(cpu_usage)
                
                # 限制历史记录大小
                for key in self.system_metrics:
                    if len(self.system_metrics[key]) > self.max_history_size:
                        self.system_metrics[key] = self.system_metrics[key][-self.max_history_size:]
                
                # 更新活跃任务的系统指标
                for task_id, metrics in self.active_tasks.items():
                    metrics.peak_memory_usage = max(metrics.peak_memory_usage, memory_usage)
                    metrics.peak_cpu_usage = max(metrics.peak_cpu_usage, cpu_usage)
                    
                    # 计算平均CPU使用率
                    if len(self.system_metrics['cpu']) > 0:
                        metrics.avg_cpu_usage = sum(self.system_metrics['cpu']) / len(self.system_metrics['cpu'])
                
                time.sleep(self.monitor_interval)
                
        except Exception as e:
            self.logger.error(f"系统监控循环异常: {str(e)}")
        finally:
            self.system_monitor_active = False
    
    def _update_system_metrics(self, metrics: PerformanceMetrics):
        """更新系统指标到性能指标"""
        try:
            if self.system_metrics['memory']:
                metrics.peak_memory_usage = max(self.system_metrics['memory'])
            
            if self.system_metrics['cpu']:
                metrics.avg_cpu_usage = sum(self.system_metrics['cpu']) / len(self.system_metrics['cpu'])
                metrics.peak_cpu_usage = max(self.system_metrics['cpu'])
                
        except Exception as e:
            self.logger.error(f"更新系统指标失败: {str(e)}")
    
    def get_task_performance(self, task_id: str) -> Optional[PerformanceMetrics]:
        """
        获取任务性能指标
        
        Args:
            task_id: 任务ID
            
        Returns:
            Optional[PerformanceMetrics]: 性能指标
        """
        if task_id in self.active_tasks:
            return self.active_tasks[task_id]
        elif task_id in self.completed_tasks:
            return self.completed_tasks[task_id]
        else:
            return None
    
    def get_performance_statistics(self) -> Dict[str, Any]:
        """
        获取性能统计信息
        
        Returns:
            Dict[str, Any]: 性能统计
        """
        try:
            if not self.completed_tasks:
                return {
                    'total_tasks': 0,
                    'active_tasks': len(self.active_tasks),
                    'message': '暂无完成的任务数据'
                }
            
            # 计算总体统计
            total_tasks = len(self.completed_tasks)
            total_stocks = sum(metrics.total_stocks for metrics in self.completed_tasks.values())
            total_processed = sum(metrics.processed_stocks for metrics in self.completed_tasks.values())
            total_success = sum(metrics.success_count for metrics in self.completed_tasks.values())
            total_errors = sum(metrics.error_count for metrics in self.completed_tasks.values())
            
            # 计算平均指标
            avg_execution_time = sum(metrics.total_execution_time for metrics in self.completed_tasks.values()) / total_tasks
            avg_success_rate = sum(metrics.overall_success_rate for metrics in self.completed_tasks.values()) / total_tasks
            avg_time_per_stock = sum(metrics.avg_time_per_stock for metrics in self.completed_tasks.values()) / total_tasks
            
            # 计算系统资源指标
            avg_memory_usage = sum(metrics.peak_memory_usage for metrics in self.completed_tasks.values()) / total_tasks
            avg_cpu_usage = sum(metrics.avg_cpu_usage for metrics in self.completed_tasks.values()) / total_tasks
            
            # 最近任务统计
            recent_tasks = list(self.completed_tasks.values())[-10:] if self.completed_tasks else []
            
            return {
                'total_tasks': total_tasks,
                'active_tasks': len(self.active_tasks),
                'total_stocks': total_stocks,
                'total_processed': total_processed,
                'total_success': total_success,
                'total_errors': total_errors,
                'overall_success_rate': (total_success / total_processed * 100) if total_processed > 0 else 0,
                'avg_execution_time': avg_execution_time,
                'avg_success_rate': avg_success_rate,
                'avg_time_per_stock': avg_time_per_stock,
                'avg_memory_usage': avg_memory_usage,
                'avg_cpu_usage': avg_cpu_usage,
                'recent_tasks': [
                    {
                        'task_id': metrics.task_id,
                        'total_stocks': metrics.total_stocks,
                        'processed_stocks': metrics.processed_stocks,
                        'success_count': metrics.success_count,
                        'error_count': metrics.error_count,
                        'execution_time': metrics.total_execution_time,
                        'success_rate': metrics.overall_success_rate,
                        'start_time': metrics.start_time.isoformat(),
                        'end_time': metrics.end_time.isoformat() if metrics.end_time else None
                    }
                    for metrics in recent_tasks
                ]
            }
            
        except Exception as e:
            self.logger.error(f"获取性能统计失败: {str(e)}")
            return {}
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """
        获取系统指标
        
        Returns:
            Dict[str, Any]: 系统指标
        """
        try:
            current_memory = psutil.virtual_memory().percent
            current_cpu = psutil.cpu_percent(interval=1)
            
            return {
                'current_memory_usage': current_memory,
                'current_cpu_usage': current_cpu,
                'memory_history': self.system_metrics['memory'][-60:],  # 最近60个数据点
                'cpu_history': self.system_metrics['cpu'][-60:],
                'monitor_active': self.system_monitor_active,
                'monitor_interval': self.monitor_interval
            }
            
        except Exception as e:
            self.logger.error(f"获取系统指标失败: {str(e)}")
            return {}
    
    def stop_system_monitoring(self):
        """停止系统监控"""
        try:
            self.system_monitor_active = False
            if self.system_monitor_thread and self.system_monitor_thread.is_alive():
                self.system_monitor_thread.join(timeout=5)
            
            self.logger.info("系统监控已停止")
            
        except Exception as e:
            self.logger.error(f"停止系统监控失败: {str(e)}")
    
    def clear_history(self):
        """清除历史数据"""
        try:
            self.completed_tasks.clear()
            self.performance_history.clear()
            self.system_metrics.clear()
            
            self.logger.info("性能监控历史数据已清除")
            
        except Exception as e:
            self.logger.error(f"清除历史数据失败: {str(e)}")


# 创建全局批量更新性能监控器实例
batch_update_performance_monitor = BatchUpdatePerformanceMonitor()
