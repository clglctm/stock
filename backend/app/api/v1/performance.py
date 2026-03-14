"""
性能监控API
===========

功能特性：
1. 性能指标查询
2. 内存使用监控
3. 并发控制配置
4. 性能优化建议

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from fastapi import APIRouter, HTTPException
from typing import Optional

from app.services.performance_optimizer import performance_optimizer
from app.schemas.stock import ApiResponse
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/memory", response_model=ApiResponse)
async def get_memory_usage():
    """获取内存使用情况"""
    try:
        memory_info = performance_optimizer.check_memory_usage()
        
        return build_api_response(
            data=memory_info,
            message="内存使用查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取内存使用失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/memory/optimize", response_model=ApiResponse)
async def optimize_memory():
    """优化内存使用"""
    try:
        collected = performance_optimizer.optimize_memory()
        
        # 获取优化后的内存使用
        memory_info = performance_optimizer.check_memory_usage()
        
        return build_api_response(
            data={
                'collected_objects': collected,
                'memory_info': memory_info
            },
            message="内存优化完成",
            success=True
        )
    except Exception as e:
        logger.error(f"内存优化失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary", response_model=ApiResponse)
async def get_performance_summary():
    """获取性能摘要"""
    try:
        summary = performance_optimizer.get_performance_summary()
        
        return build_api_response(
            data=summary,
            message="性能摘要查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取性能摘要失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/overview", response_model=ApiResponse)
async def get_performance_overview():
    """获取性能总览"""
    try:
        memory_info = performance_optimizer.check_memory_usage()
        performance_summary = performance_optimizer.get_performance_summary()
        
        overview = {
            'memory': memory_info,
            'performance': performance_summary,
            'config': {
                'max_concurrent_tasks': performance_optimizer.max_concurrent_tasks,
                'max_memory_percent': performance_optimizer.max_memory_percent,
                'gc_threshold': performance_optimizer.gc_threshold
            }
        }
        
        return build_api_response(
            data=overview,
            message="性能总览查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取性能总览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))