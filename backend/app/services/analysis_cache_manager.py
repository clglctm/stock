"""
分析缓存管理器
==============

核心功能：
1. 实现分析结果的智能缓存
2. 确保相同输入产生相同输出
3. 提供缓存失效和更新机制
4. 支持多种缓存策略

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

import logging
import hashlib
import json
import time
import asyncio
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import threading
from collections import OrderedDict

logger = logging.getLogger(__name__)

class CacheStrategy(Enum):
    """缓存策略"""
    LRU = "lru"                    # 最近最少使用
    TTL = "ttl"                    # 生存时间
    SIZE_LIMITED = "size_limited"  # 大小限制
    HYBRID = "hybrid"              # 混合策略

@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    data: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int
    size_bytes: int
    ttl_seconds: Optional[int] = None
    tags: List[str] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []

@dataclass
class CacheStats:
    """缓存统计"""
    total_entries: int
    total_size_bytes: int
    hit_count: int
    miss_count: int
    hit_rate: float
    eviction_count: int
    creation_time: datetime

class AnalysisCacheManager:
    """分析缓存管理器"""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600, strategy: CacheStrategy = CacheStrategy.HYBRID):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.strategy = strategy
        
        # 缓存存储
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
        
        # 统计信息
        self._stats = CacheStats(
            total_entries=0,
            total_size_bytes=0,
            hit_count=0,
            miss_count=0,
            hit_rate=0.0,
            eviction_count=0,
            creation_time=datetime.now()
        )
        
        # 启动清理任务
        self._cleanup_task = None
        self._start_cleanup_task()
        
        logger.info(f"分析缓存管理器初始化完成，策略: {strategy.value}, 最大大小: {max_size}")
    
    def generate_cache_key(self, input_data: Dict[str, Any]) -> str:
        """
        生成缓存键
        
        Args:
            input_data: 输入数据
            
        Returns:
            str: 缓存键
        """
        try:
            # 标准化输入数据
            normalized_data = self._normalize_input_data(input_data)
            
            # 生成JSON字符串
            json_str = json.dumps(normalized_data, sort_keys=True, ensure_ascii=False)
            
            # 生成MD5哈希
            cache_key = hashlib.md5(json_str.encode('utf-8')).hexdigest()
            
            logger.debug(f"生成缓存键: {cache_key[:16]}...")
            return cache_key
            
        except Exception as e:
            logger.error(f"生成缓存键失败: {e}")
            # 使用时间戳作为备用键
            return f"fallback_{int(time.time())}"
    
    def get_cached_result(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        获取缓存结果
        
        Args:
            cache_key: 缓存键
            
        Returns:
            Optional[Dict[str, Any]]: 缓存的结果，如果不存在则返回None
        """
        try:
            with self._lock:
                if cache_key not in self._cache:
                    self._stats.miss_count += 1
                    self._update_hit_rate()
                    logger.debug(f"缓存未命中: {cache_key[:16]}...")
                    return None
                
                entry = self._cache[cache_key]
                
                # 检查TTL
                if self._is_entry_expired(entry):
                    del self._cache[cache_key]
                    self._stats.total_entries -= 1
                    self._stats.total_size_bytes -= entry.size_bytes
                    self._stats.miss_count += 1
                    self._update_hit_rate()
                    logger.debug(f"缓存条目已过期: {cache_key[:16]}...")
                    return None
                
                # 更新访问信息
                entry.last_accessed = datetime.now()
                entry.access_count += 1
                
                # 移动到末尾（LRU）
                self._cache.move_to_end(cache_key)
                
                self._stats.hit_count += 1
                self._update_hit_rate()
                logger.debug(f"缓存命中: {cache_key[:16]}...")
                
                return entry.data
                
        except Exception as e:
            logger.error(f"获取缓存结果失败: {e}")
            return None
    
    def cache_result(self, cache_key: str, result: Dict[str, Any], ttl: Optional[int] = None, tags: Optional[List[str]] = None) -> bool:
        """
        缓存结果
        
        Args:
            cache_key: 缓存键
            result: 要缓存的结果
            ttl: 生存时间（秒）
            tags: 标签列表
            
        Returns:
            bool: 缓存是否成功
        """
        try:
            with self._lock:
                # 计算数据大小
                result_size = self._calculate_data_size(result)
                
                # 创建缓存条目
                entry = CacheEntry(
                    key=cache_key,
                    data=result,
                    created_at=datetime.now(),
                    last_accessed=datetime.now(),
                    access_count=1,
                    size_bytes=result_size,
                    ttl_seconds=ttl or self.default_ttl,
                    tags=tags or []
                )
                
                # 检查是否需要清理缓存
                if self._should_evict():
                    self._evict_entries()
                
                # 添加到缓存
                self._cache[cache_key] = entry
                self._stats.total_entries += 1
                self._stats.total_size_bytes += result_size
                
                logger.debug(f"缓存结果: {cache_key[:16]}..., 大小: {result_size} bytes")
                return True
                
        except Exception as e:
            logger.error(f"缓存结果失败: {e}")
            return False
    
    def invalidate_cache(self, pattern: Optional[str] = None, tags: Optional[List[str]] = None) -> int:
        """
        使缓存失效
        
        Args:
            pattern: 键模式（支持通配符）
            tags: 标签列表
            
        Returns:
            int: 失效的条目数量
        """
        try:
            with self._lock:
                invalidated_count = 0
                keys_to_remove = []
                
                for key, entry in self._cache.items():
                    should_invalidate = False
                    
                    # 模式匹配
                    if pattern and self._match_pattern(key, pattern):
                        should_invalidate = True
                    
                    # 标签匹配
                    if tags and any(tag in entry.tags for tag in tags):
                        should_invalidate = True
                    
                    if should_invalidate:
                        keys_to_remove.append(key)
                
                # 移除匹配的条目
                for key in keys_to_remove:
                    entry = self._cache[key]
                    del self._cache[key]
                    self._stats.total_entries -= 1
                    self._stats.total_size_bytes -= entry.size_bytes
                    invalidated_count += 1
                
                logger.info(f"缓存失效完成，失效条目数: {invalidated_count}")
                return invalidated_count
                
        except Exception as e:
            logger.error(f"缓存失效失败: {e}")
            return 0
    
    def clear_cache(self) -> bool:
        """清空所有缓存"""
        try:
            with self._lock:
                self._cache.clear()
                self._stats.total_entries = 0
                self._stats.total_size_bytes = 0
                self._stats.eviction_count += 1
                
                logger.info("缓存已清空")
                return True
                
        except Exception as e:
            logger.error(f"清空缓存失败: {e}")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        try:
            with self._lock:
                return {
                    'total_entries': self._stats.total_entries,
                    'total_size_bytes': self._stats.total_size_bytes,
                    'total_size_mb': self._stats.total_size_bytes / (1024 * 1024),
                    'hit_count': self._stats.hit_count,
                    'miss_count': self._stats.miss_count,
                    'hit_rate': self._stats.hit_rate,
                    'eviction_count': self._stats.eviction_count,
                    'max_size': self.max_size,
                    'strategy': self.strategy.value,
                    'creation_time': self._stats.creation_time.isoformat(),
                    'uptime_hours': (datetime.now() - self._stats.creation_time).total_seconds() / 3600
                }
                
        except Exception as e:
            logger.error(f"获取缓存统计失败: {e}")
            return {}
    
    def get_cache_info(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """获取缓存条目信息"""
        try:
            with self._lock:
                if cache_key not in self._cache:
                    return None
                
                entry = self._cache[cache_key]
                return {
                    'key': entry.key,
                    'created_at': entry.created_at.isoformat(),
                    'last_accessed': entry.last_accessed.isoformat(),
                    'access_count': entry.access_count,
                    'size_bytes': entry.size_bytes,
                    'ttl_seconds': entry.ttl_seconds,
                    'tags': entry.tags,
                    'is_expired': self._is_entry_expired(entry)
                }
                
        except Exception as e:
            logger.error(f"获取缓存信息失败: {e}")
            return None
    
    def _normalize_input_data(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """标准化输入数据"""
        try:
            normalized = {}
            
            for key, value in input_data.items():
                if key in ['timestamp', 'created_at', 'updated_at']:
                    # 跳过时间戳字段
                    continue
                elif isinstance(value, dict):
                    normalized[key] = self._normalize_input_data(value)
                elif isinstance(value, list):
                    normalized[key] = [self._normalize_input_data(item) if isinstance(item, dict) else item for item in value]
                else:
                    normalized[key] = value
            
            return normalized
            
        except Exception as e:
            logger.error(f"标准化输入数据失败: {e}")
            return input_data
    
    def _calculate_data_size(self, data: Any) -> int:
        """计算数据大小（字节）"""
        try:
            json_str = json.dumps(data, ensure_ascii=False)
            return len(json_str.encode('utf-8'))
        except Exception as e:
            logger.error(f"计算数据大小失败: {e}")
            return 0
    
    def _is_entry_expired(self, entry: CacheEntry) -> bool:
        """检查缓存条目是否过期"""
        try:
            if entry.ttl_seconds is None:
                return False
            
            age = (datetime.now() - entry.created_at).total_seconds()
            return age > entry.ttl_seconds
            
        except Exception as e:
            logger.error(f"检查缓存条目过期失败: {e}")
            return True
    
    def _should_evict(self) -> bool:
        """检查是否需要清理缓存"""
        try:
            return len(self._cache) >= self.max_size
            
        except Exception as e:
            logger.error(f"检查是否需要清理缓存失败: {e}")
            return False
    
    def _evict_entries(self):
        """清理缓存条目"""
        try:
            if self.strategy == CacheStrategy.LRU:
                self._evict_lru()
            elif self.strategy == CacheStrategy.TTL:
                self._evict_expired()
            elif self.strategy == CacheStrategy.SIZE_LIMITED:
                self._evict_by_size()
            elif self.strategy == CacheStrategy.HYBRID:
                self._evict_hybrid()
            
            self._stats.eviction_count += 1
            
        except Exception as e:
            logger.error(f"清理缓存条目失败: {e}")
    
    def _evict_lru(self):
        """LRU清理策略"""
        try:
            # 移除最久未使用的条目
            while len(self._cache) >= self.max_size * 0.9:  # 保留90%的空间
                if self._cache:
                    oldest_key = next(iter(self._cache))
                    entry = self._cache[oldest_key]
                    del self._cache[oldest_key]
                    self._stats.total_entries -= 1
                    self._stats.total_size_bytes -= entry.size_bytes
                    
        except Exception as e:
            logger.error(f"LRU清理失败: {e}")
    
    def _evict_expired(self):
        """TTL清理策略"""
        try:
            expired_keys = []
            for key, entry in self._cache.items():
                if self._is_entry_expired(entry):
                    expired_keys.append(key)
            
            for key in expired_keys:
                entry = self._cache[key]
                del self._cache[key]
                self._stats.total_entries -= 1
                self._stats.total_size_bytes -= entry.size_bytes
                
        except Exception as e:
            logger.error(f"TTL清理失败: {e}")
    
    def _evict_by_size(self):
        """大小限制清理策略"""
        try:
            # 按大小排序，移除最大的条目
            sorted_entries = sorted(self._cache.items(), key=lambda x: x[1].size_bytes, reverse=True)
            
            while len(self._cache) >= self.max_size * 0.9:
                if sorted_entries:
                    key, entry = sorted_entries.pop(0)
                    if key in self._cache:
                        del self._cache[key]
                        self._stats.total_entries -= 1
                        self._stats.total_size_bytes -= entry.size_bytes
                        
        except Exception as e:
            logger.error(f"大小限制清理失败: {e}")
    
    def _evict_hybrid(self):
        """混合清理策略"""
        try:
            # 先清理过期的
            self._evict_expired()
            
            # 如果还是太多，使用LRU清理
            if len(self._cache) >= self.max_size * 0.9:
                self._evict_lru()
                
        except Exception as e:
            logger.error(f"混合清理失败: {e}")
    
    def _match_pattern(self, key: str, pattern: str) -> bool:
        """模式匹配"""
        try:
            import fnmatch
            return fnmatch.fnmatch(key, pattern)
        except Exception as e:
            logger.error(f"模式匹配失败: {e}")
            return False
    
    def _update_hit_rate(self):
        """更新命中率"""
        try:
            total_requests = self._stats.hit_count + self._stats.miss_count
            if total_requests > 0:
                self._stats.hit_rate = self._stats.hit_count / total_requests
            else:
                self._stats.hit_rate = 0.0
        except Exception as e:
            logger.error(f"更新命中率失败: {e}")
    
    def _start_cleanup_task(self):
        """启动清理任务"""
        try:
            def cleanup_worker():
                while True:
                    try:
                        time.sleep(300)  # 每5分钟清理一次
                        self._cleanup_expired_entries()
                    except Exception as e:
                        logger.error(f"清理任务失败: {e}")
            
            cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
            cleanup_thread.start()
            
        except Exception as e:
            logger.error(f"启动清理任务失败: {e}")
    
    def _cleanup_expired_entries(self):
        """清理过期条目"""
        try:
            with self._lock:
                expired_keys = []
                for key, entry in self._cache.items():
                    if self._is_entry_expired(entry):
                        expired_keys.append(key)
                
                for key in expired_keys:
                    entry = self._cache[key]
                    del self._cache[key]
                    self._stats.total_entries -= 1
                    self._stats.total_size_bytes -= entry.size_bytes
                
                if expired_keys:
                    logger.info(f"清理了 {len(expired_keys)} 个过期缓存条目")
                    
        except Exception as e:
            logger.error(f"清理过期条目失败: {e}")


# 全局实例
analysis_cache_manager = AnalysisCacheManager(
    max_size=1000,
    default_ttl=3600,  # 1小时
    strategy=CacheStrategy.HYBRID
)
