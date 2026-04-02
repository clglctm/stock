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
from app.services.lstm_knn.service import LstmKnnService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    """获取 LSTM-KNN 服务实例"""
    return LstmKnnService(db=db)


@router.post("/train")
async def train_model(
    stock_code: str = Query(..., description="股票代码"),
    period: str = Query("daily", description="数据周期 (daily/weekly/monthly)"),
    horizons: str = Query("1,2,3", description="预测天数，逗号分隔"),
    force: bool = Query(False, description="是否强制重新训练"),
    client_id: Optional[str] = Query(None, description="WebSocket 客户端 ID"),
    service: LstmKnnService = Depends(get_service),
):
    """
    训练单个股票的 LSTM-KNN 模型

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

        # 构建训练请求
        from app.schemas.lstm_knn_schema import TrainingRequest
        request = TrainingRequest(
            stock_code=stock_code,
            period=period,
            horizons=horizon_list,
            force_retrain=force,
            client_id=client_id,
        )

        # 执行训练
        response = await service.train_model(request)

        return {
            "success": True,
            "message": "训练成功",
            "stock_code": stock_code,
            "period": period,
            "horizons": horizon_list,
            "training_time_seconds": response.duration_seconds,
            "metrics": {
                "rmse": float(response.rmse),
                "mae": float(response.mae),
                "direction_accuracy": float(response.direction_accuracy),
            },
            "model_version": response.model_version,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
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
    service: LstmKnnService = Depends(get_service),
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

        # TODO: 实现后台任务支持
        # 目前直接执行并返回结果

        from backend.scripts.train_lstm import train_batch as run_batch_training

        # 执行批量训练（异步）
        stats = await run_batch_training(
            service=service,
            stock_codes=codes,
            period=period,
            horizons=horizon_list,
            force=force,
            max_workers=max_workers,
        )

        return {
            "success": True,
            "task_id": task_id,
            "total_stocks": stats.total_stocks,
            "successful": stats.successful,
            "failed": stats.failed,
            "skipped": stats.skipped,
            "total_duration_seconds": round(stats.total_duration, 2),
            "success_rate": stats.success_rate,
            "errors": stats.errors[-5:],  # 返回最近 5 个错误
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
    service: LstmKnnService = Depends(get_service),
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
                }
                for m in response.models
            ],
            "total_models": response.total,
        }

    except Exception as e:
        logger.exception(f"获取训练状态失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取训练状态失败：{e}")


@router.post("/resume")
async def resume_training(
    stock_code: str = Query(..., description="股票代码"),
    period: str = Query("daily", description="数据周期"),
    version: str = Query(..., description="模型版本"),
    service: LstmKnnService = Depends(get_service),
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
