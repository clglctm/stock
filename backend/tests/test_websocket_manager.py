# WebSocket管理器测试用例
# 功能：测试WebSocket连接管理和进度跟踪功能
# 创建时间：2025-01-14

import pytest
import asyncio
import json
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from app.core.websocket_manager import ConnectionManager, ProgressTracker


class TestConnectionManager:
    """连接管理器测试类"""
    
    @pytest.fixture
    def manager(self):
        """创建连接管理器实例"""
        return ConnectionManager()
    
    @pytest.fixture
    def mock_websocket(self):
        """模拟WebSocket连接"""
        websocket = Mock()
        websocket.accept = AsyncMock()
        websocket.send_text = AsyncMock()
        return websocket
    
    @pytest.mark.asyncio
    async def test_connect_success(self, manager, mock_websocket):
        """测试成功建立连接"""
        client_id = await manager.connect(mock_websocket)
        
        assert client_id is not None
        assert client_id in manager.active_connections
        assert manager.active_connections[client_id] == mock_websocket
        mock_websocket.accept.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_connect_with_custom_id(self, manager, mock_websocket):
        """测试使用自定义客户端ID建立连接"""
        custom_id = "custom_client_123"
        client_id = await manager.connect(mock_websocket, custom_id)
        
        assert client_id == custom_id
        assert custom_id in manager.active_connections
    
    def test_disconnect(self, manager, mock_websocket):
        """测试断开连接"""
        client_id = "test_client"
        manager.active_connections[client_id] = mock_websocket
        
        manager.disconnect(client_id)
        
        assert client_id not in manager.active_connections
    
    @pytest.mark.asyncio
    async def test_send_personal_message_success(self, manager, mock_websocket):
        """测试发送个人消息成功"""
        client_id = "test_client"
        manager.active_connections[client_id] = mock_websocket
        message = "test message"
        
        await manager.send_personal_message(message, client_id)
        
        mock_websocket.send_text.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_send_personal_message_disconnected(self, manager):
        """测试向已断开连接发送消息"""
        client_id = "disconnected_client"
        message = "test message"
        
        # 不应该抛出异常
        await manager.send_personal_message(message, client_id)
    
    @pytest.mark.asyncio
    async def test_send_personal_message_websocket_error(self, manager):
        """测试WebSocket发送错误处理"""
        client_id = "error_client"
        mock_websocket = Mock()
        mock_websocket.send_text = AsyncMock(side_effect=Exception("Send error"))
        manager.active_connections[client_id] = mock_websocket
        
        # 不应该抛出异常，应该自动断开连接
        await manager.send_personal_message("test", client_id)
        
        assert client_id not in manager.active_connections
    
    @pytest.mark.asyncio
    async def test_broadcast_success(self, manager):
        """测试广播消息成功"""
        # 创建多个模拟连接
        websocket1 = Mock()
        websocket1.send_text = AsyncMock()
        websocket2 = Mock()
        websocket2.send_text = AsyncMock()
        
        manager.active_connections["client1"] = websocket1
        manager.active_connections["client2"] = websocket2
        
        message = "broadcast message"
        await manager.broadcast(message)
        
        websocket1.send_text.assert_called_once_with(message)
        websocket2.send_text.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_broadcast_with_errors(self, manager):
        """测试广播消息时处理错误"""
        # 创建正常连接和错误连接
        websocket1 = Mock()
        websocket1.send_text = AsyncMock()
        websocket2 = Mock()
        websocket2.send_text = AsyncMock(side_effect=Exception("Send error"))
        
        manager.active_connections["client1"] = websocket1
        manager.active_connections["client2"] = websocket2
        
        message = "broadcast message"
        await manager.broadcast(message)
        
        # 正常连接应该收到消息
        websocket1.send_text.assert_called_once_with(message)
        # 错误连接应该被移除
        assert "client2" not in manager.active_connections
        assert "client1" in manager.active_connections
    
    def test_update_task_progress(self, manager):
        """测试更新任务进度"""
        task_id = "test_task"
        progress_data = {
            'stage': 'processing',
            'progress': 50,
            'message': '处理中...'
        }
        
        manager.update_task_progress(task_id, progress_data)
        
        stored_progress = manager.get_task_progress(task_id)
        assert stored_progress is not None
        assert stored_progress['stage'] == 'processing'
        assert stored_progress['progress'] == 50
        assert stored_progress['message'] == '处理中...'
        assert 'updated_at' in stored_progress
    
    def test_get_task_progress_not_found(self, manager):
        """测试获取不存在的任务进度"""
        progress = manager.get_task_progress("nonexistent_task")
        assert progress is None
    
    def test_remove_task_progress(self, manager):
        """测试移除任务进度"""
        task_id = "test_task"
        progress_data = {'stage': 'completed'}
        
        manager.update_task_progress(task_id, progress_data)
        assert manager.get_task_progress(task_id) is not None
        
        manager.remove_task_progress(task_id)
        assert manager.get_task_progress(task_id) is None


