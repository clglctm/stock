"""
用户反馈API接口
==============

提供用户反馈和通知的API接口
包括获取反馈消息、标记已读、反馈统计等功能

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import logging
import time
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_db
from app.core.exceptions import DataSourceError, create_http_exception
from app.services.user_feedback import user_feedback_service, magic_sort_feedback_service, FeedbackType, FeedbackPriority
from app.services.error_handler import magic_sort_error_handler
from app.schemas.stock import ApiResponse, MetaInfo
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/messages", response_model=ApiResponse)
async def get_feedback_messages(
    user_id: Optional[str] = Query(None, description="用户ID"),
    session_id: Optional[str] = Query(None, description="会话ID"),
    feedback_type: Optional[str] = Query(None, description="反馈类型过滤"),
    limit: int = Query(20, ge=1, le=100, description="返回数量限制"),
    deps: Session = Depends(get_current_db)
):
    """
    获取用户反馈消息
    
    返回用户的反馈消息列表，支持按类型过滤
    """
    start_time = time.time()
    
    try:
        # 获取活跃反馈消息
        active_messages = user_feedback_service.get_active_feedback(
            user_id=user_id,
            session_id=session_id
        )
        
        # 按类型过滤
        if feedback_type:
            try:
                feedback_type_enum = FeedbackType(feedback_type)
                active_messages = [
                    msg for msg in active_messages 
                    if msg.feedback_type == feedback_type_enum
                ]
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"无效的反馈类型: {feedback_type}"
                )
        
        # 限制返回数量
        active_messages = active_messages[:limit]
        
        # 转换为字典格式
        messages_data = []
        for msg in active_messages:
            message_dict = {
                'message_id': msg.message_id,
                'feedback_type': msg.feedback_type.value,
                'priority': msg.priority.value,
                'title': msg.title,
                'content': msg.content,
                'details': msg.details,
                'timestamp': msg.timestamp.isoformat(),
                'expires_at': msg.expires_at.isoformat() if msg.expires_at else None,
                'user_id': msg.user_id,
                'session_id': msg.session_id
            }
            messages_data.append(message_dict)
        
        # 构建响应数据
        response_data = {
            'messages': messages_data,
            'total_count': len(messages_data),
            'filters': {
                'user_id': user_id,
                'session_id': session_id,
                'feedback_type': feedback_type,
                'limit': limit
            }
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="user_feedback_service"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"获取到 {len(messages_data)} 条反馈消息"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取反馈消息失败: {e}")
        raise create_http_exception(
            DataSourceError("get_feedback_messages", str(e))
        )


@router.post("/mark-read", response_model=ApiResponse)
async def mark_feedback_read(
    message_id: str = Query(..., description="消息ID"),
    deps: Session = Depends(get_current_db)
):
    """
    标记反馈消息为已读
    
    将指定的反馈消息标记为已读状态
    """
    start_time = time.time()
    
    try:
        # 标记消息为已读
        success = user_feedback_service.mark_feedback_read(message_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到消息ID: {message_id}"
            )
        
        # 构建响应数据
        response_data = {
            'message_id': message_id,
            'marked_read': True,
            'timestamp': time.time()
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="user_feedback_service"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"消息 {message_id} 已标记为已读"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"标记反馈消息已读失败: {e}")
        raise create_http_exception(
            DataSourceError("mark_feedback_read", str(e))
        )


@router.get("/stats", response_model=ApiResponse)
async def get_feedback_statistics(
    deps: Session = Depends(get_current_db)
):
    """
    获取反馈统计信息
    
    返回反馈系统的统计信息
    """
    start_time = time.time()
    
    try:
        # 获取反馈统计信息
        feedback_stats = user_feedback_service.get_feedback_stats()
        
        # 获取错误统计信息
        error_stats = magic_sort_error_handler.get_error_stats()
        
        # 合并统计信息
        combined_stats = {
            'feedback_stats': feedback_stats,
            'error_stats': error_stats,
            'summary': {
                'total_feedback_messages': feedback_stats['total_history_count'],
                'active_feedback_messages': feedback_stats['active_feedback_count'],
                'total_errors': error_stats['total_errors'],
                'recent_errors': len(error_stats['recent_errors'])
            }
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="user_feedback_service"
        )
        
        return build_api_response(
            data=combined_stats,
            meta=meta.__dict__,
            message="反馈统计信息获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取反馈统计信息失败: {e}")
        raise create_http_exception(
            DataSourceError("get_feedback_statistics", str(e))
        )


@router.get("/recent-errors", response_model=ApiResponse)
async def get_recent_errors(
    limit: int = Query(20, ge=1, le=100, description="返回数量限制"),
    deps: Session = Depends(get_current_db)
):
    """
    获取最近的错误信息
    
    返回最近的错误记录，用于问题诊断
    """
    start_time = time.time()
    
    try:
        # 获取最近的错误
        recent_errors = magic_sort_error_handler.get_recent_errors(limit)
        
        # 构建响应数据
        response_data = {
            'recent_errors': recent_errors,
            'total_count': len(recent_errors),
            'limit': limit
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="error_handler"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"获取到 {len(recent_errors)} 条最近错误记录"
        )
        
    except Exception as e:
        logger.error(f"获取最近错误信息失败: {e}")
        raise create_http_exception(
            DataSourceError("get_recent_errors", str(e))
        )


@router.post("/cleanup", response_model=ApiResponse)
async def cleanup_expired_feedback(
    deps: Session = Depends(get_current_db)
):
    """
    清理过期的反馈消息
    
    清理系统中过期的反馈消息
    """
    start_time = time.time()
    
    try:
        # 清理过期反馈
        cleaned_count = user_feedback_service.cleanup_expired_feedback()
        
        # 构建响应数据
        response_data = {
            'cleaned_count': cleaned_count,
            'cleanup_time': time.time(),
            'success': True
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="user_feedback_service"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"清理了 {cleaned_count} 条过期反馈消息"
        )
        
    except Exception as e:
        logger.error(f"清理过期反馈失败: {e}")
        raise create_http_exception(
            DataSourceError("cleanup_expired_feedback", str(e))
        )


@router.post("/create", response_model=ApiResponse)
async def create_feedback_message(
    feedback_type: str = Query(..., description="反馈类型"),
    priority: str = Query("normal", description="优先级"),
    title: str = Query(..., description="标题"),
    content: str = Query(..., description="内容"),
    user_id: Optional[str] = Query(None, description="用户ID"),
    session_id: Optional[str] = Query(None, description="会话ID"),
    expires_in_hours: int = Query(24, ge=1, le=168, description="过期时间（小时）"),
    deps: Session = Depends(get_current_db)
):
    """
    创建反馈消息
    
    手动创建反馈消息（主要用于测试和管理）
    """
    start_time = time.time()
    
    try:
        # 验证反馈类型
        try:
            feedback_type_enum = FeedbackType(feedback_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"无效的反馈类型: {feedback_type}"
            )
        
        # 验证优先级
        try:
            priority_enum = FeedbackPriority(priority)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"无效的优先级: {priority}"
            )
        
        # 创建反馈消息
        feedback_message = user_feedback_service.create_feedback(
            feedback_type=feedback_type_enum,
            priority=priority_enum,
            title=title,
            content=content,
            expires_in_hours=expires_in_hours,
            user_id=user_id,
            session_id=session_id
        )
        
        # 构建响应数据
        response_data = {
            'message_id': feedback_message.message_id,
            'feedback_type': feedback_message.feedback_type.value,
            'priority': feedback_message.priority.value,
            'title': feedback_message.title,
            'content': feedback_message.content,
            'timestamp': feedback_message.timestamp.isoformat(),
            'expires_at': feedback_message.expires_at.isoformat(),
            'user_id': feedback_message.user_id,
            'session_id': feedback_message.session_id
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="user_feedback_service"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"反馈消息创建成功: {feedback_message.message_id}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建反馈消息失败: {e}")
        raise create_http_exception(
            DataSourceError("create_feedback_message", str(e))
        )
