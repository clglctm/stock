"""
新闻情感分析API
==================

提供新闻数据获取和情感分析相关的API端点

功能：
1. 获取新闻数据（AkShare 真实数据）
2. 情感分析（关键词 + LLM）
3. 情感趋势

作者: 股票分析大师团队
版本: v2.0
更新时间: 2026-03-28
"""

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.database import get_db
from app.services.news_sentiment_service import news_sentiment_service

router = APIRouter(prefix="/news-sentiment", tags=["新闻情感分析"])


# ==================== 请求/响应模型 ====================

class NewsFetchRequest(BaseModel):
    """新闻获取请求"""
    stock_code: str = Field(..., description="股票代码")
    days: int = Field(7, ge=1, le=90, description="天数")
    use_llm: bool = Field(False, description="是否使用 LLM 分析")


class AnalyzeRequest(BaseModel):
    """单条新闻分析请求"""
    news_id: int = Field(..., description="新闻 ID")
    use_llm: bool = Field(True, description="是否使用 LLM 分析")


class SentimentResponse(BaseModel):
    """情感分析响应"""
    id: int
    stock_code: str
    stock_name: Optional[str] = None
    title: str
    content: str
    source: str
    publish_time: Optional[str] = None
    sentiment_score: float
    sentiment_label: str
    confidence: float
    impact_level: Optional[str] = "medium"
    impact_duration: Optional[str] = "short"
    key_factors: Optional[List[str]] = []
    reasoning: Optional[str] = None
    analyzed_by: Optional[str] = "keyword"


class TrendResponse(BaseModel):
    """情感趋势响应"""
    trends: List[Dict[str, Any]]
    average_score: float
    total_news: int


# ==================== API 端点 ====================

