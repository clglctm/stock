"""
神奇排序批量更新API路由
====================

专门用于神奇排序批量更新的API端点：
1. 启动批量更新
2. 查询更新进度
3. 获取错误详情
4. 取消更新任务
5. 获取任务状态

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import logging

from app.core.database import get_db
from app.services.magic_sort_batch_update_service import magic_sort_batch_update_service
from app.services.magic_sort_progress_tracker import magic_sort_progress_tracker
from app.services.magic_sort_error_handler import magic_sort_error_handler
from app.schemas.batch_update import BatchUpdateTaskStatus
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter()


class MagicSortBatchUpdateRequest(BaseModel):
    """神奇排序批量更新请求模型"""
    force_refresh: bool = False


class MagicSortBatchUpdateResponse(BaseModel):
    """神奇排序批量更新响应模型"""
    task_id: str
    message: str
    estimated_time: int
    total_stocks: int


class TaskStatusResponse(BaseModel):
    """任务状态响应模型"""
    task_id: str
    status: str
    progress_percentage: float
    current_stage: Optional[str] = None
    estimated_completion: Optional[str] = None


@router.post("/start", response_model=MagicSortBatchUpdateResponse)
async def start_magic_sort_batch_update(
    request: MagicSortBatchUpdateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> MagicSortBatchUpdateResponse:
    """
    启动神奇排序批量更新任务
    
    Args:
        request: 批量更新请求
        background_tasks: 后台任务
        db: 数据库会话
        
    Returns:
        MagicSortBatchUpdateResponse: 任务启动响应
    """
    try:
        logger.info(f"收到神奇排序批量更新请求: force_refresh={request.force_refresh}")
        
        # 启动批量更新任务
        result = await magic_sort_batch_update_service.start_magic_sort_batch_update(
            db, request.force_refresh
        )
        
        if not result['success']:
            raise HTTPException(
                status_code=400,
                detail=result.get('error', '启动批量更新失败')
            )
        
        logger.info(f"神奇排序批量更新任务启动成功: {result['task_id']}")
        
        return MagicSortBatchUpdateResponse(
            task_id=result['task_id'],
            message=result['message'],
            estimated_time=result['estimated_time'],
            total_stocks=result['total_stocks']
        )
        
    except Exception as e:
        logger.error(f"启动神奇排序批量更新失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"启动批量更新失败: {str(e)}"
        )


@router.get("/progress/{task_id}")
async def get_magic_sort_batch_update_progress(
    task_id: str
) -> Dict[str, Any]:
    """
    获取神奇排序批量更新进度
    
    Args:
        task_id: 任务ID
        
    Returns:
        Dict[str, Any]: 进度信息
    """
    try:
        logger.info(f"获取神奇排序批量更新进度: {task_id}")
        
        # 获取进度信息
        progress_data = magic_sort_progress_tracker.get_task_progress(task_id)
        
        if not progress_data:
            raise HTTPException(
                status_code=404,
                detail=f"任务 {task_id} 不存在"
            )
        
        return {
            "success": True,
            "data": progress_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取神奇排序批量更新进度失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取进度失败: {str(e)}"
        )


@router.get("/errors/{task_id}")
async def get_magic_sort_batch_update_errors(
    task_id: str
) -> Dict[str, Any]:
    """
    获取神奇排序批量更新错误详情
    
    Args:
        task_id: 任务ID
        
    Returns:
        Dict[str, Any]: 错误详情
    """
    try:
        logger.info(f"获取神奇排序批量更新错误详情: {task_id}")
        
        # 获取错误详情
        error_data = magic_sort_error_handler.get_task_errors(task_id)
        
        return {
            "success": True,
            "data": error_data
        }
        
    except Exception as e:
        logger.error(f"获取神奇排序批量更新错误详情失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取错误详情失败: {str(e)}"
        )


@router.post("/cancel/{task_id}")
async def cancel_magic_sort_batch_update(
    task_id: str,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    取消神奇排序批量更新任务
    
    Args:
        task_id: 任务ID
        db: 数据库会话
        
    Returns:
        Dict[str, Any]: 取消结果
    """
    try:
        logger.info(f"取消神奇排序批量更新任务: {task_id}")
        
        # 检查任务是否存在
        progress_data = magic_sort_progress_tracker.get_task_progress(task_id)
        if not progress_data:
            raise HTTPException(
                status_code=404,
                detail=f"任务 {task_id} 不存在"
            )
        
        # 检查任务状态
        if progress_data['status'] in ['completed', 'failed', 'cancelled']:
            raise HTTPException(
                status_code=400,
                detail=f"任务 {task_id} 已完成或已取消，无法取消"
            )
        
        # 标记任务为取消状态
        magic_sort_progress_tracker.fail_task(task_id, "用户取消")
        
        logger.info(f"神奇排序批量更新任务取消成功: {task_id}")
        
        return {
            "success": True,
            "message": f"任务 {task_id} 已取消"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"取消神奇排序批量更新任务失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"取消任务失败: {str(e)}"
        )


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_magic_sort_batch_update_status(
    task_id: str
) -> TaskStatusResponse:
    """
    获取神奇排序批量更新任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        TaskStatusResponse: 任务状态
    """
    try:
        logger.info(f"获取神奇排序批量更新任务状态: {task_id}")
        
        # 获取任务进度
        progress_data = magic_sort_progress_tracker.get_task_progress(task_id)
        
        if not progress_data:
            raise HTTPException(
                status_code=404,
                detail=f"任务 {task_id} 不存在"
            )
        
        # 估算完成时间（简单实现）
        estimated_completion = None
        if progress_data['status'] == 'running':
            # 基于当前进度估算剩余时间
            if progress_data['progress_percentage'] > 0:
                # 这里可以添加更复杂的时间估算逻辑
                estimated_completion = "预计5-10分钟完成"
        
        return TaskStatusResponse(
            task_id=task_id,
            status=progress_data['status'],
            progress_percentage=progress_data['progress_percentage'],
            current_stage=progress_data.get('active_stage'),
            estimated_completion=estimated_completion
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取神奇排序批量更新任务状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取任务状态失败: {str(e)}"
        )


