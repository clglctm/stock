"""
自适应限流器
=============

根据请求成功率动态调整限流参数，在保证数据获取的同时降低被封禁的风险。

功能特性：
1. 根据成功率动态调整请求频率
2. 成功率高时逐步增加频率
3. 失败率高时降低频率
4. 平滑过渡，避免频繁调整
"""

import asyncio
import time
import logging
from dataclasses import dataclass, field
from typing import Optional, Deque, Dict
from collections import deque

logger = logging.getLogger(__name__)


@dataclass
class AdaptiveRateLimiterConfig:
    """自适应限流器配置"""
    min_requests_per_window: int = 2  # 最小请求数（窗口内）
    max_requests_per_window: int = 5  # 最大请求数（窗口内）
    window_seconds: float = 1.0  # 滑动窗口长度（秒）
    max_concurrent: int = 3  # 最大并发数
    success_rate_threshold: float = 0.8  # 成功率阈值（高于此值增加频率）
    failure_rate_threshold: float = 0.5  # 失败率阈值（低于此值降低频率）
    adjustment_factor: float = 0.1  # 调整因子（每次调整的幅度）
    min_adjustment_interval: float = 10.0  # 最小调整间隔（秒）
    history_size: int = 100  # 历史记录大小


class AdaptiveRateLimiter:
    """自适应限流器"""

    def __init__(self, config: Optional[AdaptiveRateLimiterConfig] = None):
        self.config = config or AdaptiveRateLimiterConfig()
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._lock: Optional[asyncio.Lock] = None
        self._event_loop_id: Optional[int] = None  # 记录事件循环ID，用于检测事件循环变化
        self._request_timestamps: Deque[float] = deque(maxlen=self.config.max_requests_per_window * 10)
        # 成功率追踪（只需要初始化一次）
        self._success_history: Deque[bool] = deque(maxlen=self.config.history_size)
        self._last_adjustment_time = time.monotonic()
        self._current_requests_per_window = (self.config.min_requests_per_window + self.config.max_requests_per_window) / 2
        self._initialized_once = False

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
            self._lock = None
            self._event_loop_id = current_loop_id
            if self._initialized_once:
                logger.info(f"检测到事件循环变化，重新初始化限流器异步原语")

        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.config.max_concurrent)
        if self._lock is None:
            self._lock = asyncio.Lock()

        if not self._initialized_once:
            logger.info(f"自适应限流器初始化: 当前请求数/窗口={self._current_requests_per_window:.2f}")
            self._initialized_once = True
    
    async def acquire(self) -> None:
        """获取限速许可"""
        self._ensure_initialized()
        await self._semaphore.acquire()
        await self._ensure_rate()
    
    async def release(self) -> None:
        """释放许可"""
        self._ensure_initialized()
        self._semaphore.release()
    
    async def _ensure_rate(self) -> None:
        """确保在滑动窗口内的请求数量不超过阈值"""
        self._ensure_initialized()
        async with self._lock:
            now = time.monotonic()
            window_start = now - self.config.window_seconds
            
            # 清理过期的时间戳
            while self._request_timestamps and self._request_timestamps[0] < window_start:
                self._request_timestamps.popleft()
            
            # 计算当前窗口内的请求数
            current_window_requests = len(self._request_timestamps)
            
            # 如果超过当前限制，等待
            if current_window_requests >= int(self._current_requests_per_window):
                if self._request_timestamps:
                    sleep_time = self._request_timestamps[0] + self.config.window_seconds - now
                    if sleep_time > 0:
                        await asyncio.sleep(sleep_time)
                        now = time.monotonic()
                        window_start = now - self.config.window_seconds
                        # 再次清理过期时间戳
                        while self._request_timestamps and self._request_timestamps[0] < window_start:
                            self._request_timestamps.popleft()
            
            # 记录当前请求时间
            self._request_timestamps.append(now)
    
    def record_success(self) -> None:
        """记录一次成功请求"""
        self._success_history.append(True)
        self._adjust_rate_if_needed()
    
    def record_failure(self) -> None:
        """记录一次失败请求"""
        self._success_history.append(False)
        self._adjust_rate_if_needed()
    
    def _adjust_rate_if_needed(self) -> None:
        """根据成功率调整限流参数"""
        now = time.monotonic()
        
        # 检查是否达到最小调整间隔
        if now - self._last_adjustment_time < self.config.min_adjustment_interval:
            return
        
        # 如果历史记录不足，不调整
        if len(self._success_history) < 10:
            return
        
        # 计算成功率
        recent_history = list(self._success_history)[-20:]  # 使用最近20条记录
        success_count = sum(1 for s in recent_history if s)
        success_rate = success_count / len(recent_history) if recent_history else 0.0
        
        # 根据成功率调整
        old_rate = self._current_requests_per_window
        
        if success_rate >= self.config.success_rate_threshold:
            # 成功率高，增加请求频率
            adjustment = self.config.adjustment_factor * (success_rate - self.config.success_rate_threshold) * 2
            self._current_requests_per_window = min(
                self._current_requests_per_window + adjustment,
                self.config.max_requests_per_window
            )
        elif success_rate < self.config.failure_rate_threshold:
            # 失败率高，降低请求频率
            adjustment = self.config.adjustment_factor * (self.config.failure_rate_threshold - success_rate) * 2
            self._current_requests_per_window = max(
                self._current_requests_per_window - adjustment,
                self.config.min_requests_per_window
            )
        
        # 如果调整了，记录日志
        if abs(self._current_requests_per_window - old_rate) > 0.01:
            logger.info(
                f"自适应限流调整: 成功率={success_rate:.2%}, "
                f"请求数/窗口 {old_rate:.2f} -> {self._current_requests_per_window:.2f}"
            )
            self._last_adjustment_time = now
    
    def get_current_rate(self) -> Dict[str, float]:
        """获取当前限流参数"""
        recent_history = list(self._success_history)[-20:] if len(self._success_history) >= 20 else list(self._success_history)
        success_count = sum(1 for s in recent_history if s) if recent_history else 0
        success_rate = success_count / len(recent_history) if recent_history else 0.0
        
        return {
            'requests_per_window': self._current_requests_per_window,
            'success_rate': success_rate,
            'total_requests': len(self._success_history),
            'recent_success_rate': success_rate
        }
    
    def reset_statistics(self) -> None:
        """重置统计信息"""
        self._success_history.clear()
        self._request_timestamps.clear()
        self._current_requests_per_window = (self.config.min_requests_per_window + self.config.max_requests_per_window) / 2
        self._last_adjustment_time = time.monotonic()
        logger.info("自适应限流器统计信息已重置")


# 全局实例
_global_adaptive_rate_limiter: Optional[AdaptiveRateLimiter] = None


def get_adaptive_rate_limiter() -> AdaptiveRateLimiter:
    """获取全局自适应限流器实例"""
    global _global_adaptive_rate_limiter
    if _global_adaptive_rate_limiter is None:
        _global_adaptive_rate_limiter = AdaptiveRateLimiter()
    return _global_adaptive_rate_limiter

