"""
KNN预测系统Pydantic Schema
==========================

定义KNN股票价格预测系统的数据验证和序列化模型

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any, Union
from datetime import date, datetime


class PredictionRequest(BaseModel):
    """预测请求"""
    stock_code: str = Field(..., description="股票代码或指数代码", min_length=6, max_length=10)
    stock_name: Optional[str] = Field(default=None, description="股票名称")
    prediction_days: Union[int, List[int]] = Field(default=3, description="预测天数（单个或多个）")
    k_value: Optional[int] = Field(default=None, description="KNN的K值", ge=3, le=20)
    
    @field_validator('stock_code')
    @classmethod
    def validate_stock_code(cls, v: str) -> str:
        """验证股票代码或指数代码格式"""
        if not v:
            raise ValueError('代码不能为空')
        
        # 股票代码：6位纯数字（如 600519）
        if len(v) == 6 and v.isdigit():
            return v
        
        # 指数代码：新格式（如 1A0001, 399001）
        if len(v) == 8 and v[:2] in ['sh', 'sz'] and v[2:].isdigit():
            return v
        
        # 指数类型：shanghai, shenzhen, csi300, gem
        if v in ['shanghai', 'shenzhen', 'csi300', 'gem']:
            return v
        
        raise ValueError('代码格式不正确：应为6位股票代码（如600519）或指数代码（如1A0001）或指数类型（如shanghai）')
    
    @field_validator('prediction_days')
    @classmethod
    def validate_prediction_days(cls, v: Union[int, List[int]]) -> Union[int, List[int]]:
        """验证预测天数"""
        if isinstance(v, int):
            if v < 1 or v > 10:
                raise ValueError('预测天数必须在1-10之间')
        elif isinstance(v, list):
            if not v:
                raise ValueError('预测天数列表不能为空')
            for day in v:
                if not isinstance(day, int) or day < 1 or day > 10:
                    raise ValueError('预测天数必须在1-10之间')
        else:
            raise ValueError('预测天数必须是整数或整数列表')
        return v
    
    @field_validator('stock_name')
    @classmethod
    def validate_stock_name(cls, v: Optional[str]) -> str:
        """验证股票名称，如果为空则返回空字符串"""
        return v.strip() if v else ''


class SimilarCase(BaseModel):
    """相似案例"""
    date: str = Field(..., description="日期")
    price: float = Field(..., description="价格")
    change_percent: float = Field(..., description="涨跌幅")
    similarity_score: float = Field(..., description="相似度分数", ge=0, le=1)
    distance: float = Field(..., description="特征距离")


class PredictionResponse(BaseModel):
    """预测响应"""
    prediction_id: str = Field(..., description="预测ID")
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    prediction_days: int = Field(..., description="预测天数")
    k_value: int = Field(..., description="KNN的K值")
    
    # 预测结果
    predicted_price: float = Field(..., description="预测价格")
    predicted_change_percent: float = Field(..., description="预测涨跌幅")
    confidence_score: float = Field(..., description="置信度", ge=0, le=1)
    price_range_low: float = Field(..., description="价格区间下限")
    price_range_high: float = Field(..., description="价格区间上限")
    
    # 当前状态
    current_price: float = Field(..., description="当前价格")
    
    # 分析详情
    similar_cases: List[SimilarCase] = Field(..., description="相似案例")
    feature_importance: Dict[str, float] = Field(..., description="特征重要性")
    
    # 验证相关
    validation_date: date = Field(..., description="验证日期")
    is_validated: bool = Field(default=False, description="是否已验证")
    actual_price: Optional[float] = Field(default=None, description="实际价格")
    actual_change_percent: Optional[float] = Field(default=None, description="实际涨跌幅")
    prediction_error: Optional[float] = Field(default=None, description="预测误差")
    
    # 时间戳
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        from_attributes = True


class MultiplePredictionResponse(BaseModel):
    """多天数预测响应"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    predictions: List[PredictionResponse] = Field(..., description="多个预测结果")
    current_price: float = Field(..., description="当前价格")
    
    class Config:
        from_attributes = True


