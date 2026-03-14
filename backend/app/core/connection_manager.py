"""
连接管理器
==========

管理活跃连接，实现连接超时管理，提供连接清理接口
用于防止资源泄漏和无限循环问题

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import asyncio
import logging
import time
import weakref
from typing import Dict, Set, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class ConnectionInfo:
    """连接信息"""
    connection_id: str
    connection_type: str  # 'sse', 'websocket', 'stream'
    start_time: datetime
    last_activity: datetime
    endpoint: str
    client_info: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class ConnectionManager:
    """连接管理器"""
    
    def __init__(self, max_connections: int = 1000, default_timeout: int = 300):
        self.max_connections = max_connections
        self.default_timeout = default_timeout
        self._connections: Dict[str, ConnectionInfo] = {}
        self._connection_tasks: Dict[str, asyncio.Task] = {}
        self._cleanup_task: Optional[asyncio.Task] = None
        self._lock = None  # 延迟初始化
        self._initialized = False
        
        logger.info(f"连接管理器初始化完成，最大连接数: {max_connections}")
    
    async def _ensure_initialized(self):
        """确保连接管理器已初始化"""
        if not self._initialized:
            self._lock = asyncio.Lock()
            self._start_cleanup_task()
            self._initialized = True
    
    def _start_cleanup_task(self):
        """启动清理任务"""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_connections())
    
    async def _cleanup_expired_connections(self):
        """清理过期连接"""
        while True:
            try:
                await asyncio.sleep(30)  # 每30秒检查一次
                await self._cleanup_expired()
            except asyncio.CancelledError:
                logger.info("连接清理任务被取消")
                break
            except Exception as e:
                logger.error(f"连接清理任务错误: {e}")
    
    async def _cleanup_expired(self):
        """清理过期连接"""
        current_time = datetime.now()
        expired_connections = []
        
        async with self._lock:
            for conn_id, conn_info in self._connections.items():
                # 检查连接是否超时
                if (current_time - conn_info.last_activity).seconds > self.default_timeout:
                    expired_connections.append(conn_id)
        
        # 清理过期连接
        for conn_id in expired_connections:
            await self.remove_connection(conn_id)
            logger.info(f"清理过期连接: {conn_id}")
    
    async def add_connection(
        self, 
        connection_id: str, 
        connection_type: str, 
        endpoint: str,
        client_info: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加连接"""
        await self._ensure_initialized()
        async with self._lock:
            # 检查连接数限制
            if len(self._connections) >= self.max_connections:
                logger.warning(f"连接数已达上限: {self.max_connections}")
                return False
            
            # 检查是否已存在
            if connection_id in self._connections:
                logger.warning(f"连接已存在: {connection_id}")
                return False
            
            # 创建连接信息
            conn_info = ConnectionInfo(
                connection_id=connection_id,
                connection_type=connection_type,
                start_time=datetime.now(),
                last_activity=datetime.now(),
                endpoint=endpoint,
                client_info=client_info,
                metadata=metadata
            )
            
            self._connections[connection_id] = conn_info
            logger.info(f"添加连接: {connection_id}, 类型: {connection_type}")
            
            return True
    
    async def update_activity(self, connection_id: str) -> bool:
        """更新连接活动时间"""
        await self._ensure_initialized()
        async with self._lock:
            if connection_id in self._connections:
                self._connections[connection_id].last_activity = datetime.now()
                return True
            return False
    
    async def remove_connection(self, connection_id: str) -> bool:
        """移除连接"""
        await self._ensure_initialized()
        async with self._lock:
            # 移除连接信息
            if connection_id in self._connections:
                del self._connections[connection_id]
                logger.info(f"移除连接: {connection_id}")
            
            # 取消相关任务
            if connection_id in self._connection_tasks:
                task = self._connection_tasks[connection_id]
                if not task.done():
                    task.cancel()
                del self._connection_tasks[connection_id]
            
            return True
    
    async def get_connection_info(self, connection_id: str) -> Optional[ConnectionInfo]:
        """获取连接信息"""
        await self._ensure_initialized()
        async with self._lock:
            return self._connections.get(connection_id)
    
    async def get_all_connections(self) -> Dict[str, ConnectionInfo]:
        """获取所有连接"""
        await self._ensure_initialized()
        async with self._lock:
            return self._connections.copy()
    
    async def get_connection_stats(self) -> Dict[str, Any]:
        """获取连接统计信息"""
        await self._ensure_initialized()
        async with self._lock:
            current_time = datetime.now()
            
            # 按类型统计
            type_stats = {}
            total_connections = len(self._connections)
            active_connections = 0
            
            for conn_info in self._connections.values():
                conn_type = conn_info.connection_type
                if conn_type not in type_stats:
                    type_stats[conn_type] = 0
                type_stats[conn_type] += 1
                
                # 检查是否活跃（最近5分钟内有活动）
                if (current_time - conn_info.last_activity).seconds < 300:
                    active_connections += 1
            
            return {
                'total_connections': total_connections,
                'active_connections': active_connections,
                'max_connections': self.max_connections,
                'type_stats': type_stats,
                'utilization_rate': (total_connections / self.max_connections) * 100 if self.max_connections > 0 else 0
            }
    
    async def cleanup_all_connections(self):
        """清理所有连接"""
        await self._ensure_initialized()
        async with self._lock:
            # 取消所有任务
            for task in self._connection_tasks.values():
                if not task.done():
                    task.cancel()
            
            self._connection_tasks.clear()
            self._connections.clear()
            
            logger.info("已清理所有连接")
    
    async def shutdown(self):
        """关闭连接管理器"""
        # 取消清理任务
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        # 清理所有连接
        await self.cleanup_all_connections()
        
        logger.info("连接管理器已关闭")


# 全局连接管理器实例
connection_manager = ConnectionManager()


async def get_connection_manager() -> ConnectionManager:
    """获取连接管理器实例"""
    return connection_manager
