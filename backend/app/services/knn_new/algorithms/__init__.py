"""
KNN 算法模块
============

提供多种 KNN 算法实现：
- BaseKNN: 基础 sklearn 实现
- FaissKNN: Faiss 加速实现
- MahalanobisKNN: 马氏距离实现
- LightweightKNN: 轻量级实现
- CosineKNN: 余弦相似度实现（Phase 3 新增）
- HybridCosineEuclideanKNN: 混合距离实现（Phase 3 新增）

作者：KNN 重构团队
版本：v3.2.0
创建时间：2026-04-02
"""

from app.services.knn_new.algorithms.base_knn import (
    BaseKNN,
    KNNConfig,
)

from app.services.knn_new.algorithms.faiss_knn import (
    FaissKNN,
    FaissConfig,
)

from app.services.knn_new.algorithms.mahalanobis_knn import (
    MahalanobisKNN,
    MahalanobisConfig,
)

from app.services.knn_new.algorithms.lightweight_knn import (
    LightweightKNN,
    LightweightConfig,
)

from app.services.knn_new.algorithms.cosine_knn import (
    CosineKNN,
    CosineKNNConfig,
    HybridCosineEuclideanKNN,
    create_cosine_knn,
    cosine_similarity_score,
)

# Phase 2 样本选择优化模块
from app.services.knn_new.algorithms.adaptive_knn import (
    AdaptiveKNN,
    AdaptiveKNNConfig,
    AdaptiveKNNSelector,
)

from app.services.knn_new.algorithms.time_decay_knn import (
    TimeDecayKNN,
    TimeDecayConfig,
    TimeDecayCalculator,
)

from app.services.knn_new.algorithms.quality_knn import (
    QualityKNN,
    QualityKNNConfig,
    QualityScoreCalculator,
    QualityFilter,
)

__all__ = [
    # 基础算法
    "BaseKNN",
    "KNNConfig",
    "FaissKNN",
    "FaissConfig",
    "MahalanobisKNN",
    "MahalanobisConfig",
    "LightweightKNN",
    "LightweightConfig",
    # Phase 3 距离度量
    "CosineKNN",
    "CosineKNNConfig",
    "HybridCosineEuclideanKNN",
    "create_cosine_knn",
    "cosine_similarity_score",
    # Phase 2 样本优化
    "AdaptiveKNN",
    "AdaptiveKNNConfig",
    "AdaptiveKNNSelector",
    "TimeDecayKNN",
    "TimeDecayConfig",
    "TimeDecayCalculator",
    "QualityKNN",
    "QualityKNNConfig",
    "QualityScoreCalculator",
    "QualityFilter",
]
