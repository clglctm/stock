"""
性能优化服务
============

功能特性：
1. 并发控制
2. 内存管理
3. 性能监控
4. 资源限制

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
import psutil
import gc

logger = logging.getLogger(__name__)


class PerformanceOptimizer:
    """性能优化器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # 性能配置
        self.max_concurrent_tasks = 5  # 最大并发任务数
        self._semaphore: Optional[asyncio.Semaphore] = None  # 惰性初始化
        self._event_loop_id: Optional[int] = None  # 记录事件循环ID

    def _ensure_initialized(self) -> None:
        """确保异步原语已初始化（惰性初始化），支持跨事件循环"""
        try:
            current_loop = asyncio.get_running_loop()
            current_loop_id = id(current_loop)
        except RuntimeError:
            current_loop_id = None

        # 如果事件循环变化，需要重新初始化异步原语
        if self._event_loop_id != current_loop_id:
            self._semaphore = None
            self._event_loop_id = current_loop_id

        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.max_concurrent_tasks)
        
        # 内存配置
        self.max_memory_percent = 80  # 最大内存使用率
        self.gc_threshold = (700, 10, 10)  # GC阈值
        
        # 性能监控
        self.performance_metrics = []
        
        self.logger.info("性能优化器初始化完成")
    
    async def execute_with_concurrency_limit(
        self,
        tasks: List[Callable],
        max_concurrent: Optional[int] = None
    ) -> List[Any]:
        """
        在并发限制下执行任务

        Args:
            tasks: 任务列表
            max_concurrent: 最大并发数

        Returns:
            执行结果列表
        """
        if max_concurrent is None:
            max_concurrent = self.max_concurrent_tasks

        # 确保初始化，如果需要不同的并发数则创建新的
        if max_concurrent == self.max_concurrent_tasks:
            self._ensure_initialized()
            semaphore = self._semaphore
        else:
            semaphore = asyncio.Semaphore(max_concurrent)
        
        async def bounded_task(task):
            async with semaphore:
                if asyncio.iscoroutinefunction(task):
                    return await task()
                else:
                    return task()
        
        results = await asyncio.gather(*[bounded_task(task) for task in tasks])
        return results
    
    def check_memory_usage(self) -> Dict[str, Any]:
        """检查内存使用情况"""
        process = psutil.Process()
        memory_info = process.memory_info()
        memory_percent = process.memory_percent()
        
        return {
            'rss_mb': round(memory_info.rss / 1024 / 1024, 2),
            'vms_mb': round(memory_info.vms / 1024 / 1024, 2),
            'percent': round(memory_percent, 2),
            'available_mb': round(psutil.virtual_memory().available / 1024 / 1024, 2),
            'is_over_limit': memory_percent > self.max_memory_percent
        }
    
    def optimize_memory(self):
        """优化内存使用"""
        # 强制垃圾回收
        collected = gc.collect()
        
        self.logger.info(f"内存优化完成，回收 {collected} 个对象")
        
        return collected
    
    async def monitor_performance(
        self,
        task_name: str,
        func: Callable
    ) -> Any:
        """
        监控任务性能
        
        Args:
            task_name: 任务名称
            func: 要执行的函数
        
        Returns:
            函数执行结果
        """
        start_time = datetime.now()
        start_memory = self.check_memory_usage()
        
        try:
            # 执行任务
            if asyncio.iscoroutinefunction(func):
                result = await func()
            else:
                result = func()
            
            # 记录性能指标
            end_time = datetime.now()
            end_memory = self.check_memory_usage()
            
            execution_time = (end_time - start_time).total_seconds()
            memory_delta = end_memory['rss_mb'] - start_memory['rss_mb']
            
            self.performance_metrics.append({
                'task_name': task_name,
                'execution_time': execution_time,
                'start_memory': start_memory['rss_mb'],
                'end_memory': end_memory['rss_mb'],
                'memory_delta': memory_delta,
                'timestamp': datetime.now().isoformat()
            })
            
            return result
            
        except Exception as e:
            self.logger.error(f"任务执行失败 {task_name}: {e}")
            raise
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        if not self.performance_metrics:
            return {
                'total_tasks': 0,
                'average_time': 0,
                'average_memory_delta': 0
            }
        
        total_tasks = len(self.performance_metrics)
        avg_time = sum(m['execution_time'] for m in self.performance_metrics) / total_tasks
        avg_memory = sum(m['memory_delta'] for m in self.performance_metrics) / total_tasks
        
        return {
            'total_tasks': total_tasks,
            'average_time': round(avg_time, 3),
            'average_memory_delta': round(avg_memory, 2),
            'min_time': round(min(m['execution_time'] for m in self.performance_metrics), 3),
            'max_time': round(max(m['execution_time'] for m in self.performance_metrics), 3)
        }
    
    async def batch_process_with_rate_limit(
        self,
        items: List[Any],
        processor: Callable,
        batch_size: int = 10,
        delay_between_batches: float = 1.0
    ) -> List[Any]:
        """
        批量处理，带速率限制
        
        Args:
            items: 待处理项列表
            processor: 处理函数
            batch_size: 批次大小
            delay_between_batches: 批次间延迟（秒）
        
        Returns:
            处理结果列表
        """
        results = []
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            
            # 处理批次
            batch_results = await asyncio.gather(*[
                processor(item) for item in batch
            ])
            
            results.extend(batch_results)
            
            # 批次间延迟
            if i + batch_size < len(items):
                await asyncio.sleep(delay_between_batches)
        
        return results


# 创建全局实例
performance_optimizer = PerformanceOptimizer()
