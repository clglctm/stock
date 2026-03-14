# 缓存管理器测试用例
# 功能：测试缓存管理器的各项功能
# 创建时间：2025-01-14

import pytest
import time
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

from app.core.cache_manager import MemoryCache, CacheManager, cached, CacheKeys


class TestMemoryCache:
    """内存缓存测试类"""
    
    @pytest.fixture
    def cache(self):
        """创建内存缓存实例"""
        return MemoryCache(max_size=3, default_ttl=2)
    
    def test_set_and_get_success(self, cache):
        """测试设置和获取缓存成功"""
        key = "test_key"
        value = {"data": "test_value"}
        
        # 设置缓存
        result = cache.set(key, value)
        assert result is True
        
        # 获取缓存
        retrieved_value = cache.get(key)
        assert retrieved_value == value
    
    def test_get_nonexistent_key(self, cache):
        """测试获取不存在的键"""
        value = cache.get("nonexistent_key")
        assert value is None
    
    def test_set_with_custom_ttl(self, cache):
        """测试使用自定义TTL设置缓存"""
        key = "test_key"
        value = "test_value"
        ttl = 1
        
        cache.set(key, value, ttl)
        
        # 立即获取应该成功
        assert cache.get(key) == value
        
        # 等待TTL过期
        time.sleep(1.1)
        
        # 获取应该返回None
        assert cache.get(key) is None
    
    def test_delete_existing_key(self, cache):
        """测试删除存在的键"""
        key = "test_key"
        value = "test_value"
        
        cache.set(key, value)
        assert cache.get(key) == value
        
        result = cache.delete(key)
        assert result is True
        assert cache.get(key) is None
    
    def test_delete_nonexistent_key(self, cache):
        """测试删除不存在的键"""
        result = cache.delete("nonexistent_key")
        assert result is True  # 删除不存在的键也应该返回True
    
    def test_clear_cache(self, cache):
        """测试清空缓存"""
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        assert cache.size() == 2
        
        cache.clear()
        
        assert cache.size() == 0
        assert cache.get("key1") is None
        assert cache.get("key2") is None
    
    def test_max_size_limit(self, cache):
        """测试最大大小限制"""
        # 设置最大大小为3
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.set("key3", "value3")
        
        assert cache.size() == 3
        
        # 添加第4个键，应该淘汰最久未访问的
        cache.set("key4", "value4")
        
        assert cache.size() == 3
        # key1应该被淘汰
        assert cache.get("key1") is None
        # key4应该存在
        assert cache.get("key4") == "value4"
    
    def test_lru_eviction(self, cache):
        """测试LRU淘汰策略"""
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.set("key3", "value3")
        
        # 访问key1，使其成为最近访问的
        cache.get("key1")
        
        # 添加新键，应该淘汰key2（最久未访问）
        cache.set("key4", "value4")
        
        assert cache.get("key1") == "value1"  # 应该存在
        assert cache.get("key2") is None      # 应该被淘汰
        assert cache.get("key3") == "value3"  # 应该存在
        assert cache.get("key4") == "value4"  # 应该存在
    
    def test_expired_cleanup(self, cache):
        """测试过期缓存清理"""
        # 设置短期过期的缓存
        cache.set("key1", "value1", ttl=1)
        cache.set("key2", "value2", ttl=1)
        
        # 等待过期
        time.sleep(1.1)
        
        # 设置新缓存，触发清理
        cache.set("key3", "value3")
        
        # 过期缓存应该被清理
        assert cache.get("key1") is None
        assert cache.get("key2") is None
        assert cache.get("key3") == "value3"
    
    def test_stats(self, cache):
        """测试缓存统计信息"""
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        stats = cache.stats()
        
        assert stats['size'] == 2
        assert stats['max_size'] == 3
        assert stats['default_ttl'] == 2


