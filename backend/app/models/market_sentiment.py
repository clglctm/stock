"""
市场情绪量化评分模型
==================
用于存储市场情绪量化评分结果
"""

from sqlalchemy import Column, Integer, String, Date, DECIMAL, Boolean, TIMESTAMP
from app.core.database import Base
from app.models.base import TimestampMixin


class MarketSentimentScore(Base, TimestampMixin):
    """市场情绪得分表"""
    __tablename__ = "market_sentiment_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    trade_date = Column(Date, nullable=False, unique=True, index=True, comment="交易日期")
    
    # 情绪得分（三种权重组合）
    sentiment_score_1 = Column(DECIMAL(5, 2), nullable=False, comment="权重组合1的得分")
    sentiment_score_2 = Column(DECIMAL(5, 2), nullable=False, comment="权重组合2的得分")
    sentiment_score_3 = Column(DECIMAL(5, 2), nullable=False, comment="权重组合3的得分")
    
    # 基础指标
    limit_up_count = Column(Integer, nullable=False, default=0, comment="涨停数")
    limit_down_count = Column(Integer, nullable=False, default=0, comment="跌停数")
    limit_up_down_ratio = Column(DECIMAL(10, 4), comment="涨停跌停比")
    continuous_limit_up_avg_change = Column(DECIMAL(8, 4), comment="连板股平均涨幅")
    explode_rate = Column(DECIMAL(5, 4), comment="炸板率")
    top_stocks_open_premium = Column(DECIMAL(8, 4), comment="高标股开盘溢价率")
    yesterday_limit_up_open_premium = Column(DECIMAL(8, 4), comment="昨日涨停今日开盘溢价")
    yesterday_limit_up_close_premium = Column(DECIMAL(8, 4), comment="昨日涨停今日收盘溢价")
    
    # 历史分位数
    sentiment_percentile_1 = Column(DECIMAL(5, 2), comment="组合1历史分位数")
    sentiment_percentile_2 = Column(DECIMAL(5, 2), comment="组合2历史分位数")
    sentiment_percentile_3 = Column(DECIMAL(5, 2), comment="组合3历史分位数")
    
    # 情绪周期
    sentiment_cycle_1 = Column(String(10), comment="组合1情绪周期：冰点/复苏/高潮/退潮")
    sentiment_cycle_2 = Column(String(10), comment="组合2情绪周期")
    sentiment_cycle_3 = Column(String(10), comment="组合3情绪周期")
    
    # 背离检测
    index_change_percent = Column(DECIMAL(8, 4), comment="指数涨跌幅")
    divergence_warning = Column(Boolean, default=False, comment="背离预警")
    
    def __repr__(self):
        return f"<MarketSentimentScore(trade_date='{self.trade_date}', score_1={self.sentiment_score_1}, score_2={self.sentiment_score_2}, score_3={self.sentiment_score_3})>"
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'trade_date': self.trade_date.strftime('%Y-%m-%d') if self.trade_date else None,
            'sentiment_score_1': float(self.sentiment_score_1) if self.sentiment_score_1 else None,
            'sentiment_score_2': float(self.sentiment_score_2) if self.sentiment_score_2 else None,
            'sentiment_score_3': float(self.sentiment_score_3) if self.sentiment_score_3 else None,
            'limit_up_count': self.limit_up_count,
            'limit_down_count': self.limit_down_count,
            'limit_up_down_ratio': float(self.limit_up_down_ratio) if self.limit_up_down_ratio else None,
            'continuous_limit_up_avg_change': float(self.continuous_limit_up_avg_change) if self.continuous_limit_up_avg_change else None,
            'explode_rate': float(self.explode_rate) if self.explode_rate else None,
            'top_stocks_open_premium': float(self.top_stocks_open_premium) if self.top_stocks_open_premium else None,
            'yesterday_limit_up_open_premium': float(self.yesterday_limit_up_open_premium) if self.yesterday_limit_up_open_premium else None,
            'yesterday_limit_up_close_premium': float(self.yesterday_limit_up_close_premium) if self.yesterday_limit_up_close_premium else None,
            'sentiment_percentile_1': float(self.sentiment_percentile_1) if self.sentiment_percentile_1 else None,
            'sentiment_percentile_2': float(self.sentiment_percentile_2) if self.sentiment_percentile_2 else None,
            'sentiment_percentile_3': float(self.sentiment_percentile_3) if self.sentiment_percentile_3 else None,
            'sentiment_cycle_1': self.sentiment_cycle_1,
            'sentiment_cycle_2': self.sentiment_cycle_2,
            'sentiment_cycle_3': self.sentiment_cycle_3,
            'index_change_percent': float(self.index_change_percent) if self.index_change_percent else None,
            'divergence_warning': self.divergence_warning,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

