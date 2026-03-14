# WebSocket连接管理器
# 功能：管理WebSocket连接，提供实时进度反馈
# 创建时间：2025-01-14

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from datetime import datetime
import uuid

logger = logging.getLogger(__name__)


class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        # 存储活跃连接
        self.active_connections: Dict[str, WebSocket] = {}
        # 存储任务进度
        self.task_progress: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, client_id: str = None):
        """接受WebSocket连接"""
        await websocket.accept()
        if not client_id:
            client_id = str(uuid.uuid4())
        
        self.active_connections[client_id] = websocket
        logger.info(f"WebSocket连接建立: {client_id}")
        return client_id
    
    def disconnect(self, client_id: str):
        """断开WebSocket连接"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"WebSocket连接断开: {client_id}")
    
    async def send_personal_message(self, message: str, client_id: str):
        """发送个人消息"""
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_text(message)
            except WebSocketDisconnect:
                self.disconnect(client_id)
            except Exception as e:
                logger.error(f"发送WebSocket消息失败: {e}")
                self.disconnect(client_id)
    
    async def broadcast(self, message: str):
        """广播消息给所有连接"""
        disconnected_clients = []
        for client_id, connection in self.active_connections.items():
            try:
                await connection.send_text(message)
            except WebSocketDisconnect:
                disconnected_clients.append(client_id)
            except Exception as e:
                logger.error(f"广播WebSocket消息失败: {e}")
                disconnected_clients.append(client_id)
        
        # 清理断开的连接
        for client_id in disconnected_clients:
            self.disconnect(client_id)
    
    def update_task_progress(self, task_id: str, progress_data: Dict[str, Any]):
        """更新任务进度"""
        self.task_progress[task_id] = {
            **progress_data,
            'updated_at': datetime.now().isoformat()
        }
    
    def get_task_progress(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务进度"""
        return self.task_progress.get(task_id)
    
    def remove_task_progress(self, task_id: str):
        """移除任务进度"""
        if task_id in self.task_progress:
            del self.task_progress[task_id]
    
    async def send_progress_update(self, client_id: str, task_id: str, 
                                 progress_info: Dict[str, Any]):
        """发送进度更新"""
        try:
            message = {
                'type': 'progress_update',
                'task_id': task_id,
                'progress': progress_info.get('progress_percentage', 0),
                'success_rate': progress_info.get('success_rate', 0),
                'processed_count': progress_info.get('completed_tasks', 0),
                'total_count': progress_info.get('total_tasks', 0),
                'successful_count': progress_info.get('successful_tasks', 0),
                'failed_count': progress_info.get('failed_tasks', 0),
                'data_records_count': progress_info.get('data_records_count', 0),
                'is_retrying': progress_info.get('is_retrying', False),
                'stage': progress_info.get('stage', 'processing'),
                'remaining_failed_count': progress_info.get('remaining_failed_count', 0),
                'timestamp': datetime.now().isoformat()
            }
            
            await self.send_personal_message(json.dumps(message), client_id)
            logger.info(f"发送进度更新: {client_id} - {progress_info.get('progress_percentage', 0):.1f}% - 数据条数: {progress_info.get('data_records_count', 0)}")
        except Exception as e:
            logger.error(f"发送进度更新失败: {e}")


class ProgressTracker:
    """进度跟踪器"""
    
    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager
    
    async def update_progress(self, task_id: str, client_id: str, 
                            stage: str, progress: int, message: str, 
                            data: Optional[Dict[str, Any]] = None):
        """更新进度"""
        progress_data = {
            'task_id': task_id,
            'stage': stage,
            'progress': progress,
            'message': message,
            'data': data or {}
        }
        
        # 更新内存中的进度
        self.connection_manager.update_task_progress(task_id, progress_data)
        
        # 发送WebSocket消息
        message_json = json.dumps({
            'type': 'progress_update',
            'task_id': task_id,
            'stage': stage,
            'progress': progress,
            'message': message,
            'data': data or {},
            'timestamp': datetime.now().isoformat()
        })
        
        await self.connection_manager.send_personal_message(message_json, client_id)
        logger.info(f"进度更新: {task_id} - {stage} - {progress}% - {message}")
    
    async def complete_task(self, task_id: str, client_id: str, 
                          message: str, result_data: Optional[Dict[str, Any]] = None):
        """完成任务"""
        await self.update_progress(task_id, client_id, 'completed', 100, message, result_data)
        
        # 延迟后清理进度数据
        await asyncio.sleep(5)
        self.connection_manager.remove_task_progress(task_id)
    
    async def fail_task(self, task_id: str, client_id: str, error_message: str):
        """任务失败"""
        await self.update_progress(task_id, client_id, 'failed', 0, error_message)
        
        # 延迟后清理进度数据
        await asyncio.sleep(5)
        self.connection_manager.remove_task_progress(task_id)


# 全局实例
websocket_manager = ConnectionManager()
progress_tracker = ProgressTracker(websocket_manager)
