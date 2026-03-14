"""
简化的数据源相关数据库模型
移除智能选择相关的复杂字段，专注于基本功能
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, DECIMAL, JSON
from sqlalchemy.sql import func
from app.models.base import Base

class DataSourceConfig(Base):
    """简化的数据源配置模型"""
    __tablename__ = "data_source_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    enabled = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)
    config = Column(JSON)
    created_at = Column(DateTime, default=func.current_timestamp())
    updated_at = Column(DateTime, default=func.current_timestamp(), onupdate=func.current_timestamp())

class DataSourceStatus(Base):
    """简化的数据源状态模型"""
    __tablename__ = "data_source_status"
    
    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String(100), nullable=False, index=True)
    status = Column(String(20), default='unknown')  # healthy, warning, error, unknown
    last_check = Column(DateTime, default=func.current_timestamp())
    response_time = Column(DECIMAL(10, 3))
    error_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.current_timestamp())
    updated_at = Column(DateTime, default=func.current_timestamp(), onupdate=func.current_timestamp())

class DataSourceRequest(Base):
    """简化的数据源请求历史模型"""
    __tablename__ = "data_source_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String(100), nullable=False, index=True)
    symbol = Column(String(20), index=True)
    success = Column(Boolean, nullable=False)
    response_time = Column(DECIMAL(10, 3))
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.current_timestamp(), index=True)
