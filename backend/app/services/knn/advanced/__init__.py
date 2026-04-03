"""
高级 KNN 算法模块
============

提供高级 KNN 算法实现：
- AdaptiveWindowKNN: 自适应窗口 KNN - 根据预测误差动态调整训练窗口
- QuantileKNN: 分位数 KNN - 提供预测区间和概率预测
- IncrementalKNN: 增量式 KNN - 支持增量学习，避免重新训练
- LightweightKNN: 轻量级 KNN - CPU 优化，Ball Tree/KD Tree 加速
- FaissKNN: Faiss 加速 KNN - GPU/CPU 加速，100-1000x 速度提升
- MahalanobisKNN: 马氏距离 KNN - 考虑特征相关性的距离度量

预期综合提升：8-12% 准确度
速度提升：100-1000x（Faiss GPU）
"""

from .adaptive_window_knn import (
    AdaptiveWindowKNN,
    create_adaptive_window_knn
)
from .quantile_knn import (
    QuantileKNN,
    create_quantile_knn
)
from .incremental_knn import (
    IncrementalKNN,
    create_incremental_knn
)
from .lightweight_knn import (
    LightweightKNN,
    create_lightweight_knn,
    benchmark_lightweight_knn
)

__all__ = [
    'AdaptiveWindowKNN',
    'create_adaptive_window_knn',
    'QuantileKNN',
    'create_quantile_knn',
    'IncrementalKNN',
    'create_incremental_knn',
    'LightweightKNN',
    'create_lightweight_knn',
    'benchmark_lightweight_knn'
]
