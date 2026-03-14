"""
LSTM-KNN强烈信号模型
"""

from sqlalchemy import Column, Integer, String, DECIMAL, TIMESTAMP

from app.core.database import Base
from app.models.base import TimestampMixin


class LstmKnnYc(Base):
    """强烈买入信号记录"""

    __tablename__ = "lstm_knn_yc"

    id = Column(Integer, primary_key=True, index=True)
    batch_time = Column(TIMESTAMP(timezone=True), nullable=False, comment="批次时间")
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    current_price = Column(DECIMAL(12, 4), nullable=False, comment="当前价格")
    prediction_1d_price = Column(DECIMAL(12, 4), nullable=False, comment="1日预测价格")
    prediction_2d_price = Column(DECIMAL(12, 4), nullable=False, comment="2日预测价格")
    prediction_3d_price = Column(DECIMAL(12, 4), nullable=False, comment="3日预测价格")
    change_percent_1d = Column(DECIMAL(8, 4), nullable=False, comment="1日涨跌幅")
    change_percent_2d = Column(DECIMAL(8, 4), nullable=False, comment="2日涨跌幅")
    change_percent_3d = Column(DECIMAL(8, 4), nullable=False, comment="3日涨跌幅")
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="创建时间",
    )

    def to_dict(self):
        return {
            "batch_time": self.batch_time,
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "current_price": float(self.current_price),
            "prediction_1d_price": float(self.prediction_1d_price),
            "prediction_2d_price": float(self.prediction_2d_price),
            "prediction_3d_price": float(self.prediction_3d_price),
            "change_percent_1d": float(self.change_percent_1d),
            "change_percent_2d": float(self.change_percent_2d),
            "change_percent_3d": float(self.change_percent_3d),
            "created_at": self.created_at,
        }

