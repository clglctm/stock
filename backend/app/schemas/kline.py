"""
K线数据Schema定义
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import date

class KlineDataItem(BaseModel):
    """K线数据项"""
    trade_date: str = Field(..., description="交易日期")
    open_price: float = Field(..., description="开盘价")
    close_price: float = Field(..., description="收盘价")
    high_price: float = Field(..., description="最高价")
    low_price: float = Field(..., description="最低价")
    volume: int = Field(..., description="成交量")
    turnover: float = Field(..., description="成交额")
    amplitude: Optional[float] = Field(None, description="振幅")
    change_percent: Optional[float] = Field(None, description="涨跌幅")
    change_amount: Optional[float] = Field(None, description="涨跌额")
    turnover_rate: Optional[float] = Field(None, description="换手率")

class KlineDataRequest(BaseModel):
    """K线数据请求"""
    stock_code: str = Field(..., description="股票代码")
    period: str = Field("daily", description="数据周期：daily, weekly, monthly, quarterly, yearly")
    limit: Optional[int] = Field(1000, description="数据条数限制")
    start_date: Optional[str] = Field(None, description="开始日期 YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="结束日期 YYYY-MM-DD")
    page: Optional[int] = Field(None, description="页码，从1开始")
    page_size: Optional[int] = Field(None, description="每页数据条数")

class PaginationInfo(BaseModel):
    """分页信息"""
    current_page: int = Field(..., description="当前页码")
    total_pages: int = Field(..., description="总页数")
    total_count: int = Field(..., description="总数据条数")
    page_size: int = Field(..., description="每页数据条数")

class KlineDataInfo(BaseModel):
    """K线数据信息"""
    stock_code: str = Field(..., description="股票代码")
    period: str = Field(..., description="数据周期")
    data: List[KlineDataItem] = Field(..., description="K线数据列表")
    data_source: str = Field(..., description="数据来源")
    timestamp: str = Field(..., description="数据时间戳")
    data_quality_score: Optional[float] = Field(None, description="数据质量评分")
    data_freshness: Optional[str] = Field(None, description="数据新鲜度")
    total_count: int = Field(..., description="数据总数")
    pagination: Optional[PaginationInfo] = Field(None, description="分页信息")

class KlineDataResponse(BaseModel):
    """K线数据响应"""
    success: bool = Field(..., description="是否成功")
    data: Optional[KlineDataInfo] = Field(None, description="K线数据")
    message: str = Field(..., description="响应消息")
    force_refresh: bool = Field(False, description="是否强制刷新")
