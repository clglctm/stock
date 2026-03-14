"""
LSTM-KNN混合模型Pydantic Schema
===============================
"""

from typing import Any, Dict, List, Optional
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class TrainingConfigRequest(BaseModel):
    """创建或更新训练配置请求"""

    stock_code: str = Field(..., min_length=6, max_length=10, description="股票代码")
    period: str = Field(..., description="数据周期，例如 daily/weekly")
    config_name: str = Field(..., description="配置名称")
    window_size: int = Field(default=100, ge=10, le=1000, description="滑窗长度")
    lookahead_days: int = Field(default=3, ge=1, le=30, description="预测天数")
    lstm_params: Dict[str, Any] = Field(default_factory=dict, description="LSTM参数")
    knn_params: Dict[str, Any] = Field(default_factory=dict, description="KNN参数")
    batch_threshold_seconds: int = Field(default=600, ge=60, le=7200, description="批量训练阈值（秒）")

    @field_validator("stock_code")
    @classmethod
    def validate_stock_code(cls, value: str) -> str:
        if not value or len(value) != 6 or not value.isdigit():
            raise ValueError("股票代码应为6位数字")
        return value


class TrainingConfigResponse(BaseModel):
    """训练配置响应"""

    config_id: int
    stock_code: str
    period: str
    config_name: str
    window_size: int
    lookahead_days: int
    lstm_params: Dict[str, Any]
    knn_params: Dict[str, Any]
    batch_threshold_seconds: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TrainingRequest(BaseModel):
    """训练请求"""

    stock_code: str = Field(..., min_length=6, max_length=10, description="股票代码")
    period: str = Field(..., description="数据周期")
    config_id: Optional[int] = Field(None, description="训练配置ID，未指定则使用默认")
    client_id: Optional[str] = Field(None, description="WebSocket客户端ID")


class TrainingResponse(BaseModel):
    """训练响应"""

    success: bool
    model_version_id: int
    version: str
    model_path: str
    training_duration: int
    rmse: Optional[float] = None
    mae: Optional[float] = None
    direction_accuracy: Optional[float] = None


class TrainingStatusResponse(BaseModel):
    """训练状态响应"""

    id: int
    stock_code: str
    period: str
    version: str
    status: str
    training_duration: Optional[int] = None
    rmse: Optional[float] = None
    mae: Optional[float] = None
    direction_accuracy: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class PredictionRequest(BaseModel):
    """预测请求"""

    stock_code: str = Field(..., min_length=6, max_length=10)
    period: str = Field(..., description="数据周期")
    model_version: Optional[str] = Field(None, description="指定模型版本，缺省时取最新")
    lookahead_days: int = Field(default=3, ge=1, le=30, description="预测天数")


class PredictionResponse(BaseModel):
    """预测响应"""

    stock_code: str
    period: str
    version: str
    predicted_price: float
    predicted_change_percent: float
    confidence: float
    current_price: float
    prediction_time: datetime
    extra_outputs: Dict[str, Any] = Field(default_factory=dict)


class EvaluationRequest(BaseModel):
    """评估请求"""

    stock_code: str = Field(..., min_length=6, max_length=10)
    period: str = Field(..., description="数据周期")
    model_version: str = Field(..., description="模型版本")
    start_date: str = Field(..., description="评估开始日期 YYYY-MM-DD")
    end_date: str = Field(..., description="评估结束日期 YYYY-MM-DD")


class EvaluationMetrics(BaseModel):
    """评估指标"""

    rmse: float
    mae: float
    direction_accuracy: float
    sample_size: int


class EvaluationResponse(BaseModel):
    """评估响应"""

    stock_code: str
    period: str
    model_version: str
    metrics: EvaluationMetrics
    evaluation_time: datetime


class ModelVersionItem(BaseModel):
    """模型版本列表项"""

    id: int
    version: str
    status: str
    training_duration: Optional[int] = None
    rmse: Optional[float] = None
    mae: Optional[float] = None
    direction_accuracy: Optional[float] = None
    created_at: datetime


class ModelListResponse(BaseModel):
    """模型版本列表响应"""

    stock_code: str
    period: str
    models: List[ModelVersionItem]


class StrongSignalItem(BaseModel):
    """强烈买入信号记录"""

    batch_time: datetime
    stock_code: str
    stock_name: str
    current_price: float
    prediction_1d_price: float
    prediction_2d_price: float
    prediction_3d_price: float
    change_percent_1d: float
    change_percent_2d: float
    change_percent_3d: float
    created_at: datetime


class StrongSignalListResponse(BaseModel):
    """强烈买入信号列表"""

    batch_time: datetime
    total: int
    signals: List[StrongSignalItem]


class BatchRunResponse(BaseModel):
    """批量预测执行结果"""

    success: bool
    batch_time: datetime
    total_stocks: int
    completed: int
    failures: int
    strong_signals: int
    duration_seconds: int


class CrossComparisonItem(BaseModel):
    """交叉比对结果项"""

    stock_code: str
    stock_name: str
    prediction_time: datetime
    current_price: float
    knn_prediction_1d_price: Optional[float] = None
    knn_change_percent_1d: Optional[float] = None
    lstm_prediction_1d_price: Optional[float] = None
    lstm_change_percent_1d: Optional[float] = None
    knn_prediction_2d_price: Optional[float] = None
    knn_change_percent_2d: Optional[float] = None
    lstm_prediction_2d_price: Optional[float] = None
    lstm_change_percent_2d: Optional[float] = None
    knn_prediction_3d_price: Optional[float] = None
    knn_change_percent_3d: Optional[float] = None
    lstm_prediction_3d_price: Optional[float] = None
    lstm_change_percent_3d: Optional[float] = None
    confidence_3day: Optional[float] = None
    created_at: datetime


class CrossComparisonResponse(BaseModel):
    """交叉比对结果响应"""

    success: bool
    total: int
    comparison_time: Optional[datetime] = None
    lstm_batch_time: Optional[datetime] = None
    knn_batch_date: Optional[datetime] = None
    results: List[CrossComparisonItem]


class CrossComparisonStatsResponse(BaseModel):
    """交叉比对统计响应"""

    success: bool
    total: int
    comparison_time: Optional[datetime] = None
    lstm_batch_time: Optional[datetime] = None
    knn_batch_date: Optional[datetime] = None


class LstmKnnAIResponse(BaseModel):
    """LSTM-KNN AI分析响应"""

    success: bool
    report_id: Optional[int] = None
    message: str
    created_at: Optional[datetime] = None


class LstmKnnAIReport(BaseModel):
    """LSTM-KNN AI分析报告数据"""

    id: int
    created_at: datetime
    ai_report: str


class LstmKnnAIReportResponse(BaseModel):
    """LSTM-KNN AI分析报告响应"""

    success: bool
    data: Optional[LstmKnnAIReport] = None
    error: Optional[str] = None


class LstmKnnAIDatesResponse(BaseModel):
    """LSTM-KNN AI分析报告日期列表响应"""

    success: bool
    data: List[str] = []  # 日期字符串列表，格式为 "YYYY-MM-DD"
    error: Optional[str] = None


class MagicNineTurnItem(BaseModel):
    """神奇九转筛选结果项"""

    stock_code: str
    stock_name: str
    nine_turn_signal: int
    confidence_3day: Optional[float] = None


class MagicNineTurnResponse(BaseModel):
    """神奇九转筛选结果响应"""

    success: bool
    message: Optional[str] = None
    total: int
    results: List[MagicNineTurnItem]
    filter_time: Optional[datetime] = None

