"""
市场数据Schema
定义指数数据相关的请求和响应数据结构
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import date


class MarketDataQueryRequest(BaseModel):
    """市场数据查询请求"""
    index_type: str = Field(..., description="指数类型: shanghai, shenzhen, csi300, gem")
    start_date: Optional[str] = Field(None, description="开始日期 YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="结束日期 YYYY-MM-DD")
    limit: int = Field(1000, ge=1, le=10000, description="数据条数限制")


class MarketIndicatorRequest(BaseModel):
    """市场技术指标请求"""
    index_type: str = Field(..., description="指数类型: shanghai, shenzhen, csi300, gem")
    indicators: List[str] = Field(['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'], description="技术指标列表")
    limit: int = Field(1000, ge=1, le=10000, description="数据条数限制")


class MarketAnalysisRequest(BaseModel):
    """市场分析请求"""
    index_type: str = Field(..., description="指数类型: shanghai, shenzhen, csi300, gem")
    indicators: List[str] = Field(['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'], description="技术指标列表")
    limit: int = Field(1000, ge=1, le=10000, description="数据条数限制")


class MarketDataItem(BaseModel):
    """市场数据项"""
    date: str = Field(..., description="交易日期")
    open: float = Field(..., description="开盘价")
    high: float = Field(..., description="最高价")
    low: float = Field(..., description="最低价")
    close: float = Field(..., description="收盘价")
    volume: int = Field(..., description="成交量")
    turnover: float = Field(..., description="成交额")


class MACDData(BaseModel):
    """MACD指标数据"""
    dif: List[float] = Field(..., description="DIF线")
    dea: List[float] = Field(..., description="DEA线")
    macdHist: List[float] = Field(..., description="MACD柱状图")


class RSIData(BaseModel):
    """RSI指标数据"""
    values: List[float] = Field(..., description="RSI值")
    period: int = Field(..., description="RSI周期")


class KDJData(BaseModel):
    """KDJ指标数据"""
    k: List[float] = Field(..., description="K值")
    d: List[float] = Field(..., description="D值")
    j: List[float] = Field(..., description="J值")


class BOLLData(BaseModel):
    """布林带指标数据"""
    upper: List[float] = Field(..., description="上轨")
    middle: List[float] = Field(..., description="中轨")
    lower: List[float] = Field(..., description="下轨")


class MAData(BaseModel):
    """移动平均线数据"""
    ma5: List[float] = Field(..., description="5日均线")
    ma10: List[float] = Field(..., description="10日均线")
    ma20: List[float] = Field(..., description="20日均线")
    ma30: List[float] = Field(..., description="30日均线")


class MarketIndicators(BaseModel):
    """市场技术指标"""
    macd: Optional[MACDData] = Field(None, description="MACD指标")
    rsi: Optional[RSIData] = Field(None, description="RSI指标")
    kdj: Optional[KDJData] = Field(None, description="KDJ指标")
    boll: Optional[BOLLData] = Field(None, description="布林带指标")
    ma: Optional[MAData] = Field(None, description="移动平均线")


class IndexInfo(BaseModel):
    """指数信息"""
    id: str = Field(..., description="指数ID")
    code: str = Field(..., description="指数代码")
    name: str = Field(..., description="指数名称")


class MarketSummary(BaseModel):
    """市场数据摘要"""
    total_records: int = Field(..., description="总记录数")
    current_price: float = Field(..., description="当前价格")
    price_change: float = Field(..., description="价格变化")
    price_change_percent: float = Field(..., description="价格变化百分比")


class MarketDataResponse(BaseModel):
    """市场数据响应"""
    index_info: IndexInfo = Field(..., description="指数信息")
    market_data: List[MarketDataItem] = Field(..., description="市场数据")
    indicators: MarketIndicators = Field(..., description="技术指标")
    summary: MarketSummary = Field(..., description="数据摘要")


class MarketIndicatorResponse(BaseModel):
    """市场技术指标响应"""
    index_info: IndexInfo = Field(..., description="指数信息")
    indicators: MarketIndicators = Field(..., description="技术指标")


class MarketAnalysisResponse(BaseModel):
    """市场分析响应"""
    index_info: IndexInfo = Field(..., description="指数信息")
    market_data: List[MarketDataItem] = Field(..., description="市场数据")
    indicators: MarketIndicators = Field(..., description="技术指标")
    summary: MarketSummary = Field(..., description="数据摘要")