class FeedbackRequest(BaseModel):
    """反馈请求"""
    prediction_id: str = Field(..., description="预测ID")
    user_rating: Optional[int] = Field(default=None, description="用户评分", ge=1, le=5)
    is_helpful: Optional[bool] = Field(default=None, description="是否有帮助")
    feedback_text: Optional[str] = Field(default=None, description="反馈文字", max_length=1000)


class FeedbackResponse(BaseModel):
    """反馈响应"""
    feedback_id: str = Field(..., description="反馈ID")
    prediction_id: str = Field(..., description="预测ID")
    user_rating: Optional[int] = Field(default=None, description="用户评分")
    is_helpful: Optional[bool] = Field(default=None, description="是否有帮助")
    feedback_text: Optional[str] = Field(default=None, description="反馈文字")
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        from_attributes = True


class PredictionHistoryItem(BaseModel):
    """预测历史项目"""
    prediction_id: str = Field(..., description="预测ID")
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    prediction_days: int = Field(..., description="预测天数")
    predicted_price: float = Field(..., description="预测价格")
    predicted_change_percent: float = Field(..., description="预测涨跌幅")
    confidence_score: float = Field(..., description="置信度")
    
    # 验证结果
    is_validated: bool = Field(..., description="是否已验证")
    actual_price: Optional[float] = Field(default=None, description="实际价格")
    actual_change_percent: Optional[float] = Field(default=None, description="实际涨跌幅")
    prediction_error: Optional[float] = Field(default=None, description="预测误差")
    
    # 时间
    validation_date: date = Field(..., description="验证日期")
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        from_attributes = True


class PredictionHistoryResponse(BaseModel):
    """预测历史响应"""
    total: int = Field(..., description="总数")
    predictions: List[PredictionHistoryItem] = Field(..., description="预测列表")


class AccuracyStatistics(BaseModel):
    """准确率统计"""
    stock_code: Optional[str] = Field(default=None, description="股票代码")
    total_predictions: int = Field(..., description="总预测次数")
    validated_predictions: int = Field(..., description="已验证预测次数")
    
    # 准确率指标
    average_price_accuracy: float = Field(..., description="平均价格准确率", ge=0, le=1)
    average_trend_accuracy: float = Field(..., description="平均趋势准确率", ge=0, le=1)
    average_error_percent: float = Field(..., description="平均误差百分比")
    
    # 分天数统计
    accuracy_by_days: Dict[str, Dict[str, Any]] = Field(..., description="按预测天数分组的准确率")
    
    # 时间范围
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")
    
    # 最佳/最差预测
    best_prediction: Optional[PredictionHistoryItem] = Field(default=None, description="最佳预测")
    worst_prediction: Optional[PredictionHistoryItem] = Field(default=None, description="最差预测")


class PredictionDetailResponse(BaseModel):
    """预测详情响应（包含反馈）"""
    prediction: PredictionResponse = Field(..., description="预测信息")
    feedbacks: List[FeedbackResponse] = Field(default_factory=list, description="反馈列表")
    validation_status: str = Field(..., description="验证状态")


class ValidationTaskResponse(BaseModel):
    """验证任务响应"""
    task_id: str = Field(..., description="任务ID")
    prediction_id: str = Field(..., description="预测ID")
    validation_date: date = Field(..., description="验证日期")
    status: str = Field(..., description="状态")
    executed_at: Optional[datetime] = Field(default=None, description="执行时间")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    
    class Config:
        from_attributes = True


class BatchValidationResponse(BaseModel):
    """批量验证响应"""
    total_tasks: int = Field(..., description="总任务数")
    completed: int = Field(..., description="完成数")
    failed: int = Field(..., description="失败数")
    tasks: List[ValidationTaskResponse] = Field(..., description="任务列表")

