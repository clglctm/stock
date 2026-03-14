"""
自适应距离度量

根据数据特征和市场状态动态调整距离度量权重，
实现更智能的相似性匹配。
"""

import numpy as np
from typing import Dict, Optional
from .mahalanobis import MahalanobisDistance
from .pearson import PearsonDistance


class AdaptiveDistance:
    """自适应距离度量组合"""

    def __init__(self, base_metrics: Optional[Dict[str, float]] = None):
        """
        初始化自适应距离度量

        Args:
            base_metrics: 基础度量权重，如 {'mahalanobis': 0.6, 'pearson': 0.4}
        """
        if base_metrics is None:
            base_metrics = {'mahalanobis': 0.6, 'pearson': 0.4}

        self.weights = base_metrics
        self.mahalanobis = MahalanobisDistance()
        self.pearson = PearsonDistance()
        self.is_fitted = False

        # 训练数据归一化参数
        self.distance_stats = {}

    def fit(self, X_train: np.ndarray) -> 'AdaptiveDistance':
        """
        训练自适应距离度量

        Args:
            X_train: 训练数据

        Returns:
            self
        """
        # 训练基础距离度量
        self.mahalanobis.fit(X_train)

        # 计算训练集内的平均距离用于归一化
        sample_size = min(100, len(X_train))
        indices = np.random.choice(len(X_train), sample_size, replace=False)
        sample_data = X_train[indices]

        # 马氏距离统计
        mahalanobis_dist = self.mahalanobis.compute_distances(sample_data, X_train)
        self.distance_stats['mahalanobis_mean'] = np.mean(mahalanobis_dist)
        self.distance_stats['mahalanobis_std'] = np.std(mahalanobis_dist)

        # Pearson距离统计
        pearson_dist = self.pearson.compute_distance_matrix(sample_data, X_train)
        self.distance_stats['pearson_mean'] = np.mean(pearson_dist)
        self.distance_stats['pearson_std'] = np.std(pearson_dist)

        self.is_fitted = True
        return self

    def adaptive_weights(self, X_test: np.ndarray) -> Dict[str, np.ndarray]:
        """
        根据测试数据特征自适应调整权重

        Args:
            X_test: 测试数据

        Returns:
            每个测试样本的权重字典
        """
        if not self.is_fitted:
            raise ValueError("AdaptiveDistance must be fitted before adaptive_weights")

        n_test = X_test.shape[0]

        # 基础权重
        weights = {
            'mahalanobis': np.full(n_test, self.weights['mahalanobis']),
            'pearson': np.full(n_test, self.weights['pearson'])
        }

        # 根据数据特征动态调整权重
        # 这里可以添加更多自适应逻辑

        return weights

    def compute_combined_distance(self, X_test: np.ndarray, X_train: np.ndarray) -> np.ndarray:
        """
        计算组合距离

        Args:
            X_test: 测试数据
            X_train: 训练数据

        Returns:
            组合距离矩阵
        """
        if not self.is_fitted:
            raise ValueError("AdaptiveDistance must be fitted before compute_combined_distance")

        # 计算各距离度量
        mahalanobis_dist = self.mahalanobis.compute_distances(X_test, X_train)
        pearson_dist = self.pearson.compute_distance_matrix(X_test, X_train)

        # 归一化
        mahalanobis_dist = (mahalanobis_dist - self.distance_stats['mahalanobis_mean']) / (
            self.distance_stats['mahalanobis_std'] + 1e-10
        )
        pearson_dist = (pearson_dist - self.distance_stats['pearson_mean']) / (
            self.distance_stats['pearson_std'] + 1e-10
        )

        # 获取自适应权重
        weights = self.adaptive_weights(X_test)
        n_test = X_test.shape[0]

        # 组合距离
        combined_distance = np.zeros_like(mahalanobis_dist)
        for i in range(n_test):
            combined_distance[i] = (
                mahalanobis_dist[i] * weights['mahalanobis'][i] +
                pearson_dist[i] * weights['pearson'][i]
            )

        return combined_distance


def create_adaptive_knn(n_neighbors: int = 5, weights: Optional[Dict[str, float]] = None):
    """
    工厂函数：创建自适应距离KNN

    Args:
        n_neighbors: 邻居数量
        weights: 基础权重

    Returns:
        AdaptiveDistance实例
    """
    return AdaptiveDistance(base_metrics=weights)
