"""
DQN相关数据库模型
================
"""

from sqlalchemy import Column, Integer, String, Date, DECIMAL, BigInteger, ForeignKey, Boolean, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship, deferred
from app.core.database import Base
from app.models.base import TimestampMixin


class DQNTrainingConfig(Base, TimestampMixin):
    """DQN训练配置表"""
    __tablename__ = "dqn_training_config"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    config_name = Column(String(100), nullable=False, comment="配置名称")
    state_features = Column(JSONB, comment="状态特征配置")
    reward_config = Column(JSONB, comment="奖励函数配置")
    hyperparameters = Column(JSONB, comment="超参数配置")
    is_active = Column(Boolean, default=True, comment="是否激活")
    
    # 关联关系
    model_versions = relationship("DQNModelVersion", back_populates="config")


class DQNModelVersion(Base, TimestampMixin):
    """DQN模型版本表"""
    __tablename__ = "dqn_model_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    version = Column(String(20), nullable=False, comment="模型版本")
    config_id = Column(Integer, ForeignKey("dqn_training_config.id"), nullable=True, comment="训练配置ID")
    model_path = Column(String(500), comment="模型文件路径")
    training_episodes = Column(Integer, default=0, comment="训练轮数")
    training_time = Column(Integer, comment="训练时间（秒）")
    initial_balance = Column(DECIMAL(15, 2), default=100000.0, comment="初始资金")
    final_balance = Column(DECIMAL(15, 2), comment="最终资金")
    total_return = Column(DECIMAL(10, 4), comment="总收益率")
    sharpe_ratio = Column(DECIMAL(10, 4), comment="夏普比率")
    max_drawdown = Column(DECIMAL(10, 4), comment="最大回撤")
    status = Column(String(20), default="training", comment="状态：training/completed/failed")
    # 注意：该字段依赖数据库迁移（71_add_dqn_evaluation_metrics.sql）。使用 deferred 避免未迁移时加载即报错。
    evaluation_metrics = deferred(Column(JSONB, nullable=True, comment="回测评估指标（含方向准确率等）"))
    
    # 唯一约束
    __table_args__ = (
        {"comment": "DQN模型版本表"},
    )
    
    # 关联关系
    config = relationship("DQNTrainingConfig", back_populates="model_versions")
    training_history = relationship("DQNTrainingHistory", back_populates="model_version")
    trading_signals = relationship("DQNTradingSignal", back_populates="model_version")


class DQNTrainingHistory(Base, TimestampMixin):
    """DQN训练历史记录表"""
    __tablename__ = "dqn_training_history"
    
    id = Column(Integer, primary_key=True, index=True)
    model_version_id = Column(Integer, ForeignKey("dqn_model_versions.id"), nullable=False, index=True, comment="模型版本ID")
    episode = Column(Integer, nullable=False, comment="训练轮次")
    total_reward = Column(DECIMAL(15, 2), comment="总奖励")
    final_balance = Column(DECIMAL(15, 2), comment="最终资金")
    total_return = Column(DECIMAL(10, 4), comment="总收益率")
    num_trades = Column(Integer, default=0, comment="交易次数")
    win_rate = Column(DECIMAL(5, 2), comment="胜率")
    metrics = Column(JSONB, comment="额外指标")
    
    # 关联关系
    model_version = relationship("DQNModelVersion", back_populates="training_history")


class DQNTradingSignal(Base, TimestampMixin):
    """DQN交易信号表"""
    __tablename__ = "dqn_trading_signals"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    model_version_id = Column(Integer, ForeignKey("dqn_model_versions.id"), nullable=True, comment="模型版本ID")
    trade_date = Column(Date, nullable=False, index=True, comment="交易日期")
    action = Column(Integer, nullable=False, comment="动作：0=卖出, 1=持有, 2=买入")
    q_values = Column(JSONB, comment="各动作的Q值")
    state_features = Column(JSONB, comment="状态特征")
    confidence = Column(DECIMAL(5, 4), comment="置信度")
    
    # 关联关系
    model_version = relationship("DQNModelVersion", back_populates="trading_signals")

