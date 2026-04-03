"""
LSTM 专家系统训练 API
====================

提供简化的训练接口，支持单股训练和批量训练
"""

import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/train")
async def train_model(
    stock_code: str = Query(..., description="股票代码"),
    period: str = Query("daily", description="数据周期 (daily/weekly/monthly)"),
    horizons: str = Query("1,2,3", description="预测天数，逗号分隔"),
    force: bool = Query(False, description="是否强制重新训练"),
    client_id: Optional[str] = Query(None, description="WebSocket 客户端 ID"),
    db: Session = Depends(get_db),
):
    """
    训练单个股票的 LSTM 模型

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **period**: 数据周期（默认：daily）
    - **horizons**: 预测天数列表，逗号分隔（默认：1,2,3）
    - **force**: 是否强制重新训练（默认：false）
    - **client_id**: WebSocket 客户端 ID（可选，用于进度推送）

    ### 返回
    ```json
    {
        "success": true,
        "message": "训练成功",
        "stock_code": "000001",
        "period": "daily",
        "horizons": [1, 2, 3],
        "training_time_seconds": 25,
        "metrics": {
            "rmse": 0.0234,
            "mae": 0.0187,
            "direction_accuracy": 0.62
        },
        "model_version": "v20260402_143022"
    }
    ```
    """
    try:
        # 解析预测天数
        horizon_list = [int(x.strip()) for x in horizons.split(",")]

        # 导入新系统训练器
        from app.services.lstm_new.trainer import LSTMTrainer
        from app.services.lstm_new.gru_model import GRUPredictor
        from app.services.lstm_new.config import GRUConfig
        from app.services.stock_service import StockDataService

        # 获取数据
        stock_service = StockDataService()
        kline_data = await stock_service.get_stock_kline_data(
            stock_code=stock_code,
            period=period,
            start_date=None,
            end_date=None,
            limit=500
        )

        if not kline_data or len(kline_data) < 250:
            raise HTTPException(
                status_code=400,
                detail=f"数据不足：需要至少 250 天数据，实际获取 {len(kline_data) if kline_data else 0} 条"
            )

        # 创建配置和模型
        config = GRUConfig(
            input_size=13,
            hidden_size=64,
            num_layers=1,
            dropout=0.1,
            sequence_length=60,
            prediction_horizons=horizon_list,
            learning_rate=1e-3,
            batch_size=32,
            epochs=50,
            early_stopping_patience=10,
        )

        model = GRUPredictor(config)

        # 创建训练器
        trainer = LSTMTrainer(model, config)

        # 准备训练数据
        from app.services.lstm_new.feature_engineering import prepare_features
        from app.services.lstm_new.data_loader import LSTMDataLoader

        # 提取特征
        features_df = prepare_features(kline_data)
        if features_df is None or len(features_df) < 250:
            raise HTTPException(
                status_code=400,
                detail="特征工程失败：数据不足或格式错误"
            )

        # 创建数据加载器
        data_loader = LSTMDataLoader(features_df, config)
        train_loader, val_loader = data_loader.get_dataloaders()

        # 执行训练
        metrics = await trainer.train(train_loader, val_loader)

        # 保存模型
        model_dir = f"backend/backend/models/lstm_new/{stock_code}"
        import os
        os.makedirs(model_dir, exist_ok=True)
        model_version = f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        model_path = f"{model_dir}/model_{model_version}.pt"
        trainer.save_model(model_path)

        return {
            "success": True,
            "message": "训练成功",
            "stock_code": stock_code,
            "period": period,
            "horizons": horizon_list,
            "training_time_seconds": metrics.get("training_time", 0),
            "metrics": {
                "rmse": float(metrics.get("rmse", 0)),
                "mae": float(metrics.get("mae", 0)),
                "direction_accuracy": float(metrics.get("direction_accuracy", 0)),
            },
            "model_version": model_version,
            "model_path": model_path,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"训练失败：{e}")
        raise HTTPException(status_code=500, detail=f"训练失败：{e}")


