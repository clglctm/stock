from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, date as date_type

# 数据创建模型
class StockCreate(BaseModel):
    """股票创建模型"""
    code: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    market: str = Field(..., description="市场类型")
    industry: Optional[str] = Field(None, description="所属行业")

class StockDataCreate(BaseModel):
    """股票数据创建模型"""
    stock_code: str = Field(..., description="股票代码")
    date: date_type = Field(..., description="交易日期")
    open_price: float = Field(..., description="开盘价")
    close_price: float = Field(..., description="收盘价")
    high_price: float = Field(..., description="最高价")
    low_price: float = Field(..., description="最低价")
    volume: int = Field(..., description="成交量")
    turnover: Optional[float] = Field(None, description="成交额")

class StockSearchRequest(BaseModel):
    """股票搜索请求模型"""
    query: str = Field(..., min_length=1, max_length=50, description="搜索关键词")
    limit: Optional[int] = Field(10, ge=1, le=50, description="返回结果数量限制")
    intelligent: Optional[bool] = Field(False, description="是否启用智能搜索")

class StockBasicInfo(BaseModel):
    """股票基础信息模型"""
    code: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    market: str = Field(..., description="市场类型")
    industry: Optional[str] = Field(None, description="所属行业")

class StockRealtimeData(BaseModel):
    """股票实时数据模型"""
    current_price: Optional[float] = Field(None, description="当前价格")
    change_amount: Optional[float] = Field(None, description="涨跌金额")
    change_percent: Optional[float] = Field(None, description="涨跌百分比")
    volume: Optional[int] = Field(None, description="成交量")
    turnover: Optional[float] = Field(None, description="成交额")
    high: Optional[float] = Field(None, description="最高价")
    low: Optional[float] = Field(None, description="最低价")
    open_price: Optional[float] = Field(None, description="开盘价")
    pre_close: Optional[float] = Field(None, description="昨收价")

class StockSearchResponse(BaseModel):
    """股票搜索响应模型"""
    stocks: List[StockBasicInfo]
    total: int = Field(..., description="总结果数")
    search_interpretation: Optional[str] = Field(None, description="搜索意图解释")

class StockDetailResponse(BaseModel):
    """股票详情响应模型"""
    basic_info: StockBasicInfo
    realtime_data: Optional[StockRealtimeData] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class HistoryDataRequest(BaseModel):
    """历史数据请求模型"""
    stock_code: str = Field(..., description="股票代码")
    start_date: Optional[str] = Field(None, description="开始日期 YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="结束日期 YYYY-MM-DD")
    period: Optional[str] = Field("daily", description="数据周期")
    limit: Optional[int] = Field(100, ge=1, le=1000, description="数据条数限制")
    
    @validator('start_date', 'end_date')
    def validate_date_format(cls, v):
        if v is not None:
            try:
                datetime.strptime(v, '%Y-%m-%d')
            except ValueError:
                raise ValueError('日期格式应为 YYYY-MM-DD')
        return v

class StockHistoryData(BaseModel):
    """股票历史数据模型"""
    date: str = Field(..., description="交易日期")
    open_price: float = Field(..., description="开盘价")
    close_price: float = Field(..., description="收盘价")
    high_price: float = Field(..., description="最高价")
    low_price: float = Field(..., description="最低价")
    volume: int = Field(..., description="成交量")
    turnover: Optional[float] = Field(None, description="成交额")

class HistoryDataResponse(BaseModel):
    """历史数据响应模型"""
    stock_code: str
    data: List[StockHistoryData]
    total: int
    period: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None

class RealtimeDataResponse(BaseModel):
    """实时数据响应模型"""
    stock_code: str
    stock_name: str
    realtime_data: StockRealtimeData
    update_time: datetime

class ApiResponse(BaseModel):
    """统一API响应格式"""
    success: bool = Field(True, description="请求是否成功")
    data: Optional[Any] = Field(None, description="响应数据")
    message: Optional[str] = Field(None, description="响应消息")
    meta: Optional[Dict[str, Any]] = Field(None, description="元数据信息")
    pagination: Optional[Dict[str, Any]] = Field(None, description="分页信息")

class MetaInfo(BaseModel):
    """响应元数据模型"""
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间戳")
    execution_time: Optional[str] = Field(None, description="执行时间")
    cache_hit: Optional[bool] = Field(None, description="缓存命中")
    data_source: Optional[str] = Field(None, description="数据来源")

class PaginationInfo(BaseModel):
    """分页信息模型"""
    page: int = Field(1, ge=1, description="当前页码")
    limit: int = Field(10, ge=1, le=100, description="每页数量")
    total: int = Field(0, ge=0, description="总记录数")
    has_next: bool = Field(False, description="是否有下一页")
    has_prev: bool = Field(False, description="是否有上一页")