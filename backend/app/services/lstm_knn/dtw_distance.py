"""
DTW（动态时间规整）距离计算工具
用于KNN算法中处理时间序列特征的距离计算
"""

from __future__ import annotations

import logging
from typing import Optional

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.utils.validation import check_array

try:
    from dtaidistance import dtw
except ImportError:
    try:
        from tslearn.metrics import dtw_path, dtw as tslearn_dtw
    except ImportError:
        dtw = None
        tslearn_dtw = None
        logger = logging.getLogger(__name__)
        logger.warning("DTW库未安装，DTW功能将不可用。请安装 dtaidistance 或 tslearn")

logger = logging.getLogger(__name__)


def compute_dtw_distance(
    seq1: np.ndarray, seq2: np.ndarray, window: Optional[int] = None
) -> float:
    """
    计算两个序列之间的DTW距离

    Args:
        seq1: 第一个序列，1D或2D数组
        seq2: 第二个序列，1D或2D数组
        window: DTW窗口大小（Sakoe-Chiba band），None表示无限制

    Returns:
        DTW距离值
    """
    if dtw is not None:
        # 使用dtaidistance库
        try:
            if seq1.ndim == 1 and seq2.ndim == 1:
                distance = dtw.distance(seq1, seq2, window=window)
            else:
                # 对于多维序列，计算平均DTW距离
                if seq1.ndim == 1:
                    seq1 = seq1.reshape(-1, 1)
                if seq2.ndim == 1:
                    seq2 = seq2.reshape(-1, 1)
                distances = []
                for i in range(seq1.shape[1]):
                    dist = dtw.distance(seq1[:, i], seq2[:, i], window=window)
                    distances.append(dist)
                distance = np.mean(distances)
            return float(distance)
        except Exception as e:
            logger.warning(f"DTW计算失败，回退到欧式距离: {e}")
            return float(np.linalg.norm(seq1.flatten() - seq2.flatten()))
    elif tslearn_dtw is not None:
        # 使用tslearn库
        try:
            if seq1.ndim == 1:
                seq1 = seq1.reshape(-1, 1)
            if seq2.ndim == 1:
                seq2 = seq2.reshape(-1, 1)
            distance = tslearn_dtw(seq1, seq2)
            return float(distance)
        except Exception as e:
            logger.warning(f"DTW计算失败，回退到欧式距离: {e}")
            return float(np.linalg.norm(seq1.flatten() - seq2.flatten()))
    else:
        # 回退到欧式距离
        logger.warning("DTW库未安装，使用欧式距离代替")
        return float(np.linalg.norm(seq1.flatten() - seq2.flatten()))


class DTWKNeighborsRegressor(BaseEstimator, RegressorMixin):
    """使用DTW距离的KNN回归器"""

    def __init__(self, n_neighbors: int = 7, dtw_window: Optional[int] = None):
        self.n_neighbors = n_neighbors
        self.dtw_window = dtw_window

    def fit(self, X: np.ndarray, y: np.ndarray) -> DTWKNeighborsRegressor:
        """
        训练DTW KNN模型

        Args:
            X: 训练特征 [n_samples, n_features] 或 [n_samples, n_timesteps, n_features]
            y: 训练目标 [n_samples]
        """
        X = check_array(X, allow_nd=True)
        self.X_train_ = X
        self.y_train_ = y
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测

        Args:
            X: 测试数据 [n_samples, n_features] 或 [n_samples, n_timesteps, n_features]

        Returns:
            预测值 [n_samples]
        """
        X = check_array(X, allow_nd=True)
        predictions = np.zeros(len(X))

        for i, x in enumerate(X):
            distances = []
            for j, x_train in enumerate(self.X_train_):
                dist = compute_dtw_distance(x, x_train, window=self.dtw_window)
                distances.append(dist)

            distances = np.array(distances)
            indices = np.argsort(distances)[: self.n_neighbors]

            # 距离加权
            neighbor_distances = distances[indices]
            neighbor_values = self.y_train_[indices]

            # 避免除零
            weights = 1.0 / (neighbor_distances + 1e-10)
            weights = weights / np.sum(weights)

            predictions[i] = np.sum(neighbor_values * weights)

        return predictions

    def kneighbors(
        self, X: np.ndarray, n_neighbors: Optional[int] = None
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        查找最近邻

        Args:
            X: 查询数据
            n_neighbors: 邻居数量

        Returns:
            (distances, indices)
        """
        if n_neighbors is None:
            n_neighbors = self.n_neighbors

        X = check_array(X, allow_nd=True)
        distances_list = []
        indices_list = []

        for x in X:
            distances = []
            for j, x_train in enumerate(self.X_train_):
                dist = compute_dtw_distance(x, x_train, window=self.dtw_window)
                distances.append(dist)

            distances = np.array(distances)
            indices = np.argsort(distances)[:n_neighbors]
            distances_sorted = distances[indices]

            distances_list.append(distances_sorted)
            indices_list.append(indices)

        return np.array(distances_list), np.array(indices_list)

