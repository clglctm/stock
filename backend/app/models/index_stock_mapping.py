"""
指数与股票映射关系数据模型
========================

定义指数与股票映射关系的数据库模型：
- IndexStockMapping: 指数与股票映射关系表，用于建立指数与相关股票的关联

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from sqlalchemy import Column, Integer, String, DECIMAL, Boolean, TIMESTAMP, UniqueConstraint
from app.core.database import Base
from datetime import datetime
from typing import Dict, Any


class IndexStockMapping(Base):
    """指数与股票映射关系表"""
    __tablename__ = "index_stock_mapping"
    
    id = Column(Integer, primary_key=True, index=True)
    index_code = Column(String(20), nullable=False, index=True, comment="指数代码")
    index_name = Column(String(100), nullable=False, comment="指数名称")
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    weight = Column(DECIMAL(8, 4), comment="权重")
    is_active = Column(Boolean, default=True, comment="是否激活")
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    
    # 唯一约束
    __table_args__ = (
        UniqueConstraint('index_code', 'stock_code', name='uq_index_stock'),
    )
    
    def __repr__(self):
        return f"<IndexStockMapping(index_code='{self.index_code}', stock_code='{self.stock_code}', weight={self.weight})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'index_code': self.index_code,
            'index_name': self.index_name,
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'weight': float(self.weight) if self.weight else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
