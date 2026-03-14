"""
每月涨跌概率统计模型
====================

存储每月（1月到12月）的上涨概率和下跌概率统计

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-29
"""

from sqlalchemy import Column, Integer, DECIMAL, BigInteger
from app.core.database import Base
from app.models.base import TimestampMixin


class MonthZdtj(Base, TimestampMixin):
    """每月涨跌概率统计表"""
    __tablename__ = "month_zdtj"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="自动生成的唯一序号")
    month = Column(Integer, nullable=False, unique=True, index=True, comment="月份：1=1月，2=2月，3=3月，4=4月，5=5月，6=6月，7=7月，8=8月，9=9月，10=10月，11=11月，12=12月")
    up_probability = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="上涨概率（存储为小数，如0.523表示52.3%）")
    down_probability = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="下跌概率（存储为小数，如0.523表示52.3%）")
    total_trading_days = Column(Integer, nullable=False, default=0, comment="总交易天数")
    up_days = Column(Integer, nullable=False, default=0, comment="上涨天数")
    down_days = Column(Integer, nullable=False, default=0, comment="下跌天数")
    total_stocks = Column(Integer, nullable=False, default=0, comment="参与统计的股票数量")
    
    def __repr__(self):
        return f"<MonthZdtj(month={self.month}, up_probability={self.up_probability}, down_probability={self.down_probability})>"
