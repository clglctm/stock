"""LSTM 预测系统

纯 LSTM/GRU 深度学习预测系统，独立于 KNN 算法。

核心组件:
- gru_model: 轻量化 GRU 预测模型
- lstm_model: LSTM 预测模型
- data_loader: 数据加载器（批量预加载）
- feature_engineering: 增量特征工程
- trainer: 训练器（早停 + 动态 epoch）
- predictor: 预测器

使用示例:
    ```python
    from app.services.lstm_new import create_gru_model, LSTMDataLoader

    # 创建模型
    model = create_gru_model(input_size=13, hidden_size=64)

    # 创建数据加载器
    dataloader = LSTMDataLoader(sequence_length=60)

    # 加载数据
    batch = dataloader.load_stock_data(db, "000001")
    ```
"""

from .config import LSTMConfig, GRUConfig
from .gru_model import GRUPredictor, LSTMClassifier, create_gru_model
from .data_loader import LSTMDataLoader, StockDataBatch, create_dataloader
from .feature_engineering import FeatureEngineer, create_feature_engineer
from .trainer import LSTMTrainer, EarlyStopping, create_trainer
from .predictor import LSTMPredictor, PredictionResult, create_predictor

__all__ = [
    # 配置
    "LSTMConfig",
    "GRUConfig",
    # 模型
    "GRUPredictor",
    "LSTMClassifier",
    "create_gru_model",
    # 数据加载
    "LSTMDataLoader",
    "StockDataBatch",
    "create_dataloader",
    # 特征工程
    "FeatureEngineer",
    "create_feature_engineer",
    # 训练器
    "LSTMTrainer",
    "EarlyStopping",
    "create_trainer",
    # 预测器
    "LSTMPredictor",
    "PredictionResult",
    "create_predictor",
]

__version__ = "1.0.0"
