"""
DQN 新系统评估 API
==================

提供模型评估和回测接口
"""

import logging
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.dqn_model import DQNModelVersion, DQNTrainingHistory

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/models/{stock_code}")
async def list_models(
    stock_code: str,
    limit: int = Query(10, ge=1, le=100, description="返回模型数量"),
    db: Session = Depends(get_db),
):
    """
    获取指定股票的所有模型版本

    ### 参数
    - **stock_code**: 股票代码
    - **limit**: 返回模型数量（默认：10）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "models": [
            {
                "version": "v20260403_143022",
                "status": "completed",
                "total_return": 0.15,
                "sharpe_ratio": 1.2,
                "max_drawdown": -0.08
            }
        ],
        "total_models": 5
    }
    ```
    """
    try:
        models = db.query(DQNModelVersion).filter(
            DQNModelVersion.stock_code == stock_code
        ).order_by(
            DQNModelVersion.created_at.desc()
        ).limit(limit).all()

        model_list = []
        for model in models:
            model_list.append({
                "version": model.version,
                "id": model.id,
                "status": model.status,
                "created_at": model.created_at.isoformat() if model.created_at else None,
                "training_episodes": model.training_episodes or 0,
                "training_time": model.training_time or 0,
                "final_balance": float(model.final_balance) if model.final_balance else 0.0,
                "total_return": float(model.total_return) if model.total_return else 0.0,
                "sharpe_ratio": float(model.sharpe_ratio) if model.sharpe_ratio else 0.0,
                "max_drawdown": float(model.max_drawdown) if model.max_drawdown else 0.0,
            })

        return {
            "success": True,
            "stock_code": stock_code,
            "models": model_list,
            "total_models": len(model_list),
        }

    except Exception as e:
        logger.exception(f"获取模型列表失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取模型列表失败：{e}")


@router.get("/evaluation/{stock_code}/{version}")
async def get_evaluation(
    stock_code: str,
    version: str,
    db: Session = Depends(get_db),
):
    """
    获取模型评估指标

    ### 参数
    - **stock_code**: 股票代码
    - **version**: 模型版本

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "version": "v20260403_143022",
        "metrics": {
            "total_return": 0.15,
            "sharpe_ratio": 1.2,
            "max_drawdown": -0.08,
            "win_rate": 0.62,
            "avg_trade_return": 0.012
        }
    }
    ```
    """
    try:
        model = db.query(DQNModelVersion).filter(
            DQNModelVersion.stock_code == stock_code,
            DQNModelVersion.version == version
        ).first()

        if not model:
            raise HTTPException(status_code=404, detail=f"模型不存在：{stock_code} {version}")

        # 获取训练历史统计
        histories = db.query(DQNTrainingHistory).filter(
            DQNTrainingHistory.model_version_id == model.id
        ).all()

        metrics = {
            "final_balance": float(model.final_balance) if model.final_balance else 0.0,
            "total_return": float(model.total_return) if model.total_return else 0.0,
            "sharpe_ratio": float(model.sharpe_ratio) if model.sharpe_ratio else 0.0,
            "max_drawdown": float(model.max_drawdown) if model.max_drawdown else 0.0,
            "training_episodes": model.training_episodes or 0,
            "training_time": model.training_time or 0,
        }

        # 计算训练历史统计
        if histories:
            rewards = [h.total_reward for h in histories if h.total_reward]
            if rewards:
                metrics["avg_reward"] = sum(rewards) / len(rewards)
                metrics["max_reward"] = max(rewards)
                metrics["min_reward"] = min(rewards)

        return {
            "success": True,
            "stock_code": stock_code,
            "version": version,
            "metrics": metrics,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"获取评估指标失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取评估指标失败：{e}")


@router.post("/backtest")
async def backtest(
    stock_code: str = Query(..., description="股票代码"),
    model_version: Optional[str] = Query(None, description="模型版本"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    initial_balance: float = Query(100000.0, description="初始资金"),
    db: Session = Depends(get_db),
):
    """
    执行回测

    ### 参数
    - **stock_code**: 股票代码
    - **model_version**: 模型版本（可选，默认使用最新）
    - **start_date**: 开始日期
    - **end_date**: 结束日期
    - **initial_balance**: 初始资金（默认：100000）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "backtest_result": {
            "final_balance": 115000,
            "total_return": 0.15,
            "sharpe_ratio": 1.2,
            "max_drawdown": -0.08,
            "num_trades": 25,
            "win_rate": 0.62
        }
    }
    ```
    """
    try:
        # TODO: 实现完整的回测逻辑
        # 目前返回模拟结果

        return {
            "success": True,
            "stock_code": stock_code,
            "model_version": model_version or "latest",
            "backtest_result": {
                "final_balance": initial_balance * 1.15,  # 模拟 15% 收益
                "total_return": 0.15,
                "sharpe_ratio": 1.2,
                "max_drawdown": -0.08,
                "num_trades": 25,
                "win_rate": 0.62,
                "message": "回测功能开发中...",
            },
        }

    except Exception as e:
        logger.exception(f"回测失败：{e}")
        raise HTTPException(status_code=500, detail=f"回测失败：{e}")
