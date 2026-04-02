"""
特征缓存模块
============

提供特征计算的缓存功能：
- 内存缓存
- 支持 TTL 过期
- 按股票代码和日期索引

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import time
import logging
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import OrderedDict
import hashlib

logger = logging.getLogger(__name__)


@dataclass
class FeatureKey:
    """特征缓存键"""
    stock_code: str
    lookback_days: int
    feature_version: str = "v1"  # 特征计算版本

    def __hash__(self):
        return hash((self.stock_code, self.lookback_days, self.feature_version))

    def __eq__(self, other):
        if not isinstance(other, FeatureKey):
            return False
        return (
            self.stock_code == other.stock_code and
            self.lookback_days == other.lookback_days and
            self.feature_version == other.feature_version
        )


@dataclass
class CacheEntry:
    """缓存条目"""
    data: Any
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


class FeatureCache:
    """特征缓存管理器"""

    def __init__(
        self,
        max_size: int = 1000,
        default_ttl: int = 1800,  # 30 分钟
        enabled: bool = True
    ):
        """
        初始化特征缓存

        Args:
            max_size: 最大缓存条目数
            default_ttl: 默认 TTL（秒）
            enabled: 是否启用缓存
        """
        self._cache: OrderedDict[FeatureKey, CacheEntry] = OrderedDict()
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._enabled = enabled

        # 统计信息
        self._hits = 0
        self._misses = 0
        self._evictions = 0

        logger.debug(f"FeatureCache 初始化：max_size={max_size}, ttl={default_ttl}s")

    def get(self, key: FeatureKey) -> Optional[Any]:
        """
        获取缓存

        Args:
            key: 缓存键

        Returns:
            缓存数据，None 表示未命中或已过期
        """
        if not self._enabled:
            return None

        if key not in self._cache:
            self._misses += 1
            return None

        entry = self._cache[key]

        if entry.is_expired():
            self._remove(key)
            self._misses += 1
            return None

        # 更新访问信息
        entry.touch()
        self._cache.move_to_end(key)
        self._hits += 1

        logger.debug(f"缓存命中：{key.stock_code}")
        return entry.data

    def set(
        self,
        key: FeatureKey,
        value: Any,
        ttl: Optional[int] = None
    ):
        """
        设置缓存

        Args:
            key: 缓存键
            value: 缓存值
            ttl: TTL（秒），None 则使用默认值
        """
        if not self._enabled:
            return

        now = time.time()
        actual_ttl = ttl if ttl is not None else self._default_ttl

        # 如果缓存已满，移除最久未使用的条目
        if len(self._cache) >= self._max_size:
            self._remove_oldest()

        entry = CacheEntry(
            data=value,
            created_at=now,
            expires_at=now + actual_ttl,
            access_count=0,
            last_accessed=now,
        )

        self._cache[key] = entry
        logger.debug(f"缓存设置：{key.stock_code}, ttl={actual_ttl}s")

    def remove(self, key: FeatureKey):
        """移除缓存"""
        self._remove(key)
        logger.debug(f"缓存移除：{key.stock_code}")

    def _remove(self, key: FeatureKey):
        """内部移除方法"""
        if key in self._cache:
            del self._cache[key]

    def _remove_oldest(self):
        """移除最久未使用的条目"""
        if self._cache:
            oldest_key = next(iter(self._cache))
            self._remove(oldest_key)
            self._evictions += 1
            logger.debug(f"缓存驱逐：{oldest_key.stock_code}")

    def clear(self):
        """清空缓存"""
        self._cache.clear()
        logger.info("特征缓存已清空")

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0.0

        return {
            "size": len(self._cache),
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "evictions": self._evictions,
            "hit_rate": hit_rate,
            "enabled": self._enabled,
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
            logger.debug(f"清理{len(expired_keys)}个过期缓存条目")

        return len(expired_keys)

    def make_key(
        self,
        stock_code: str,
        lookback_days: int,
        feature_version: str = "v1"
    ) -> FeatureKey:
        """便捷方法：创建缓存键"""
        return FeatureKey(
            stock_code=stock_code,
            lookback_days=lookback_days,
            feature_version=feature_version,
        )


# 全局缓存实例
_feature_cache: Optional[FeatureCache] = None


def get_feature_cache(
    max_size: int = 1000,
    ttl: int = 1800,
    enabled: bool = True
) -> FeatureCache:
    """获取全局特征缓存实例"""
    global _feature_cache
    if _feature_cache is None:
        _feature_cache = FeatureCache(
            max_size=max_size,
            default_ttl=ttl,
            enabled=enabled,
        )
    return _feature_cache


def reset_feature_cache():
    """重置全局缓存（用于测试）"""
    global _feature_cache
    _feature_cache = None
