"""
自适应距离选择模块
==================

根据预测上下文（预测天数、特征类型、市场状态）选择最优距离度量：
- 短期预测：使用DTW距离（捕捉短期模式）
- 长期预测：使用欧氏距离（整体相似性）
- 方向预测：使用余弦相似度（方向一致性）

作者: KNN增强团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class AdaptiveDistanceSelector:
    """自适应距离选择器"""
    
    def __init__(self, prediction_days: int = 3):
        """
        初始化自适应距离选择器
        
        Args:
            prediction_days: 预测天数
        """
        self.prediction_days = prediction_days
        logger.info(f"自适应距离选择器初始化: prediction_days={prediction_days}")
    
    def select_distance_metric(
        self,
        prediction_context: Dict[str, Any]
    ) -> str:
        """
        选择距离度量
        
        Args:
            prediction_context: 预测上下文字典，包含：
                - prediction_days: 预测天数
                - feature_types: 特征类型列表（可选）
                - market_state: 市场状态（可选）
                - prediction_type: 预测类型（'price'或'direction'）
                
        Returns:
            距离度量名称
        """
        try:
            prediction_days = prediction_context.get('prediction_days', self.prediction_days)
            prediction_type = prediction_context.get('prediction_type', 'price')
            market_state = prediction_context.get('market_state')
            feature_types = prediction_context.get('feature_types', [])
            
            # 根据预测类型选择
            if prediction_type == 'direction':
                # 方向预测：优先使用余弦相似度
                metric = self._select_by_prediction_horizon(prediction_days)
                if metric != 'cosine':
                    logger.debug("方向预测：使用余弦相似度")
                    return 'cosine'
            
            # 根据预测天数选择
            metric = self._select_by_prediction_horizon(prediction_days)
            
            # 根据市场状态微调
            if market_state:
                metric = self._adjust_by_market_state(metric, market_state)
            
            # 根据特征类型微调
            if feature_types:
                metric = self._adjust_by_feature_type(metric, feature_types)
            
            logger.debug(f"选择距离度量: {metric}")
            
            return metric
            
        except Exception as e:
            logger.error(f"选择距离度量失败: {e}")
            return 'euclidean'  # 默认欧氏距离
    
    def _select_by_prediction_horizon(self, prediction_days: int) -> str:
        """
        根据预测天数选择距离度量
        
        Args:
            prediction_days: 预测天数
            
        Returns:
            距离度量名称
        """
        if prediction_days <= 1:
            # 短期预测：使用DTW距离（捕捉短期模式）
            return 'dtw'
        elif prediction_days <= 3:
            # 中期预测：优先DTW，备选欧氏距离
            return 'dtw'
        else:
            # 长期预测：使用欧氏距离（整体相似性）
            return 'euclidean'
    
    def _adjust_by_market_state(
        self,
        current_metric: str,
        market_state: Dict[str, Any]
    ) -> str:
        """
        根据市场状态调整距离度量
        
        Args:
            current_metric: 当前距离度量
            market_state: 市场状态字典
            
        Returns:
            调整后的距离度量
        """
        state = market_state.get('state', 'transition')
        
        if state == 'ranging':
            # 震荡市场：DTW更适合捕捉局部模式
            if current_metric == 'euclidean':
                return 'dtw'
        elif state == 'trending':
            # 趋势市场：欧氏距离更适合捕捉整体趋势
            if current_metric == 'dtw':
                return 'euclidean'
        
        return current_metric
    
    def _adjust_by_feature_type(
        self,
        current_metric: str,
        feature_types: List[str]
    ) -> str:
        """
        根据特征类型调整距离度量
        
        Args:
            current_metric: 当前距离度量
            feature_types: 特征类型列表
            
        Returns:
            调整后的距离度量
        """
        # 如果主要是时序特征，优先使用DTW
        if any('time' in ft.lower() or 'lag' in ft.lower() or 'rolling' in ft.lower() 
               for ft in feature_types):
            if current_metric == 'euclidean':
                return 'dtw'
        
        # 如果主要是技术指标，可以使用马氏距离
        if any('rsi' in ft.lower() or 'macd' in ft.lower() or 'boll' in ft.lower() 
               for ft in feature_types):
            # 保持当前度量，马氏距离作为备选
            pass
        
        return current_metric
    
    def get_recommended_metrics(
        self,
        prediction_context: Dict[str, Any]
    ) -> List[str]:
        """
        获取推荐的距离度量列表（按优先级排序）
        
        Args:
            prediction_context: 预测上下文
            
        Returns:
            距离度量列表
        """
        primary = self.select_distance_metric(prediction_context)
        
        # 构建推荐列表
        recommendations = [primary]
        
        # 添加备选度量
        if primary == 'dtw':
            recommendations.extend(['euclidean', 'cosine'])
        elif primary == 'euclidean':
            recommendations.extend(['dtw', 'mahalanobis'])
        elif primary == 'cosine':
            recommendations.extend(['euclidean', 'dtw'])
        else:
            recommendations.extend(['euclidean', 'dtw', 'cosine'])
        
        # 去重
        return list(dict.fromkeys(recommendations))

