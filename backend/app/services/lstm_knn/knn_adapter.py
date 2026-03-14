"""
KNN适配器：负责将LSTM特征接入KNN模型
支持DTW距离、自适应K值和时间衰减权重
"""

from __future__ import annotations

import logging
from typing import Dict, Optional, Tuple, Union

import joblib
import numpy as np
from sklearn.neighbors import KNeighborsRegressor

from app.services.lstm_knn.dtw_distance import DTWKNeighborsRegressor, compute_dtw_distance

logger = logging.getLogger(__name__)


class KNNAdapter:
    """封装KNN训练与预测，支持DTW距离、自适应K值和时间衰减权重"""

    def __init__(self, params: Optional[Dict] = None):
        self.params = params or {}
        self.use_dtw = self.params.get("use_dtw", False)
        self.adaptive_k = self.params.get("adaptive_k", False)
        self.time_decay = self.params.get("time_decay", False)
        self.sample_indices_ = None  # 用于时间衰减权重

    def _select_adaptive_k(
        self, features: np.ndarray, min_k: int = 3, max_k: int = 20
    ) -> int:
        """
        根据特征空间密度自适应选择K值
        使用简单的启发式方法：基于最近邻距离的分布
        """
        if len(features) < max_k:
            return max(min_k, len(features) // 2)

        # 计算每个样本到其最近5个邻居的平均距离
        from sklearn.neighbors import NearestNeighbors

        nn = NearestNeighbors(n_neighbors=min(5, len(features)))
        nn.fit(features)
        distances, _ = nn.kneighbors(features)

        avg_distances = np.mean(distances[:, 1:], axis=1)  # 排除自身
        median_avg_dist = np.median(avg_distances)

        # 根据距离分布选择K值
        # 如果距离较大，说明数据稀疏，使用较小的K值
        # 如果距离较小，说明数据密集，可以使用较大的K值
        if median_avg_dist > np.percentile(avg_distances, 75):
            k = min_k + 2
        elif median_avg_dist < np.percentile(avg_distances, 25):
            k = max_k - 2
        else:
            k = (min_k + max_k) // 2

        return max(min_k, min(max_k, k))

    def _apply_time_decay_weights(
        self,
        distances: np.ndarray,
        indices: np.ndarray,
        sample_indices: np.ndarray,
        decay_factor: float = 0.95,
    ) -> np.ndarray:
        """
        应用时间衰减权重
        假设样本索引越大，时间越新
        """
        if self.sample_indices_ is None:
            # 如果没有提供样本索引，假设索引就是时间顺序
            time_weights = np.ones(len(distances))
        else:
            # 计算每个邻居的时间权重（越新权重越大）
            neighbor_indices = self.sample_indices_[indices]
            max_index = np.max(self.sample_indices_)
            # 归一化索引到[0, 1]，然后应用指数衰减
            normalized_indices = neighbor_indices / (max_index + 1e-10)
            time_weights = decay_factor ** (1 - normalized_indices)

        # 结合距离权重和时间权重
        distance_weights = 1.0 / (distances + 1e-10)
        combined_weights = distance_weights * time_weights
        return combined_weights / np.sum(combined_weights)

    def train(
        self,
        features: np.ndarray,
        targets: np.ndarray,
        weights: Optional[str] = None,
        sample_indices: Optional[np.ndarray] = None,
    ) -> Tuple[Union[KNeighborsRegressor, DTWKNeighborsRegressor], Dict[str, float]]:
        """
        训练KNN并返回模型与简单指标

        Args:
            features: 特征数组
            targets: 目标数组
            weights: 权重类型（向后兼容）
            sample_indices: 样本索引，用于时间衰减权重
        """
        # 保存样本索引用于时间衰减
        if sample_indices is not None:
            self.sample_indices_ = sample_indices
        elif self.time_decay:
            # 如果没有提供，假设索引就是时间顺序
            self.sample_indices_ = np.arange(len(features))

        # 自适应K值选择
        if self.adaptive_k:
            n_neighbors = self._select_adaptive_k(features)
            logger.debug(f"自适应K值选择: {n_neighbors}")
        else:
            n_neighbors = self.params.get("n_neighbors", 7)

        # 选择模型类型
        if self.use_dtw:
            dtw_window = self.params.get("dtw_window")
            model = DTWKNeighborsRegressor(
                n_neighbors=n_neighbors, dtw_window=dtw_window
            )
            logger.debug("使用DTW距离的KNN模型")
        else:
            metric = self.params.get("metric", "minkowski")
            weights_param = weights or self.params.get("weights", "distance")
            model = KNeighborsRegressor(
                n_neighbors=n_neighbors, metric=metric, weights=weights_param
            )
            logger.debug(f"使用标准KNN模型，metric={metric}")

        model.fit(features, targets)

        # 如果使用时间衰减权重，需要自定义预测逻辑
        if self.time_decay and hasattr(model, "kneighbors"):
            predictions = self._predict_with_time_decay(model, features, targets)
        else:
            predictions = model.predict(features)

        target_array = targets
        if target_array.ndim == 1:
            target_array = target_array.reshape(-1, 1)
        if predictions.ndim == 1:
            predictions = predictions.reshape(-1, 1)

        errors = predictions - target_array
        rmse = float(np.sqrt(np.mean(errors**2)))
        mae = float(np.mean(np.abs(errors)))

        if np.allclose(target_array, 0):
            direction_acc = None
        else:
            direction_acc = float(
                np.mean(np.sign(predictions) == np.sign(target_array))
            )

        metrics = {"rmse": rmse, "mae": mae, "direction_accuracy": direction_acc}
        if direction_acc is None:
            logger.debug(
                "KNN训练完成: rmse=%.6f mae=%.6f direction=NA",
                rmse,
                mae,
            )
        else:
            logger.debug(
                "KNN训练完成: rmse=%.6f mae=%.6f direction=%.4f",
                rmse,
                mae,
                direction_acc,
            )
        return model, metrics

    def _predict_with_time_decay(
        self,
        model: Union[KNeighborsRegressor, DTWKNeighborsRegressor],
        X: np.ndarray,
        y_train: np.ndarray,
    ) -> np.ndarray:
        """使用时间衰减权重进行预测"""
        # 检查y_train的维度，确定输出形状
        if y_train.ndim == 1:
            output_shape = (len(X),)
        else:
            output_shape = (len(X), y_train.shape[1])
        
        predictions = np.zeros(output_shape)

        for i, x in enumerate(X):
            distances, indices = model.kneighbors(x.reshape(1, -1))
            distances = distances[0]
            indices = indices[0]

            neighbor_values = y_train[indices]

            if self.time_decay and self.sample_indices_ is not None:
                weights = self._apply_time_decay_weights(
                    distances, indices, self.sample_indices_
                )
            else:
                # 标准距离加权
                weights = 1.0 / (distances + 1e-10)
                weights = weights / np.sum(weights)

            # 处理多维targets的情况（多个horizon）
            if neighbor_values.ndim == 1:
                # 一维情况：直接加权求和
                predictions[i] = np.sum(neighbor_values * weights)
            else:
                # 多维情况：对每个horizon分别计算加权和
                # neighbor_values形状: (k_neighbors, n_horizons)
                # weights形状: (k_neighbors,)
                # 需要将weights扩展为(k_neighbors, 1)以支持广播
                weights_expanded = weights[:, np.newaxis]
                predictions[i] = np.sum(neighbor_values * weights_expanded, axis=0)

        return predictions

    @staticmethod
    def save(model: KNeighborsRegressor, path: str) -> None:
        joblib.dump(model, path)

    @staticmethod
    def load(path: str) -> KNeighborsRegressor:
        return joblib.load(path)

