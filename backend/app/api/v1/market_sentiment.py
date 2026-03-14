"""
市场情绪量化评分API端点
====================
提供市场情绪量化评分相关的API接口
"""

import logging
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, date

from app.core.database import get_db
from app.services.market_sentiment_service import MarketSentimentService
from app.schemas.stock import ApiResponse, MetaInfo
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter(tags=["市场情绪评分"])


@router.get("/sentiment-score", response_model=ApiResponse)
async def get_sentiment_score(
    target_date: Optional[str] = Query(None, description="目标日期，格式YYYY-MM-DD，默认最新交易日"),
    db: Session = Depends(get_db)
):
    """
    获取市场情绪评分
    
    Args:
        target_date: 目标日期，格式YYYY-MM-DD，默认最新交易日
        db: 数据库会话
        
    Returns:
        市场情绪评分数据
    """
    try:
        logger.info(f"获取市场情绪评分请求: target_date={target_date}")
        
        # 解析日期
        trade_date = None
        if target_date:
            try:
                trade_date = datetime.strptime(target_date, '%Y-%m-%d').date()
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"日期格式错误，应为YYYY-MM-DD: {target_date}"
                )
        
        # 创建服务实例
        service = MarketSentimentService(db)
        
        # 计算情绪评分
        result = await service.calculate_sentiment_score(trade_date)
        
        return build_api_response(
            data=result,
            message="市场情绪评分获取成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取市场情绪评分失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取市场情绪评分失败: {str(e)}"
        )


@router.get("/sentiment-history", response_model=ApiResponse)
async def get_sentiment_history(
    start_date: Optional[str] = Query(None, description="开始日期，格式YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期，格式YYYY-MM-DD"),
    limit: int = Query(100, ge=1, le=1000, description="返回记录数限制"),
    db: Session = Depends(get_db)
):
    """
    获取历史情绪得分
    
    Args:
        start_date: 开始日期，格式YYYY-MM-DD
        end_date: 结束日期，格式YYYY-MM-DD
        limit: 返回记录数限制
        db: 数据库会话
        
    Returns:
        历史情绪得分列表
    """
    try:
        logger.info(f"获取历史情绪得分请求: start_date={start_date}, end_date={end_date}, limit={limit}")
        
        from app.models.market_sentiment import MarketSentimentScore
        from sqlalchemy import and_
        
        # 构建查询
        query = db.query(MarketSentimentScore)
        
        # 添加日期过滤
        if start_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                query = query.filter(MarketSentimentScore.trade_date >= start)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"开始日期格式错误，应为YYYY-MM-DD: {start_date}"
                )
        
        if end_date:
            try:
                end = datetime.strptime(end_date, '%Y-%m-%d').date()
                query = query.filter(MarketSentimentScore.trade_date <= end)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"结束日期格式错误，应为YYYY-MM-DD: {end_date}"
                )
        
        # 排序和限制
        records = query.order_by(MarketSentimentScore.trade_date.desc()).limit(limit).all()
        
        # 转换为字典列表
        history_data = [record.to_dict() for record in records]
        
        return build_api_response(
            data={
                'history': history_data,
                'total': len(history_data)
            },
            message=f"成功获取 {len(history_data)} 条历史情绪得分记录"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取历史情绪得分失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"获取历史情绪得分失败: {str(e)}"
        )

