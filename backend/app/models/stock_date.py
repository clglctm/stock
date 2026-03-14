"""
股票数据时间段明细表模型
用于记录每只股票的数据覆盖时间段，支持多个不连续时间段片段
"""
from sqlalchemy import Column, Integer, String, Date, CheckConstraint, Index
from app.core.database import Base
from app.models.base import TimestampMixin


class StockDate(Base, TimestampMixin):
    """股票数据时间段明细表模型"""
    __tablename__ = "stock_date"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    period = Column(String(10), nullable=False, default='daily', comment="数据周期")
    start_date = Column(Date, nullable=False, comment="时间段起始日期")
    end_date = Column(Date, nullable=False, comment="时间段结束日期")
    record_count = Column(Integer, default=0, comment="该时间段内的记录数")
    status = Column(String(20), default='active', comment="状态：active, merged, verified")
    
    __table_args__ = (
        CheckConstraint('end_date >= start_date', name='chk_date_range'),
        CheckConstraint("status IN ('active', 'merged', 'verified')", name='chk_status'),
        Index('idx_stock_date_lookup', 'stock_code', 'period', 'start_date', 'end_date'),
        Index('idx_stock_date_code_period', 'stock_code', 'period'),
        Index('idx_stock_date_status', 'status'),
        {'comment': '股票数据时间段明细表，记录每只股票的数据覆盖时间段，支持多个不连续时间段片段'}
    )
    
    def __repr__(self):
        return f"<StockDate(stock_code='{self.stock_code}', period='{self.period}', range='{self.start_date} to {self.end_date}', records={self.record_count})>"
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'stock_code': self.stock_code,
            'period': self.period,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'record_count': self.record_count,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

