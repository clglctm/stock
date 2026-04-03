"""
预测结果缓存服务
=================

缓存 KNN 预测结果，支持内存缓存和 TTL 过期机制。

核心功能：
- 内存缓存预测结果
- 缓存键：stock_code + prediction_days + feature_hash
- TTL: 可配置（默认 24 小时）
- 支持按股票清除缓存

作者：KNN 增强团队
版本：v1.0
创建时间：2026-04-02
"""

import logging
import threading
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from collections import OrderedDict

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    """预测结果数据类"""
    stock_code: str
    prediction_days: int
    predicted_direction: str
    predicted_price: float
    current_price: float
    predicted_change_percent: float
    confidence_score: float
    direction_probabilities: Dict[str, float]
    k_value: int
    model_type: str
    feature_count: int
    execution_time: float
    timestamp: Optional[str] = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PredictionResult':
        """从字典创建"""
        return cls(**data)


@dataclass
class CacheEntry:
    """缓存条目"""
    result: PredictionResult
    created_at: datetime
    expires_at: datetime
    access_count: int = 0
    last_accessed: Optional[datetime] = None

    def is_expired(self) -> bool:
        """检查是否过期"""
        return datetime.now() > self.expires_at

    def access(self):
        """访问条目"""
        self.access_count += 1
        self.last_accessed = datetime.now()


