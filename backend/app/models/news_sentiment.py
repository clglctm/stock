"""
新闻情感数据模型
==================

存储新闻数据和情感分析结果

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-02-18
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Index, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime


class NewsArticle(Base):
    """新闻文章表"""
    __tablename__ = 'news_articles'

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), index=True, nullable=False)
    stock_name = Column(String(100), nullable=True)
    title = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    url = Column(Text, nullable=True)
    source = Column(String(50), nullable=False, comment='新闻源：sina、eastmoney、tencent等')
    publish_time = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    # 关联情感分析
    sentiment = relationship("NewsSentiment", back_populates="article")


class NewsSentiment(Base):
    """新闻情感分析表"""
    __tablename__ = 'news_sentiments'

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey('news_articles.id'), nullable=False)
    sentiment_score = Column(Float, nullable=False, comment='情感分数：-1(负面)到1(正面)')
    sentiment_label = Column(String(20), nullable=False, comment='情感标签：positive, neutral, negative')
    sentiment_keywords = Column(Text, nullable=True, comment='情感关键词')
    confidence = Column(Float, nullable=False, comment='置信度')
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    # 关联新闻文章
    article = relationship("NewsArticle", back_populates="sentiment")
