"""
Dueling DQN 网络架构
==================
实现 Dueling DQN 自定义网络结构，分离状态价值 (V) 和优势函数 (A)

优势：
- 更准确地估计状态价值
- 提升策略学习效果
- 预期准确率提升 +5-10%

作者：股票分析大师团队
版本：v1.0 (阶段二优化)
创建时间：2026-04-01
"""

import logging
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Any, Optional, Tuple

logger = logging.getLogger(__name__)


class DuelingDQN(nn.Module):
    """
    Dueling DQN 网络架构

    网络结构：
    1. 特征提取层 (共享)
    2. 价值流 (Value Stream) - 估计状态价值 V(s)
    3. 优势流 (Advantage Stream) - 估计动作优势 A(s,a)
    4. 聚合层 - 合并 V 和 A 得到 Q 值
    """

    def __init__(
        self,
        state_dim: int,
        action_dim: int,
        hidden_dim: int = 128,
        num_layers: int = 2,
        dropout: float = 0.3,
        use_layer_norm: bool = True,
        activation: str = 'gelu'
    ):
        """
        初始化 Dueling DQN 网络

        Args:
            state_dim: 状态维度
            action_dim: 动作空间大小
            hidden_dim: 隐藏层维度
            num_layers: 网络层数
            dropout: Dropout 比率
            use_layer_norm: 是否使用 LayerNorm
            activation: 激活函数 ('relu' | 'gelu')
        """
        super(DuelingDQN, self).__init__()

        self.state_dim = state_dim
        self.action_dim = action_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # 激活函数选择
        if activation == 'gelu':
            self.activation = nn.GELU()
        else:
            self.activation = nn.ReLU()

        # 特征提取层 (共享)
        feature_layers = []
        input_dim = state_dim

        for i in range(num_layers):
            feature_layers.append(nn.Linear(input_dim, hidden_dim))
            if use_layer_norm:
                feature_layers.append(nn.LayerNorm(hidden_dim))
            feature_layers.append(self.activation)
            feature_layers.append(nn.Dropout(dropout))
            input_dim = hidden_dim

        self.feature_extractor = nn.Sequential(*feature_layers)

        # 价值流 (Value Stream) - 估计 V(s)
        value_layers = [
            nn.Linear(hidden_dim, hidden_dim // 2),
            self.activation,
            nn.Linear(hidden_dim // 2, 1)
        ]
        self.value_stream = nn.Sequential(*value_layers)

        # 优势流 (Advantage Stream) - 估计 A(s,a)
        advantage_layers = [
            nn.Linear(hidden_dim, hidden_dim // 2),
            self.activation,
            nn.Linear(hidden_dim // 2, action_dim)
        ]
        self.advantage_stream = nn.Sequential(*advantage_layers)

        # 初始化权重
        self._init_weights()

        logger.info(
            f"Dueling DQN 网络初始化完成："
            f"state_dim={state_dim}, action_dim={action_dim}, "
            f"hidden_dim={hidden_dim}, num_layers={num_layers}"
        )

    def _init_weights(self):
        """初始化网络权重 (Xavier 初始化)"""
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """
        前向传播

        Args:
            state: 状态张量 [batch_size, state_dim]

        Returns:
            Q 值张量 [batch_size, action_dim]
        """
        features = self.feature_extractor(state)
        value = self.value_stream(features)
        advantage = self.advantage_stream(features)
        q_values = value + (advantage - advantage.mean(dim=1, keepdim=True))

        return q_values

    def get_q_values(self, state: torch.Tensor) -> torch.Tensor:
        """获取 Q 值（用于预测）"""
        self.eval()
        with torch.no_grad():
            return self.forward(state)

    def get_action(self, state: torch.Tensor, epsilon: float = 0.0) -> int:
        """
        选择动作 (epsilon-greedy 策略)

        Args:
            state: 状态张量 [1, state_dim]
            epsilon: 探索概率

        Returns:
            选择的动作
        """
        if torch.rand(1).item() < epsilon:
            return torch.randint(0, self.action_dim, (1,)).item()
        else:
            self.eval()
            with torch.no_grad():
                q_values = self.forward(state)
                return torch.argmax(q_values, dim=1).item()


def create_dueling_dqn(
    state_dim: int,
    action_dim: int,
    config: Optional[Dict[str, Any]] = None
) -> DuelingDQN:
    """
    创建 Dueling DQN 网络的工厂函数

    Args:
        state_dim: 状态维度
        action_dim: 动作空间大小
        config: 配置字典

    Returns:
        DuelingDQN 实例
    """
    if config is None:
        config = {}

    return DuelingDQN(
        state_dim=state_dim,
        action_dim=action_dim,
        hidden_dim=config.get('dueling_hidden_dim', 128),
        num_layers=config.get('dueling_layers', 2),
        dropout=config.get('dropout', 0.3),
        use_layer_norm=config.get('layer_norm', True),
        activation=config.get('activation', 'gelu')
    )


logger.info("Dueling DQN 模块加载完成")
