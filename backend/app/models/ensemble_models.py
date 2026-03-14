"""
集成学习数据模型
===============

定义集成预测的请求和响应模型

作者: KNN集成团队
版本: v3.0
创建时间: 2025-10-12
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Tuple
from datetime import datetime


class EnsemblePredictionRequest(BaseModel):
    """集成预测请求"""
    
    stock_code: str = Field(..., description="股票代码", example="600519")
    stock_name: Optional[str] = Field(None, description="股票名称", example="贵州茅台")
    prediction_days: int = Field(
        3, 
        ge=1, 
        le=10, 
        description="预测天数，范围1-10"
    )
    
    # 集成配置
    ensemble_config: Optional[Dict] = Field(
        None, 
        description="集成配置，可选参数",
        example={
            "weights": {
                "knn_regressor": 0.35,
                "random_forest": 0.30,
                "xgboost": 0.35
            },
            "auto_optimize_weights": False,
            "rf_n_estimators": 100,
            "xgb_learning_rate": 0.05
        }
    )
    
    # 特征配置
    use_feature_selection: bool = Field(
        True, 
        description="是否使用特征选择"
    )
    n_features: int = Field(
        40, 
        ge=20, 
        le=60, 
        description="选择的特征数量"
    )
    use_dtw: bool = Field(
        False, 
        description="是否对KNN回归使用DTW距离（耗时较长）"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "stock_code": "600519",
                "stock_name": "贵州茅台",
                "prediction_days": 3,
                "use_feature_selection": True,
                "n_features": 40,
                "use_dtw": False
            }
        }


class EnsemblePredictionResponse(BaseModel):
    """集成预测响应"""
    
    # 基本信息
    prediction_id: str = Field(..., description="预测ID")
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    prediction_days: int = Field(..., description="预测天数")
    prediction_type: str = Field(default="ensemble", description="预测类型")
    model_type: str = Field(default="ensemble", description="模型类型")
    k_value: int = Field(..., description="KNN的K值")
    
    # 方向预测（来自分类器）
    predicted_direction: str = Field(
        ..., 
        description="预测方向",
        example="up"
    )
    direction_probability: float = Field(
        ..., 
        ge=0, 
        le=1,
        description="方向概率",
        example=0.72
    )
    direction_probabilities: Dict[str, float] = Field(
        ..., 
        description="所有方向的概率分布",
        example={
            "strong_down": 0.05,
            "down": 0.10,
            "neutral": 0.13,
            "up": 0.72,
            "strong_up": 0.00
        }
    )
    
    # 价格预测（来自集成回归）
    predicted_price: float = Field(
        ..., 
        description="预测价格",
        example=1470.50
    )
    predicted_change_percent: float = Field(
        ..., 
        description="预测涨跌幅(%)",
        example=2.83
    )
    current_price: float = Field(
        ..., 
        description="当前价格",
        example=1430.00
    )
    
    # 集成信息
    individual_predictions: Dict[str, float] = Field(
        ..., 
        description="各模型独立预测的涨跌幅(%)",
        example={
            "knn_regressor": 2.30,
            "random_forest": 2.10,
            "xgboost": 2.50
        }
    )
    model_contributions: Dict[str, float] = Field(
        ...,
        description="各模型的加权贡献(%)",
        example={
            "knn_regressor": 0.805,
            "random_forest": 0.630,
            "xgboost": 0.875
        }
    )
    ensemble_weights: Dict[str, float] = Field(
        ...,
        description="集成权重",
        example={
            "knn_regressor": 0.35,
            "random_forest": 0.30,
            "xgboost": 0.35
        }
    )
    
    # 置信度评估
    consistency_score: float = Field(
        ..., 
        ge=0, 
        le=1, 
        description="一致性评分（分类vs回归）",
        example=0.85
    )
    uncertainty_score: float = Field(
        ..., 
        ge=0, 
        description="不确定性评分（模型预测的标准差）",
        example=0.008
    )
    confidence_score: float = Field(
        ..., 
        ge=0, 
        le=1, 
        description="综合置信度",
        example=0.78
    )
    
    # 预测区间
    prediction_interval: Tuple[float, float] = Field(
        ...,
        description="95%置信区间 (下限价格, 上限价格)",
        example=(1450.00, 1490.00)
    )
    
    # 特征信息
    feature_count: int = Field(..., description="使用的特征数量")
    selected_features: list = Field(
        default_factory=list,
        description="选择的特征列表（前20个）"
    )
    
    # 其他
    validation_date: str = Field(..., description="验证日期")
    execution_time: float = Field(..., description="执行时间（秒）")
    created_at: str = Field(..., description="创建时间")
    
    class Config:
        json_schema_extra = {
            "example": {
                "prediction_id": "ensemble_pred_600519_1760270591464",
                "stock_code": "600519",
                "stock_name": "贵州茅台",
                "prediction_days": 3,
                "prediction_type": "ensemble",
                "model_type": "ensemble",
                "k_value": 10,
                "predicted_direction": "up",
                "direction_probability": 0.72,
                "direction_probabilities": {
                    "strong_down": 0.00,
                    "down": 0.05,
                    "neutral": 0.23,
                    "up": 0.72,
                    "strong_up": 0.00
                },
                "predicted_price": 1470.50,
                "predicted_change_percent": 2.83,
                "current_price": 1430.00,
                "individual_predictions": {
                    "knn_regressor": 2.30,
                    "random_forest": 2.10,
                    "xgboost": 2.50
                },
                "model_contributions": {
                    "knn_regressor": 0.805,
                    "random_forest": 0.630,
                    "xgboost": 0.875
                },
                "ensemble_weights": {
                    "knn_regressor": 0.35,
                    "random_forest": 0.30,
                    "xgboost": 0.35
                },
                "consistency_score": 0.85,
                "uncertainty_score": 0.008,
                "confidence_score": 0.78,
                "prediction_interval": (1450.00, 1490.00),
                "feature_count": 40,
                "selected_features": ["volume_rolling_zscore_20", "macd_rolling_std_10"],
                "validation_date": "2025-10-15",
                "execution_time": 1.25,
                "created_at": "2025-10-12T20:30:00"
            }
        }


class EnsembleStatistics(BaseModel):
    """集成模型统计信息"""
    
    total_predictions: int = Field(..., description="总预测数")
    avg_consistency_score: float = Field(..., description="平均一致性评分")
    avg_uncertainty: float = Field(..., description="平均不确定性")
    avg_confidence: float = Field(..., description="平均置信度")
    
    model_performance: Dict[str, Dict[str, float]] = Field(
        ...,
        description="各模型性能统计",
        example={
            "knn_regressor": {"avg_prediction": 2.3, "std": 0.5},
            "random_forest": {"avg_prediction": 2.1, "std": 0.4},
            "xgboost": {"avg_prediction": 2.5, "std": 0.6}
        }
    )


class ModelPerformance(BaseModel):
    """单个模型性能"""
    
    model_name: str
    mse: float = Field(..., description="均方误差")
    rmse: float = Field(..., description="均方根误差")
    mae: float = Field(..., description="平均绝对误差")
    r2: float = Field(..., description="R²分数")

