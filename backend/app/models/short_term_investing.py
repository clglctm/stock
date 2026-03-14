"""
短线技术选股结果模型
==================
"""

from sqlalchemy import Column, Integer, String, DECIMAL, TIMESTAMP
from app.core.database import Base
from typing import Dict, Any, Optional
from datetime import datetime


class ShortTermInvesting(Base):
    """短线技术选股结果记录"""

    __tablename__ = "short_term_investing"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    current_price = Column(DECIMAL(12, 4), nullable=False, comment="当前价格")
    short_term_technique = Column(String(50), nullable=False, index=True, comment="短线技术名称")
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="创建时间",
    )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "id": self.id,
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "current_price": float(self.current_price) if self.current_price else 0.0,
            "short_term_technique": self.short_term_technique,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<ShortTermInvesting(stock_code='{self.stock_code}', technique='{self.short_term_technique}', created_at='{self.created_at}')>"
