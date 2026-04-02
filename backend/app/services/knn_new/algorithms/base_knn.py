"""
基础 KNN 算法实现
=================

提供标准 KNN 预测接口，使用 sklearn 实现。
支持回归和分类两种模式。

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import numpy as np
import logging
from typing import Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
from sklearn.neighbors import KNeighborsRegressor, KNeighborsClassifier
from sklearn.preprocessing import RobustScaler

logger = logging.getLogger(__name__)


@dataclass
class KNNConfig:
    """KNN 配置"""
    n_neighbors: int = 15
    weights: str = "distance"
    metric: str = "euclidean"
    algorithm: str = "auto"
    leaf_size: int = 30
    n_jobs: int = -1


class BaseKNN:
    """基础 KNN 预测器"""

    def __init__(self, config: Optional[KNNConfig] = None):
        """
        初始化 KNN 预测器

        Args:
            config: KNN 配置，None 则使用默认配置
        """
        self.config = config or KNNConfig()
        self._scaler = RobustScaler()
        self._model = None
        self._is_classifier = False
        self._X_train: Optional[np.ndarray] = None
        self._y_train: Optional[np.ndarray] = None
        self._feature_names: list = []

        logger.debug(f"BaseKNN 初始化：k={self.config.n_neighbors}, metric={self.config.metric}")

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: Optional[list] = None,
        is_classification: bool = False
    ) -> "BaseKNN":
        """
        训练模型

        Args:
            X: 训练特征 (n_samples, n_features)
            y: 目标变量 (n_samples,)
            feature_names: 特征名称列表
            is_classification: 是否为分类任务

        Returns:
            self
        """
        try:
            # 数据验证
            X = np.asarray(X, dtype=np.float32)
            y = np.asarray(y)

            if X.ndim != 2:
                raise ValueError(f"X 必须是 2D 数组，当前形状：{X.shape}")

            # 标准化
            X_scaled = self._scaler.fit_transform(X)

            # 创建模型
            if is_classification:
                self._model = KNeighborsClassifier(
                    n_neighbors=self.config.n_neighbors,
                    weights=self.config.weights,
                    metric=self.config.metric,
                    algorithm=self.config.algorithm,
                    leaf_size=self.config.leaf_size,
                    n_jobs=self.config.n_jobs,
                )
                self._is_classifier = True
            else:
                self._model = KNeighborsRegressor(
                    n_neighbors=self.config.n_neighbors,
                    weights=self.config.weights,
                    metric=self.config.metric,
                    algorithm=self.config.algorithm,
                    leaf_size=self.config.leaf_size,
                    n_jobs=self.config.n_jobs,
                )
                self._is_classifier = False

            # 拟合
            self._model.fit(X_scaled, y)

            # 保存训练数据
            self._X_train = X_scaled
            self._y_train = y
            self._feature_names = feature_names or []

            logger.debug(f"BaseKNN 拟合完成：样本数={len(X)}, 特征数={X.shape[1]}, 任务={'分类' if is_classification else '回归'}")
            return self

        except Exception as e:
            logger.error(f"BaseKNN 拟合失败：{e}")
            raise

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测

        Args:
            X: 测试特征 (n_samples, n_features)

        Returns:
            预测值
        """
        if self._model is None:
            raise RuntimeError("模型未训练，请先调用 fit()")

        try:
            X = np.asarray(X, dtype=np.float32)

            if X.ndim == 1:
                X = X.reshape(1, -1)

            # 标准化
            X_scaled = self._scaler.transform(X)

            # 预测
            predictions = self._model.predict(X_scaled)

            return predictions

        except Exception as e:
            logger.error(f"BaseKNN 预测失败：{e}")
            raise

    def predict_proba(self, X: np.ndarray) -> Optional[np.ndarray]:
        """
        预测概率（仅分类任务）

        Args:
            X: 测试特征

        Returns:
            概率数组，None 表示回归任务
        """
        if not self._is_classifier:
            return None

        if self._model is None:
            raise RuntimeError("模型未训练")

        try:
            X = np.asarray(X, dtype=np.float32)
            if X.ndim == 1:
                X = X.reshape(1, -1)

            X_scaled = self._scaler.transform(X)
            return self._model.predict_proba(X_scaled)

        except Exception as e:
            logger.error(f"BaseKNN 概率预测失败：{e}")
            return None

    def kneighbors(
        self,
        X: np.ndarray,
        n_neighbors: Optional[int] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        查找最近邻

        Args:
            X: 查询样本
            n_neighbors: 邻居数量，None 则使用配置值

        Returns:
            (distances, indices) 元组
        """
        if self._model is None:
            raise RuntimeError("模型未训练")

        try:
            X = np.asarray(X, dtype=np.float32)
            if X.ndim == 1:
                X = X.reshape(1, -1)

            X_scaled = self._scaler.transform(X)
            k = n_neighbors or self.config.n_neighbors

            distances, indices = self._model.kneighbors(X_scaled, n_neighbors=k)
            return distances, indices

        except Exception as e:
            logger.error(f"BaseKNN 查找邻居失败：{e}")
            raise

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """
        计算模型分数（R²或准确率）

        Args:
            X: 测试特征
            y: 真实目标值

        Returns:
            分数
        """
        if self._model is None:
            raise RuntimeError("模型未训练")

        try:
            X = np.asarray(X, dtype=np.float32)
            if X.ndim == 1:
                X = X.reshape(1, -1)

            X_scaled = self._scaler.transform(X)
            return self._model.score(X_scaled, y)

        except Exception as e:
            logger.error(f"BaseKNN 评分失败：{e}")
            return 0.0

    def get_feature_importance(self) -> Dict[str, float]:
        """
        获取特征重要性（基于方差）

        Returns:
            特征重要性的字典
        """
        if self._X_train is None or not self._feature_names:
            return {}

        try:
            variances = np.var(self._X_train, axis=0)
            total_variance = np.sum(variances)

            if total_variance == 0:
                return {name: 0.0 for name in self._feature_names}

            importance = {
                name: float(var / total_variance)
                for name, var in zip(self._feature_names, variances)
            }

            return importance

        except Exception as e:
            logger.error(f"计算特征重要性失败：{e}")
            return {}

    def reset(self):
        """重置模型状态"""
        self._model = None
        self._X_train = None
        self._y_train = None
        self._feature_names = []
        logger.debug("BaseKNN 已重置")

    @property
    def is_fitted(self) -> bool:
        """检查模型是否已训练"""
        return self._model is not None

    @property
    def n_features(self) -> int:
        """获取特征数量"""
        return len(self._feature_names) if self._feature_names else 0

    def get_config(self) -> Dict[str, Any]:
        """获取配置字典"""
        return {
            "n_neighbors": self.config.n_neighbors,
            "weights": self.config.weights,
            "metric": self.config.metric,
            "algorithm": self.config.algorithm,
            "leaf_size": self.config.leaf_size,
            "n_jobs": self.config.n_jobs,
            "is_classifier": self._is_classifier,
        }
