"""
新闻情感分析服务
==================

提供新闻数据获取和情感分析功能

功能：
1. 新闻数据获取（支持多个数据源）
2. 情感分析（基于规则和关键词）
3. 新闻聚合（按股票）
4. 情感趋势分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

import logging
import requests
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc

from app.models.news_sentiment import NewsArticle, NewsSentiment
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)


class NewsSentimentService:
    """新闻情感分析服务"""

    # 情感关键词字典
    POSITIVE_KEYWORDS = [
        '利好', '上涨', '增长', '突破', '创新高', '盈利', '业绩优异',
        '营收增长', '订单增加', '市场份额提升', '超预期', '大幅增长',
        '积极', '强势', '看涨', '上涨', '创新高', '牛市', '复苏',
        '景气', '繁荣', '活跃', '领先', '优势', '机遇', '成功'
    ]

    NEGATIVE_KEYWORDS = [
        '利空', '下跌', '亏损', '暴跌', '业绩下滑', '营收下降',
        '订单减少', '市场份额下降', '低于预期', '大幅下跌',
        '消极', '弱势', '看跌', '下跌', '创新低', '熊市', '衰退',
        '萧条', '低迷', '落后', '劣势', '风险', '失败', '危机',
        '调查', '处罚', '诉讼', '违规', '丑闻', '警告', '下调'
    ]

    def __init__(self):
        """初始化服务"""
        logger.info("新闻情感分析服务初始化完成")

    async def analyze_sentiment(self, title: str, content: str) -> Dict:
        """
        分析新闻情感

        Args:
            title: 新闻标题
            content: 新闻内容

        Returns:
            情感分析结果
        """
        try:
            # 合并标题和内容
            text = f"{title} {content}"

            # 统计积极和消极关键词
            positive_count = sum(1 for kw in self.POSITIVE_KEYWORDS if kw in text)
            negative_count = sum(1 for kw in self.NEGATIVE_KEYWORDS if kw in text)

            # 计算情感分数
            total_keywords = positive_count + negative_count
            if total_keywords == 0:
                sentiment_score = 0.0
                sentiment_label = 'neutral'
                confidence = 0.5
            else:
                sentiment_score = (positive_count - negative_count) / total_keywords
                confidence = min(0.9, 0.5 + (total_keywords / 20))

                if sentiment_score > 0.2:
                    sentiment_label = 'positive'
                elif sentiment_score < -0.2:
                    sentiment_label = 'negative'
                else:
                    sentiment_label = 'neutral'

            # 提取关键词
            matched_keywords = []
            for kw in self.POSITIVE_KEYWORDS + self.NEGATIVE_KEYWORDS:
                if kw in text:
                    matched_keywords.append(kw)

            return {
                'sentiment_score': round(sentiment_score, 2),
                'sentiment_label': sentiment_label,
                'confidence': round(confidence, 2),
                'matched_keywords': ', '.join(matched_keywords[:10]),
                'positive_count': positive_count,
                'negative_count': negative_count
            }

        except Exception as e:
            logger.error(f"情感分析失败: {e}")
            return {
                'sentiment_score': 0.0,
                'sentiment_label': 'neutral',
                'confidence': 0.5,
                'matched_keywords': '',
                'positive_count': 0,
                'negative_count': 0
            }

    async def fetch_sina_news(self, stock_code: str, days: int = 7) -> List[Dict]:
        """
        获取新浪财经新闻（模拟）

        Args:
            stock_code: 股票代码
            days: 天数

        Returns:
            新闻列表
        """
        # 注意：这里需要实际的API接口
        # 暂时返回模拟数据作为占位符
        return []

    async def fetch_eastmoney_news(self, stock_code: str, days: int = 7) -> List[Dict]:
        """
        获取东方财富新闻（模拟）

        Args:
            stock_code: 股票代码
            days: 天数

        Returns:
            新闻列表
        """
        # 注意：这里需要实际的API接口
        return []

    async def fetch_aggregated_news(
        self,
        stock_code: str,
        days: int = 7,
        db: Session = None
    ) -> List[Dict]:
        """
        聚合多个数据源的新闻

        Args:
            stock_code: 股票代码
            days: 天数
            db: 数据库会话

        Returns:
            新闻列表
        """
        try:
            # 从多个数据源获取新闻
            # 注意：这里应该并行请求多个API
            all_news = []

            # 模拟数据（实际应该调用真实的API）
            # 模拟一些新闻数据用于测试
            today = date.today()
            for i in range(min(10, days // 3)):
                mock_date = today - timedelta(days=i)
                # 随机生成一些模拟新闻
                is_positive = i % 3 != 0  # 1/3是负面
                news = {
                    'title': f'股票{stock_code} {"利好" if is_positive else "业绩波动"}公告发布',
                    'content': f'{"公司表现优异" if is_positive else "业绩有所下滑"}，符合市场预期',
                    'url': f'https://example.com/news/{stock_code}/{i}',
                    'source': 'mock',
                    'publish_time': mock_date.isoformat()
                }
                all_news.append(news)

            return all_news

        except Exception as e:
            logger.error(f"聚合新闻失败: {e}")
            return []

    async def save_news_with_sentiment(
        self,
        news_list: List[Dict],
        db: Session = None
    ) -> Dict:
        """
        保存新闻并进行情感分析

        Args:
            news_list: 新闻列表
            db: 数据库会话

        Returns:
            保存结果
        """
        try:
            db = SessionLocal()
            saved_count = 0

            for news_item in news_list:
                # 检查是否已存在
                existing = db.query(NewsArticle).filter(
                    NewsArticle.url == news_item['url']
                ).first()

                if existing:
                    continue

                # 情感分析
                sentiment = await self.analyze_sentiment(
                    news_item['title'],
                    news_item['content']
                )

                # 保存新闻
                article = NewsArticle(
                    stock_code=news_item.get('stock_code', ''),
                    stock_name=news_item.get('stock_name', ''),
                    title=news_item['title'],
                    content=news_item['content'],
                    url=news_item['url'],
                    source=news_item['source'],
                    publish_time=datetime.fromisoformat(news_item['publish_time'])
                )
                db.add(article)

                # 保存情感分析
                sentiment_record = NewsSentiment(
                    article_id=article.id,
                    sentiment_score=sentiment['sentiment_score'],
                    sentiment_label=sentiment['sentiment_label'],
                    confidence=sentiment['confidence'],
                    sentiment_keywords=sentiment['matched_keywords'],
                    created_at=datetime.now()
                )
                db.add(sentiment_record)

                saved_count += 1

            db.commit()
            db.close()

            logger.info(f"保存了{saved_count}条新闻及情感分析")

            return {
                'status': 'success',
                'saved_count': saved_count
            }

        except Exception as e:
            logger.error(f"保存新闻失败: {e}")
            if 'db' in locals():
                db.rollback()
            return {
                'status': 'failed',
                'error': str(e)
            }

    async def get_sentiment_trend(
        self,
        stock_code: str,
        days: int = 30,
        db: Session = None
    ) -> Dict:
        """
        获取情感趋势

        Args:
            stock_code: 股票代码
            days: 天数
            db: 数据库会话

        Returns:
            情感趋势数据
        """
        try:
            db = SessionLocal()

            # 查询最近的情感分析
            cutoff_date = date.today() - timedelta(days=days)

            sentiments = db.query(
                NewsSentiment.article_id,
                NewsArticle.stock_code == stock_code
            ).join(NewsArticle).filter(
                NewsArticle.publish_time >= cutoff_date
            ).order_by(NewsArticle.publish_time.desc()).limit(90).all()

            if not sentiments:
                return {
                    'dates': [],
                    'positive_scores': [],
                    'negative_scores': [],
                    'average_score': 0.0
                }

            # 按日期分组计算平均情感分数
            from collections import defaultdict
            date_scores = defaultdict(list)

            for s in sentiments:
                article_date = s.article.publish_time.date() if s.article else None
                date_scores[article_date].append(s.sentiment_score)

            dates = sorted(date_scores.keys(), reverse=True)
            positive_scores = [np.mean(date_scores[d]) for d in dates]
            negative_scores = [np.mean(date_scores[d]) for d in dates]

            # 计算移动平均
            def moving_average(data, window):
                return [
                    sum(data[i:i+window]) / window
                    for i in range(len(data) - window + 1)
                ]

            ma_positive = moving_average(positive_scores, 5) if len(positive_scores) > 5 else positive_scores
            ma_negative = moving_average(negative_scores, 5) if len(negative_scores) > 5 else negative_scores

            db.close()

            return {
                'dates': [d.isoformat() for d in dates],
                'positive_scores': positive_scores,
                'negative_scores': negative_scores,
                'ma_positive': ma_positive,
                'ma_negative': ma_negative,
                'average_score': sum(s.sentiment_score for s in sentiments) / len(sentiments)
            }

        except Exception as e:
            logger.error(f"获取情感趋势失败: {e}")
            return {
                'dates': [],
                'positive_scores': [],
                'negative_scores': [],
                'average_score': 0.0
            }

    async def get_news_with_sentiment(
        self,
        stock_code: str,
        days: int = 7,
        db: Session = None
    ) -> Dict:
        """
        获取新闻和情感分析

        Args:
            stock_code: 股票代码
            days: 天数
            db: 数据库会话

        Returns:
            新闻列表
        """
        try:
            db = SessionLocal()

            # 聚合新闻
            news_list = await self.fetch_aggregated_news(
                stock_code=stock_code,
                days=days,
                db=db
            )

            # 查询对应的情感分析
            article_ids = [n.get('id') for n in news_list]
            sentiments = db.query(NewsSentiment).filter(
                NewsSentiment.article_id.in_(article_ids)
            ).all()

            # 构建结果
            sentiment_dict = {s.article_id: s for s in sentiments}

            result = []
            for news_item in news_list:
                sentiment = sentiment_dict.get(news_item.get('id', None))
                result.append({
                    **news_item,
                    'sentiment_score': sentiment.sentiment_score if sentiment else None,
                    'sentiment_label': sentiment.sentiment_label if sentiment else None,
                    'sentiment_keywords': sentiment.sentiment_keywords if sentiment else None
                })

            db.close()

            return {
                'status': 'success',
                'news_count': len(result),
                'results': result
            }

        except Exception as e:
            logger.error(f"获取新闻失败: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }


# 全局服务实例
news_sentiment_service = NewsSentimentService()
