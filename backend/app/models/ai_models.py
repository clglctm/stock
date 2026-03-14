"""
AI分析服务数据库模型
"""
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, JSON, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class AIAnalysisRecord(Base):
    """AI分析记录表"""
    __tablename__ = "ai_analysis_records"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), nullable=False, index=True)
    stock_name = Column(String(100), nullable=True)
    analysis_type = Column(String(20), nullable=False)  # trend, pattern, support_resistance, etc.
    model_used = Column(String(50), nullable=False)  # deepseek, qwen, fusion
    prompt_version = Column(String(20), nullable=True)
    
    # 分析结果
    result_data = Column(JSON, nullable=False)  # 完整的分析结果JSON
    confidence_score = Column(Float, nullable=False)
    risk_level = Column(String(10), nullable=True)  # low, medium, high
    
    # 预测相关
    prediction_data = Column(JSON, nullable=True)  # 预测结果
    sentiment_score = Column(Float, nullable=True)  # 情感分析分数
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    
    # 关联的反馈记录
    feedbacks = relationship("AILearningFeedback", back_populates="analysis_record")

class AILearningFeedback(Base):
    """AI学习反馈表"""
    __tablename__ = "ai_learning_feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("ai_analysis_records.id"), nullable=False)
    
    # 用户反馈
    user_id = Column(String(50), nullable=True)  # 用户标识（可选）
    user_rating = Column(Integer, nullable=False)  # 1-5分评分
    feedback_text = Column(Text, nullable=True)  # 文字反馈
    
    # 准确性评估
    accuracy_score = Column(Float, nullable=True)  # 0-1的准确性分数
    prediction_accuracy = Column(Float, nullable=True)  # 预测准确性
    
    # 是否有用
    is_helpful = Column(Boolean, nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    
    # 关联的分析记录
    analysis_record = relationship("AIAnalysisRecord", back_populates="feedbacks")

class AIModelPerformance(Base):
    """AI模型性能统计表"""
    __tablename__ = "ai_model_performance"
    
    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(50), nullable=False)  # deepseek, qwen, fusion
    
    # 统计周期
    date = Column(DateTime, nullable=False)
    period_type = Column(String(10), nullable=False)  # daily, weekly, monthly
    
    # 性能指标
    total_analyses = Column(Integer, default=0)
    total_feedbacks = Column(Integer, default=0)
    average_rating = Column(Float, nullable=True)
    average_confidence = Column(Float, nullable=True)
    average_accuracy = Column(Float, nullable=True)
    
    # 使用情况
    usage_count = Column(Integer, default=0)
    success_rate = Column(Float, nullable=True)  # 成功率
    
    # 权重信息
    current_weight = Column(Float, nullable=True)  # 当前权重
    
    created_at = Column(DateTime, default=datetime.now, nullable=False)

class AIPromptTemplate(Base):
    """AI提示词模板表"""
    __tablename__ = "ai_prompt_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    model_type = Column(String(20), nullable=False)  # deepseek, qwen
    analysis_type = Column(String(20), nullable=False)
    
    # 模板内容
    template_content = Column(Text, nullable=False)
    version = Column(String(20), nullable=False)
    
    # 性能统计
    usage_count = Column(Integer, default=0)
    average_rating = Column(Float, nullable=True)
    
    # 状态
    is_active = Column(Boolean, default=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)