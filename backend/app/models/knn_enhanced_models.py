"""
KNN增强预测数据模型
===================

定义增强预测系统的Pydantic Schema

作者: KNN增强团队
版本: v2.0
创建时间: 2025-10-12
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import date, datetime


class EnhancedPredictionRequest(BaseModel):
    """增强预测请求"""
    stock_code: str = Field(..., description="股票代码", min_length=6, max_length=10)
    stock_name: Optional[str] = Field(default=None, description="股票名称")
    prediction_days: int = Field(default=3, description="预测天数", ge=1, le=10)
    prediction_type: str = Field(default='classification', description="预测类型：classification或regression")
    use_dtw: bool = Field(default=False, description="是否使用DTW距离")
    use_feature_selection: bool = Field(default=True, description="是否使用特征选择")
    n_features: int = Field(default=40, description="选择的特征数量", ge=10, le=100)
    

class EnhancedPredictionResponse(BaseModel):
    """增强预测响应"""
    prediction_id: str
    stock_code: str
    stock_name: str
    prediction_days: int
    prediction_type: str
    model_type: str
    k_value: int
    
    # 分类结果
    predicted_direction: Optional[str] = None
    direction_probability: Optional[float] = None
    direction_probabilities: Optional[Dict[str, float]] = None
    
    # 回归结果
    predicted_price: float
    predicted_change_percent: float
    current_price: float
    confidence_score: float
    
    # 特征信息
    feature_count: int
    selected_features: Optional[List[str]] = None
    
    # 其他
    validation_date: date
    execution_time: float
    created_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        from_attributes = True


class MultiplePredictionRequest(BaseModel):
    """多天数预测请求"""
    stock_code: str = Field(..., min_length=6, max_length=10)
    stock_name: Optional[str] = None
    prediction_days: List[int] = Field(..., min_items=1)
    prediction_type: str = Field(default='classification')
    use_dtw: bool = Field(default=False)
    use_feature_selection: bool = Field(default=True)
    n_features: int = Field(default=40, ge=10, le=100)


class MultiplePredictionResponse(BaseModel):
    """多天数预测响应"""
    stock_code: str
    stock_name: str
    current_price: float
    predictions: List[EnhancedPredictionResponse]
    
    class Config:
        from_attributes = True


class FeedbackRequest(BaseModel):
    """反馈请求"""
    prediction_id: str
    user_rating: Optional[int] = Field(default=None, ge=1, le=5)
    is_helpful: Optional[bool] = None
    feedback_text: Optional[str] = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    """反馈响应"""
    feedback_id: str
    prediction_id: str
    user_rating: Optional[int] = None
    is_helpful: Optional[bool] = None
    feedback_text: Optional[str] = None
    direction_accuracy_score: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class EnhancedPredictionDetailResponse(BaseModel):
    """增强预测详情（包含反馈）"""
    prediction: EnhancedPredictionResponse
    feedbacks: List[FeedbackResponse] = []
    validation_status: str
    
    class Config:
        from_attributes = True


class PredictionHistoryItem(BaseModel):
    """预测历史项"""
    prediction_id: str
    stock_code: str
    stock_name: str
    prediction_days: int
    prediction_type: Optional[str] = 'classification'
    
    # 分类结果
    predicted_direction: Optional[str] = None
    direction_probability: Optional[float] = None
    
    # 价格结果
    predicted_price: float
    predicted_change_percent: float
    confidence_score: float
    
    # 验证结果
    is_validated: bool
    actual_price: Optional[float] = None
    actual_direction: Optional[str] = None
    direction_correct: Optional[bool] = None
    price_error: Optional[float] = None
    
    # 时间
    validation_date: date
    created_at: datetime


class PredictionHistoryResponse(BaseModel):
    """预测历史响应"""
    total: int
    predictions: List[PredictionHistoryItem]


class EnhancedAccuracyStatistics(BaseModel):
    """增强准确率统计"""
    stock_code: Optional[str] = None
    total_predictions: int
    validated_predictions: int
    
    # 方向准确率（新增）
    direction_accuracy: float = Field(..., description="方向预测准确率", ge=0, le=1)
    direction_accuracy_by_class: Dict[str, float] = Field(default_factory=dict)
    
    # 价格准确率（兼容）
    average_price_accuracy: float = Field(..., ge=0, le=1)
    average_error_percent: float
    
    # 分天数统计
    accuracy_by_days: Dict[str, Any]
    
    # 时间范围
    start_date: str
    end_date: str
    
    # 最佳/最差预测
    best_prediction: Optional[PredictionHistoryItem] = None
    worst_prediction: Optional[PredictionHistoryItem] = None

