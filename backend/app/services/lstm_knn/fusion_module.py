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
import torch.nn.functional as F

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


class AdaptiveFusionModule(nn.Module):
    """
    增强版自适应融合模块

    不仅考虑市场波动率，还考虑：
    1. LSTM和KNN的特征相似度
    2. 预测一致性指标
    3. 预测置信度（KNN邻居一致性）
    4. 相对预测置信度
    """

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

        # 多因素门控网络（4个额外特征 + 原始特征）
        extra_features_dim = 4  # 波动率、一致性、相似度、置信度
        input_dim = lstm_dim + knn_dim + extra_features_dim

        self.gate_net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, 2),
            nn.Softmax(dim=-1)
        )

    def forward(
        self,
        lstm_features: torch.Tensor,
        knn_features: torch.Tensor,
        lstm_pred: torch.Tensor,
        knn_pred: torch.Tensor,
        market_volatility: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        增强版融合逻辑

        Args:
            lstm_features: LSTM特征 [batch_size, lstm_dim]
            knn_features: KNN特征 [batch_size, knn_dim]
            lstm_pred: LSTM预测值 [batch_size, 1]
            knn_pred: KNN预测值 [batch_size, 1]
            market_volatility: 市场波动率 [batch_size, 1]

        Returns:
            (lstm_weight, knn_weight) 权重元组 [batch_size, 2]
        """
        batch_size = lstm_features.shape[0]

        # 1. 预测一致性指标（符号是否一致）
        pred_consistency = (torch.sign(lstm_pred) == torch.sign(knn_pred)).float()

        # 2. 特征相似度（余弦相似度）
        # 归一化特征
        lstm_norm = F.normalize(lstm_features, p=2, dim=-1)
        knn_norm = F.normalize(knn_features, p=2, dim=-1)

        # 计算余弦相似度
        feature_similarity = F.cosine_similarity(
            lstm_norm.unsqueeze(1),
            knn_norm.unsqueeze(0),
            dim=-1
        ).squeeze(-1)  # [batch_size]

        # 3. 相对预测置信度（两个模型预测值的相对大小）
        # 避免除以零
        abs_lstm = torch.abs(lstm_pred)
        abs_knn = torch.abs(knn_pred)
        relative_confidence = abs_lstm / (abs_knn + 1e-10)

        # 4. 组合额外特征
        extra_features = torch.cat([
            market_volatility,          # 市场波动率
            pred_consistency,          # 预测一致性
            feature_similarity,         # 特征相似度
            relative_confidence,        # 相对置信度
        ], dim=-1)  # [batch_size, 4]

        # 5. 拼接所有特征
        combined = torch.cat([lstm_features, knn_features, extra_features], dim=-1)

        # 6. 计算门控权重
        gate_weights = self.gate_net(combined)  # [batch_size, 2]

        # 7. 提取LSTM和KNN的权重
        lstm_weight = gate_weights[:, 0:1]
        knn_weight = gate_weights[:, 1:2]

        return lstm_weight, knn_weight


def compute_adaptive_weights_enhanced(
    lstm_prediction: np.ndarray,
    knn_prediction: np.ndarray,
    market_volatility: float,
    prediction_std: Optional[float] = None,
    volatility_threshold: float = 0.02,
) -> Tuple[float, float]:
    """
    增强版动态权重计算

    新增因素：
    1. 预测值的方差（不确定性）
    2. 历史准确率（如果有）

    Args:
        lstm_prediction: LSTM预测值
        knn_prediction: KNN预测值
        market_volatility: 市场波动率
        prediction_std: 预测值的标准差（不确定性）
        volatility_threshold: 波动率阈值

    Returns:
        (lstm_weight, knn_weight) 权重元组
    """
    # 基于波动率的基准权重
    if market_volatility < volatility_threshold:
        # 低波动率：更信任LSTM（捕捉长期趋势）
        base_lstm_weight = 0.7
        base_knn_weight = 0.3
    else:
        # 高波动率：更信任KNN（捕捉局部模式）
        base_lstm_weight = 0.3
        base_knn_weight = 0.7

    # 如果有预测不确定性，进行调整
    if prediction_std is not None and prediction_std > 0.01:
        # 高不确定性时，倾向使用更稳健的模型
        # 假设LSTM更稳健
        uncertainty_factor = min(1.5, prediction_std / 0.01)
        base_lstm_weight *= (1.0 + uncertainty_factor * 0.2)
        base_knn_weight *= (1.0 - uncertainty_factor * 0.1)

    # 预测一致性调整
    if np.sign(lstm_prediction) == np.sign(knn_prediction):
        # 方向一致，增强权重较大的模型
        consistency_boost = 0.1
    else:
        # 方向不一致，降低差异较大的模型权重
        consistency_boost = -0.05

    # 应用一致性调整
    lstm_weight = base_lstm_weight + consistency_boost if base_lstm_weight > base_knn_weight else base_lstm_weight
    knn_weight = base_knn_weight + consistency_boost if base_knn_weight > base_lstm_weight else base_knn_weight

    # 归一化
    total = lstm_weight + knn_weight
    return max(0.1, lstm_weight / total), max(0.1, knn_weight / total)

