# 缓存管理器
# 功能：提供多层级缓存管理，包括内存缓存、Redis缓存和数据库缓存
# 创建时间：2025-01-14

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from functools import wraps
import hashlib

logger = logging.getLogger(__name__)


class MemoryCache:
    """内存缓存"""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 300):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.access_times: Dict[str, datetime] = {}
    
    def _is_expired(self, key: str) -> bool:
        """检查缓存是否过期"""
        if key not in self.cache:
            return True
        
        cache_item = self.cache[key]
        if 'expires_at' not in cache_item:
            return False
        
        return datetime.now() > cache_item['expires_at']
    
    def _cleanup_expired(self):
        """清理过期缓存"""
        expired_keys = []
        for key in self.cache:
            if self._is_expired(key):
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
    
    def _evict_lru(self):
        """淘汰最近最少使用的缓存项"""
        if len(self.cache) >= self.max_size:
            # 找到最久未访问的项
            lru_key = min(self.access_times.keys(), key=lambda k: self.access_times[k])
            del self.cache[lru_key]
            del self.access_times[lru_key]
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        if key not in self.cache or self._is_expired(key):
            return None
        
        # 更新访问时间
        self.access_times[key] = datetime.now()
        return self.cache[key]['value']
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置缓存值"""
        try:
            # 清理过期缓存
            self._cleanup_expired()
            
            # 如果缓存已满，淘汰LRU项
            if len(self.cache) >= self.max_size:
                self._evict_lru()
            
            # 设置缓存
            ttl = ttl or self.default_ttl
            expires_at = datetime.now() + timedelta(seconds=ttl)
            
            self.cache[key] = {
                'value': value,
                'expires_at': expires_at,
                'created_at': datetime.now()
            }
            self.access_times[key] = datetime.now()
            
            return True
            
        except Exception as e:
            logger.error(f"设置内存缓存失败: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """删除缓存项"""
        try:
            if key in self.cache:
                del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
            return True
        except Exception as e:
            logger.error(f"删除内存缓存失败: {e}")
            return False
    
    def clear(self):
        """清空所有缓存"""
        self.cache.clear()
        self.access_times.clear()
    
    def size(self) -> int:
        """获取缓存大小"""
        return len(self.cache)
    
    def stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'default_ttl': self.default_ttl
        }


class CacheManager:
    """缓存管理器"""
    
    def __init__(self):
        self.memory_cache = MemoryCache(max_size=1000, default_ttl=300)
        self.redis_cache = None  # 可以后续集成Redis
        self.cache_hits = 0
        self.cache_misses = 0
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """生成缓存键"""
        key_data = f"{prefix}:{':'.join(map(str, args))}"
        if kwargs:
            sorted_kwargs = sorted(kwargs.items())
            key_data += f":{':'.join(f'{k}={v}' for k, v in sorted_kwargs)}"
        
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, key: str, cache_type: str = 'memory') -> Optional[Any]:
        """获取缓存值"""
        try:
            if cache_type == 'memory':
                value = self.memory_cache.get(key)
                if value is not None:
                    self.cache_hits += 1
                    return value
                else:
                    self.cache_misses += 1
                    return None
            elif cache_type == 'redis' and self.redis_cache:
                # Redis缓存逻辑
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"获取缓存失败: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, cache_type: str = 'memory') -> bool:
        """设置缓存值"""
        try:
            if cache_type == 'memory':
                return self.memory_cache.set(key, value, ttl)
            elif cache_type == 'redis' and self.redis_cache:
                # Redis缓存逻辑
                pass
            
            return False
            
        except Exception as e:
            logger.error(f"设置缓存失败: {e}")
            return False
    
    def delete(self, key: str, cache_type: str = 'memory') -> bool:
        """删除缓存项"""
        try:
            if cache_type == 'memory':
                return self.memory_cache.delete(key)
            elif cache_type == 'redis' and self.redis_cache:
                # Redis缓存逻辑
                pass
            
            return False
            
        except Exception as e:
            logger.error(f"删除缓存失败: {e}")
            return False
    
    def clear(self, cache_type: str = 'all'):
        """清空缓存"""
        try:
            if cache_type in ['all', 'memory']:
                self.memory_cache.clear()
            if cache_type in ['all', 'redis'] and self.redis_cache:
                # Redis清空逻辑
                pass
        except Exception as e:
            logger.error(f"清空缓存失败: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        total_requests = self.cache_hits + self.cache_misses
        hit_rate = self.cache_hits / total_requests if total_requests > 0 else 0
        
        return {
            'memory_cache': self.memory_cache.stats(),
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'hit_rate': hit_rate,
            'total_requests': total_requests
        }


def cached(prefix: str, ttl: int = 300, cache_type: str = 'memory'):
    """缓存装饰器"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            cache_manager = get_cache_manager()
            cache_key = cache_manager._generate_key(prefix, *args, **kwargs)
            
            # 尝试从缓存获取
            cached_result = cache_manager.get(cache_key, cache_type)
            if cached_result is not None:
                logger.debug(f"缓存命中: {cache_key}")
                return cached_result
            
            # 执行函数并缓存结果
            result = await func(*args, **kwargs)
            cache_manager.set(cache_key, result, ttl, cache_type)
            logger.debug(f"缓存设置: {cache_key}")
            
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            cache_manager = get_cache_manager()
            cache_key = cache_manager._generate_key(prefix, *args, **kwargs)
            
            # 尝试从缓存获取
            cached_result = cache_manager.get(cache_key, cache_type)
            if cached_result is not None:
                logger.debug(f"缓存命中: {cache_key}")
                return cached_result
            
            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            cache_manager.set(cache_key, result, ttl, cache_type)
            logger.debug(f"缓存设置: {cache_key}")
            
            return result
        
        # 根据函数类型返回相应的包装器
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# 全局缓存管理器实例
_cache_manager = None

def get_cache_manager() -> CacheManager:
    """获取缓存管理器实例"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


# 预定义的缓存键前缀
class CacheKeys:
    """缓存键前缀常量"""
    KLINE_DATA = "kline_data"
    STOCK_INFO = "stock_info"
    FINANCIAL_DATA = "financial_data"
    MAGIC_SORT = "magic_sort"
    TECHNICAL_INDICATORS = "technical_indicators"
    DATA_QUALITY = "data_quality"
    # KNN 优化特征缓存（新增）
    KNN_ATTENTION_WEIGHTS = "knn_attention_weights"  # 注意力权重
    KNN_REGIME_FEATURES = "knn_regime_features"      # 市场状态特征
    KNN_MULTI_PERIOD = "knn_multi_period"            # 多周期特征


# KNN 缓存配置（新增）
class KNNCacheConfig:
    """KNN 缓存配置"""
    ATTENTION_WEIGHTS_TTL = 1800  # 30 分钟
    REGIME_FEATURES_TTL = 1800    # 30 分钟
    MULTI_PERIOD_TTL = 1800       # 30 分钟
    CORE_FEATURES_TTL = 1800      # 30 分钟
    OPTIMIZATION_TTL = 1800       # 30 分钟
