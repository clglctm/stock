"""
马氏距离 KNN 算法实现
=====================

使用马氏距离（Mahalanobis Distance）进行最近邻搜索：
- 考虑特征间的相关性
- 对异常值更鲁棒
- 适合金融时间序列数据

马氏距离公式：D_M(x, y) = sqrt((x - y)^T * S^(-1) * (x - y))
其中 S 是协方差矩阵

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import numpy as np
import logging
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import DistanceMetric
from sklearn.preprocessing import RobustScaler
from sklearn.covariance import EmpiricalCovariance, LedoitWolf

logger = logging.getLogger(__name__)


@dataclass
class MahalanobisConfig:
    """马氏距离 KNN 配置"""
    n_neighbors: int = 15
    weights: str = "distance"
    covariance_estimator: str = "empirical"  # "empirical" 或 "ledoit_wolf"
    n_jobs: int = -1
    regularization: float = 1e-6  # 协方差矩阵正则化


class MahalanobisKNN:
    """马氏距离 KNN 预测器"""

    def __init__(self, config: Optional[MahalanobisConfig] = None):
        """
        初始化马氏距离 KNN

        Args:
            config: 配置参数
        """
        self.config = config or MahalanobisConfig()
        self._scaler = RobustScaler()
        self._covariance: Optional[np.ndarray] = None
        self._covariance_inv: Optional[np.ndarray] = None
        self._model: Optional[KNeighborsRegressor] = None
        self._X_train: Optional[np.ndarray] = None
        self._y_train: Optional[np.ndarray] = None
        self._feature_names: list = []
        self._is_fitted: bool = False

        logger.debug(f"MahalanobisKNN 初始化：k={self.config.n_neighbors}")

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: Optional[list] = None
    ) -> "MahalanobisKNN":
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
            self._feature_names = feature_names or []

            # 标准化
            X_scaled = self._scaler.fit_transform(X)

            # 计算协方差矩阵及其逆
            self._compute_covariance(X_scaled)

            # 创建自定义距离度量
            if self._covariance_inv is not None:
                # 使用 sklearn 的 DistanceMetric
                mahal_metric = DistanceMetric.get_metric(
                    "mahalanobis",
                    V=self._covariance_inv
                )

                self._model = KNeighborsRegressor(
                    n_neighbors=self.config.n_neighbors,
                    weights=self.config.weights,
                    metric=mahal_metric,
                    n_jobs=self.config.n_jobs,
                )
            else:
                # 降级到欧氏距离
                logger.warning("协方差矩阵不可逆，降级到欧氏距离")
                self._model = KNeighborsRegressor(
                    n_neighbors=self.config.n_neighbors,
                    weights=self.config.weights,
                    metric="euclidean",
                    n_jobs=self.config.n_jobs,
                )

            # 拟合
            self._model.fit(X_scaled, y)

            # 保存训练数据
            self._X_train = X_scaled
            self._y_train = y
            self._is_fitted = True

            logger.debug(f"MahalanobisKNN 拟合完成：样本数={n_samples}, 特征数={n_features}")
            return self

        except Exception as e:
            logger.error(f"MahalanobisKNN 拟合失败：{e}")
            raise

    def _compute_covariance(self, X: np.ndarray):
        """计算协方差矩阵及其逆"""
        try:
            n_samples, n_features = X.shape

            if n_samples < n_features:
                logger.warning(f"样本数 ({n_samples}) 小于特征数 ({n_features})，使用 Ledoit-Wolf 估计")
                estimator = LedoitWolf()
            elif self.config.covariance_estimator == "ledoit_wolf":
                estimator = LedoitWolf()
            else:
                estimator = EmpiricalCovariance()

            estimator.fit(X)
            self._covariance = estimator.covariance_

            # 添加正则化并求逆
            cov_reg = self._covariance + self.config.regularization * np.eye(n_features)

            try:
                self._covariance_inv = np.linalg.inv(cov_reg)
                logger.debug(f"协方差矩阵计算完成，条件数={np.linalg.cond(cov_reg):.2e}")
            except np.linalg.LinAlgError:
                logger.warning("协方差矩阵奇异，使用伪逆")
                self._covariance_inv = np.linalg.pinv(cov_reg)

        except Exception as e:
            logger.error(f"计算协方差矩阵失败：{e}")
            self._covariance_inv = None

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测

        Args:
            X: 测试特征 (n_samples, n_features)

        Returns:
            预测值
        """
        if not self._is_fitted or self._model is None:
            raise RuntimeError("模型未训练")

        try:
            X = np.asarray(X, dtype=np.float32)
            if X.ndim == 1:
                X = X.reshape(1, -1)

            # 标准化
            X_scaled = self._scaler.transform(X)

            predictions = self._model.predict(X_scaled)
            return predictions

        except Exception as e:
            logger.error(f"MahalanobisKNN 预测失败：{e}")
            raise

    def predict_with_uncertainty(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        预测并返回不确定性估计

        Args:
            X: 测试特征

        Returns:
            (predictions, uncertainties) 元组
        """
        if not self._is_fitted:
            raise RuntimeError("模型未训练")

        try:
            X = np.asarray(X, dtype=np.float32)
            if X.ndim == 1:
                X = X.reshape(1, -1)

            X_scaled = self._scaler.transform(X)

            # 获取邻居
            distances, indices = self._model.kneighbors(X_scaled, n_neighbors=self.config.n_neighbors)

            # 预测
            predictions = []
            uncertainties = []

            for i in range(len(X)):
                neighbor_values = self._y_train[indices[i]]
                weights = 1.0 / (distances[i] + 1e-10)
                weights = weights / np.sum(weights)

                # 加权预测
                pred = np.sum(neighbor_values * weights)
                predictions.append(pred)

                # 不确定性：加权标准差
                variance = np.sum(weights * (neighbor_values - pred) ** 2)
                uncertainties.append(np.sqrt(variance))

            return np.array(predictions), np.array(uncertainties)

        except Exception as e:
            logger.error(f"预测失败：{e}")
            raise

    def get_mahalanobis_distances(
        self,
        X: np.ndarray,
        reference: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        计算马氏距离

        Args:
            X: 查询样本
            reference: 参考点，None 则使用训练数据均值

        Returns:
            马氏距离数组
        """
        if self._covariance_inv is None:
            raise RuntimeError("协方差矩阵未计算")

        try:
            X = np.asarray(X, dtype=np.float32)
            if X.ndim == 1:
                X = X.reshape(1, -1)

            X_scaled = self._scaler.transform(X)

            if reference is None:
                reference = np.mean(self._X_train, axis=0)

            # 马氏距离计算
            diff = X_scaled - reference
            left = np.dot(diff, self._covariance_inv)
            mahal_sq = np.sum(left * diff, axis=1)

            return np.sqrt(np.maximum(mahal_sq, 0))

        except Exception as e:
            logger.error(f"计算马氏距离失败：{e}")
            raise

    def reset(self):
        """重置模型"""
        self._model = None
        self._covariance = None
        self._covariance_inv = None
        self._X_train = None
        self._y_train = None
        self._feature_names = []
        self._is_fitted = False
        logger.debug("MahalanobisKNN 已重置")

    def get_config(self) -> Dict[str, Any]:
        """获取配置"""
        return {
            "n_neighbors": self.config.n_neighbors,
            "weights": self.config.weights,
            "covariance_estimator": self.config.covariance_estimator,
            "n_jobs": self.config.n_jobs,
            "regularization": self.config.regularization,
        }

    @property
    def is_fitted(self) -> bool:
        """检查是否已训练"""
        return self._is_fitted

    @property
    def condition_number(self) -> float:
        """获取协方差矩阵条件数"""
        if self._covariance is None:
            return float("inf")
        return float(np.linalg.cond(self._covariance))
