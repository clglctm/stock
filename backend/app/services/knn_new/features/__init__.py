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

from app.services.knn_new.features.attention_features import (
    AttentionConfig,
    AttentionMLP,
    AttentionFeatureWeighting,
    AttentionFeatureProcessor,
    create_attention_processor,
    apply_attention_weighting,
)

from app.services.knn_new.features.regime_features import (
    RegimeFeatures,
    RegimeFeatureCalculator,
    RegimeFeatureProcessor,
    calculate_regime_features,
    get_regime_summary,
)

from app.services.knn_new.features.multi_period_features import (
    MultiPeriodFeatures,
    MultiPeriodFeatureCalculator,
    MultiPeriodFeatureProcessor,
    calculate_multi_period_features,
    get_resonance_signal,
    analyze_period_trend,
)

__all__ = [
    # 核心特征
    "CoreFeatureCalculator",
    "FeatureSet",
    # 缓存
    "FeatureCache",
    "FeatureKey",
    "get_feature_cache",
    "reset_feature_cache",
    # 注意力特征加权
    "AttentionConfig",
    "AttentionMLP",
    "AttentionFeatureWeighting",
    "AttentionFeatureProcessor",
    "create_attention_processor",
    "apply_attention_weighting",
    # 市场状态特征
    "RegimeFeatures",
    "RegimeFeatureCalculator",
    "RegimeFeatureProcessor",
    "calculate_regime_features",
    "get_regime_summary",
    # 多周期特征
    "MultiPeriodFeatures",
    "MultiPeriodFeatureCalculator",
    "MultiPeriodFeatureProcessor",
    "calculate_multi_period_features",
    "get_resonance_signal",
    "analyze_period_trend",
]
