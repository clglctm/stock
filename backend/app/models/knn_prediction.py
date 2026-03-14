"""
KNN预测系统数据模型
==================

定义KNN股票价格预测系统的数据库模型：
- KNNPrediction: 预测记录表
- KNNPredictionFeedback: 预测反馈表
- PredictionValidationTask: 预测验证任务表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from sqlalchemy import Column, Integer, String, Date, DECIMAL, Boolean, JSON, TIMESTAMP, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import TimestampMixin
from datetime import datetime


class KNNPrediction(Base, TimestampMixin):
    """KNN预测记录表"""
    __tablename__ = "knn_predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(String(50), unique=True, nullable=False, index=True, comment="预测ID")
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), comment="股票名称")
    
    # 预测参数
    prediction_days = Column(Integer, nullable=False, comment="预测天数（1, 2, 3）")
    k_value = Column(Integer, nullable=False, comment="KNN的K值")

    # 关联关系
    feedbacks = relationship("KNNPredictionFeedback", back_populates="prediction", cascade="all, delete-orphan")
    validation_tasks = relationship("PredictionValidationTask", back_populates="prediction", cascade="all, delete-orphan")
    feature_config = Column(JSON, nullable=False, comment="特征配置")
    
    # 预测结果
    predicted_price = Column(DECIMAL(10, 3), comment="预测价格")
    predicted_change_percent = Column(DECIMAL(10, 4), comment="预测涨跌幅")
    confidence_score = Column(DECIMAL(5, 4), comment="置信度 0-1")
    price_range_low = Column(DECIMAL(10, 3), comment="价格区间下限")
    price_range_high = Column(DECIMAL(10, 3), comment="价格区间上限")
    
    # 预测详情
    current_price = Column(DECIMAL(10, 3), comment="预测时的当前价格")
    similar_cases = Column(JSON, comment="K个相似案例")
    feature_importance = Column(JSON, comment="特征重要性")
    
    # 验证相关
    validation_date = Column(Date, comment="验证日期")
    actual_price = Column(DECIMAL(10, 3), comment="实际价格")
    actual_change_percent = Column(DECIMAL(10, 4), comment="实际涨跌幅")
    prediction_error = Column(DECIMAL(10, 4), comment="预测误差")
    is_validated = Column(Boolean, default=False, comment="是否已验证")
    
    # 关联关系
    feedbacks = relationship("KNNPredictionFeedback", back_populates="prediction", cascade="all, delete-orphan")
    validation_tasks = relationship("PredictionValidationTask", back_populates="prediction", cascade="all, delete-orphan")
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'prediction_id': self.prediction_id,
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'prediction_days': self.prediction_days,
            'k_value': self.k_value,
            'feature_config': self.feature_config,
            'predicted_price': float(self.predicted_price) if self.predicted_price else None,
            'predicted_change_percent': float(self.predicted_change_percent) if self.predicted_change_percent else None,
            'confidence_score': float(self.confidence_score) if self.confidence_score else None,
            'price_range_low': float(self.price_range_low) if self.price_range_low else None,
            'price_range_high': float(self.price_range_high) if self.price_range_high else None,
            'current_price': float(self.current_price) if self.current_price else None,
            'similar_cases': self.similar_cases,
            'feature_importance': self.feature_importance,
            'validation_date': self.validation_date.isoformat() if self.validation_date else None,
            'actual_price': float(self.actual_price) if self.actual_price else None,
            'actual_change_percent': float(self.actual_change_percent) if self.actual_change_percent else None,
            'prediction_error': float(self.prediction_error) if self.prediction_error else None,
            'is_validated': self.is_validated,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class KNNPredictionFeedback(Base):
    """KNN预测反馈表"""
    __tablename__ = "knn_prediction_feedbacks"
    
    id = Column(Integer, primary_key=True, index=True)
    feedback_id = Column(String(50), unique=True, nullable=False, index=True, comment="反馈ID")
    prediction_id = Column(String(50), ForeignKey("knn_predictions.prediction_id", ondelete="CASCADE"), nullable=False, comment="预测ID")
    
    # 用户反馈
    user_rating = Column(Integer, comment="1-5星评分")
    is_helpful = Column(Boolean, comment="是否有帮助")
    feedback_text = Column(Text, comment="反馈文字")
    
    # 准确性评估
    price_accuracy_score = Column(DECIMAL(5, 4), comment="价格准确性 0-1")
    trend_accuracy_score = Column(DECIMAL(5, 4), comment="趋势准确性 0-1")
    
    # 反馈时间
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    
    # 关联关系
    prediction = relationship("KNNPrediction", back_populates="feedbacks")
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'feedback_id': self.feedback_id,
            'prediction_id': self.prediction_id,
            'user_rating': self.user_rating,
            'is_helpful': self.is_helpful,
            'feedback_text': self.feedback_text,
            'price_accuracy_score': float(self.price_accuracy_score) if self.price_accuracy_score else None,
            'trend_accuracy_score': float(self.trend_accuracy_score) if self.trend_accuracy_score else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PredictionValidationTask(Base):
    """预测验证任务表"""
    __tablename__ = "prediction_validation_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(50), unique=True, nullable=False, index=True, comment="任务ID")
    prediction_id = Column(String(50), ForeignKey("knn_predictions.prediction_id", ondelete="CASCADE"), nullable=False, comment="预测ID")
    
    # 任务信息
    validation_date = Column(Date, nullable=False, index=True, comment="验证日期")
    status = Column(String(20), default='pending', index=True, comment="状态：pending, completed, failed")
    
    # 执行信息
    executed_at = Column(TIMESTAMP, comment="执行时间")
    error_message = Column(Text, comment="错误信息")
    
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    
    # 关联关系
    prediction = relationship("KNNPrediction", back_populates="validation_tasks")
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'task_id': self.task_id,
            'prediction_id': self.prediction_id,
            'validation_date': self.validation_date.isoformat() if self.validation_date else None,
            'status': self.status,
            'executed_at': self.executed_at.isoformat() if self.executed_at else None,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

