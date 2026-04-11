"""
DQN 新系统训练 API
==================

提供简化的训练接口，集成 DQNTrainer 训练逻辑
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.dqn_new.trainer import DQNTrainer
from app.models.dqn_model import DQNTrainingConfig, DQNModelVersion
from app.services.dqn_new.config import DEFAULT_HYPERPARAMETERS, DEFAULT_ENV_CONFIG, DEFAULT_REWARD_CONFIG

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/train")
async def train(
    stock_code: str = Query(..., description="股票代码"),
    stock_name: Optional[str] = Query(None, description="股票名称"),
    period: str = Query("daily", description="数据周期 (daily/weekly/monthly)"),
    sequence_length: int = Query(60, description="序列长度"),
    train_ratio: float = Query(0.8, description="训练集比例"),
    total_timesteps: int = Query(100000, description="总训练步数"),
    client_id: Optional[str] = Query(None, description="WebSocket 客户端 ID"),
    db: Session = Depends(get_db),
):
    """
    执行 DQN 训练

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **stock_name**: 股票名称（可选）
    - **period**: 数据周期（默认：daily）
    - **sequence_length**: 序列长度（默认：60）
    - **train_ratio**: 训练集比例（默认：0.8）
    - **total_timesteps**: 总训练步数（默认：100000）
    - **client_id**: WebSocket 客户端 ID（可选，用于进度推送）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "model_version_id": 123,
        "version": "v20260406_143022",
        "training_time": 180,
        "training_episodes": 500,
        "metrics": {
            "final_balance": 115000,
            "total_return": 0.15,
            "sharpe_ratio": 1.2,
            "max_drawdown": -0.08
        }
    }
    ```
    """
    try:
        logger.info(f"开始 DQN 训练：stock_code={stock_code}")

        # 创建训练配置
        version = f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        model_version = DQNModelVersion(
            stock_code=stock_code,
            version=version,
            config_id=None,
            training_episodes=0,
            initial_balance=DEFAULT_ENV_CONFIG["initial_balance"],
            status="training"
        )
        db.add(model_version)
        db.commit()
        db.refresh(model_version)

        # 创建默认训练配置
        default_config = DQNTrainingConfig(
            stock_code=stock_code,
            config_name=f"default_{stock_code}",
            state_features={},
            reward_config=DEFAULT_REWARD_CONFIG,
            hyperparameters=DEFAULT_HYPERPARAMETERS,
            is_active=True
        )
        db.add(default_config)
        db.commit()
        db.refresh(default_config)

        # 创建训练器并执行训练
        trainer = DQNTrainer(db=db, config={})

        result = await trainer.train(
            stock_code=stock_code,
            training_config_id=default_config.id,
            total_timesteps=total_timesteps,
            client_id=client_id,
            model_version_id=model_version.id
        )

        return {
            "success": True,
            "stock_code": stock_code,
            "stock_name": stock_name,
            "model_version_id": result.get("model_version_id"),
            "version": result.get("version"),
            "model_path": result.get("model_path"),
            "training_time": result.get("training_time"),
            "training_episodes": result.get("training_episodes"),
            "metrics": result.get("metrics"),
        }

    except ValueError as e:
        logger.error(f"训练参数错误：{e}")
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"训练失败：{e}")
        raise HTTPException(status_code=500, detail=f"训练失败：{e}")


