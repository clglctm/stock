"""
KNN 增强预测系统
=================

激进突破型 KNN 预测系统 v2.0

核心功能：
- 60+ 特征工程
- 分类预测 (五分类)
- DTW 距离度量
- 特征选择
- 智能优化

作者：KNN 增强团队
版本：v2.0
创建时间：2025-10-12
"""

# ========== v2 服务 ==========
from app.services.knn.enhanced_knn_v2_service import (
    enhanced_knn_service_v2,
    EnhancedKNNServiceV2,
    get_dynamic_thresholds
)

# 统一使用 v2 服务
enhanced_knn_service = enhanced_knn_service_v2
EnhancedKNNPredictionService = EnhancedKNNServiceV2

# ========== KNN 核心引擎 ==========
from app.services.knn.knn_engine import (
    knn_prediction_engine,
    KNNPredictionEngine,
    PredictionMode,
    MODE_CONFIGS
)

# ========== 特征管道 ==========
from app.services.knn.feature_pipeline import (
    feature_pipeline,
    FeaturePipeline,
    FeatureCacheConfig,
    FeaturePipelineResult
)

# ========== 预测缓存 ==========
from app.services.knn.prediction_cache import (
    prediction_cache,
    PredictionCache,
    PredictionResult,
    CacheEntry
)

# ========== 模型注册表 ==========
from app.services.knn.model_registry import (
    model_registry,
    ModelRegistry,
    ModelConfig,
    ModelInfo
)

__all__ = [
    # v2 服务
    'enhanced_knn_service',
    'enhanced_knn_service_v2',
    'EnhancedKNNServiceV2',
    'EnhancedKNNPredictionService',
    'get_dynamic_thresholds',

    # 核心引擎
    'knn_prediction_engine',
    'KNNPredictionEngine',
    'PredictionMode',
    'MODE_CONFIGS',

    # 特征管道
    'feature_pipeline',
    'FeaturePipeline',
    'FeatureCacheConfig',
    'FeaturePipelineResult',

    # 预测缓存
    'prediction_cache',
    'PredictionCache',
    'PredictionResult',
    'CacheEntry',

    # 模型注册表
    'model_registry',
    'ModelRegistry',
    'ModelConfig',
    'ModelInfo',
]
