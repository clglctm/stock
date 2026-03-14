"""
多步特征筛选模块
================

实现三步特征筛选策略：
1. 皮尔逊相关系数筛选（线性关系）
2. 互信息筛选（非线性关系）
3. RandomForest重要性筛选（最终特征子集）

作者: KNN增强团队
版本: v1.0
创建时间: 2025-01-14
"""

import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Any, Optional, Tuple
from sklearn.feature_selection import (
    SelectKBest,
    f_regression,
    mutual_info_regression,
    mutual_info_classif
)
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier

logger = logging.getLogger(__name__)


class MultiStepFeatureSelector:
    """多步特征选择器"""
    
    def __init__(
        self,
        n_features: int = 15,
        step1_top_n: int = 40,
        step2_top_n: int = 20,
        correlation_threshold: float = 0.95
    ):
        """
        初始化多步特征选择器
        
        Args:
            n_features: 最终保留的特征数量
            step1_top_n: 第一步保留的特征数量
            step2_top_n: 第二步保留的特征数量
            correlation_threshold: 相关性阈值（用于去除高度相关特征）
        """
        self.n_features = n_features
        self.step1_top_n = step1_top_n
        self.step2_top_n = step2_top_n
        self.correlation_threshold = correlation_threshold
        self.task_type = 'regression'  # 默认回归任务
        self.selected_features_ = None
        self.feature_scores_ = None
        self.step1_scores_ = None
        self.step2_scores_ = None
        self.step3_scores_ = None
        
        logger.info(f"多步特征选择器初始化: 最终特征数={n_features}, "
                   f"步骤1={step1_top_n}, 步骤2={step2_top_n}")
    
    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str],
        task_type: str = 'regression'
    ) -> 'MultiStepFeatureSelector':
        """
        拟合特征选择器
        
        Args:
            X: 特征矩阵 (n_samples, n_features)
            y: 目标变量 (n_samples,)
            feature_names: 特征名称列表
            task_type: 任务类型 'regression' 或 'classification'
            
        Returns:
            self
        """
        try:
            self.task_type = task_type
            logger.info(f"开始多步特征选择: 原始特征数={len(feature_names)}, 任务类型={task_type}")
            
            # 步骤1: 皮尔逊相关系数筛选
            step1_features, step1_scores = self._step1_pearson_correlation(
                X, y, feature_names
            )
            self.step1_scores_ = step1_scores
            
            # 步骤2: 互信息筛选
            step1_indices = [feature_names.index(f) for f in step1_features]
            X_step1 = X[:, step1_indices]
            step2_features, step2_scores = self._step2_mutual_information(
                X_step1, y, step1_features
            )
            self.step2_scores_ = step2_scores
            
            # 步骤3: RandomForest重要性筛选
            step2_indices = [step1_features.index(f) for f in step2_features]
            X_step2 = X_step1[:, step2_indices]
            step3_features, step3_scores = self._step3_random_forest(
                X_step2, y, step2_features
            )
            self.step3_scores_ = step3_scores
            
            self.selected_features_ = step3_features
            
            # 合并所有步骤的得分
            self.feature_scores_ = {}
            for feat in feature_names:
                score = 0.0
                if feat in step1_scores:
                    score += step1_scores[feat] * 0.3
                if feat in step2_scores:
                    score += step2_scores[feat] * 0.3
                if feat in step3_scores:
                    score += step3_scores[feat] * 0.4
                self.feature_scores_[feat] = score
            
            logger.info(f"多步特征选择完成: 最终选择了{len(self.selected_features_)}个特征")
            
            return self
            
        except Exception as e:
            logger.error(f"多步特征选择失败: {e}")
            raise
    
    def _step1_pearson_correlation(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ) -> Tuple[List[str], Dict[str, float]]:
        """
        步骤1: 皮尔逊相关系数筛选
        
        Args:
            X: 特征矩阵
            y: 目标变量
            feature_names: 特征名称列表
            
        Returns:
            (选中的特征名称列表, 特征得分字典)
        """
        try:
            logger.debug("步骤1: 皮尔逊相关系数筛选...")
            
            # 计算每个特征与目标的相关性
            correlations = []
            for i in range(X.shape[1]):
                corr = np.corrcoef(X[:, i], y)[0, 1]
                if np.isnan(corr):
                    corr = 0.0
                correlations.append(abs(corr))
            
            # 创建得分字典
            scores = dict(zip(feature_names, correlations))
            
            # 按相关性排序，选择Top N
            sorted_features = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_n = min(self.step1_top_n, len(feature_names))
            selected_features = [feat for feat, _ in sorted_features[:top_n]]
            
            logger.debug(f"步骤1完成: 选择了{len(selected_features)}个特征")
            
            return selected_features, scores
            
        except Exception as e:
            logger.error(f"步骤1失败: {e}")
            # 降级：返回前N个特征
            top_n = min(self.step1_top_n, len(feature_names))
            return feature_names[:top_n], {name: 1.0 for name in feature_names[:top_n]}
    
    def _step2_mutual_information(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ) -> Tuple[List[str], Dict[str, float]]:
        """
        步骤2: 互信息筛选（捕捉非线性关系）
        
        Args:
            X: 特征矩阵（已通过步骤1筛选）
            y: 目标变量
            feature_names: 特征名称列表
            
        Returns:
            (选中的特征名称列表, 特征得分字典)
        """
        try:
            logger.debug("步骤2: 互信息筛选...")
            
            # 计算互信息
            if self.task_type == 'classification':
                mi_scores = mutual_info_classif(X, y, random_state=42)
            else:
                mi_scores = mutual_info_regression(X, y, random_state=42)
            
            # 创建得分字典
            scores = dict(zip(feature_names, mi_scores))
            
            # 按互信息排序，选择Top N
            sorted_features = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_n = min(self.step2_top_n, len(feature_names))
            selected_features = [feat for feat, _ in sorted_features[:top_n]]
            
            logger.debug(f"步骤2完成: 选择了{len(selected_features)}个特征")
            
            return selected_features, scores
            
        except Exception as e:
            logger.error(f"步骤2失败: {e}")
            # 降级：返回前N个特征
            top_n = min(self.step2_top_n, len(feature_names))
            return feature_names[:top_n], {name: 1.0 for name in feature_names[:top_n]}
    
    def _step3_random_forest(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ) -> Tuple[List[str], Dict[str, float]]:
        """
        步骤3: RandomForest重要性筛选
        
        Args:
            X: 特征矩阵（已通过步骤2筛选）
            y: 目标变量
            feature_names: 特征名称列表
            
        Returns:
            (选中的特征名称列表, 特征得分字典)
        """
        try:
            logger.debug("步骤3: RandomForest重要性筛选...")
            
            # 训练RandomForest
            if self.task_type == 'classification':
                model = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=15,
                    random_state=42,
                    n_jobs=-1
                )
            else:
                model = RandomForestRegressor(
                    n_estimators=100,
                    max_depth=15,
                    random_state=42,
                    n_jobs=-1
                )
            
            model.fit(X, y)
            
            # 获取特征重要性
            importances = model.feature_importances_
            
            # 创建得分字典
            scores = dict(zip(feature_names, importances))
            
            # 按重要性排序，选择Top N
            sorted_features = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_n = min(self.n_features, len(feature_names))
            selected_features = [feat for feat, _ in sorted_features[:top_n]]
            
            logger.debug(f"步骤3完成: 选择了{len(selected_features)}个特征")
            
            return selected_features, scores
            
        except Exception as e:
            logger.error(f"步骤3失败: {e}")
            # 降级：返回前N个特征
            top_n = min(self.n_features, len(feature_names))
            return feature_names[:top_n], {name: 1.0 for name in feature_names[:top_n]}
    
    def transform(
        self,
        X: np.ndarray,
        feature_names: List[str]
    ) -> Tuple[np.ndarray, List[str]]:
        """
        转换特征矩阵
        
        Args:
            X: 特征矩阵
            feature_names: 特征名称列表
            
        Returns:
            (转换后的特征矩阵, 选中的特征名称列表)
        """
        try:
            if self.selected_features_ is None:
                raise ValueError("特征选择器未拟合，请先调用fit方法")
            
            # 获取选中特征的索引
            selected_indices = [feature_names.index(f) for f in self.selected_features_]
            X_selected = X[:, selected_indices]
            
            logger.debug(f"特征转换完成: {X.shape[1]} -> {X_selected.shape[1]}维")
            
            return X_selected, self.selected_features_
            
        except Exception as e:
            logger.error(f"特征转换失败: {e}")
            raise
    
    def fit_transform(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str],
        task_type: str = 'regression'
    ) -> Tuple[np.ndarray, List[str]]:
        """
        拟合并转换
        
        Args:
            X: 特征矩阵
            y: 目标变量
            feature_names: 特征名称列表
            task_type: 任务类型
            
        Returns:
            (转换后的特征矩阵, 选中的特征名称列表)
        """
        self.fit(X, y, feature_names, task_type)
        return self.transform(X, feature_names)
    
    def get_selected_features(self) -> List[str]:
        """获取选中的特征名称"""
        if self.selected_features_ is None:
            raise ValueError("特征选择器未拟合")
        return self.selected_features_.copy()
    
    def get_feature_scores(self) -> Dict[str, float]:
        """获取特征得分"""
        if self.feature_scores_ is None:
            raise ValueError("特征选择器未拟合")
        return self.feature_scores_.copy()

