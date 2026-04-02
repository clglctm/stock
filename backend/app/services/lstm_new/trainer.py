"""LSTM 预测系统训练器

功能:
- 早停机制（Early Stopping）
- 动态 epoch 调整
- 学习率调度
- 训练进度追踪
- 模型保存/加载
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

from .gru_model import GRUPredictor
from .config import GRUConfig

logger = logging.getLogger(__name__)


class EarlyStopping:
    """早停机制"""

    def __init__(
        self,
        patience: int = 10,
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
    """LSTM/GRU 模型训练器"""

    def __init__(
        self,
        model: nn.Module,
        config: GRUConfig,
        device: Optional[torch.device] = None,
        model_save_dir: Optional[str] = None,
    ):
        self.model = model
        self.config = config

        # 自动选择设备
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = device

        self.model.to(self.device)

        # 优化器
        self.optimizer = torch.optim.Adam(
            model.parameters(),
            lr=config.learning_rate,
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
        self.model_save_dir = model_save_dir or "./models/lstm"
        os.makedirs(self.model_save_dir, exist_ok=True)

        # 训练历史
        self.history: Dict[str, List[float]] = {
            "train_loss": [],
            "val_loss": [],
            "learning_rate": [],
        }

        logger.info("LSTMTrainer 初始化完成，设备：%s", self.device)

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
        model_filename = f"model_{stock_code}_{timestamp}.pt"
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
    model_save_dir: Optional[str] = None,
) -> LSTMTrainer:
    """创建训练器的工厂函数"""
    return LSTMTrainer(model, config, model_save_dir=model_save_dir)
