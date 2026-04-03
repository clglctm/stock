"""
LSTM-KNN混合模型数据库实体
=========================
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DECIMAL,
    TIMESTAMP,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class LstmKnnTrainingConfig(Base):
    """LSTM-KNN训练配置表"""

    __tablename__ = "lstm_knn_training_config"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    period = Column(String(16), nullable=False, comment="数据周期")
    config_name = Column(String(100), nullable=False, comment="配置名称")
    window_size = Column(Integer, nullable=False, default=250, comment="滑窗长度（训练样本天数）")
    lookahead_days = Column(Integer, nullable=False, default=3, comment="预测天数")
    lstm_params = Column(JSON, nullable=False, default=dict, comment="LSTM参数")
    knn_params = Column(JSON, nullable=False, default=dict, comment="KNN参数")
    batch_threshold_seconds = Column(
        Integer, nullable=False, default=600, comment="批量训练耗时阈值"
    )
    is_active = Column(Boolean, default=True, comment="是否为活动配置")
    created_at = Column(TIMESTAMP, nullable=False, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, comment="更新时间")

    model_versions = relationship(
        "LstmKnnModelVersion",
        back_populates="training_config",
        cascade="all, delete-orphan",
    )


class LstmKnnModelVersion(Base):
    """LSTM-KNN模型版本表"""

    __tablename__ = "lstm_knn_model_versions"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    period = Column(String(16), nullable=False, comment="数据周期")
    version = Column(String(30), nullable=False, comment="模型版本")
    config_id = Column(
        Integer,
        ForeignKey("lstm_knn_training_config.id", ondelete="SET NULL"),
        nullable=True,
        comment="训练配置ID",
    )
    model_path = Column(String(500), comment="模型文件路径")
    training_duration = Column(Integer, comment="训练耗时（秒）")
    status = Column(String(20), default="training", comment="训练状态")
    rmse = Column(DECIMAL(12, 6), comment="RMSE指标")
    mae = Column(DECIMAL(12, 6), comment="MAE指标")
    direction_accuracy = Column(DECIMAL(6, 4), comment="方向准确率")
    created_at = Column(TIMESTAMP, nullable=False, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, comment="更新时间")

    training_config = relationship("LstmKnnTrainingConfig", back_populates="model_versions")
    history_records = relationship(
        "LstmKnnTrainingHistory",
        back_populates="model_version",
        cascade="all, delete-orphan",
    )


class LstmKnnTrainingHistory(Base):
    """LSTM-KNN训练历史记录"""

    __tablename__ = "lstm_knn_training_history"

    id = Column(Integer, primary_key=True, index=True)
    model_version_id = Column(
        Integer,
        ForeignKey("lstm_knn_model_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="模型版本ID",
    )
    epoch = Column(Integer, nullable=False, comment="训练轮次")
    loss = Column(DECIMAL(18, 8), comment="loss值")
    rmse = Column(DECIMAL(12, 6), comment="RMSE")
    mae = Column(DECIMAL(12, 6), comment="MAE")
    duration_seconds = Column(Integer, comment="epoch耗时（秒）")
    created_at = Column(TIMESTAMP, nullable=False, comment="记录时间")

    model_version = relationship("LstmKnnModelVersion", back_populates="history_records")

