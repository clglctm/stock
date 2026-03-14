"""
LSTM-KNN AI分析报告数据模型
============================

定义LSTM-KNN AI分析报告表的数据库模型：
- LstmKnnAI: LSTM-KNN AI分析报告表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

from sqlalchemy import Column, BigInteger, Text, TIMESTAMP, CheckConstraint
from sqlalchemy.sql import func
from app.core.database import Base
from typing import Optional


class LstmKnnAI(Base):
    """LSTM-KNN AI分析报告表"""
    __tablename__ = "lstm_knn_ai"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="自动生成的唯一序号")
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="报告创建时间"
    )
    ai_report = Column(Text, nullable=False, comment="AI生成的分析报告内容（长文本，可变长度）")
    
    # 约束：确保报告内容不为空
    __table_args__ = (
        CheckConstraint('LENGTH(TRIM(ai_report)) > 0', name='chk_ai_report_not_empty'),
    )
    
    def __repr__(self):
        return f"<LstmKnnAI(id={self.id}, created_at='{self.created_at}')>"
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'ai_report': self.ai_report
        }

