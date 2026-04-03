"""
LSTM 专家系统预测 API
====================

提供简化的预测接口
"""

import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/predict")
async def predict(
    stock_code: str = Query(..., description="股票代码"),
    period: str = Query("daily", description="数据周期 (daily/weekly/monthly)"),
    horizons: str = Query("1,2,3", description="预测天数，逗号分隔"),
    model_version: Optional[str] = Query(None, description="模型版本（默认使用最新）"),
    db: Session = Depends(get_db),
):
    """
    执行 LSTM 预测

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **period**: 数据周期（默认：daily）
    - **horizons**: 预测天数列表，逗号分隔（默认：1,2,3）
    - **model_version**: 模型版本（可选，默认使用最新版本）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "stock_name": "平安银行",
        "predictions": [
            {
                "horizon": 1,
                "predicted_price": 15.23,
                "change_percent": 0.023
            },
            {
                "horizon": 2,
                "predicted_price": 15.45,
                "change_percent": 0.045
            }
        ],
        "model_version": "v20260402_143022",
        "prediction_time": "2026-04-02T15:30:00"
    }
    ```
    """
    try:
        # 解析预测天数
        horizon_list = [int(x.strip()) for x in horizons.split(",")]

        # 导入新系统预测器
        from app.services.lstm_new.predictor import LSTMPredictor
        from app.services.lstm_new.gru_model import GRUPredictor
        from app.services.lstm_new.config import GRUConfig
        from app.services.stock_service import StockDataService

        # 获取股票数据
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

        # 获取股票名称
        stock_name = kline_data[0].get("stock_name", "") if isinstance(kline_data[0], dict) else ""

        # 加载模型
        import os
        from pathlib import Path

        model_dir = Path(f"backend/backend/models/lstm_new/{stock_code}")
        if not model_dir.exists():
            raise HTTPException(
                status_code=404,
                detail=f"未找到模型：{stock_code}，请先训练模型"
            )

        # 查找模型文件
        if model_version:
            model_file = model_dir / f"model_{model_version}.pt"
        else:
            # 使用最新模型
            model_files = sorted(model_dir.glob("model_*.pt"), key=lambda x: x.stat().st_mtime, reverse=True)
            if not model_files:
                raise HTTPException(status_code=404, detail="未找到任何模型文件")
            model_file = model_files[0]
            model_version = model_file.stem.replace("model_", "")

        if not model_file.exists():
            raise HTTPException(status_code=404, detail=f"模型文件不存在：{model_file}")

        # 创建配置和模型
        config = GRUConfig(
            input_size=13,
            hidden_size=64,
            num_layers=1,
            dropout=0.1,
            sequence_length=60,
            prediction_horizons=horizon_list,
        )

        model = GRUPredictor(config)

        # 加载模型权重
        import torch
        model.load_state_dict(torch.load(model_file, map_location=torch.device('cpu'), weights_only=True))

        # 创建预测器
        predictor = LSTMPredictor(model, config)

        # 准备预测数据
        from app.services.lstm_new.feature_engineering import prepare_features
        from app.services.lstm_new.data_loader import LSTMDataLoader

        features_df = prepare_features(kline_data)
        if features_df is None:
            raise HTTPException(status_code=500, detail="特征工程失败")

        # 执行预测
        predictions = await predictor.predict(features_df)

        # 格式化返回结果
        formatted_predictions = []
        for i, horizon in enumerate(horizon_list):
            if i < len(predictions):
                formatted_predictions.append({
                    "horizon": horizon,
                    "predicted_price": float(predictions[i]["price"]) if isinstance(predictions[i], dict) else float(predictions[i]),
                    "change_percent": float(predictions[i]["change_percent"]) if isinstance(predictions[i], dict) else None,
                })

        return {
            "success": True,
            "stock_code": stock_code,
            "stock_name": stock_name,
            "predictions": formatted_predictions,
            "model_version": model_version,
            "prediction_time": datetime.now().isoformat(),
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"预测失败：{e}")
        raise HTTPException(status_code=500, detail=f"预测失败：{e}")


@router.get("/predictions")
async def get_predictions(
    stock_code: str = Query(..., description="股票代码"),
    limit: int = Query(10, ge=1, le=100, description="返回最近 N 条预测"),
    db: Session = Depends(get_db),
):
    """
    获取历史预测记录

    ### 参数
    - **stock_code**: 股票代码
    - **limit**: 返回最近 N 条预测（默认：10）

    ### 返回
    ```json
    {
        "success": true,
        "predictions": [...]
    }
    ```
    """
    try:
        # TODO: 从数据库获取历史预测记录
        # 目前返回空列表
        return {
            "success": True,
            "predictions": [],
            "message": "历史预测记录功能开发中",
        }

    except Exception as e:
        logger.exception(f"获取历史预测失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取历史预测失败：{e}")
