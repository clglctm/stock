"""
KNN增强预测系统
================

激进突破型KNN预测系统v2.0

核心功能：
- 60+特征工程
- 分类预测(五分类)
- DTW距离度量
- 特征选择
- 智能优化

作者: KNN增强团队
版本: v2.0
创建时间: 2025-10-12
"""

from app.services.knn.enhanced_knn_service import (
    enhanced_knn_service,
    EnhancedKNNPredictionService,
    create_classification_target
)

__all__ = [
    'enhanced_knn_service',
    'EnhancedKNNPredictionService',
    'create_classification_target'
]