class TestProgressTracker:
    """进度跟踪器测试类"""
    
    @pytest.fixture
    def tracker(self):
        """创建进度跟踪器实例"""
        manager = ConnectionManager()
        return ProgressTracker(manager)
    
    @pytest.fixture
    def mock_connection_manager(self):
        """模拟连接管理器"""
        manager = Mock()
        manager.update_task_progress = Mock()
        manager.send_personal_message = AsyncMock()
        return manager
    
    @pytest.mark.asyncio
    async def test_update_progress_success(self, mock_connection_manager):
        """测试更新进度成功"""
        tracker = ProgressTracker(mock_connection_manager)
        task_id = "test_task"
        client_id = "test_client"
        
        await tracker.update_progress(
            task_id=task_id,
            client_id=client_id,
            stage="processing",
            progress=50,
            message="处理中...",
            data={"count": 100}
        )
        
        # 验证连接管理器方法被调用
        mock_connection_manager.update_task_progress.assert_called_once()
        mock_connection_manager.send_personal_message.assert_called_once()
        
        # 验证发送的消息格式
        call_args = mock_connection_manager.send_personal_message.call_args
        message = call_args[0][0]
        message_data = json.loads(message)
        
        assert message_data['type'] == 'progress_update'
        assert message_data['task_id'] == task_id
        assert message_data['stage'] == 'processing'
        assert message_data['progress'] == 50
        assert message_data['message'] == '处理中...'
        assert message_data['data']['count'] == 100
    
    @pytest.mark.asyncio
    async def test_complete_task(self, mock_connection_manager):
        """测试完成任务"""
        tracker = ProgressTracker(mock_connection_manager)
        task_id = "test_task"
        client_id = "test_client"
        
        await tracker.complete_task(
            task_id=task_id,
            client_id=client_id,
            message="任务完成",
            result_data={"total": 200}
        )
        
        # 验证发送完成消息
        mock_connection_manager.send_personal_message.assert_called_once()
        call_args = mock_connection_manager.send_personal_message.call_args
        message = call_args[0][0]
        message_data = json.loads(message)
        
        assert message_data['type'] == 'progress_update'
        assert message_data['stage'] == 'completed'
        assert message_data['progress'] == 100
        assert message_data['message'] == '任务完成'
        assert message_data['data']['total'] == 200
    
    @pytest.mark.asyncio
    async def test_fail_task(self, mock_connection_manager):
        """测试任务失败"""
        tracker = ProgressTracker(mock_connection_manager)
        task_id = "test_task"
        client_id = "test_client"
        error_message = "处理失败"
        
        await tracker.fail_task(
            task_id=task_id,
            client_id=client_id,
            error_message=error_message
        )
        
        # 验证发送失败消息
        mock_connection_manager.send_personal_message.assert_called_once()
        call_args = mock_connection_manager.send_personal_message.call_args
        message = call_args[0][0]
        message_data = json.loads(message)
        
        assert message_data['type'] == 'progress_update'
        assert message_data['stage'] == 'failed'
        assert message_data['progress'] == 0
        assert message_data['message'] == error_message


if __name__ == '__main__':
    pytest.main([__file__])
