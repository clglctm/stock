"""
DQN 新系统预测 API
==================

提供交易动作预测接口，集成模型预测功能
"""

import logging
import numpy as np
import torch
from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.database import get_db
from app.models.dqn_model import DQNTradingSignal, DQNModelVersion, DQNTrainingConfig
from app.services.dqn_new.model_manager import DQNModelManager
from app.services.dqn_new.trading_env import StockTradingEnv
from app.services.dqn_new.state_builder import StateBuilder
from app.services.dqn_new.config import DEFAULT_ENV_CONFIG
from app.services.feature_engineering_service import FeatureEngineeringService
from app.services.technical_service import TechnicalIndicatorService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/predict/{stock_code}")
async def predict(
    stock_code: str,
    model_version: Optional[str] = Query(None, description="模型版本"),
    db: Session = Depends(get_db),
):
    """
    执行 DQN 交易动作预测

    ### 参数
    - **stock_code**: 股票代码
    - **model_version**: 模型版本（可选，默认使用最新）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "action": 2,
        "action_name": "买入",
        "confidence": 0.85,
        "q_values": {"buy": 0.85, "hold": 0.10, "sell": 0.05},
        "prediction_time": "2026-04-03T10:30:00"
    }
    ```
    """
    try:
        # 获取模型版本
        if model_version is None or model_version == "latest":
            latest_model = db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code,
                DQNModelVersion.status == "completed"
            ).order_by(desc(DQNModelVersion.created_at)).first()

            if not latest_model:
                raise HTTPException(
                    status_code=404,
                    detail=f"未找到股票 {stock_code} 的已完成模型"
                )

            model_version_record = latest_model
        else:
            model_version_record = db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code,
                DQNModelVersion.version == model_version
            ).first()

            if not model_version_record:
                raise HTTPException(
                    status_code=404,
                    detail=f"未找到模型：{stock_code} {model_version}"
                )

        if not model_version_record.model_path:
            raise HTTPException(
                status_code=404,
                detail=f"模型文件路径不存在：{stock_code}"
            )

        # 获取模型类型（优先从 evaluation_metrics 读取，其次从配置读取）
        is_dueling_model = False
        hyperparameters = {}

        # 首先尝试从 evaluation_metrics 获取
        if model_version_record.evaluation_metrics:
            if isinstance(model_version_record.evaluation_metrics, dict):
                model_type = model_version_record.evaluation_metrics.get("model_type", "standard")
                is_dueling_model = (model_type == "dueling_per")
                hyperparameters = model_version_record.evaluation_metrics.get("hyperparameters", {})

        # 如果 evaluation_metrics 为空，尝试从配置读取
        if not hyperparameters and model_version_record.config_id:
            model_config = db.query(DQNTrainingConfig).filter(
                DQNTrainingConfig.id == model_version_record.config_id
            ).first()
            if model_config:
                hyperparameters = model_config.hyperparameters if model_config else {}
                use_dueling = hyperparameters.get("use_dueling", False)
                use_per = hyperparameters.get("use_per", False)
                is_dueling_model = use_dueling or use_per

        # 创建环境
        env_config = {**DEFAULT_ENV_CONFIG}
        feature_service = FeatureEngineeringService()
        technical_service = TechnicalIndicatorService()
        state_builder = StateBuilder(
            db=db,
            feature_service=feature_service,
            technical_service=technical_service
        )

        env = StockTradingEnv(
            stock_code=stock_code,
            db=db,
            config=env_config,
            state_builder=state_builder,
            reward_calculator=None
        )

        observation, info = env.reset()

        if is_dueling_model:
            # 加载 Dueling DQN + PER 模型
            from app.services.dqn_new.sb3_per_buffer import DuelingDQNWithPER

            # 获取模型观察维度（从超参数或环境）
            model_obs_dim = hyperparameters.get("state_dim", env.observation_space.shape[0])

            # 调整观察值维度
            if len(observation) != model_obs_dim:
                if len(observation) > model_obs_dim:
                    observation = observation[:model_obs_dim]
                else:
                    padding = np.zeros(model_obs_dim - len(observation), dtype=np.float32)
                    observation = np.concatenate([observation, padding])

            # 创建并加载模型
            model_wrapper = DuelingDQNWithPER(
                state_dim=model_obs_dim,
                action_dim=3,
                hidden_dim=hyperparameters.get("dueling_hidden_dim", 256),
                use_noisy=hyperparameters.get("use_noisy", False),
                per_alpha=hyperparameters.get("per_alpha", 0.6),
                per_beta=hyperparameters.get("per_beta", 0.4),
            )
            model_wrapper.load(model_version_record.model_path)

            # 预测动作和 Q 值
            action, q_values = model_wrapper.predict(observation, deterministic=True)
        else:
            # 加载标准 DQN 模型
            from stable_baselines3 import DQN
            model = DQN.load(model_version_record.model_path)
            model_obs_dim = model.observation_space.shape[0]

            import gymnasium as gym
            if env.observation_space.shape[0] != model_obs_dim:
                env.observation_space = gym.spaces.Box(
                    low=-np.inf,
                    high=np.inf,
                    shape=(model_obs_dim,),
                    dtype=np.float32
                )

            # 调整观察值维度
            if len(observation) != model_obs_dim:
                if len(observation) > model_obs_dim:
                    observation = observation[:model_obs_dim]
                else:
                    padding = np.zeros(model_obs_dim - len(observation), dtype=np.float32)
                    observation = np.concatenate([observation, padding])

            # 预测动作
            action, _states = model.predict(observation, deterministic=True)

            # 获取 Q 值
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(observation.reshape(1, -1))
                q_values_tensor = model.policy.q_net(obs_tensor)
                q_values = q_values_tensor.cpu().numpy()[0]

        # 计算置信度（softmax）
        temperature = 1.0
        q_values_exp = np.exp((q_values - np.max(q_values)) / temperature)
        probabilities = q_values_exp / np.sum(q_values_exp)
        confidence = float(np.max(probabilities))
        confidence = max(0.0, min(1.0, confidence))

        # 获取模型版本 ID
        model_version_id = model_version_record.id

        # 保存交易信号
        signal = DQNTradingSignal(
            stock_code=stock_code,
            model_version_id=model_version_id,
            trade_date=datetime.now().date(),
            action=int(action),
            q_values={
                "sell": float(q_values[0]),
                "hold": float(q_values[1]),
                "buy": float(q_values[2]),
            },
            state_features={},
            confidence=confidence
        )
        db.add(signal)
        db.commit()

        action_names = ["卖出", "持有", "买入"]

        return {
            "success": True,
            "stock_code": stock_code,
            "action": int(action),
            "action_name": action_names[int(action)],
            "q_values": {
                "sell": float(q_values[0]),
                "hold": float(q_values[1]),
                "buy": float(q_values[2]),
            },
            "confidence": confidence,
            "prediction_time": datetime.now().isoformat(),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"预测失败：{e}")
        raise HTTPException(status_code=500, detail=f"预测失败：{e}")


