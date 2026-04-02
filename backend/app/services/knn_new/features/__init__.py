"""
KNN 特征工程模块
================

提供特征计算和缓存功能：
- CoreFeatureCalculator: 核心 20 特征计算
- FeatureCache: 特征缓存管理

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

from app.services.knn_new.features.core_features import (
    CoreFeatureCalculator,
    FeatureSet,
)

from app.services.knn_new.features.feature_cache import (
    FeatureCache,
    FeatureKey,
    get_feature_cache,
    reset_feature_cache,
)

__all__ = [
    "CoreFeatureCalculator",
    "FeatureSet",
    "FeatureCache",
    "FeatureKey",
    "get_feature_cache",
    "reset_feature_cache",
]
