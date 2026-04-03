"""
KNN 算法优化相关数据模型
=====================

包含 KNN 算法配置、优化历史记录和性能追踪模型。

作者：股票分析大师团队
版本：v1.0
创建时间：2025-10-13
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base


class KNNAlgorithmConfig(Base):
    """KNN 算法配置模型"""

    __tablename__ = 'knn_algorithm_config'

    id = Column(Integer, primary_key=True)
    config_version = Column(Integer, nullable=False, default=1)

    # 集成权重配置
    ensemble_weights = Column(JSONB, nullable=False, default={
        'knn': 0.35,
        'random_forest': 0.30,
        'xgboost': 0.35
    })

    # K 值范围配置
    k_value_range = Column(JSONB, nullable=False, default={
        'min': 3,
        'max': 15,
        'default': 7
    })

    # 特征选择配置
    feature_config = Column(JSONB, nullable=False, default={
        'use_feature_selection': True,
        'n_features': 40,
        'selection_method': 'SelectKBest'
    })

    # 训练窗口配置
    training_config = Column(JSONB, nullable=False, default={
        'window_size': 150,
        'min_samples': 100
    })

    # 是否为当前活动配置
    is_active = Column(Boolean, default=False)

    # 关联的优化记录 ID
    optimization_id = Column(Integer, nullable=True)

    # 优化信息
    optimized_at = Column(DateTime, nullable=True)
    optimized_by = Column(String(50), nullable=True)

    # 预期和实际性能
    expected_accuracy = Column(Float, nullable=True)
    actual_accuracy = Column(Float, nullable=True)

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 约束：权重总和必须为 1
    __table_args__ = (
        CheckConstraint(
            "ABS((ensemble_weights->>'knn')::decimal + "
            "(ensemble_weights->>'random_forest')::decimal + "
            "(ensemble_weights->>'xgboost')::decimal - 1.0) < 0.001",
            name='chk_weights_sum'
        ),
    )

    def __repr__(self):
        return f"<KNNAlgorithmConfig(version={self.config_version}, active={self.is_active})>"


class KnnOptimizationHistory(Base):
    """KNN 优化历史记录模型"""

    __tablename__ = 'knn_optimization_history'

    id = Column(Integer, primary_key=True)
    optimization_date = Column(DateTime, nullable=False, default=datetime.utcnow)

    # 触发信息
    trigger_type = Column(String(20), nullable=False, default='manual')
    trigger_user = Column(String(50), nullable=True)

    # 优化前后的配置 ID
    old_config_id = Column(Integer, ForeignKey('knn_algorithm_config.id'), nullable=True)
    new_config_id = Column(Integer, ForeignKey('knn_algorithm_config.id'), nullable=True)

    # 优化前性能
    old_performance = Column(JSONB, nullable=False, default=dict)

    # 优化后预期性能
    expected_performance = Column(JSONB, nullable=False, default=dict)

    # 优化后实际性能
    actual_performance = Column(JSONB, nullable=True)
    actual_performance_validated_at = Column(DateTime, nullable=True)

    # 优化方法和原因
    optimization_method = Column(String(50), nullable=False)
    optimization_reason = Column(String, nullable=True)

    # 参数变化详情
    parameter_changes = Column(JSONB, nullable=False, default=dict)

    # 优化效果
    expected_improvement = Column(Float, nullable=True)
    actual_improvement = Column(Float, nullable=True)

    # 状态
    is_applied = Column(Boolean, default=False)
    is_rolled_back = Column(Boolean, default=False)
    rollback_reason = Column(String, nullable=True)
    rolled_back_at = Column(DateTime, nullable=True)

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<KnnOptimizationHistory(method={self.optimization_method}, date={self.optimization_date})>"


class KnnModelPerformanceTracking(Base):
    """KNN 模型性能追踪模型"""

    __tablename__ = 'knn_model_performance_tracking'

    id = Column(Integer, primary_key=True)
    tracking_date = Column(DateTime, nullable=False)

    # 各模型独立准确率
    knn_accuracy = Column(Float, nullable=True)
    rf_accuracy = Column(Float, nullable=True)
    xgb_accuracy = Column(Float, nullable=True)

    # 集成准确率
    ensemble_accuracy = Column(Float, nullable=True)

    # 方向准确率
    direction_accuracy = Column(Float, nullable=True)

    # 误差指标
    mae = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    mape = Column(Float, nullable=True)

    # 使用的配置版本
    config_version = Column(Integer, nullable=True)

    # 样本数
    total_predictions = Column(Integer, nullable=True)
    validated_predictions = Column(Integer, nullable=True)

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)

    # 唯一约束
    __table_args__ = (
        UniqueConstraint('tracking_date', name='uq_tracking_date'),
    )

    def __repr__(self):
        return f"<KnnModelPerformanceTracking(date={self.tracking_date}, knn_acc={self.knn_accuracy})>"
