"""
加权距离计算模块
=================

实现特征加权的距离度量，为不同特征赋予不同重要性：
- 加权欧氏距离：基于特征重要性的加权
- 马氏距离：考虑特征相关性的距离
- 自适应权重：从历史预测学习最优权重
- 加权KNN回归器：支持特征权重的KNN模型

应用场景：
- 突出重要技术指标（如RSI、MACD）
- 降低噪声特征的影响
- 根据历史表现动态调整权重

作者: KNN增强团队
版本: v1.0
创建时间: 2025-10-12
"""

import numpy as np
import logging
from typing import Dict, List, Any, Optional, Callable, Tuple
from sklearn.neighbors import KNeighborsRegressor
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.utils.validation import check_X_y, check_array
from sklearn.covariance import EmpiricalCovariance

logger = logging.getLogger(__name__)


class WeightedDistanceCalculator:
    """加权距离计算器"""
    
    def __init__(
        self,
        feature_weights: Optional[np.ndarray] = None,
        distance_type: str = 'euclidean'
    ):
        """
        初始化加权距离计算器
        
        Args:
            feature_weights: 特征权重数组，None表示均匀权重
            distance_type: 距离类型 'euclidean', 'manhattan', 'mahalanobis'
        """
        self.feature_weights = feature_weights
        self.distance_type = distance_type
        self.inv_cov_matrix_ = None  # 用于马氏距离
        
        logger.info(f"加权距离计算器初始化: type={distance_type}")
    
    def fit(self, X: np.ndarray):
        """
        拟合计算器（主要用于马氏距离的协方差矩阵）
        
        Args:
            X: 训练数据 (n_samples, n_features)
        """
        if self.distance_type == 'mahalanobis':
            try:
                # 计算协方差矩阵的逆
                cov = EmpiricalCovariance().fit(X)
                self.inv_cov_matrix_ = np.linalg.inv(cov.covariance_)
                logger.debug("马氏距离协方差矩阵计算完成")
            except Exception as e:
                logger.warning(f"计算协方差矩阵失败，使用欧氏距离: {e}")
                self.distance_type = 'euclidean'
    
    def set_weights_from_importance(
        self,
        feature_importance: Dict[str, float],
        feature_names: List[str]
    ):
        """
        从特征重要性字典设置权重
        
        Args:
            feature_importance: 特征重要性字典 {feature_name: importance}
            feature_names: 特征名称列表（按顺序）
        """
        try:
            weights = np.array([
                feature_importance.get(name, 1.0)
                for name in feature_names
            ])
            
            # 归一化权重（L2范数）
            weights = weights / np.linalg.norm(weights)
            
            self.feature_weights = weights
            logger.info(f"特征权重已设置，平均权重={np.mean(weights):.4f}")
            
        except Exception as e:
            logger.error(f"设置特征权重失败: {e}")
            raise
    
    def set_uniform_weights(self, n_features: int):
        """设置均匀权重"""
        self.feature_weights = np.ones(n_features) / np.sqrt(n_features)
        logger.debug("设置均匀权重")
    
    def calculate_distance(
        self,
        x1: np.ndarray,
        x2: np.ndarray
    ) -> float:
        """
        计算两个样本之间的加权距离
        
        Args:
            x1: 第一个样本 (n_features,)
            x2: 第二个样本 (n_features,)
            
        Returns:
            加权距离
        """
        try:
            if self.distance_type == 'euclidean':
                return self._weighted_euclidean(x1, x2)
            elif self.distance_type == 'manhattan':
                return self._weighted_manhattan(x1, x2)
            elif self.distance_type == 'mahalanobis':
                return self._mahalanobis_distance(x1, x2)
            else:
                raise ValueError(f"未知的距离类型: {self.distance_type}")
                
        except Exception as e:
            logger.error(f"计算加权距离失败: {e}")
            # 降级到标准欧氏距离
            return np.linalg.norm(x1 - x2)
    
    def _weighted_euclidean(self, x1: np.ndarray, x2: np.ndarray) -> float:
        """加权欧氏距离"""
        diff = x1 - x2
        
        if self.feature_weights is not None:
            # 加权平方差
            weighted_diff = self.feature_weights * diff
            distance = np.sqrt(np.sum(weighted_diff ** 2))
        else:
            distance = np.linalg.norm(diff)
        
        return float(distance)
    
    def _weighted_manhattan(self, x1: np.ndarray, x2: np.ndarray) -> float:
        """加权曼哈顿距离"""
        diff = np.abs(x1 - x2)
        
        if self.feature_weights is not None:
            distance = np.sum(self.feature_weights * diff)
        else:
            distance = np.sum(diff)
        
        return float(distance)
    
    def _mahalanobis_distance(self, x1: np.ndarray, x2: np.ndarray) -> float:
        """马氏距离（考虑特征相关性）"""
        if self.inv_cov_matrix_ is None:
            logger.warning("协方差矩阵未初始化，使用欧氏距离")
            return self._weighted_euclidean(x1, x2)
        
        diff = x1 - x2
        distance = np.sqrt(diff.T @ self.inv_cov_matrix_ @ diff)
        
        return float(distance)
    
    def get_metric_function(self) -> Callable:
        """
        获取距离度量函数（用于sklearn）
        
        Returns:
            距离函数
        """
        return lambda x1, x2: self.calculate_distance(x1, x2)


