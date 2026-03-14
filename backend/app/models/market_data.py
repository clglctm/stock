"""
指数数据模型
专门用于存储上证指数、深证成指、沪深300、创业板指的K线数据
"""

from sqlalchemy import Column, Integer, String, Date, DECIMAL, BigInteger, TIMESTAMP
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import TimestampMixin

class MarketData(Base, TimestampMixin):
    """指数数据表"""
    __tablename__ = "market_data"
    
    id = Column(Integer, primary_key=True, index=True)
    index_code = Column(String(10), nullable=False, index=True, comment="指数代码")
    index_name = Column(String(50), nullable=False, comment="指数名称")
    trade_date = Column(Date, nullable=False, index=True, comment="交易日期")
    open_price = Column(DECIMAL(10, 3), comment="开盘价")
    close_price = Column(DECIMAL(10, 3), comment="收盘价")
    high_price = Column(DECIMAL(10, 3), comment="最高价")
    low_price = Column(DECIMAL(10, 3), comment="最低价")
    volume = Column(BigInteger, comment="成交量")
    turnover = Column(DECIMAL(15, 2), comment="成交额")
    created_at = Column(TIMESTAMP, nullable=False, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, comment="更新时间")
