"""
KNN 算法模块
============

提供多种 KNN 算法实现：
- BaseKNN: 基础 sklearn 实现
- FaissKNN: Faiss 加速实现
- MahalanobisKNN: 马氏距离实现
- LightweightKNN: 轻量级实现

作者：KNN 重构团队
版本：v3.0.0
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

__all__ = [
    "BaseKNN",
    "KNNConfig",
    "FaissKNN",
    "FaissConfig",
    "MahalanobisKNN",
    "MahalanobisConfig",
    "LightweightKNN",
    "LightweightConfig",
]
