"""
KNN 系统默认配置
================

定义新架构的默认参数，替代原有的 knn_config.py。
配置更加简洁、模块化，支持热更新。

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum


class DistanceMetric(Enum):
    """距离度量方式"""
    EUCLIDEAN = "euclidean"
    MANHATTAN = "manhattan"
    MAHALANOBIS = "mahalanobis"
    COSINE = "cosine"
    DTW = "dtw"
    PEARSON = "pearson"


class PredictionMode(Enum):
    """预测模式"""
    CLASSIFICATION = "classification"  # 五分类：strong_down, down, neutral, up, strong_up
    REGRESSION = "regression"          # 回归：直接预测涨跌幅


class ProfileType(Enum):
    """性能配置模式"""
    PERFORMANCE = "performance"  # 性能优先
    ACCURACY = "accuracy"        # 准确优先
    BALANCED = "balanced"        # 平衡模式


@dataclass
class KNNConfig:
    """KNN 算法配置"""
    n_neighbors: int = 15
    weights: str = "distance"  # "uniform" 或 "distance"
    metric: DistanceMetric = DistanceMetric.EUCLIDEAN
    algorithm: str = "auto"  # "auto", "ball_tree", "kd_tree", "brute"
    leaf_size: int = 30
    n_jobs: int = -1  # -1 表示使用所有 CPU 核心


@dataclass
class FeatureConfig:
    """特征工程配置"""
    n_features: int = 20
    use_feature_selection: bool = True
    selection_method: str = "variance_correlation"
    use_pca: bool = False
    pca_variance_threshold: float = 0.85
    use_feature_interaction: bool = False
    interaction_max_features: int = 20
    cache_enabled: bool = True
    cache_ttl_seconds: int = 1800
    # NaN 填充方法：'ffill' (前向填充), 'interpolate' (线性插值), 'dropna' (丢弃 NaN 行)
    feature_fill_method: str = 'dropna'

    # 新增特征模块配置
    use_attention: bool = True  # 是否启用注意力特征加权
    attention_hidden_dim: int = 64
    attention_dropout: float = 0.1
    attention_use_batch_norm: bool = True

    use_regime: bool = True  # 是否启用市场状态特征
    regime_adx_period: int = 14
    regime_volatility_period: int = 20

    use_multi_period: bool = True  # 是否启用多周期特征
    multi_period_cache_ttl: int = 1800  # 多周期特征缓存 TTL（秒）
    use_resonance: bool = True  # 是否计算共振信号


@dataclass
class TrainingConfig:
    """训练配置"""
    window_size: int = 250  # 固定训练样本数量
    min_samples: int = 200  # 最低样本阈值
    standard_samples: int = 250  # 标准训练样本数量
    minimum_samples: int = 200  # 最低样本阈值
    warn_threshold: int = 250  # 警告阈值


@dataclass
class EnsembleConfig:
    """集成学习配置"""
    enabled: bool = True
    models: List[str] = field(default_factory=lambda: ["knn", "random_forest", "xgboost"])
    weights: Dict[str, float] = field(default_factory=lambda: {
        "knn": 0.40,
        "random_forest": 0.30,
        "xgboost": 0.30
    })
    auto_optimize_weights: bool = False


@dataclass
class CacheConfig:
    """缓存配置"""
    prediction_cache_enabled: bool = True
    prediction_cache_ttl_seconds: int = 300  # 5 分钟
    feature_cache_enabled: bool = True
    feature_cache_ttl_seconds: int = 1800  # 30 分钟
    model_cache_enabled: bool = True
    max_cache_size: int = 1000  # 最大缓存条目数


@dataclass
class PerformanceConfig:
    """性能优化配置"""
    use_faiss: bool = True
    simplified_ensemble: bool = True  # 简化集成：仅 KNN+RF
    max_concurrent: int = 20
    batch_size: int = 10
    use_gpu: bool = False


@dataclass
class DefaultConfig:
    """默认配置（所有配置项的集合）"""

    knn: KNNConfig = field(default_factory=KNNConfig)
    feature: FeatureConfig = field(default_factory=FeatureConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    ensemble: EnsembleConfig = field(default_factory=EnsembleConfig)
    cache: CacheConfig = field(default_factory=CacheConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)

    @classmethod
    def performance_profile(cls) -> "DefaultConfig":
        """性能优先配置"""
        config = cls()
        config.knn.n_neighbors = 10
        config.knn.metric = DistanceMetric.EUCLIDEAN
        config.feature.n_features = 15
        config.feature.use_pca = True
        config.ensemble.enabled = False
        config.performance.use_faiss = True
        config.performance.simplified_ensemble = True
        config.cache.prediction_cache_ttl_seconds = 300
        return config

    @classmethod
    def accuracy_profile(cls) -> "DefaultConfig":
        """准确优先配置"""
        config = cls()
        config.knn.n_neighbors = 15
        config.knn.metric = DistanceMetric.MAHALANOBIS
        config.feature.n_features = 30
        config.feature.use_feature_interaction = True
        config.ensemble.enabled = True
        config.ensemble.models = ["knn", "random_forest", "xgboost"]
        config.performance.use_faiss = False
        config.performance.simplified_ensemble = False
        return config

    @classmethod
    def balanced_profile(cls) -> "DefaultConfig":
        """平衡配置"""
        config = cls()
        config.knn.n_neighbors = 12
        config.knn.metric = DistanceMetric.EUCLIDEAN
        config.feature.n_features = 20
        config.feature.use_pca = False
        config.ensemble.enabled = True
        config.ensemble.weights = {"knn": 0.40, "random_forest": 0.30, "xgboost": 0.30}
        config.performance.use_faiss = True
        config.performance.simplified_ensemble = True
        return config

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "knn": {
                "n_neighbors": self.knn.n_neighbors,
                "weights": self.knn.weights,
                "metric": self.knn.metric.value,
                "algorithm": self.knn.algorithm,
                "leaf_size": self.knn.leaf_size,
                "n_jobs": self.knn.n_jobs,
            },
            "feature": {
                "n_features": self.feature.n_features,
                "use_feature_selection": self.feature.use_feature_selection,
                "selection_method": self.feature.selection_method,
                "use_pca": self.feature.use_pca,
                "pca_variance_threshold": self.feature.pca_variance_threshold,
                "use_feature_interaction": self.feature.use_feature_interaction,
                "interaction_max_features": self.feature.interaction_max_features,
                "cache_enabled": self.feature.cache_enabled,
                "cache_ttl_seconds": self.feature.cache_ttl_seconds,
                # 新增特征模块配置
                "use_attention": self.feature.use_attention,
                "attention_hidden_dim": self.feature.attention_hidden_dim,
                "attention_dropout": self.feature.attention_dropout,
                "attention_use_batch_norm": self.feature.attention_use_batch_norm,
                "use_regime": self.feature.use_regime,
                "regime_adx_period": self.feature.regime_adx_period,
                "regime_volatility_period": self.feature.regime_volatility_period,
                "use_multi_period": self.feature.use_multi_period,
                "multi_period_cache_ttl": self.feature.multi_period_cache_ttl,
                "use_resonance": self.feature.use_resonance,
            },
            "training": {
                "window_size": self.training.window_size,
                "min_samples": self.training.min_samples,
                "standard_samples": self.training.standard_samples,
                "minimum_samples": self.training.minimum_samples,
                "warn_threshold": self.training.warn_threshold,
            },
            "ensemble": {
                "enabled": self.ensemble.enabled,
                "models": self.ensemble.models,
                "weights": self.ensemble.weights,
                "auto_optimize_weights": self.ensemble.auto_optimize_weights,
            },
            "cache": {
                "prediction_cache_enabled": self.cache.prediction_cache_enabled,
                "prediction_cache_ttl_seconds": self.cache.prediction_cache_ttl_seconds,
                "feature_cache_enabled": self.cache.feature_cache_enabled,
                "feature_cache_ttl_seconds": self.cache.feature_cache_ttl_seconds,
                "model_cache_enabled": self.cache.model_cache_enabled,
                "max_cache_size": self.cache.max_cache_size,
            },
            "performance": {
                "use_faiss": self.performance.use_faiss,
                "simplified_ensemble": self.performance.simplified_ensemble,
                "max_concurrent": self.performance.max_concurrent,
                "batch_size": self.performance.batch_size,
                "use_gpu": self.performance.use_gpu,
            },
        }


# 全局默认配置实例
KNN_ALGORITHM_CONFIG = DefaultConfig.balanced_profile()
