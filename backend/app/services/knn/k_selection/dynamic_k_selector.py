"""
动态K值选择模块
================

根据市场状态、特征维度等因素动态选择最优K值：
- 市场状态感知的K值调整
- 特征维度与样本数的关系考虑
- 交叉验证优化K值

作者: KNN增强团队
版本: v1.0
创建时间: 2025-01-14
"""

import numpy as np
import logging
from typing import Dict, Any, Optional, Tuple
from sklearn.model_selection import TimeSeriesSplit
from sklearn.neighbors import KNeighborsRegressor, KNeighborsClassifier

logger = logging.getLogger(__name__)


class DynamicKSelector:
    """动态K值选择器"""
    
    def __init__(
        self,
        min_k: int = 5,
        max_k: int = 25,
        market_state_aware: bool = True,
        task_type: str = 'regression'
    ):
        """
        初始化动态K值选择器
        
        Args:
            min_k: 最小K值
            max_k: 最大K值
            market_state_aware: 是否考虑市场状态
            task_type: 任务类型 'regression' 或 'classification'
        """
        self.min_k = min_k
        self.max_k = max_k
        self.market_state_aware = market_state_aware
        self.task_type = task_type
        
        logger.info(f"动态K值选择器初始化: min_k={min_k}, max_k={max_k}, "
                   f"market_state_aware={market_state_aware}, task_type={task_type}")
    
    def select_k(
        self,
        X: np.ndarray,
        y: np.ndarray,
        market_state: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        选择最优K值
        
        Args:
            X: 特征矩阵 (n_samples, n_features)
            y: 目标变量 (n_samples,)
            market_state: 市场状态字典（可选）
            
        Returns:
            最优K值
        """
        try:
            n_samples, n_features = X.shape
            
            logger.info(f"开始动态K值选择: 样本数={n_samples}, 特征数={n_features}")
            
            # 计算基础K值范围
            base_k_range = self._calculate_base_k_range(n_samples, n_features)
            
            # 根据市场状态调整K值范围
            if self.market_state_aware and market_state:
                adjusted_k_range = self._adjust_k_by_market_state(
                    base_k_range, market_state
                )
            else:
                adjusted_k_range = base_k_range
            
            # 使用交叉验证优化K值
            optimal_k = self._optimize_k_with_cv(
                X, y, adjusted_k_range
            )
            
            logger.info(f"动态K值选择完成: 最优K值={optimal_k}")
            
            return optimal_k
            
        except Exception as e:
            logger.error(f"动态K值选择失败: {e}")
            # 降级：返回默认K值
            default_k = (self.min_k + self.max_k) // 2
            logger.warning(f"使用默认K值: {default_k}")
            return default_k
    
    def _calculate_base_k_range(
        self,
        n_samples: int,
        n_features: int
    ) -> Tuple[int, int]:
        """
        计算基础K值范围
        
        考虑特征维度与样本数的关系
        
        Args:
            n_samples: 样本数
            n_features: 特征数
            
        Returns:
            (min_k, max_k)
        """
        try:
            # 基础范围
            min_k = max(self.min_k, 3)
            max_k = min(self.max_k, n_samples - 1)
            
            # 根据特征维度调整
            # 特征维度高时，K值应相应增大
            if n_features > 30:
                # 高维空间，增加K值
                min_k = max(min_k, int(np.sqrt(n_samples)))
                max_k = min(max_k, int(n_samples * 0.3))
            elif n_features < 10:
                # 低维空间，可以使用较小K值
                min_k = max(min_k, 3)
                max_k = min(max_k, int(n_samples * 0.2))
            
            # 确保范围合理
            min_k = max(3, min(min_k, max_k - 1))
            max_k = max(min_k + 1, min(max_k, n_samples - 1))
            
            logger.debug(f"基础K值范围: ({min_k}, {max_k})")
            
            return min_k, max_k
            
        except Exception as e:
            logger.warning(f"计算基础K值范围失败: {e}")
            return self.min_k, self.max_k
    
    def _adjust_k_by_market_state(
        self,
        base_k_range: Tuple[int, int],
        market_state: Dict[str, Any]
    ) -> Tuple[int, int]:
        """
        根据市场状态调整K值范围
        
        Args:
            base_k_range: 基础K值范围
            market_state: 市场状态字典
            
        Returns:
            调整后的K值范围
        """
        try:
            min_k, max_k = base_k_range
            state = market_state.get('state', 'transition')
            volatility = market_state.get('volatility', 0.02)
            trend_strength = market_state.get('trend_strength', 0.5)
            
            # 根据市场状态调整
            if state == 'trending':
                # 趋势市场：使用较大K值（平滑噪声）
                adjustment = 0.2  # 增加20%
                min_k = int(min_k * (1 + adjustment))
                max_k = int(max_k * (1 + adjustment))
                logger.debug("趋势市场：增加K值范围")
                
            elif state == 'ranging':
                # 震荡市场：使用较小K值（捕捉局部模式）
                adjustment = 0.2  # 减少20%
                min_k = max(3, int(min_k * (1 - adjustment)))
                max_k = max(min_k + 1, int(max_k * (1 - adjustment)))
                logger.debug("震荡市场：减少K值范围")
                
            # 根据波动率微调
            if volatility > 0.03:
                # 高波动：进一步减少K值
                min_k = max(3, int(min_k * 0.9))
                max_k = max(min_k + 1, int(max_k * 0.9))
                logger.debug("高波动率：减少K值")
            
            # 确保范围合理
            min_k = max(3, min_k)
            max_k = max(min_k + 1, min(max_k, base_k_range[1] * 2))
            
            logger.debug(f"调整后K值范围: ({min_k}, {max_k})")
            
            return min_k, max_k
            
        except Exception as e:
            logger.warning(f"根据市场状态调整K值失败: {e}")
            return base_k_range
    
    def _optimize_k_with_cv(
        self,
        X: np.ndarray,
        y: np.ndarray,
        k_range: Tuple[int, int]
    ) -> int:
        """
        使用交叉验证优化K值
        
        Args:
            X: 特征矩阵
            y: 目标变量
            k_range: K值范围
            
        Returns:
            最优K值
        """
        try:
            min_k, max_k = k_range
            n_samples = len(X)
            
            # 如果样本数太少，直接返回默认值
            if n_samples < 20:
                return (min_k + max_k) // 2
            
            # 时间序列交叉验证
            n_splits = min(5, n_samples // 10)  # 根据样本数调整折数
            if n_splits < 2:
                n_splits = 2
            
            tscv = TimeSeriesSplit(n_splits=n_splits)
            
            best_k = min_k
            best_score = float('-inf')
            
            # 遍历K值范围
            for k in range(min_k, min(max_k + 1, n_samples)):
                scores = []
                
                for train_idx, val_idx in tscv.split(X):
                    X_train, X_val = X[train_idx], X[val_idx]
                    y_train, y_val = y[train_idx], y[val_idx]
                    
                    # 确保K值不超过训练样本数
                    train_k = min(k, len(X_train))
                    
                    # 训练模型
                    if self.task_type == 'classification':
                        model = KNeighborsClassifier(
                            n_neighbors=train_k,
                            weights='distance'
                        )
                        model.fit(X_train, y_train)
                        score = model.score(X_val, y_val)
                    else:
                        model = KNeighborsRegressor(
                            n_neighbors=train_k,
                            weights='distance'
                        )
                        model.fit(X_train, y_train)
                        score = model.score(X_val, y_val)
                    
                    scores.append(score)
                
                avg_score = np.mean(scores)
                
                if avg_score > best_score:
                    best_score = avg_score
                    best_k = k
            
            logger.debug(f"交叉验证完成: 最优K={best_k}, 最佳得分={best_score:.4f}")
            
            return best_k
            
        except Exception as e:
            logger.error(f"交叉验证优化K值失败: {e}")
            # 降级：返回范围中点
            return (min_k + max_k) // 2

