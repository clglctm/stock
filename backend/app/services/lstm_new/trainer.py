"""LSTM 预测系统训练器 (v6.0 迁移学习版)

功能:
- 早停机制（Early Stopping）
- 动态 epoch 调整
- 学习率调度
- 训练进度追踪
- 模型保存/加载
- 迁移学习支持（Phase2 优化）
  - 加载行业预训练权重
  - 部分权重加载（冻结/微调策略）
  - 学习率差异化设置

v6.0 优化：
- 支持行业预训练权重加载
- 支持参数冻结策略
- 微调时自动降低学习率
- 目标：建模速度提升 3-5 倍
"""

import logging
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset, random_split
from torch.optim.lr_scheduler import ReduceLROnPlateau

from .gru_model import GRUPredictor, AttentionGRUPredictor, create_gru_model
from .config import GRUConfig

logger = logging.getLogger(__name__)


class EarlyStopping:
    """早停机制（v5.0 速度优化版 - 1 小时内完成 5191 支股票）"""

    def __init__(
        self,
        patience: int = 8,  # v5.0 速度优化：15→8，加快训练速度
        min_delta: float = 1e-4,
        restore_best: bool = True,
    ):
        self.patience = patience
        self.min_delta = min_delta
        self.restore_best = restore_best

        self.counter = 0
        self.best_loss = None
        self.best_weights = None
        self.should_stop = False

    def __call__(self, val_loss: float, model: nn.Module) -> bool:
        """检查是否应该早停"""
        if self.best_loss is None:
            self.best_loss = val_loss
            self.best_weights = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            return False

        if val_loss < self.best_loss - self.min_delta:
            self.best_loss = val_loss
            self.counter = 0
            if self.restore_best:
                self.best_weights = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            return False
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.should_stop = True
                logger.info("早停触发：%d 个 epoch 无改善", self.counter)
                return True
            return False

    def restore_best_weights(self, model: nn.Module):
        """恢复最佳模型权重"""
        if self.best_weights is not None:
            model.load_state_dict(self.best_weights)
            logger.info("已恢复最佳模型权重")


