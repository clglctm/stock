from sqlalchemy import Column, Integer, String, Text, Float, JSON
from app.core.database import Base
from app.models.base import TimestampMixin

class AnalysisRecord(Base, TimestampMixin):
    """分析记录表"""
    __tablename__ = "analysis_records"
    
    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String(10), index=True, nullable=False, comment="股票代码")
    stock_name = Column(String(100), comment="股票名称")
    analysis_type = Column(String(20), comment="分析类型: technical/ai")
    technical_indicators = Column(JSON, comment="技术指标结果")
    ai_model = Column(String(20), comment="AI模型类型")
    ai_result = Column(Text, comment="AI分析结果")
    confidence_score = Column(Float, comment="置信度评分")