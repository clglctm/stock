"""
LSTM 专家系统模型管理 API
=======================

提供模型列表、删除等管理功能
"""

import logging
import os
import json
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{stock_code}/{period}")
async def list_models(
    stock_code: str,
    period: str,
    db: Session = Depends(get_db),
):
    """
    获取指定股票的所有模型版本

    ### 路径参数
    - **stock_code**: 股票代码
    - **period**: 数据周期 (daily/weekly/monthly)

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "period": "daily",
        "models": [
            {
                "version": "v20260402_143022",
                "created_at": "2026-04-02T14:30:22",
                "status": "completed",
                "rmse": 0.0234,
                "mae": 0.0187,
                "direction_accuracy": 0.62
            }
        ],
        "total_models": 1
    }
    ```
    """
    try:
        model_dir = Path(f"backend/backend/models/lstm_new/{stock_code}")
        models = []

        if model_dir.exists():
            for model_file in model_dir.glob("model_*.pt"):
                version = model_file.stem.replace("model_", "")
                # 尝试读取元数据
                meta_file = model_file.with_suffix(".json")
                meta = {}
                if meta_file.exists():
                    with open(meta_file, "r", encoding="utf-8") as f:
                        meta = json.load(f)

                models.append({
                    "version": version,
                    "created_at": meta.get("created_at", model_file.stat().st_mtime),
                    "status": "completed",
                    "rmse": float(meta.get("rmse", 0)) if meta.get("rmse") else None,
                    "mae": float(meta.get("mae", 0)) if meta.get("mae") else None,
                    "direction_accuracy": float(meta.get("direction_accuracy", 0)) if meta.get("direction_accuracy") else None,
                })

        # 按创建时间排序
        models.sort(key=lambda x: x["created_at"], reverse=True)

        return {
            "success": True,
            "stock_code": stock_code,
            "period": period,
            "models": models,
            "total_models": len(models),
        }

    except Exception as e:
        logger.exception(f"获取模型列表失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取模型列表失败：{e}")


@router.delete("/{stock_code}/{period}/{version}")
async def delete_model(
    stock_code: str,
    period: str,
    version: str,
    db: Session = Depends(get_db),
):
    """
    删除指定模型版本

    ### 路径参数
    - **stock_code**: 股票代码
    - **period**: 数据周期
    - **version**: 模型版本

    ### 返回
    ```json
    {
        "success": true,
        "message": "模型已删除"
    }
    ```
    """
    try:
        model_dir = Path(f"backend/backend/models/lstm_new/{stock_code}")
        model_file = model_dir / f"model_{version}.pt"
        meta_file = model_file.with_suffix(".json")

        if not model_file.exists():
            raise HTTPException(status_code=404, detail=f"模型不存在：{version}")

        # 删除模型文件
        model_file.unlink()
        logger.info(f"删除模型文件：{model_file}")

        # 删除元数据文件（如果存在）
        if meta_file.exists():
            meta_file.unlink()
            logger.info(f"删除元数据文件：{meta_file}")

        return {
            "success": True,
            "message": f"模型 {version} 已删除",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"删除模型失败：{e}")
        raise HTTPException(status_code=500, detail=f"删除模型失败：{e}")
