"""
调度器管理API
=============

功能特性：
1. 查询调度器状态
2. 查询任务列表
3. 控制任务执行（暂停/恢复）
4. 手动触发任务

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.services.scheduler_manager import scheduler_manager
from app.tasks.progressive_data_update import run_progressive_update_sync
from app.schemas.stock import ApiResponse
from app.utils.helpers import build_api_response
from app.utils.delay_strategy import delay_strategy

logger = logging.getLogger(__name__)

router = APIRouter()


class JobControlRequest(BaseModel):
    """任务控制请求"""
    job_id: str
    action: str  # 'pause', 'resume', 'trigger'


@router.get("/status", response_model=ApiResponse)
async def get_scheduler_status():
    """获取调度器状态"""
    try:
        state = scheduler_manager.get_scheduler_state()
        return build_api_response(
            data=state,
            message="查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取调度器状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs", response_model=ApiResponse)
async def get_all_jobs():
    """获取所有任务列表"""
    try:
        jobs = scheduler_manager.get_all_jobs()
        return build_api_response(
            data={'jobs': jobs},
            message="查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}", response_model=ApiResponse)
async def get_job_detail(job_id: str):
    """获取任务详情"""
    try:
        state = scheduler_manager.get_job_state(job_id)
        if state is None:
            raise HTTPException(status_code=404, detail=f"任务不存在: {job_id}")
        
        return build_api_response(
            data=state,
            message="查询成功",
            success=True
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取任务详情失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/jobs/{job_id}/control", response_model=ApiResponse)
async def control_job(job_id: str, action: str):
    """
    控制任务执行
    
    Args:
        job_id: 任务ID
        action: 操作类型（pause/resume/trigger）
    """
    try:
        if action == 'pause':
            result = scheduler_manager.pause_job(job_id)
            message = "任务已暂停" if result else "暂停失败"
        elif action == 'resume':
            result = scheduler_manager.resume_job(job_id)
            message = "任务已恢复" if result else "恢复失败"
        elif action == 'trigger':
            # 手动触发任务
            if job_id == 'progressive_data_update':
                result_obj = run_progressive_update_sync()
                result = result_obj.get('success', False) if isinstance(result_obj, dict) else True
                message = "任务已触发" if result else "任务触发失败"
            else:
                raise HTTPException(status_code=400, detail=f"不支持手动触发的任务: {job_id}")
        else:
            raise HTTPException(status_code=400, detail=f"不支持的操作: {action}")
        
        return build_api_response(
            data={'result': result, 'job_id': job_id, 'action': action},
            message=message,
            success=result
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"控制任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/progressive-update/stats", response_model=ApiResponse)
async def get_progressive_update_stats():
    """获取渐进式更新的统计数据"""
    try:
        job_state = scheduler_manager.get_job_state('progressive_data_update')
        delay_stats = delay_strategy.get_stats()
        
        stats = {
            'job_status': job_state.get('status') if job_state else 'unknown',
            'last_execution': job_state.get('last_execution').isoformat() if job_state and job_state.get('last_execution') else None,
            'execution_count': job_state.get('execution_count', 0) if job_state else 0,
            'error_count': job_state.get('error_count', 0) if job_state else 0,
            'last_error': job_state.get('error') if job_state else None,
            'delay_strategy': delay_stats
        }
        
        return build_api_response(
            data=stats,
            message="查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
