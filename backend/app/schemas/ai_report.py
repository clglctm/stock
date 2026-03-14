from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class AIReportBase(BaseModel):
    """AI报告基础模型"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")

class AIReportCreate(AIReportBase):
    """创建AI报告请求"""
    pass

class AIReportCreateRequest(BaseModel):
    """创建AI报告请求（完整版）"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    analysis_report: str = Field(..., description="AI分析报告内容")
    report_status: str = Field("completed", description="报告状态")
    generation_started_at: Optional[datetime] = Field(None, description="生成开始时间")
    generation_completed_at: Optional[datetime] = Field(None, description="生成完成时间")

class AIReportResponse(AIReportBase):
    """AI报告响应"""
    analysis_report: Optional[str] = Field(None, description="AI分析报告内容")
    report_status: str = Field(..., description="报告状态")
    generation_started_at: Optional[datetime] = Field(None, description="生成开始时间")
    generation_completed_at: Optional[datetime] = Field(None, description="生成完成时间")
    generation_error: Optional[str] = Field(None, description="生成错误信息")
    updated_at: datetime = Field(..., description="最后更新时间")
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        from_attributes = True

class AIReportGenerateRequest(BaseModel):
    """生成AI报告请求"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    force_regenerate: bool = Field(False, description="是否强制重新生成")

class AIReportUpdateContentRequest(BaseModel):
    """更新报告内容请求（用户编辑）"""
    analysis_report: str = Field(..., description="更新后的报告内容")

class AIReportStatusResponse(BaseModel):
    """报告状态响应"""
    stock_code: str
    report_status: str
    message: str
    updated_at: Optional[datetime] = None

