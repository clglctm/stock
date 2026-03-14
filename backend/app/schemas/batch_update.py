"""
批量更新相关Schema
=================

定义批量更新API的请求和响应模型

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class BatchUpdateTaskStatus(str, Enum):
    """批量更新任务状态枚举"""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    COMPLETED_WITH_ERRORS = "COMPLETED_WITH_ERRORS"


class BatchUpdateTaskCreate(BaseModel):
    """创建批量更新任务请求"""
    force_refresh: bool = Field(False, description="是否强制刷新所有数据")
    batch_size: int = Field(10, ge=1, le=50, description="批处理大小")


class BatchUpdateTaskUpdate(BaseModel):
    """更新批量更新任务请求"""
    status: Optional[BatchUpdateTaskStatus] = None
    processed_stocks: Optional[int] = None
    successful_updates: Optional[int] = None
    failed_updates: Optional[int] = None
    current_stage: Optional[str] = None
    estimated_time_remaining_seconds: Optional[int] = None
    end_time: Optional[datetime] = None


class BatchUpdateTaskResponse(BaseModel):
    """批量更新任务响应"""
    task_id: str = Field(..., description="任务唯一标识符")
    status: BatchUpdateTaskStatus = Field(..., description="任务状态")
    total_stocks: int = Field(..., description="总股票数量")
    processed_stocks: int = Field(0, description="已处理股票数量")
    successful_updates: int = Field(0, description="成功更新数量")
    failed_updates: int = Field(0, description="失败更新数量")
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    force_refresh: bool = Field(False, description="是否强制刷新")
    batch_size: int = Field(10, description="批处理大小")
    current_stage: Optional[str] = Field(None, description="当前阶段")
    estimated_time_remaining_seconds: Optional[int] = Field(None, description="预计剩余时间(秒)")
    last_updated: Optional[datetime] = Field(None, description="最后更新时间")


class BatchUpdateProgressResponse(BaseModel):
    """批量更新进度响应 - 支持四步骤进度"""
    task_id: str = Field(..., description="任务唯一标识符")
    status: BatchUpdateTaskStatus = Field(..., description="任务状态")
    total_stocks: int = Field(..., description="总股票数量")
    processed_stocks: int = Field(0, description="已处理股票数量")
    successful_updates: int = Field(0, description="成功更新数量")
    failed_updates: int = Field(0, description="失败更新数量")
    progress_percent: float = Field(0.0, description="进度百分比")
    current_stage: Optional[str] = Field(None, description="当前阶段")
    estimated_time_remaining_seconds: Optional[int] = Field(None, description="预计剩余时间(秒)")
    
    # 新增：四步骤进度详情
    stage_progress: Dict[str, Dict[str, Any]] = Field(default_factory=dict, description="各阶段进度详情")
    stage_stats: Dict[str, Dict[str, Any]] = Field(default_factory=dict, description="各阶段统计信息")
    active_stage: Optional[str] = Field(None, description="当前活跃阶段")
    
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    last_updated: Optional[datetime] = Field(None, description="最后更新时间")
    force_refresh: bool = Field(False, description="是否强制刷新")
    batch_size: int = Field(10, description="批处理大小")


class BatchUpdateTaskLogResponse(BaseModel):
    """批量更新任务日志响应"""
    log_id: int = Field(..., description="日志ID")
    task_id: str = Field(..., description="任务ID")
    timestamp: datetime = Field(..., description="时间戳")
    log_level: Optional[str] = Field(None, description="日志级别")
    message: Optional[str] = Field(None, description="日志消息")
    stock_code: Optional[str] = Field(None, description="股票代码")
    error_details: Optional[str] = Field(None, description="错误详情")


class BatchUpdateStartResponse(BaseModel):
    """批量更新启动响应"""
    task_id: str = Field(..., description="任务唯一标识符")
    status: str = Field(..., description="任务状态")
    message: str = Field(..., description="响应消息")
    force_refresh: bool = Field(False, description="是否强制刷新")
    batch_size: int = Field(10, description="批处理大小")


class BatchUpdateCancelResponse(BaseModel):
    """批量更新取消响应"""
    task_id: str = Field(..., description="任务唯一标识符")
    status: str = Field(..., description="任务状态")
    message: str = Field(..., description="响应消息")
