"""
LSTM-KNN评估API
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.lstm_knn_schema import EvaluationRequest, EvaluationResponse
from app.services.lstm_knn import LstmKnnService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    return LstmKnnService(db=db)


@router.post("/evaluation/report", response_model=EvaluationResponse)
async def run_evaluation(
    request: EvaluationRequest,
    service: LstmKnnService = Depends(get_service),
):
    try:
        return await service.evaluate(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        logger.error("评估LSTM-KNN模型失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

