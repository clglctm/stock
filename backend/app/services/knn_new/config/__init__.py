"""
KNN 配置模块
============

配置管理相关模块的导出。

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

from app.services.knn_new.config.default_config import (
    DefaultConfig,
    KNNConfig,
    FeatureConfig,
    TrainingConfig,
    EnsembleConfig,
    CacheConfig,
    PerformanceConfig,
    DistanceMetric,
    KNN_ALGORITHM_CONFIG,
)

from app.services.knn_new.config.profile_config import (
    ProfileConfig,
    ProfileType,
    PerformanceProfile,
    AccuracyProfile,
    BalancedProfile,
    profile_config,
)

__all__ = [
    # 默认配置
    "DefaultConfig",
    "KNNConfig",
    "FeatureConfig",
    "TrainingConfig",
    "EnsembleConfig",
    "CacheConfig",
    "PerformanceConfig",
    "DistanceMetric",
    "KNN_ALGORITHM_CONFIG",

    # 配置模式
    "ProfileConfig",
    "ProfileType",
    "PerformanceProfile",
    "AccuracyProfile",
    "BalancedProfile",
    "profile_config",
]
