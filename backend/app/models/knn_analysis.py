"""
KNN分析数据模型
==================

定义KNN分析验证表的数据库模型：
- KNNAnalysis: KNN分析验证记录表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

from sqlalchemy import Column, Integer, String, SmallInteger, TIMESTAMP, CheckConstraint, DECIMAL
from app.core.database import Base
from datetime import datetime
from typing import Optional


class KNNAnalysis(Base):
    """KNN分析验证表"""
    __tablename__ = "knn_analysis"
    
    id = Column(Integer, primary_key=True, index=True, comment="自动生成的唯一序号")
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")
    
    # 验证字段（0表示未达到，1表示已达到）
    direction = Column(SmallInteger, nullable=False, default=0, comment="方向验证（0=未达到，1=已达到）")
    percent_20 = Column(SmallInteger, nullable=False, default=0, comment="20%价格点位验证（0=未达到，1=已达到）")
    percent_40 = Column(SmallInteger, nullable=False, default=0, comment="40%价格点位验证（0=未达到，1=已达到）")
    percent_60 = Column(SmallInteger, nullable=False, default=0, comment="60%价格点位验证（0=未达到，1=已达到）")
    percent_80 = Column(SmallInteger, nullable=False, default=0, comment="80%价格点位验证（0=未达到，1=已达到）")
    percent_100 = Column(SmallInteger, nullable=False, default=0, comment="100%价格点位验证（0=未达到，1=已达到）")
    
    # 置信度字段
    confidence = Column(DECIMAL(5, 2), nullable=False, default=0.00, comment="置信度百分比（0.00-100.00）")
    
    # 时间戳
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    
    # 约束：确保值只能是0或1
    __table_args__ = (
        CheckConstraint('direction IN (0, 1)', name='chk_direction'),
        CheckConstraint('percent_20 IN (0, 1)', name='chk_percent_20'),
        CheckConstraint('percent_40 IN (0, 1)', name='chk_percent_40'),
        CheckConstraint('percent_60 IN (0, 1)', name='chk_percent_60'),
        CheckConstraint('percent_80 IN (0, 1)', name='chk_percent_80'),
        CheckConstraint('percent_100 IN (0, 1)', name='chk_percent_100'),
    )
    
    def __repr__(self):
        return f"<KNNAnalysis(id={self.id}, stock_code='{self.stock_code}', stock_name='{self.stock_name}')>"

