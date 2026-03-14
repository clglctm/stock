# WebSocket API端点
# 功能：提供WebSocket连接和进度查询接口
# 创建时间：2025-01-14

import json
import logging
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.responses import JSONResponse

from app.core.websocket_manager import websocket_manager, progress_tracker
from app.core.deps import get_db
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket连接端点"""
    try:
        # 建立连接
        await websocket_manager.connect(websocket, client_id)
        logger.info(f"WebSocket连接建立: {client_id}")
        
        # 保持连接活跃
        while True:
            try:
                # 接收客户端消息
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # 处理不同类型的消息
                if message.get('type') == 'ping':
                    await websocket_manager.send_personal_message(
                        json.dumps({'type': 'pong', 'timestamp': message.get('timestamp')}),
                        client_id
                    )
                elif message.get('type') == 'get_progress':
                    task_id = message.get('task_id')
                    if task_id:
                        progress = websocket_manager.get_task_progress(task_id)
                        await websocket_manager.send_personal_message(
                            json.dumps({
                                'type': 'progress_response',
                                'task_id': task_id,
                                'progress': progress
                            }),
                            client_id
                        )
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket客户端断开连接: {client_id}")
                break
            except json.JSONDecodeError:
                logger.warning(f"收到无效的JSON消息: {client_id}")
                continue
            except Exception as e:
                logger.error(f"WebSocket消息处理错误: {e}")
                break
                
    except Exception as e:
        logger.error(f"WebSocket连接错误: {e}")
    finally:
        websocket_manager.disconnect(client_id)


@router.get("/progress/{task_id}")
async def get_task_progress(task_id: str):
    """获取任务进度"""
    try:
        progress = websocket_manager.get_task_progress(task_id)
        if progress is None:
            raise HTTPException(status_code=404, detail="任务不存在或已完成")
        
        return JSONResponse(content={
            'success': True,
            'data': progress
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取任务进度失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取任务进度失败: {str(e)}")


@router.get("/connections")
async def get_active_connections():
    """获取活跃连接数"""
    try:
        return JSONResponse(content={
            'success': True,
            'data': {
                'active_connections': len(websocket_manager.active_connections),
                'active_tasks': len(websocket_manager.task_progress)
            }
        })
        
    except Exception as e:
        logger.error(f"获取连接信息失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取连接信息失败: {str(e)}")


@router.post("/broadcast")
async def broadcast_message(message: dict):
    """广播消息给所有连接"""
    try:
        message_json = json.dumps(message)
        await websocket_manager.broadcast(message_json)
        
        return JSONResponse(content={
            'success': True,
            'message': '消息广播成功'
        })
        
    except Exception as e:
        logger.error(f"广播消息失败: {e}")
        raise HTTPException(status_code=500, detail=f"广播消息失败: {str(e)}")
