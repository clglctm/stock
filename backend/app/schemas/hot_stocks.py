"""
热门股票分析数据模型
==================

定义热门股票分析相关的数据结构和响应模型

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime

class TechnicalIndicators(BaseModel):
    """技术指标数据"""
    MACD: Dict[str, float] = Field(..., description="MACD指标数据")
    RSI: Dict[str, float] = Field(..., description="RSI指标数据")
    KDJ: Dict[str, float] = Field(..., description="KDJ指标数据")
    BOLL: Dict[str, float] = Field(..., description="BOLL指标数据")

class StockData(BaseModel):
    """股票数据"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    current_price: float = Field(..., description="当前价格")
    indicators: TechnicalIndicators = Field(..., description="技术指标")
    kline_data: List[Dict[str, Any]] = Field(..., description="K线数据")
    data_quality: int = Field(..., description="数据质量评分")

class HotStocksResponse(BaseModel):
    """热门股票响应"""
    success: bool = Field(..., description="请求是否成功")
    message: str = Field(..., description="响应消息")
    data: List[StockData] = Field(..., description="股票数据列表")
    total_count: int = Field(..., description="总数量")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")

class HotStocksAnalysisRequest(BaseModel):
    """热门股票分析请求"""
    limit: Optional[int] = Field(None, ge=1, le=10000, description="分析股票数量限制，None表示获取所有")
    use_magic_sort: bool = Field(True, description="是否使用Magic_sort表作为数据源")
    analysis_type: str = Field("comprehensive", description="分析类型")
    include_indicators: List[str] = Field(
        default=["MACD", "RSI", "KDJ", "BOLL"], 
        description="包含的技术指标"
    )

class AnalysisChunk(BaseModel):
    """分析数据块"""
    type: str = Field(..., description="数据类型")
    content: Optional[str] = Field(None, description="内容")
    message: Optional[str] = Field(None, description="消息")
    timestamp: str = Field(..., description="时间戳")
    stock_count: Optional[int] = Field(None, description="股票数量")
    data_source: Optional[str] = Field(None, description="数据源")
