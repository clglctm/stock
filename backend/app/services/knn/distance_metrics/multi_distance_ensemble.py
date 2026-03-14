"""
多距离度量集成模块
==================

同时使用多种距离度量，通过加权融合：
- 欧氏距离：捕捉整体相似性
- DTW距离：捕捉时序模式相似性
- 余弦相似度：捕捉方向相似性
- 马氏距离：考虑特征相关性

作者: KNN增强团队
版本: v1.0
创建时间: 2025-01-14
"""

import numpy as np
import logging
from typing import Dict, Any, Optional, Tuple
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.covariance import EmpiricalCovariance

logger = logging.getLogger(__name__)

# 尝试导入DTW
try:
    from dtaidistance import dtw
    DTW_AVAILABLE = True
except ImportError:
    DTW_AVAILABLE = False
    logger.warning("dtaidistance库未安装，DTW距离不可用")


class MultiDistanceEnsemble:
    """多距离度量集成器"""
    
    def __init__(
        self,
        distance_weights: Optional[Dict[str, float]] = None,
        use_dtw: bool = True
    ):
        """
        初始化多距离集成器
        
        Args:
            distance_weights: 距离权重字典，如 {'euclidean': 0.3, 'dtw': 0.4, ...}
            use_dtw: 是否使用DTW距离
        """
        self.use_dtw = use_dtw and DTW_AVAILABLE
        
        # 默认权重
        if distance_weights is None:
            distance_weights = {
                'euclidean': 0.3,
                'dtw': 0.4 if self.use_dtw else 0.0,
                'cosine': 0.2,
                'mahalanobis': 0.1
            }
            # 如果DTW不可用，重新分配权重
            if not self.use_dtw:
                total = sum(distance_weights.values()) - distance_weights['dtw']
                distance_weights['dtw'] = 0.0
                for key in distance_weights:
                    if key != 'dtw':
                        distance_weights[key] /= total
        
        self.distance_weights = distance_weights
        self.inv_cov_matrix_ = None  # 用于马氏距离
        
        # 归一化权重
        total_weight = sum(self.distance_weights.values())
        if total_weight > 0:
            self.distance_weights = {
                k: v / total_weight 
                for k, v in self.distance_weights.items()
            }
        
        logger.info(f"多距离集成器初始化: weights={self.distance_weights}, use_dtw={self.use_dtw}")
    
    def fit(self, X: np.ndarray):
        """
        拟合距离集成器（主要用于马氏距离的协方差矩阵）
        
        Args:
            X: 训练数据 (n_samples, n_features)
        """
        try:
            # 计算协方差矩阵（用于马氏距离）
            if 'mahalanobis' in self.distance_weights and self.distance_weights['mahalanobis'] > 0:
                try:
                    cov = EmpiricalCovariance().fit(X)
                    self.inv_cov_matrix_ = np.linalg.inv(cov.covariance_)
                    logger.debug("马氏距离协方差矩阵计算完成")
                except Exception as e:
                    logger.warning(f"计算协方差矩阵失败，禁用马氏距离: {e}")
                    self.distance_weights['mahalanobis'] = 0.0
                    # 重新归一化权重
                    total = sum(self.distance_weights.values())
                    if total > 0:
                        self.distance_weights = {
                            k: v / total 
                            for k, v in self.distance_weights.items()
                        }
        except Exception as e:
            logger.warning(f"拟合距离集成器失败: {e}")
    
    def calculate_ensemble_distance(
        self,
        x1: np.ndarray,
        x2: np.ndarray,
        x1_seq: Optional[np.ndarray] = None,
        x2_seq: Optional[np.ndarray] = None
    ) -> float:
        """
        计算集成距离
        
        Args:
            x1: 第一个样本 (n_features,)
            x2: 第二个样本 (n_features,)
            x1_seq: 第一个样本的时间序列（用于DTW，可选）
            x2_seq: 第二个样本的时间序列（用于DTW，可选）
            
        Returns:
            集成距离值
        """
        try:
            distances = {}
            
            # 欧氏距离
            if self.distance_weights.get('euclidean', 0) > 0:
                distances['euclidean'] = self._calculate_euclidean(x1, x2)
            
            # DTW距离
            if self.use_dtw and self.distance_weights.get('dtw', 0) > 0:
                if x1_seq is not None and x2_seq is not None:
                    distances['dtw'] = self._calculate_dtw(x1_seq, x2_seq)
                else:
                    # 如果没有提供序列，使用特征向量作为序列
                    distances['dtw'] = self._calculate_dtw(x1, x2)
            
            # 余弦相似度（转换为距离）
            if self.distance_weights.get('cosine', 0) > 0:
                cosine_sim = self._calculate_cosine(x1, x2)
                distances['cosine'] = 1 - cosine_sim  # 转换为距离
            
            # 马氏距离
            if self.distance_weights.get('mahalanobis', 0) > 0 and self.inv_cov_matrix_ is not None:
                distances['mahalanobis'] = self._calculate_mahalanobis(x1, x2)
            
            # 加权融合
            ensemble_distance = sum(
                distances.get(metric, 0) * weight
                for metric, weight in self.distance_weights.items()
            )
            
            return float(ensemble_distance)
            
        except Exception as e:
            logger.error(f"计算集成距离失败: {e}")
            # 降级：使用欧氏距离
            return float(np.linalg.norm(x1 - x2))
    
    def _calculate_euclidean(self, x1: np.ndarray, x2: np.ndarray) -> float:
        """计算欧氏距离"""
        return float(np.linalg.norm(x1 - x2))
    
    def _calculate_dtw(self, seq1: np.ndarray, seq2: np.ndarray) -> float:
        """计算DTW距离"""
        try:
            if not DTW_AVAILABLE:
                return self._calculate_euclidean(seq1, seq2)
            
            # 确保是一维序列
            if seq1.ndim > 1:
                seq1 = seq1.flatten()
            if seq2.ndim > 1:
                seq2 = seq2.flatten()
            
            distance = dtw.distance(seq1, seq2)
            return float(distance)
            
        except Exception as e:
            logger.warning(f"DTW计算失败，使用欧氏距离: {e}")
            return self._calculate_euclidean(seq1, seq2)
    
    def _calculate_cosine(self, x1: np.ndarray, x2: np.ndarray) -> float:
        """计算余弦相似度"""
        try:
            # 确保是二维数组
            x1_2d = x1.reshape(1, -1)
            x2_2d = x2.reshape(1, -1)
            
            similarity = cosine_similarity(x1_2d, x2_2d)[0, 0]
            return float(similarity)
            
        except Exception as e:
            logger.warning(f"余弦相似度计算失败: {e}")
            return 0.0
    
    def _calculate_mahalanobis(self, x1: np.ndarray, x2: np.ndarray) -> float:
        """计算马氏距离"""
        try:
            if self.inv_cov_matrix_ is None:
                return self._calculate_euclidean(x1, x2)
            
            diff = x1 - x2
            distance = np.sqrt(diff.T @ self.inv_cov_matrix_ @ diff)
            return float(distance)
            
        except Exception as e:
            logger.warning(f"马氏距离计算失败，使用欧氏距离: {e}")
            return self._calculate_euclidean(x1, x2)
    
    def update_weights(self, new_weights: Dict[str, float]):
        """
        更新距离权重
        
        Args:
            new_weights: 新的权重字典
        """
        try:
            # 归一化权重
            total_weight = sum(new_weights.values())
            if total_weight > 0:
                self.distance_weights = {
                    k: v / total_weight 
                    for k, v in new_weights.items()
                }
                logger.info(f"距离权重已更新: {self.distance_weights}")
            else:
                logger.warning("权重总和为0，保持原有权重")
                
        except Exception as e:
            logger.error(f"更新权重失败: {e}")
    
    def get_weights(self) -> Dict[str, float]:
        """获取当前权重"""
        return self.distance_weights.copy()

