"""
AI KNN报告Schema
================

定义AI KNN分析报告的数据模型和验证规则

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class AIKNNReportBase(BaseModel):
    """AI KNN报告基础模型"""
    ai_report: str = Field(..., description="AI分析报告内容（Markdown格式）")


class AIKNNReportCreate(AIKNNReportBase):
    """创建AI KNN报告请求模型"""
    pass


class AIKNNReportResponse(BaseModel):
    """AI KNN报告响应模型"""
    id: int = Field(..., description="报告ID")
    created_at: datetime = Field(..., description="创建时间")
    ai_report: str = Field(..., description="AI分析报告内容")
    
    class Config:
        from_attributes = True


class AIKNNReportListResponse(BaseModel):
    """AI KNN报告列表响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Optional[AIKNNReportResponse] = Field(None, description="报告数据")
    message: str = Field(..., description="响应消息")

