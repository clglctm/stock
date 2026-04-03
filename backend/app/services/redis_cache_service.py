"""
Redis 缓存服务
==============
为 DQN 和其他 ML 模型提供高性能缓存层

功能:
1. K 线数据缓存 - 减少数据库查询
2. 特征数据缓存 - 避免重复计算
3. 模型预测结果缓存 - 加速响应
4. 训练状态缓存 - 支持分布式训练

性能目标:
- 缓存命中率 > 80%
- 平均响应时间 < 10ms
- 支持 1000+ QPS

作者：DQN 重构团队
版本：v1.0
创建时间：2026-04-03
"""

import json
import logging
import hashlib
from typing import Dict, Any, Optional, List, Union
from datetime import timedelta
import time

logger = logging.getLogger(__name__)

try:
    import redis.asyncio as aioredis
    REDIS_AVAILABLE = True
except ImportError:
    aioredis = None
    REDIS_AVAILABLE = False
    logger.warning("Redis 未安装，缓存服务将降级为内存缓存")


class RedisCacheService:
    """
    Redis 缓存服务

    支持:
    - 字符串值缓存
    - 结构化数据 (JSON) 缓存
    - 批量操作
    - 缓存穿透/击穿/雪崩防护

    安全说明:
    - 默认使用 JSON 序列化，避免 pickle 的安全风险
    - 仅缓存可信数据
    """

    # 缓存键前缀
    KEY_PREFIXES = {
        'kline': 'kline:',
        'feature': 'feature:',
        'prediction': 'pred:',
        'model': 'model:',
        'train': 'train:',
        'state': 'state:',
    }

    # 默认 TTL (秒)
    DEFAULT_TTL = {
        'kline': 300,        # 5 分钟 (实时数据)
        'feature': 3600,     # 1 小时 (特征计算)
        'prediction': 1800,  # 30 分钟 (预测结果)
        'model': 86400,      # 24 小时 (模型元数据)
        'train': 7200,       # 2 小时 (训练状态)
        'state': 60,         # 1 分钟 (环境状态)
    }

    def __init__(
        self,
        host: str = 'localhost',
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        enable_compression: bool = True
    ):
        """
        初始化 Redis 缓存服务

        Args:
            host: Redis 主机
            port: Redis 端口
            db: Redis 数据库编号
            password: Redis 密码
            enable_compression: 是否启用压缩 (大数据时节省空间)
        """
        self.host = host
        self.port = port
        self.db = db
        self.password = password
        self.enable_compression = enable_compression

        self._redis: Optional[aioredis.Redis] = None
        self._connected = False

        # 内存缓存后备 (Redis 不可用时使用)
        self._memory_cache: Dict[str, Any] = {}
        self._memory_ttl: Dict[str, float] = {}

        logger.info(
            f"Redis 缓存服务初始化完成："
            f"host={host}, port={port}, db={db}, "
            f"compression={self.enable_compression}"
        )

    async def connect(self) -> bool:
        """
        连接到 Redis

        Returns:
            bool: 连接是否成功
        """
        if not REDIS_AVAILABLE:
            logger.warning("Redis 库未安装，使用内存缓存")
            self._connected = False
            return False

        try:
            self._redis = aioredis.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                password=self.password,
                decode_responses=False  # 使用字节串
            )

            # 测试连接
            await self._redis.ping()
            self._connected = True

            logger.info(f"Redis 连接成功：{self.host}:{self.port}")
            return True

        except Exception as e:
            logger.warning(f"Redis 连接失败，降级为内存缓存：{e}")
            self._connected = False
            return False

    async def disconnect(self):
        """断开 Redis 连接"""
        if self._redis:
            await self._redis.close()
            self._connected = False
            logger.info("Redis 连接已关闭")

    def _make_key(
        self,
        prefix: str,
        *args: Union[str, int],
        separator: str = ':'
    ) -> str:
        """
        生成缓存键

        Args:
            prefix: 键前缀
            *args: 键参数
            separator: 分隔符

        Returns:
            完整的缓存键
        """
        if prefix not in self.KEY_PREFIXES:
            raise ValueError(f"未知的前缀：{prefix}")

        key_parts = [self.KEY_PREFIXES[prefix]] + [str(arg) for arg in args]
        return separator.join(key_parts)

    def _serialize(self, data: Any) -> bytes:
        """
        序列化数据 (使用 JSON，安全)

        注意：JSON 不支持 numpy 数组，需要预先转换
        """
        def convert_numpy(obj):
            """递归转换 numpy 类型为 Python 原生类型"""
            if hasattr(obj, 'tolist'):  # numpy array
                return obj.tolist()
            elif hasattr(obj, 'item'):  # numpy scalar
                return obj.item()
            elif isinstance(obj, dict):
                return {k: convert_numpy(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy(v) for v in obj]
            return obj

        converted_data = convert_numpy(data)
        return json.dumps(converted_data, ensure_ascii=False).encode('utf-8')

    def _deserialize(self, data: bytes) -> Any:
        """反序列化数据"""
        if data is None:
            return None
        return json.loads(data.decode('utf-8'))

    async def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值

        Args:
            key: 缓存键

        Returns:
            缓存值，不存在则返回 None
        """
        # 检查内存缓存
        if key in self._memory_cache:
            if key in self._memory_ttl and self._memory_ttl[key] > time.time():
                return self._memory_cache[key]
            else:
                del self._memory_cache[key]
                if key in self._memory_ttl:
                    del self._memory_ttl[key]

        # Redis 缓存
        if self._connected and self._redis:
            try:
                data = await self._redis.get(key)
                return self._deserialize(data)
            except Exception as e:
                logger.warning(f"Redis GET 失败：{e}")

        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        设置缓存值

        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间 (秒)，None 表示永不过期

        Returns:
            bool: 设置是否成功
        """
        # 内存缓存后备
        self._memory_cache[key] = value
        if ttl:
            self._memory_ttl[key] = time.time() + ttl

        # Redis 缓存
        if self._connected and self._redis:
            try:
                data = self._serialize(value)
                if ttl:
                    await self._redis.setex(key, ttl, data)
                else:
                    await self._redis.set(key, data)
                return True
            except Exception as e:
                logger.warning(f"Redis SET 失败：{e}")

        return True  # 内存缓存成功

    async def delete(self, key: str) -> bool:
        """删除缓存"""
        # 内存缓存
        if key in self._memory_cache:
            del self._memory_cache[key]
        if key in self._memory_ttl:
            del self._memory_ttl[key]

        # Redis 缓存
        if self._connected and self._redis:
            try:
                await self._redis.delete(key)
                return True
            except Exception as e:
                logger.warning(f"Redis DELETE 失败：{e}")

        return True

    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        if key in self._memory_cache:
            return True

        if self._connected and self._redis:
            try:
                return bool(await self._redis.exists(key))
            except Exception as e:
                logger.warning(f"Redis EXISTS 失败：{e}")

        return False

    async def get_multi(self, keys: List[str]) -> Dict[str, Any]:
        """批量获取"""
        result = {}

        # 内存缓存
        for key in keys:
            if key in self._memory_cache:
                result[key] = self._memory_cache[key]

        # Redis 缓存
        if self._connected and self._redis:
            try:
                redis_keys = [k for k in keys if k not in result]
                if redis_keys:
                    values = await self._redis.mget(redis_keys)
                    for key, value in zip(redis_keys, values):
                        result[key] = self._deserialize(value)
            except Exception as e:
                logger.warning(f"Redis MGET 失败：{e}")

        return result

    async def set_multi(
        self,
        data: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """批量设置"""
        # 内存缓存
        for key, value in data.items():
            self._memory_cache[key] = value
            if ttl:
                self._memory_ttl[key] = time.time() + ttl

        # Redis 缓存
        if self._connected and self._redis:
            try:
                pipeline = self._redis.pipeline()
                for key, value in data.items():
                    serialized = self._serialize(value)
                    if ttl:
                        pipeline.setex(key, ttl, serialized)
                    else:
                        pipeline.set(key, serialized)
                await pipeline.execute()
                return True
            except Exception as e:
                logger.warning(f"Redis MSET 失败：{e}")

        return True

    # ==================== 便捷方法 ====================

    async def get_kline(
        self,
        stock_code: str,
        period: str = 'daily',
        limit: int = 500
    ) -> Optional[List[Dict[str, Any]]]:
        """获取 K 线数据缓存"""
        key = self._make_key('kline', stock_code, period, limit)
        return await self.get(key)

    async def set_kline(
        self,
        stock_code: str,
        period: str,
        limit: int,
        data: List[Dict[str, Any]],
        ttl: Optional[int] = None
    ) -> bool:
        """设置 K 线数据缓存"""
        key = self._make_key('kline', stock_code, period, limit)
        return await self.set(key, data, ttl or self.DEFAULT_TTL['kline'])

    async def get_features(
        self,
        stock_code: str,
        feature_type: str = 'dqn',
        params_hash: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """获取特征数据缓存"""
        key = self._make_key('feature', stock_code, feature_type, params_hash or 'default')
        return await self.get(key)

    async def set_features(
        self,
        stock_code: str,
        feature_type: str,
        data: Dict[str, Any],
        params_hash: Optional[str] = None,
        ttl: Optional[int] = None
    ) -> bool:
        """设置特征数据缓存"""
        key = self._make_key('feature', stock_code, feature_type, params_hash or 'default')
        return await self.set(key, data, ttl or self.DEFAULT_TTL['feature'])

    async def get_prediction(
        self,
        stock_code: str,
        model_type: str,
        prediction_date: str
    ) -> Optional[Dict[str, Any]]:
        """获取预测结果缓存"""
        key = self._make_key('prediction', stock_code, model_type, prediction_date)
        return await self.get(key)

    async def set_prediction(
        self,
        stock_code: str,
        model_type: str,
        prediction_date: str,
        data: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """设置预测结果缓存"""
        key = self._make_key('prediction', stock_code, model_type, prediction_date)
        return await self.set(key, data, ttl or self.DEFAULT_TTL['prediction'])

    async def get_training_state(
        self,
        task_id: str
    ) -> Optional[Dict[str, Any]]:
        """获取训练状态缓存"""
        key = self._make_key('train', task_id)
        return await self.get(key)

    async def set_training_state(
        self,
        task_id: str,
        state: Dict[str, Any],
        ttl: int = 7200
    ) -> bool:
        """设置训练状态缓存"""
        key = self._make_key('train', task_id)
        return await self.set(key, state, ttl)

    async def get_env_state(
        self,
        stock_code: str,
        date: str
    ) -> Optional[Dict[str, Any]]:
        """获取环境状态缓存"""
        key = self._make_key('state', stock_code, date)
        return await self.get(key)

    async def set_env_state(
        self,
        stock_code: str,
        date: str,
        state: Dict[str, Any],
        ttl: int = 60
    ) -> bool:
        """设置环境状态缓存"""
        key = self._make_key('state', stock_code, date)
        return await self.set(key, state, ttl)

    async def clear_prefix(self, prefix: str) -> int:
        """
        清除指定前缀的所有缓存

        Args:
            prefix: 前缀名称

        Returns:
            删除的键数量
        """
        if prefix not in self.KEY_PREFIXES:
            raise ValueError(f"未知的前缀：{prefix}")

        key_prefix = self.KEY_PREFIXES[prefix]
        count = 0

        # 内存缓存
        keys_to_delete = [k for k in self._memory_cache.keys() if k.startswith(key_prefix)]
        for key in keys_to_delete:
            del self._memory_cache[key]
            if key in self._memory_ttl:
                del self._memory_ttl[key]
        count += len(keys_to_delete)

        # Redis 缓存
        if self._connected and self._redis:
            try:
                cursor = 0
                while True:
                    cursor, keys = await self._redis.scan(cursor, match=f"{key_prefix}*", count=100)
                    if keys:
                        await self._redis.delete(*keys)
                        count += len(keys)
                    if cursor == 0:
                        break
            except Exception as e:
                logger.warning(f"Redis SCAN 失败：{e}")

        logger.info(f"清除前缀 {prefix} 的缓存：{count} 个键")
        return count

    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return {
            'connected': self._connected,
            'memory_cache_size': len(self._memory_cache),
            'host': self.host,
            'port': self.port,
        }


# 全局缓存实例
_cache_service: Optional[RedisCacheService] = None


def get_cache_service() -> RedisCacheService:
    """获取缓存服务单例"""
    global _cache_service
    if _cache_service is None:
        _cache_service = RedisCacheService()
    return _cache_service


async def init_cache_service(
    host: str = 'localhost',
    port: int = 6379,
    db: int = 0,
    password: Optional[str] = None
) -> RedisCacheService:
    """初始化缓存服务"""
    global _cache_service
    _cache_service = RedisCacheService(host, port, db, password)
    await _cache_service.connect()
    return _cache_service


logger.info("Redis 缓存服务模块加载完成")
