"""
批量更新相关数据模型
==================

定义批量更新任务和日志的数据模型

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base


class BatchUpdateTask(Base):
    """批量更新任务表"""
    __tablename__ = "batch_update_tasks"
    
    task_id = Column(String(36), primary_key=True, comment="任务唯一标识符")
    status = Column(String(20), nullable=False, default="pending", comment="任务状态: pending, running, completed, failed, cancelled")
    total_stocks = Column(Integer, nullable=False, comment="总股票数量")
    processed_stocks = Column(Integer, default=0, comment="已处理股票数量")
    error_count = Column(Integer, default=0, comment="错误数量")
    success_count = Column(Integer, default=0, comment="成功数量")
    force_refresh = Column(Boolean, default=False, comment="是否强制刷新")
    batch_size = Column(Integer, default=10, comment="批处理大小")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    started_at = Column(DateTime, comment="开始时间")
    completed_at = Column(DateTime, comment="完成时间")
    error_message = Column(Text, comment="错误消息")
    
    # 关系
    logs = relationship("BatchUpdateTaskLog", back_populates="task", cascade="all, delete-orphan")


class BatchUpdateTaskLog(Base):
    """批量更新任务日志表"""
    __tablename__ = "batch_update_task_logs"
    
    log_id = Column(Integer, primary_key=True, autoincrement=True, comment="日志ID")
    task_id = Column(String(255), ForeignKey("batch_update_tasks.task_id", ondelete="CASCADE"), nullable=False, comment="任务ID")
    timestamp = Column(DateTime, default=datetime.now, comment="时间戳")
    log_level = Column(String(50), comment="日志级别: INFO, WARNING, ERROR, CRITICAL")
    message = Column(Text, comment="日志消息")
    stock_code = Column(String(255), comment="股票代码")
    error_details = Column(Text, comment="错误详情")
    
    # 关系
    task = relationship("BatchUpdateTask", back_populates="logs")
