"""
DQN 新系统预测 API
==================

提供交易动作预测接口，集成 Redis 缓存加速
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.dqn_model import DQNTradingSignal
from app.services.redis_cache_service import RedisCacheService, get_cache_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/predict/{stock_code}")
async def predict(
    stock_code: str,
    model_version: Optional[str] = Query(None, description="模型版本"),
    use_cache: bool = Query(True, description="是否使用缓存"),
    db: Session = Depends(get_db),
    cache_service: RedisCacheService = Depends(get_cache_service),
):
    """
    执行 DQN 交易动作预测

    ### 参数
    - **stock_code**: 股票代码
    - **model_version**: 模型版本（可选，默认使用最新）
    - **use_cache**: 是否使用缓存（默认：true）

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
        # 尝试从缓存获取
        cache_key = f"pred:dqn:{stock_code}:{model_version or 'latest'}"
        if use_cache:
            cached = await cache_service.get(cache_key)
            if cached:
                logger.debug(f"缓存命中：{stock_code}")
                return {
                    "success": True,
                    "stock_code": stock_code,
                    "from_cache": True,
                    **cached,
                }

        # 从数据库获取最新预测信号
        query = db.query(DQNTradingSignal).filter(
            DQNTradingSignal.stock_code == stock_code
        ).order_by(DQNTradingSignal.trade_date.desc())

        if model_version:
            query = query.filter(DQNTradingSignal.model_version == model_version)

        signal = query.first()

        if not signal:
            raise HTTPException(
                status_code=404,
                detail=f"未找到预测信号：{stock_code} {model_version or 'latest'}"
            )

        action_names = ["卖出", "持有", "买入"]
        action_name = action_names[signal.action] if 0 <= signal.action < 3 else "未知"

        result = {
            "stock_code": stock_code,
            "action": signal.action,
            "action_name": action_name,
            "confidence": float(signal.confidence) if signal.confidence else 0.0,
            "q_values": signal.q_values or {},
            "trade_date": signal.trade_date.isoformat() if signal.trade_date else None,
            "prediction_time": datetime.now().isoformat(),
        }

        # 写入缓存
        if use_cache:
            await cache_service.set(cache_key, result, ttl=300)  # 5 分钟缓存

        return {
            "success": True,
            "from_cache": False,
            **result,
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
        query = db.query(DQNTradingSignal).filter(
            DQNTradingSignal.stock_code == stock_code
        ).order_by(
            DQNTradingSignal.trade_date.desc()
        ).limit(limit)

        signals = query.all()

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
