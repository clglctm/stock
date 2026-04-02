"""
预测结果缓存模块
================

提供预测结果的缓存功能：
- 按股票代码和预测天数索引
- 支持 TTL 过期
- LRU 淘汰策略
- 统计命中率

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import time
import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from collections import OrderedDict
import hashlib
import json

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """预测缓存条目"""
    prediction: Dict[str, Any]
    created_at: float
    expires_at: float
    access_count: int = 0
    last_accessed: float = 0

    def is_expired(self) -> bool:
        """检查是否过期"""
        return time.time() > self.expires_at

    def touch(self):
        """访问条目"""
        self.access_count += 1
        self.last_accessed = time.time()

    def ttl_remaining(self) -> float:
        """剩余 TTL（秒）"""
        return max(0, self.expires_at - time.time())


@dataclass
class CacheKey:
    """预测缓存键"""
    stock_code: str
    prediction_days: int
    model_version: str = "v1"

    def __hash__(self):
        return hash((self.stock_code, self.prediction_days, self.model_version))

    def __eq__(self, other):
        if not isinstance(other, CacheKey):
            return False
        return (
            self.stock_code == other.stock_code and
            self.prediction_days == other.prediction_days and
            self.model_version == other.model_version
        )

    def __str__(self):
        return f"{self.stock_code}_{self.prediction_days}d_{self.model_version}"


class PredictionCache:
    """预测结果缓存管理器"""

    def __init__(
        self,
        max_size: int = 5000,
        default_ttl: int = 300,  # 5 分钟
        enabled: bool = True
    ):
        """
        初始化预测缓存

        Args:
            max_size: 最大缓存条目数
            default_ttl: 默认 TTL（秒）
            enabled: 是否启用缓存
        """
        self._cache: OrderedDict[CacheKey, CacheEntry] = OrderedDict()
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._enabled = enabled

        # 统计信息
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._writes = 0

        logger.debug(f"PredictionCache 初始化：max_size={max_size}, ttl={default_ttl}s")

    def get(
        self,
        stock_code: str,
        prediction_days: int,
        model_version: str = "v1"
    ) -> Optional[Dict[str, Any]]:
        """
        获取预测缓存

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            model_version: 模型版本

        Returns:
            预测结果，None 表示未命中或已过期
        """
        if not self._enabled:
            return None

        key = CacheKey(
            stock_code=stock_code,
            prediction_days=prediction_days,
            model_version=model_version,
        )

        if key not in self._cache:
            self._misses += 1
            logger.debug(f"预测缓存未命中：{stock_code}_{prediction_days}d")
            return None

        entry = self._cache[key]

        if entry.is_expired():
            self._remove(key)
            self._misses += 1
            logger.debug(f"预测缓存已过期：{stock_code}_{prediction_days}d")
            return None

        # 更新访问信息
        entry.touch()
        self._cache.move_to_end(key)
        self._hits += 1

        logger.debug(f"预测缓存命中：{stock_code}_{prediction_days}d, 剩余 TTL={entry.ttl_remaining():.0f}s")
        return entry.prediction

    def set(
        self,
        stock_code: str,
        prediction_days: int,
        prediction: Dict[str, Any],
        ttl: Optional[int] = None,
        model_version: str = "v1"
    ):
        """
        设置预测缓存

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            prediction: 预测结果
            ttl: TTL（秒），None 则使用默认值
            model_version: 模型版本
        """
        if not self._enabled:
            return

        key = CacheKey(
            stock_code=stock_code,
            prediction_days=prediction_days,
            model_version=model_version,
        )

        # 如果已存在，先移除
        if key in self._cache:
            self._remove(key)

        # 如果缓存已满，移除最久未使用的条目
        if len(self._cache) >= self._max_size:
            self._remove_oldest()

        now = time.time()
        actual_ttl = ttl if ttl is not None else self._default_ttl

        entry = CacheEntry(
            prediction=prediction,
            created_at=now,
            expires_at=now + actual_ttl,
            access_count=0,
            last_accessed=now,
        )

        self._cache[key] = entry
        self._writes += 1

        logger.debug(f"预测缓存设置：{stock_code}_{prediction_days}d, ttl={actual_ttl}s")

    def remove(
        self,
        stock_code: str,
        prediction_days: Optional[int] = None
    ):
        """
        移除缓存

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数，None 则移除该股票的所有缓存
        """
        keys_to_remove = []
        for key in self._cache:
            if key.stock_code == stock_code:
                if prediction_days is None or key.prediction_days == prediction_days:
                    keys_to_remove.append(key)

        for key in keys_to_remove:
            self._remove(key)

        logger.debug(f"移除缓存：{stock_code}{'_' + str(prediction_days) + 'd' if prediction_days else '所有'}")

    def invalidate_by_age(self, max_age_seconds: int) -> int:
        """
        清理超过指定年龄的缓存

        Args:
            max_age_seconds: 最大年龄（秒）

        Returns:
            清理的条目数
        """
        now = time.time()
        keys_to_remove = []

        for key, entry in self._cache.items():
            age = now - entry.created_at
            if age > max_age_seconds:
                keys_to_remove.append(key)

        for key in keys_to_remove:
            self._remove(key)

        if keys_to_remove:
            logger.info(f"清理{len(keys_to_remove)}个过期缓存条目")

        return len(keys_to_remove)

    def _remove(self, key: CacheKey):
        """内部移除方法"""
        if key in self._cache:
            del self._cache[key]

    def _remove_oldest(self):
        """移除最久未使用的条目"""
        if self._cache:
            oldest_key = next(iter(self._cache))
            self._remove(oldest_key)
            self._evictions += 1
            logger.debug(f"预测缓存驱逐：{oldest_key}")

    def clear(self):
        """清空缓存"""
        self._cache.clear()
        logger.info("预测缓存已清空")

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0.0

        # 按股票分组统计
        stock_counts: Dict[str, int] = {}
        for key in self._cache:
            stock_counts[key.stock_code] = stock_counts.get(key.stock_code, 0) + 1

        return {
            "size": len(self._cache),
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "evictions": self._evictions,
            "writes": self._writes,
            "hit_rate": hit_rate,
            "enabled": self._enabled,
            "stocks_cached": len(stock_counts),
        }

    def cleanup_expired(self) -> int:
        """清理过期条目"""
        expired_keys = [
            key for key, entry in self._cache.items()
            if entry.is_expired()
        ]

        for key in expired_keys:
            self._remove(key)

        if expired_keys:
            logger.debug(f"清理{len(expired_keys)}个过期预测缓存")

        return len(expired_keys)

    def list_cached_stocks(self) -> List[str]:
        """列出所有缓存的股票代码"""
        stocks = set()
        for key in self._cache:
            stocks.add(key.stock_code)
        return sorted(list(stocks))

    def get_cached_keys(self) -> List[CacheKey]:
        """获取所有缓存键"""
        return list(self._cache.keys())


# 全局缓存实例
_prediction_cache: Optional[PredictionCache] = None


def get_prediction_cache(
    max_size: int = 5000,
    ttl: int = 300,
    enabled: bool = True
) -> PredictionCache:
    """获取全局预测缓存实例"""
    global _prediction_cache
    if _prediction_cache is None:
        _prediction_cache = PredictionCache(
            max_size=max_size,
            default_ttl=ttl,
            enabled=enabled,
        )
    return _prediction_cache


def reset_prediction_cache():
    """重置全局缓存（用于测试）"""
    global _prediction_cache
    _prediction_cache = None
