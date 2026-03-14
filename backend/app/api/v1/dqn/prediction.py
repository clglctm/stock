"""
DQN预测API
==========
提供DQN交易动作预测相关的API端点
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime

from app.core.database import get_db
from app.schemas.dqn_schema import (
    PredictionRequest,
    PredictionResponse,
    PredictionHistoryResponse,
    PredictionHistoryItem,
)
from app.services.dqn.dqn_service import DQNService
from app.models.dqn_model import DQNTradingSignal

logger = logging.getLogger(__name__)

router = APIRouter()


def get_dqn_service(db: Session = Depends(get_db)) -> DQNService:
    """获取DQN服务实例"""
    return DQNService(db=db)


@router.post("/prediction/predict", response_model=PredictionResponse)
async def predict_action(
    request: PredictionRequest,
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """
    预测交易动作
    
    根据当前市场状态，使用DQN模型预测最优交易动作（买入/持有/卖出）
    """
    try:
        logger.info(f"收到预测请求: {request.stock_code}, version={request.model_version}")
        
        result = await dqn_service.predict_action(
            stock_code=request.stock_code,
            model_version=request.model_version
        )
        
        return PredictionResponse(**result)
        
    except ValueError as e:
        logger.error(f"预测请求参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"预测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@router.get("/prediction/latest/{stock_code}", response_model=PredictionResponse)
async def get_latest_prediction(
    stock_code: str,
    dqn_service: DQNService = Depends(get_dqn_service)
):
    """
    获取最新的预测结果
    
    从数据库 dqn_trading_signals 表中读取该股票的最新预测结果
    """
    try:
        logger.info(f"获取最新预测结果: {stock_code}")
        
        result = await dqn_service.get_latest_prediction(stock_code=stock_code)
        
        if not result.get("success"):
            # 如果没有数据，返回404
            raise HTTPException(
                status_code=404,
                detail=result.get("error", "没有找到预测结果")
            )
        
        return PredictionResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取最新预测结果失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取最新预测结果失败: {str(e)}")


@router.get("/prediction/history/{stock_code}", response_model=PredictionHistoryResponse)
async def get_prediction_history(
    stock_code: str,
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
    limit: int = Query(100, description="返回记录数限制", ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """获取历史预测信号"""
    try:
        query = db.query(DQNTradingSignal).filter(
            DQNTradingSignal.stock_code == stock_code
        )
        
        if start_date:
            query = query.filter(DQNTradingSignal.trade_date >= start_date)
        if end_date:
            query = query.filter(DQNTradingSignal.trade_date <= end_date)
        
        signals = query.order_by(DQNTradingSignal.trade_date.desc()).limit(limit).all()
        
        signal_items = []
        for signal in signals:
            action_names = ["卖出", "持有", "买入"]
            signal_items.append(PredictionHistoryItem(
                id=signal.id,
                stock_code=signal.stock_code,
                trade_date=signal.trade_date.isoformat() if signal.trade_date else "",
                action=signal.action,
                action_name=action_names[signal.action] if 0 <= signal.action < 3 else "未知",
                q_values=signal.q_values or {},
                confidence=float(signal.confidence) if signal.confidence else 0.0,
                created_at=signal.created_at.isoformat() if signal.created_at else "",
            ))
        
        return PredictionHistoryResponse(
            success=True,
            stock_code=stock_code,
            signals=signal_items,
            total=len(signal_items)
        )
        
    except Exception as e:
        logger.error(f"获取预测历史失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取预测历史失败: {str(e)}")

