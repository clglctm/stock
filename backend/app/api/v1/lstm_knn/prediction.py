"""
LSTM-KNN预测API
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.lstm_knn_schema import (
    PredictionRequest,
    PredictionResponse,
    ModelListResponse,
)
from app.services.lstm_knn import LstmKnnService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    return LstmKnnService(db=db)


@router.post("/prediction/run", response_model=PredictionResponse)
async def run_prediction(
    request: PredictionRequest,
    service: LstmKnnService = Depends(get_service),
):
    try:
        return await service.predict(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        logger.error("执行LSTM-KNN预测失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/models/{stock_code}/{period}", response_model=ModelListResponse)
async def list_models(
    stock_code: str,
    period: str,
    service: LstmKnnService = Depends(get_service),
):
    try:
        return await service.list_models(stock_code, period)
    except Exception as exc:  # pragma: no cover
        logger.error("获取模型列表失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