class TestCacheManager:
    """缓存管理器测试类"""
    
    @pytest.fixture
    def manager(self):
        """创建缓存管理器实例"""
        return CacheManager()
    
    def test_generate_key(self, manager):
        """测试生成缓存键"""
        key1 = manager._generate_key("prefix", "arg1", "arg2", param1="value1", param2="value2")
        key2 = manager._generate_key("prefix", "arg1", "arg2", param1="value1", param2="value2")
        key3 = manager._generate_key("prefix", "arg1", "arg2", param1="value2", param2="value1")
        
        # 相同参数应该生成相同键
        assert key1 == key2
        # 不同参数应该生成不同键
        assert key1 != key3
    
    def test_set_and_get_memory_cache(self, manager):
        """测试内存缓存设置和获取"""
        key = "test_key"
        value = {"data": "test_value"}
        
        # 设置缓存
        result = manager.set(key, value, cache_type='memory')
        assert result is True
        
        # 获取缓存
        retrieved_value = manager.get(key, cache_type='memory')
        assert retrieved_value == value
    
    def test_delete_memory_cache(self, manager):
        """测试删除内存缓存"""
        key = "test_key"
        value = "test_value"
        
        manager.set(key, value, cache_type='memory')
        assert manager.get(key, cache_type='memory') == value
        
        result = manager.delete(key, cache_type='memory')
        assert result is True
        assert manager.get(key, cache_type='memory') is None
    
    def test_clear_memory_cache(self, manager):
        """测试清空内存缓存"""
        manager.set("key1", "value1", cache_type='memory')
        manager.set("key2", "value2", cache_type='memory')
        
        manager.clear(cache_type='memory')
        
        assert manager.get("key1", cache_type='memory') is None
        assert manager.get("key2", cache_type='memory') is None
    
    def test_get_stats(self, manager):
        """测试获取统计信息"""
        # 设置一些缓存
        manager.set("key1", "value1", cache_type='memory')
        manager.set("key2", "value2", cache_type='memory')
        
        # 获取缓存（增加命中次数）
        manager.get("key1", cache_type='memory')
        manager.get("nonexistent", cache_type='memory')  # 增加未命中次数
        
        stats = manager.get_stats()
        
        assert 'memory_cache' in stats
        assert stats['cache_hits'] == 1
        assert stats['cache_misses'] == 1
        assert stats['total_requests'] == 2
        assert stats['hit_rate'] == 0.5


class TestCacheDecorator:
    """缓存装饰器测试类"""
    
    def test_cached_sync_function(self):
        """测试同步函数缓存装饰器"""
        call_count = 0
        
        @cached("test_prefix", ttl=60)
        def sync_function(x, y):
            nonlocal call_count
            call_count += 1
            return x + y
        
        # 第一次调用
        result1 = sync_function(1, 2)
        assert result1 == 3
        assert call_count == 1
        
        # 第二次调用（应该使用缓存）
        result2 = sync_function(1, 2)
        assert result2 == 3
        assert call_count == 1  # 调用次数不应该增加
        
        # 不同参数调用
        result3 = sync_function(2, 3)
        assert result3 == 5
        assert call_count == 2  # 调用次数应该增加
    
    @pytest.mark.asyncio
    async def test_cached_async_function(self):
        """测试异步函数缓存装饰器"""
        call_count = 0
        
        @cached("test_prefix", ttl=60)
        async def async_function(x, y):
            nonlocal call_count
            call_count += 1
            return x * y
        
        # 第一次调用
        result1 = await async_function(2, 3)
        assert result1 == 6
        assert call_count == 1
        
        # 第二次调用（应该使用缓存）
        result2 = await async_function(2, 3)
        assert result2 == 6
        assert call_count == 1  # 调用次数不应该增加


class TestCacheKeys:
    """缓存键常量测试类"""
    
    def test_cache_keys_constants(self):
        """测试缓存键常量"""
        assert CacheKeys.KLINE_DATA == "kline_data"
        assert CacheKeys.STOCK_INFO == "stock_info"
        assert CacheKeys.FINANCIAL_DATA == "financial_data"
        assert CacheKeys.MAGIC_SORT == "magic_sort"
        assert CacheKeys.TECHNICAL_INDICATORS == "technical_indicators"
        assert CacheKeys.DATA_QUALITY == "data_quality"


if __name__ == '__main__':
    pytest.main([__file__])
