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
from app.services.lstm_knn.service import LstmKnnService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    """获取 LSTM-KNN 服务实例"""
    return LstmKnnService(db=db)


@router.post("/predict")
async def predict(
    stock_code: str = Query(..., description="股票代码"),
    period: str = Query("daily", description="数据周期 (daily/weekly/monthly)"),
    horizons: str = Query("1,2,3", description="预测天数，逗号分隔"),
    model_version: Optional[str] = Query(None, description="模型版本（默认使用最新）"),
    service: LstmKnnService = Depends(get_service),
):
    """
    执行 LSTM-KNN 预测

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
        "current_price": 12.34,
        "predictions": [
            {
                "horizon": 1,
                "predicted_price": 12.56,
                "change_percent": 1.78
            },
            {
                "horizon": 2,
                "predicted_price": 12.78,
                "change_percent": 3.56
            },
            {
                "horizon": 3,
                "predicted_price": 12.45,
                "change_percent": 0.89
            }
        ],
        "signal": "BUY",
        "confidence": 0.75,
        "model_version": "v20260402_143022",
        "prediction_time": "2026-04-02T14:30:22"
    }
    ```
    """
    try:
        # 解析预测天数
        horizon_list = [int(x.strip()) for x in horizons.split(",")]

        # 构建预测请求
        from app.schemas.lstm_knn_schema import PredictionRequest
        request = PredictionRequest(
            stock_code=stock_code,
            period=period,
            horizons=horizon_list,
            model_version=model_version,
        )

        # 执行预测
        response = await service.predict(request)

        # 格式化返回结果
        predictions = []
        for i, horizon in enumerate(horizon_list):
            pred_price = getattr(response, f"prediction_{horizon}d_price", None)
            change_pct = getattr(response, f"change_percent_{horizon}d", None)
            predictions.append({
                "horizon": horizon,
                "predicted_price": float(pred_price) if pred_price else None,
                "change_percent": float(change_pct) if change_pct else None,
            })

        # 判断信号（基于 1 天预测）
        signal = "HOLD"
        confidence = 0.5
        if predictions:
            first_pred = predictions[0]
            change_pct = first_pred.get("change_percent", 0) or 0
            if change_pct > 2:
                signal = "STRONG_BUY"
                confidence = 0.8
            elif change_pct > 0.5:
                signal = "BUY"
                confidence = 0.65
            elif change_pct < -2:
                signal = "STRONG_SELL"
                confidence = 0.8
            elif change_pct < -0.5:
                signal = "SELL"
                confidence = 0.65

        return {
            "success": True,
            "stock_code": stock_code,
            "stock_name": response.stock_name,
            "current_price": float(response.current_price) if response.current_price else None,
            "predictions": predictions,
            "signal": signal,
            "confidence": confidence,
            "model_version": response.model_version,
            "prediction_time": datetime.now().isoformat(),
            "additional_info": {
                "rmse": float(response.rmse) if hasattr(response, 'rmse') and response.rmse else None,
                "direction_accuracy": float(response.direction_accuracy) if hasattr(response, 'direction_accuracy') and response.direction_accuracy else None,
            }
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"模型不存在：{e}")
    except Exception as e:
        logger.exception(f"预测失败：{e}")
        raise HTTPException(status_code=500, detail=f"预测失败：{e}")


