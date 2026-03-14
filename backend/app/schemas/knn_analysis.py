"""
KNN分析Schema
==================

定义KNN分析验证表的Pydantic Schema：
- KNNAnalysisBase: 基础Schema
- KNNAnalysisCreate: 创建Schema
- KNNAnalysisUpdate: 更新Schema
- KNNAnalysisResponse: 响应Schema

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class KNNAnalysisBase(BaseModel):
    """KNN分析基础Schema"""
    stock_code: str = Field(..., max_length=10, description="股票代码")
    stock_name: str = Field(..., max_length=100, description="股票名称")
    direction: int = Field(default=0, ge=0, le=1, description="方向验证（0=未达到，1=已达到）")
    percent_20: int = Field(default=0, ge=0, le=1, description="20%价格点位验证（0=未达到，1=已达到）")
    percent_40: int = Field(default=0, ge=0, le=1, description="40%价格点位验证（0=未达到，1=已达到）")
    percent_60: int = Field(default=0, ge=0, le=1, description="60%价格点位验证（0=未达到，1=已达到）")
    percent_80: int = Field(default=0, ge=0, le=1, description="80%价格点位验证（0=未达到，1=已达到）")
    percent_100: int = Field(default=0, ge=0, le=1, description="100%价格点位验证（0=未达到，1=已达到）")
    confidence: Decimal = Field(default=0.00, ge=0.00, le=100.00, description="置信度百分比（0.00-100.00）")


class KNNAnalysisCreate(KNNAnalysisBase):
    """创建KNN分析记录Schema"""
    pass


class KNNAnalysisUpdate(BaseModel):
    """更新KNN分析记录Schema"""
    stock_code: Optional[str] = Field(None, max_length=10, description="股票代码")
    stock_name: Optional[str] = Field(None, max_length=100, description="股票名称")
    direction: Optional[int] = Field(None, ge=0, le=1, description="方向验证（0=未达到，1=已达到）")
    percent_20: Optional[int] = Field(None, ge=0, le=1, description="20%价格点位验证（0=未达到，1=已达到）")
    percent_40: Optional[int] = Field(None, ge=0, le=1, description="40%价格点位验证（0=未达到，1=已达到）")
    percent_60: Optional[int] = Field(None, ge=0, le=1, description="60%价格点位验证（0=未达到，1=已达到）")
    percent_80: Optional[int] = Field(None, ge=0, le=1, description="80%价格点位验证（0=未达到，1=已达到）")
    percent_100: Optional[int] = Field(None, ge=0, le=1, description="100%价格点位验证（0=未达到，1=已达到）")
    confidence: Optional[Decimal] = Field(None, ge=0.00, le=100.00, description="置信度百分比（0.00-100.00）")


class KNNAnalysisResponse(BaseModel):
    """KNN分析响应Schema"""
    id: int = Field(..., description="自动生成的唯一序号")
    stock_code: str = Field(..., max_length=10, description="股票代码")
    stock_name: str = Field(..., max_length=100, description="股票名称")
    direction: int = Field(default=0, ge=0, le=1, description="方向验证（0=未达到，1=已达到）")
    percent_20: int = Field(default=0, ge=0, le=1, description="20%价格点位验证（0=未达到，1=已达到）")
    percent_40: int = Field(default=0, ge=0, le=1, description="40%价格点位验证（0=未达到，1=已达到）")
    percent_60: int = Field(default=0, ge=0, le=1, description="60%价格点位验证（0=未达到，1=已达到）")
    percent_80: int = Field(default=0, ge=0, le=1, description="80%价格点位验证（0=未达到，1=已达到）")
    percent_100: int = Field(default=0, ge=0, le=1, description="100%价格点位验证（0=未达到，1=已达到）")
    confidence: float = Field(default=0.00, ge=0.00, le=100.00, description="置信度百分比（0.00-100.00）")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    
    class Config:
        from_attributes = True