@router.get("/predictions/{stock_code}")
async def get_prediction_history(
    stock_code: str,
    limit: int = Query(100, ge=1, le=1000, description="返回记录数限制"),
    db: Session = Depends(get_db),
):
    """
    获取历史预测信号

    ### 参数
    - **stock_code**: 股票代码
    - **limit**: 返回记录数限制（默认：100）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "predictions": [
            {
                "trade_date": "2026-04-03",
                "action": 2,
                "action_name": "买入",
                "confidence": 0.85
            }
        ],
        "total": 100
    }
    ```
    """
    try:
        signals = db.query(DQNTradingSignal).filter(
            DQNTradingSignal.stock_code == stock_code
        ).order_by(
            DQNTradingSignal.trade_date.desc()
        ).limit(limit).all()

        action_names = ["卖出", "持有", "买入"]
        predictions = []
        for signal in signals:
            predictions.append({
                "trade_date": signal.trade_date.isoformat() if signal.trade_date else None,
                "action": signal.action,
                "action_name": action_names[signal.action] if 0 <= signal.action < 3 else "未知",
                "confidence": float(signal.confidence) if signal.confidence else 0.0,
            })

        return {
            "success": True,
            "stock_code": stock_code,
            "predictions": predictions,
            "total": len(predictions),
        }

    except Exception as e:
        logger.exception(f"获取预测历史失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取预测历史失败：{e}")
