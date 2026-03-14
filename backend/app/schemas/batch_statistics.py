"""
批量统计Schema模块
==================

定义批量统计相关的Pydantic模型

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from pydantic import BaseModel
from typing import Optional, List
from decimal import Decimal


class BatchStatisticsData(BaseModel):
    """批量统计数据"""
    id: Optional[int] = None
    total_count: int
    direction_total_count: int
    direction_correct_count: int
    direction_percent: float  # 小数形式，如0.882
    day1_correct_count: int
    day1_percent: float
    day2_correct_count: int
    day2_percent: float
    day3_correct_count: int
    day3_percent: float
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    class Config:
        from_attributes = True


class BatchStatisticsResponse(BaseModel):
    """批量统计响应"""
    success: bool
    total_records: int
    processed_records: int
    failed_records: int
    failed_details: Optional[List[str]] = None
    statistics: BatchStatisticsData


class BatchStatisticsUploadResponse(BaseModel):
    """批量统计上传响应"""
    success: bool
    message: str
    total_records: int
    processed_records: int
    failed_records: int
    failed_details: Optional[List[str]] = None
    statistics: Optional[BatchStatisticsData] = None

