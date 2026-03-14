"""
AI智能选股推荐内容模型
====================

用于存储AI智能选股分析结果和推荐内容

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, DECIMAL, CheckConstraint
from sqlalchemy.sql import func
from app.core.database import Base


class AIStocks(Base):
    """AI智能选股推荐内容模型"""
    
    __tablename__ = "ai_stocks"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 时间字段
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # AI推荐内容相关字段
    ai_recommendation_content = Column(Text, nullable=False, comment="AI推荐内容（Markdown格式）")
    analysis_type = Column(String(50), default="comprehensive", nullable=False, comment="分析类型")
    model_used = Column(String(50), default="deepseek", nullable=False, comment="使用的AI模型")
    
    # 数据统计字段
    stocks_analyzed = Column(Integer, default=0, nullable=False, comment="分析的股票数量")
    data_source = Column(String(50), default="stock_kline_data", nullable=False, comment="数据来源")
    
    # 状态字段
    status = Column(String(20), default="completed", nullable=False, comment="状态：processing, completed, failed")
    error_message = Column(Text, nullable=True, comment="错误信息（如果有）")
    
    # 性能统计字段
    analysis_duration_ms = Column(Integer, nullable=True, comment="分析耗时（毫秒）")
    memory_usage_mb = Column(DECIMAL(10, 2), nullable=True, comment="内存使用量（MB）")
    
    # 进度追踪字段（阶段一新增）
    progress_percentage = Column(Integer, default=0, nullable=False, comment="进度百分比 0-100")
    processed_stocks = Column(Integer, default=0, nullable=False, comment="已处理的股票数量")
    total_stocks = Column(Integer, default=0, nullable=False, comment="总股票数量")
    
    # 缓存相关字段（阶段三新增）
    analysis_metadata = Column(Text, nullable=True, comment="分析元数据（JSON格式，存储股票列表等）")
    cached_stock_codes = Column(Text, nullable=True, comment="缓存的股票代码列表（逗号分隔）")
    
    # 约束
    __table_args__ = (
        CheckConstraint("status IN ('processing', 'completed', 'failed')", name='ai_stocks_status_check'),
    )
    
    def __repr__(self):
        return f"<AIStocks(id={self.id}, created_at={self.created_at}, stocks_analyzed={self.stocks_analyzed}, status={self.status})>"
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "ai_recommendation_content": self.ai_recommendation_content,
            "analysis_type": self.analysis_type,
            "model_used": self.model_used,
            "stocks_analyzed": self.stocks_analyzed,
            "data_source": self.data_source,
            "status": self.status,
            "error_message": self.error_message,
            "analysis_duration_ms": self.analysis_duration_ms,
            "memory_usage_mb": float(self.memory_usage_mb) if self.memory_usage_mb else None,
            "progress_percentage": self.progress_percentage,
            "processed_stocks": self.processed_stocks,
            "total_stocks": self.total_stocks,
            "analysis_metadata": self.analysis_metadata,
            "cached_stock_codes": self.cached_stock_codes,
        }
