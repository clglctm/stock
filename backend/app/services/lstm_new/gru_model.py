"""GRU 模型定义 - 轻量化单向 GRU

GRU (Gated Recurrent Unit) 相比 LSTM 的优势:
- 参数更少，训练更快
- 内存占用更低
- 适合批量预测场景
"""

import torch
import torch.nn as nn
from typing import Dict, Optional


class GRUPredictor(nn.Module):
    """单向 GRU 预测模型

    架构设计:
    输入 -> GRU -> Dropout -> 全连接层 -> 输出

    特点:
    - 单向 GRU: 只利用历史信息，符合时间序列因果性
    - 轻量化：hidden_size=64, num_layers=1
    - 多头输出：支持 1/3/5 天多周期预测
    """

    def __init__(
        self,
        input_size: int = 13,
        hidden_size: int = 64,
        num_layers: int = 1,
        dropout: float = 0.1,
        num_outputs: int = 5,
    ):
        """初始化 GRU 模型

        Args:
            input_size: 输入特征维度 (默认 13: OHLCV+ 技术指标)
            hidden_size: 隐藏层维度 (默认 64，轻量化)
            num_layers: GRU 层数 (默认 1)
            dropout: Dropout 比率 (默认 0.1)
            num_outputs: 输出维度，对应预测天数 (默认 5 天：1,2,3,4,5)
        """
        super().__init__()

        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.num_outputs = num_outputs

        # GRU 层 - 单向
        self.gru = nn.GRU(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
            bidirectional=False,
        )

        # Dropout 层
        self.dropout = nn.Dropout(dropout)

        # 全连接层 - 多层感知机
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_size // 2, hidden_size // 4),
            nn.ReLU(),
            nn.Linear(hidden_size // 4, num_outputs),
        )

    def forward(
        self,
        x: torch.Tensor,
        hidden: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """前向传播

        Args:
            x: 输入张量，形状 (batch_size, seq_len, input_size)
            hidden: 初始隐藏状态，形状 (num_layers, batch_size, hidden_size)

        Returns:
            预测输出，形状 (batch_size, num_outputs)
        """
        output, hidden = self.gru(x, hidden)
        last_output = output[:, -1, :]
        last_output = self.dropout(last_output)
        prediction = self.fc(last_output)
        return prediction

    def predict(
        self,
        x: torch.Tensor,
        device: Optional[torch.device] = None,
    ) -> Dict[str, torch.Tensor]:
        """推理预测

        Args:
            x: 输入张量，形状 (batch_size, seq_len, input_size)
            device: 计算设备

        Returns:
            预测结果字典
        """
        self.eval()

        if device is not None:
            x = x.to(device)

        with torch.no_grad():
            output = self.forward(x)

        return {
            "day_1": output[:, 0],
            "day_2": output[:, 1],
            "day_3": output[:, 2],
            "day_4": output[:, 3],
            "day_5": output[:, 4],
        }


class LSTMClassifier(nn.Module):
    """LSTM 分类模型 - 用于市场状态分类"""

    def __init__(
        self,
        input_size: int = 13,
        hidden_size: int = 32,
        num_layers: int = 1,
        num_classes: int = 3,
    ):
        super().__init__()

        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=False,
        )

        self.fc = nn.Sequential(
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        output, (hidden, cell) = self.lstm(x)
        last_output = output[:, -1, :]
        return self.fc(last_output)


def create_gru_model(
    input_size: int = 13,
    hidden_size: int = 64,
    num_layers: int = 1,
    dropout: float = 0.1,
    num_outputs: int = 5,
) -> GRUPredictor:
    """创建 GRU 模型的工厂函数"""
    model = GRUPredictor(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        dropout=dropout,
        num_outputs=num_outputs,
    )

    # 权重初始化
    for name, param in model.named_parameters():
        if "weight_ih" in name:
            nn.init.xavier_uniform_(param.data)
        elif "weight_hh" in name:
            nn.init.orthogonal_(param.data)
        elif "bias" in name:
            param.data.fill_(0)

    return model
