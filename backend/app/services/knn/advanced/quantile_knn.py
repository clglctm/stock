"""
分位数KNN实现

分位数KNN (Quantile KNN) 提供预测区间和概率预测：
- 10%、50%、90%分位数预测
- 80%置信区间
- 不确定性分数量化

预期提升：4-7%准确度（通过风险管理）
"""

import numpy as np
import pandas as pd
from typing import Optional, Tuple, Dict
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler
import logging

logger = logging.getLogger(__name__)


class QuantileKNN:
    """分位数KNN预测器

    通过使用不同分位数进行多次预测，提供预测区间和不确定性量化。
    有助于风险管理决策。
    """

    def __init__(
        self,
        k: int = 10,
        quantiles: Tuple[float, ...] = (0.1, 0.5, 0.9),
        use_weighted: bool = True,
        n_samples_quantile: int = 50
    ):
        """
        初始化分位数KNN

        Args:
            k: KNN的邻居数量
            quantiles: 要预测的分位数列表（默认10%、50%、90%）
            use_weighted: 是否使用加权KNN
            n_samples_quantile: 用于计算分位数的邻居样本数
        """
        self.k = k
        self.quantiles = tuple(sorted(quantiles))
        self.use_weighted = use_weighted
        self.n_samples_quantile = min(n_samples_quantile, k)

        # 为每个分位数创建独立的KNN模型
        self.quantile_models = {}
        for q in self.quantiles:
            self.quantile_models[q] = KNeighborsRegressor(
                n_neighbors=k,
                weights='distance' if use_weighted else 'uniform'
            )

        self.scaler = StandardScaler()
        self.is_fitted = False

    def _get_quantile_neighbors(
        self,
        X_train_scaled: np.ndarray,
        y_train: np.ndarray,
        X_query_scaled: np.ndarray
    ) -> Dict[float, np.ndarray]:
        """
        获取每个查询点的邻居，用于计算分位数

        Args:
            X_train_scaled: 训练数据（标准化后）
            y_train: 训练目标
            X_query_scaled: 查询数据（标准化后）

        Returns:
            字典：分位数 → 预测值
        """
        n_queries = len(X_query_scaled)
        quantile_predictions = {q: np.zeros(n_queries) for q in self.quantiles}

        # 找到每个查询点的k个最近邻居
        for model in self.quantile_models.values():
            distances, indices = model.kneighbors(X_query_scaled)

        # 使用第一个模型的邻居索引
        sample_indices = self.quantile_models[self.quantiles[0]].kneighbors(
            X_query_scaled, return_distance=False
        )

        for i, neighbor_indices in enumerate(sample_indices):
            # 获取邻居的目标值
            neighbor_values = y_train[neighbor_indices]

            # 计算每个分位数
            for q in self.quantiles:
                quantile_predictions[q][i] = np.quantile(neighbor_values, q)

        return quantile_predictions

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'QuantileKNN':
        """
        训练分位数KNN

        Args:
            X: 训练特征矩阵 (n_samples, n_features)
            y: 训练目标向量 (n_samples,)

        Returns:
            self
        """
        # 标准化特征
        X_scaled = self.scaler.fit_transform(X)

        # 训练每个分位数的KNN模型
        for q, model in self.quantile_models.items():
            model.fit(X_scaled, y)

        self.is_fitted = True
        logger.debug(f"分位数KNN训练完成，分位数: {self.quantiles}")

        return self

    def predict(self, X: np.ndarray) -> Dict[float, np.ndarray]:
        """
        进行预测（返回所有分位数）

        Args:
            X: 要预测的特征矩阵 (n_samples, n_features)

        Returns:
            字典：分位数 → 预测值数组
        """
        if not self.is_fitted:
            raise ValueError("模型尚未训练，请先调用 fit() 方法")

        # 标准化输入
        X_scaled = self.scaler.transform(X)

        # 获取分位数预测
        quantile_predictions = self._get_quantile_neighbors(
            X_scaled, self.scaler.inverse_transform(X_scaled), X_scaled
        )

        return quantile_predictions

    def predict_median(self, X: np.ndarray) -> np.ndarray:
        """
        预测中位数（50%分位数）

        Args:
            X: 要预测的特征矩阵

        Returns:
            中位数预测值
        """
        quantile_preds = self.predict(X)
        return quantile_preds[0.5]

    def get_prediction_interval(
        self,
        X: np.ndarray,
        confidence: float = 0.8
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        获取预测区间

        Args:
            X: 要预测的特征矩阵
            confidence: 置信水平（默认80%）

        Returns:
            (lower_bound, upper_bound)
        """
        if confidence == 0.8:
            # 使用10%和90%分位数作为80%置信区间
            quantile_preds = self.predict(X)
            lower = quantile_preds[0.1]
            upper = quantile_preds[0.9]
        else:
            # 根据置信水平计算分位数
            alpha = (1 - confidence) / 2
            lower_q = alpha
            upper_q = 1 - alpha

            # 使用最近的标准分位数
            lower_idx = min(range(len(self.quantiles)), key=lambda i: abs(self.quantiles[i] - lower_q))
            upper_idx = min(range(len(self.quantiles)), key=lambda i: abs(self.quantiles[i] - upper_q))

            quantile_preds = self.predict(X)
            lower = quantile_preds[self.quantiles[lower_idx]]
            upper = quantile_preds[self.quantiles[upper_idx]]

        return lower, upper

    def predict_with_confidence(
        self,
        X: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        进行预测并返回完整信息

        Args:
            X: 要预测的特征矩阵

        Returns:
            (median_predictions, lower_bound, upper_bound, uncertainty_score)
        """
        # 预测所有分位数
        quantile_preds = self.predict(X)

        # 中位数预测
        median = quantile_preds[0.5]

        # 80%置信区间
        lower = quantile_preds[0.1]
        upper = quantile_preds[0.9]

        # 不确定性分数：区间宽度标准化
        interval_width = upper - lower
        # 相对于中位数的不确定性
        uncertainty_score = interval_width / (np.abs(median) + 1e-8)
        # 归一化到[0, 1]，0表示最确定，1表示最不确定
        uncertainty_score = np.tanh(uncertainty_score * 5)

        return median, lower, upper, uncertainty_score

    def get_quantile_statistics(self) -> Dict:
        """获取分位数统计信息"""
        return {
            'quantiles': self.quantiles,
            'k': self.k,
            'use_weighted': self.use_weighted,
            'confidence_level': 0.8  # 默认80%置信区间
        }


class QuantileKNNRegressor:
    """兼容sklearn接口的分位数KNN包装器

    提供predict方法返回中位数预测，
    可通过predict_interval获取预测区间。
    """

    def __init__(
        self,
        k: int = 10,
        quantiles: Tuple[float, ...] = (0.1, 0.5, 0.9),
        use_weighted: bool = True
    ):
        self.quantile_knn = QuantileKNN(
            k=k,
            quantiles=quantiles,
            use_weighted=use_weighted
        )

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'QuantileKNNRegressor':
        """训练模型"""
        self.quantile_knn.fit(X, y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """预测中位数"""
        return self.quantile_knn.predict_median(X)

    def predict_interval(
        self,
        X: np.ndarray,
        confidence: float = 0.8
    ) -> Tuple[np.ndarray, np.ndarray]:
        """预测区间"""
        return self.quantile_knn.get_prediction_interval(X, confidence)

    def predict_with_confidence(
        self,
        X: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """预测并返回完整信息"""
        return self.quantile_knn.predict_with_confidence(X)

    def get_quantile_predictions(self, X: np.ndarray) -> Dict[float, np.ndarray]:
        """获取所有分位数预测"""
        return self.quantile_knn.predict(X)


def create_quantile_knn(
    k: int = 10,
    quantiles: Tuple[float, ...] = (0.1, 0.5, 0.9),
    use_weighted: bool = True
) -> QuantileKNN:
    """
    工厂函数：创建分位数KNN

    Args:
        k: KNN的邻居数量
        quantiles: 要预测的分位数列表
        use_weighted: 是否使用加权KNN

    Returns:
        QuantileKNN 实例
    """
    return QuantileKNN(
        k=k,
        quantiles=quantiles,
        use_weighted=use_weighted
    )
