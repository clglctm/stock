"""
DQN 新系统训练 API
==================

提供简化的训练接口，集成 Redis 缓存和向量化数据服务
"""

import logging
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.dqn_market_data_service import DQNMarketDataService, get_dqn_market_data_service
from app.services.redis_cache_service import RedisCacheService, get_cache_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/train")
async def train(
    stock_code: str = Query(..., description="股票代码"),
    stock_name: Optional[str] = Query(None, description="股票名称"),
    period: str = Query("daily", description="数据周期 (daily/weekly/monthly)"),
    sequence_length: int = Query(60, description="序列长度"),
    train_ratio: float = Query(0.8, description="训练集比例"),
    use_cache: bool = Query(True, description="是否使用缓存"),
    db: Session = Depends(get_db),
    cache_service: RedisCacheService = Depends(get_cache_service),
    data_service: DQNMarketDataService = Depends(get_dqn_market_data_service),
):
    """
    执行 DQN 训练

    ### 参数
    - **stock_code**: 股票代码（必填）
    - **stock_name**: 股票名称（可选）
    - **period**: 数据周期（默认：daily）
    - **sequence_length**: 序列长度（默认：60）
    - **train_ratio**: 训练集比例（默认：0.8）
    - **use_cache**: 是否使用缓存（默认：true）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "train_size": 320,
        "feature_count": 5,
        "message": "数据准备完成，开始训练..."
    }
    ```
    """
    try:
        logger.info(f"开始 DQN 训练：{stock_code}")

        # 准备训练数据
        X_train, y_train, metadata = data_service.prepare_training_data(
            stock_code=stock_code,
            period=period,
            sequence_length=sequence_length,
            train_ratio=train_ratio,
            use_cache=use_cache,
        )

        if X_train is None or y_train is None:
            raise HTTPException(
                status_code=400,
                detail=f"数据准备失败：数据不足或特征计算错误"
            )

        # TODO: 集成实际训练逻辑
        # 目前返回数据准备结果
        return {
            "success": True,
            "stock_code": stock_code,
            "stock_name": stock_name,
            "train_size": int(len(X_train)),
            "feature_count": int(metadata.get('feature_count', 0)),
            "features": ['returns', 'log_returns', 'volatility', 'volume_ratio', 'price_range'],
            "message": "数据准备完成，训练逻辑开发中...",
            "metadata": metadata,
        }

    except ValueError as e:
        logger.error(f"训练参数错误：{e}")
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"训练失败：{e}")
        raise HTTPException(status_code=500, detail=f"训练失败：{e}")


@router.get("/data-summary/{stock_code}")
async def get_data_summary(
    stock_code: str,
    period: str = Query("daily", description="数据周期"),
    db: Session = Depends(get_db),
    data_service: DQNMarketDataService = Depends(get_dqn_market_data_service),
):
    """
    获取数据摘要

    ### 参数
    - **stock_code**: 股票代码
    - **period**: 数据周期（默认：daily）

    ### 返回
    ```json
    {
        "success": true,
        "stock_code": "000001",
        "total_records": 500,
        "date_range": {"start": "2024-01-01", "end": "2026-04-03"},
        "price_stats": {"current": 15.23, "min": 10.5, "max": 20.1, "avg": 15.8},
        "volatility": 0.023
    }
    ```
    """
    try:
        summary = await data_service.get_data_summary(stock_code, period)

        if not summary:
            raise HTTPException(status_code=404, detail="未找到数据")

        return {
            "success": True,
            **summary,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"获取数据摘要失败：{e}")
        raise HTTPException(status_code=500, detail=f"获取数据摘要失败：{e}")
