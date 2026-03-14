"""
LSTM-KNN回测结果模型
"""

from sqlalchemy import Column, Integer, String, DECIMAL, TIMESTAMP, Date, JSON

from app.core.database import Base


class LstmKnnBacktestResult(Base):
    """LSTM-KNN 回测结果记录"""

    __tablename__ = "lstm_knn_backtest_results"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    period = Column(String(16), nullable=False, comment="数据周期")
    horizon = Column(Integer, nullable=False, comment="预测天数")
    start_date = Column(Date, nullable=False, comment="起始日期")
    end_date = Column(Date, nullable=False, comment="结束日期")
    sample_size = Column(Integer, nullable=False, comment="样本数量")
    rmse = Column(DECIMAL(12, 6), nullable=True, comment="RMSE指标")
    mae = Column(DECIMAL(12, 6), nullable=True, comment="MAE指标")
    direction_accuracy = Column(DECIMAL(6, 4), nullable=True, comment="方向准确率")
    metadata_json = Column(
        "metadata", JSON, nullable=True, comment="额外信息（数据库列：metadata）"
    )
    created_at = Column(
        TIMESTAMP,
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="创建时间",
    )
    updated_at = Column(
        TIMESTAMP,
        nullable=False,
        server_default="CURRENT_TIMESTAMP",
        comment="更新时间",
    )


