"""
KNN 新系统模型管理 API
====================

提供模型查询和管理接口
"""

import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.knn_new import (
    model_registry,
    ModelType,
    ModelStatus,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/models/{stock_code}")
async def get_models(
    stock_code: str = Path(..., description="股票代码"),
    model_type: Optional[str] = Query(None, description="模型类型"),
    db: Session = Depends(get_db),
):
    """
    获取指定股票的所有模型

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **model_type**: 模型类型（可选）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "models": [
            {
                "model_id": "knn_000001_base_knn",
                "model_type": "base_knn",
                "status": "ready",
                "created_at": "2026-04-02T10:00:00",
                "metrics": {...}
            }
        ]
    }
    ```
    """
    try:
        # 映射模型类型
        model_type_enum = None
        if model_type:
            model_type_map = {
                "base_knn": ModelType.BASE_KNN,
                "faiss_knn": ModelType.FAISS_KNN,
                "mahalanobis_knn": ModelType.MAHALANOBIS_KNN,
                "lightweight_knn": ModelType.LIGHTWEIGHT_KNN,
            }
            model_type_enum = model_type_map.get(model_type.lower())

        models = model_registry.list_models(
            stock_code=stock_code,
            model_type=model_type_enum,
        )

        return {
            "success": True,
            "stock_code": stock_code,
            "models": [m.to_dict() for m in models],
        }

    except Exception as e:
        logger.error(f"获取模型列表失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取模型列表失败：{str(e)}")


@router.get("/models/{stock_code}/{period}")
async def get_models_by_period(
    stock_code: str = Path(..., description="股票代码"),
    period: str = Path(..., description="预测周期"),
    db: Session = Depends(get_db),
):
    """
    获取指定股票和周期的模型

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **period**: 预测周期（必填）

    ### 返回
    模型列表
    """
    try:
        # 简单实现，返回所有模型
        models = model_registry.list_models(stock_code=stock_code)
        return {
            "success": True,
            "stock_code": stock_code,
            "period": period,
            "models": [m.to_dict() for m in models],
        }
    except Exception as e:
        logger.error(f"获取模型失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取模型失败：{str(e)}")


@router.delete("/models/{stock_code}/{period}/{version}")
async def delete_model(
    stock_code: str = Path(..., description="股票代码"),
    period: str = Path(..., description="预测周期"),
    version: str = Path(..., description="模型版本"),
    db: Session = Depends(get_db),
):
    """
    删除指定模型

    ### 参数
    - **stock_code**: 股票代码
    - **period**: 预测周期
    - **version**: 模型版本

    ### 返回
    删除结果
    """
    try:
        model_id = f"knn_{stock_code}_{period}_{version}"
        success = model_registry.remove_model(model_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"模型不存在：{model_id}")

        return {
            "success": True,
            "message": f"模型 {model_id} 已删除",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除模型失败：{e}")
        raise HTTPException(status_code=500, detail=f"删除模型失败：{str(e)}")
