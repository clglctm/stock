"""
KNN 新系统训练 API
====================

提供模型训练接口
"""

import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.knn_new import (
    model_registry,
    ModelType,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/train")
async def train(
    stock_code: str = Query(..., description="股票代码"),
    model_type: str = Query("base_knn", description="模型类型"),
    db: Session = Depends(get_db),
):
    """
    训练 KNN 模型

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **model_type**: 模型类型（默认：base_knn）

    ### 返回
    ```json
    {
        "success": true,
        "model_id": "knn_000001_base_knn",
        "stock_code": "000001",
        "model_type": "base_knn",
        "training_time_ms": 1234.5,
        "message": "模型训练完成"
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

        # 创建模型 ID
        model_id = f"knn_{stock_code}_{selected_model_type.value}"

        # TODO: 实现实际训练逻辑
        # 需要获取训练数据并调用模型训练

        return {
            "success": True,
            "model_id": model_id,
            "stock_code": stock_code,
            "model_type": selected_model_type.value,
            "training_time_ms": 0.0,
            "message": "训练接口已创建，待集成实际训练逻辑",
        }

    except Exception as e:
        logger.error(f"KNN 训练失败：{e}")
        raise HTTPException(status_code=500, detail=f"训练失败：{str(e)}")


@router.delete("/models/{model_id}")
async def delete_model(
    model_id: str,
    db: Session = Depends(get_db),
):
    """
    删除 KNN 模型

    ### 参数
    - **model_id**: 模型 ID

    ### 返回
    ```json
    {
        "success": true,
        "message": "模型已删除"
    }
    ```
    """
    try:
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
