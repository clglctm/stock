"""LSTM 预测系统 (v8.0 Phase 3 模型量化版)

纯 LSTM/GRU 深度学习预测系统，独立于 KNN 算法。

核心组件:
- gru_model: 轻量化 GRU 预测模型
- lstm_model: LSTM 预测模型
- data_loader: 数据加载器（批量预加载）
- feature_engineering: 增量特征工程
- trainer: 训练器（早停 + 动态 epoch，支持迁移学习）
- predictor: 预测器（支持 INT8 量化推理）
- stock_clustering: 股票聚类分组 (Phase 2)
- group_trainer: 分组训练器 (Phase 2)
- transfer_learning: 迁移学习器 (v6.0 新增)
- quantization: 模型量化器 (v8.0 Phase 3 新增)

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

Phase 2 分组训练:
    ```python
    from app.services.lstm_new import create_group_trainer, StockClustering

    # 创建分组训练器
    trainer, clustering = create_group_trainer(db)

    # 获取聚类统计
    stats = clustering.get_cluster_stats()

    # 执行分组训练
    results = await trainer.train_all_groups(max_concurrent_groups=4)
    ```

v6.0 迁移学习:
    ```python
    from app.services.lstm_new import LSTMTransferLearner, load_industry_weights

    # 创建迁移学习器
    learner = LSTMTransferLearner()

    # 加载行业预训练权重
    weights = load_industry_weights("food_beverage", "/path/to/industry/models")

    # 个股微调
    result = learner.finetune_stock(stock_code, industry, train_data, config)
    ```

v8.0 模型量化:
    ```python
    from app.services.lstm_new import (
        DynamicQuantizer,
        QuantizationPreset,
        quantize_model,
    )

    # 创建模型
    model = create_gru_model(...)

    # 动态量化 (速度提升 3-4 倍)
    quantized_model, result = quantize_model(model, preset=QuantizationPreset.FAST)

    # 保存量化模型
    from app.services.lstm_new import save_quantized_model
    save_quantized_model(quantized_model, "model_int8.pt", metadata)

    # 加载量化模型
    from app.services.lstm_new import LSTMPredictor
    predictor = LSTMPredictor(model_path="model_int8.pt")
    ```
"""

from .config import LSTMConfig, GRUConfig
from .gru_model import GRUPredictor, LSTMClassifier, create_gru_model
from .data_loader import LSTMDataLoader, StockDataBatch, create_dataloader
from .feature_engineering import FeatureEngineer, create_feature_engineer
from .trainer import LSTMTrainer, EarlyStopping, create_trainer, load_industry_weights, finetune_with_pretrained_weights
from .predictor import LSTMPredictor, PredictionResult, create_predictor
from .stock_clustering import StockClustering, StockCluster, create_stock_clustering
from .group_trainer import GroupTrainer, GroupTrainingResult, create_group_trainer, GroupTrainerFactory
from .transfer_learning import (
    LSTMTransferLearner,
    TransferLearningConfig,
    IndustryClassifier,
    get_transfer_learner,
    initialize_transfer_learner,
    SW_INDUSTRIES_LEVEL1,
)
from .quantization import (
    QuantizationPreset,
    QuantizationConfig,
    QuantizationResult,
    DynamicQuantizer,
    StaticQuantizer,
    QuantizationAwareTrainer,
    quantize_model,
    save_quantized_model,
    is_quantized_model,
)
# 知识蒸馏模块 (待实现)
# from .knowledge_distillation import (
#     DistillationConfig,
#     DistillationMetrics,
#     StudentGRU,
#     KnowledgeDistillationLoss,
#     KnowledgeDistillationTrainer,
#     KnowledgeDistillationFactory,
#     create_distillation_trainer,
#     load_distilled_student,
#     get_distillation_api_router,
# )

__all__ = [
    # 配置
    "LSTMConfig",
    "GRUConfig",
    "TransferLearningConfig",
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
    "load_industry_weights",
    "finetune_with_pretrained_weights",
    # 预测器
    "LSTMPredictor",
    "PredictionResult",
    "create_predictor",
    # Phase 2: 股票聚类
    "StockClustering",
    "StockCluster",
    "create_stock_clustering",
    # Phase 2: 分组训练
    "GroupTrainer",
    "GroupTrainingResult",
    "create_group_trainer",
    "GroupTrainerFactory",
    # v6.0: 迁移学习
    "LSTMTransferLearner",
    "IndustryClassifier",
    "get_transfer_learner",
    "initialize_transfer_learner",
    "SW_INDUSTRIES_LEVEL1",
    # v8.0: 模型量化 (Phase 3)
    "QuantizationPreset",
    "QuantizationConfig",
    "QuantizationResult",
    "DynamicQuantizer",
    "StaticQuantizer",
    "QuantizationAwareTrainer",
    "quantize_model",
    "save_quantized_model",
    "is_quantized_model",
]

__version__ = "8.0.0"  # v8.0: 添加模型量化 (INT8) 功能
