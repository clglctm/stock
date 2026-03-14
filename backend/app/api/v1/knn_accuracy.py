"""
KNN预测准确率API
=================

提供KNN预测准确率相关的API端点

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Optional

from app.core.database import get_db
from app.services.knn_accuracy_service import knn_accuracy_service
from app.models.knn_prediction import KNNPrediction

router = APIRouter(prefix="/knn-accuracy", tags=["KNN准确率"])


@router.get("/current")
async def get_current_accuracy(db: Session = Depends(get_db)) -> Dict:
    """
    获取当前KNN预测准确率

    Returns:
        准确率数据字典
    """
    try:
        accuracy = await knn_accuracy_service.get_current_accuracy(db)
        return accuracy
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取准确率失败: {str(e)}")


@router.get("/trend")
async def get_accuracy_trend(
    time_range: str = Query('30d', description="时间范围 (7d, 30d, 90d)"),
    metric: str = Query('direction', description="指标类型 (direction, price)"),
    db: Session = Depends(get_db)
) -> List[Dict]:
    """
    获取准确率趋势数据

    Args:
        time_range: 时间范围
        metric: 指标类型

    Returns:
        趋势数据列表
    """
    try:
        if time_range not in ['7d', '30d', '90d']:
            raise HTTPException(
                status_code=400,
                detail="time_range必须是7d、30d或90d"
            )
        if metric not in ['direction', 'price']:
            raise HTTPException(
                status_code=400,
                detail="metric必须是direction或price"
            )

        trend = await knn_accuracy_service.get_accuracy_trend(time_range, metric, db)
        return trend
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取趋势数据失败: {str(e)}")


@router.get("/suggestions")
async def get_parameter_suggestions(db: Session = Depends(get_db)) -> List[Dict]:
    """
    获取参数优化建议

    Returns:
        参数建议列表
    """
    try:
        suggestions = await knn_accuracy_service.get_parameter_suggestions(db)
        return suggestions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取参数建议失败: {str(e)}")


@router.post("/recalculate")
async def recalculate_accuracy(db: Session = Depends(get_db)) -> Dict:
    """
    重新计算历史预测准确率

    Returns:
        计算结果
    """
    try:
        result = await knn_accuracy_service.recalculate_accuracy(db)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重新计算失败: {str(e)}")


@router.post("/apply-suggestion")
async def apply_parameter_suggestion(
    suggestion: Dict,
    db: Session = Depends(get_db)
) -> Dict:
    """
    应用参数建议

    Args:
        suggestion: 参数建议

    Returns:
        应用结果
    """
    try:
        success = await knn_accuracy_service.apply_parameter_suggestion(suggestion, db)
        return {"success": success}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"应用建议失败: {str(e)}")
