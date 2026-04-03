"""
自适应窗口KNN实现

自适应窗口KNN (Adaptive Window KNN) 根据预测误差动态调整训练窗口：
- 高误差→增大窗口（更多历史数据，降低过拟合）
- 低误差→减小窗口（关注近期，捕捉最新趋势）

预期提升：3-5%准确度
"""

import numpy as np
import pandas as pd
from typing import Optional, Tuple, List
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler
import logging

logger = logging.getLogger(__name__)


class AdaptiveWindowKNN:
    """自适应窗口KNN预测器

    根据历史预测误差动态调整训练窗口大小，
    以在稳定和响应之间取得最佳平衡。
    """

    def __init__(
        self,
        k: int = 10,
        min_window_size: int = 100,
        max_window_size: int = 800,
        initial_window_size: int = 200,
        error_threshold_low: float = 0.02,
        error_threshold_high: float = 0.05,
        window_adjust_factor: float = 0.2,
        use_weighted: bool = True
    ):
        """
        初始化自适应窗口KNN

        Args:
            k: KNN的邻居数量
            min_window_size: 最小训练窗口大小
            max_window_size: 最大训练窗口大小
            initial_window_size: 初始训练窗口大小
            error_threshold_low: 低误差阈值（<2%）
            error_threshold_high: 高误差阈值（>5%）
            window_adjust_factor: 窗口调整因子（0.2表示每次调整20%）
            use_weighted: 是否使用加权KNN（距离权重）
        """
        self.k = k
        self.min_window_size = min_window_size
        self.max_window_size = max_window_size
        self.current_window_size = min(max_window_size, max(min_window_size, initial_window_size))
        self.error_threshold_low = error_threshold_low
        self.error_threshold_high = error_threshold_high
        self.window_adjust_factor = window_adjust_factor
        self.use_weighted = use_weighted

        # 预测误差历史（用于分析误差趋势）
        self.error_history: List[float] = []
        self.max_history_size = 100

        # 基础KNN模型
        self.model = KNeighborsRegressor(
            n_neighbors=k,
            weights='distance' if use_weighted else 'uniform'
        )
        self.scaler = StandardScaler()
        self.is_fitted = False

    def _calculate_mape(self, y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """计算平均绝对百分比误差（MAPE）"""
        mask = y_true != 0
        y_true_masked = y_true[mask]
        y_pred_masked = y_pred[mask]

        if len(y_true_masked) == 0:
            return 0.5  # 返回中等误差值

        errors = np.abs((y_true_masked - y_pred_masked) / y_true_masked)
        return float(np.mean(errors))

    def _adjust_window_size(self, recent_error: float):
        """
        根据预测误差调整窗口大小

        Args:
            recent_error: 最近的预测误差（MAPE）
        """
        old_size = self.current_window_size

        if recent_error < self.error_threshold_low:
            # 低误差：减小窗口，关注近期数据
            self.current_window_size = max(
                self.min_window_size,
                int(self.current_window_size * (1 - self.window_adjust_factor))
            )
            logger.debug(f"低误差({recent_error:.3%})，窗口缩小: {old_size} → {self.current_window_size}")

        elif recent_error > self.error_threshold_high:
            # 高误差：增大窗口，使用更多历史数据
            self.current_window_size = min(
                self.max_window_size,
                int(self.current_window_size * (1 + self.window_adjust_factor))
            )
            logger.debug(f"高误差({recent_error:.3%})，窗口扩大: {old_size} → {self.current_window_size}")

        # 中等误差：保持当前窗口大小

    def _record_error(self, error: float):
        """记录预测误差并维护历史"""
        self.error_history.append(error)
        if len(self.error_history) > self.max_history_size:
            self.error_history.pop(0)

    def get_window_statistics(self) -> dict:
        """获取窗口统计信息"""
        return {
            'current_window_size': self.current_window_size,
            'min_window_size': self.min_window_size,
            'max_window_size': self.max_window_size,
            'error_history_size': len(self.error_history),
            'avg_recent_error': np.mean(self.error_history[-20:]) if self.error_history else 0.0,
            'error_trend': (
                self.error_history[-1] - self.error_history[0]
                if len(self.error_history) > 1 else 0.0
            )
        }

    def fit(self, X: np.ndarray, y: np.ndarray, X_recent: Optional[np.ndarray] = None) -> 'AdaptiveWindowKNN':
        """
        训练自适应窗口KNN

        Args:
            X: 训练特征矩阵 (n_samples, n_features)
            y: 训练目标向量 (n_samples,)
            X_recent: 最近样本的特征（用于验证窗口调整）

        Returns:
            self
        """
        # 使用当前窗口大小
        window_size = min(self.current_window_size, len(X))

        # 使用最近的窗口数据训练
        X_window = X[-window_size:]
        y_window = y[-window_size:]

        # 标准化特征
        X_scaled = self.scaler.fit_transform(X_window)

        # 训练KNN模型
        self.model.fit(X_scaled, y_window)
        self.is_fitted = True

        logger.debug(f"使用窗口大小 {window_size} 训练KNN（数据点: {len(X_scaled)}）")

        return self

    def predict(
        self,
        X: np.ndarray,
        X_recent: Optional[np.ndarray] = None,
        y_recent: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        进行预测

        Args:
            X: 要预测的特征矩阵 (n_samples, n_features)
            X_recent: 最近样本的特征（用于误差计算和窗口调整）
            y_recent: 最近样本的目标值（用于误差计算）

        Returns:
            预测值 (n_samples,)
        """
        if not self.is_fitted:
            raise ValueError("模型尚未训练，请先调用 fit() 方法")

        # 标准化输入
        X_scaled = self.scaler.transform(X)

        # 基础预测
        predictions = self.model.predict(X_scaled)

        # 如果提供了最近的样本，计算误差并调整窗口
        if X_recent is not None and y_recent is not None:
            # 使用最近的窗口数据进行验证预测
            window_size = min(self.current_window_size, len(X_recent))
            X_val_window = X_recent[-window_size:]
            y_val_window = y_recent[-window_size:]

            if len(X_val_window) > 0 and len(y_val_window) > 0:
                # 预测最近的样本以计算误差
                X_val_scaled = self.scaler.transform(X_val_window)
                val_predictions = self.model.predict(X_val_scaled)

                # 计算MAPE
                mape = self._calculate_mape(y_val_window, val_predictions)
                self._record_error(mape)

                # 根据误差调整窗口大小
                self._adjust_window_size(mape)

        return predictions

    def predict_with_confidence(
        self,
        X: np.ndarray,
        X_recent: Optional[np.ndarray] = None,
        y_recent: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        进行预测并返回置信度

        Args:
            X: 要预测的特征矩阵
            X_recent: 最近样本的特征
            y_recent: 最近样本的目标值

        Returns:
            (predictions, confidence_scores)
        """
        predictions = self.predict(X, X_recent, y_recent)

        # 计算置信度基于KNN邻居的距离
        if hasattr(self.model, 'kneighbors'):
            X_scaled = self.scaler.transform(X)
            distances, _ = self.model.kneighbors(X_scaled)

            # 距离越小，置信度越高
            avg_distances = np.mean(distances, axis=1)
            # 归一化到[0, 1]
            max_dist = np.max(avg_distances) if np.max(avg_distances) > 0 else 1.0
            confidence = 1 - (avg_distances / (max_dist + 1e-8))
        else:
            # 如果无法获取邻居信息，基于误差历史估计置信度
            avg_error = np.mean(self.error_history[-10:]) if self.error_history else 0.05
            confidence = np.exp(-avg_error * 10)  # 误差越小，置信度越高
            confidence = np.full(len(predictions), confidence)

        return predictions, confidence


def create_adaptive_window_knn(
    k: int = 10,
    min_window_size: int = 100,
    max_window_size: int = 800,
    initial_window_size: int = 200,
    error_threshold_low: float = 0.02,
    error_threshold_high: float = 0.05,
    use_weighted: bool = True
) -> AdaptiveWindowKNN:
    """
    工厂函数：创建自适应窗口KNN

    Args:
        k: KNN的邻居数量
        min_window_size: 最小训练窗口大小
        max_window_size: 最大训练窗口大小
        initial_window_size: 初始训练窗口大小
        error_threshold_low: 低误差阈值
        error_threshold_high: 高误差阈值
        use_weighted: 是否使用加权KNN

    Returns:
        AdaptiveWindowKNN 实例
    """
    return AdaptiveWindowKNN(
        k=k,
        min_window_size=min_window_size,
        max_window_size=max_window_size,
        initial_window_size=initial_window_size,
        error_threshold_low=error_threshold_low,
        error_threshold_high=error_threshold_high,
        use_weighted=use_weighted
    )
