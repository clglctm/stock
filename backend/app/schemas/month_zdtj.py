"""
每月涨跌概率统计Schema
====================

定义每月涨跌概率统计的Pydantic Schema：
- MonthZdtjBase: 基础Schema
- MonthZdtjCreate: 创建Schema
- MonthZdtjUpdate: 更新Schema
- MonthZdtjResponse: 响应Schema
- MonthZdtjStatisticsResponse: 统计响应Schema

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-29
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class MonthZdtjBase(BaseModel):
    """每月涨跌概率统计基础Schema"""
    month: int = Field(..., ge=1, le=12, description="月份：1=1月，2=2月，3=3月，4=4月，5=5月，6=6月，7=7月，8=8月，9=9月，10=10月，11=11月，12=12月")
    up_probability: Decimal = Field(default=0.000, ge=0, le=1, description="上涨概率（存储为小数，如0.523表示52.3%）")
    down_probability: Decimal = Field(default=0.000, ge=0, le=1, description="下跌概率（存储为小数，如0.523表示52.3%）")
    total_trading_days: int = Field(default=0, ge=0, description="总交易天数")
    up_days: int = Field(default=0, ge=0, description="上涨天数")
    down_days: int = Field(default=0, ge=0, description="下跌天数")
    total_stocks: int = Field(default=0, ge=0, description="参与统计的股票数量")


class MonthZdtjCreate(MonthZdtjBase):
    """创建每月涨跌概率统计记录Schema"""
    pass


class MonthZdtjUpdate(BaseModel):
    """更新每月涨跌概率统计记录Schema"""
    up_probability: Optional[Decimal] = Field(None, ge=0, le=1, description="上涨概率（存储为小数，如0.523表示52.3%）")
    down_probability: Optional[Decimal] = Field(None, ge=0, le=1, description="下跌概率（存储为小数，如0.523表示52.3%）")
    total_trading_days: Optional[int] = Field(None, ge=0, description="总交易天数")
    up_days: Optional[int] = Field(None, ge=0, description="上涨天数")
    down_days: Optional[int] = Field(None, ge=0, description="下跌天数")
    total_stocks: Optional[int] = Field(None, ge=0, description="参与统计的股票数量")


class MonthZdtjResponse(BaseModel):
    """每月涨跌概率统计响应Schema"""
    id: int = Field(..., description="自动生成的唯一序号")
    month: int = Field(..., ge=1, le=12, description="月份：1=1月，2=2月，3=3月，4=4月，5=5月，6=6月，7=7月，8=8月，9=9月，10=10月，11=11月，12=12月")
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


class MonthZdtjStatisticsResponse(BaseModel):
    """统计更新响应Schema"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    data: List[MonthZdtjResponse] = Field(..., description="更新后的数据列表")
    statistics: dict = Field(..., description="统计信息（总股票数、总交易天数等）")
