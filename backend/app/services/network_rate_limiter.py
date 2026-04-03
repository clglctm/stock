"""
Network Rate Limiter
====================

提供对外部数据源请求的全局限速支持，避免高并发触发对方的反爬策略。
支持自适应限流器，根据成功率动态调整请求频率。
"""

import asyncio
import time
from dataclasses import dataclass
from typing import Optional, Union

# 导入自适应限流器
try:
    from app.services.adaptive_rate_limiter import AdaptiveRateLimiter, get_adaptive_rate_limiter
    ADAPTIVE_AVAILABLE = True
except ImportError:
    ADAPTIVE_AVAILABLE = False
    AdaptiveRateLimiter = None

from app.core.config_manager import config_manager


@dataclass
class RateLimiterConfig:
    max_concurrent: int = 3        # 同时进行的最大请求数
    max_requests_per_window: int = 5  # 窗口内允许的请求数
    window_seconds: float = 1.0    # 滑动窗口长度
    use_adaptive: bool = True      # 是否使用自适应限流器


class NetworkRateLimiter:
    """基于信号量与时间窗的全局限速器。"""

    def __init__(self, config: Optional[RateLimiterConfig] = None) -> None:
        self.config = config or RateLimiterConfig()
        
        # 检查是否启用自适应限流
        try:
            anti_ban_config = config_manager.get_config('akshare_anti_ban', {})
            use_adaptive = anti_ban_config.get('adaptive_rate_limit', True)
        except Exception:
            use_adaptive = self.config.use_adaptive
        
        # 如果启用自适应限流且可用，使用自适应限流器
        if use_adaptive and ADAPTIVE_AVAILABLE:
            self._adaptive_limiter = get_adaptive_rate_limiter()
            self._use_adaptive = True
        else:
            self._adaptive_limiter = None
            self._use_adaptive = False
            # 使用传统限流器（惰性初始化）
            self._semaphore: Optional[asyncio.Semaphore] = None
            self._lock: Optional[asyncio.Lock] = None
            self._event_loop_id: Optional[int] = None  # 记录事件循环ID
            self._request_timestamps: List[float] = []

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

        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.config.max_concurrent)
        if self._lock is None:
            self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """获取限速许可。"""
        if self._use_adaptive and self._adaptive_limiter:
            await self._adaptive_limiter.acquire()
        else:
            self._ensure_initialized()
            await self._semaphore.acquire()
            await self._ensure_rate()

    async def release(self) -> None:
        """释放许可。"""
        if self._use_adaptive and self._adaptive_limiter:
            await self._adaptive_limiter.release()
        else:
            self._ensure_initialized()
            self._semaphore.release()
    
    def record_success(self) -> None:
        """记录成功请求（仅自适应限流器支持）"""
        if self._use_adaptive and self._adaptive_limiter:
            self._adaptive_limiter.record_success()
    
    def record_failure(self) -> None:
        """记录失败请求（仅自适应限流器支持）"""
        if self._use_adaptive and self._adaptive_limiter:
            self._adaptive_limiter.record_failure()
    
    def get_current_rate(self) -> dict:
        """获取当前限流参数"""
        if self._use_adaptive and self._adaptive_limiter:
            return self._adaptive_limiter.get_current_rate()
        else:
            return {
                'requests_per_window': self.config.max_requests_per_window,
                'max_concurrent': self.config.max_concurrent,
                'window_seconds': self.config.window_seconds
            }

    async def _ensure_rate(self) -> None:
        """确保在滑动窗口内的请求数量不超过阈值（传统限流器使用）。"""

        self._ensure_initialized()
        async with self._lock:
            now = time.monotonic()
            window_start = now - self.config.window_seconds
            self._request_timestamps = [ts for ts in self._request_timestamps if ts >= window_start]

            if len(self._request_timestamps) >= self.config.max_requests_per_window:
                sleep_time = self._request_timestamps[0] + self.config.window_seconds - now
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                    now = time.monotonic()
                    window_start = now - self.config.window_seconds
                    self._request_timestamps = [ts for ts in self._request_timestamps if ts >= window_start]

            self._request_timestamps.append(now)


_global_rate_limiter: Optional[NetworkRateLimiter] = None


def get_network_rate_limiter() -> NetworkRateLimiter:
    """获取全局限速器实例。"""

    global _global_rate_limiter
    if _global_rate_limiter is None:
        _global_rate_limiter = NetworkRateLimiter()
    return _global_rate_limiter

