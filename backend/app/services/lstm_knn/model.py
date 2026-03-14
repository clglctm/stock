"""
PyTorch LSTM模型定义
"""

from __future__ import annotations

from typing import Optional

import torch
import torch.nn as nn
import torch.nn.functional as F


class AttentionLayer(nn.Module):
    """Attention机制层，用于关注时间序列中的关键时间点"""

    def __init__(self, hidden_size: int, attention_dim: Optional[int] = None):
        super().__init__()
        self.hidden_size = hidden_size
        self.attention_dim = attention_dim or hidden_size

        # 注意力权重计算网络
        self.attention_net = nn.Sequential(
            nn.Linear(self.hidden_size, self.attention_dim),
            nn.Tanh(),
            nn.Linear(self.attention_dim, 1),
        )

    def forward(self, lstm_output: torch.Tensor) -> torch.Tensor:
        """
        Args:
            lstm_output: [batch_size, seq_len, hidden_size]
        Returns:
            attended_features: [batch_size, hidden_size]
        """
        # 计算注意力权重 [batch_size, seq_len, 1]
        attention_weights = self.attention_net(lstm_output)
        attention_weights = F.softmax(attention_weights, dim=1)

        # 加权求和 [batch_size, hidden_size]
        attended_features = torch.sum(attention_weights * lstm_output, dim=1)
        return attended_features


class StockLSTM(nn.Module):
    """增强的多层LSTM用于提取时间序列特征，支持双向LSTM和Attention机制"""

    def __init__(
        self,
        input_size: int,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.1,
        use_bidirectional: bool = False,
        use_attention: bool = False,
        attention_dim: Optional[int] = None,
    ):
        super().__init__()
        self.hidden_size = hidden_size
        self.use_bidirectional = use_bidirectional
        self.use_attention = use_attention

        # 双向LSTM的输出维度是hidden_size * 2
        lstm_output_size = hidden_size * 2 if use_bidirectional else hidden_size

        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
            bidirectional=use_bidirectional,
        )

        # Attention层（如果启用）
        if use_attention:
            self.attention = AttentionLayer(lstm_output_size, attention_dim)
        else:
            self.attention = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: [batch_size, seq_len, input_size]
        Returns:
            features: [batch_size, hidden_size] 或 [batch_size, hidden_size * 2]
        """
        output, _ = self.lstm(x)

        if self.use_attention:
            # 使用Attention机制加权所有时间步
            features = self.attention(output)
        else:
            # 向后兼容：获取最后一个时间步的隐藏状态
            features = output[:, -1, :]

        return features

