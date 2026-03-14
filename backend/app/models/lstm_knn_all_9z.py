"""
神奇九转筛选结果模型
"""

from sqlalchemy import Column, Integer, String, DECIMAL, TIMESTAMP

from app.core.database import Base


class LstmKnnAll9z(Base):
    """神奇九转筛选结果记录"""

    __tablename__ = "lstm_knn_all_9z"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    nine_turn_signal = Column(Integer, nullable=False, comment="九转信号（1-9）")
    confidence_3day = Column(DECIMAL(5, 4), nullable=True, comment="置信度")
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="创建时间",
    )

    def to_dict(self):
        return {
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "nine_turn_signal": self.nine_turn_signal,
            "confidence_3day": (
                float(self.confidence_3day) if self.confidence_3day is not None else None
            ),
            "created_at": self.created_at,
        }