@router.post("/train/batch")
async def train_batch(
    stock_codes: str = Query(..., description="股票代码列表，逗号分隔"),
    period: str = Query("daily", description="数据周期"),
    horizons: str = Query("1,2,3", description="预测天数，逗号分隔"),
    force: bool = Query(False, description="是否强制重新训练"),
    max_workers: int = Query(4, ge=1, le=16, description="并发数（1-16）"),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
):
    """
    批量训练多个股票

    ### 参数
    - **stock_codes**: 股票代码列表，逗号分隔（必填）
    - **period**: 数据周期（默认：daily）
    - **horizons**: 预测天数列表（默认：1,2,3）
    - **force**: 强制重新训练（默认：false）
    - **max_workers**: 并发训练线程数（默认：4，范围：1-16）

    ### 返回
    ```json
    {
        "success": true,
        "task_id": "batch_20260402_143022",
        "total_stocks": 100,
        "message": "批量训练任务已启动"
    }
    ```
    """
    try:
        # 解析股票代码列表
        codes = [s.strip() for s in stock_codes.split(",") if s.strip()]
        if not codes:
            raise ValueError("股票代码列表不能为空")

        # 解析预测天数
        horizon_list = [int(x.strip()) for x in horizons.split(",")]

        # 生成任务 ID
        task_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # 统计信息
        stats = {
            "total_stocks": len(codes),
            "successful": 0,
            "failed": 0,
            "skipped": 0,
            "errors": [],
        }

        # 逐个训练（简化实现，实际应该用后台任务）
        for code in codes:
            try:
                await train_model(
                    stock_code=code,
                    period=period,
                    horizons=horizons,
                    force=force,
                    db=db
                )
                stats["successful"] += 1
            except Exception as e:
                stats["failed"] += 1
                stats["errors"].append(f"{code}: {str(e)}")

        return {
            "success": True,
            "task_id": task_id,
            "total_stocks": stats["total_stocks"],
            "successful": stats["successful"],
            "failed": stats["failed"],
            "skipped": stats["skipped"],
            "success_rate": stats["successful"] / stats["total_stocks"] if stats["total_stocks"] > 0 else 0,
            "errors": stats["errors"][-5:],  # 返回最近 5 个错误
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"批量训练失败：{e}")
        raise HTTPException(status_code=500, detail=f"批量训练失败：{e}")


@router.get("/status")
async def get_training_status(
    stock_code: str = Query(..., description="股票代码"),
    period: str = Query("daily", description="数据周期"),
    db: Session = Depends(get_db),
):
    """
    获取训练状态和模型信息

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
                "direction_accuracy": 0.62
            }
        ],
        "total_models": 1
    }
    ```
    """
    try:
        import os
        import json
        from pathlib import Path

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
                    "rmse": float(meta.get("rmse", 0)),
                    "mae": float(meta.get("mae", 0)),
                    "direction_accuracy": float(meta.get("direction_accuracy", 0)),
                })

        return {
            "success": True,
            "stock_code": stock_code,
            "period": period,
            "models": models,
            "total_models": len(models),
        }

    except Exception as e:
        logger.exception(f"获取训练状态失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取训练状态失败：{e}")


@router.post("/resume")
async def resume_training(
    stock_code: str = Query(..., description="股票代码"),
    period: str = Query("daily", description="数据周期"),
    version: str = Query(..., description="模型版本"),
    db: Session = Depends(get_db),
):
    """
    从检查点恢复训练（断点续训）

    ### 参数
    - **stock_code**: 股票代码
    - **period**: 数据周期
    - **version**: 模型版本

    ### 返回
    ```json
    {
        "success": true,
        "message": "恢复训练成功",
        "resumed_from_version": "v20260402_143022"
    }
    ```
    """
    try:
        # TODO: 实现断点续训逻辑
        # 目前返回占位响应
        return {
            "success": True,
            "message": "断点续训功能开发中",
            "stock_code": stock_code,
            "period": period,
            "version": version,
        }

    except Exception as e:
        logger.exception(f"断点续训失败：{e}")
        raise HTTPException(status_code=500, detail=f"断点续训失败：{e}")