@router.get("/history")
async def get_magic_sort_batch_update_history(
    limit: int = 10,
    offset: int = 0,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    获取神奇排序批量更新历史记录
    
    Args:
        limit: 限制数量
        offset: 偏移量
        db: 数据库会话
        
    Returns:
        Dict[str, Any]: 历史记录
    """
    try:
        logger.info(f"获取神奇排序批量更新历史记录: limit={limit}, offset={offset}")
        
        # 这里应该从数据库查询历史记录
        # 暂时返回空数据
        return {
            "success": True,
            "data": {
                "tasks": [],
                "total": 0
            }
        }
        
    except Exception as e:
        logger.error(f"获取神奇排序批量更新历史记录失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取历史记录失败: {str(e)}"
        )


@router.get("/statistics")
async def get_magic_sort_batch_update_statistics(
    task_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    获取神奇排序批量更新统计信息
    
    Args:
        task_id: 任务ID（可选）
        
    Returns:
        Dict[str, Any]: 统计信息
    """
    try:
        logger.info(f"获取神奇排序批量更新统计信息: task_id={task_id}")
        
        if task_id:
            # 获取特定任务的统计信息
            statistics = magic_sort_progress_tracker.get_task_statistics(task_id)
            return {
                "success": True,
                "data": statistics
            }
        else:
            # 获取总体统计信息
            return {
                "success": True,
                "data": {
                    "total_tasks": 0,
                    "successful_tasks": 0,
                    "failed_tasks": 0,
                    "average_execution_time": 0,
                    "total_stocks_processed": 0
                }
            }
        
    except Exception as e:
        logger.error(f"获取神奇排序批量更新统计信息失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取统计信息失败: {str(e)}"
        )


@router.delete("/cleanup")
async def cleanup_old_magic_sort_batch_update_data(
    max_age_hours: int = 72
) -> Dict[str, Any]:
    """
    清理旧的神奇排序批量更新数据
    
    Args:
        max_age_hours: 最大保留时间（小时）
        
    Returns:
        Dict[str, Any]: 清理结果
    """
    try:
        logger.info(f"清理神奇排序批量更新数据: max_age_hours={max_age_hours}")
        
        # 清理进度跟踪器数据
        magic_sort_progress_tracker.cleanup_old_tasks(max_age_hours)
        
        # 清理错误处理器数据
        magic_sort_error_handler.cleanup_old_errors(max_age_hours)
        
        logger.info("神奇排序批量更新数据清理完成")
        
        return {
            "success": True,
            "message": f"已清理超过 {max_age_hours} 小时的旧数据"
        }
        
    except Exception as e:
        logger.error(f"清理神奇排序批量更新数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"清理数据失败: {str(e)}"
        )