@router.post("/predict/batch")
async def predict_batch(
    stock_codes: str = Query(..., description="股票代码列表，逗号分隔"),
    period: str = Query("daily", description="数据周期"),
    horizons: str = Query("1,2,3", description="预测天数，逗号分隔"),
    signal_threshold: float = Query(1.0, ge=0, le=5, description="信号强度阈值（%）"),
    max_workers: int = Query(8, ge=1, le=16, description="并发数（1-16）"),
    service: LstmKnnService = Depends(get_service),
):
    """
    批量预测

    ### 参数
    - **stock_codes**: 股票代码列表，逗号分隔（必填）
    - **period**: 数据周期（默认：daily）
    - **horizons**: 预测天数列表（默认：1,2,3）
    - **signal_threshold**: 信号强度阈值，只返回超过阈值的股票（默认：1.0%）
    - **max_workers**: 并发预测线程数（默认：8，范围：1-16）

    ### 返回
    ```json
    {
        "success": true,
        "total_stocks": 100,
        "predictions": 95,
        "strong_signals": [
            {
                "stock_code": "000001",
                "stock_name": "平安银行",
                "signal": "BUY",
                "confidence": 0.75,
                "change_percent_1d": 1.78
            }
        ],
        "duration_seconds": 120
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

        # 执行批量预测
        from app.schemas.lstm_knn_schema import BatchRunResponse
        response: BatchRunResponse = await service.run_batch_prediction(
            period=period,
            horizons=horizon_list,
            stock_codes=codes,
            max_workers=max_workers,
        )

        # 获取信号列表
        signals_response = await service.get_latest_signals()

        # 过滤强信号
        strong_signals = []
        for signal in signals_response.signals:
            change_pct = signal.change_percent_1d or 0
            if abs(change_pct) >= signal_threshold:
                signal_type = "BUY" if change_pct > 0 else "SELL"
                if abs(change_pct) >= 2:
                    signal_type = "STRONG_" + signal_type
                strong_signals.append({
                    "stock_code": signal.stock_code,
                    "stock_name": signal.stock_name,
                    "signal": signal_type,
                    "confidence": abs(change_pct) / 5,  # 简单置信度计算
                    "change_percent_1d": float(change_pct),
                    "current_price": float(signal.current_price) if signal.current_price else None,
                    "prediction_1d_price": float(signal.prediction_1d_price) if signal.prediction_1d_price else None,
                })

        return {
            "success": True,
            "total_stocks": response.total_stocks,
            "predictions": response.completed,
            "failures": response.failures,
            "strong_signals": strong_signals[:50],  # 限制返回数量
            "strong_signals_count": len(strong_signals),
            "duration_seconds": response.duration_seconds,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"批量预测失败：{e}")
        raise HTTPException(status_code=500, detail=f"批量预测失败：{e}")


@router.get("/signals/latest")
async def get_latest_signals(
    limit: int = Query(50, ge=1, le=200, description="返回数量限制"),
    signal_type: Optional[str] = Query(None, description="信号类型 (BUY/SELL/STRONG_BUY/STRONG_SELL)"),
    service: LstmKnnService = Depends(get_service),
):
    """
    获取最新预测信号

    ### 参数
    - **limit**: 返回数量限制（默认：50，范围：1-200）
    - **signal_type**: 信号类型过滤（可选）

    ### 返回
    ```json
    {
        "success": true,
        "batch_time": "2026-04-02T14:30:22",
        "total": 50,
        "signals": [...]
    }
    ```
    """
    try:
        response = await service.get_latest_signals()

        signals = []
        for signal in response.signals:
            # 信号类型过滤
            change_pct = signal.change_percent_1d or 0
            if signal_type:
                if signal_type == "BUY" and change_pct <= 0:
                    continue
                if signal_type == "SELL" and change_pct >= 0:
                    continue
                if signal_type == "STRONG_BUY" and change_pct < 2:
                    continue
                if signal_type == "STRONG_SELL" and change_pct > -2:
                    continue

            signals.append({
                "stock_code": signal.stock_code,
                "stock_name": signal.stock_name,
                "change_percent_1d": float(change_pct),
                "change_percent_2d": float(signal.change_percent_2d) if signal.change_percent_2d else None,
                "change_percent_3d": float(signal.change_percent_3d) if signal.change_percent_3d else None,
                "current_price": float(signal.current_price) if signal.current_price else None,
                "prediction_1d_price": float(signal.prediction_1d_price) if signal.prediction_1d_price else None,
                "prediction_2d_price": float(signal.prediction_2d_price) if signal.prediction_2d_price else None,
                "prediction_3d_price": float(signal.prediction_3d_price) if signal.prediction_3d_price else None,
            })

        return {
            "success": True,
            "batch_time": response.batch_time.isoformat() if response.batch_time else None,
            "total": len(signals),
            "signals": signals[:limit],
        }

    except Exception as e:
        logger.exception(f"获取信号失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取信号失败：{e}")
