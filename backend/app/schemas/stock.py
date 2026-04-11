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
    # 分页相关字段（可选）
    total: Optional[int] = Field(None, description="总记录数")
    page: Optional[int] = Field(None, description="当前页码")
    page_size: Optional[int] = Field(None, description="每页数量")

class PaginationInfo(BaseModel):
    """分页信息模型"""
    page: int = Field(1, ge=1, description="当前页码")
    limit: int = Field(10, ge=1, le=100, description="每页数量")
    total: int = Field(0, ge=0, description="总记录数")
    has_next: bool = Field(False, description="是否有下一页")
    has_prev: bool = Field(False, description="是否有上一页")


# ==================== KNN Phase 2 优化相关 Schema ====================

class OptimizationConfig(BaseModel):
    """优化配置模型（Phase 1 + Phase 2）"""
    # Phase 1 特征优化开关
    use_attention: bool = Field(True, description="是否启用注意力特征加权")
    use_regime: bool = Field(True, description="是否启用市场状态特征")
    use_multi_period: bool = Field(True, description="是否启用多周期特征")

    # Phase 2 样本优化开关
    use_adaptive_k: bool = Field(True, description="是否启用自适应 K 值选择")
    use_time_decay: bool = Field(True, description="是否启用时间衰减加权")
    use_quality_filter: bool = Field(True, description="是否启用样本质量筛选")

    # 超参数覆盖（可选）
    k_min: Optional[int] = Field(None, ge=3, le=10, description="最小 K 值")
    k_max: Optional[int] = Field(None, ge=15, le=50, description="最大 K 值")
    decay_factor: Optional[float] = Field(None, ge=0.8, le=0.99, description="时间衰减因子")
    quality_threshold: Optional[float] = Field(None, ge=0.5, le=0.9, description="质量筛选阈值")


class Phase1Features(BaseModel):
    """Phase 1 特征信息"""
    feature_dim: Optional[int] = Field(None, description="特征维度")
    attention_weights: Optional[Dict[str, float]] = Field(None, description="注意力权重")
    regime_features: Optional[Dict[str, float]] = Field(None, description="市场状态特征")
    multi_period_features: Optional[Dict[str, float]] = Field(None, description="多周期特征")


class Phase2Optimization(BaseModel):
    """Phase 2 优化信息"""
    selected_k: Optional[int] = Field(None, description="自适应选择的 K 值")
    elbow_k: Optional[int] = Field(None, description="肘部法则 K 值")
    density_k: Optional[int] = Field(None, description="密度估计 K 值")
    time_decay_applied: bool = Field(False, description="是否应用时间衰减")
    sample_quality: Optional[float] = Field(None, description="样本质量评分")
    retained_samples: Optional[int] = Field(None, description="保留样本数")


class PredictionRequest(BaseModel):
    """KNN 预测请求模型（支持 Phase 1 + Phase 2 优化）"""
    stock_code: str = Field(..., min_length=6, max_length=6, description="股票代码")
    stock_name: Optional[str] = Field(None, description="股票名称")
    prediction_days: int = Field(1, ge=1, le=10, description="预测天数")
    model_type: str = Field("lightweight_knn", description="模型类型")
    use_cache: bool = Field(True, description="是否使用缓存")

    # Phase 1 总开关
    use_optimization: bool = Field(False, description="是否启用算法优化（总开关）")

    # Phase 1 细粒度控制
    optimization_config: Optional[OptimizationConfig] = Field(None, description="优化配置")

    # Phase 2 细粒度控制（可单独覆盖）
    use_adaptive_k: bool = Field(True, description="是否启用自适应 K 值")
    use_time_decay: bool = Field(True, description="是否启用时间衰减")
    use_quality_filter: bool = Field(True, description="是否启用质量筛选")

    # 高级参数
    custom_params: Optional[Dict[str, Any]] = Field(None, description="自定义参数")


class PredictionResult(BaseModel):
    """KNN 预测结果模型（支持 Phase 1 + Phase 2 优化信息）"""
    # 基础信息
    stock_code: str = Field(..., description="股票代码")
    stock_name: Optional[str] = Field(None, description="股票名称")
    predicted_price: float = Field(..., description="预测价格")
    predicted_change_percent: float = Field(..., description="预测涨跌幅")
    current_price: float = Field(..., description="当前价格")

    # 预测结果
    predicted_direction: str = Field(..., description="预测方向")
    direction_probability: Optional[float] = Field(None, description="方向概率")
    confidence_score: Optional[float] = Field(None, description="置信度评分")

    # Phase 1 优化信息
    optimization_enabled: bool = Field(False, description="是否启用优化")
    phase1_features: Optional[Phase1Features] = Field(None, description="Phase 1 特征信息")

    # Phase 2 优化信息
    phase2_optimization: Optional[Phase2Optimization] = Field(None, description="Phase 2 优化信息")

    # 执行信息
    execution_time_ms: float = Field(..., description="执行时间 (毫秒)")
    cache_hit: bool = Field(False, description="缓存命中")
    status: str = Field("success", description="状态")
    error_message: Optional[str] = Field(None, description="错误消息（如有）")