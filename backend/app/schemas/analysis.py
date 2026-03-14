from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

class TechnicalAnalysisRequest(BaseModel):
    """技术分析请求模型"""
    stock_code: str = Field(..., description="股票代码")
    indicators: List[str] = Field(..., description="技术指标列表", example=["MA", "RSI", "MACD"])
    period: Optional[str] = Field("daily", description="数据周期")
    limit: Optional[int] = Field(100, ge=10, le=1000, description="计算数据量")
    
    @validator('indicators')
    def validate_indicators(cls, v):
        valid_indicators = ['MA', 'EMA', 'RSI', 'MACD', 'KDJ', 'BOLL', 'CCI', 'ROC', 'WILLR']
        for indicator in v:
            if indicator.upper() not in valid_indicators:
                raise ValueError(f'不支持的技术指标: {indicator}')
        return [i.upper() for i in v]

class IndicatorResult(BaseModel):
    """单个技术指标结果模型"""
    name: str = Field(..., description="指标名称")
    values: Dict[str, Any] = Field(..., description="指标计算结果")
    signal: Optional[str] = Field(None, description="信号判断")
    description: Optional[str] = Field(None, description="指标说明")

class TechnicalAnalysisResponse(BaseModel):
    """技术分析响应模型"""
    stock_code: str
    stock_name: Optional[str] = None
    indicators: List[IndicatorResult]
    analysis_time: datetime = Field(default_factory=datetime.now)
    period: str
    data_points: int = Field(..., description="分析数据点数量")

class BatchAnalysisRequest(BaseModel):
    """批量分析请求模型"""
    operations: List[Dict[str, Any]] = Field(..., description="批量操作列表")
    
    @validator('operations')
    def validate_operations(cls, v):
        if len(v) > 10:
            raise ValueError('批量操作数量不能超过10个')
        
        valid_actions = ['get_detail', 'get_history', 'calculate_indicators', 'get_realtime']
        for op in v:
            if 'action' not in op:
                raise ValueError('操作必须包含action字段')
            if op['action'] not in valid_actions:
                raise ValueError(f'不支持的操作类型: {op["action"]}')
        return v

class BatchOperation(BaseModel):
    """批量操作模型"""
    action: str = Field(..., description="操作类型")
    stock_code: str = Field(..., description="股票代码")
    params: Optional[Dict[str, Any]] = Field(None, description="操作参数")

class BatchOperationResult(BaseModel):
    """批量操作结果模型"""
    operation_id: str = Field(..., description="操作ID")
    action: str = Field(..., description="操作类型")
    stock_code: str = Field(..., description="股票代码")
    success: bool = Field(..., description="操作是否成功")
    data: Optional[Any] = Field(None, description="操作结果数据")
    error: Optional[str] = Field(None, description="错误信息")
    execution_time: Optional[str] = Field(None, description="执行时间")

class BatchAnalysisResponse(BaseModel):
    """批量分析响应模型"""
    total_operations: int = Field(..., description="总操作数")
    successful_operations: int = Field(..., description="成功操作数")
    failed_operations: int = Field(..., description="失败操作数")
    results: List[BatchOperationResult] = Field(..., description="操作结果列表")
    execution_summary: Dict[str, Any] = Field(..., description="执行摘要")

class AIAnalysisRequest(BaseModel):
    """AI分析请求模型"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: Optional[str] = Field(None, description="股票名称")
    analysis_type: str = Field(..., description="分析类型", example="trend")
    model: Optional[str] = Field("deepseek", description="AI模型类型")
    time_range: Optional[str] = Field("1m", description="分析时间范围")
    include_technical: Optional[bool] = Field(True, description="是否包含技术指标")
    financial_data: Optional[dict] = Field(None, description="财务数据")
    custom_prompt: Optional[str] = Field(None, description="自定义提示词")
    
    @validator('analysis_type')
    def validate_analysis_type(cls, v):
        valid_types = ['trend', 'pattern', 'support_resistance', 'volatility', 'comprehensive', 'industry']
        if v not in valid_types:
            raise ValueError(f'不支持的分析类型: {v}')
        return v

class AIAnalysisResponse(BaseModel):
    """AI分析响应模型"""
    stock_code: str
    stock_name: Optional[str] = None
    analysis_type: str
    model: str
    summary: str = Field(..., description="分析摘要")
    recommendation: str = Field(..., description="投资建议")
    confidence: float = Field(..., ge=0, le=1, description="置信度")
    risk_level: str = Field(..., description="风险等级")
    key_points: List[str] = Field(..., description="关键分析点")
    technical_support: Optional[Dict[str, Any]] = Field(None, description="技术指标支撑")
    analysis_time: datetime = Field(default_factory=datetime.now)

class AnalysisErrorResponse(BaseModel):
    """分析错误响应模型"""
    error_code: str = Field(..., description="错误代码")
    error_message: str = Field(..., description="错误消息")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    suggestions: Optional[List[str]] = Field(None, description="解决建议")
    documentation_url: Optional[str] = Field(None, description="文档链接")