"""
多维价格分析Schema
====================

定义多维价格分析的Pydantic Schema：
- MultiDimensionalAnalysisRequest: 分析请求Schema
- PivotPointRequest: 支撑阻力位请求Schema
- WaveletCycleRequest: 周期检测请求Schema
- PatternRecognitionRequest: 形态识别请求Schema
- PivotPointResponse: 支撑阻力位响应Schema
- WaveletCycleResponse: 周期检测响应Schema
- PatternRecognitionResponse: 形态识别响应Schema
- MultiDimensionalAnalysisResponse: 综合分析响应Schema

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from decimal import Decimal


class MultiDimensionalAnalysisRequest(BaseModel):
    """多维价格分析请求Schema"""
    stock_code: str = Field(..., min_length=6, max_length=10, description="股票代码")
    period: str = Field(default="daily", description="数据周期：daily, weekly, monthly")
    start_date: Optional[str] = Field(None, description="开始日期（YYYY-MM-DD），默认2年前")
    end_date: Optional[str] = Field(None, description="结束日期（YYYY-MM-DD），默认今天")
    include_pivot_points: bool = Field(default=True, description="是否包含支撑阻力位分析")
    include_cycles: bool = Field(default=True, description="是否包含周期检测")
    include_patterns: bool = Field(default=True, description="是否包含形态识别")
    use_cache: bool = Field(default=True, description="是否使用缓存结果")


class PivotPointRequest(BaseModel):
    """支撑阻力位分析请求Schema"""
    stock_code: str = Field(..., min_length=6, max_length=10, description="股票代码")
    period: str = Field(default="daily", description="数据周期")
    start_date: Optional[str] = Field(None, description="开始日期")
    end_date: Optional[str] = Field(None, description="结束日期")
    vwap_window: int = Field(default=20, ge=5, le=60, description="VWAP计算窗口")
    alpha_window: int = Field(default=20, ge=5, le=60, description="Alpha计算窗口")


class WaveletCycleRequest(BaseModel):
    """周期检测请求Schema"""
    stock_code: str = Field(..., min_length=6, max_length=10, description="股票代码")
    period: str = Field(default="daily", description="数据周期")
    start_date: Optional[str] = Field(None, description="开始日期")
    end_date: Optional[str] = Field(None, description="结束日期")
    min_scale: int = Field(default=1, ge=1, description="最小尺度")
    max_scale: int = Field(default=128, ge=1, le=256, description="最大尺度")
    significance_threshold: float = Field(default=0.7, ge=0, le=1, description="显著性阈值")


class PatternRecognitionRequest(BaseModel):
    """形态识别请求Schema"""
    stock_code: str = Field(..., min_length=6, max_length=10, description="股票代码")
    period: str = Field(default="daily", description="数据周期")
    start_date: Optional[str] = Field(None, description="开始日期")
    end_date: Optional[str] = Field(None, description="结束日期")
    pattern_types: Optional[List[str]] = Field(None, description="要识别的形态类型列表，None表示识别所有")
    confidence_threshold: float = Field(default=0.85, ge=0, le=1, description="置信度阈值")


class PivotPointLevel(BaseModel):
    """支撑阻力位数据"""
    trade_date: str = Field(..., description="交易日期")
    pivot_base: float = Field(..., description="基准点")
    resistance_1: float = Field(..., description="阻力位1")
    resistance_2: float = Field(..., description="阻力位2")
    support_1: float = Field(..., description="支撑位1")
    support_2: float = Field(..., description="支撑位2")
    alpha_factor: float = Field(..., description="成交量波动率因子")
    market_regime: str = Field(..., description="市场状态：trending或ranging")


class PivotPointResponse(BaseModel):
    """支撑阻力位响应Schema"""
    stock_code: str = Field(..., description="股票代码")
    period: str = Field(..., description="数据周期")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    levels: List[PivotPointLevel] = Field(..., description="支撑阻力位数据列表")
    current_pivot: Optional[PivotPointLevel] = Field(None, description="当前支撑阻力位")
    market_regime: str = Field(..., description="当前市场状态")


class WaveletCycle(BaseModel):
    """小波周期数据"""
    cycle_period_days: int = Field(..., description="周期天数")
    cycle_scale: float = Field(..., description="小波尺度")
    cycle_power: float = Field(..., description="周期功率")
    cycle_significance: float = Field(..., description="显著性（0-1）")
    cycle_stability: float = Field(..., description="稳定性（0-1）")
    cycle_start_date: Optional[str] = Field(None, description="周期开始日期")
    cycle_end_date: Optional[str] = Field(None, description="周期结束日期")


class WaveletCycleResponse(BaseModel):
    """周期检测响应Schema"""
    stock_code: str = Field(..., description="股票代码")
    period: str = Field(..., description="数据周期")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    cycles: List[WaveletCycle] = Field(..., description="检测到的周期列表")
    dominant_cycle: Optional[WaveletCycle] = Field(None, description="主导周期")
    wavelet_power_matrix: Optional[List[List[float]]] = Field(None, description="小波功率矩阵（用于可视化）")


class PricePattern(BaseModel):
    """价格形态数据"""
    pattern_type: str = Field(..., description="形态类型")
    pattern_confidence: float = Field(..., description="置信度（0-1）")
    pattern_start_date: str = Field(..., description="形态开始日期")
    pattern_end_date: str = Field(..., description="形态结束日期")
    pattern_features: Dict[str, Any] = Field(default_factory=dict, description="形态特征")


class PatternRecognitionResponse(BaseModel):
    """形态识别响应Schema"""
    stock_code: str = Field(..., description="股票代码")
    period: str = Field(..., description="数据周期")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    patterns: List[PricePattern] = Field(..., description="识别到的形态列表")
    total_patterns: int = Field(..., description="总形态数量")


class TradingDecisionVisualContext(BaseModel):
    """可视化所需的辅助数据"""
    latest_close: Optional[float] = Field(None, description="上一交易日收盘价")
    support_zone: Optional[List[float]] = Field(None, description="支撑区间 [S2, S1]")
    resistance_zone: Optional[List[float]] = Field(None, description="阻力区间 [R1, R2]")
    market_regime: Optional[str] = Field(None, description="市场状态")
    volatility_factor: Optional[float] = Field(None, description="成交量波动率因子")


class TradingDecision(BaseModel):
    """交易决策建议"""
    entry_price: Optional[float] = Field(None, description="建议买入价（上一交易日收盘价）")
    target_price_primary: Optional[float] = Field(None, description="第一目标卖出价")
    target_price_secondary: Optional[float] = Field(None, description="第二目标卖出价")
    stop_loss_price: Optional[float] = Field(None, description="建议止损价位")
    risk_level: str = Field(..., description="风险等级：low/medium/high")
    reward_risk_ratio: Optional[float] = Field(None, description="固定算法计算的收益风险比")
    decision_summary: List[str] = Field(default_factory=list, description="决策要点列表")
    action_script: str = Field(..., description="操作剧本描述")
    risk_warnings: List[str] = Field(default_factory=list, description="风险警示")
    rationale_markdown: str = Field(..., description="Markdown 形式的推理说明")
    visual_context: Optional[TradingDecisionVisualContext] = Field(None, description="可视化辅助数据")


class MultiDimensionalAnalysisResponse(BaseModel):
    """多维价格分析响应Schema"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    stock_code: str = Field(..., description="股票代码")
    period: str = Field(..., description="数据周期")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    pivot_points: Optional[PivotPointResponse] = Field(None, description="支撑阻力位分析结果")
    wavelet_cycles: Optional[WaveletCycleResponse] = Field(None, description="周期检测结果")
    patterns: Optional[PatternRecognitionResponse] = Field(None, description="形态识别结果")
    trading_decision: Optional[TradingDecision] = Field(None, description="综合交易决策建议")
    analysis_time: float = Field(..., description="分析耗时（秒）")
    timestamp: datetime = Field(default_factory=datetime.now, description="分析时间戳")

