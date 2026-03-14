"""
LSTM-KNN训练API
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.lstm_knn_schema import (
    TrainingConfigRequest,
    TrainingConfigResponse,
    TrainingRequest,
    TrainingResponse,
    TrainingStatusResponse,
)
from app.services.lstm_knn import LstmKnnService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    return LstmKnnService(db=db)


@router.post("/training/config", response_model=TrainingConfigResponse)
async def create_or_update_config(
    request: TrainingConfigRequest,
    service: LstmKnnService = Depends(get_service),
):
    try:
        return await service.create_training_config(request)
    except Exception as exc:  # pragma: no cover - FastAPI handles response
        logger.error("创建训练配置失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/training/start", response_model=TrainingResponse)
async def start_training(
    request: TrainingRequest,
    service: LstmKnnService = Depends(get_service),
    client_id: Optional[str] = Query(None, description="WebSocket客户端ID"),
):
    try:
        request.client_id = client_id
        return await service.train_model(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        logger.error("启动训练失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/training/status/{model_version_id}", response_model=TrainingStatusResponse)
async def get_training_status(
    model_version_id: int,
    service: LstmKnnService = Depends(get_service),
):
    try:
        return await service.get_training_status(model_version_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        logger.error("查询训练状态失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

