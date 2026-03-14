/**
 * AI MACD API Schema
 * =================
 * 
 * 功能特性：
 * - AI MACD分析请求和响应模型
 * - 信号强度计算模型
 * - 参数优化模型
 * - 回测结果模型
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum

class TimeframeEnum(str, Enum):
    """时间框架枚举"""
    ONE_MINUTE = "1m"
    FIVE_MINUTES = "5m"
    FIFTEEN_MINUTES = "15m"
    ONE_HOUR = "1h"
    FOUR_HOURS = "4h"
    ONE_DAY = "1d"
    ONE_WEEK = "1w"
    ONE_MONTH = "1M"

class SignalTypeEnum(str, Enum):
    """信号类型枚举"""
    GOLDEN_CROSS = "golden_cross"
    DEATH_CROSS = "death_cross"
    ZERO_LINE_CROSS_UP = "zero_line_cross_up"
    ZERO_LINE_CROSS_DOWN = "zero_line_cross_down"
    DIVERGENCE_BULLISH = "divergence_bullish"
    DIVERGENCE_BEARISH = "divergence_bearish"

class SignalPositionEnum(str, Enum):
    """信号方向枚举"""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"

class RiskLevelEnum(str, Enum):
    """风险等级枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class OptimizationTypeEnum(str, Enum):
    """优化类型枚举"""
    VOLATILITY_ADAPTIVE = "volatility_adaptive"
    TREND_ADAPTIVE = "trend_adaptive"
    MARKET_ADAPTIVE = "market_adaptive"
    CUSTOM = "custom"

# 基础请求模型
class AIMACDAnalysisRequest(BaseModel):
    """AI MACD分析请求"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: Optional[str] = Field(None, description="股票名称")
    timeframes: Optional[List[TimeframeEnum]] = Field(
        default=[TimeframeEnum.ONE_MINUTE, TimeframeEnum.FIVE_MINUTES, TimeframeEnum.FIFTEEN_MINUTES, TimeframeEnum.ONE_HOUR, TimeframeEnum.ONE_DAY],
        description="时间框架列表"
    )
    macd_params: Optional[Dict[str, int]] = Field(
        default={"fast": 12, "slow": 26, "signal": 9},
        description="MACD参数"
    )
    include_backtest: bool = Field(default=True, description="是否包含回测")
    backtest_period: Optional[str] = Field(default="1y", description="回测周期")
    save_results: bool = Field(default=False, description="是否保存结果")

class ParameterOptimizationRequest(BaseModel):
    """参数优化请求"""
    stock_code: str = Field(..., description="股票代码")
    optimization_type: OptimizationTypeEnum = Field(default=OptimizationTypeEnum.MARKET_ADAPTIVE, description="优化类型")
    market_condition: Optional[Dict[str, Any]] = Field(None, description="市场环境")
    original_params: Optional[Dict[str, int]] = Field(
        default={"fast": 12, "slow": 26, "signal": 9},
        description="原始参数"
    )
    historical_data: Optional[List[Dict[str, Any]]] = Field(None, description="历史数据")

class SignalStrengthRequest(BaseModel):
    """信号强度计算请求"""
    signal: Dict[str, Any] = Field(..., description="信号数据")
    macd_data: Dict[str, Any] = Field(..., description="MACD数据")
    kline_data: List[Dict[str, Any]] = Field(..., description="K线数据")
    market_context: Optional[Dict[str, Any]] = Field(None, description="市场环境")

# 响应模型
class AIMACDAnalysisResponse(BaseModel):
    """AI MACD分析响应"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    data: Dict[str, Any] = Field(..., description="分析结果数据")

class ParameterOptimizationResponse(BaseModel):
    """参数优化响应"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    data: Dict[str, Any] = Field(..., description="优化结果数据")

class SignalStrengthResponse(BaseModel):
    """信号强度响应"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    data: Dict[str, Any] = Field(..., description="强度计算结果")

# 信号相关模型
class MACDSignalResponse(BaseModel):
    """MACD信号响应"""
    id: int = Field(..., description="信号ID")
    stock_code: str = Field(..., description="股票代码")
    stock_name: Optional[str] = Field(None, description="股票名称")
    signal_type: str = Field(..., description="信号类型")
    signal_position: str = Field(..., description="信号方向")
    timeframe: str = Field(..., description="时间框架")
    signal_strength: float = Field(..., description="信号强度")
    confidence_score: float = Field(..., description="置信度")
    quality_score: float = Field(..., description="质量得分")
    reliability: float = Field(..., description="可靠性")
    risk_level: str = Field(..., description="风险等级")
    risk_score: Optional[float] = Field(None, description="风险得分")
    dif_value: Optional[float] = Field(None, description="DIF值")
    dea_value: Optional[float] = Field(None, description="DEA值")
    histogram_value: Optional[float] = Field(None, description="MACD柱状图值")
    technical_factors: Optional[Dict[str, Any]] = Field(None, description="技术因子")
    ai_analysis: Optional[Dict[str, Any]] = Field(None, description="AI分析结果")
    ai_advice: Optional[str] = Field(None, description="AI建议")
    market_context: Optional[str] = Field(None, description="市场环境")
    signal_timestamp: str = Field(..., description="信号时间")
    is_verified: bool = Field(..., description="是否已验证")
    created_at: str = Field(..., description="创建时间")

# 回测相关模型
class BacktestResultResponse(BaseModel):
    """回测结果响应"""
    id: int = Field(..., description="回测结果ID")
    stock_code: str = Field(..., description="股票代码")
    stock_name: Optional[str] = Field(None, description="股票名称")
    period: str = Field(..., description="回测周期")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    macd_params: Optional[Dict[str, Any]] = Field(None, description="MACD参数")
    total_signals: int = Field(..., description="总信号数")
    profitable_signals: int = Field(..., description="盈利信号数")
    loss_signals: int = Field(..., description="亏损信号数")
    breakeven_signals: int = Field(..., description="持平信号数")
    success_rate: float = Field(..., description="成功率")
    total_return: float = Field(..., description="总收益率")
    average_return: float = Field(..., description="平均收益率")
    max_profit: float = Field(..., description="最大盈利")
    max_loss: float = Field(..., description="最大亏损")
    profit_factor: float = Field(..., description="盈利因子")
    sharpe_ratio: float = Field(..., description="夏普比率")
    max_drawdown: float = Field(..., description="最大回撤")
    risk_metrics: Optional[Dict[str, Any]] = Field(None, description="风险指标")
    average_holding_period: Optional[float] = Field(None, description="平均持有期")
    win_rate: float = Field(..., description="胜率")
    loss_rate: float = Field(..., description="败率")
    backtest_summary: Optional[str] = Field(None, description="回测摘要")
    recommendations: Optional[List[str]] = Field(None, description="建议")
    created_at: str = Field(..., description="创建时间")

# 市场环境模型
class MarketEnvironmentResponse(BaseModel):
    """市场环境响应"""
    volatility_regime: str = Field(..., description="波动性环境")
    trend_regime: str = Field(..., description="趋势环境")
    market_stress: float = Field(..., description="市场压力")
    liquidity_level: str = Field(..., description="流动性水平")
    sector_performance: str = Field(..., description="板块表现")
    environment_score: float = Field(..., description="环境评分")
    risk_level: str = Field(..., description="风险等级")
    trading_recommendations: List[str] = Field(..., description="交易建议")
    timestamp: str = Field(..., description="时间戳")

# 表现摘要模型
class PerformanceSummaryResponse(BaseModel):
    """表现摘要响应"""
    stock_code: str = Field(..., description="股票代码")
    period: str = Field(..., description="统计周期")
    total_signals: int = Field(..., description="总信号数")
    signal_types: Dict[str, int] = Field(..., description="信号类型统计")
    risk_levels: Dict[str, int] = Field(..., description="风险等级统计")
    average_strength: float = Field(..., description="平均强度")
    average_confidence: float = Field(..., description="平均置信度")
    latest_backtest: Optional[Dict[str, Any]] = Field(None, description="最新回测结果")
    summary_timestamp: str = Field(..., description="摘要时间戳")

# 多时间框架数据模型
class MultiTimeframeData(BaseModel):
    """多时间框架数据"""
    timeframe: str = Field(..., description="时间框架")
    signals_count: int = Field(..., description="信号数量")
    strength: Dict[str, Any] = Field(..., description="强度信息")
    signals: List[Dict[str, Any]] = Field(..., description="信号列表")

# 融合信号模型
class FusedSignal(BaseModel):
    """融合信号"""
    timestamp: str = Field(..., description="时间戳")
    type: str = Field(..., description="信号类型")
    position: str = Field(..., description="信号方向")
    strength: float = Field(..., description="信号强度")
    timeframes: List[str] = Field(..., description="确认的时间框架")
    description: str = Field(..., description="信号描述")
    confidence: float = Field(..., description="置信度")

# AI分析结果模型
class AIAnalysisResult(BaseModel):
    """AI分析结果"""
    overall_recommendation: str = Field(..., description="整体推荐")
    overall_confidence: float = Field(..., description="整体置信度")
    risk_assessment: str = Field(..., description="风险评估")
    ai_insights: str = Field(..., description="AI洞察")
    backtest_summary: Dict[str, Any] = Field(..., description="回测摘要")

# 技术因子模型
class TechnicalFactors(BaseModel):
    """技术因子"""
    macd_trend_consistency: float = Field(..., description="MACD趋势一致性")
    price_momentum_confirmation: float = Field(..., description="价格动量确认")
    volume_confirmation: float = Field(..., description="成交量确认")
    support_resistance_confirmation: float = Field(..., description="支撑阻力位确认")
    time_factor: float = Field(..., description="时间因子")
    divergence_factor: float = Field(..., description="背离因子")

# 信号质量指标模型
class SignalQualityMetrics(BaseModel):
    """信号质量指标"""
    clarity: float = Field(..., description="信号清晰度")
    consistency: float = Field(..., description="信号一致性")
    timeliness: float = Field(..., description="信号及时性")
    accuracy: float = Field(..., description="历史准确性")
    uniqueness: float = Field(..., description="信号独特性")

# 风险指标模型
class RiskMetrics(BaseModel):
    """风险指标"""
    volatility: float = Field(..., description="波动率")
    var_95: float = Field(..., description="95% VaR")
    cvar_95: float = Field(..., description="95% CVaR")
    downside_deviation: float = Field(..., description="下行偏差")
    sortino_ratio: float = Field(..., description="Sortino比率")
    calmar_ratio: float = Field(..., description="Calmar比率")

# 性能指标模型
class PerformanceMetrics(BaseModel):
    """性能指标"""
    total_signals: int = Field(..., description="总信号数")
    profitable_signals: int = Field(..., description="盈利信号数")
    loss_signals: int = Field(..., description="亏损信号数")
    breakeven_signals: int = Field(..., description="持平信号数")
    success_rate: float = Field(..., description="成功率")
    total_return: float = Field(..., description="总收益率")
    average_return: float = Field(..., description="平均收益率")
    max_profit: float = Field(..., description="最大盈利")
    max_loss: float = Field(..., description="最大亏损")
    profit_factor: float = Field(..., description="盈利因子")
    sharpe_ratio: float = Field(..., description="夏普比率")
    max_drawdown: float = Field(..., description="最大回撤")
    average_holding_period: float = Field(..., description="平均持有期")
    win_rate: float = Field(..., description="胜率")
    loss_rate: float = Field(..., description="败率")

# 优化参数模型
class OptimizedParams(BaseModel):
    """优化参数"""
    fast: int = Field(..., description="快线周期")
    slow: int = Field(..., description="慢线周期")
    signal: int = Field(..., description="信号线周期")
    confidence: float = Field(..., description="置信度")
    expected_performance: float = Field(..., description="预期表现")
    volatility_adjustment: float = Field(..., description="波动性调整")
    stock_characteristics: Dict[str, Any] = Field(..., description="股票特性")

# 股票特性模型
class StockCharacteristics(BaseModel):
    """股票特性"""
    volatility_level: str = Field(..., description="波动性水平")
    trend_strength: float = Field(..., description="趋势强度")
    noise_level: float = Field(..., description="噪音水平")
    optimal_timeframe: str = Field(..., description="最优时间框架")

# 市场环境模型
class MarketCondition(BaseModel):
    """市场环境"""
    volatility_regime: str = Field(..., description="波动性环境")
    trend_regime: str = Field(..., description="趋势环境")
    market_stress: float = Field(..., description="市场压力")
    liquidity_level: str = Field(..., description="流动性水平")
    sector_performance: str = Field(..., description="板块表现")

# 错误响应模型
class ErrorResponse(BaseModel):
    """错误响应"""
    success: bool = Field(default=False, description="是否成功")
    message: str = Field(..., description="错误消息")
    error_code: Optional[str] = Field(None, description="错误代码")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="时间戳")

# 成功响应模型
class SuccessResponse(BaseModel):
    """成功响应"""
    success: bool = Field(default=True, description="是否成功")
    message: str = Field(..., description="成功消息")
    data: Optional[Dict[str, Any]] = Field(None, description="响应数据")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="时间戳")
