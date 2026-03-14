"""
短线技术选股Schema
==================

定义短线技术选股的Pydantic Schema：
- ShortTermInvestingItem: 单个选股结果
- ShortTermInvestingListResponse: 选股清单响应
- ReselectRequest: 重新选股请求
- ProgressResponse: 选股进度响应

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-01-26
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date, datetime


class ShortTermInvestingItem(BaseModel):
    """单个选股结果Schema"""
    id: int = Field(..., description="记录ID")
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    current_price: float = Field(..., description="当前价格")
    short_term_technique: str = Field(..., description="短线技术名称")
    created_at: str = Field(..., description="创建时间")


class ShortTermInvestingListResponse(BaseModel):
    """选股清单响应Schema"""
    success: bool = Field(..., description="是否成功")
    data: List[ShortTermInvestingItem] = Field(..., description="选股清单")
    total: int = Field(..., description="总数")
    selected_date: Optional[str] = Field(None, description="选中的日期")
    message: Optional[str] = Field(None, description="消息")


class ReselectRequest(BaseModel):
    """重新选股请求Schema"""
    technique: str = Field(..., description="短线技术名称（如：巨力飞天）")


class ReselectResponse(BaseModel):
    """重新选股响应Schema"""
    success: bool = Field(..., description="是否成功")
    task_id: Optional[str] = Field(None, description="任务ID（用于查询进度）")
    message: str = Field(..., description="消息")


class ProgressResponse(BaseModel):
    """选股进度响应Schema"""
    success: bool = Field(..., description="是否成功")
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="任务状态：running, completed, failed")
    progress: float = Field(..., ge=0.0, le=100.0, description="进度百分比（0-100）")
    current: int = Field(..., description="当前处理股票数")
    total: int = Field(..., description="总股票数")
    found: int = Field(..., description="已找到符合条件的股票数")
    message: Optional[str] = Field(None, description="消息")
