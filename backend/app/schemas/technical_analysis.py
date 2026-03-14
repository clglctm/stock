"""
技术分析相关的数据模型和Schema
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, date


class MultiPeriodDataRequest(BaseModel):
    """多周期数据请求模型"""
    stock_code: str = Field(..., description="股票代码", example="000001")
    periods: List[str] = Field(
        default=["daily", "weekly", "monthly"],
        description="时间周期列表",
        example=["daily", "weekly", "monthly", "quarterly", "yearly"]
    )


class CandlestickData(BaseModel):
    """K线数据模型"""
    date: str = Field(..., description="交易日期", example="2024-01-01")
    open: float = Field(..., description="开盘价", example=10.50)
    close: float = Field(..., description="收盘价", example=10.80)
    high: float = Field(..., description="最高价", example=11.00)
    low: float = Field(..., description="最低价", example=10.30)
    volume: int = Field(..., description="成交量", example=1000000)
    turnover: float = Field(..., description="成交额", example=10800000.0)
    period: str = Field(..., description="数据周期", example="daily")


class DataQualityInfo(BaseModel):
    """数据质量信息模型"""
    score: float = Field(..., description="质量评分", example=0.95)
    issues: List[str] = Field(default=[], description="数据问题列表")
    summary: str = Field(..., description="质量摘要", example="验证100条数据，有效95条")


class PeriodDataInfo(BaseModel):
    """周期数据信息模型"""
    data: List[CandlestickData] = Field(..., description="K线数据列表")
    quality_score: float = Field(..., description="数据质量评分", example=0.95)
    issues: List[str] = Field(default=[], description="数据问题列表")


class MultiPeriodDataResponse(BaseModel):
    """多周期数据响应模型"""
    stock_code: str = Field(..., description="股票代码")
    multi_period_data: Dict[str, PeriodDataInfo] = Field(..., description="多周期数据")
    data_source: str = Field(..., description="数据源", example="akshare")
    message: str = Field(..., description="响应消息")
    timestamp: datetime = Field(..., description="响应时间戳")


class IndicatorCalculationRequest(BaseModel):
    """技术指标计算请求模型"""
    stock_code: str = Field(..., description="股票代码", example="000001")
    periods: List[str] = Field(
        default=["daily", "weekly", "monthly"],
        description="时间周期列表"
    )
    indicators: List[str] = Field(
        default=["MA", "RSI", "MACD"],
        description="技术指标列表",
        example=["MA", "EMA", "MACD", "RSI", "KDJ", "BOLL"]
    )
    force_recalculate: bool = Field(
        default=False,
        description="是否强制重新计算"
    )


class IndicatorValue(BaseModel):
    """技术指标值模型"""
    name: str = Field(..., description="指标名称")
    values: List[Union[float, List[float]]] = Field(..., description="指标值")
    signals: List[str] = Field(default=[], description="交易信号")
    metadata: Dict[str, Any] = Field(default={}, description="指标元数据")
    calculated_at: datetime = Field(..., description="计算时间")


class IndicatorCalculationResponse(BaseModel):
    """技术指标计算响应模型"""
    stock_code: str = Field(..., description="股票代码")
    indicators: Dict[str, Dict[str, IndicatorValue]] = Field(..., description="技术指标结果")
    analysis_reports: Dict[str, Dict[str, Any]] = Field(..., description="分析报告")
    message: str = Field(..., description="响应消息")
    timestamp: datetime = Field(..., description="响应时间戳")


class TechnicalAnalysisRequest(BaseModel):
    """技术分析请求模型"""
    stock_code: str = Field(..., description="股票代码", example="000001")
    periods: List[str] = Field(
        default=["daily", "weekly", "monthly"],
        description="时间周期列表"
    )
    indicators: List[str] = Field(
        default=["MA", "RSI", "MACD"],
        description="技术指标列表"
    )
    force_recalculate: bool = Field(
        default=False,
        description="是否强制重新计算"
    )


class TrendAnalysis(BaseModel):
    """趋势分析模型"""
    direction: str = Field(..., description="趋势方向", example="上涨")
    strength: str = Field(..., description="趋势强度", example="强")
    support_level: Optional[float] = Field(None, description="支撑位")
    resistance_level: Optional[float] = Field(None, description="阻力位")
    trend_duration: Optional[int] = Field(None, description="趋势持续时间（天）")


class MomentumAnalysis(BaseModel):
    """动量分析模型"""
    momentum_direction: str = Field(..., description="动量方向", example="增强")
    momentum_strength: str = Field(..., description="动量强度", example="中等")
    overbought: bool = Field(default=False, description="是否超买")
    oversold: bool = Field(default=False, description="是否超卖")
    divergence_signals: List[str] = Field(default=[], description="背离信号")


class VolatilityAnalysis(BaseModel):
    """波动性分析模型"""
    volatility_level: str = Field(..., description="波动水平", example="中等")
    volatility_trend: str = Field(..., description="波动趋势", example="上升")
    bollinger_position: str = Field(..., description="布林带位置", example="中轨附近")
    volatility_periods: List[str] = Field(default=[], description="高波动期")


class VolumeAnalysis(BaseModel):
    """成交量分析模型"""
    volume_trend: str = Field(..., description="成交量趋势", example="放量")
    volume_pattern: str = Field(..., description="成交量模式", example="递增")
    volume_price_relationship: str = Field(..., description="量价关系", example="量价配合")
    abnormal_volume: bool = Field(default=False, description="是否异常放量")


class TechnicalAnalysisReport(BaseModel):
    """技术分析报告模型"""
    trend_analysis: TrendAnalysis = Field(..., description="趋势分析")
    momentum_analysis: MomentumAnalysis = Field(..., description="动量分析")
    volatility_analysis: VolatilityAnalysis = Field(..., description="波动性分析")
    volume_analysis: VolumeAnalysis = Field(..., description="成交量分析")
    overall_signal: str = Field(..., description="综合信号", example="买入")
    confidence_score: float = Field(..., description="置信度评分", example=0.75)
    recommendations: List[str] = Field(default=[], description="投资建议")
    risk_level: str = Field(..., description="风险等级", example="中等")


class ComprehensivePeriodReport(BaseModel):
    """综合周期报告模型"""
    data_quality: DataQualityInfo = Field(..., description="数据质量信息")
    indicators: Dict[str, IndicatorValue] = Field(..., description="技术指标结果")
    analysis: TechnicalAnalysisReport = Field(..., description="技术分析报告")
    data_count: int = Field(..., description="数据条数")


class TechnicalAnalysisResponse(BaseModel):
    """技术分析响应模型"""
    stock_code: str = Field(..., description="股票代码")
    periods: List[str] = Field(..., description="分析周期")
    indicators: List[str] = Field(..., description="分析指标")
    comprehensive_report: Dict[str, ComprehensivePeriodReport] = Field(..., description="综合分析报告")
    data_source: str = Field(..., description="数据源")
    message: str = Field(..., description="响应消息")
    timestamp: datetime = Field(..., description="响应时间戳")


class IndicatorInfo(BaseModel):
    """技术指标信息模型"""
    name: str = Field(..., description="指标名称")
    display_name: str = Field(..., description="显示名称")
    description: str = Field(..., description="指标描述")
    parameters: List[str] = Field(..., description="参数列表")
    default_periods: List[int] = Field(..., description="默认周期")


class PeriodInfo(BaseModel):
    """时间周期信息模型"""
    value: str = Field(..., description="周期值")
    display_name: str = Field(..., description="显示名称")
    description: str = Field(..., description="周期描述")
    aggregation: bool = Field(..., description="是否需要聚合")


class StockInfo(BaseModel):
    """股票基本信息模型"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    market: str = Field(..., description="交易市场")
    industry: str = Field(..., description="所属行业")
    listing_date: str = Field(..., description="上市日期")
    total_shares: int = Field(..., description="总股本")
    circulating_shares: int = Field(..., description="流通股本")
    pe_ratio: Optional[float] = Field(None, description="市盈率")
    pb_ratio: Optional[float] = Field(None, description="市净率")
    market_cap: Optional[float] = Field(None, description="市值")


class IndicatorConfig(BaseModel):
    """技术指标配置模型"""
    name: str = Field(..., description="指标名称")
    parameters: Dict[str, Any] = Field(default={}, description="指标参数")
    enabled: bool = Field(default=True, description="是否启用")


class ChartConfig(BaseModel):
    """图表配置模型"""
    stock_code: str = Field(..., description="股票代码")
    periods: List[str] = Field(..., description="显示周期")
    indicators: List[IndicatorConfig] = Field(..., description="技术指标配置")
    chart_type: str = Field(default="candlestick", description="图表类型")
    show_volume: bool = Field(default=True, description="是否显示成交量")
    show_grid: bool = Field(default=True, description="是否显示网格")
    theme: str = Field(default="dark", description="图表主题")
