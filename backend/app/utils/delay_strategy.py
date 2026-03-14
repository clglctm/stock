"""
延迟策略模块
============

功能特性：
1. 随机延迟生成（避免反爬虫）
2. 指数退避算法（错误重试）
3. 自适应延迟调整
4. 延迟统计与分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import asyncio
import random
import logging
import time
from typing import Optional, Tuple
from datetime import datetime, timedelta
from collections import deque

logger = logging.getLogger(__name__)


class DelayStrategy:
    """延迟策略管理器"""
    
    def __init__(
        self,
        base_delay: float = 5.0,
        max_delay: float = 60.0,
        jitter: bool = True,
        jitter_ratio: float = 0.3
    ):
        """
        初始化延迟策略
        
        Args:
            base_delay: 基础延迟（秒）
            max_delay: 最大延迟（秒）
            jitter: 是否启用抖动
            jitter_ratio: 抖动比例（0-1）
        """
        self.logger = logging.getLogger(__name__)
        
        # 延迟配置
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter
        self.jitter_ratio = jitter_ratio
        
        # 统计信息
        self.total_wait_time = 0.0
        self.total_calls = 0
        self.recent_delays = deque(maxlen=100)  # 记录最近100次延迟
        
        self.logger.info(f"延迟策略初始化: base={base_delay}s, max={max_delay}s, jitter={jitter}")
    
    async def random_delay(
        self,
        min_seconds: Optional[float] = None,
        max_seconds: Optional[float] = None
    ) -> float:
        """
        生成并执行随机延迟
        
        Args:
            min_seconds: 最小延迟
            max_seconds: 最大延迟
        
        Returns:
            实际延迟时间
        """
        if min_seconds is None:
            min_seconds = self.base_delay
        if max_seconds is None:
            max_seconds = self.base_delay * 2
        
        # 确保不超过最大延迟
        max_seconds = min(max_seconds, self.max_delay)
        
        # 生成随机延迟
        if self.jitter:
            # 添加随机抖动
            delay = random.uniform(min_seconds, max_seconds)
        else:
            # 固定延迟
            delay = (min_seconds + max_seconds) / 2
        
        # 记录开始时间
        start_time = time.time()
        
        # 执行延迟
        await asyncio.sleep(delay)
        
        # 计算实际延迟时间
        actual_delay = time.time() - start_time
        
        # 更新统计
        self._update_stats(actual_delay)
        
        return actual_delay
    
    async def exponential_backoff(
        self,
        attempt: int,
        base_delay: Optional[float] = None,
        max_delay: Optional[float] = None,
        multiplier: float = 2.0,
        jitter: bool = True
    ) -> float:
        """
        指数退避延迟
        
        Args:
            attempt: 尝试次数（从0开始）
            base_delay: 基础延迟
            max_delay: 最大延迟
            multiplier: 延迟倍数
            jitter: 是否添加抖动
        
        Returns:
            实际延迟时间
        """
        if base_delay is None:
            base_delay = self.base_delay
        if max_delay is None:
            max_delay = self.max_delay
        
        # 计算指数延迟
        delay = base_delay * (multiplier ** attempt)
        
        # 限制在最大延迟内
        delay = min(delay, max_delay)
        
        # 添加抖动
        if jitter:
            jitter_amount = delay * self.jitter_ratio
            delay += random.uniform(-jitter_amount, jitter_amount)
            delay = max(0, delay)  # 确保不为负
        
        self.logger.debug(f"指数退避: attempt={attempt}, delay={delay:.2f}s")
        
        # 记录开始时间
        start_time = time.time()
        
        # 执行延迟
        await asyncio.sleep(delay)
        
        # 计算实际延迟时间
        actual_delay = time.time() - start_time
        
        # 更新统计
        self._update_stats(actual_delay)
        
        return actual_delay
    
    async def adaptive_delay(
        self,
        success_rate: float,
        base_delay: Optional[float] = None,
        max_delay: Optional[float] = None
    ) -> float:
        """
        自适应延迟（根据成功率调整）
        
        Args:
            success_rate: 成功率（0-1）
            base_delay: 基础延迟
            max_delay: 最大延迟
        
        Returns:
            实际延迟时间
        """
        if base_delay is None:
            base_delay = self.base_delay
        if max_delay is None:
            max_delay = self.max_delay
        
        # 根据成功率调整延迟
        # 成功率越低，延迟越长
        if success_rate < 0.5:
            # 成功率低于50%，增加延迟
            delay = base_delay * 2
        elif success_rate < 0.7:
            # 成功率50-70%，适度增加
            delay = base_delay * 1.5
        elif success_rate < 0.9:
            # 成功率70-90%，正常延迟
            delay = base_delay
        else:
            # 成功率>90%，减少延迟
            delay = base_delay * 0.8
        
        # 限制在范围内
        delay = max(self.base_delay, min(delay, max_delay))
        
        # 添加抖动
        if self.jitter:
            jitter_amount = delay * self.jitter_ratio
            delay += random.uniform(-jitter_amount, jitter_amount)
            delay = max(0, delay)
        
        self.logger.debug(f"自适应延迟: success_rate={success_rate:.2%}, delay={delay:.2f}s")
        
        # 记录开始时间
        start_time = time.time()
        
        # 执行延迟
        await asyncio.sleep(delay)
        
        # 计算实际延迟时间
        actual_delay = time.time() - start_time
        
        # 更新统计
        self._update_stats(actual_delay)
        
        return actual_delay
    
    def _update_stats(self, delay: float):
        """更新统计信息"""
        self.total_wait_time += delay
        self.total_calls += 1
        self.recent_delays.append(delay)
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        if self.total_calls == 0:
            return {
                'total_calls': 0,
                'total_wait_time': 0.0,
                'average_delay': 0.0,
                'min_delay': 0.0,
                'max_delay': 0.0
            }
        
        recent_list = list(self.recent_delays)
        
        return {
            'total_calls': self.total_calls,
            'total_wait_time': round(self.total_wait_time, 2),
            'average_delay': round(self.total_wait_time / self.total_calls, 2),
            'min_delay': round(min(recent_list), 2) if recent_list else 0.0,
            'max_delay': round(max(recent_list), 2) if recent_list else 0.0,
            'recent_count': len(recent_list)
        }
    
    def reset_stats(self):
        """重置统计信息"""
        self.total_wait_time = 0.0
        self.total_calls = 0
        self.recent_delays.clear()
        self.logger.info("延迟统计已重置")


# 全局延迟策略实例
delay_strategy = DelayStrategy(
    base_delay=6.0,  # 基础延迟6秒
    max_delay=60.0,  # 最大延迟60秒
    jitter=True,  # 启用抖动
    jitter_ratio=0.3  # 30%抖动幅度
)
