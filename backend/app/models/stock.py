from sqlalchemy import Column, Integer, String, Date, DECIMAL, BigInteger, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import TimestampMixin

class Stock(Base, TimestampMixin):
    """股票信息表"""
    __tablename__ = "stocks"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, index=True, nullable=False, comment="股票代码")
    name = Column(String(100), index=True, nullable=False, comment="股票名称")
    market = Column(String(10), nullable=False, comment="市场类型")
    industry = Column(String(50), comment="行业分类")
    
    # 关联关系
    stock_data = relationship("StockData", back_populates="stock")

class StockData(Base, TimestampMixin):
    """股票数据表"""
    __tablename__ = "stock_data"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    date = Column(Date, nullable=False, index=True, comment="交易日期")
    open_price = Column(DECIMAL(10, 2), comment="开盘价")
    close_price = Column(DECIMAL(10, 2), comment="收盘价")
    high_price = Column(DECIMAL(10, 2), comment="最高价")
    low_price = Column(DECIMAL(10, 2), comment="最低价")
    volume = Column(BigInteger, comment="成交量")
    turnover = Column(DECIMAL(15, 2), comment="成交额")
    
    # 关联关系
    stock = relationship("Stock", back_populates="stock_data")

class StockKlineData(Base, TimestampMixin):
    """K线数据表"""
    __tablename__ = "stock_kline_data"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    period = Column(String(10), nullable=False, comment="数据周期：daily, weekly, monthly, quarterly, yearly")
    trade_date = Column(Date, nullable=False, index=True, comment="交易日期")
    open_price = Column(DECIMAL(10, 3), comment="开盘价")
    close_price = Column(DECIMAL(10, 3), comment="收盘价")
    high_price = Column(DECIMAL(10, 3), comment="最高价")
    low_price = Column(DECIMAL(10, 3), comment="最低价")
    volume = Column(BigInteger, comment="成交量")
    turnover = Column(DECIMAL(15, 2), comment="成交额")
    # 新增：数据来源字段（如 akshare/eastmoney/sina）
    source = Column(String(32), nullable=True, comment="数据来源")
    created_at = Column(TIMESTAMP, nullable=False, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, comment="更新时间")