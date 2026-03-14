"""
DQN训练API
==========
提供DQN模型训练相关的API端点
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.dqn_schema import (
    TrainingRequest,
    TrainingResponse,
    TrainingStatusResponse,
    TrainingConfigRequest,
    TrainingConfigResponse,
    TrainingRequestWithAutoConfig,
)
from app.services.dqn.dqn_service import DQNService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_dqn_service(db: Session = Depends(get_db)) -> DQNService:
    """获取DQN服务实例"""
    return DQNService(db=db)


@router.post("/training/start", response_model=TrainingResponse)
async def start_training(
    request: TrainingRequest,
    background_tasks: BackgroundTasks,
    client_id: Optional[str] = Query(None, description="WebSocket客户端ID"),
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """
    启动DQN模型训练
    
    训练会在后台异步执行，可以通过状态查询接口查看进度
    """
    try:
        logger.info(f"收到训练请求: {request.stock_code}, config_id={request.config_id}")
        
        # 启动后台训练任务
        result = await dqn_service.train_model(
            stock_code=request.stock_code,
            config_id=request.config_id,
            total_timesteps=request.total_timesteps,
            client_id=client_id
        )
        
        return TrainingResponse(**result)
        
    except ValueError as e:
        logger.error(f"训练请求参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"启动训练失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"启动训练失败: {str(e)}")


@router.get("/training/status/{training_id}", response_model=TrainingStatusResponse)
async def get_training_status(
    training_id: int,
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """查询训练状态"""
    try:
        status = await dqn_service.get_training_status(training_id)
        return TrainingStatusResponse(**status)
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"查询训练状态失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"查询训练状态失败: {str(e)}")


@router.post("/training/config", response_model=TrainingConfigResponse)
async def create_training_config(
    request: TrainingConfigRequest,
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """创建训练配置"""
    try:
        config_id = await dqn_service.create_training_config(
            stock_code=request.stock_code,
            config={
                "config_name": request.config_name,
                "state_features": request.state_features or {},
                "reward_config": request.reward_config or {},
                "hyperparameters": request.hyperparameters or {},
            }
        )
        
        return TrainingConfigResponse(
            config_id=config_id,
            stock_code=request.stock_code,
            config_name=request.config_name
        )
        
    except Exception as e:
        logger.error(f"创建训练配置失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建训练配置失败: {str(e)}")


@router.post("/training/start-with-auto-config", response_model=TrainingResponse)
async def start_training_with_auto_config(
    request: TrainingRequestWithAutoConfig,
    background_tasks: BackgroundTasks,
    client_id: Optional[str] = Query(None, description="WebSocket客户端ID"),
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """
    自动创建配置并启动DQN模型训练
    
    训练会在后台异步执行，可以通过状态查询接口查看进度
    """
    try:
        logger.info(f"收到自动配置训练请求: {request.stock_code}, 股票名称={request.stock_name}")
        
        # 快速创建配置并返回训练任务ID，训练在后台执行
        result = await dqn_service.train_model_with_auto_config_async(
            stock_code=request.stock_code,
            stock_name=request.stock_name,
            total_timesteps=request.total_timesteps,
            max_steps=request.max_steps,
            required_days=request.required_days,
            client_id=client_id,
            background_tasks=background_tasks
        )
        
        return TrainingResponse(**result)
        
    except ValueError as e:
        logger.error(f"训练请求参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"启动训练失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"启动训练失败: {str(e)}")