@router.post("/fetch")
async def fetch_news(
    request: NewsFetchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict:
    """
    获取并保存新闻数据

    使用 AkShare 获取真实新闻数据，并进行情感分析。

    Args:
        request: 包含 stock_code, days, use_llm
        background_tasks: 后台任务
        db: 数据库会话

    Returns:
        保存结果
    """
    try:
        # 获取新闻
        news_list = await news_sentiment_service.fetch_stock_news(
            stock_code=request.stock_code,
            days=request.days
        )

        if not news_list:
            return {
                'success': True,
                'message': '未获取到新新闻',
                'saved_count': 0,
                'news_list': []
            }

        # 保存并分析
        result = await news_sentiment_service.save_news_with_sentiment(
            news_list=news_list,
            db=db,
            use_llm=request.use_llm
        )

        return {
            'success': True,
            'message': f"获取并保存了 {result['saved_count']} 条新闻",
            'saved_count': result['saved_count'],
            'llm_analyzed_count': result.get('llm_analyzed_count', 0),
            'news_list': [
                {
                    'title': n.get('title'),
                    'source': n.get('source'),
                    'publish_time': n.get('publish_time').isoformat() if isinstance(n.get('publish_time'), datetime) else n.get('publish_time')
                }
                for n in news_list[:10]
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取新闻失败: {str(e)}")


@router.get("/list")
async def get_news_list(
    stock_code: Optional[str] = Query(None, description="股票代码（可选）"),
    days: int = Query(7, ge=1, le=90, description="天数"),
    limit: int = Query(50, ge=1, le=200, description="返回数量限制"),
    db: Session = Depends(get_db)
) -> Dict:
    """
    获取新闻列表

    Args:
        stock_code: 股票代码（可选，不传则获取所有）
        days: 天数
        limit: 返回数量限制
        db: 数据库会话

    Returns:
        新闻列表及情感分析
    """
    try:
        result = await news_sentiment_service.get_news_with_sentiment(
            stock_code=stock_code,
            days=days,
            db=db,
            limit=limit
        )

        # 计算统计信息
        news_list = result.get('results', [])
        if news_list:
            positive = sum(1 for n in news_list if n.get('sentiment_label') == 'positive')
            negative = sum(1 for n in news_list if n.get('sentiment_label') == 'negative')
            neutral = sum(1 for n in news_list if n.get('sentiment_label') == 'neutral')

            result['stats'] = {
                'total': len(news_list),
                'positive': positive,
                'negative': negative,
                'neutral': neutral,
                'positive_rate': round(positive / len(news_list) * 100, 1) if news_list else 0,
                'negative_rate': round(negative / len(news_list) * 100, 1) if news_list else 0
            }

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取新闻列表失败: {str(e)}")


@router.get("/trend")
async def get_sentiment_trend(
    stock_code: str = Query(..., description="股票代码"),
    days: int = Query(30, ge=7, le=90, description="天数"),
    db: Session = Depends(get_db)
) -> Dict:
    """
    获取情感趋势

    返回指定股票的情感趋势数据，用于绘制趋势图。

    Args:
        stock_code: 股票代码
        days: 天数
        db: 数据库会话

    Returns:
        趋势数据
    """
    try:
        result = await news_sentiment_service.get_sentiment_trend(
            stock_code=stock_code,
            days=days,
            db=db
        )

        return {
            'success': True,
            'stock_code': stock_code,
            **result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取趋势失败: {str(e)}")


@router.post("/analyze")
async def analyze_single_news(
    request: AnalyzeRequest,
    db: Session = Depends(get_db)
) -> Dict:
    """
    对单条新闻进行深度分析

    使用 LLM 对指定新闻进行深度情感分析。

    Args:
        request: 包含 news_id, use_llm
        db: 数据库会话

    Returns:
        分析结果
    """
    try:
        result = await news_sentiment_service.analyze_single_news(
            news_id=request.news_id,
            use_llm=request.use_llm,
            db=db
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.get("/sources")
async def get_available_sources() -> Dict:
    """
    获取可用的数据源

    返回支持的新闻数据源及其状态。

    Returns:
        数据源列表
    """
    return {
        'success': True,
        'sources': [
            {
                'id': 'akshare',
                'name': 'AkShare 数据源',
                'description': '通过 AkShare 获取东方财富、新浪财经新闻',
                'status': 'active',
                'features': ['个股新闻', '市场新闻', '关键词搜索']
            },
            {
                'id': 'eastmoney',
                'name': '东方财富',
                'description': '通过 AkShare 获取东方财富新闻',
                'status': 'active',
                'features': ['个股新闻', '研报']
            },
            {
                'id': 'sina',
                'name': '新浪财经',
                'description': '通过 AkShare 获取新浪财经新闻',
                'status': 'active',
                'features': ['个股新闻', '公告']
            }
        ],
        'analyzers': [
            {
                'id': 'keyword',
                'name': '关键词分析',
                'description': '基于预定义关键词的快速情感分析',
                'status': 'active',
                'speed': 'fast',
                'accuracy': 'medium'
            },
            {
                'id': 'llm',
                'name': 'LLM 深度分析',
                'description': '使用 DeepSeek/QWEN 进行深度情感分析',
                'status': 'active',
                'speed': 'slow',
                'accuracy': 'high',
                'features': ['情感分析', '影响程度', '影响时长', '关键因素提取']
            }
        ]
    }


@router.get("/summary")
async def get_sentiment_summary(
    stock_code: str = Query(..., description="股票代码"),
    days: int = Query(7, ge=1, le=30, description="天数"),
    db: Session = Depends(get_db)
) -> Dict:
    """
    获取情感分析汇总

    返回指定股票的情感分析汇总信息。

    Args:
        stock_code: 股票代码
        days: 天数
        db: 数据库会话

    Returns:
        汇总信息
    """
    try:
        # 获取新闻列表
        result = await news_sentiment_service.get_news_with_sentiment(
            stock_code=stock_code,
            days=days,
            db=db,
            limit=100
        )

        news_list = result.get('results', [])

        if not news_list:
            return {
                'success': True,
                'stock_code': stock_code,
                'message': '暂无新闻数据',
                'total_news': 0
            }

        # 计算汇总统计
        scores = [n['sentiment_score'] for n in news_list]
        positive = sum(1 for n in news_list if n['sentiment_label'] == 'positive')
        negative = sum(1 for n in news_list if n['sentiment_label'] == 'negative')
        neutral = sum(1 for n in news_list if n['sentiment_label'] == 'neutral')

        high_impact = sum(1 for n in news_list if n.get('impact_level') == 'high')
        llm_analyzed = sum(1 for n in news_list if n.get('analyzed_by') == 'llm')

        # 计算平均分
        avg_score = sum(scores) / len(scores) if scores else 0

        # 提取关键因素
        all_factors = []
        for n in news_list:
            factors = n.get('key_factors', [])
            if factors:
                all_factors.extend(factors)

        # 统计关键因素频率
        from collections import Counter
        factor_counts = Counter(all_factors)
        top_factors = [{'factor': f, 'count': c} for f, c in factor_counts.most_common(10)]

        return {
            'success': True,
            'stock_code': stock_code,
            'period_days': days,
            'total_news': len(news_list),
            'sentiment_distribution': {
                'positive': positive,
                'negative': negative,
                'neutral': neutral,
                'positive_rate': round(positive / len(news_list) * 100, 1),
                'negative_rate': round(negative / len(news_list) * 100, 1),
                'neutral_rate': round(neutral / len(news_list) * 100, 1)
            },
            'average_score': round(avg_score, 2),
            'sentiment_trend': 'positive' if avg_score > 0.2 else ('negative' if avg_score < -0.2 else 'neutral'),
            'high_impact_count': high_impact,
            'llm_analyzed_count': llm_analyzed,
            'top_factors': top_factors,
            'latest_news': [
                {
                    'title': n['title'],
                    'sentiment_label': n['sentiment_label'],
                    'publish_time': n['publish_time']
                }
                for n in news_list[:5]
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取汇总失败: {str(e)}")
