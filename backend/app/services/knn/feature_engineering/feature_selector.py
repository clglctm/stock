"""
特征选择模块
=============

从60+个扩充特征中选择最有价值的特征，防止维度灾难和过拟合：
- 方差过滤：去除低方差特征
- 相关性过滤：去除高度相关的冗余特征
- 递归特征消除（RFE）：使用模型迭代删除最不重要特征
- 基于模型的选择：使用RandomForest特征重要性
- 互信息选择：衡量特征与目标的相关性

作者: KNN增强团队
版本: v1.0
创建时间: 2025-10-12
"""

import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
from sklearn.feature_selection import (
    VarianceThreshold,
    SelectKBest,
    f_regression,
    mutual_info_regression,
    RFE
)
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from scipy.stats import spearmanr

logger = logging.getLogger(__name__)


class FeatureSelector:
    """特征选择器"""
    
    def __init__(
        self,
        method: str = 'rfe',
        n_features: int = 40,
        task_type: str = 'regression'
    ):
        """
        初始化特征选择器
        
        Args:
            method: 选择方法 'variance', 'correlation', 'rfe', 'model_based', 'mutual_info', 'hybrid'
            n_features: 目标特征数量
            task_type: 任务类型 'regression' 或 'classification'
        """
        self.method = method
        self.n_features = n_features
        self.task_type = task_type
        self.selected_features_ = None
        self.feature_scores_ = None
        self.selector_ = None
        
        logger.info(f"特征选择器初始化完成: method={method}, n_features={n_features}, task={task_type}")
    
    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ) -> 'FeatureSelector':
        """
        拟合特征选择器
        
        Args:
            X: 特征矩阵
            y: 目标变量
            feature_names: 特征名称列表
            
        Returns:
            self
        """
        try:
            logger.info(f"开始特征选择: 原始特征数={len(feature_names)}, 目标特征数={self.n_features}")
            
            if self.method == 'variance':
                self._select_by_variance(X, feature_names)
            elif self.method == 'correlation':
                self._select_by_correlation(X, y, feature_names)
            elif self.method == 'rfe':
                self._select_by_rfe(X, y, feature_names)
            elif self.method == 'model_based':
                self._select_by_model(X, y, feature_names)
            elif self.method == 'mutual_info':
                self._select_by_mutual_info(X, y, feature_names)
            elif self.method == 'hybrid':
                self._select_by_hybrid(X, y, feature_names)
            else:
                raise ValueError(f"未知的特征选择方法: {self.method}")
            
            logger.info(f"特征选择完成: 选择了{len(self.selected_features_)}个特征")
            return self
            
        except Exception as e:
            logger.error(f"特征选择失败: {e}")
            raise
    
    def _select_by_variance(
        self,
        X: np.ndarray,
        feature_names: List[str],
        threshold: float = 0.01
    ):
        """基于方差的特征选择"""
        try:
            selector = VarianceThreshold(threshold=threshold)
            selector.fit(X)
            
            selected_mask = selector.get_support()
            self.selected_features_ = [
                name for name, selected in zip(feature_names, selected_mask) if selected
            ]
            
            # 如果选择的特征太多，按方差排序取top N
            if len(self.selected_features_) > self.n_features:
                variances = selector.variances_[selected_mask]
                top_indices = np.argsort(variances)[-self.n_features:]
                self.selected_features_ = [self.selected_features_[i] for i in top_indices]
            
            self.feature_scores_ = dict(zip(
                feature_names,
                selector.variances_
            ))
            
            logger.debug(f"方差选择完成: {len(self.selected_features_)}个特征")
            
        except Exception as e:
            logger.error(f"方差特征选择失败: {e}")
            raise
    
    def _select_by_correlation(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str],
        corr_threshold: float = 0.95
    ):
        """基于相关性的特征选择"""
        try:
            # 计算特征间的相关矩阵
            df = pd.DataFrame(X, columns=feature_names)
            corr_matrix = df.corr().abs()
            
            # 计算每个特征与目标的相关性
            target_corr = pd.Series(
                [np.corrcoef(X[:, i], y)[0, 1] for i in range(X.shape[1])],
                index=feature_names
            ).abs()
            
            # 去除高度相关的特征对，保留与目标相关性更高的那个
            selected = set(feature_names)
            
            for i in range(len(feature_names)):
                if feature_names[i] not in selected:
                    continue
                    
                for j in range(i + 1, len(feature_names)):
                    if feature_names[j] not in selected:
                        continue
                    
                    if corr_matrix.iloc[i, j] > corr_threshold:
                        # 两个特征高度相关，删除与目标相关性较低的那个
                        if target_corr.iloc[i] > target_corr.iloc[j]:
                            selected.discard(feature_names[j])
                        else:
                            selected.discard(feature_names[i])
                            break
            
            # 按与目标的相关性排序，取top N
            selected_list = list(selected)
            selected_target_corr = target_corr[selected_list].sort_values(ascending=False)
            self.selected_features_ = selected_target_corr.head(self.n_features).index.tolist()
            self.feature_scores_ = target_corr.to_dict()
            
            logger.debug(f"相关性选择完成: {len(self.selected_features_)}个特征")
            
        except Exception as e:
            logger.error(f"相关性特征选择失败: {e}")
            raise
    
    def _select_by_rfe(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ):
        """递归特征消除"""
        try:
            # 选择基础估计器
            if self.task_type == 'classification':
                estimator = RandomForestClassifier(
                    n_estimators=50,
                    max_depth=10,
                    random_state=42,
                    n_jobs=-1
                )
            else:
                estimator = RandomForestRegressor(
                    n_estimators=50,
                    max_depth=10,
                    random_state=42,
                    n_jobs=-1
                )
            
            # RFE选择
            selector = RFE(
                estimator=estimator,
                n_features_to_select=self.n_features,
                step=1
            )
            selector.fit(X, y)
            
            selected_mask = selector.support_
            self.selected_features_ = [
                name for name, selected in zip(feature_names, selected_mask) if selected
            ]
            
            # 特征排名（数字越小越重要）
            self.feature_scores_ = dict(zip(
                feature_names,
                selector.ranking_
            ))
            
            self.selector_ = selector
            
            logger.debug(f"RFE选择完成: {len(self.selected_features_)}个特征")
            
        except Exception as e:
            logger.error(f"RFE特征选择失败: {e}")
            raise
    
    def _select_by_model(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ):
        """基于模型的特征选择（使用RandomForest）"""
        try:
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
            
            # 按重要性排序，选择top N
            indices = np.argsort(importances)[-self.n_features:]
            self.selected_features_ = [feature_names[i] for i in indices]
            
            self.feature_scores_ = dict(zip(feature_names, importances))
            
            logger.debug(f"模型特征选择完成: {len(self.selected_features_)}个特征")
            
        except Exception as e:
            logger.error(f"模型特征选择失败: {e}")
            raise
    
    def _select_by_mutual_info(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ):
        """基于互信息的特征选择"""
        try:
            # 计算互信息
            if self.task_type == 'classification':
                from sklearn.feature_selection import mutual_info_classif
                mi_scores = mutual_info_classif(X, y, random_state=42)
            else:
                mi_scores = mutual_info_regression(X, y, random_state=42)
            
            # 按互信息排序，选择top N
            indices = np.argsort(mi_scores)[-self.n_features:]
            self.selected_features_ = [feature_names[i] for i in indices]
            
            self.feature_scores_ = dict(zip(feature_names, mi_scores))
            
            logger.debug(f"互信息选择完成: {len(self.selected_features_)}个特征")
            
        except Exception as e:
            logger.error(f"互信息特征选择失败: {e}")
            raise
    
    def _select_by_hybrid(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ):
        """混合特征选择方法（综合多种方法）"""
        try:
            logger.info("使用混合特征选择方法...")
            
            # 1. 首先去除低方差特征
            selector_var = VarianceThreshold(threshold=0.01)
            selector_var.fit(X)
            X_var = selector_var.transform(X)
            features_after_var = [
                name for name, selected in zip(feature_names, selector_var.get_support()) if selected
            ]
            
            logger.debug(f"方差过滤后: {len(features_after_var)}个特征")
            
            # 2. 去除高度相关的特征
            df = pd.DataFrame(X_var, columns=features_after_var)
            corr_matrix = df.corr().abs()
            
            # 计算与目标的相关性
            target_corr = pd.Series(
                [np.corrcoef(X_var[:, i], y)[0, 1] for i in range(X_var.shape[1])],
                index=features_after_var
            ).abs()
            
            # 去除相关性>0.90的特征对
            selected = set(features_after_var)
            for i in range(len(features_after_var)):
                if features_after_var[i] not in selected:
                    continue
                for j in range(i + 1, len(features_after_var)):
                    if features_after_var[j] not in selected:
                        continue
                    if corr_matrix.iloc[i, j] > 0.90:
                        if target_corr.iloc[i] > target_corr.iloc[j]:
                            selected.discard(features_after_var[j])
                        else:
                            selected.discard(features_after_var[i])
                            break
            
            features_after_corr = list(selected)
            logger.debug(f"相关性过滤后: {len(features_after_corr)}个特征")
            
            # 3. 使用RandomForest选择top N
            feature_indices = [feature_names.index(f) for f in features_after_corr]
            X_filtered = X[:, feature_indices]
            
            if self.task_type == 'classification':
                model = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
            else:
                model = RandomForestRegressor(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
            
            model.fit(X_filtered, y)
            importances = model.feature_importances_
            
            # 选择top N
            if len(features_after_corr) > self.n_features:
                top_indices = np.argsort(importances)[-self.n_features:]
                self.selected_features_ = [features_after_corr[i] for i in top_indices]
            else:
                self.selected_features_ = features_after_corr
            
            self.feature_scores_ = dict(zip(features_after_corr, importances))
            
            logger.info(f"混合选择完成: 最终{len(self.selected_features_)}个特征")
            
        except Exception as e:
            logger.error(f"混合特征选择失败: {e}")
            raise
    
    def transform(self, X: np.ndarray, feature_names: List[str]) -> Tuple[np.ndarray, List[str]]:
        """
        转换特征矩阵，只保留选中的特征
        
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
            
            logger.debug(f"特征转换完成: {X.shape[1]} -> {X_selected.shape[1]}")
            return X_selected, self.selected_features_
            
        except Exception as e:
            logger.error(f"特征转换失败: {e}")
            raise
    
    def fit_transform(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: List[str]
    ) -> Tuple[np.ndarray, List[str]]:
        """
        拟合并转换
        
        Args:
            X: 特征矩阵
            y: 目标变量
            feature_names: 特征名称列表
            
        Returns:
            (转换后的特征矩阵, 选中的特征名称列表)
        """
        self.fit(X, y, feature_names)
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
    
    def get_feature_importance_ranking(self, top_n: Optional[int] = None) -> List[Tuple[str, float]]:
        """
        获取特征重要性排名
        
        Args:
            top_n: 返回前N个特征，None则返回全部
            
        Returns:
            [(特征名, 得分), ...]按得分降序排列
        """
        if self.feature_scores_ is None:
            raise ValueError("特征选择器未拟合")
        
        # 对于RFE，排名越小越重要，需要反转
        if self.method == 'rfe':
            sorted_features = sorted(
                self.feature_scores_.items(),
                key=lambda x: x[1]  # 升序
            )
        else:
            sorted_features = sorted(
                self.feature_scores_.items(),
                key=lambda x: x[1],
                reverse=True  # 降序
            )
        
        if top_n is not None:
            sorted_features = sorted_features[:top_n]
        
        return sorted_features


def select_features(
    X: np.ndarray,
    y: np.ndarray,
    feature_names: List[str],
    method: str = 'hybrid',
    n_features: int = 40,
    task_type: str = 'regression'
) -> Tuple[np.ndarray, List[str], Dict[str, float]]:
    """
    便捷函数：选择特征
    
    Args:
        X: 特征矩阵
        y: 目标变量
        feature_names: 特征名称列表
        method: 选择方法
        n_features: 目标特征数量
        task_type: 任务类型
        
    Returns:
        (选择后的特征矩阵, 选中的特征名称, 特征得分字典)
    """
    selector = FeatureSelector(method=method, n_features=n_features, task_type=task_type)
    X_selected, selected_names = selector.fit_transform(X, y, feature_names)
    scores = selector.get_feature_scores()
    
    return X_selected, selected_names, scores

