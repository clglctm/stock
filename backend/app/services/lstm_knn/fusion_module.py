"""
LSTM-KNN融合模块
实现智能融合机制，包括门控融合和动态权重分配
"""

from __future__ import annotations

import logging
from typing import Optional, Tuple

import numpy as np
import torch
import torch.nn as nn

logger = logging.getLogger(__name__)


class GatedFusionModule(nn.Module):
    """门控融合模块，动态决定LSTM和KNN的权重"""

    def __init__(
        self,
        lstm_dim: int,
        knn_dim: int,
        hidden_dim: int = 64,
    ):
        super().__init__()
        self.lstm_dim = lstm_dim
        self.knn_dim = knn_dim
        self.hidden_dim = hidden_dim

        # 门控网络
        self.gate_net = nn.Sequential(
            nn.Linear(lstm_dim + knn_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 2),
            nn.Softmax(dim=-1),
        )

    def forward(
        self,
        lstm_features: torch.Tensor,
        knn_features: torch.Tensor,
        market_volatility: Optional[float] = None,
    ) -> torch.Tensor:
        """
        融合LSTM和KNN特征

        Args:
            lstm_features: LSTM特征 [batch_size, lstm_dim]
            knn_features: KNN特征 [batch_size, knn_dim]
            market_volatility: 市场波动率（可选）

        Returns:
            融合后的特征 [batch_size, lstm_dim] 或 [batch_size, knn_dim]
        """
        # 拼接特征
        combined = torch.cat([lstm_features, knn_features], dim=-1)

        # 计算门控权重
        gate_weights = self.gate_net(combined)  # [batch_size, 2]

        # 如果提供了市场波动率，可以调整权重
        if market_volatility is not None:
            # 高波动率时更信任KNN，低波动率时更信任LSTM
            volatility_factor = torch.tensor(
                [[market_volatility, 1.0 - market_volatility]], device=gate_weights.device
            )
            gate_weights = gate_weights * volatility_factor
            gate_weights = gate_weights / (gate_weights.sum(dim=-1, keepdim=True) + 1e-10)

        # 加权融合
        lstm_weight = gate_weights[:, 0:1]
        knn_weight = gate_weights[:, 1:2]

        # 确保维度匹配
        if lstm_features.shape[-1] == knn_features.shape[-1]:
            fused = lstm_weight * lstm_features + knn_weight * knn_features
        else:
            # 如果维度不匹配，只使用权重较大的那个
            if lstm_weight.mean() > knn_weight.mean():
                fused = lstm_features
            else:
                fused = knn_features

        return fused


def compute_dynamic_weights(
    lstm_prediction: float,
    knn_prediction: float,
    market_volatility: float,
    volatility_threshold: float = 0.02,
) -> Tuple[float, float]:
    """
    根据市场波动率动态计算融合权重

    Args:
        lstm_prediction: LSTM预测值
        knn_prediction: KNN预测值
        market_volatility: 市场波动率（标准差）
        volatility_threshold: 波动率阈值

    Returns:
        (lstm_weight, knn_weight) 权重元组
    """
    if market_volatility < volatility_threshold:
        # 低波动率：更信任LSTM（捕捉长期趋势）
        lstm_weight = 0.7
        knn_weight = 0.3
    else:
        # 高波动率：更信任KNN（捕捉局部模式）
        lstm_weight = 0.3
        knn_weight = 0.7

    # 归一化
    total = lstm_weight + knn_weight
    return lstm_weight / total, knn_weight / total


def apply_residual_correction(
    base_prediction: float,
    residual_model: Optional[Any],
    features: np.ndarray,
) -> float:
    """
    应用残差修正

    Args:
        base_prediction: 基础预测值
        residual_model: 残差修正模型（可选）
        features: 特征数组

    Returns:
        修正后的预测值
    """
    if residual_model is None:
        return base_prediction

    try:
        residual = residual_model.predict(features.reshape(1, -1))[0]
        corrected_prediction = base_prediction + residual
        return float(corrected_prediction)
    except Exception as e:
        logger.warning(f"残差修正失败: {e}，使用原始预测")
        return base_prediction

