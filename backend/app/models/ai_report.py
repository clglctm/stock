from sqlalchemy import Column, String, Text, TIMESTAMP, CheckConstraint
from sqlalchemy.sql import func
from app.core.database import Base

class AIReport(Base):
    """AI分析报告模型"""
    __tablename__ = "ai_report"
    
    stock_code = Column(String(10), primary_key=True, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    analysis_report = Column(Text, nullable=True, comment="AI分析报告内容（Markdown格式）")
    report_status = Column(
        String(20), 
        nullable=False, 
        default='empty',
        comment="报告状态：empty, generating, completed, failed"
    )
    generation_started_at = Column(TIMESTAMP, nullable=True, comment="生成开始时间")
    generation_completed_at = Column(TIMESTAMP, nullable=True, comment="生成完成时间")
    generation_error = Column(Text, nullable=True, comment="生成错误信息")
    updated_at = Column(
        TIMESTAMP,
        nullable=False,
        default=func.now(),
        onupdate=func.now(),
        comment="最后更新时间"
    )
    created_at = Column(
        TIMESTAMP,
        nullable=False,
        default=func.now(),
        comment="创建时间"
    )
    
    __table_args__ = (
        CheckConstraint(
            "report_status IN ('empty', 'generating', 'completed', 'failed')",
            name='chk_report_status'
        ),
    )

