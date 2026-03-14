"""
技术指标计算引擎
================

核心功能：
- 批量计算技术指标
- 指标结果缓存管理
- 计算任务队列管理
- 性能优化和监控

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from queue import Queue, Empty
from threading import Lock
import pandas as pd
import numpy as np

from app.services.technical_service import TechnicalIndicatorService, IndicatorResult
from app.services.data_aggregation_service import DataAggregationService

logger = logging.getLogger(__name__)


@dataclass
class CalculationRequest:
    """计算请求"""
    stock_code: str
    period: str
    indicators: List[str]
    configs: Dict[str, Dict[str, Any]]
    priority: int = 0
    request_id: str = ""
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class CalculationResult:
    """计算结果"""
    request_id: str
    stock_code: str
    period: str
    indicators: List[str]
    results: Dict[str, IndicatorResult]
    success: bool
    error_message: str = ""
    calculation_time: float = 0.0
    completed_at: datetime = field(default_factory=datetime.now)


@dataclass
class CacheEntry:
    """缓存条目"""
    data: Dict[str, IndicatorResult]
    created_at: datetime
    expires_at: datetime
    access_count: int = 0
    last_accessed: datetime = field(default_factory=datetime.now)


class IndicatorCacheManager:
    """技术指标缓存管理器"""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache: Dict[str, CacheEntry] = {}
        self.lock = Lock()
        logger.info(f"技术指标缓存管理器初始化完成，最大缓存数量: {max_size}")
    
    def _generate_cache_key(self, stock_code: str, period: str, indicators: List[str]) -> str:
        """生成缓存键"""
        indicators_str = ",".join(sorted(indicators))
        return f"{stock_code}:{period}:{indicators_str}"
    
    def get(self, stock_code: str, period: str, indicators: List[str]) -> Optional[Dict[str, IndicatorResult]]:
        """获取缓存数据"""
        try:
            cache_key = self._generate_cache_key(stock_code, period, indicators)
            
            with self.lock:
                if cache_key in self.cache:
                    entry = self.cache[cache_key]
                    
                    # 检查是否过期
                    if datetime.now() > entry.expires_at:
                        del self.cache[cache_key]
                        logger.debug(f"缓存过期，已删除: {cache_key}")
                        return None
                    
                    # 更新访问信息
                    entry.access_count += 1
                    entry.last_accessed = datetime.now()
                    
                    logger.debug(f"缓存命中: {cache_key}")
                    return entry.data
            
            logger.debug(f"缓存未命中: {cache_key}")
            return None
            
        except Exception as e:
            logger.error(f"获取缓存数据失败: {e}")
            return None
    
    def set(self, stock_code: str, period: str, indicators: List[str], 
            data: Dict[str, IndicatorResult], ttl: Optional[int] = None) -> bool:
        """设置缓存数据"""
        try:
            cache_key = self._generate_cache_key(stock_code, period, indicators)
            ttl = ttl or self.default_ttl
            
            with self.lock:
                # 检查缓存大小限制
                if len(self.cache) >= self.max_size:
                    self._evict_oldest()
                
                # 创建缓存条目
                entry = CacheEntry(
                    data=data,
                    created_at=datetime.now(),
                    expires_at=datetime.now() + timedelta(seconds=ttl)
                )
                
                self.cache[cache_key] = entry
                logger.debug(f"缓存已设置: {cache_key}")
                return True
                
        except Exception as e:
            logger.error(f"设置缓存数据失败: {e}")
            return False
    
    def _evict_oldest(self):
        """淘汰最旧的缓存条目"""
        try:
            if not self.cache:
                return
            
            # 找到最旧的条目
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k].last_accessed)
            del self.cache[oldest_key]
            logger.debug(f"已淘汰最旧缓存: {oldest_key}")
            
        except Exception as e:
            logger.error(f"淘汰缓存失败: {e}")
    
    def clear(self):
        """清空缓存"""
        try:
            with self.lock:
                self.cache.clear()
                logger.info("缓存已清空")
                
        except Exception as e:
            logger.error(f"清空缓存失败: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        try:
            with self.lock:
                total_entries = len(self.cache)
                total_access = sum(entry.access_count for entry in self.cache.values())
                
                # 计算命中率（需要额外的统计逻辑）
                hit_rate = 0.0  # 这里需要实现命中率统计
                
                return {
                    'total_entries': total_entries,
                    'max_size': self.max_size,
                    'total_access': total_access,
                    'hit_rate': hit_rate,
                    'memory_usage': f"{total_entries}/{self.max_size}"
                }
                
        except Exception as e:
            logger.error(f"获取缓存统计失败: {e}")
            return {}


class CalculationQueue:
    """计算任务队列"""
    
    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self.queue: Queue = Queue(maxsize=max_size)
        self.processing: Dict[str, CalculationRequest] = {}
        self.completed: Dict[str, CalculationResult] = {}
        self.lock = Lock()
        logger.info(f"计算任务队列初始化完成，最大队列大小: {max_size}")
    
    def put(self, request: CalculationRequest) -> bool:
        """添加计算请求"""
        try:
            if self.queue.full():
                logger.warning("计算队列已满，无法添加新请求")
                return False
            
            self.queue.put(request)
            logger.debug(f"计算请求已添加: {request.request_id}")
            return True
            
        except Exception as e:
            logger.error(f"添加计算请求失败: {e}")
            return False
    
    def get(self, timeout: float = 1.0) -> Optional[CalculationRequest]:
        """获取计算请求"""
        try:
            request = self.queue.get(timeout=timeout)
            return request
            
        except Empty:
            return None
        except Exception as e:
            logger.error(f"获取计算请求失败: {e}")
            return None
    
    def mark_processing(self, request_id: str, request: CalculationRequest):
        """标记请求为处理中"""
        try:
            with self.lock:
                self.processing[request_id] = request
                logger.debug(f"请求标记为处理中: {request_id}")
                
        except Exception as e:
            logger.error(f"标记请求处理中失败: {e}")
    
    def mark_completed(self, result: CalculationResult):
        """标记请求为已完成"""
        try:
            with self.lock:
                if result.request_id in self.processing:
                    del self.processing[result.request_id]
                
                self.completed[result.request_id] = result
                logger.debug(f"请求标记为已完成: {result.request_id}")
                
        except Exception as e:
            logger.error(f"标记请求完成失败: {e}")
    
    def get_status(self, request_id: str) -> str:
        """获取请求状态"""
        try:
            with self.lock:
                if request_id in self.processing:
                    return 'processing'
                elif request_id in self.completed:
                    return 'completed'
                else:
                    return 'pending'
                    
        except Exception as e:
            logger.error(f"获取请求状态失败: {e}")
            return 'unknown'
    
    def get_result(self, request_id: str) -> Optional[CalculationResult]:
        """获取计算结果"""
        try:
            with self.lock:
                return self.completed.get(request_id)
                
        except Exception as e:
            logger.error(f"获取计算结果失败: {e}")
            return None
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """获取队列统计信息"""
        try:
            with self.lock:
                return {
                    'queue_size': self.queue.qsize(),
                    'processing_count': len(self.processing),
                    'completed_count': len(self.completed),
                    'max_size': self.max_size
                }
                
        except Exception as e:
            logger.error(f"获取队列统计失败: {e}")
            return {}


class TechnicalIndicatorEngine:
    """技术指标计算引擎"""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.cache_manager = IndicatorCacheManager()
        self.calculation_queue = CalculationQueue()
        self.technical_service = TechnicalIndicatorService()
        self.data_aggregation_service = DataAggregationService()
        
        self.is_running = False
        self.workers: List[asyncio.Task] = []
        self.performance_stats = {
            'total_calculations': 0,
            'successful_calculations': 0,
            'failed_calculations': 0,
            'average_calculation_time': 0.0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        
        logger.info(f"技术指标计算引擎初始化完成，最大工作线程数: {max_workers}")
    
    async def start(self):
        """启动计算引擎"""
        try:
            if self.is_running:
                logger.warning("计算引擎已在运行")
                return
            
            self.is_running = True
            
            # 启动工作线程
            for i in range(self.max_workers):
                worker = asyncio.create_task(self._worker(f"worker-{i}"))
                self.workers.append(worker)
            
            logger.info(f"技术指标计算引擎已启动，工作线程数: {self.max_workers}")
            
        except Exception as e:
            logger.error(f"启动计算引擎失败: {e}")
            self.is_running = False
    
    async def stop(self):
        """停止计算引擎"""
        try:
            if not self.is_running:
                logger.warning("计算引擎未运行")
                return
            
            self.is_running = False
            
            # 取消所有工作线程
            for worker in self.workers:
                worker.cancel()
            
            # 等待所有工作线程完成
            await asyncio.gather(*self.workers, return_exceptions=True)
            self.workers.clear()
            
            logger.info("技术指标计算引擎已停止")
            
        except Exception as e:
            logger.error(f"停止计算引擎失败: {e}")
    
    async def _worker(self, worker_name: str):
        """工作线程"""
        logger.info(f"工作线程 {worker_name} 已启动")
        
        while self.is_running:
            try:
                # 获取计算请求
                request = self.calculation_queue.get(timeout=1.0)
                if not request:
                    continue
                
                # 标记为处理中
                self.calculation_queue.mark_processing(request.request_id, request)
                
                # 执行计算
                result = await self._calculate_indicators(request)
                
                # 标记为已完成
                self.calculation_queue.mark_completed(result)
                
                # 更新统计信息
                self._update_performance_stats(result)
                
                logger.debug(f"工作线程 {worker_name} 完成计算: {request.request_id}")
                
            except asyncio.CancelledError:
                logger.info(f"工作线程 {worker_name} 被取消")
                break
            except Exception as e:
                logger.error(f"工作线程 {worker_name} 处理请求失败: {e}")
                continue
        
        logger.info(f"工作线程 {worker_name} 已停止")
    
    async def calculate_indicators(self, 
                                 stock_code: str, 
                                 period: str, 
                                 indicators: List[str],
                                 configs: Optional[Dict[str, Dict[str, Any]]] = None,
                                 priority: int = 0,
                                 use_cache: bool = True) -> str:
        """计算技术指标（异步）"""
        try:
            # 生成请求ID
            request_id = f"{stock_code}:{period}:{int(time.time())}"
            
            # 检查缓存
            if use_cache:
                cached_data = self.cache_manager.get(stock_code, period, indicators)
                if cached_data:
                    self.performance_stats['cache_hits'] += 1
                    logger.debug(f"使用缓存数据: {request_id}")
                    return request_id
            
            self.performance_stats['cache_misses'] += 1
            
            # 创建计算请求
            request = CalculationRequest(
                stock_code=stock_code,
                period=period,
                indicators=indicators,
                configs=configs or {},
                priority=priority,
                request_id=request_id
            )
            
            # 添加到队列
            if not self.calculation_queue.put(request):
                raise Exception("无法添加计算请求到队列")
            
            logger.info(f"技术指标计算请求已提交: {request_id}")
            return request_id
            
        except Exception as e:
            logger.error(f"提交技术指标计算请求失败: {e}")
            raise
    
    async def _calculate_indicators(self, request: CalculationRequest) -> CalculationResult:
        """执行技术指标计算"""
        start_time = time.time()
        
        try:
            logger.info(f"开始计算技术指标: {request.request_id}")
            
            # 获取K线数据（这里需要从数据库或数据源获取）
            kline_data = await self._get_kline_data(request.stock_code, request.period)
            if not kline_data:
                raise Exception("无法获取K线数据")
            
            # 转换为DataFrame
            df = pd.DataFrame(kline_data)
            
            # 计算技术指标
            results = self.technical_service.calculate_indicators(
                data=df,
                indicators=request.indicators,
                configs=request.configs
            )
            
            # 缓存结果
            self.cache_manager.set(
                request.stock_code,
                request.period,
                request.indicators,
                results
            )
            
            calculation_time = time.time() - start_time
            
            result = CalculationResult(
                request_id=request.request_id,
                stock_code=request.stock_code,
                period=request.period,
                indicators=request.indicators,
                results=results,
                success=True,
                calculation_time=calculation_time
            )
            
            logger.info(f"技术指标计算完成: {request.request_id}, 耗时: {calculation_time:.2f}s")
            return result
            
        except Exception as e:
            calculation_time = time.time() - start_time
            logger.error(f"技术指标计算失败: {request.request_id}, 错误: {e}")
            
            return CalculationResult(
                request_id=request.request_id,
                stock_code=request.stock_code,
                period=request.period,
                indicators=request.indicators,
                results={},
                success=False,
                error_message=str(e),
                calculation_time=calculation_time
            )
    
    async def _get_kline_data(self, stock_code: str, period: str) -> List[Dict[str, Any]]:
        """获取K线数据"""
        try:
            # TODO: 实现从数据库获取K线数据的逻辑
            logger.debug(f"获取K线数据: {stock_code}, 周期: {period}")
            
            # 暂时返回空数据，等待真实数据源实现
            return []
            
        except Exception as e:
            logger.error(f"获取K线数据失败: {e}")
            return []
    
    def get_calculation_result(self, request_id: str) -> Optional[CalculationResult]:
        """获取计算结果"""
        try:
            return self.calculation_queue.get_result(request_id)
            
        except Exception as e:
            logger.error(f"获取计算结果失败: {e}")
            return None
    
    def get_calculation_status(self, request_id: str) -> str:
        """获取计算状态"""
        try:
            return self.calculation_queue.get_status(request_id)
            
        except Exception as e:
            logger.error(f"获取计算状态失败: {e}")
            return 'unknown'
    
    def _update_performance_stats(self, result: CalculationResult):
        """更新性能统计"""
        try:
            self.performance_stats['total_calculations'] += 1
            
            if result.success:
                self.performance_stats['successful_calculations'] += 1
            else:
                self.performance_stats['failed_calculations'] += 1
            
            # 更新平均计算时间
            total_time = self.performance_stats['average_calculation_time'] * (self.performance_stats['total_calculations'] - 1)
            total_time += result.calculation_time
            self.performance_stats['average_calculation_time'] = total_time / self.performance_stats['total_calculations']
            
        except Exception as e:
            logger.error(f"更新性能统计失败: {e}")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        try:
            cache_stats = self.cache_manager.get_stats()
            queue_stats = self.calculation_queue.get_queue_stats()
            
            return {
                'engine_stats': self.performance_stats,
                'cache_stats': cache_stats,
                'queue_stats': queue_stats,
                'is_running': self.is_running,
                'worker_count': len(self.workers)
            }
            
        except Exception as e:
            logger.error(f"获取性能统计失败: {e}")
            return {}
    
    def clear_cache(self):
        """清空缓存"""
        try:
            self.cache_manager.clear()
            logger.info("技术指标缓存已清空")
            
        except Exception as e:
            logger.error(f"清空缓存失败: {e}")
    
    async def batch_calculate(self, requests: List[Dict[str, Any]]) -> List[str]:
        """批量计算技术指标"""
        try:
            request_ids = []
            
            for req_data in requests:
                request_id = await self.calculate_indicators(
                    stock_code=req_data['stock_code'],
                    period=req_data['period'],
                    indicators=req_data['indicators'],
                    configs=req_data.get('configs'),
                    priority=req_data.get('priority', 0)
                )
                request_ids.append(request_id)
            
            logger.info(f"批量计算请求已提交: {len(request_ids)} 个请求")
            return request_ids
            
        except Exception as e:
            logger.error(f"批量计算失败: {e}")
            raise


# 创建全局实例
technical_indicator_engine = TechnicalIndicatorEngine()
