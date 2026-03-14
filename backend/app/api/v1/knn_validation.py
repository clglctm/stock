"""
KNN预测验证API
================

提供KNN预测验证相关的API端点

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-19
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict

from app.core.database import get_db
from app.services.knn_validation_service import knn_validation_service

router = APIRouter(prefix="/knn-validation", tags=["KNN验证"])


@router.post("/process")
async def process_validations(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict:
    """
    处理所有待验证的预测任务

    Returns:
        处理结果
    """
    try:
        # 在后台执行验证任务，避免阻塞响应
        background_tasks.add_task(
            knn_validation_service.process_pending_validations,
            db
        )

        return {
            'status': 'started',
            'message': '验证任务已在后台开始处理'
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动验证任务失败: {str(e)}")


@router.post("/validate/{prediction_id}")
async def validate_prediction(
    prediction_id: str,
    db: Session = Depends(get_db)
) -> Dict:
    """
    验证单个预测

    Args:
        prediction_id: 预测ID

    Returns:
        验证结果
    """
    try:
        result = await knn_validation_service.validate_single_prediction(
            prediction_id, db
        )

        if not result.get('success'):
            raise HTTPException(
                status_code=400,
                detail=result.get('message', '验证失败')
            )

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"验证失败: {str(e)}")


@router.get("/stats")
async def get_validation_stats(db: Session = Depends(get_db)) -> Dict:
    """
    获取验证统计信息

    Returns:
        统计信息
    """
    try:
        stats = await knn_validation_service.get_validation_stats(db)
        return stats

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")
