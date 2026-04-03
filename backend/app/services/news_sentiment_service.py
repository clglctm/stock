"""
新闻情感分析服务
==================

提供新闻数据获取和情感分析功能

功能：
1. 新闻数据获取（AkShare 真实数据）
2. 情感分析（关键词 + LLM 混合策略）
3. 新闻聚合（按股票）
4. 情感趋势分析

作者: 股票分析大师团队
版本: v2.0
更新时间: 2026-03-28
"""

import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Any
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
        '积极', '强势', '看涨', '牛市', '复苏', '景气', '繁荣', '领先',
        '优势', '机遇', '成功', '分红', '回购', '增持'
    ]

    NEGATIVE_KEYWORDS = [
        '利空', '下跌', '亏损', '暴跌', '业绩下滑', '营收下降',
        '订单减少', '市场份额下降', '低于预期', '大幅下跌',
        '消极', '弱势', '看跌', '创新低', '熊市', '衰退',
        '萧条', '低迷', '落后', '劣势', '风险', '失败', '危机',
        '调查', '处罚', '诉讼', '违规', '丑闻', '警告', '下调', '减持'
    ]

    def __init__(self):
        """初始化服务"""
        self._fetcher = None
        self._analyzer = None
        logger.info("新闻情感分析服务初始化完成")

    @property
    def fetcher(self):
        """延迟加载新闻获取服务"""
        if self._fetcher is None:
            from app.services.news_fetcher_service import news_fetcher_service
            self._fetcher = news_fetcher_service
        return self._fetcher

    @property
    def analyzer(self):
        """延迟加载 LLM 情感分析器"""
        if self._analyzer is None:
            from app.ai.news_sentiment_analyzer import news_sentiment_analyzer
            self._analyzer = news_sentiment_analyzer
        return self._analyzer

    async def analyze_sentiment(
        self,
        title: str,
        content: str,
        use_llm: bool = False,
        stock_code: str = "",
        stock_name: str = ""
    ) -> Dict:
        """
        分析新闻情感

        Args:
            title: 新闻标题
            content: 新闻内容
            use_llm: 是否使用 LLM 分析
            stock_code: 股票代码
            stock_name: 股票名称

        Returns:
            情感分析结果
        """
        try:
            if use_llm:
                # 使用 LLM 深度分析
                return await self.analyzer.analyze_with_fallback(
                    title=title,
                    content=content,
                    stock_code=stock_code,
                    stock_name=stock_name
                )
            else:
                # 使用关键词分析
                return await self._keyword_analyze(title, content)

        except Exception as e:
            logger.error(f"情感分析失败: {e}")
            return self._get_default_result()

    async def _keyword_analyze(self, title: str, content: str) -> Dict:
        """关键词情感分析"""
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
            confidence = 0.3
        else:
            sentiment_score = (positive_count - negative_count) / total_keywords
            confidence = min(0.7, 0.3 + (total_keywords / 20))

            if sentiment_score > 0.2:
                sentiment_label = 'positive'
            elif sentiment_score < -0.2:
                sentiment_label = 'negative'
            else:
                sentiment_label = 'neutral'

        # 提取匹配的关键词
        matched_keywords = []
        for kw in self.POSITIVE_KEYWORDS + self.NEGATIVE_KEYWORDS:
            if kw in text:
                matched_keywords.append(kw)

        # 根据情感强度判断影响程度
        if abs(sentiment_score) > 0.5:
            impact_level = 'high'
        elif abs(sentiment_score) > 0.3:
            impact_level = 'medium'
        else:
            impact_level = 'low'

        return {
            'sentiment_score': round(sentiment_score, 2),
            'sentiment_label': sentiment_label,
            'confidence': round(confidence, 2),
            'impact_level': impact_level,
            'impact_duration': 'short',
            'key_factors': matched_keywords[:5],
            'reasoning': f"基于关键词分析，匹配到 {total_keywords} 个情感关键词",
            'matched_keywords': ', '.join(matched_keywords[:10]),
            'positive_count': positive_count,
            'negative_count': negative_count,
            'analyzed_by': 'keyword'
        }

    async def fetch_stock_news(
        self,
        stock_code: str,
        days: int = 7,
        sources: List[str] = None
    ) -> List[Dict]:
        """
        获取股票相关新闻（使用 AkShare 真实数据）

        Args:
            stock_code: 股票代码
            days: 天数
            sources: 数据源列表

        Returns:
            新闻列表
        """
        try:
            news_list = await self.fetcher.fetch_stock_news(
                stock_code=stock_code,
                days=days,
                sources=sources
            )

            # 添加股票代码和名称
            for news in news_list:
                news['stock_code'] = stock_code

            return news_list

        except Exception as e:
            logger.error(f"获取新闻失败: {e}")
            return []

    async def fetch_aggregated_news(
        self,
        stock_code: str,
        days: int = 7,
        db: Session = None
    ) -> List[Dict]:
        """
        聚合多个数据源的新闻（使用 AkShare）

        Args:
            stock_code: 股票代码
            days: 天数
            db: 数据库会话

        Returns:
            新闻列表
        """
        return await self.fetch_stock_news(stock_code, days)

    async def save_news_with_sentiment(
        self,
        news_list: List[Dict],
        db: Session = None,
        use_llm: bool = False
    ) -> Dict:
        """
        保存新闻并进行情感分析

        Args:
            news_list: 新闻列表
            db: 数据库会话
            use_llm: 是否使用 LLM 分析

        Returns:
            保存结果
        """
        db = db or SessionLocal()
        saved_count = 0
        llm_count = 0

        try:
            for news_item in news_list:
                # 检查是否已存在
                existing = db.query(NewsArticle).filter(
                    NewsArticle.url == news_item.get('url', '')
                ).first()

                if existing:
                    continue

                # 情感分析
                sentiment = await self.analyze_sentiment(
                    title=news_item.get('title', ''),
                    content=news_item.get('content', ''),
                    use_llm=use_llm,
                    stock_code=news_item.get('stock_code', ''),
                    stock_name=news_item.get('stock_name', '')
                )

                if sentiment.get('analyzed_by') == 'llm':
                    llm_count += 1

                # 保存新闻
                article = NewsArticle(
                    stock_code=news_item.get('stock_code', ''),
                    stock_name=news_item.get('stock_name', ''),
                    title=news_item.get('title', ''),
                    content=news_item.get('content', ''),
                    url=news_item.get('url', ''),
                    source=news_item.get('source', 'unknown'),
                    publish_time=news_item.get('publish_time', datetime.now())
                )
                db.add(article)
                db.flush()  # 获取 ID

                # 保存情感分析
                sentiment_record = NewsSentiment(
                    article_id=article.id,
                    sentiment_score=sentiment['sentiment_score'],
                    sentiment_label=sentiment['sentiment_label'],
                    confidence=sentiment.get('confidence', 0.5),
                    sentiment_keywords=sentiment.get('matched_keywords', ''),
                    impact_level=sentiment.get('impact_level', 'medium'),
                    impact_duration=sentiment.get('impact_duration', 'short'),
                    key_factors=sentiment.get('key_factors', []),
                    reasoning=sentiment.get('reasoning', ''),
                    analyzed_by=sentiment.get('analyzed_by', 'keyword')
                )
                db.add(sentiment_record)

                saved_count += 1

            db.commit()
            logger.info(f"保存了 {saved_count} 条新闻及情感分析 (LLM分析: {llm_count})")

            return {
                'status': 'success',
                'saved_count': saved_count,
                'llm_analyzed_count': llm_count
            }

        except Exception as e:
            logger.error(f"保存新闻失败: {e}")
            db.rollback()
            return {
                'status': 'failed',
                'error': str(e),
                'saved_count': 0
            }
        finally:
            if db and not db.bind:
                db.close()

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
        db = db or SessionLocal()

        try:
            cutoff_date = date.today() - timedelta(days=days)

            # 查询情感分析结果
            results = db.query(
                NewsSentiment,
                NewsArticle
            ).join(NewsArticle).filter(
                and_(
                    NewsArticle.stock_code == stock_code,
                    NewsArticle.publish_time >= cutoff_date
                )
            ).order_by(NewsArticle.publish_time.desc()).limit(100).all()

            if not results:
                return {
                    'trends': [],
                    'average_score': 0.0,
                    'total_news': 0
                }

            # 按日期分组
            from collections import defaultdict
            date_scores = defaultdict(list)

            for sentiment, article in results:
                if article and article.publish_time:
                    date_key = article.publish_time.date().isoformat()
                    date_scores[date_key].append(sentiment.sentiment_score)

            # 计算每日平均分数
            trends = []
            for date_key in sorted(date_scores.keys()):
                scores = date_scores[date_key]
                trends.append({
                    'date': date_key,
                    'avg_score': round(sum(scores) / len(scores), 2),
                    'count': len(scores)
                })

            # 计算总体平均分数
            all_scores = [s.sentiment_score for s, a in results]
            avg_score = sum(all_scores) / len(all_scores) if all_scores else 0

            return {
                'trends': trends,
                'average_score': round(avg_score, 2),
                'total_news': len(results)
            }

        except Exception as e:
            logger.error(f"获取情感趋势失败: {e}")
            return {
                'trends': [],
                'average_score': 0.0,
                'total_news': 0
            }
        finally:
            if db and not db.bind:
                db.close()

    async def get_news_with_sentiment(
        self,
        stock_code: str = None,
        days: int = 7,
        db: Session = None,
        limit: int = 50
    ) -> Dict:
        """
        获取新闻和情感分析

        Args:
            stock_code: 股票代码（可选）
            days: 天数
            db: 数据库会话
            limit: 返回数量限制

        Returns:
            新闻列表
        """
        db = db or SessionLocal()

        try:
            cutoff_date = date.today() - timedelta(days=days)

            # 构建查询
            query = db.query(NewsArticle, NewsSentiment).join(
                NewsSentiment,
                NewsArticle.id == NewsSentiment.article_id
            ).filter(
                NewsArticle.publish_time >= cutoff_date
            )

            if stock_code:
                query = query.filter(NewsArticle.stock_code == stock_code)

            query = query.order_by(NewsArticle.publish_time.desc()).limit(limit)

            results = query.all()

            news_list = []
            for article, sentiment in results:
                news_list.append({
                    'id': article.id,
                    'stock_code': article.stock_code,
                    'stock_name': article.stock_name,
                    'title': article.title,
                    'content': article.content[:500] if article.content else '',
                    'url': article.url,
                    'source': article.source,
                    'publish_time': article.publish_time.isoformat() if article.publish_time else None,
                    'sentiment_score': sentiment.sentiment_score,
                    'sentiment_label': sentiment.sentiment_label,
                    'confidence': sentiment.confidence,
                    'impact_level': sentiment.impact_level,
                    'impact_duration': sentiment.impact_duration,
                    'key_factors': sentiment.key_factors,
                    'reasoning': sentiment.reasoning,
                    'analyzed_by': sentiment.analyzed_by
                })

            return {
                'success': True,
                'news_count': len(news_list),
                'results': news_list
            }

        except Exception as e:
            logger.error(f"获取新闻失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'news_count': 0,
                'results': []
            }
        finally:
            if db and not db.bind:
                db.close()

    async def analyze_single_news(
        self,
        news_id: int,
        use_llm: bool = True,
        db: Session = None
    ) -> Dict:
        """
        对单条新闻进行 LLM 深度分析

        Args:
            news_id: 新闻 ID
            use_llm: 是否使用 LLM
            db: 数据库会话

        Returns:
            分析结果
        """
        db = db or SessionLocal()

        try:
            article = db.query(NewsArticle).filter(NewsArticle.id == news_id).first()

            if not article:
                return {
                    'success': False,
                    'error': '新闻不存在'
                }

            # 进行 LLM 分析
            sentiment = await self.analyze_sentiment(
                title=article.title,
                content=article.content,
                use_llm=use_llm,
                stock_code=article.stock_code,
                stock_name=article.stock_name
            )

            # 更新情感分析记录
            existing_sentiment = db.query(NewsSentiment).filter(
                NewsSentiment.article_id == news_id
            ).first()

            if existing_sentiment:
                existing_sentiment.sentiment_score = sentiment['sentiment_score']
                existing_sentiment.sentiment_label = sentiment['sentiment_label']
                existing_sentiment.confidence = sentiment.get('confidence', 0.5)
                existing_sentiment.impact_level = sentiment.get('impact_level', 'medium')
                existing_sentiment.impact_duration = sentiment.get('impact_duration', 'short')
                existing_sentiment.key_factors = sentiment.get('key_factors', [])
                existing_sentiment.reasoning = sentiment.get('reasoning', '')
                existing_sentiment.analyzed_by = sentiment.get('analyzed_by', 'llm')
            else:
                new_sentiment = NewsSentiment(
                    article_id=news_id,
                    sentiment_score=sentiment['sentiment_score'],
                    sentiment_label=sentiment['sentiment_label'],
                    confidence=sentiment.get('confidence', 0.5),
                    impact_level=sentiment.get('impact_level', 'medium'),
                    impact_duration=sentiment.get('impact_duration', 'short'),
                    key_factors=sentiment.get('key_factors', []),
                    reasoning=sentiment.get('reasoning', ''),
                    analyzed_by=sentiment.get('analyzed_by', 'llm')
                )
                db.add(new_sentiment)

            db.commit()

            return {
                'success': True,
                'news_id': news_id,
                'sentiment': sentiment
            }

        except Exception as e:
            logger.error(f"单条新闻分析失败: {e}")
            db.rollback()
            return {
                'success': False,
                'error': str(e)
            }
        finally:
            if db and not db.bind:
                db.close()

    def _get_default_result(self) -> Dict:
        """获取默认分析结果"""
        return {
            'sentiment_score': 0.0,
            'sentiment_label': 'neutral',
            'confidence': 0.3,
            'impact_level': 'low',
            'impact_duration': 'short',
            'key_factors': [],
            'reasoning': '分析失败，使用默认值',
            'matched_keywords': '',
            'positive_count': 0,
            'negative_count': 0,
            'analyzed_by': 'fallback'
        }


# 全局服务实例
news_sentiment_service = NewsSentimentService()
