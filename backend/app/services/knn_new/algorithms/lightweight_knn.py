"""
轻量级 KNN 算法实现
===================

针对 CPU 优化的轻量级 KNN 实现：
- 最小化内存占用
- 快速预测模式
- 适合资源受限环境
- 支持增量学习

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import numpy as np
import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from collections import deque

logger = logging.getLogger(__name__)


@dataclass
class LightweightConfig:
    """轻量级 KNN 配置"""
    n_neighbors: int = 10
    max_samples: int = 10000  # 最大训练样本数
    use_sampling: bool = True  # 是否使用采样
    sampling_strategy: str = "recent"  # "recent" 或 "random"
    normalize: bool = True
    incremental: bool = True  # 支持增量更新
    cache_predictions: bool = True
    cache_size: int = 1000


class LightweightKNN:
    """轻量级 KNN 预测器"""

    def __init__(self, config: Optional[LightweightConfig] = None):
        """
        初始化轻量级 KNN

        Args:
            config: 配置参数
        """
        self.config = config or LightweightConfig()
        self._X_train: deque = deque(maxlen=self.config.max_samples)
        self._y_train: deque = deque(maxlen=self.config.max_samples)
        self._means: Optional[np.ndarray] = None
        self._stds: Optional[np.ndarray] = None
        self._n_features: int = 0
        self._is_fitted: bool = False
        self._feature_names: list = []

        # 预测缓存
        self._prediction_cache: Dict[str, float] = {}
        self._cache_hits: int = 0
        self._cache_misses: int = 0

        logger.debug(f"LightweightKNN 初始化：k={self.config.n_neighbors}, max_samples={self.config.max_samples}")

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: Optional[list] = None
    ) -> "LightweightKNN":
        """
        训练模型

        Args:
            X: 训练特征 (n_samples, n_features)
            y: 目标变量 (n_samples,)
            feature_names: 特征名称列表

        Returns:
            self
        """
        try:
            X = np.asarray(X, dtype=np.float32)
            y = np.asarray(y, dtype=np.float32)

            if X.ndim != 2:
                raise ValueError(f"X 必须是 2D 数组")

            n_samples, n_features = X.shape
            self._n_features = n_features
            self._feature_names = feature_names or []

            # 采样（如果样本数超过最大值）
            if self.config.use_sampling and n_samples > self.config.max_samples:
                X, y = self._sample_data(X, y)
                n_samples = len(X)
                logger.debug(f"数据采样：{len(X) + len(y)} -> {n_samples} 样本")

            # 填充队列
            self._X_train.clear()
            self._y_train.clear()

            for i in range(n_samples):
                self._X_train.append(X[i])
                self._y_train.append(y[i])

            # 计算标准化参数
            if self.config.normalize:
                X_array = np.array(self._X_train)
                self._means = np.mean(X_array, axis=0)
                self._stds = np.std(X_array, axis=0) + 1e-10

            self._is_fitted = True
            logger.debug(f"LightweightKNN 拟合完成：样本数={n_samples}")
            return self

        except Exception as e:
            logger.error(f"LightweightKNN 拟合失败：{e}")
            raise

    def partial_fit(
        self,
        X: np.ndarray,
        y: np.ndarray
    ) -> "LightweightKNN":
        """
        增量学习（添加新样本）

        Args:
            X: 新样本特征
            y: 新目标值

        Returns:
            self
        """
        if not self.config.incremental:
            logger.warning("增量学习已禁用")
            return self

        try:
            X = np.asarray(X, dtype=np.float32)
            y = np.asarray(y, dtype=np.float32)

            if X.ndim == 1:
                X = X.reshape(1, -1)

            for i in range(len(X)):
                self._X_train.append(X[i])
                self._y_train.append(y[i])

            # 更新标准化参数
            if self.config.normalize and len(self._X_train) > 0:
                X_array = np.array(self._X_train)
                self._means = np.mean(X_array, axis=0)
                self._stds = np.std(X_array, axis=0) + 1e-10

            return self

        except Exception as e:
            logger.error(f"增量学习失败：{e}")
            raise

    def _sample_data(self, X: np.ndarray, y: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """采样数据"""
        n_samples = len(X)

        if self.config.sampling_strategy == "recent":
            # 保留最近样本
            start_idx = n_samples - self.config.max_samples
            return X[start_idx:], y[start_idx:]

        elif self.config.sampling_strategy == "random":
            # 随机采样
            indices = np.random.choice(n_samples, self.config.max_samples, replace=False)
            indices = np.sort(indices)
            return X[indices], y[indices]

        else:
            # 默认保留最近
            start_idx = n_samples - self.config.max_samples
            return X[start_idx:], y[start_idx:]

    def _normalize(self, X: np.ndarray) -> np.ndarray:
        """标准化"""
        if not self.config.normalize or self._means is None:
            return X
        return (X - self._means) / self._stds

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测（使用优化的距离计算）

        Args:
            X: 测试特征

        Returns:
            预测值
        """
        if not self._is_fitted:
            raise RuntimeError("模型未训练")

        try:
            X = np.asarray(X, dtype=np.float32)
            if X.ndim == 1:
                X = X.reshape(1, -1)

            # 检查预测缓存
            if self.config.cache_predictions:
                cache_results = []
                uncached_indices = []

                for i, x in enumerate(X):
                    cache_key = self._make_cache_key(x)
                    if cache_key in self._prediction_cache:
                        cache_results.append((i, self._prediction_cache[cache_key]))
                        self._cache_hits += 1
                    else:
                        uncached_indices.append(i)

                if len(cache_results) == len(X):
                    # 全部命中缓存
                    return np.array([r[1] for r in sorted(cache_results)])

            else:
                uncached_indices = list(range(len(X)))

            # 预测未缓存的样本
            X_test = self._normalize(X[uncached_indices])
            X_train = self._normalize(np.array(self._X_train))
            y_train = np.array(self._y_train)

            predictions = self._predict_batch(X_test, X_train, y_train)

            # 更新缓存
            if self.config.cache_predictions:
                for idx, pred in zip(uncached_indices, predictions):
                    cache_key = self._make_cache_key(X[idx])
                    if len(self._prediction_cache) >= self.config.cache_size:
                        # 清除一半缓存
                        keys_to_remove = list(self._prediction_cache.keys())[:self.config.cache_size // 2]
                        for key in keys_to_remove:
                            del self._prediction_cache[key]
                    self._prediction_cache[cache_key] = pred
                    self._cache_misses += 1

            # 合并结果
            if cache_results:
                all_predictions = np.zeros(len(X))
                for idx, pred in cache_results:
                    all_predictions[idx] = pred
                for idx, pred in zip(uncached_indices, predictions):
                    all_predictions[idx] = pred
                return all_predictions

            return predictions

        except Exception as e:
            logger.error(f"LightweightKNN 预测失败：{e}")
            raise

    def _predict_batch(
        self,
        X_test: np.ndarray,
        X_train: np.ndarray,
        y_train: np.ndarray
    ) -> np.ndarray:
        """批量预测（向量化实现）"""
        k = self.config.n_neighbors
        n_test = len(X_test)

        # 计算距离矩阵（向量化）
        # 使用欧氏距离：||a - b||^2 = ||a||^2 + ||b||^2 - 2*a.b
        test_sq = np.sum(X_test ** 2, axis=1, keepdims=True)
        train_sq = np.sum(X_train ** 2, axis=1)
        cross = np.dot(X_test, X_train.T)

        distances_sq = test_sq + train_sq - 2 * cross
        distances_sq = np.maximum(distances_sq, 0)  # 防止负值
        distances = np.sqrt(distances_sq)

        # 获取最近邻
        indices = np.argpartition(distances, k, axis=1)[:, :k]

        # 加权平均
        predictions = []
        for i in range(n_test):
            neighbor_indices = indices[i]
            neighbor_distances = distances[i, neighbor_indices]
            neighbor_values = y_train[neighbor_indices]

            # 距离加权
            weights = 1.0 / (neighbor_distances + 1e-10)
            weights = weights / np.sum(weights)

            pred = np.sum(weights * neighbor_values)
            predictions.append(pred)

        return np.array(predictions)

    def _make_cache_key(self, x: np.ndarray) -> str:
        """生成缓存键"""
        # 简化：使用哈希
        return hash(x.tobytes())

    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        total = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / total if total > 0 else 0.0
        return {
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "hit_rate": hit_rate,
            "cache_size": len(self._prediction_cache),
        }

    def clear_cache(self):
        """清空预测缓存"""
        self._prediction_cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        logger.debug("预测缓存已清空")

    def reset(self):
        """重置模型"""
        self._X_train.clear()
        self._y_train.clear()
        self._means = None
        self._stds = None
        self._is_fitted = False
        self._feature_names = []
        self.clear_cache()
        logger.debug("LightweightKNN 已重置")

    def get_config(self) -> Dict[str, Any]:
        """获取配置"""
        return {
            "n_neighbors": self.config.n_neighbors,
            "max_samples": self.config.max_samples,
            "use_sampling": self.config.use_sampling,
            "sampling_strategy": self.config.sampling_strategy,
            "normalize": self.config.normalize,
            "incremental": self.config.incremental,
            "cache_predictions": self.config.cache_predictions,
            "cache_size": self.config.cache_size,
        }

    @property
    def n_samples(self) -> int:
        """获取当前样本数"""
        return len(self._X_train)

    @property
    def is_fitted(self) -> bool:
        """检查是否已训练"""
        return self._is_fitted
