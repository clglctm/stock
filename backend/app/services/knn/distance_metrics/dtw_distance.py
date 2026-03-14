"""
DTW距离计算模块
================

实现动态时间规整（Dynamic Time Warping）距离度量：
- DTW距离：找到两个时间序列的最佳匹配路径
- 窗口约束：Sakoe-Chiba带约束，提高计算效率
- DTW KNN回归器：使用DTW距离的KNN模型
- 适用场景：识别相似的股票走势模式

DTW优势：
- 允许时间轴伸缩和偏移
- 捕捉形态相似性而非点对点相似性
- 特别适合股票走势模式匹配

作者: KNN增强团队
版本: v1.0
创建时间: 2025-10-12
"""

import numpy as np
import logging
from typing import Optional, Tuple, List, Union
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.utils.validation import check_X_y, check_array

logger = logging.getLogger(__name__)

# 尝试导入DTW库
try:
    from dtaidistance import dtw
    from dtaidistance import dtw_ndim
    DTW_AVAILABLE = True
    logger.info("dtaidistance库加载成功")
except ImportError:
    DTW_AVAILABLE = False
    logger.warning("dtaidistance库未安装，DTW功能不可用")

try:
    from tslearn.metrics import dtw as tslearn_dtw
    from tslearn.metrics import dtw_path
    TSLEARN_AVAILABLE = True
    logger.info("tslearn库加载成功")
except ImportError:
    TSLEARN_AVAILABLE = False
    logger.warning("tslearn库未安装，将使用备用实现")


