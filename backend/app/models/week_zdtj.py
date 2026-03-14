"""
每周交易日涨跌概率统计模型
====================

存储每周交易日（周一到周五）的上涨概率和下跌概率统计

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

from sqlalchemy import Column, Integer, DECIMAL, BigInteger
from app.core.database import Base
from app.models.base import TimestampMixin


class WeekZdtj(Base, TimestampMixin):
    """每周交易日涨跌概率统计表"""
    __tablename__ = "week_zdtj"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="自动生成的唯一序号")
    weekday = Column(Integer, nullable=False, unique=True, index=True, comment="星期几：1=周一，2=周二，3=周三，4=周四，5=周五")
    up_probability = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="上涨概率（存储为小数，如0.523表示52.3%）")
    down_probability = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="下跌概率（存储为小数，如0.523表示52.3%）")
    total_trading_days = Column(Integer, nullable=False, default=0, comment="总交易天数")
    up_days = Column(Integer, nullable=False, default=0, comment="上涨天数")
    down_days = Column(Integer, nullable=False, default=0, comment="下跌天数")
    total_stocks = Column(Integer, nullable=False, default=0, comment="参与统计的股票数量")
    
    def __repr__(self):
        return f"<WeekZdtj(weekday={self.weekday}, up_probability={self.up_probability}, down_probability={self.down_probability})>"

