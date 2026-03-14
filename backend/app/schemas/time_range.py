"""
时间范围相关数据模型
==================

定义时间范围相关的Pydantic模型，用于API请求和响应。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class TimeRangeRequest(BaseModel):
    """时间范围请求模型"""
    start_date: str = Field(..., description="开始日期，格式：YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期，格式：YYYY-MM-DD")
    stock_code: Optional[str] = Field(None, description="股票代码，用于检测数据源时间范围")


class TimeRangeResponse(BaseModel):
    """时间范围响应模型"""
    user_start_date: str = Field(..., description="用户选择的开始日期")
    user_end_date: str = Field(..., description="用户选择的结束日期")
    adjusted_start_date: str = Field(..., description="调整后的开始日期")
    adjusted_end_date: str = Field(..., description="调整后的结束日期")
    available_start_date: str = Field(..., description="数据源可用开始日期")
    available_end_date: str = Field(..., description="数据源可用结束日期")
    adjustment_reason: str = Field(..., description="调整原因")
    data_count: int = Field(..., description="预计数据量")
    is_adjusted: bool = Field(..., description="是否进行了调整")


class DataSourceTimeRangeResponse(BaseModel):
    """数据源时间范围响应模型"""
    stock_code: str = Field(..., description="股票代码")
    data_source: str = Field(..., description="数据源名称")
    earliest_date: str = Field(..., description="最早可用日期")
    latest_date: str = Field(..., description="最晚可用日期")
    total_records: int = Field(..., description="总记录数")
    last_updated: datetime = Field(..., description="最后更新时间")


class TimeRangeSuggestion(BaseModel):
    """时间范围建议模型"""
    name: str = Field(..., description="建议名称")
    start_date: str = Field(..., description="建议开始日期")
    end_date: str = Field(..., description="建议结束日期")
    description: str = Field(..., description="建议描述")


class TimeRangeSuggestionsResponse(BaseModel):
    """时间范围建议响应模型"""
    stock_code: str = Field(..., description="股票代码")
    data_source: str = Field(..., description="数据源名称")
    suggestions: List[TimeRangeSuggestion] = Field(..., description="建议列表")


class SmartTimeRangeRequest(BaseModel):
    """智能时间范围请求模型"""
    stock_code: str = Field(..., description="股票代码")
    start_date: str = Field(..., description="开始日期，格式：YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期，格式：YYYY-MM-DD")
    data_source: str = Field(default="akshare", description="数据源名称")
    auto_adjust: bool = Field(default=True, description="是否自动调整时间范围")


class SmartTimeRangeResponse(BaseModel):
    """智能时间范围响应模型"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    time_range_info: Optional[TimeRangeResponse] = Field(None, description="时间范围信息")
    data_source_info: Optional[DataSourceTimeRangeResponse] = Field(None, description="数据源信息")
    suggestions: Optional[List[TimeRangeSuggestion]] = Field(None, description="时间范围建议")


class BatchTimeRangeRequest(BaseModel):
    """批量时间范围请求模型"""
    stock_codes: List[str] = Field(..., description="股票代码列表")
    start_date: str = Field(..., description="开始日期，格式：YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期，格式：YYYY-MM-DD")
    data_source: str = Field(default="akshare", description="数据源名称")
    auto_adjust: bool = Field(default=True, description="是否自动调整时间范围")


class BatchTimeRangeResponse(BaseModel):
    """批量时间范围响应模型"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    total_stocks: int = Field(..., description="总股票数")
    processed_stocks: int = Field(..., description="已处理股票数")
    results: List[Dict[str, Any]] = Field(..., description="处理结果列表")


class TimeRangeValidationRequest(BaseModel):
    """时间范围验证请求模型"""
    stock_code: str = Field(..., description="股票代码")
    start_date: str = Field(..., description="开始日期，格式：YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期，格式：YYYY-MM-DD")
    data_source: str = Field(default="akshare", description="数据源名称")


class TimeRangeValidationResponse(BaseModel):
    """时间范围验证响应模型"""
    is_valid: bool = Field(..., description="时间范围是否有效")
    message: str = Field(..., description="验证消息")
    adjusted_range: Optional[TimeRangeResponse] = Field(None, description="调整后的时间范围")
    data_source_info: Optional[DataSourceTimeRangeResponse] = Field(None, description="数据源信息")
