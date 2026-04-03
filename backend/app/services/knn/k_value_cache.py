"""
K值缓存服务
============

管理KNN预测中K值的缓存，避免每天重复优化K值。

核心功能：
1. 内存缓存K值，按股票代码+预测天数索引
2. 缓存有效期7天，过期自动失效
3. 支持手动清除缓存

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-28
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from threading import Lock
import json

logger = logging.getLogger(__name__)


class KValueCacheService:
    """K值缓存服务

    使用内存缓存存储每只股票的K值，避免每天重复优化。

    缓存结构:
    {
        "stock_code_prediction_days": {
            "k_value": 10,
            "updated_at": datetime(2026, 3, 28, 10, 0, 0),
            "hit_count": 5  # 缓存命中次数
        }
    }
    """

    # 类级别缓存，所有实例共享
    _cache: Dict[str, Dict[str, Any]] = {}
    _lock = Lock()  # 线程安全锁

    # 缓存配置
    CACHE_TTL_DAYS = 7  # 缓存有效期7天
    MAX_CACHE_SIZE = 10000  # 最大缓存条目数

    def __init__(self):
        """初始化K值缓存服务"""
        logger.info(f"K值缓存服务初始化完成 (TTL={self.CACHE_TTL_DAYS}天)")

    def _make_cache_key(self, stock_code: str, prediction_days: int) -> str:
        """生成缓存键"""
        return f"{stock_code}_{prediction_days}"

    def get_k(self, stock_code: str, prediction_days: int) -> Optional[int]:
        """
        获取缓存的K值

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数 (1, 2, 3)

        Returns:
            缓存的K值，如果未缓存或已过期则返回None
        """
        cache_key = self._make_cache_key(stock_code, prediction_days)

        with self._lock:
            if cache_key not in self._cache:
                return None

            cached = self._cache[cache_key]

            # 检查是否过期
            if self._is_expired(cached['updated_at']):
                del self._cache[cache_key]
                logger.debug(f"K值缓存过期: {cache_key}")
                return None

            # 更新命中次数
            cached['hit_count'] += 1

            logger.debug(f"K值缓存命中: {cache_key}, k={cached['k_value']}, 命中次数={cached['hit_count']}")
            return cached['k_value']

    def set_k(self, stock_code: str, prediction_days: int, k_value: int) -> None:
        """
        设置K值缓存

        Args:
            stock_code: 股票代码
            prediction_days: 预测天数
            k_value: K值
        """
        cache_key = self._make_cache_key(stock_code, prediction_days)

        with self._lock:
            # 检查缓存大小，必要时清理
            if len(self._cache) >= self.MAX_CACHE_SIZE:
                self._cleanup_expired()

                # 如果还是满了，删除最旧的条目
                if len(self._cache) >= self.MAX_CACHE_SIZE:
                    self._remove_oldest()

            self._cache[cache_key] = {
                'k_value': k_value,
                'updated_at': datetime.now(),
                'hit_count': 0
            }

            logger.debug(f"K值缓存设置: {cache_key}, k={k_value}")

    def _is_expired(self, updated_at: datetime) -> bool:
        """检查缓存是否过期"""
        return datetime.now() - updated_at > timedelta(days=self.CACHE_TTL_DAYS)

    def _cleanup_expired(self) -> int:
        """清理过期的缓存条目"""
        expired_keys = [
            key for key, value in self._cache.items()
            if self._is_expired(value['updated_at'])
        ]

        for key in expired_keys:
            del self._cache[key]

        if expired_keys:
            logger.info(f"清理过期K值缓存: {len(expired_keys)}条")

        return len(expired_keys)

    def _remove_oldest(self) -> None:
        """删除最旧的缓存条目"""
        if not self._cache:
            return

        oldest_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k]['updated_at']
        )
        del self._cache[oldest_key]
        logger.debug(f"删除最旧K值缓存: {oldest_key}")

    def clear_all(self) -> None:
        """清除所有缓存"""
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"清除所有K值缓存: {count}条")

    def clear_stock(self, stock_code: str) -> int:
        """
        清除指定股票的所有缓存

        Args:
            stock_code: 股票代码

        Returns:
            清除的条目数
        """
        with self._lock:
            keys_to_remove = [
                key for key in self._cache
                if key.startswith(f"{stock_code}_")
            ]

            for key in keys_to_remove:
                del self._cache[key]

            if keys_to_remove:
                logger.info(f"清除股票K值缓存: {stock_code}, {len(keys_to_remove)}条")

            return len(keys_to_remove)

    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息

        Returns:
            统计信息字典
        """
        with self._lock:
            total = len(self._cache)

            # 计算命中率
            total_hits = sum(
                value['hit_count'] for value in self._cache.values()
            )

            # 计算即将过期的条目数
            expiring_soon = sum(
                1 for value in self._cache.values()
                if datetime.now() - value['updated_at'] > timedelta(days=self.CACHE_TTL_DAYS - 1)
            )

            return {
                'total_entries': total,
                'max_size': self.MAX_CACHE_SIZE,
                'ttl_days': self.CACHE_TTL_DAYS,
                'total_hits': total_hits,
                'expiring_soon': expiring_soon,
                'cache_keys': list(self._cache.keys())[:20]  # 只返回前20个
            }

    def export_cache(self) -> str:
        """
        导出缓存为JSON字符串（用于调试）

        Returns:
            JSON字符串
        """
        with self._lock:
            export_data = {
                key: {
                    'k_value': value['k_value'],
                    'updated_at': value['updated_at'].isoformat(),
                    'hit_count': value['hit_count']
                }
                for key, value in self._cache.items()
            }
            return json.dumps(export_data, indent=2, ensure_ascii=False)


# 全局单例实例
k_value_cache = KValueCacheService()
