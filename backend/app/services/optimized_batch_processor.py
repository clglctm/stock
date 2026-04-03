"""
优化的批量处理器
===============

实现高性能的批量数据处理，支持并发控制、智能重试和性能监控。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import logging
import asyncio
import time
from typing import Dict, Any, List, Optional, Tuple, Callable
from datetime import datetime
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.services.intelligent_data_router import intelligent_data_router
from app.core.data_requirements import data_requirements_manager
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


@dataclass
class BatchProcessingConfig:
    """批量处理配置"""
    max_concurrent: int = 5
    batch_size: int = 10
    retry_attempts: int = 3
    timeout: int = 30
    progress_callback: Optional[Callable] = None


@dataclass
class ProcessingResult:
    """处理结果"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    processing_time: float = 0.0
    retry_count: int = 0


@dataclass
class BatchProcessingStats:
    """批量处理统计"""
    total_items: int = 0
    processed_items: int = 0
    success_count: int = 0
    error_count: int = 0
    total_processing_time: float = 0.0
    avg_processing_time: float = 0.0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class OptimizedBatchProcessor:
    """优化的批量处理器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._semaphore: Optional[asyncio.Semaphore] = None  # 惰性初始化
        self._event_loop_id: Optional[int] = None  # 记录事件循环ID
        self.stats = BatchProcessingStats()

        self.logger.info("优化批量处理器初始化完成")

    def _ensure_semaphore_initialized(self, max_concurrent: int) -> None:
        """确保信号量已初始化，支持跨事件循环"""
        try:
            current_loop = asyncio.get_running_loop()
            current_loop_id = id(current_loop)
        except RuntimeError:
            current_loop_id = None

        # 如果事件循环变化，需要重新初始化
        if self._event_loop_id != current_loop_id:
            self._semaphore = None
            self._event_loop_id = current_loop_id

        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(max_concurrent)

    async def process_batch_optimized(
        self,
        items: List[str],
        module_name: str,
        config: BatchProcessingConfig,
        processing_func: Callable
    ) -> Dict[str, Any]:
        """
        优化的批量处理

        Args:
            items: 待处理项目列表
            module_name: 模块名称
            config: 处理配置
            processing_func: 处理函数

        Returns:
            Dict[str, Any]: 处理结果
        """
        try:
            self.logger.info(f"开始优化批量处理，项目数量: {len(items)}, 模块: {module_name}")

            # 初始化统计信息
            self.stats = BatchProcessingStats(
                total_items=len(items),
                start_time=datetime.now()
            )

            # 惰性初始化信号量控制并发（支持跨事件循环）
            self._ensure_semaphore_initialized(config.max_concurrent)
            
            # 分批处理
            results = []
            batch_num = 0
            total_batches = (len(items) + config.batch_size - 1) // config.batch_size
            
            for i in range(0, len(items), config.batch_size):
                batch_num += 1
                batch_items = items[i:i + config.batch_size]
                
                self.logger.info(f"处理第 {batch_num}/{total_batches} 批，数量: {len(batch_items)}")
                
                # 并发处理当前批次
                batch_results = await self._process_batch_concurrent(
                    batch_items, module_name, config, processing_func
                )
                
                results.extend(batch_results)
                
                # 更新进度
                self._update_progress(batch_num, total_batches, config.progress_callback)
            
            # 完成处理
            self.stats.end_time = datetime.now()
            self.stats.processed_items = len(results)
            self.stats.success_count = sum(1 for r in results if r.success)
            self.stats.error_count = sum(1 for r in results if not r.success)
            self.stats.total_processing_time = (
                self.stats.end_time - self.stats.start_time
            ).total_seconds()
            
            if self.stats.processed_items > 0:
                self.stats.avg_processing_time = self.stats.total_processing_time / self.stats.processed_items
            
            # 生成结果报告
            result_report = self._generate_result_report(results)
            
            self.logger.info(f"批量处理完成: {result_report['summary']}")
            return result_report
            
        except Exception as e:
            self.logger.error(f"批量处理失败: {e}")
            raise DataSourceError("batch_processor", f"批量处理失败: {e}")
    
    async def _process_batch_concurrent(
        self,
        batch_items: List[str],
        module_name: str,
        config: BatchProcessingConfig,
        processing_func: Callable
    ) -> List[ProcessingResult]:
        """并发处理批次"""
        tasks = []
        
        for item in batch_items:
            task = self._process_item_with_semaphore(
                item, module_name, config, processing_func
            )
            tasks.append(task)
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(ProcessingResult(
                    success=False,
                    error=str(result),
                    processing_time=0.0
                ))
            else:
                processed_results.append(result)
        
        return processed_results
    
    async def _process_item_with_semaphore(
        self,
        item: str,
        module_name: str,
        config: BatchProcessingConfig,
        processing_func: Callable
    ) -> ProcessingResult:
        """使用信号量控制并发的单项处理"""
        async with self._semaphore:
            return await self._process_single_item_with_retry(
                item, module_name, config, processing_func
            )
    
    async def _process_single_item_with_retry(
        self,
        item: str,
        module_name: str,
        config: BatchProcessingConfig,
        processing_func: Callable
    ) -> ProcessingResult:
        """带重试机制的单项目处理"""
        start_time = time.time()
        last_error = None
        
        for attempt in range(config.retry_attempts):
            try:
                self.logger.debug(f"处理项目: {item}, 尝试: {attempt + 1}/{config.retry_attempts}")
                
                # 执行处理函数
                result = await asyncio.wait_for(
                    processing_func(item, module_name),
                    timeout=config.timeout
                )
                
                processing_time = time.time() - start_time
                
                return ProcessingResult(
                    success=True,
                    data=result,
                    processing_time=processing_time,
                    retry_count=attempt
                )
                
            except asyncio.TimeoutError:
                last_error = f"处理超时: {config.timeout}秒"
                self.logger.warning(f"项目 {item} 处理超时，尝试 {attempt + 1}/{config.retry_attempts}")
                
            except Exception as e:
                last_error = str(e)
                self.logger.warning(f"项目 {item} 处理失败: {e}, 尝试 {attempt + 1}/{config.retry_attempts}")
            
            # 如果不是最后一次尝试，等待后重试
            if attempt < config.retry_attempts - 1:
                wait_time = 2 ** attempt  # 指数退避
                await asyncio.sleep(wait_time)
        
        # 所有重试都失败
        processing_time = time.time() - start_time
        
        return ProcessingResult(
            success=False,
            error=last_error,
            processing_time=processing_time,
            retry_count=config.retry_attempts - 1
        )
    
    def _update_progress(self, batch_num: int, total_batches: int, progress_callback: Optional[Callable]):
        """更新进度"""
        if progress_callback:
            progress_percentage = (batch_num / total_batches) * 100
            progress_callback(progress_percentage, batch_num, total_batches)
    
    def _generate_result_report(self, results: List[ProcessingResult]) -> Dict[str, Any]:
        """生成结果报告"""
        successful_results = [r for r in results if r.success]
        failed_results = [r for r in results if not r.success]
        
        # 计算成功率
        success_rate = (len(successful_results) / len(results)) * 100 if results else 0
        
        # 计算平均处理时间
        avg_processing_time = (
            sum(r.processing_time for r in results) / len(results)
        ) if results else 0
        
        # 统计重试次数
        retry_stats = {}
        for result in results:
            retry_count = result.retry_count
            retry_stats[retry_count] = retry_stats.get(retry_count, 0) + 1
        
        # 错误分析
        error_analysis = {}
        for result in failed_results:
            error_type = type(result.error).__name__ if result.error else "Unknown"
            error_analysis[error_type] = error_analysis.get(error_type, 0) + 1
        
        return {
            "summary": {
                "total_items": len(results),
                "successful_items": len(successful_results),
                "failed_items": len(failed_results),
                "success_rate": success_rate,
                "total_processing_time": self.stats.total_processing_time,
                "avg_processing_time": avg_processing_time
            },
            "performance_stats": {
                "start_time": self.stats.start_time.isoformat() if self.stats.start_time else None,
                "end_time": self.stats.end_time.isoformat() if self.stats.end_time else None,
                "total_processing_time": self.stats.total_processing_time,
                "avg_processing_time": avg_processing_time,
                "items_per_second": len(results) / self.stats.total_processing_time if self.stats.total_processing_time > 0 else 0
            },
            "retry_analysis": retry_stats,
            "error_analysis": error_analysis,
            "detailed_results": [
                {
                    "item": result.data.get('stock_code') if result.data else 'unknown',
                    "success": result.success,
                    "processing_time": result.processing_time,
                    "retry_count": result.retry_count,
                    "error": result.error
                }
                for result in results
            ]
        }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计"""
        return {
            "current_stats": {
                "total_items": self.stats.total_items,
                "processed_items": self.stats.processed_items,
                "success_count": self.stats.success_count,
                "error_count": self.stats.error_count,
                "total_processing_time": self.stats.total_processing_time,
                "avg_processing_time": self.stats.avg_processing_time
            },
            "performance_metrics": {
                "success_rate": (self.stats.success_count / self.stats.processed_items * 100) if self.stats.processed_items > 0 else 0,
                "items_per_second": self.stats.processed_items / self.stats.total_processing_time if self.stats.total_processing_time > 0 else 0,
                "processing_efficiency": self.stats.success_count / self.stats.total_items * 100 if self.stats.total_items > 0 else 0
            }
        }


# 创建全局实例
optimized_batch_processor = OptimizedBatchProcessor()