class WeightedKNeighborsRegressor(BaseEstimator, RegressorMixin):
    """支持特征加权的KNN回归器"""
    
    def __init__(
        self,
        n_neighbors: int = 5,
        feature_weights: Optional[np.ndarray] = None,
        distance_type: str = 'euclidean',
        weights: str = 'distance'
    ):
        """
        初始化加权KNN回归器
        
        Args:
            n_neighbors: 邻居数量
            feature_weights: 特征权重数组
            distance_type: 距离类型
            weights: KNN权重方式 'uniform' 或 'distance'
        """
        self.n_neighbors = n_neighbors
        self.feature_weights = feature_weights
        self.distance_type = distance_type
        self.weights = weights
        
        self.weighted_calculator = WeightedDistanceCalculator(
            feature_weights=feature_weights,
            distance_type=distance_type
        )
        
        self.model_ = None
        self.X_train_ = None
        self.y_train_ = None
        
        logger.info(f"加权KNN回归器初始化: k={n_neighbors}, distance={distance_type}")
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> 'WeightedKNeighborsRegressor':
        """
        拟合模型
        
        Args:
            X: 训练数据 (n_samples, n_features)
            y: 目标变量 (n_samples,)
            
        Returns:
            self
        """
        try:
            X, y = check_X_y(X, y)
            
            self.X_train_ = X
            self.y_train_ = y
            
            # 拟合距离计算器（用于马氏距离）
            self.weighted_calculator.fit(X)
            
            # 如果没有权重，使用sklearn的标准KNN
            if self.feature_weights is None and self.distance_type == 'euclidean':
                self.model_ = KNeighborsRegressor(
                    n_neighbors=self.n_neighbors,
                    weights=self.weights
                )
                self.model_.fit(X, y)
            
            logger.debug(f"加权KNN拟合完成: 训练样本数={len(X)}")
            return self
            
        except Exception as e:
            logger.error(f"加权KNN拟合失败: {e}")
            raise
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测
        
        Args:
            X: 测试数据 (n_samples, n_features)
            
        Returns:
            预测值 (n_samples,)
        """
        try:
            X = check_array(X)
            
            # 如果使用标准KNN
            if self.model_ is not None:
                return self.model_.predict(X)
            
            # 使用自定义加权距离
            predictions = np.zeros(len(X))
            
            for i, x in enumerate(X):
                distances, indices = self.kneighbors(x.reshape(1, -1))
                neighbor_values = self.y_train_[indices[0]]
                
                if self.weights == 'distance':
                    # 距离加权
                    weights = 1.0 / (distances[0] + 1e-10)
                    weights = weights / np.sum(weights)
                    predictions[i] = np.sum(neighbor_values * weights)
                else:
                    # 均匀权重
                    predictions[i] = np.mean(neighbor_values)
            
            return predictions
            
        except Exception as e:
            logger.error(f"加权KNN预测失败: {e}")
            raise
    
    def kneighbors(
        self,
        X: np.ndarray,
        n_neighbors: Optional[int] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        找到最近邻
        
        Args:
            X: 查询样本
            n_neighbors: 邻居数量
            
        Returns:
            (distances, indices)
        """
        try:
            if n_neighbors is None:
                n_neighbors = self.n_neighbors
            
            # 如果使用标准KNN
            if self.model_ is not None:
                return self.model_.kneighbors(X, n_neighbors=n_neighbors)
            
            # 使用自定义加权距离
            n_samples = len(X)
            distances = np.zeros((n_samples, n_neighbors))
            indices = np.zeros((n_samples, n_neighbors), dtype=int)
            
            for i, x in enumerate(X):
                # 计算与所有训练样本的距离
                dists = np.array([
                    self.weighted_calculator.calculate_distance(x, train_sample)
                    for train_sample in self.X_train_
                ])
                
                # 找到最近的k个
                nearest_indices = np.argsort(dists)[:n_neighbors]
                distances[i] = dists[nearest_indices]
                indices[i] = nearest_indices
            
            return distances, indices
            
        except Exception as e:
            logger.error(f"查找最近邻失败: {e}")
            raise
    
    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """
        计算R²分数
        
        Args:
            X: 测试数据
            y: 真实目标值
            
        Returns:
            R²分数
        """
        try:
            if self.model_ is not None:
                return self.model_.score(X, y)
            
            y_pred = self.predict(X)
            
            # 计算R²
            ss_res = np.sum((y - y_pred) ** 2)
            ss_tot = np.sum((y - np.mean(y)) ** 2)
            r2 = 1 - (ss_res / ss_tot)
            
            return r2
            
        except Exception as e:
            logger.error(f"计算分数失败: {e}")
            return 0.0
    
    def set_feature_weights(self, weights: np.ndarray):
        """更新特征权重"""
        self.feature_weights = weights
        self.weighted_calculator.feature_weights = weights
        logger.info("特征权重已更新")


