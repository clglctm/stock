"""
KNN 预测系统重构版 v3.0
=======================

全新模块化架构的 KNN 预测系统：
- 清晰的模块边界
- 流式特征处理
- 模型热插拔
- 预测结果缓存
- 性能/准确模式切换

架构设计:
```
knn_new/
├── __init__.py              # 本文件，统一导出接口
├── knn_engine.py            # 核心预测引擎（统一入口）
├── feature_pipeline.py      # 特征管道（流式处理）
├── model_registry.py        # 模型注册表（热插拔）
├── prediction_cache.py      # 预测结果缓存
├── algorithms/              # 算法实现
│   ├── base_knn.py         # 基础 KNN 接口
│   ├── faiss_knn.py        # Faiss 加速版
│   ├── mahalanobis_knn.py  # 马氏距离版
│   └── lightweight_knn.py  # 轻量版（CPU 优化）
├── features/               # 特征工程
│   ├── core_features.py    # 核心 20 特征
│   └── feature_cache.py    # 特征缓存
└── config/                 # 配置管理
    ├── default_config.py   # 默认配置
    └── profile_config.py   # 性能/准确模式切换
```

目标指标:
| 指标 | 当前 | 目标 |
|------|------|------|
| 单股预测耗时 | 1-3 秒 | <200ms |
| 批量预测吞吐 | ~20 股/分钟 | ~150 股/分钟 |
| 代码行数 | ~8000 行 | ~3000 行 |

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

from app.services.knn_new.knn_engine import (
    KNNEngine,
    get_knn_engine,
    reset_knn_engine,
    PredictionRequest,
    PredictionResult,
)

# knn_engine 实例通过 get_knn_engine() 获取
knn_engine = None  # 占位符，保持向后兼容

from app.services.knn_new.feature_pipeline import (
    FeaturePipeline,
    FeatureConfig
)

from app.services.knn_new.model_registry import (
    ModelRegistry,
    ModelInfo,
    ModelType,
    ModelStatus,
    ProfileType,
)

from app.services.knn_new.prediction_cache import (
    PredictionCache,
    CacheEntry
)

# 算法模块导出
from app.services.knn_new.algorithms.base_knn import (
    BaseKNN,
    KNNConfig
)

from app.services.knn_new.algorithms.faiss_knn import (
    FaissKNN,
    FaissConfig
)

from app.services.knn_new.algorithms.mahalanobis_knn import (
    MahalanobisKNN,
    MahalanobisConfig
)

from app.services.knn_new.algorithms.lightweight_knn import (
    LightweightKNN,
    LightweightConfig
)

# 特征模块导出
from app.services.knn_new.features.core_features import (
    CoreFeatureCalculator,
    FeatureSet
)

from app.services.knn_new.features.feature_cache import (
    FeatureCache,
    FeatureKey
)

# 配置模块导出
from app.services.knn_new.config.default_config import (
    DefaultConfig,
    KNN_ALGORITHM_CONFIG
)

from app.services.knn_new.config.profile_config import (
    ProfileConfig,
    PerformanceProfile,
    AccuracyProfile,
    ProfileType,
)

__version__ = "3.0.0"

__all__ = [
    # 核心引擎
    "KNNEngine",
    "knn_engine",
    "get_knn_engine",
    "reset_knn_engine",
    "PredictionRequest",
    "PredictionResult",

    # 特征管道
    "FeaturePipeline",
    "FeatureConfig",

    # 模型注册表
    "ModelRegistry",
    "ModelInfo",
    "ModelType",
    "ModelStatus",
    "ProfileType",

    # 预测缓存
    "PredictionCache",
    "CacheEntry",

    # 算法实现
    "BaseKNN",
    "KNNConfig",
    "FaissKNN",
    "FaissConfig",
    "MahalanobisKNN",
    "MahalanobisConfig",
    "LightweightKNN",
    "LightweightConfig",

    # 特征工程
    "CoreFeatureCalculator",
    "FeatureSet",
    "FeatureCache",
    "FeatureKey",

    # 配置管理
    "DefaultConfig",
    "KNN_ALGORITHM_CONFIG",
    "ProfileConfig",
    "PerformanceProfile",
    "AccuracyProfile",
]
