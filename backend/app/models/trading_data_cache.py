"""
交易数据缓存模型
用于存储历史交易数据，作为AkShare API的备用数据源
"""

from sqlalchemy import Column, Integer, String, DECIMAL, BigInteger, DateTime, Date, Index
from sqlalchemy.sql import func
from app.core.database import Base


class TradingDataCache(Base):
    """
    交易数据缓存表模型
    存储历史交易数据，包括收盘价、最高价、最低价、成交量等
    """
    __tablename__ = "trading_data_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    date = Column(Date, nullable=False, index=True, comment="交易日期")
    
    # 交易数据
    closing_price = Column(DECIMAL(10, 3), comment="收盘价（元）")
    highest_price = Column(DECIMAL(10, 3), comment="最高价（元）")
    lowest_price = Column(DECIMAL(10, 3), comment="最低价（元）")
    trading_volume = Column(BigInteger, comment="成交量（手）")
    opening_price = Column(DECIMAL(10, 3), comment="开盘价（元）")
    
    # 数据来源和质量
    data_source = Column(String(50), default="akshare", comment="数据来源")
    confidence_score = Column(DECIMAL(3, 2), default=1.0, comment="数据置信度 (0-1)")
    is_valid = Column(String(10), default="true", comment="数据是否有效")
    
    # 时间戳
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 创建复合索引
    __table_args__ = (
        Index('idx_stock_date', 'stock_code', 'date'),
        Index('idx_date_source', 'date', 'data_source'),
    )
    
    def __repr__(self):
        return f"<TradingDataCache(stock_code='{self.stock_code}', date='{self.date}', closing_price={self.closing_price})>"
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'stock_code': self.stock_code,
            'date': self.date.isoformat() if self.date else None,
            'closing_price': float(self.closing_price) if self.closing_price else None,
            'highest_price': float(self.highest_price) if self.highest_price else None,
            'lowest_price': float(self.lowest_price) if self.lowest_price else None,
            'trading_volume': int(self.trading_volume) if self.trading_volume else None,
            'opening_price': float(self.opening_price) if self.opening_price else None,
            'data_source': self.data_source,
            'confidence_score': float(self.confidence_score) if self.confidence_score else None,
            'is_valid': self.is_valid,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
