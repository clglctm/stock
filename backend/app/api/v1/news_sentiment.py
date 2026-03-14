"""
新闻情感分析API
==================

提供新闻数据获取和情感分析相关的API端点

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Optional

from app.core.database import get_db
from app.services.news_sentiment_service import news_sentiment_service
from pydantic import BaseModel

router = APIRouter(prefix="/news-sentiment", tags=["新闻情感分析"])


class NewsRequest(BaseModel):
    """新闻请求模型"""
    stock_code: str
    days: int = 7


@router.post("/fetch")
async def fetch_news(
    request: NewsRequest,
    db: Session = Depends(get_db)
) -> Dict:
    """
    获取并保存新闻数据

    Returns:
        保存结果
    """
    try:
        news_list = await news_sentiment_service.fetch_aggregated_news(
            stock_code=request.stock_code,
            days=request.days,
            db=db
        )

        result = await news_sentiment_service.save_news_with_sentiment(
            news_list=news_list,
            db=db
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取新闻失败: {str(e)}")


@router.get("/list")
async def get_news_list(
    stock_code: str = Query(..., description="股票代码"),
    days: int = Query(7, description="天数"),
    db: Session = Depends(get_db)
) -> Dict:
    """
    获取新闻列表

    Returns:
        新闻列表
    """
    try:
        result = await news_sentiment_service.get_news_with_sentiment(
            stock_code=stock_code,
            days=days,
            db=db
        )
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取新闻列表失败: {str(e)}")


@router.get("/trend")
async def get_sentiment_trend(
    stock_code: str = Query(..., description="股票代码"),
    days: int = Query(30, description="天数"),
    db: Session = Depends(get_db)
) -> Dict:
    """
    获取情感趋势

    Returns:
        趋势数据
    """
    try:
        result = await news_sentiment_service.get_sentiment_trend(
            stock_code=stock_code,
            days=days,
            db=db
        )
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取趋势失败: {str(e)}")


@router.get("/sources")
async def get_available_sources() -> Dict:
    """
    获取可用的数据源

    Returns:
        数据源列表
    """
    return {
        'status': 'success',
        'sources': [
            {
                'id': 'sina',
                'name': '新浪财经',
                'description': '提供股票相关新闻和公告',
                'status': 'pending',  # 需要实际API接入
                'url': 'https://finance.sina.com.cn'
            },
            {
                'id': 'eastmoney',
                'name': '东方财富',
                'description': '提供股票新闻、研报和公告',
                'status': 'pending',  # 需要实际API接入
                'url': 'https://www.eastmoney.com'
            },
            {
                'id': 'tencent',
                'name': '腾讯财经',
                'description': '提供股票资讯和行情',
                'status': 'pending',  # 需要实际API接入
                'url': 'https://stockapp.finance.qq.com'
            },
            {
                'id': 'tonghuashun',
                'name': '同花顺',
                'description': '提供股票资讯和公告',
                'status': 'pending',  # 需要实际API接入
                'url': 'https://www.10jqka.com.cn'
            }
        ]
    }
