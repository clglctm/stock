"""
距离度量模块
============

高级距离度量实现：
- DTW和加权距离（原有）
- 马氏距离（Mahalanobis Distance）- 考虑特征协方差
- Pearson相关距离 - 捕捉趋势相似性
- 自适应距离 - 动态组合多种距离度量
"""

from app.services.knn.distance_metrics.dtw_distance import (
    DTWDistanceCalculator,
    DTWKNeighborsRegressor,
    create_dtw_knn_regressor
)
from app.services.knn.distance_metrics.weighted_distance import (
    WeightedDistanceCalculator,
    WeightedKNeighborsRegressor,
    AdaptiveWeightOptimizer,
    create_weighted_knn_regressor
)
from app.services.knn.distance_metrics.mahalanobis import (
    MahalanobisDistance,
    MahalanobisKNNRegressor,
    create_mahalanobis_knn
)
from app.services.knn.distance_metrics.mahalanobis_enhanced import (
    MahalanobisDistanceEnhanced,
    MahalanobisKNNEnhanced,
    create_mahalanobis_knn_enhanced,
    benchmark_mahalanobis_enhanced
)
from app.services.knn.distance_metrics.pearson import (
    PearsonDistance,
    PearsonKNNRegressor,
    create_pearson_knn
)
from app.services.knn.distance_metrics.adaptive import (
    AdaptiveDistance,
    create_adaptive_knn
)

__all__ = [
    # 原有
    'DTWDistanceCalculator',
    'DTWKNeighborsRegressor',
    'create_dtw_knn_regressor',
    'WeightedDistanceCalculator',
    'WeightedKNeighborsRegressor',
    'AdaptiveWeightOptimizer',
    'create_weighted_knn_regressor',
    # 马氏距离
    'MahalanobisDistance',
    'MahalanobisKNNRegressor',
    'create_mahalanobis_knn',
    'MahalanobisDistanceEnhanced',
    'MahalanobisKNNEnhanced',
    'create_mahalanobis_knn_enhanced',
    'benchmark_mahalanobis_enhanced',
    # Pearson 和自适应
    'PearsonDistance',
    'PearsonKNNRegressor',
    'create_pearson_knn',
    'AdaptiveDistance',
    'create_adaptive_knn'
]

