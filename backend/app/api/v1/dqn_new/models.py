"""
DQN 新系统模型管理 API
======================

提供模型删除等管理功能
"""

import logging
import os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.dqn_model import DQNModelVersion

logger = logging.getLogger(__name__)

router = APIRouter()


@router.delete("/models/{stock_code}/{version}")
async def delete_model(
    stock_code: str,
    version: str,
    db: Session = Depends(get_db),
):
    """
    删除指定模型版本

    ### 参数
    - **stock_code**: 股票代码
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
        # 查找模型记录
        model = db.query(DQNModelVersion).filter(
            DQNModelVersion.stock_code == stock_code,
            DQNModelVersion.version == version
        ).first()

        if not model:
            raise HTTPException(status_code=404, detail=f"模型不存在：{stock_code} {version}")

        # 删除模型文件
        model_dir = Path(f"/Users/chenli/Desktop/AI 编程/股票分析/backend/models/dqn/{stock_code}")
        model_file = model_dir / f"model_{version}.zip"
        meta_file = model_dir / f"metadata_{version}.json"

        deleted_files = []
        if model_file.exists():
            model_file.unlink()
            deleted_files.append(str(model_file))
            logger.info(f"删除模型文件：{model_file}")

        if meta_file.exists():
            meta_file.unlink()
            deleted_files.append(str(meta_file))
            logger.info(f"删除元数据文件：{meta_file}")

        # 删除数据库记录
        db.delete(model)
        db.commit()

        return {
            "success": True,
            "message": f"模型 {version} 已删除",
            "deleted_files": deleted_files,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"删除模型失败：{e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除模型失败：{e}")


@router.post("/models/{stock_code}/cleanup")
async def cleanup_old_models(
    stock_code: str,
    keep_count: int = Query(3, ge=1, le=10, description="保留最新 N 个模型"),
    db: Session = Depends(get_db),
):
    """
    清理旧模型版本

    ### 参数
    - **stock_code**: 股票代码
    - **keep_count**: 保留最新 N 个模型（默认：3）

    ### 返回
    ```json
    {
        "success": true,
        "deleted_count": 5,
        "deleted_versions": ["v1", "v2", "v3", "v4", "v5"]
    }
    ```
    """
    try:
        # 获取所有模型，按创建时间排序
        models = db.query(DQNModelVersion).filter(
            DQNModelVersion.stock_code == stock_code
        ).order_by(
            DQNModelVersion.created_at.desc()
        ).all()

        if len(models) <= keep_count:
            return {
                "success": True,
                "message": f"模型数量 {len(models)} <= 保留数量 {keep_count}，无需清理",
                "deleted_count": 0,
                "deleted_versions": [],
            }

        # 删除旧模型
        models_to_delete = models[keep_count:]
        deleted_versions = []

        for model in models_to_delete:
            try:
                # 删除文件
                model_dir = Path(f"/Users/chenli/Desktop/AI 编程/股票分析/backend/models/dqn/{stock_code}")
                model_file = model_dir / f"model_{model.version}.zip"
                meta_file = model_dir / f"metadata_{model.version}.json"

                if model_file.exists():
                    model_file.unlink()
                if meta_file.exists():
                    meta_file.unlink()

                # 删除数据库记录
                db.delete(model)
                deleted_versions.append(model.version)

            except Exception as e:
                logger.warning(f"删除模型 {model.version} 失败：{e}")

        db.commit()

        return {
            "success": True,
            "message": f"清理完成，删除 {len(deleted_versions)} 个旧模型",
            "deleted_count": len(deleted_versions),
            "deleted_versions": deleted_versions,
        }

    except Exception as e:
        logger.exception(f"清理旧模型失败：{e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"清理旧模型失败：{e}")
