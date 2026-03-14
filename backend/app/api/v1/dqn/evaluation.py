"""
DQN评估API
==========
提供DQN模型回测和评估相关的API端点
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.dqn_schema import (
    BacktestRequest,
    BacktestResponse,
    ModelListResponse,
    ModelVersionItem,
)
from app.services.dqn.dqn_service import DQNService
from app.models.dqn_model import DQNModelVersion

logger = logging.getLogger(__name__)

router = APIRouter()


def get_dqn_service(db: Session = Depends(get_db)) -> DQNService:
    """获取DQN服务实例"""
    return DQNService(db=db)


@router.post("/evaluation/backtest", response_model=BacktestResponse)
async def run_backtest(
    request: BacktestRequest,
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """
    执行回测
    
    在指定的历史时间段上运行模型，评估模型表现
    """
    try:
        logger.info(
            f"收到回测请求: {request.stock_code}, "
            f"version={request.model_version}, "
            f"{request.start_date} to {request.end_date}"
        )
        
        result = await dqn_service.evaluate_model(
            stock_code=request.stock_code,
            version=request.model_version,
            start_date=request.start_date,
            end_date=request.end_date
        )
        
        return BacktestResponse(**result)
        
    except ValueError as e:
        logger.error(f"回测请求参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"回测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"回测失败: {str(e)}")


@router.get("/evaluation/models/{stock_code}", response_model=ModelListResponse)
async def list_models(
    stock_code: str,
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """获取股票的模型列表"""
    try:
        models = await dqn_service.model_manager.list_models(stock_code)
        
        model_items = []
        for model in models:
            model_items.append(ModelVersionItem(
                id=model["id"],
                version=model["version"],
                status=model["status"],
                training_episodes=model.get("training_episodes"),
                total_return=model.get("total_return"),
                sharpe_ratio=model.get("sharpe_ratio"),
                max_drawdown=model.get("max_drawdown"),
                created_at=model.get("created_at"),
            ))
        
        return ModelListResponse(
            success=True,
            stock_code=stock_code,
            models=model_items
        )
        
    except Exception as e:
        logger.error(f"获取模型列表失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")

