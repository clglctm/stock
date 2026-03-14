"""
KNN回测API
============

提供KNN回测相关的API端点

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Dict

from app.core.database import get_db
from app.services.knn_backtest_service import knn_backtest_service
from pydantic import BaseModel

router = APIRouter(prefix="/knn-backtest", tags=["KNN回测"])


class BacktestRequest(BaseModel):
    """回测请求模型"""
    stock_code: str
    distance_metric: str = 'mahalanobis'
    k_value_min: int = 3
    k_value_max: int = 15
    use_advanced_features: bool = True
    prediction_days: int = 3


class BatchBacktestRequest(BaseModel):
    """批量回测请求模型"""
    stock_codes: List[str]


@router.post("/run")
async def run_backtest(
    request: BacktestRequest,
    db: Session = Depends(get_db)
) -> Dict:
    """
    运行单个股票回测

    Returns:
        回测结果
    """
    try:
        result = await knn_backtest_service.run_backtest(
            stock_code=request.stock_code,
            stock_name='',  # 将在服务中查询
            distance_metric=request.distance_metric,
            k_value_range=(request.k_value_min, request.k_value_max),
            use_advanced_features=request.use_advanced_features,
            prediction_days=request.prediction_days,
            db=db
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"回测失败: {str(e)}")


@router.post("/batch-run")
async def run_batch_backtest(
    request: BatchBacktestRequest,
    db: Session = Depends(get_db)
) -> Dict:
    """
    批量回测多个股票

    Returns:
        批量回测结果
    """
    try:
        if len(request.stock_codes) > 50:
            raise HTTPException(
                status_code=400,
                detail="一次最多回测50只股票"
            )

        result = await knn_backtest_service.run_batch_backtest(
            stock_list=request.stock_codes,
            db=db
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量回测失败: {str(e)}")


@router.get("/history")
async def get_backtest_history(
    stock_code: Optional[str] = Query(None, description="股票代码"),
    limit: int = Query(10, description="返回记录数限制"),
    db: Session = Depends(get_db)
) -> List[Dict]:
    """
    获取回测历史

    Returns:
        回测历史列表
    """
    try:
        history = await knn_backtest_service.get_backtest_history(
            stock_code=stock_code,
            limit=limit,
            db=db
        )
        return history
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史失败: {str(e)}")


@router.post("/optimize")
async def optimize_parameters(
    stock_code: str = Query(..., description="股票代码"),
    current_accuracy: float = Query(..., description="当前准确率"),
    db: Session = Depends(get_db)
) -> Dict:
    """
    基于当前准确率优化参数

    Returns:
        优化建议
    """
    try:
        result = await knn_backtest_service.optimize_parameters(
            stock_code=stock_code,
            current_accuracy=current_accuracy,
            db=db
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"参数优化失败: {str(e)}")