class AdaptiveWeightOptimizer:
    """自适应权重优化器（从历史预测学习）"""
    
    def __init__(self, n_features: int):
        """
        初始化自适应权重优化器
        
        Args:
            n_features: 特征数量
        """
        self.n_features = n_features
        self.weights = np.ones(n_features) / np.sqrt(n_features)
        self.performance_history = []
        
        logger.info(f"自适应权重优化器初始化: n_features={n_features}")
    
    def update_weights(
        self,
        feature_contributions: np.ndarray,
        prediction_error: float,
        learning_rate: float = 0.01
    ):
        """
        根据预测误差更新权重
        
        Args:
            feature_contributions: 特征贡献度 (n_features,)
            prediction_error: 预测误差
            learning_rate: 学习率
        """
        try:
            # 记录历史
            self.performance_history.append({
                'error': prediction_error,
                'weights': self.weights.copy()
            })
            
            # 根据误差调整权重
            # 如果误差大，降低贡献大的特征权重；如果误差小，增加这些权重
            gradient = -prediction_error * feature_contributions
            
            # 梯度下降更新
            self.weights += learning_rate * gradient
            
            # 确保权重非负且归一化
            self.weights = np.maximum(self.weights, 0)
            self.weights = self.weights / (np.linalg.norm(self.weights) + 1e-10)
            
            logger.debug(f"权重已更新，平均权重={np.mean(self.weights):.4f}")
            
        except Exception as e:
            logger.error(f"更新权重失败: {e}")
    
    def get_optimal_weights(self) -> np.ndarray:
        """获取当前最优权重"""
        return self.weights.copy()
    
    def get_performance_trend(self) -> List[float]:
        """获取性能趋势（误差历史）"""
        return [record['error'] for record in self.performance_history]


def create_weighted_knn_regressor(
    n_neighbors: int = 5,
    feature_importance: Optional[Dict[str, float]] = None,
    feature_names: Optional[List[str]] = None,
    distance_type: str = 'euclidean',
    weights: str = 'distance'
) -> WeightedKNeighborsRegressor:
    """
    便捷函数：创建加权KNN回归器
    
    Args:
        n_neighbors: 邻居数量
        feature_importance: 特征重要性字典
        feature_names: 特征名称列表
        distance_type: 距离类型
        weights: KNN权重方式
        
    Returns:
        WeightedKNeighborsRegressor实例
    """
    feature_weights = None
    
    if feature_importance is not None and feature_names is not None:
        # 从特征重要性创建权重数组
        weights_array = np.array([
            feature_importance.get(name, 1.0)
            for name in feature_names
        ])
        feature_weights = weights_array / np.linalg.norm(weights_array)
    
    return WeightedKNeighborsRegressor(
        n_neighbors=n_neighbors,
        feature_weights=feature_weights,
        distance_type=distance_type,
        weights=weights
    )

