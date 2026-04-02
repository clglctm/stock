"""LSTM/GRU 模型配置"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class LSTMConfig:
    """LSTM 模型配置

     Attributes:
        input_size: 输入特征维度
        hidden_size: 隐藏层维度 (默认 64)
        num_layers: LSTM 层数 (默认 2)
        dropout: Dropout 比率 (默认 0.2)
        bidirectional: 是否双向 LSTM (默认 False，单向)
        sequence_length: 序列长度 (默认 60 天)
        predict_days: 预测天数列表 (默认 [1, 3, 5])
        learning_rate: 学习率 (默认 0.001)
        weight_decay: 权重衰减 (默认 1e-5)
        batch_size: 训练 batch size (默认 32)
        max_epochs: 最大训练轮数 (默认 100)
        early_stopping_patience: 早停耐心值 (默认 10)
        min_delta: 早停最小改善阈值 (默认 1e-4)
    """
    # 模型结构
    input_size: int = 13  # 特征维度
    hidden_size: int = 64  # 轻量化配置
    num_layers: int = 2
    dropout: float = 0.2
    bidirectional: bool = False  # 单向 LSTM

    # 数据配置
    sequence_length: int = 60  # 60 天历史数据
    predict_days: List[int] = field(default_factory=lambda: [1, 3, 5])

    # 训练配置
    learning_rate: float = 0.001
    weight_decay: float = 1e-5
    batch_size: int = 32
    max_epochs: int = 100
    early_stopping_patience: int = 10
    min_delta: float = 1e-4

    # 优化器配置
    beta1: float = 0.9
    beta2: float = 0.999

    def __post_init__(self):
        """验证配置"""
        if self.hidden_size <= 0:
            raise ValueError("hidden_size 必须大于 0")
        if self.num_layers <= 0:
            raise ValueError("num_layers 必须大于 0")
        if self.sequence_length <= 0:
            raise ValueError("sequence_length 必须大于 0")
        if not self.predict_days:
            raise ValueError("predict_days 不能为空")


@dataclass
class GRUConfig:
    """GRU 模型配置（轻量化版本）

    GRU 相比 LSTM 参数更少，训练更快，适合批量预测场景。

    Attributes:
        input_size: 输入特征维度
        hidden_size: 隐藏层维度 (默认 64，轻量化)
        num_layers: GRU 层数 (默认 1)
        dropout: Dropout 比率 (默认 0.1)
        sequence_length: 序列长度 (默认 60 天)
        predict_days: 预测天数列表 (默认 [1, 3, 5])
        learning_rate: 学习率 (默认 0.001)
        batch_size: 训练 batch size (默认 64，更大批量)
        max_epochs: 最大训练轮数 (默认 50)
        early_stopping_patience: 早停耐心值 (默认 7)
    """
    # 模型结构 - 更轻量化
    input_size: int = 13  # 特征维度
    hidden_size: int = 64  # 轻量化配置
    num_layers: int = 1  # GRU 通常 1 层即可
    dropout: float = 0.1

    # 数据配置
    sequence_length: int = 60  # 60 天历史数据
    predict_days: List[int] = field(default_factory=lambda: [1, 3, 5])

    # 训练配置 - 更快收敛
    learning_rate: float = 0.001
    weight_decay: float = 1e-5
    batch_size: int = 64  # GRU 可以使用更大 batch
    max_epochs: int = 50  # GRU 收敛更快
    early_stopping_patience: int = 7
    min_delta: float = 1e-4

    # 优化器配置
    beta1: float = 0.9
    beta2: float = 0.999

    def __post_init__(self):
        """验证配置"""
        if self.hidden_size <= 0:
            raise ValueError("hidden_size 必须大于 0")
        if self.num_layers <= 0:
            raise ValueError("num_layers 必须大于 0")
        if self.sequence_length <= 0:
            raise ValueError("sequence_length 必须大于 0")
        if not self.predict_days:
            raise ValueError("predict_days 不能为空")
