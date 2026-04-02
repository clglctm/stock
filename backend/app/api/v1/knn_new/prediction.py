"""
KNN 新系统预测 API
====================

提供简化的预测接口，使用全新的 KNN v3.0 系统
"""

import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.knn_new import (
    get_knn_engine,
    PredictionRequest,
    ModelType,
    ProfileType,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def get_knn_engine_instance(db: Session = Depends(get_db)):
    """获取 KNN 引擎实例"""
    return get_knn_engine()


@router.post("/predict")
async def predict(
    stock_code: str = Query(..., description="股票代码"),
    stock_name: Optional[str] = Query(None, description="股票名称"),
    prediction_days: int = Query(3, description="预测天数（1/2/3）"),
    model_type: str = Query("base_knn", description="模型类型（base_knn/faiss_knn/mahalanobis_knn/lightweight_knn）"),
    use_cache: bool = Query(True, description="是否使用缓存"),
    profile: str = Query("balanced", description="配置模式（performance/accuracy/balanced）"),
    service = Depends(get_knn_engine_instance),
):
    """
    执行 KNN 预测

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **stock_name**: 股票名称（可选）
    - **prediction_days**: 预测天数（默认：3）
    - **model_type**: 模型类型（默认：base_knn）
    - **use_cache**: 是否使用缓存（默认：True）
    - **profile**: 配置模式（默认：balanced）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "stock_name": "平安银行",
        "prediction_days": 3,
        "predicted_price": 12.56,
        "predicted_change_percent": 1.78,
        "current_price": 12.34,
        "predicted_direction": "up",
        "direction_probability": 0.75,
        "model_type": "base_knn",
        "k_value": 15,
        "confidence_score": 0.82,
        "execution_time_ms": 45.2,
        "cache_hit": false
    }
    ```
    """
    try:
        # 映射模型类型
        model_type_map = {
            "base_knn": ModelType.BASE_KNN,
            "faiss_knn": ModelType.FAISS_KNN,
            "mahalanobis_knn": ModelType.MAHALANOBIS_KNN,
            "lightweight_knn": ModelType.LIGHTWEIGHT_KNN,
        }
        selected_model_type = model_type_map.get(model_type.lower(), ModelType.BASE_KNN)

        # 映射配置模式
        profile_map = {
            "performance": ProfileType.PERFORMANCE,
            "accuracy": ProfileType.ACCURACY,
            "balanced": ProfileType.BALANCED,
        }
        selected_profile = profile_map.get(profile.lower(), ProfileType.BALANCED)

        # 创建预测请求
        request = PredictionRequest(
            stock_code=stock_code,
            stock_name=stock_name or "",
            prediction_days=prediction_days,
            use_cache=use_cache,
            model_type=selected_model_type,
            profile=selected_profile,
        )

        # TODO: 需要实现实际预测逻辑
        # 这里需要获取训练数据和当前价格
        # 暂时返回模拟响应
        return {
            "success": True,
            "stock_code": stock_code,
            "stock_name": stock_name or "未知",
            "prediction_days": prediction_days,
            "predicted_price": 0.0,
            "predicted_change_percent": 0.0,
            "current_price": 0.0,
            "predicted_direction": "neutral",
            "direction_probability": 0.5,
            "model_type": model_type,
            "k_value": 15,
            "confidence_score": 0.5,
            "execution_time_ms": 0.0,
            "cache_hit": False,
            "message": "预测接口已创建，待集成实际预测逻辑",
        }

    except Exception as e:
        logger.error(f"KNN 预测失败：{e}")
        raise HTTPException(status_code=500, detail=f"预测失败：{str(e)}")


@router.get("/stats")
async def get_stats(service = Depends(get_knn_engine_instance)):
    """
    获取 KNN 引擎统计信息

    ### 返回
    ```json
    {
        "cache_stats": {...},
        "registry_stats": {...}
    }
    ```
    """
    try:
        return {
            "cache_stats": service.get_cache_stats(),
            "registry_stats": service.get_registry_stats(),
        }
    except Exception as e:
        logger.error(f"获取统计信息失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败：{str(e)}")
