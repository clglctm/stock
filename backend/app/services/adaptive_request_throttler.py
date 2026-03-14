"""
Adaptive Request Throttler
==========================

用于控制批量数据请求的节奏，结合基础延迟、随机抖动以及基于
成功/失败反馈的自适应调节机制，帮助降低外部数据源的瞬时压力。
"""

from __future__ import annotations

import asyncio
import random
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ThrottlerConfig:
    """节流器配置项。"""

    base_delay: float = 0.35  # 基础延迟（秒）
    jitter_min: float = 0.05  # 抖动下界
    jitter_max: float = 0.25  # 抖动上界
    failure_backoff_step: float = 0.4  # 每次失败增加的延迟
    failure_backoff_cap: float = 3.0  # 失败累计延迟上限
    success_decay: float = 0.5  # 成功时回落系数
    min_delay: float = 0.2  # 最小延迟
    max_delay: float = 5.0  # 最大延迟


@dataclass
class AdaptiveRequestThrottler:
    """
    自适应请求节流器。

    - `wait_before_request`：在每次请求前等待适当时间。
    - `record_success` / `record_failure`：根据结果调整节奏。
    """

    config: ThrottlerConfig = field(default_factory=ThrottlerConfig)
    _adaptive_delay: float = field(init=False)
    _consecutive_failures: int = field(default=0, init=False)
    _last_wait_started: Optional[float] = field(default=None, init=False)

    def __post_init__(self) -> None:
        self._adaptive_delay = max(
            self.config.min_delay,
            min(self.config.base_delay, self.config.max_delay),
        )

    @property
    def current_delay(self) -> float:
        """当前综合等待时间（基础 + 抖动 + 失败回退）。"""

        jitter = self._predictive_jitter()
        backoff = min(
            self._consecutive_failures * self.config.failure_backoff_step,
            self.config.failure_backoff_cap,
        )
        total = self._adaptive_delay + jitter + backoff
        return max(self.config.min_delay, min(total, self.config.max_delay))

    async def wait_before_request(self) -> None:
        """在发送请求前等待，确保节奏控制生效。"""

        delay = self.current_delay
        self._last_wait_started = time.time()
        if delay <= 0:
            return
        await asyncio.sleep(delay)

    def record_success(self) -> None:
        """记录一次成功请求，逐步减小延迟。"""

        self._consecutive_failures = 0
        self._adaptive_delay = max(
            self.config.min_delay,
            self._adaptive_delay * (1 - self.config.success_decay),
        )

    def record_failure(self) -> None:
        """记录一次失败请求，增加后续等待时间。"""

        self._consecutive_failures += 1
        increment = self.config.failure_backoff_step * self._consecutive_failures
        self._adaptive_delay = min(
            self.config.max_delay,
            self._adaptive_delay + increment,
        )

    def _predictive_jitter(self) -> float:
        """生成随机抖动。"""

        return random.uniform(self.config.jitter_min, self.config.jitter_max)

    def export_state(self) -> dict:
        """导出当前节流状态，便于外部监控。"""

        return {
            "adaptive_delay": round(self._adaptive_delay, 4),
            "consecutive_failures": self._consecutive_failures,
            "current_delay": round(self.current_delay, 4),
            "last_wait_started": self._last_wait_started,
        }

