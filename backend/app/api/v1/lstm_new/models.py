"""
LSTM 专家系统模型管理 API
=======================

提供模型列表、删除等管理功能
"""

import logging
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.lstm_knn.service import LstmKnnService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    """获取 LSTM-KNN 服务实例"""
    return LstmKnnService(db=db)


@router.get("/{stock_code}/{period}")
async def list_models(
    stock_code: str,
    period: str,
    service: LstmKnnService = Depends(get_service),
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
                "direction_accuracy": 0.62,
                "model_path": "models/lstm_knn/000001/daily/v20260402_143022"
            }
        ],
        "total": 1
    }
    ```
    """
    try:
        from app.schemas.lstm_knn_schema import ModelListResponse
        response: ModelListResponse = await service.list_models(stock_code, period)

        return {
            "success": True,
            "stock_code": stock_code,
            "period": period,
            "models": [
                {
                    "version": m.version,
                    "created_at": m.created_at.isoformat() if hasattr(m.created_at, 'isoformat') else str(m.created_at),
                    "status": m.status,
                    "rmse": float(m.rmse) if m.rmse else None,
                    "mae": float(m.mae) if m.mae else None,
                    "direction_accuracy": float(m.direction_accuracy) if m.direction_accuracy else None,
                    "model_path": m.model_path,
                }
                for m in response.models
            ],
            "total": response.total,
        }

    except Exception as e:
        logger.exception(f"获取模型列表失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取模型列表失败：{e}")


@router.delete("/{stock_code}/{period}/{version}")
async def delete_model(
    stock_code: str,
    period: str,
    version: str,
    service: LstmKnnService = Depends(get_service),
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
        "message": "模型删除成功",
        "deleted_files": ["lstm.pt", "knn.pkl", "metadata.json"]
    }
    ```
    """
    try:
        # 构建模型路径
        model_path = Path("backend/models/lstm_knn") / stock_code / period / version

        if not model_path.exists():
            raise HTTPException(status_code=404, detail=f"模型不存在：{model_path}")

        # 删除模型文件
        deleted_files = []
        for file in model_path.glob("*"):
            try:
                file.unlink()
                deleted_files.append(file.name)
            except Exception as e:
                logger.warning(f"删除文件失败 {file}: {e}")

        # 尝试删除空目录
        try:
            model_path.rmdir()
        except OSError:
            pass  # 目录非空，保留

        return {
            "success": True,
            "message": "模型删除成功",
            "deleted_files": deleted_files,
            "stock_code": stock_code,
            "period": period,
            "version": version,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"删除模型失败：{e}")
        raise HTTPException(status_code=500, detail=f"删除模型失败：{e}")


@router.get("/{stock_code}/{period}/{version}/info")
async def get_model_info(
    stock_code: str,
    period: str,
    version: str,
    service: LstmKnnService = Depends(get_service),
):
    """
    获取模型详细信息

    ### 路径参数
    - **stock_code**: 股票代码
    - **period**: 数据周期
    - **version**: 模型版本

    ### 返回
    ```json
    {
        "success": true,
        "model": {
            "version": "v20260402_143022",
            "created_at": "2026-04-02T14:30:22",
            "status": "completed",
            "metrics": {...},
            "config": {...},
            "file_sizes": {
                "lstm": 1024,
                "knn": 512,
                "metadata": 2
            }
        }
    }
    ```
    """
    try:
        from app.services.lstm_knn.model_manager import LstmKnnModelManager
        model_manager = LstmKnnModelManager()

        # 获取模型大小
        sizes = model_manager.get_model_size(stock_code, period, version)

        # 获取元数据
        model_dir = model_manager.base_path / stock_code / period / version
        metadata_path = model_dir / "metadata.json"

        metadata = {}
        if metadata_path.exists():
            import json
            with open(metadata_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)

        return {
            "success": True,
            "stock_code": stock_code,
            "period": period,
            "version": version,
            "model_path": str(model_dir),
            "file_sizes": sizes,
            "metadata": metadata,
        }

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"模型不存在：{e}")
    except Exception as e:
        logger.exception(f"获取模型信息失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取模型信息失败：{e}")
