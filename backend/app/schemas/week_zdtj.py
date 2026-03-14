"""
每周交易日涨跌概率统计Schema
====================

定义每周交易日涨跌概率统计的Pydantic Schema：
- WeekZdtjBase: 基础Schema
- WeekZdtjCreate: 创建Schema
- WeekZdtjUpdate: 更新Schema
- WeekZdtjResponse: 响应Schema
- WeekZdtjStatisticsResponse: 统计响应Schema

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class WeekZdtjBase(BaseModel):
    """每周交易日涨跌概率统计基础Schema"""
    weekday: int = Field(..., ge=1, le=5, description="星期几：1=周一，2=周二，3=周三，4=周四，5=周五")
    up_probability: Decimal = Field(default=0.000, ge=0, le=1, description="上涨概率（存储为小数，如0.523表示52.3%）")
    down_probability: Decimal = Field(default=0.000, ge=0, le=1, description="下跌概率（存储为小数，如0.523表示52.3%）")
    total_trading_days: int = Field(default=0, ge=0, description="总交易天数")
    up_days: int = Field(default=0, ge=0, description="上涨天数")
    down_days: int = Field(default=0, ge=0, description="下跌天数")
    total_stocks: int = Field(default=0, ge=0, description="参与统计的股票数量")


class WeekZdtjCreate(WeekZdtjBase):
    """创建每周交易日涨跌概率统计记录Schema"""
    pass


class WeekZdtjUpdate(BaseModel):
    """更新每周交易日涨跌概率统计记录Schema"""
    up_probability: Optional[Decimal] = Field(None, ge=0, le=1, description="上涨概率（存储为小数，如0.523表示52.3%）")
    down_probability: Optional[Decimal] = Field(None, ge=0, le=1, description="下跌概率（存储为小数，如0.523表示52.3%）")
    total_trading_days: Optional[int] = Field(None, ge=0, description="总交易天数")
    up_days: Optional[int] = Field(None, ge=0, description="上涨天数")
    down_days: Optional[int] = Field(None, ge=0, description="下跌天数")
    total_stocks: Optional[int] = Field(None, ge=0, description="参与统计的股票数量")


class WeekZdtjResponse(BaseModel):
    """每周交易日涨跌概率统计响应Schema"""
    id: int = Field(..., description="自动生成的唯一序号")
    weekday: int = Field(..., ge=1, le=5, description="星期几：1=周一，2=周二，3=周三，4=周四，5=周五")
    up_probability: float = Field(..., ge=0, le=1, description="上涨概率（小数形式，如0.523表示52.3%）")
    down_probability: float = Field(..., ge=0, le=1, description="下跌概率（小数形式，如0.523表示52.3%）")
    total_trading_days: int = Field(..., ge=0, description="总交易天数")
    up_days: int = Field(..., ge=0, description="上涨天数")
    down_days: int = Field(..., ge=0, description="下跌天数")
    total_stocks: int = Field(..., ge=0, description="参与统计的股票数量")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    
    class Config:
        from_attributes = True


class WeekZdtjStatisticsResponse(BaseModel):
    """统计更新响应Schema"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    data: List[WeekZdtjResponse] = Field(..., description="更新后的数据列表")
    statistics: dict = Field(..., description="统计信息（总股票数、总交易天数等）")

