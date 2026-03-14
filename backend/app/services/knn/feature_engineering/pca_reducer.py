"""
PCA降维模块
============

实现主成分分析(PCA)降维，用于特征工程优化：
- 计算累积方差贡献率
- 保留方差贡献率≥阈值的主成分
- 记录原始特征对主成分的贡献度
- 支持特征名称映射

作者: KNN增强团队
版本: v1.0
创建时间: 2025-01-14
"""

import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Any, Optional, Tuple
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


class PCAReducer:
    """PCA降维器"""
    
    def __init__(
        self,
        variance_threshold: float = 0.80,
        n_components: Optional[int] = None
    ):
        """
        初始化PCA降维器
        
        Args:
            variance_threshold: 累积方差贡献率阈值（0-1之间）
            n_components: 固定主成分数量，None则根据variance_threshold自动确定
        """
        self.variance_threshold = variance_threshold
        self.n_components = n_components
        self.pca_ = None
        self.scaler_ = None
        self.feature_names_ = None
        self.original_feature_names_ = None
        self.explained_variance_ratio_ = None
        self.components_ = None
        
        logger.info(f"PCA降维器初始化: variance_threshold={variance_threshold}, n_components={n_components}")
    
    def fit(
        self,
        X: np.ndarray,
        feature_names: List[str]
    ) -> 'PCAReducer':
        """
        拟合PCA模型
        
        Args:
            X: 特征矩阵 (n_samples, n_features)
            feature_names: 原始特征名称列表
            
        Returns:
            self
        """
        try:
            logger.info(f"开始PCA拟合: 输入特征数={len(feature_names)}, 样本数={X.shape[0]}")
            
            # 保存原始特征名称
            self.original_feature_names_ = feature_names.copy()
            
            # 标准化数据（PCA需要标准化）
            self.scaler_ = StandardScaler()
            X_scaled = self.scaler_.fit_transform(X)
            
            # 确定主成分数量
            if self.n_components is None:
                # 先拟合完整PCA，计算累积方差
                temp_pca = PCA()
                temp_pca.fit(X_scaled)
                cumulative_variance = np.cumsum(temp_pca.explained_variance_ratio_)
                
                # 找到达到阈值的最小主成分数
                n_components = np.argmax(cumulative_variance >= self.variance_threshold) + 1
                if n_components == 0:
                    n_components = len(feature_names)  # 如果无法达到阈值，使用全部
                
                logger.info(f"自动确定主成分数: {n_components} (累积方差={cumulative_variance[n_components-1]:.4f})")
            else:
                n_components = min(self.n_components, len(feature_names))
                logger.info(f"使用固定主成分数: {n_components}")
            
            # 拟合PCA
            self.pca_ = PCA(n_components=n_components)
            self.pca_.fit(X_scaled)
            
            # 保存结果
            self.explained_variance_ratio_ = self.pca_.explained_variance_ratio_
            self.components_ = self.pca_.components_
            
            # 生成主成分特征名称
            self.feature_names_ = [f"PC{i+1}" for i in range(n_components)]
            
            cumulative_variance = np.sum(self.explained_variance_ratio_)
            logger.info(f"PCA拟合完成: 主成分数={n_components}, 累积方差贡献率={cumulative_variance:.4f}")
            
            return self
            
        except Exception as e:
            logger.error(f"PCA拟合失败: {e}")
            raise
    
    def transform(
        self,
        X: np.ndarray
    ) -> Tuple[np.ndarray, List[str]]:
        """
        转换特征矩阵
        
        Args:
            X: 特征矩阵 (n_samples, n_features)
            
        Returns:
            (转换后的特征矩阵, 主成分特征名称列表)
        """
        try:
            if self.pca_ is None:
                raise ValueError("PCA模型未拟合，请先调用fit方法")
            
            # 标准化
            X_scaled = self.scaler_.transform(X)
            
            # PCA转换
            X_transformed = self.pca_.transform(X_scaled)
            
            logger.debug(f"PCA转换完成: {X.shape[1]} -> {X_transformed.shape[1]}维")
            
            return X_transformed, self.feature_names_
            
        except Exception as e:
            logger.error(f"PCA转换失败: {e}")
            raise
    
    def fit_transform(
        self,
        X: np.ndarray,
        feature_names: List[str]
    ) -> Tuple[np.ndarray, List[str]]:
        """
        拟合并转换
        
        Args:
            X: 特征矩阵
            feature_names: 原始特征名称列表
            
        Returns:
            (转换后的特征矩阵, 主成分特征名称列表)
        """
        self.fit(X, feature_names)
        return self.transform(X)
    
    def get_explained_variance_ratio(self) -> np.ndarray:
        """
        获取各主成分的方差贡献率
        
        Returns:
            方差贡献率数组
        """
        if self.explained_variance_ratio_ is None:
            raise ValueError("PCA模型未拟合")
        return self.explained_variance_ratio_.copy()
    
    def get_cumulative_variance_ratio(self) -> np.ndarray:
        """
        获取累积方差贡献率
        
        Returns:
            累积方差贡献率数组
        """
        if self.explained_variance_ratio_ is None:
            raise ValueError("PCA模型未拟合")
        return np.cumsum(self.explained_variance_ratio_)
    
    def get_feature_contributions(self) -> Dict[str, float]:
        """
        获取原始特征对主成分的贡献度（基于第一主成分）
        
        Returns:
            特征贡献度字典
        """
        try:
            if self.components_ is None or self.original_feature_names_ is None:
                raise ValueError("PCA模型未拟合")
            
            # 计算每个原始特征对第一主成分的贡献度（绝对值）
            contributions = np.abs(self.components_[0])
            
            # 归一化
            contributions = contributions / np.sum(contributions)
            
            # 构建字典
            feature_contributions = dict(zip(self.original_feature_names_, contributions))
            
            # 按贡献度排序
            feature_contributions = dict(
                sorted(feature_contributions.items(), key=lambda x: x[1], reverse=True)
            )
            
            return feature_contributions
            
        except Exception as e:
            logger.error(f"获取特征贡献度失败: {e}")
            return {}
    
    def get_top_contributing_features(self, top_n: int = 10) -> List[Tuple[str, float]]:
        """
        获取对主成分贡献最大的Top N特征
        
        Args:
            top_n: 返回前N个特征
            
        Returns:
            [(特征名, 贡献度), ...]列表
        """
        contributions = self.get_feature_contributions()
        return list(contributions.items())[:top_n]

