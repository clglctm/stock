"""
短线技术选股API
================

提供短线技术选股的API接口：
- GET /list: 获取选股清单
- POST /reselect: 重新选股
- GET /progress: 查询选股进度

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-01-26
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.short_term_investing import (
    ShortTermInvestingListResponse,
    ReselectRequest,
    ReselectResponse,
    ProgressResponse
)
from app.services.short_term_investing_service import short_term_investing_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/list", response_model=ShortTermInvestingListResponse)
async def get_stock_list(
    technique: str = Query(..., description="短线技术名称（如：巨力飞天）"),
    date: Optional[str] = Query(None, description="选中的日期（YYYY-MM-DD格式），如果为None则返回最新日期"),
    db: Session = Depends(get_db)
):
    """
    获取选股清单
    
    Args:
        technique: 短线技术名称
        date: 选中的日期（可选）
        db: 数据库会话
        
    Returns:
        选股清单响应
    """
    try:
        logger.info(f"获取选股清单: technique={technique}, date={date}")
        
        result = await short_term_investing_service.get_stock_list(
            db=db,
            technique=technique,
            selected_date=date
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("message", "获取选股清单失败"))
        
        return ShortTermInvestingListResponse(
            success=True,
            data=result["data"],
            total=result["total"],
            selected_date=result.get("selected_date"),
            message=result.get("message", "获取选股清单成功")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取选股清单失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取选股清单失败: {str(e)}")


@router.post("/reselect", response_model=ReselectResponse)
async def reselect_stocks(
    request: ReselectRequest,
    db: Session = Depends(get_db)
):
    """
    重新选股（异步任务）
    
    Args:
        request: 重新选股请求
        db: 数据库会话
        
    Returns:
        包含任务ID的响应
    """
    try:
        logger.info(f"收到重新选股请求: technique={request.technique}")
        
        result = await short_term_investing_service.reselect_stocks(
            db=db,
            technique=request.technique
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("message", "启动选股任务失败"))
        
        return ReselectResponse(
            success=True,
            task_id=result["task_id"],
            message=result.get("message", "选股任务已启动")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启动选股任务失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"启动选股任务失败: {str(e)}")


@router.get("/progress", response_model=ProgressResponse)
async def get_progress(
    task_id: str = Query(..., description="任务ID")
):
    """
    查询选股进度
    
    Args:
        task_id: 任务ID
        
    Returns:
        进度信息响应
    """
    try:
        logger.info(f"查询选股进度: task_id={task_id}")
        
        result = await short_term_investing_service.get_progress(task_id)
        
        if not result["success"]:
            raise HTTPException(status_code=404, detail=result.get("message", "任务不存在"))
        
        return ProgressResponse(
            success=True,
            task_id=result["task_id"],
            status=result["status"],
            progress=result["progress"],
            current=result["current"],
            total=result["total"],
            found=result["found"],
            message=result.get("message")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询选股进度失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"查询选股进度失败: {str(e)}")
