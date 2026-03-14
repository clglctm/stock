"""
特征交互生成模块
================

生成特征交互项，捕捉特征间的非线性关系：
- 基于特征重要性选择Top特征进行交互
- 生成乘法、比率、差值三类交互特征
- 限制交互特征数量，避免维度爆炸

作者: KNN增强团队
版本: v1.0
创建时间: 2025-01-14
"""

import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
from itertools import combinations

logger = logging.getLogger(__name__)


class FeatureInteractionGenerator:
    """特征交互生成器"""
    
    def __init__(
        self,
        max_interactions: int = 20,
        interaction_types: Optional[List[str]] = None,
        top_features_for_interaction: int = 10
    ):
        """
        初始化特征交互生成器
        
        Args:
            max_interactions: 最大交互特征数量
            interaction_types: 交互类型列表 ['multiply', 'ratio', 'difference']
            top_features_for_interaction: 用于生成交互的Top特征数量
        """
        if interaction_types is None:
            interaction_types = ['multiply', 'ratio', 'difference']
        
        self.max_interactions = max_interactions
        self.interaction_types = interaction_types
        self.top_features_for_interaction = top_features_for_interaction
        self.selected_feature_indices_ = None
        self.selected_feature_names_ = None
        
        logger.info(f"特征交互生成器初始化: max_interactions={max_interactions}, "
                   f"interaction_types={interaction_types}, top_features={top_features_for_interaction}")
    
    def generate_interactions(
        self,
        X: np.ndarray,
        feature_names: List[str],
        feature_importance: Optional[Dict[str, float]] = None
    ) -> Tuple[np.ndarray, List[str]]:
        """
        生成特征交互
        
        Args:
            X: 特征矩阵 (n_samples, n_features)
            feature_names: 特征名称列表
            feature_importance: 特征重要性字典（可选）
            
        Returns:
            (包含交互特征的特征矩阵, 新的特征名称列表)
        """
        try:
            logger.info(f"开始生成特征交互: 原始特征数={len(feature_names)}")
            
            # 选择用于交互的特征
            selected_indices, selected_names = self._select_top_features_for_interaction(
                feature_names, feature_importance
            )
            
            self.selected_feature_indices_ = selected_indices
            self.selected_feature_names_ = selected_names
            
            # 生成交互特征
            interaction_features, interaction_names = self._create_interaction_features(
                X, feature_names, selected_indices, selected_names
            )
            
            # 合并原始特征和交互特征
            X_combined = np.hstack([X, interaction_features])
            combined_names = feature_names + interaction_names
            
            logger.info(f"特征交互生成完成: 新增{len(interaction_names)}个交互特征, "
                       f"总特征数={len(combined_names)}")
            
            return X_combined, combined_names
            
        except Exception as e:
            logger.error(f"生成特征交互失败: {e}")
            # 降级：返回原始特征
            logger.warning("特征交互生成失败，返回原始特征")
            return X, feature_names
    
    def _select_top_features_for_interaction(
        self,
        feature_names: List[str],
        feature_importance: Optional[Dict[str, float]] = None
    ) -> Tuple[List[int], List[str]]:
        """
        选择用于交互的Top特征
        
        Args:
            feature_names: 特征名称列表
            feature_importance: 特征重要性字典
            
        Returns:
            (选中的特征索引列表, 选中的特征名称列表)
        """
        try:
            n_features = len(feature_names)
            top_n = min(self.top_features_for_interaction, n_features)
            
            if feature_importance:
                # 根据重要性排序
                sorted_features = sorted(
                    feature_importance.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:top_n]
                selected_names = [name for name, _ in sorted_features]
            else:
                # 如果没有重要性信息，选择前N个特征
                selected_names = feature_names[:top_n]
            
            # 获取索引
            selected_indices = [feature_names.index(name) for name in selected_names]
            
            logger.debug(f"选择了{len(selected_indices)}个特征用于交互: {selected_names[:5]}...")
            
            return selected_indices, selected_names
            
        except Exception as e:
            logger.error(f"选择交互特征失败: {e}")
            # 降级：选择前N个特征
            top_n = min(self.top_features_for_interaction, len(feature_names))
            return list(range(top_n)), feature_names[:top_n]
    
    def _create_interaction_features(
        self,
        X: np.ndarray,
        feature_names: List[str],
        selected_indices: List[int],
        selected_names: List[str]
    ) -> Tuple[np.ndarray, List[str]]:
        """
        创建交互特征
        
        Args:
            X: 特征矩阵
            feature_names: 特征名称列表
            selected_indices: 选中的特征索引
            selected_names: 选中的特征名称
            
        Returns:
            (交互特征矩阵, 交互特征名称列表)
        """
        try:
            interaction_features_list = []
            interaction_names_list = []
            
            # 生成特征对组合
            feature_pairs = list(combinations(range(len(selected_indices)), 2))
            
            # 限制组合数量
            max_pairs = min(len(feature_pairs), self.max_interactions // len(self.interaction_types))
            
            for i, (idx1, idx2) in enumerate(feature_pairs[:max_pairs]):
                feat_idx1 = selected_indices[idx1]
                feat_idx2 = selected_indices[idx2]
                feat_name1 = selected_names[idx1]
                feat_name2 = selected_names[idx2]
                
                feat1 = X[:, feat_idx1]
                feat2 = X[:, feat_idx2]
                
                # 避免除零和无效值
                feat1_safe = np.where(np.abs(feat1) < 1e-10, 1e-10, feat1)
                feat2_safe = np.where(np.abs(feat2) < 1e-10, 1e-10, feat2)
                
                # 生成不同类型的交互特征
                if 'multiply' in self.interaction_types:
                    multiply_feat = feat1 * feat2
                    interaction_features_list.append(multiply_feat.reshape(-1, 1))
                    interaction_names_list.append(f"{feat_name1}_x_{feat_name2}")
                
                if 'ratio' in self.interaction_types:
                    ratio_feat = feat1_safe / feat2_safe
                    # 处理无穷大和NaN
                    ratio_feat = np.where(np.isfinite(ratio_feat), ratio_feat, 0)
                    interaction_features_list.append(ratio_feat.reshape(-1, 1))
                    interaction_names_list.append(f"{feat_name1}_div_{feat_name2}")
                
                if 'difference' in self.interaction_types:
                    diff_feat = feat1 - feat2
                    interaction_features_list.append(diff_feat.reshape(-1, 1))
                    interaction_names_list.append(f"{feat_name1}_diff_{feat_name2}")
                
                # 如果已达到最大交互特征数，停止
                if len(interaction_names_list) >= self.max_interactions:
                    break
            
            if not interaction_features_list:
                logger.warning("未生成任何交互特征")
                return np.array([]).reshape(X.shape[0], 0), []
            
            # 合并所有交互特征
            interaction_features = np.hstack(interaction_features_list)
            
            # 处理无效值
            interaction_features = np.where(np.isfinite(interaction_features), interaction_features, 0)
            
            logger.debug(f"生成了{len(interaction_names_list)}个交互特征")
            
            return interaction_features, interaction_names_list
            
        except Exception as e:
            logger.error(f"创建交互特征失败: {e}")
            return np.array([]).reshape(X.shape[0], 0), []

