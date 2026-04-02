"""
性能/准确模式切换配置
=====================

支持快速切换不同的性能配置模式：
- PerformanceProfile: 性能优先，适合批量预测
- AccuracyProfile: 准确优先，适合单股深度分析
- BalancedProfile: 平衡模式，默认配置

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

from .default_config import (
    DefaultConfig,
    KNNConfig,
    FeatureConfig,
    TrainingConfig,
    EnsembleConfig,
    CacheConfig,
    PerformanceConfig,
    DistanceMetric,
)


class ProfileType(Enum):
    """配置模式类型"""
    PERFORMANCE = "performance"
    ACCURACY = "accuracy"
    BALANCED = "balanced"


@dataclass
class PerformanceProfile:
    """性能优先配置 - 适合批量预测"""

    description: str = "性能优先模式，预测速度提升 5-10 倍，适合批量预测场景"

    knn: KNNConfig = field(default_factory=lambda: KNNConfig(
        n_neighbors=10,
        weights="distance",
        metric=DistanceMetric.EUCLIDEAN,
        algorithm="auto",
        leaf_size=30,
        n_jobs=-1,
    ))

    feature: FeatureConfig = field(default_factory=lambda: FeatureConfig(
        n_features=15,  # 减少特征数量
        use_feature_selection=True,
        selection_method="variance",  # 简化特征选择
        use_pca=True,  # 启用 PCA 降维
        pca_variance_threshold=0.80,  # 保留 80% 方差
        use_feature_interaction=False,  # 关闭特征交互
        interaction_max_features=0,
        cache_enabled=True,
        cache_ttl_seconds=600,  # 10 分钟缓存
    ))

    training: TrainingConfig = field(default_factory=lambda: TrainingConfig(
        window_size=200,  # 减少训练样本
        min_samples=150,
        standard_samples=200,
        minimum_samples=150,
        warn_threshold=200,
    ))

    ensemble: EnsembleConfig = field(default_factory=lambda: EnsembleConfig(
        enabled=False,  # 关闭集成学习
        models=["knn"],
        weights={"knn": 1.0},
        auto_optimize_weights=False,
    ))

    performance: PerformanceConfig = field(default_factory=lambda: PerformanceConfig(
        use_faiss=True,  # 启用 Faiss 加速
        simplified_ensemble=True,
        max_concurrent=30,  # 提高并发度
        batch_size=20,
        use_gpu=False,
    ))

    cache: CacheConfig = field(default_factory=lambda: CacheConfig(
        prediction_cache_enabled=True,
        prediction_cache_ttl_seconds=300,  # 5 分钟
        feature_cache_enabled=True,
        feature_cache_ttl_seconds=600,  # 10 分钟
        model_cache_enabled=False,  # 关闭模型缓存节省内存
        max_cache_size=500,
    ))

    def to_config(self) -> DefaultConfig:
        """转换为 DefaultConfig"""
        config = DefaultConfig()
        config.knn = self.knn
        config.feature = self.feature
        config.training = self.training
        config.ensemble = self.ensemble
        config.performance = self.performance
        config.cache = self.cache
        return config

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.to_config().to_dict()


@dataclass
class AccuracyProfile:
    """准确优先配置 - 适合单股深度分析"""

    description: str = "准确优先模式，使用全部特征和集成学习，适合重要决策场景"

    knn: KNNConfig = field(default_factory=lambda: KNNConfig(
        n_neighbors=15,
        weights="distance",
        metric=DistanceMetric.MAHALANOBIS,  # 马氏距离更准确
        algorithm="auto",
        leaf_size=50,
        n_jobs=-1,
    ))

    feature: FeatureConfig = field(default_factory=lambda: FeatureConfig(
        n_features=40,  # 更多特征
        use_feature_selection=True,
        selection_method="hybrid",  # 混合特征选择
        use_pca=False,  # 不降维保留信息
        pca_variance_threshold=0.95,
        use_feature_interaction=True,  # 启用特征交互
        interaction_max_features=30,
        cache_enabled=True,
        cache_ttl_seconds=3600,  # 1 小时缓存
    ))

    training: TrainingConfig = field(default_factory=lambda: TrainingConfig(
        window_size=350,  # 更多训练样本
        min_samples=250,
        standard_samples=350,
        minimum_samples=200,
        warn_threshold=300,
    ))

    ensemble: EnsembleConfig = field(default_factory=lambda: EnsembleConfig(
        enabled=True,  # 启用集成学习
        models=["knn", "random_forest", "xgboost"],
        weights={"knn": 0.35, "random_forest": 0.30, "xgboost": 0.35},
        auto_optimize_weights=True,  # 自动优化权重
    ))

    performance: PerformanceConfig = field(default_factory=lambda: PerformanceConfig(
        use_faiss=False,  # 不启用 Faiss（马氏距离不支持）
        simplified_ensemble=False,
        max_concurrent=10,  # 降低并发保证准确性
        batch_size=5,
        use_gpu=False,
    ))

    cache: CacheConfig = field(default_factory=lambda: CacheConfig(
        prediction_cache_enabled=True,
        prediction_cache_ttl_seconds=600,  # 10 分钟
        feature_cache_enabled=True,
        feature_cache_ttl_seconds=3600,  # 1 小时
        model_cache_enabled=True,  # 启用模型缓存
        max_cache_size=2000,
    ))

    def to_config(self) -> DefaultConfig:
        """转换为 DefaultConfig"""
        config = DefaultConfig()
        config.knn = self.knn
        config.feature = self.feature
        config.training = self.training
        config.ensemble = self.ensemble
        config.performance = self.performance
        config.cache = self.cache
        return config

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.to_config().to_dict()


@dataclass
class BalancedProfile:
    """平衡配置 - 默认推荐"""

    description: str = "平衡模式，兼顾性能和准确性，适合日常使用"

    knn: KNNConfig = field(default_factory=lambda: KNNConfig(
        n_neighbors=12,
        weights="distance",
        metric=DistanceMetric.EUCLIDEAN,
        algorithm="auto",
        leaf_size=30,
        n_jobs=-1,
    ))

    feature: FeatureConfig = field(default_factory=lambda: FeatureConfig(
        n_features=20,
        use_feature_selection=True,
        selection_method="variance_correlation",
        use_pca=False,
        pca_variance_threshold=0.85,
        use_feature_interaction=False,
        interaction_max_features=20,
        cache_enabled=True,
        cache_ttl_seconds=1800,  # 30 分钟
    ))

    training: TrainingConfig = field(default_factory=lambda: TrainingConfig(
        window_size=250,
        min_samples=200,
        standard_samples=250,
        minimum_samples=200,
        warn_threshold=250,
    ))

    ensemble: EnsembleConfig = field(default_factory=lambda: EnsembleConfig(
        enabled=True,
        models=["knn", "random_forest"],  # 简化集成
        weights={"knn": 0.50, "random_forest": 0.50},
        auto_optimize_weights=False,
    ))

    performance: PerformanceConfig = field(default_factory=lambda: PerformanceConfig(
        use_faiss=True,
        simplified_ensemble=True,
        max_concurrent=20,
        batch_size=10,
        use_gpu=False,
    ))

    cache: CacheConfig = field(default_factory=lambda: CacheConfig(
        prediction_cache_enabled=True,
        prediction_cache_ttl_seconds=300,
        feature_cache_enabled=True,
        feature_cache_ttl_seconds=1800,
        model_cache_enabled=True,
        max_cache_size=1000,
    ))

    def to_config(self) -> DefaultConfig:
        """转换为 DefaultConfig"""
        config = DefaultConfig()
        config.knn = self.knn
        config.feature = self.feature
        config.training = self.training
        config.ensemble = self.ensemble
        config.performance = self.performance
        config.cache = self.cache
        return config

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.to_config().to_dict()


class ProfileConfig:
    """配置管理器 - 支持热切换模式"""

    _instance = None
    _current_profile: ProfileType = ProfileType.BALANCED
    _current_config: Optional[DefaultConfig] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._profiles = {
                ProfileType.PERFORMANCE: PerformanceProfile(),
                ProfileType.ACCURACY: AccuracyProfile(),
                ProfileType.BALANCED: BalancedProfile(),
            }
            self._current_config = self._profiles[self._current_profile].to_config()
            self._initialized = True

    def get_profile(self, profile_type: ProfileType) -> Any:
        """获取指定配置模式"""
        return self._profiles.get(profile_type)

    def set_profile(self, profile_type: ProfileType) -> DefaultConfig:
        """切换配置模式"""
        self._current_profile = profile_type
        self._current_config = self._profiles[profile_type].to_config()
        return self._current_config

    def get_current_profile(self) -> ProfileType:
        """获取当前配置模式"""
        return self._current_profile

    def get_current_config(self) -> DefaultConfig:
        """获取当前配置"""
        return self._current_config

    def get_config(self, profile_type: ProfileType) -> DefaultConfig:
        """获取指定模式的配置（不切换）"""
        return self._profiles[profile_type].to_config()


# 全局单例
profile_config = ProfileConfig()