class PredictionCache:
    """预测结果缓存服务

    使用 LRU 策略的内存缓存，支持：
    - 按键存取
    - TTL 过期
    - 按股票清除
    - 缓存统计
    """

    # 类级别共享缓存（所有实例共享）
    _cache: OrderedDict[str, CacheEntry] = OrderedDict()
    _lock = threading.Lock()

    # 默认配置
    DEFAULT_TTL_SECONDS = 86400  # 24 小时
    MAX_CACHE_SIZE = 5000  # 最大缓存条目数

    def __init__(self, ttl_seconds: Optional[int] = None, max_size: Optional[int] = None):
        """
        初始化预测缓存

        Args:
            ttl_seconds: 默认 TTL（秒）
            max_size: 最大缓存条目数
        """
        self._default_ttl = ttl_seconds or self.DEFAULT_TTL_SECONDS
        self._max_size = max_size or self.MAX_CACHE_SIZE

        logger.info(
            f"✅ 预测缓存服务初始化完成 "
            f"(TTL={self._default_ttl}s, 最大容量={self._max_size})"
        )

    def _make_key(
        self,
        stock_code: str,
        prediction_days: int,
        feature_hash: Optional[str] = None
    ) -> str:
        """
        生成缓存键

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            feature_hash: 特征哈希（可选）

        Returns:
            缓存键字符串
        """
        if feature_hash:
            return f"{stock_code}_{prediction_days}_{feature_hash}"
        return f"{stock_code}_{prediction_days}"

    def get(self, key: str) -> Optional[PredictionResult]:
        """
        获取缓存的预测结果

        Args:
            key: 缓存键

        Returns:
            预测结果，如果不存在或已过期则返回 None
        """
        with self._lock:
            if key not in self._cache:
                return None

            entry = self._cache[key]

            # 检查是否过期
            if entry.is_expired():
                del self._cache[key]
                logger.debug(f"预测缓存过期：{key}")
                return None

            # 更新访问信息（LRU）
            self._cache.move_to_end(key)
            entry.access()

            logger.debug(f"预测缓存命中：{key}, 访问次数={entry.access_count}")
            return entry.result

    def set(
        self,
        key: str,
        result: PredictionResult,
        ttl_seconds: Optional[int] = None
    ) -> None:
        """
        设置缓存

        Args:
            key: 缓存键
            result: 预测结果
            ttl_seconds: 自定义 TTL（秒）
        """
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        now = datetime.now()

        with self._lock:
            # 检查缓存大小，必要时清理
            if len(self._cache) >= self._max_size:
                self._evict_lru(count=max(1, self._max_size // 10))

            # 创建缓存条目
            entry = CacheEntry(
                result=result,
                created_at=now,
                expires_at=now + timedelta(seconds=ttl),
                access_count=0,
                last_accessed=now
            )

            # 如果已存在，先删除
            if key in self._cache:
                del self._cache[key]

            self._cache[key] = entry
            logger.debug(f"预测缓存设置：{key}, TTL={ttl}s")

    def _evict_lru(self, count: int = 1) -> int:
        """
        驱逐 LRU 条目

        Args:
            count: 驱逐数量

        Returns:
            实际驱逐的条目数
        """
        evicted = 0
        for _ in range(min(count, len(self._cache))):
            if self._cache:
                # 删除最久未访问的条目
                self._cache.popitem(last=False)
                evicted += 1

        if evicted > 0:
            logger.debug(f"LRU 驱逐：{evicted} 条")

        return evicted

    def delete(self, key: str) -> bool:
        """
        删除缓存

        Args:
            key: 缓存键

        Returns:
            是否删除成功
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                logger.debug(f"预测缓存删除：{key}")
                return True
            return False

    def clear_by_stock(self, stock_code: str) -> int:
        """
        清除指定股票的所有缓存

        Args:
            stock_code: 股票代码

        Returns:
            清除的条目数
        """
        with self._lock:
            keys_to_remove = [k for k in self._cache.keys() if k.startswith(f"{stock_code}_")]
            for key in keys_to_remove:
                del self._cache[key]

            logger.info(f"清除股票预测缓存：{stock_code}, {len(keys_to_remove)} 条")
            return len(keys_to_remove)

    def clear_all(self) -> int:
        """
        清除所有缓存

        Returns:
            清除的条目数
        """
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"清除所有预测缓存：{count} 条")
            return count

    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息

        Returns:
            统计信息字典
        """
        with self._lock:
            now = datetime.now()
            total = len(self._cache)

            # 计算过期和活跃的条目
            expired = sum(1 for e in self._cache.values() if e.is_expired())
            active = total - expired

            # 计算访问统计
            total_accesses = sum(e.access_count for e in self._cache.values())

            # 计算即将过期的条目（5 分钟内）
            expiring_soon = sum(
                1 for e in self._cache.values()
                if not e.is_expired() and (e.expires_at - now).total_seconds() < 300
            )

            # 获取缓存键列表（前 20 个）
            cache_keys = list(self._cache.keys())[:20]

            return {
                'total_entries': total,
                'active_entries': active,
                'expired_entries': expired,
                'expiring_soon': expiring_soon,
                'max_size': self._max_size,
                'default_ttl_seconds': self._default_ttl,
                'total_accesses': total_accesses,
                'avg_accesses_per_entry': total_accesses / active if active > 0 else 0,
                'cache_keys': cache_keys
            }

    def get_entry_info(self, key: str) -> Optional[Dict[str, Any]]:
        """
        获取缓存条目详细信息

        Args:
            key: 缓存键

        Returns:
            条目信息字典，如果不存在则返回 None
        """
        with self._lock:
            if key not in self._cache:
                return None

            entry = self._cache[key]
            now = datetime.now()

            return {
                'key': key,
                'created_at': entry.created_at.isoformat(),
                'expires_at': entry.expires_at.isoformat(),
                'ttl_remaining_seconds': max(0, (entry.expires_at - now).total_seconds()),
                'access_count': entry.access_count,
                'last_accessed': entry.last_accessed.isoformat() if entry.last_accessed else None,
                'is_expired': entry.is_expired(),
                'result': entry.result.to_dict()
            }

    def export_cache(self) -> str:
        """
        导出缓存为 JSON 字符串（用于调试）

        Returns:
            JSON 字符串
        """
        import json

        with self._lock:
            export_data = {
                key: entry.result.to_dict()
                for key, entry in self._cache.items()
                if not entry.is_expired()
            }
            return json.dumps(export_data, indent=2, ensure_ascii=False)

    def cleanup_expired(self) -> int:
        """
        清理过期的缓存条目

        Returns:
            清理的条目数
        """
        with self._lock:
            expired_keys = [k for k, e in self._cache.items() if e.is_expired()]
            for key in expired_keys:
                del self._cache[key]

            if expired_keys:
                logger.info(f"清理过期预测缓存：{len(expired_keys)} 条")

            return len(expired_keys)


# 全局单例实例
prediction_cache = PredictionCache()
