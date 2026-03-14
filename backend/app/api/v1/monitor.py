"""
监控API
=======

功能特性：
1. 执行统计查询
2. 任务性能分析
3. 告警信息查询
4. 数据库统计
5. 错误汇总

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.services.monitor_service import monitor_service
from app.schemas.stock import ApiResponse
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/stats", response_model=ApiResponse)
async def get_execution_stats(hours: int = Query(24, description="时间范围（小时）")):
    """获取执行统计"""
    try:
        stats = monitor_service.get_execution_stats(hours=hours)
        
        return build_api_response(
            data=stats,
            message="执行统计查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取执行统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/task/{task_name}", response_model=ApiResponse)
async def get_task_performance(
    task_name: str,
    hours: int = Query(24, description="时间范围（小时）")
):
    """获取任务性能分析"""
    try:
        performance = monitor_service.get_task_performance(task_name=task_name, hours=hours)
        
        return build_api_response(
            data=performance,
            message=f"任务 {task_name} 性能查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取任务性能失败 {task_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts", response_model=ApiResponse)
async def get_alerts():
    """获取告警信息"""
    try:
        alerts = monitor_service.check_alerts()
        
        return build_api_response(
            data={'alerts': alerts},
            message="告警查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取告警失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/errors", response_model=ApiResponse)
async def get_error_summary(hours: int = Query(24, description="时间范围（小时）")):
    """获取错误摘要"""
    try:
        errors = monitor_service.get_error_summary(hours=hours)
        
        return build_api_response(
            data={'errors': errors},
            message="错误摘要查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取错误摘要失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/recent", response_model=ApiResponse)
async def get_recent_executions(limit: int = Query(20, description="返回记录数")):
    """获取最近的执行记录"""
    try:
        executions = monitor_service.get_recent_executions(limit=limit)
        
        return build_api_response(
            data={'executions': executions},
            message="最近执行记录查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取最近执行记录失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/database", response_model=ApiResponse)
async def get_database_stats():
    """获取数据库统计信息"""
    try:
        stats = await monitor_service.get_database_stats()
        
        return build_api_response(
            data=stats,
            message="数据库统计查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取数据库统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/overview", response_model=ApiResponse)
async def get_monitoring_overview():
    """获取监控总览"""
    try:
        # 获取各项统计数据
        execution_stats = monitor_service.get_execution_stats(hours=24)
        alerts = monitor_service.check_alerts()
        error_summary = monitor_service.get_error_summary(hours=24)
        database_stats = await monitor_service.get_database_stats()
        
        # 获取任务性能
        task_performance = monitor_service.get_task_performance(
            task_name='progressive_data_update',
            hours=24
        )
        
        overview = {
            'execution_stats': execution_stats,
            'task_performance': task_performance,
            'alerts': alerts,
            'error_summary': error_summary[:5],  # 只返回前5个错误
            'database_stats': database_stats,
            'timestamp': task_performance.get('timestamp') if isinstance(task_performance, dict) else None
        }
        
        return build_api_response(
            data=overview,
            message="监控总览查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取监控总览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
