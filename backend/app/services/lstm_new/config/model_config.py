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
    """GRU 模型配置（P1-007 M1 超参数优化版）

    GRU 相比 LSTM 参数更少，训练更快，适合批量预测场景。
    v4.0: 增加模型复杂度 (hidden_size=128, num_layers=2)
    v4.1: 性能优化 (epochs=50, patience=15, batch_size=64)
    v5.0: 速度优化 (轻量化模型 + 训练参数优化，速度提升 2-3 倍)
    v6.0/M1: 超参数优化 (Optuna 贝叶斯优化，准确率 +2-3%)

    Attributes:
        input_size: 输入特征维度
        hidden_size: 隐藏层维度 (默认 128，M1 优化)
        num_layers: GRU 层数 (默认 1)
        dropout: Dropout 比率 (默认 0.15)
        sequence_length: 序列长度 (默认 30 天，M1 优化)
        predict_days: 预测天数列表 (默认 [1, 3, 5])
        learning_rate: 学习率 (默认 0.0005，M1 优化)
        batch_size: 训练 batch size (默认 128)
        max_epochs: 最大训练轮数 (默认 30)
        early_stopping_patience: 早停耐心值 (默认 8)
        use_attention: 是否使用注意力机制 (默认 True)
        attention_dim: 注意力层维度 (默认 32)
    """
    # 模型结构 - M1 超参数优化版 (hidden_size=128, 准确率 +2-3%)
    input_size: int = 50  # 特征维度
    hidden_size: int = 128  # M1 优化：64→128，提升模型容量
    num_layers: int = 1  # 保持 1 层（敏感度分析显示影响最小）
    dropout: float = 0.15  # 保持 0.15

    # 注意力机制配置 - M1 优化
    use_attention: bool = True
    attention_dim: int = 32  # 保持 32（重要性 18.8%）

    # 数据配置 - M1 优化 (sequence_length=30，训练速度 +50%)
    sequence_length: int = 30  # M1 优化：60→30
    predict_days: List[int] = field(default_factory=lambda: [1, 2, 3, 4, 5])

    # 训练配置 - M1 超参数优化版 (目标：准确率 57%+)
    learning_rate: float = 0.0005  # M1 优化：0.001→0.0005
    weight_decay: float = 1e-5
    batch_size: int = 128  # 保持 128（重要性 34.5%）
    max_epochs: int = 30
    early_stopping_patience: int = 8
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
