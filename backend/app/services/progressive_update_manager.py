"""
渐进式更新管理器
===============

实现分层更新策略，优先处理重要股票，提高整体成功率。

功能特性：
1. 股票优先级分类
2. 分层更新机制
3. 失败重试策略
4. 增量更新支持
5. 异步错误处理
6. 进度跟踪和监控

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Callable
from collections import deque, defaultdict
import random

logger = logging.getLogger(__name__)


class StockPriority(Enum):
    """股票优先级枚举"""
    CRITICAL = "critical"      # 关键股票（市值前50）
    HIGH = "high"            # 高优先级（市值51-200）
    MEDIUM = "medium"        # 中等优先级（市值201-500）
    LOW = "low"             # 低优先级（市值500+）
    UNKNOWN = "unknown"      # 未知优先级


class UpdateStatus(Enum):
    """更新状态枚举"""
    PENDING = "pending"       # 等待处理
    PROCESSING = "processing" # 处理中
    SUCCESS = "success"      # 成功
    FAILED = "failed"        # 失败
    RETRYING = "retrying"    # 重试中
    SKIPPED = "skipped"      # 跳过


@dataclass
class StockInfo:
    """股票信息"""
    stock_code: str
    stock_name: str
    market_cap: float = 0.0
    priority: StockPriority = StockPriority.UNKNOWN
    last_update_time: Optional[datetime] = None
    success_rate: float = 1.0
    failure_count: int = 0
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class UpdateTask:
    """更新任务"""
    stock_info: StockInfo
    status: UpdateStatus = UpdateStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    data_count: int = 0


@dataclass
class UpdateBatch:
    """更新批次"""
    batch_id: str
    priority: StockPriority
    tasks: List[UpdateTask] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    success_count: int = 0
    failed_count: int = 0


class ProgressiveUpdateManager:
    """渐进式更新管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 任务队列（按优先级分组）
        self.task_queues: Dict[StockPriority, deque] = {
            priority: deque() for priority in StockPriority
        }
        
        # 正在处理的任务
        self.processing_tasks: Dict[str, UpdateTask] = {}
        
        # 完成的任务历史
        self.completed_tasks: List[UpdateTask] = []
        
        # 失败任务队列（用于重试）
        self.failed_tasks: deque = deque()
        
        # 配置参数
        self.config = {
            'batch_sizes': {
                StockPriority.CRITICAL: 5,    # 关键股票小批次处理
                StockPriority.HIGH: 10,       # 高优先级中等批次
                StockPriority.MEDIUM: 15,     # 中等优先级较大批次
                StockPriority.LOW: 20,        # 低优先级大批次
                StockPriority.UNKNOWN: 10      # 未知优先级默认批次
            },
            'batch_delays': {
                StockPriority.CRITICAL: 0.2,  # 关键股票短延迟
                StockPriority.HIGH: 0.5,      # 高优先级中等延迟
                StockPriority.MEDIUM: 1.0,    # 中等优先级较长延迟
                StockPriority.LOW: 2.0,       # 低优先级长延迟
                StockPriority.UNKNOWN: 1.0    # 未知优先级默认延迟
            },
            'max_retries': {
                StockPriority.CRITICAL: 5,    # 关键股票多重试
                StockPriority.HIGH: 3,        # 高优先级中等重试
                StockPriority.MEDIUM: 2,      # 中等优先级少重试
                StockPriority.LOW: 1,         # 低优先级最少重试
                StockPriority.UNKNOWN: 2      # 未知优先级默认重试
            },
            'parallel_workers': 5,             # 并行工作器数量
            'max_failed_tasks': 100,          # 最大失败任务数
            'retry_delay_base': 2.0,          # 重试基础延迟（减少）
            'retry_delay_max': 10.0           # 重试最大延迟（减少）
        }
        
        # 统计信息
        self.stats = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'successful_tasks': 0,
            'failed_tasks': 0,
            'retry_tasks': 0,
            'start_time': None,
            'end_time': None
        }
        
        # 回调函数
        self.progress_callback: Optional[Callable] = None
        self.completion_callback: Optional[Callable] = None
        
        # 控制标志
        self.is_running = False
        self.should_stop = False
        
        self.logger.info("渐进式更新管理器初始化完成")
    
    def set_progress_callback(self, callback: Callable):
        """设置进度回调函数"""
        self.progress_callback = callback
    
    def set_completion_callback(self, callback: Callable):
        """设置完成回调函数"""
        self.completion_callback = callback
    
    def add_stocks(self, stocks: List[Dict[str, Any]]):
        """添加股票到更新队列"""
        for stock_data in stocks:
            stock_info = self._create_stock_info(stock_data)
            task = UpdateTask(stock_info=stock_info)
            
            # 根据优先级添加到相应队列
            self.task_queues[stock_info.priority].append(task)
            self.stats['total_tasks'] += 1
        
        self.logger.info(f"添加了 {len(stocks)} 只股票到更新队列")
    
    def _create_stock_info(self, stock_data: Dict[str, Any]) -> StockInfo:
        """创建股票信息"""
        stock_code = stock_data.get('stock_code', '')
        stock_name = stock_data.get('stock_name', '')
        market_cap = stock_data.get('market_cap', 0.0)
        
        # 根据市值确定优先级
        priority = self._determine_priority(market_cap)
        
        # 获取历史成功率
        success_rate = stock_data.get('success_rate', 1.0)
        failure_count = stock_data.get('failure_count', 0)
        
        return StockInfo(
            stock_code=stock_code,
            stock_name=stock_name,
            market_cap=market_cap,
            priority=priority,
            success_rate=success_rate,
            failure_count=failure_count,
            max_retries=self.config['max_retries'][priority]
        )
    
    def _determine_priority(self, market_cap: float) -> StockPriority:
        """根据市值确定优先级"""
        if market_cap >= 1000:  # 1000亿以上
            return StockPriority.CRITICAL
        elif market_cap >= 500:  # 500-1000亿
            return StockPriority.HIGH
        elif market_cap >= 100:  # 100-500亿
            return StockPriority.MEDIUM
        elif market_cap > 0:     # 100亿以下
            return StockPriority.LOW
        else:
            return StockPriority.UNKNOWN
    
    async def start_progressive_update(self, update_func: Callable) -> Dict[str, Any]:
        """开始渐进式更新"""
        if self.is_running:
            raise Exception("更新任务已在运行中")
        
        self.is_running = True
        self.should_stop = False
        self.stats['start_time'] = datetime.now()
        
        try:
            # 启动并行工作器
            workers = []
            for i in range(self.config['parallel_workers']):
                worker = asyncio.create_task(
                    self._worker(update_func, f"worker-{i}")
                )
                workers.append(worker)
            
            # 等待所有工作器完成
            await asyncio.gather(*workers, return_exceptions=True)
            
            # 处理失败的任务
            await self._handle_failed_tasks(update_func)
            
            self.stats['end_time'] = datetime.now()
            
            # 生成最终报告
            report = self._generate_report()
            
            # 调用完成回调
            if self.completion_callback:
                await self.completion_callback(report)
            
            return report
            
        finally:
            self.is_running = False
    
    async def _worker(self, update_func: Callable, worker_id: str):
        """工作器协程"""
        self.logger.info(f"工作器 {worker_id} 启动")
        
        while not self.should_stop:
            # 按优先级顺序获取任务
            task = await self._get_next_task()
            if task is None:
                # 没有任务了，等待一段时间
                await asyncio.sleep(1)
                continue
            
            # 处理任务
            await self._process_task(task, update_func, worker_id)
            
            # 批次间延迟
            await self._apply_batch_delay(task.stock_info.priority)
    
    async def _get_next_task(self) -> Optional[UpdateTask]:
        """获取下一个任务（按优先级顺序）"""
        # 按优先级顺序检查队列
        for priority in [StockPriority.CRITICAL, StockPriority.HIGH, 
                        StockPriority.MEDIUM, StockPriority.LOW, StockPriority.UNKNOWN]:
            if self.task_queues[priority]:
                return self.task_queues[priority].popleft()
        
        # 检查失败任务队列
        if self.failed_tasks:
            return self.failed_tasks.popleft()
        
        return None
    
    async def _process_task(self, task: UpdateTask, update_func: Callable, worker_id: str):
        """处理单个任务"""
        task.status = UpdateStatus.PROCESSING
        task.start_time = datetime.now()
        self.processing_tasks[task.stock_info.stock_code] = task
        
        try:
            self.logger.info(f"工作器 {worker_id} 开始处理 {task.stock_info.stock_code}")
            
            # 调用更新函数
            result = await update_func(task.stock_info)
            
            # 严格成功判定：依赖回调的 success 字段
            if result.get('success', False):
                task.status = UpdateStatus.SUCCESS
                task.data_count = result.get('data_count', 0)
                self.stats['successful_tasks'] += 1
                self.logger.info(f"工作器 {worker_id} 成功处理 {task.stock_info.stock_code}")
            else:
                task.status = UpdateStatus.FAILED
                task.error_message = result.get('error', '未知错误')
                self.stats['failed_tasks'] += 1
                self.logger.warning(f"工作器 {worker_id} 处理失败 {task.stock_info.stock_code}: {task.error_message}")
                
                # 添加到重试队列
                await self._add_to_retry_queue(task)
        
        except Exception as e:
            task.status = UpdateStatus.FAILED
            task.error_message = str(e)
            self.stats['failed_tasks'] += 1
            self.logger.error(f"工作器 {worker_id} 处理异常 {task.stock_info.stock_code}: {e}")
            
            # 添加到重试队列
            await self._add_to_retry_queue(task)
        
        finally:
            task.end_time = datetime.now()
            self.completed_tasks.append(task)
            if task.stock_info.stock_code in self.processing_tasks:
                del self.processing_tasks[task.stock_info.stock_code]
            
            self.stats['completed_tasks'] += 1
            
            # 调用进度回调
            if self.progress_callback:
                await self.progress_callback(self._get_progress_info())
    
    async def _add_to_retry_queue(self, task: UpdateTask):
        """添加任务到重试队列"""
        if task.retry_count < task.stock_info.max_retries:
            task.retry_count += 1
            task.status = UpdateStatus.RETRYING
            
            # 计算重试延迟
            delay = min(
                self.config['retry_delay_base'] * (2 ** task.retry_count),
                self.config['retry_delay_max']
            )
            
            # 添加随机抖动
            delay += random.uniform(0, delay * 0.1)
            
            self.logger.info(f"任务 {task.stock_info.stock_code} 将在 {delay:.2f} 秒后重试 (第 {task.retry_count} 次)")
            
            # 延迟后添加到重试队列
            await asyncio.sleep(delay)
            self.failed_tasks.append(task)
            self.stats['retry_tasks'] += 1
        else:
            self.logger.error(f"任务 {task.stock_info.stock_code} 重试次数已达上限，放弃处理")
    
    async def _apply_batch_delay(self, priority: StockPriority):
        """应用批次延迟"""
        delay = self.config['batch_delays'][priority]
        if delay > 0:
            await asyncio.sleep(delay)
    
    async def _handle_failed_tasks(self, update_func: Callable):
        """处理失败的任务"""
        if not self.failed_tasks:
            return
        
        self.logger.info(f"开始处理 {len(self.failed_tasks)} 个失败任务")
        
        # 创建专门的重试工作器
        retry_workers = []
        for i in range(min(2, len(self.failed_tasks))):  # 最多2个重试工作器
            worker = asyncio.create_task(
                self._retry_worker(update_func, f"retry-worker-{i}")
            )
            retry_workers.append(worker)
        
        # 等待重试工作器完成
        await asyncio.gather(*retry_workers, return_exceptions=True)
    
    async def _retry_worker(self, update_func: Callable, worker_id: str):
        """重试工作器"""
        self.logger.info(f"重试工作器 {worker_id} 启动")
        
        while self.failed_tasks and not self.should_stop:
            task = self.failed_tasks.popleft()
            await self._process_task(task, update_func, worker_id)
            
            # 重试任务间延迟
            await asyncio.sleep(1.0)
    
    def _get_progress_info(self) -> Dict[str, Any]:
        """获取进度信息"""
        total_tasks = self.stats['total_tasks']
        completed_tasks = self.stats['completed_tasks']
        successful_tasks = self.stats['successful_tasks']
        failed_tasks = self.stats['failed_tasks']
        
        # 统计数据条数
        total_data_count = sum(task.data_count for task in self.completed_tasks)
        
        # 修复进度计算：确保不超过100%
        progress_percentage = min((completed_tasks / max(total_tasks, 1)) * 100, 100.0)
        success_rate = (successful_tasks / max(completed_tasks, 1)) * 100

        # 阶段语义：processing / retrying / completed
        is_retrying = completed_tasks >= total_tasks and failed_tasks > 0
        if completed_tasks < total_tasks:
            stage = 'processing'
        elif is_retrying:
            stage = 'retrying'
        else:
            stage = 'completed'
        
        # 按优先级统计
        priority_stats = {}
        for priority in StockPriority:
            queue_size = len(self.task_queues[priority])
            processing_count = sum(1 for task in self.processing_tasks.values() 
                                 if task.stock_info.priority == priority)
            priority_stats[priority.value] = {
                'queue_size': queue_size,
                'processing_count': processing_count
            }
        
        return {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'successful_tasks': successful_tasks,
            'failed_tasks': failed_tasks,
            'retry_tasks': self.stats['retry_tasks'],
            'progress_percentage': round(progress_percentage, 2),
            'success_rate': round(success_rate, 2),
            'processing_tasks': len(self.processing_tasks),
            'failed_queue_size': len(self.failed_tasks),
            'priority_stats': priority_stats,
            'is_running': self.is_running,
            'is_retrying': is_retrying,
            'stage': stage,
            'remaining_failed_count': failed_tasks,
            'data_records_count': total_data_count
        }
    
    def _generate_report(self) -> Dict[str, Any]:
        """生成最终报告"""
        total_tasks = self.stats['total_tasks']
        successful_tasks = self.stats['successful_tasks']
        failed_tasks = self.stats['failed_tasks']
        
        success_rate = (successful_tasks / max(total_tasks, 1)) * 100
        
        # 计算处理时间
        if self.stats['start_time'] and self.stats['end_time']:
            processing_time = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        else:
            processing_time = 0
        
        # 按优先级统计
        priority_summary = {}
        for priority in StockPriority:
            tasks = [task for task in self.completed_tasks 
                    if task.stock_info.priority == priority]
            priority_summary[priority.value] = {
                'total': len(tasks),
                'successful': sum(1 for task in tasks if task.status == UpdateStatus.SUCCESS),
                'failed': sum(1 for task in tasks if task.status == UpdateStatus.FAILED)
            }
        
        return {
            'total_tasks': total_tasks,
            'successful_tasks': successful_tasks,
            'failed_tasks': failed_tasks,
            'success_rate': round(success_rate, 2),
            'processing_time': round(processing_time, 2),
            'priority_summary': priority_summary,
            'start_time': self.stats['start_time'].isoformat() if self.stats['start_time'] else None,
            'end_time': self.stats['end_time'].isoformat() if self.stats['end_time'] else None
        }
    
    def stop_update(self):
        """停止更新"""
        self.should_stop = True
        self.logger.info("渐进式更新已停止")
    
    def reset(self):
        """重置管理器状态"""
        for queue in self.task_queues.values():
            queue.clear()
        
        self.processing_tasks.clear()
        self.completed_tasks.clear()
        self.failed_tasks.clear()
        
        self.stats = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'successful_tasks': 0,
            'failed_tasks': 0,
            'retry_tasks': 0,
            'start_time': None,
            'end_time': None
        }
        
        self.is_running = False
        self.should_stop = False
        
        self.logger.info("渐进式更新管理器已重置")


# 创建全局实例
progressive_update_manager = ProgressiveUpdateManager()
