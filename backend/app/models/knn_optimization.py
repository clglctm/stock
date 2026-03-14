"""
KNN算法优化相关数据模型
========================

定义KNN算法优化功能的数据库模型：
- KNNAlgorithmConfig: 算法配置表
- KNNOptimizationHistory: 优化历史记录表
- KNNModelPerformanceTracking: 模型性能追踪表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

from sqlalchemy import Column, Integer, String, Boolean, DECIMAL, TIMESTAMP, Text, JSON, ForeignKey, Date
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime
from typing import Dict, Any, Optional
import json as json_lib


class KNNAlgorithmConfig(Base):
    """KNN算法配置表"""
    __tablename__ = "knn_algorithm_config"
    
    id = Column(Integer, primary_key=True, index=True)
    config_version = Column(Integer, nullable=False, default=1, comment="配置版本号")
    
    # 配置参数
    ensemble_weights = Column(JSON, nullable=False, comment="集成权重配置")
    k_value_range = Column(JSON, nullable=False, comment="K值范围配置")
    feature_config = Column(JSON, nullable=False, comment="特征选择配置")
    training_config = Column(JSON, nullable=False, comment="训练窗口配置")
    
    # 状态
    is_active = Column(Boolean, default=False, comment="是否为当前活动配置")
    
    # 优化信息
    optimization_id = Column(Integer, comment="关联的优化记录ID")
    optimized_at = Column(TIMESTAMP, comment="优化时间")
    optimized_by = Column(String(50), comment="优化触发者")
    
    # 性能记录
    expected_accuracy = Column(DECIMAL(5, 4), comment="预期准确率")
    actual_accuracy = Column(DECIMAL(5, 4), comment="实际准确率")
    
    # 时间戳
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'config_version': self.config_version,
            'ensemble_weights': self.ensemble_weights,
            'k_value_range': self.k_value_range,
            'feature_config': self.feature_config,
            'training_config': self.training_config,
            'is_active': self.is_active,
            'optimization_id': self.optimization_id,
            'optimized_at': self.optimized_at.isoformat() if self.optimized_at else None,
            'optimized_by': self.optimized_by,
            'expected_accuracy': float(self.expected_accuracy) if self.expected_accuracy else None,
            'actual_accuracy': float(self.actual_accuracy) if self.actual_accuracy else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f"<KNNAlgorithmConfig(version='{self.config_version}', active='{self.is_active}')>"


class KNNOptimizationHistory(Base):
    """KNN优化历史记录表"""
    __tablename__ = "knn_optimization_history"
    
    id = Column(Integer, primary_key=True, index=True)
    optimization_date = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="优化日期")
    
    # 触发信息
    trigger_type = Column(String(20), nullable=False, default='manual', comment="触发类型")
    trigger_user = Column(String(50), comment="触发用户")
    
    # 配置关联
    old_config_id = Column(Integer, ForeignKey('knn_algorithm_config.id'), comment="旧配置ID")
    new_config_id = Column(Integer, ForeignKey('knn_algorithm_config.id'), comment="新配置ID")
    
    # 性能数据
    old_performance = Column(JSON, nullable=False, comment="优化前性能")
    expected_performance = Column(JSON, nullable=False, comment="预期性能")
    actual_performance = Column(JSON, comment="实际性能")
    actual_performance_validated_at = Column(TIMESTAMP, comment="实际性能验证时间")
    
    # 优化信息
    optimization_method = Column(String(50), nullable=False, comment="优化方法")
    optimization_reason = Column(Text, comment="优化原因")
    parameter_changes = Column(JSON, nullable=False, comment="参数变化")
    
    # 效果
    expected_improvement = Column(DECIMAL(5, 4), comment="预期提升")
    actual_improvement = Column(DECIMAL(5, 4), comment="实际提升")
    
    # 状态
    is_applied = Column(Boolean, default=False, comment="是否已应用")
    is_rolled_back = Column(Boolean, default=False, comment="是否已回滚")
    rollback_reason = Column(Text, comment="回滚原因")
    rolled_back_at = Column(TIMESTAMP, comment="回滚时间")
    
    # 时间戳
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'optimization_date': self.optimization_date.isoformat() if self.optimization_date else None,
            'trigger_type': self.trigger_type,
            'trigger_user': self.trigger_user,
            'old_config_id': self.old_config_id,
            'new_config_id': self.new_config_id,
            'old_performance': self.old_performance,
            'expected_performance': self.expected_performance,
            'actual_performance': self.actual_performance,
            'optimization_method': self.optimization_method,
            'optimization_reason': self.optimization_reason,
            'parameter_changes': self.parameter_changes,
            'expected_improvement': float(self.expected_improvement) if self.expected_improvement else None,
            'actual_improvement': float(self.actual_improvement) if self.actual_improvement else None,
            'is_applied': self.is_applied,
            'is_rolled_back': self.is_rolled_back,
            'rollback_reason': self.rollback_reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f"<KNNOptimizationHistory(id={self.id}, date='{self.optimization_date}', applied={self.is_applied})>"


class KNNModelPerformanceTracking(Base):
    """KNN模型性能追踪表"""
    __tablename__ = "knn_model_performance_tracking"
    
    id = Column(Integer, primary_key=True, index=True)
    tracking_date = Column(Date, nullable=False, unique=True, comment="追踪日期")
    
    # 各模型准确率
    knn_accuracy = Column(DECIMAL(5, 4), comment="KNN准确率")
    rf_accuracy = Column(DECIMAL(5, 4), comment="RandomForest准确率")
    xgb_accuracy = Column(DECIMAL(5, 4), comment="XGBoost准确率")
    ensemble_accuracy = Column(DECIMAL(5, 4), comment="集成准确率")
    direction_accuracy = Column(DECIMAL(5, 4), comment="方向准确率")
    
    # 误差指标
    mae = Column(DECIMAL(10, 6), comment="平均绝对误差")
    rmse = Column(DECIMAL(10, 6), comment="均方根误差")
    mape = Column(DECIMAL(10, 6), comment="平均绝对百分比误差")
    
    # 配置版本
    config_version = Column(Integer, comment="使用的配置版本")
    
    # 样本数
    total_predictions = Column(Integer, comment="总预测数")
    validated_predictions = Column(Integer, comment="已验证预测数")
    
    # 时间戳
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'tracking_date': self.tracking_date.isoformat() if self.tracking_date else None,
            'knn_accuracy': float(self.knn_accuracy) if self.knn_accuracy else None,
            'rf_accuracy': float(self.rf_accuracy) if self.rf_accuracy else None,
            'xgb_accuracy': float(self.xgb_accuracy) if self.xgb_accuracy else None,
            'ensemble_accuracy': float(self.ensemble_accuracy) if self.ensemble_accuracy else None,
            'direction_accuracy': float(self.direction_accuracy) if self.direction_accuracy else None,
            'mae': float(self.mae) if self.mae else None,
            'rmse': float(self.rmse) if self.rmse else None,
            'mape': float(self.mape) if self.mape else None,
            'config_version': self.config_version,
            'total_predictions': self.total_predictions,
            'validated_predictions': self.validated_predictions,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f"<KNNModelPerformanceTracking(date='{self.tracking_date}', config_v={self.config_version})>"

