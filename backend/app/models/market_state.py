"""
市场状态数据模型
================

定义市场状态的数据库模型

作者: KNN增强团队
版本: v2.0
创建时间: 2025-10-12
"""

from sqlalchemy import Column, Integer, String, Date, DECIMAL, TIMESTAMP
from app.core.database import Base
from datetime import datetime


class MarketState(Base):
    """市场状态表"""
    __tablename__ = "market_states"
    
    id = Column(Integer, primary_key=True, index=True)
    trade_date = Column(Date, unique=True, nullable=False, index=True, comment="交易日期")
    state_type = Column(String(20), nullable=False, comment="市场状态类型")
    volatility_level = Column(String(20), comment="波动水平")
    vix_value = Column(DECIMAL(10, 4), comment="VIX值")
    trend_strength = Column(DECIMAL(5, 4), comment="趋势强度")
    confidence = Column(DECIMAL(5, 4), comment="分类置信度")
    
    # 市场指标
    index_1A0001_ma20_trend = Column(String(10), comment="上证20日均线趋势")
    index_volatility = Column(DECIMAL(10, 4), comment="指数波动率")
    advance_decline_ratio = Column(DECIMAL(5, 4), comment="涨跌家数比")
    
    # 状态切换
    previous_state = Column(String(20), comment="前一状态")
    state_duration_days = Column(Integer, comment="当前状态持续天数")
    
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'trade_date': self.trade_date.isoformat() if self.trade_date else None,
            'state_type': self.state_type,
            'volatility_level': self.volatility_level,
            'vix_value': float(self.vix_value) if self.vix_value else None,
            'trend_strength': float(self.trend_strength) if self.trend_strength else None,
            'confidence': float(self.confidence) if self.confidence else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

