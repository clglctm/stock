"""
LSTM-KNN交叉比对结果模型
"""

from sqlalchemy import Column, Integer, String, DECIMAL, TIMESTAMP

from app.core.database import Base


class LstmKnnAll(Base):
    """LSTM-KNN交叉比对结果记录"""

    __tablename__ = "lstm_knn_all"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    prediction_time = Column(
        TIMESTAMP(timezone=True), nullable=False, comment="预测时间"
    )
    current_price = Column(DECIMAL(12, 4), nullable=False, comment="当前价格")
    # KNN预测数据（1天）
    knn_prediction_1d_price = Column(DECIMAL(12, 4), nullable=True, comment="KNN一天价格")
    knn_change_percent_1d = Column(DECIMAL(8, 4), nullable=True, comment="KNN一天涨幅")
    # LSTM预测数据（1天）
    lstm_prediction_1d_price = Column(DECIMAL(12, 4), nullable=True, comment="LSTM一天价格")
    lstm_change_percent_1d = Column(DECIMAL(8, 4), nullable=True, comment="LSTM一天涨幅")
    # KNN预测数据（2天）
    knn_prediction_2d_price = Column(DECIMAL(12, 4), nullable=True, comment="KNN二天价格")
    knn_change_percent_2d = Column(DECIMAL(8, 4), nullable=True, comment="KNN二天涨幅")
    # LSTM预测数据（2天）
    lstm_prediction_2d_price = Column(DECIMAL(12, 4), nullable=True, comment="LSTM二天价格")
    lstm_change_percent_2d = Column(DECIMAL(8, 4), nullable=True, comment="LSTM二天涨幅")
    # KNN预测数据（3天）
    knn_prediction_3d_price = Column(DECIMAL(12, 4), nullable=True, comment="KNN三天价格")
    knn_change_percent_3d = Column(DECIMAL(8, 4), nullable=True, comment="KNN三天涨幅")
    # LSTM预测数据（3天）
    lstm_prediction_3d_price = Column(DECIMAL(12, 4), nullable=True, comment="LSTM三天价格")
    lstm_change_percent_3d = Column(DECIMAL(8, 4), nullable=True, comment="LSTM三天涨幅")
    # 置信度（来自KNN）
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
            "prediction_time": self.prediction_time,
            "current_price": float(self.current_price) if self.current_price else 0.0,
            "knn_prediction_1d_price": (
                float(self.knn_prediction_1d_price)
                if self.knn_prediction_1d_price is not None
                else None
            ),
            "knn_change_percent_1d": (
                float(self.knn_change_percent_1d)
                if self.knn_change_percent_1d is not None
                else None
            ),
            "lstm_prediction_1d_price": (
                float(self.lstm_prediction_1d_price)
                if self.lstm_prediction_1d_price is not None
                else None
            ),
            "lstm_change_percent_1d": (
                float(self.lstm_change_percent_1d)
                if self.lstm_change_percent_1d is not None
                else None
            ),
            "knn_prediction_2d_price": (
                float(self.knn_prediction_2d_price)
                if self.knn_prediction_2d_price is not None
                else None
            ),
            "knn_change_percent_2d": (
                float(self.knn_change_percent_2d)
                if self.knn_change_percent_2d is not None
                else None
            ),
            "lstm_prediction_2d_price": (
                float(self.lstm_prediction_2d_price)
                if self.lstm_prediction_2d_price is not None
                else None
            ),
            "lstm_change_percent_2d": (
                float(self.lstm_change_percent_2d)
                if self.lstm_change_percent_2d is not None
                else None
            ),
            "knn_prediction_3d_price": (
                float(self.knn_prediction_3d_price)
                if self.knn_prediction_3d_price is not None
                else None
            ),
            "knn_change_percent_3d": (
                float(self.knn_change_percent_3d)
                if self.knn_change_percent_3d is not None
                else None
            ),
            "lstm_prediction_3d_price": (
                float(self.lstm_prediction_3d_price)
                if self.lstm_prediction_3d_price is not None
                else None
            ),
            "lstm_change_percent_3d": (
                float(self.lstm_change_percent_3d)
                if self.lstm_change_percent_3d is not None
                else None
            ),
            "confidence_3day": (
                float(self.confidence_3day) if self.confidence_3day is not None else None
            ),
            "created_at": self.created_at,
        }