class LSTMTrainer:
    """LSTM/GRU/Attention-GRU 模型训练器（v6.0 迁移学习版）

    支持迁移学习功能：
    - 加载行业预训练权重进行微调
    - 参数冻结策略（冻结底层，微调顶层）
    - 差异化学习率设置
    """

    def __init__(
        self,
        model: nn.Module,
        config: GRUConfig,
        device: Optional[torch.device] = None,
        model_save_dir: Optional[str] = None,
        industry_weights: Optional[Dict[str, torch.Tensor]] = None,
        freeze_layers: int = 0,
        is_finetuning: bool = False,
    ):
        self.model = model
        self.config = config
        self.is_finetuning = is_finetuning

        # 自动选择设备
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = device

        self.model.to(self.device)

        # 迁移学习：加载行业预训练权重
        if industry_weights is not None:
            logger.info("加载行业预训练权重进行微调")
            self._load_pretrained_weights(industry_weights)

        # 迁移学习：参数冻结策略
        if freeze_layers > 0:
            logger.info("冻结前 %d 层参数", freeze_layers)
            self._freeze_layers(freeze_layers)

        # 优化器
        finetune_lr = config.learning_rate * 0.1 if is_finetuning else config.learning_rate
        logger.info("使用学习率：%s (微调：%s)", finetune_lr, is_finetuning)

        self.optimizer = torch.optim.Adam(
            model.parameters(),
            lr=finetune_lr,
            weight_decay=config.weight_decay,
            betas=(config.beta1, config.beta2),
        )

        # 损失函数
        self.criterion = nn.MSELoss()

        # 学习率调度器
        self.scheduler = ReduceLROnPlateau(
            self.optimizer,
            mode="min",
            factor=0.5,
            patience=5,
            min_lr=1e-6,
        )

        # 早停
        self.early_stopping = EarlyStopping(
            patience=config.early_stopping_patience,
            min_delta=config.min_delta,
        )

        # 模型保存目录
        self.model_save_dir = model_save_dir or "/Users/chenli/Desktop/AI 编程/股票分析/backend/models/lstm"
        os.makedirs(self.model_save_dir, exist_ok=True)

        # 训练历史
        self.history: Dict[str, List[float]] = {
            "train_loss": [],
            "val_loss": [],
            "learning_rate": [],
        }

        # 模型类型检测
        self.is_attention_model = isinstance(model, AttentionGRUPredictor)
        model_type = "Attention-GRU" if self.is_attention_model else "GRU"
        logger.info("LSTMTrainer 初始化完成，设备：%s, 模型类型：%s, 微调：%s",
                   self.device, model_type, "是" if is_finetuning else "否")

    def _load_pretrained_weights(self, pretrained_weights: Dict[str, torch.Tensor]) -> None:
        """
        加载预训练权重（部分加载，只加载匹配的层）

        Args:
            pretrained_weights: 预训练模型权重字典
        """
        model_dict = self.model.state_dict()

        # 筛选匹配的权重
        matched_weights = {}
        skipped_weights = []

        for name, param in pretrained_weights.items():
            if name in model_dict:
                if param.shape == model_dict[name].shape:
                    matched_weights[name] = param
                else:
                    skipped_weights.append((name, param.shape, model_dict[name].shape))
            else:
                skipped_weights.append((name, None, None))

        # 更新模型权重
        model_dict.update(matched_weights)
        self.model.load_state_dict(model_dict)

        logger.info("加载预训练权重：%d/%d 个参数匹配 (%d 个跳过)",
                   len(matched_weights), len(pretrained_weights), len(skipped_weights))

        if skipped_weights:
            logger.debug("跳过的权重：%s", skipped_weights[:5])  # 只显示前 5 个

    def _freeze_layers(self, num_layers: int) -> None:
        """
        冻结指定数量的层（不更新参数）

        冻结策略：
        1. GRU 层的权重
        2. 注意力层的部分权重
        3. 保留全连接层可训练

        Args:
            num_layers: 冻结的层数
        """
        frozen_count = 0

        for name, param in self.model.named_parameters():
            # 根据层名判断是否冻结
            if num_layers >= 1 and "gru." in name:
                param.requires_grad = False
                frozen_count += 1
            elif num_layers >= 2 and "attention." in name:
                param.requires_grad = False
                frozen_count += 1

        logger.info("冻结 %d 个参数层", frozen_count)

    def get_trainable_parameters(self) -> int:
        """获取可训练参数数量"""
        return sum(p.numel() for p in self.model.parameters() if p.requires_grad)

    def get_total_parameters(self) -> int:
        """获取总参数数量"""
        return sum(p.numel() for p in self.model.parameters())

    def train(
        self,
        train_loader: DataLoader,
        val_loader: Optional[DataLoader] = None,
        epochs: Optional[int] = None,
        verbose: bool = True,
    ) -> Dict[str, List[float]]:
        """训练模型"""
        max_epochs = epochs or self.config.max_epochs
        logger.info("开始训练：最大 %d 个 epoch", max_epochs)

        for epoch in range(max_epochs):
            # 训练阶段
            train_loss = self._train_epoch(train_loader)
            self.history["train_loss"].append(train_loss)

            # 验证阶段
            val_loss = None
            if val_loader is not None:
                val_loss = self._validate_epoch(val_loader)
                self.history["val_loss"].append(val_loss)

                # 学习率调度
                self.scheduler.step(val_loss)

                # 早停检查
                if self.early_stopping(val_loss, self.model):
                    logger.info("第 %d 个 epoch 触发早停", epoch + 1)
                    break

            # 记录学习率
            current_lr = self.optimizer.param_groups[0]["lr"]
            self.history["learning_rate"].append(current_lr)

            # 进度日志
            if verbose and (epoch + 1) % 5 == 0:
                msg = f"Epoch {epoch + 1}/{max_epochs}, Train Loss: {train_loss:.6f}"
                if val_loss is not None:
                    msg += f", Val Loss: {val_loss:.6f}"
                msg += f", LR: {current_lr:.6f}"
                logger.info(msg)

        # 恢复最佳权重
        if val_loader is not None:
            self.early_stopping.restore_best_weights(self.model)

        logger.info("训练完成")
        return self.history

    def _train_epoch(self, train_loader: DataLoader) -> float:
        """单个训练 epoch"""
        self.model.train()
        total_loss = 0.0
        num_batches = 0

        for batch_features, batch_labels in train_loader:
            batch_features = batch_features.to(self.device)
            batch_labels = batch_labels.to(self.device)

            self.optimizer.zero_grad()
            outputs = self.model(batch_features)
            loss = self.criterion(outputs, batch_labels)
            loss.backward()

            # 梯度裁剪
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)

            self.optimizer.step()

            total_loss += loss.item()
            num_batches += 1

        return total_loss / num_batches if num_batches > 0 else 0.0

    def _validate_epoch(self, val_loader: DataLoader) -> float:
        """单个验证 epoch"""
        self.model.eval()
        total_loss = 0.0
        num_batches = 0

        with torch.no_grad():
            for batch_features, batch_labels in val_loader:
                batch_features = batch_features.to(self.device)
                batch_labels = batch_labels.to(self.device)

                outputs = self.model(batch_features)
                loss = self.criterion(outputs, batch_labels)

                total_loss += loss.item()
                num_batches += 1

        return total_loss / num_batches if num_batches > 0 else 0.0

    def save_model(
        self,
        stock_code: str,
        metrics: Optional[Dict[str, float]] = None,
    ) -> str:
        """保存模型"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_type = "attn_gru" if self.is_attention_model else "gru"
        model_filename = f"model_{model_type}_{stock_code}_{timestamp}.pt"
        model_path = os.path.join(self.model_save_dir, model_filename)

        torch.save(
            {
                "model_state_dict": self.model.state_dict(),
                "optimizer_state_dict": self.optimizer.state_dict(),
                "config": {
                    "input_size": self.config.input_size,
                    "hidden_size": self.config.hidden_size,
                    "num_layers": self.config.num_layers,
                    "dropout": self.config.dropout,
                    "sequence_length": self.config.sequence_length,
                    "predict_days": self.config.predict_days,
                    "use_attention": self.config.use_attention,
                    "attention_dim": self.config.attention_dim,
                    "model_type": model_type,
                },
                "metrics": metrics or {},
                "history": self.history,
            },
            model_path,
        )

        logger.info("模型已保存至：%s", model_path)
        return model_path

    def load_model(self, model_path: str) -> Dict[str, Any]:
        """加载模型"""
        checkpoint = torch.load(model_path, map_location=self.device)

        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.optimizer.load_state_dict(checkpoint.get("optimizer_state_dict", {}))

        logger.info("模型已从 %s 加载", model_path)
        return checkpoint

    @staticmethod
    def create_dataloaders(
        features: np.ndarray,
        labels: np.ndarray,
        sequence_length: int,
        batch_size: int = 32,
        val_split: float = 0.2,
    ) -> Tuple[DataLoader, Optional[DataLoader]]:
        """创建训练和验证数据加载器"""
        X, y = [], []
        for i in range(len(features) - sequence_length):
            X.append(features[i : i + sequence_length])
            y.append(labels[i + sequence_length - 1] if i + sequence_length - 1 < len(labels) else labels[-1])

        X = np.array(X)
        y = np.array(y)

        X_tensor = torch.FloatTensor(X)
        y_tensor = torch.FloatTensor(y)

        dataset = TensorDataset(X_tensor, y_tensor)

        if val_split > 0 and len(dataset) > 10:
            val_size = int(len(dataset) * val_split)
            train_size = len(dataset) - val_size
            train_dataset, val_dataset = random_split(dataset, [train_size, val_size])

            train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
            val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)

            return train_loader, val_loader
        else:
            train_loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
            return train_loader, None


def create_trainer(
    model: nn.Module,
    config: GRUConfig,
    device: Optional[torch.device] = None,
    model_save_dir: Optional[str] = None,
    industry_weights: Optional[Dict[str, torch.Tensor]] = None,
    freeze_layers: int = 0,
    is_finetuning: bool = False,
) -> LSTMTrainer:
    """
    创建训练器的工厂函数（v6.0 支持迁移学习）

    Args:
        model: 模型实例
        config: GRU 配置
        device: 计算设备
        model_save_dir: 模型保存目录
        industry_weights: 行业预训练权重（迁移学习）
        freeze_layers: 冻结层数（迁移学习）
        is_finetuning: 是否为微调模式

    Returns:
        LSTMTrainer 实例
    """
    return LSTMTrainer(
        model=model,
        config=config,
        device=device,
        model_save_dir=model_save_dir,
        industry_weights=industry_weights,
        freeze_layers=freeze_layers,
        is_finetuning=is_finetuning,
    )


# ============== 迁移学习快捷函数 ==============

def load_industry_weights(industry_id: str, industry_model_root: str) -> Optional[Dict[str, torch.Tensor]]:
    """
    加载行业预训练权重的快捷函数

    Args:
        industry_id: 行业 ID
        industry_model_root: 行业模型存储目录

    Returns:
        模型权重字典，如果不存在则返回 None
    """
    if not os.path.exists(industry_model_root):
        return None

    # 查找最新的行业模型
    pattern = f"industry_{industry_id}_"
    model_files = [f for f in os.listdir(industry_model_root)
                   if f.startswith(pattern) and f.endswith(".pt")]

    if not model_files:
        logger.info("未找到行业 %s 的预训练模型", industry_id)
        return None

    # 选择最新的模型文件
    latest_model = sorted(model_files)[-1]
    model_path = os.path.join(industry_model_root, latest_model)

    logger.info("加载行业预训练模型：%s", model_path)

    checkpoint = torch.load(model_path, map_location="cpu")
    return checkpoint.get("model_state_dict")


def finetune_with_pretrained_weights(
    model: nn.Module,
    train_data: Tuple[np.ndarray, np.ndarray],
    config: GRUConfig,
    industry_weights: Optional[Dict[str, torch.Tensor]] = None,
    device: Optional[torch.device] = None,
    finetune_epochs: int = 10,
    finetune_lr: float = 0.0001,
) -> Dict[str, Any]:
    """
    使用预训练权重进行微调的快捷函数

    Args:
        model: 模型实例
        train_data: 训练数据 (features, labels)
        config: GRU 配置
        industry_weights: 行业预训练权重
        device: 计算设备
        finetune_epochs: 微调轮次
        finetune_lr: 微调学习率

    Returns:
        训练结果字典
    """
    features, labels = train_data

    # 创建数据加载器
    train_loader, val_loader = LSTMTrainer.create_dataloaders(
        features,
        labels,
        sequence_length=config.sequence_length,
        batch_size=64,
        val_split=0.15,
    )

    # 创建训练器（微调模式）
    trainer = LSTMTrainer(
        model=model,
        config=config,
        device=device,
        industry_weights=industry_weights,
        freeze_layers=0,
        is_finetuning=True,
    )

    # 设置微调学习率
    for param_group in trainer.optimizer.param_groups:
        param_group["lr"] = finetune_lr

    # 训练
    history = trainer.train(
        train_loader=train_loader,
        val_loader=val_loader,
        epochs=finetune_epochs,
        verbose=False,
    )

    return {
        "success": True,
        "history": history,
        "used_pretrain": industry_weights is not None,
    }
