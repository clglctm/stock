"""
今日股票表模型
"""

from sqlalchemy import Column, Integer, String, TIMESTAMP, CheckConstraint

from app.core.database import Base


class TodayStock(Base):
    """今日股票表"""

    __tablename__ = "today_stocks"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    direction = Column(
        String(10), nullable=True, comment="操作建议：买入、持有、卖出（由DQN预测后填写）"
    )
    nine_turn_signal = Column(Integer, nullable=True, comment="九转信号（0或>=4的整数，可能超过9）")
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="创建时间",
    )

    __table_args__ = (
        CheckConstraint(
            "nine_turn_signal >= 0 OR nine_turn_signal IS NULL",
            name="nine_turn_signal_check",
        ),
    )

    def to_dict(self):
        return {
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "direction": self.direction,
            "nine_turn_signal": self.nine_turn_signal,
            "created_at": self.created_at,
        }