class DTWDistanceCalculator:
    """DTW距离计算器"""
    
    def __init__(
        self,
        window: Optional[int] = None,
        use_fast: bool = True,
        backend: str = 'dtaidistance'
    ):
        """
        初始化DTW距离计算器
        
        Args:
            window: Sakoe-Chiba窗口约束，None表示无约束（完全DTW）
                   建议设置为序列长度的10-20%以提高效率
            use_fast: 是否使用快速算法（C实现）
            backend: 使用的库 'dtaidistance' 或 'tslearn' 或 'numpy'
        """
        self.window = window
        self.use_fast = use_fast
        self.backend = backend
        
        # 检查库可用性
        if backend == 'dtaidistance' and not DTW_AVAILABLE:
            logger.warning("dtaidistance不可用，切换到tslearn")
            self.backend = 'tslearn'
        
        if backend == 'tslearn' and not TSLEARN_AVAILABLE:
            logger.warning("tslearn不可用，切换到numpy实现")
            self.backend = 'numpy'
        
        logger.info(f"DTW距离计算器初始化: window={window}, backend={self.backend}")
    
    def calculate_distance(
        self,
        series1: np.ndarray,
        series2: np.ndarray
    ) -> float:
        """
        计算两个时间序列之间的DTW距离
        
        Args:
            series1: 第一个时间序列 (n_samples,) 或 (n_samples, n_features)
            series2: 第二个时间序列 (n_samples,) 或 (n_samples, n_features)
            
        Returns:
            DTW距离
        """
        try:
            # 确保输入是二维的
            if series1.ndim == 1:
                series1 = series1.reshape(-1, 1)
            if series2.ndim == 1:
                series2 = series2.reshape(-1, 1)
            
            if self.backend == 'dtaidistance':
                return self._calculate_with_dtaidistance(series1, series2)
            elif self.backend == 'tslearn':
                return self._calculate_with_tslearn(series1, series2)
            else:
                return self._calculate_with_numpy(series1, series2)
                
        except Exception as e:
            logger.error(f"计算DTW距离失败: {e}")
            # 降级到欧氏距离
            return np.linalg.norm(series1.flatten() - series2.flatten())
    
    def _calculate_with_dtaidistance(
        self,
        series1: np.ndarray,
        series2: np.ndarray
    ) -> float:
        """使用dtaidistance库计算DTW距离"""
        try:
            if series1.shape[1] == 1:
                # 单变量时间序列
                s1 = series1.flatten()
                s2 = series2.flatten()
                
                if self.use_fast:
                    distance = dtw.distance_fast(
                        s1, s2,
                        window=self.window,
                        use_pruning=True
                    )
                else:
                    distance = dtw.distance(
                        s1, s2,
                        window=self.window
                    )
            else:
                # 多变量时间序列
                distance = dtw_ndim.distance(
                    series1, series2,
                    window=self.window
                )
            
            return float(distance)
            
        except Exception as e:
            logger.error(f"dtaidistance计算失败: {e}")
            raise
    
    def _calculate_with_tslearn(
        self,
        series1: np.ndarray,
        series2: np.ndarray
    ) -> float:
        """使用tslearn库计算DTW距离"""
        try:
            # tslearn的DTW接受(n_samples, n_features)格式
            if self.window is not None:
                # tslearn使用global_constraint参数
                sakoe_chiba_radius = self.window
                distance = tslearn_dtw(
                    series1, series2,
                    global_constraint="sakoe_chiba",
                    sakoe_chiba_radius=sakoe_chiba_radius
                )
            else:
                distance = tslearn_dtw(series1, series2)
            
            return float(distance)
            
        except Exception as e:
            logger.error(f"tslearn计算失败: {e}")
            raise
    
    def _calculate_with_numpy(
        self,
        series1: np.ndarray,
        series2: np.ndarray
    ) -> float:
        """使用numpy实现的基础DTW算法"""
        try:
            n, m = len(series1), len(series2)
            
            # 初始化累积距离矩阵
            dtw_matrix = np.full((n + 1, m + 1), np.inf)
            dtw_matrix[0, 0] = 0
            
            # 动态规划计算DTW
            for i in range(1, n + 1):
                # 应用窗口约束
                if self.window is not None:
                    j_start = max(1, i - self.window)
                    j_end = min(m + 1, i + self.window + 1)
                else:
                    j_start = 1
                    j_end = m + 1
                
                for j in range(j_start, j_end):
                    # 计算欧氏距离
                    cost = np.linalg.norm(series1[i-1] - series2[j-1])
                    
                    # 取三个方向的最小值
                    dtw_matrix[i, j] = cost + min(
                        dtw_matrix[i-1, j],      # 插入
                        dtw_matrix[i, j-1],      # 删除
                        dtw_matrix[i-1, j-1]     # 匹配
                    )
            
            return float(dtw_matrix[n, m])
            
        except Exception as e:
            logger.error(f"numpy DTW计算失败: {e}")
            raise
    
    def calculate_distance_matrix(
        self,
        X: np.ndarray,
        Y: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        计算距离矩阵
        
        Args:
            X: 样本矩阵 (n_samples, n_timesteps, n_features)
            Y: 可选的第二个样本矩阵，None则计算X的自身距离矩阵
            
        Returns:
            距离矩阵 (n_samples_X, n_samples_Y)
        """
        try:
            if Y is None:
                Y = X
            
            n_X = len(X)
            n_Y = len(Y)
            
            distance_matrix = np.zeros((n_X, n_Y))
            
            for i in range(n_X):
                for j in range(n_Y):
                    if Y is X and j < i:
                        # 利用对称性
                        distance_matrix[i, j] = distance_matrix[j, i]
                    else:
                        distance_matrix[i, j] = self.calculate_distance(X[i], Y[j])
            
            return distance_matrix
            
        except Exception as e:
            logger.error(f"计算距离矩阵失败: {e}")
            raise
    
    def optimize_window_size(
        self,
        X: np.ndarray,
        y: np.ndarray,
        window_range: Tuple[int, int] = (5, 50),
        cv_splits: int = 3
    ) -> int:
        """
        优化窗口大小（通过交叉验证）
        
        Args:
            X: 训练数据 (n_samples, n_timesteps, n_features)
            y: 目标变量
            window_range: 窗口大小搜索范围
            cv_splits: 交叉验证折数
            
        Returns:
            最优窗口大小
        """
        try:
            from sklearn.model_selection import TimeSeriesSplit
            
            logger.info(f"开始优化DTW窗口大小: 范围={window_range}")
            
            best_window = window_range[0]
            best_score = float('-inf')
            
            tscv = TimeSeriesSplit(n_splits=cv_splits)
            
            # 搜索最优窗口
            for window in range(window_range[0], window_range[1] + 1, 5):
                self.window = window
                scores = []
                
                for train_idx, val_idx in tscv.split(X):
                    X_train, X_val = X[train_idx], X[val_idx]
                    y_train, y_val = y[train_idx], y[val_idx]
                    
                    # 使用DTW KNN评估
                    knn = DTWKNeighborsRegressor(n_neighbors=5, dtw_calculator=self)
                    knn.fit(X_train, y_train)
                    score = knn.score(X_val, y_val)
                    scores.append(score)
                
                avg_score = np.mean(scores)
                logger.debug(f"窗口={window}, 平均得分={avg_score:.4f}")
                
                if avg_score > best_score:
                    best_score = avg_score
                    best_window = window
            
            logger.info(f"最优窗口大小: {best_window}, 得分: {best_score:.4f}")
            self.window = best_window
            return best_window
            
        except Exception as e:
            logger.error(f"优化窗口大小失败: {e}")
            return window_range[0]


class DTWKNeighborsRegressor(BaseEstimator, RegressorMixin):
    """使用DTW距离的KNN回归器"""
    
    def __init__(
        self,
        n_neighbors: int = 5,
        window: Optional[int] = None,
        weights: str = 'distance',
        dtw_calculator: Optional[DTWDistanceCalculator] = None
    ):
        """
        初始化DTW KNN回归器
        
        Args:
            n_neighbors: 邻居数量
            window: DTW窗口约束
            weights: 权重类型 'uniform' 或 'distance'
            dtw_calculator: 自定义DTW计算器，None则创建新的
        """
        self.n_neighbors = n_neighbors
        self.window = window
        self.weights = weights
        
        if dtw_calculator is None:
            self.dtw_calculator = DTWDistanceCalculator(window=window)
        else:
            self.dtw_calculator = dtw_calculator
        
        self.X_train_ = None
        self.y_train_ = None
        
        logger.info(f"DTW KNN回归器初始化: k={n_neighbors}, window={window}, weights={weights}")
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> 'DTWKNeighborsRegressor':
        """
        拟合模型
        
        Args:
            X: 训练数据 (n_samples, n_timesteps) 或 (n_samples, n_timesteps, n_features)
            y: 目标变量 (n_samples,)
            
        Returns:
            self
        """
        try:
            X, y = check_X_y(X, y, allow_nd=True)
            
            # 确保X是3D的 (n_samples, n_timesteps, n_features)
            if X.ndim == 2:
                X = X.reshape(X.shape[0], X.shape[1], 1)
            
            self.X_train_ = X
            self.y_train_ = y
            
            logger.debug(f"DTW KNN拟合完成: 训练样本数={len(X)}")
            return self
            
        except Exception as e:
            logger.error(f"DTW KNN拟合失败: {e}")
            raise
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测
        
        Args:
            X: 测试数据 (n_samples, n_timesteps) 或 (n_samples, n_timesteps, n_features)
            
        Returns:
            预测值 (n_samples,)
        """
        try:
            X = check_array(X, allow_nd=True)
            
            # 确保X是3D的
            if X.ndim == 2:
                X = X.reshape(X.shape[0], X.shape[1], 1)
            
            predictions = np.zeros(len(X))
            
            for i, x in enumerate(X):
                distances, indices = self.kneighbors(x.reshape(1, -1, X.shape[2]))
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
            logger.error(f"DTW KNN预测失败: {e}")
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
            n_neighbors: 邻居数量，None则使用初始化的值
            
        Returns:
            (distances, indices) 两个数组
        """
        try:
            if n_neighbors is None:
                n_neighbors = self.n_neighbors
            
            n_samples = len(X)
            distances = np.zeros((n_samples, n_neighbors))
            indices = np.zeros((n_samples, n_neighbors), dtype=int)
            
            for i, x in enumerate(X):
                # 计算与所有训练样本的距离
                dists = np.array([
                    self.dtw_calculator.calculate_distance(x, train_sample)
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
            y_pred = self.predict(X)
            
            # 计算R²
            ss_res = np.sum((y - y_pred) ** 2)
            ss_tot = np.sum((y - np.mean(y)) ** 2)
            r2 = 1 - (ss_res / ss_tot)
            
            return r2
            
        except Exception as e:
            logger.error(f"计算分数失败: {e}")
            return 0.0


def create_dtw_knn_regressor(
    n_neighbors: int = 5,
    window: Optional[int] = None,
    weights: str = 'distance'
) -> DTWKNeighborsRegressor:
    """
    便捷函数：创建DTW KNN回归器
    
    Args:
        n_neighbors: 邻居数量
        window: DTW窗口约束
        weights: 权重类型
        
    Returns:
        DTWKNeighborsRegressor实例
    """
    return DTWKNeighborsRegressor(
        n_neighbors=n_neighbors,
        window=window,
        weights=weights
    )

