"""
LSTM训练器（包含验证与早停机制）
"""

from __future__ import annotations

import copy
import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim

from app.services.lstm_knn.model import StockLSTM

logger = logging.getLogger(__name__)


@dataclass
class TrainingMetrics:
    rmse: Optional[float]
    mae: Optional[float]
    direction_accuracy: Optional[float]


class DirectionLoss(nn.Module):
    """方向性损失函数，对方向预测错误给予更高惩罚"""

    def __init__(self, weight: float = 1.0, margin: float = 0.1):
        super().__init__()
        self.weight = weight
        self.margin = margin

    def forward(self, predictions: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        计算方向性损失
        Args:
            predictions: [batch_size, output_dim]
            targets: [batch_size, output_dim]
        Returns:
            loss: 标量
        """
        pred_sign = torch.sign(predictions)
        target_sign = torch.sign(targets)

        # 方向错误的情况
        direction_error = (pred_sign != target_sign).float()

        # 对于方向错误的样本，增加惩罚
        # 使用预测值和目标值的绝对差值作为基础，方向错误时乘以惩罚系数
        abs_diff = torch.abs(predictions - targets)
        direction_penalty = 1.0 + self.weight * direction_error

        loss = torch.mean(abs_diff * direction_penalty)

        return loss


class HybridLoss(nn.Module):
    """混合损失函数，结合MSE和方向性损失"""

    def __init__(
        self,
        mse_weight: float = 0.7,
        direction_weight: float = 0.3,
        direction_margin: float = 0.1,
    ):
        super().__init__()
        self.mse_weight = mse_weight
        self.direction_weight = direction_weight
        self.mse_loss = nn.MSELoss()
        self.direction_loss = DirectionLoss(weight=1.0, margin=direction_margin)

    def forward(self, predictions: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        计算混合损失
        Args:
            predictions: [batch_size, output_dim]
            targets: [batch_size, output_dim]
        Returns:
            loss: 标量
        """
        mse = self.mse_loss(predictions, targets)
        direction = self.direction_loss(predictions, targets)

        total_loss = self.mse_weight * mse + self.direction_weight * direction
        return total_loss


@dataclass
class TrainingResult:
    """训练结果"""

    duration_seconds: int
    train_metrics: TrainingMetrics
    val_metrics: Optional[TrainingMetrics]
    model_state_dict: Dict[str, torch.Tensor]
    encoded_features: np.ndarray
    train_size: int
    val_size: int
    loss_history: List[float]
    val_loss_history: List[float]
    resolved_lstm_params: Dict[str, Any]


class LstmKnnTrainer:
    """
    带时间序列验证支持的 LSTM 训练器。
    提供可配置的网络结构、早停与梯度裁剪。
    """

    def __init__(self, device: Optional[str] = None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")

    def train(
        self,
        feature_tensor: torch.Tensor,
        target_tensor: torch.Tensor,
        lstm_params: Dict[str, int],
    ) -> TrainingResult:
        """
        训练LSTM模型并返回隐藏层特征及训练/验证指标。
        """
        if feature_tensor.ndim != 3:
            raise ValueError("feature_tensor 维度需为 [样本, 时间步, 特征数]")
        if feature_tensor.shape[0] != target_tensor.shape[0]:
            raise ValueError("特征与目标样本数不一致")

        total_samples = feature_tensor.shape[0]
        if total_samples < 10:
            raise ValueError("有效样本不足，无法训练LSTM模型")

        input_size = feature_tensor.shape[-1]
        if target_tensor.ndim == 1:
            target_tensor = target_tensor.unsqueeze(-1)
        elif target_tensor.ndim != 2:
            raise ValueError("target_tensor 维度需为 [样本, 输出维度]")
        output_dim = target_tensor.shape[-1]
        hidden_size = int(lstm_params.get("hidden_size", 128))
        num_layers = int(lstm_params.get("num_layers", 2))
        dropout = float(lstm_params.get("dropout", 0.2))
        epochs = int(lstm_params.get("epochs", 30))
        learning_rate = float(lstm_params.get("learning_rate", 5e-4))
        batch_size = int(lstm_params.get("batch_size", 64))
        validation_ratio = float(lstm_params.get("validation_ratio", 0.2))
        min_validation_samples = int(lstm_params.get("min_validation_samples", 80))
        patience = int(lstm_params.get("early_stopping_patience", 5))
        gradient_clip = float(lstm_params.get("gradient_clip", 1.0))
        min_delta = float(lstm_params.get("early_stopping_min_delta", 1e-4))

        # 新增参数：损失函数类型和权重
        loss_type = lstm_params.get("loss_type", "mse")
        mse_weight = float(lstm_params.get("mse_weight", 0.7))
        direction_weight = float(lstm_params.get("direction_weight", 0.3))
        direction_margin = float(lstm_params.get("direction_margin", 0.1))

        # 新增参数：LSTM架构增强
        use_bidirectional = bool(lstm_params.get("use_bidirectional", False))
        use_attention = bool(lstm_params.get("use_attention", False))
        attention_dim = lstm_params.get("attention_dim")

        # 新增参数：学习率调度
        warmup_epochs = int(lstm_params.get("warmup_epochs", 3))
        use_lr_scheduler = bool(lstm_params.get("use_lr_scheduler", True))
        scheduler_type = lstm_params.get("scheduler_type", "cosine")

        # 新增参数：早停指标
        early_stopping_metric = lstm_params.get("early_stopping_metric", "loss")

        val_size = int(max(validation_ratio * total_samples, min_validation_samples))
        val_size = min(val_size, total_samples // 2)
        if val_size < min_validation_samples:
            val_size = 0

        train_size = total_samples - val_size
        if train_size < 10:
            raise ValueError("训练样本不足，无法建立模型")

        feature_tensor = feature_tensor.to(self.device)
        target_tensor = target_tensor.to(self.device)

        train_features = feature_tensor[:train_size]
        train_targets = target_tensor[:train_size]
        val_features = feature_tensor[train_size:] if val_size > 0 else None
        val_targets = target_tensor[train_size:] if val_size > 0 else None

        # 计算LSTM输出维度（考虑双向）
        lstm_output_size = hidden_size * 2 if use_bidirectional else hidden_size

        model = StockLSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout,
            use_bidirectional=use_bidirectional,
            use_attention=use_attention,
            attention_dim=attention_dim,
        ).to(self.device)

        # 选择损失函数
        if loss_type == "hybrid":
            criterion = HybridLoss(
                mse_weight=mse_weight,
                direction_weight=direction_weight,
                direction_margin=direction_margin,
            )
        elif loss_type == "direction_only":
            criterion = DirectionLoss(weight=1.0, margin=direction_margin)
        else:
            criterion = nn.MSELoss()

        head = nn.Linear(lstm_output_size, output_dim).to(self.device)
        optimizer = optim.Adam(
            list(model.parameters()) + list(head.parameters()),
            lr=learning_rate,
        )

        # 学习率调度器
        scheduler = None
        if use_lr_scheduler:
            if scheduler_type == "cosine":
                scheduler = optim.lr_scheduler.CosineAnnealingLR(
                    optimizer, T_max=epochs, eta_min=learning_rate * 0.01
                )
            elif scheduler_type == "step":
                scheduler = optim.lr_scheduler.StepLR(
                    optimizer, step_size=epochs // 3, gamma=0.5
                )
            elif scheduler_type == "plateau":
                scheduler = optim.lr_scheduler.ReduceLROnPlateau(
                    optimizer, mode="min", factor=0.5, patience=patience // 2
                )

        best_state = copy.deepcopy(model.state_dict())
        best_head_state = copy.deepcopy(head.state_dict())
        best_val_loss = float("inf")
        best_val_direction_acc = 0.0
        epochs_no_improve = 0

        loss_history: List[float] = []
        val_history: List[float] = []
        direction_acc_history: List[float] = []

        start = time.time()
        for epoch in range(max(epochs, 1)):
            # 学习率预热
            if epoch < warmup_epochs and use_lr_scheduler:
                warmup_lr = learning_rate * (epoch + 1) / warmup_epochs
                for param_group in optimizer.param_groups:
                    param_group["lr"] = warmup_lr
            model.train()
            head.train()
            epoch_losses: List[float] = []

            for batch_start in range(0, train_size, batch_size):
                batch_end = min(batch_start + batch_size, train_size)
                batch_features = train_features[batch_start:batch_end]
                batch_targets = train_targets[batch_start:batch_end]

                optimizer.zero_grad()
                outputs = model(batch_features)
                predictions = head(outputs)
                loss = criterion(predictions, batch_targets)
                loss.backward()

                if gradient_clip > 0:
                    torch.nn.utils.clip_grad_norm_(model.parameters(), gradient_clip)
                    torch.nn.utils.clip_grad_norm_(head.parameters(), gradient_clip)

                optimizer.step()
                epoch_losses.append(loss.item())

            train_loss = float(np.mean(epoch_losses)) if epoch_losses else float("nan")
            loss_history.append(train_loss)

            # 更新学习率（预热期后）
            if epoch >= warmup_epochs and scheduler is not None:
                if scheduler_type == "plateau" and val_size > 0:
                    # ReduceLROnPlateau需要验证损失
                    val_loss_temp = self._evaluate(model, head, criterion, val_features, val_targets)
                    scheduler.step(val_loss_temp)
                elif scheduler_type != "plateau":
                    scheduler.step()

            if val_size > 0:
                val_loss = self._evaluate(model, head, criterion, val_features, val_targets)
                val_history.append(val_loss)

                # 计算验证集方向准确率
                with torch.no_grad():
                    val_outputs = model(val_features)
                    val_pred = head(val_outputs)
                    val_metrics_temp = self._compute_metrics(val_pred, val_targets)
                    val_direction_acc = val_metrics_temp.direction_accuracy or 0.0
                    direction_acc_history.append(val_direction_acc)

                # 早停机制：根据配置的指标判断
                improved = False
                if early_stopping_metric == "direction_accuracy":
                    if val_direction_acc > best_val_direction_acc + min_delta:
                        best_val_direction_acc = val_direction_acc
                        improved = True
                elif early_stopping_metric == "both":
                    # 同时考虑损失和方向准确率
                    loss_improved = val_loss + min_delta < best_val_loss
                    acc_improved = val_direction_acc > best_val_direction_acc + min_delta
                    if loss_improved or acc_improved:
                        if loss_improved:
                            best_val_loss = val_loss
                        if acc_improved:
                            best_val_direction_acc = val_direction_acc
                        improved = True
                else:  # "loss" 或默认
                    if val_loss + min_delta < best_val_loss:
                        best_val_loss = val_loss
                        improved = True

                if improved:
                    best_state = copy.deepcopy(model.state_dict())
                    best_head_state = copy.deepcopy(head.state_dict())
                    epochs_no_improve = 0
                else:
                    epochs_no_improve += 1
                    if epochs_no_improve >= patience:
                        logger.info("早停触发，epoch=%d", epoch + 1)
                        break

                logger.debug(
                    "LSTM训练 epoch %d train_loss=%.6f val_loss=%.6f val_direction=%.4f",
                    epoch + 1,
                    train_loss,
                    val_loss,
                    val_direction_acc,
                )
            else:
                logger.debug(
                    "LSTM训练 epoch %d train_loss=%.6f",
                    epoch + 1,
                    train_loss,
                )

        duration = int(time.time() - start)

        # 恢复最佳状态
        model.load_state_dict(best_state)
        head.load_state_dict(best_head_state)
        model.eval()
        head.eval()

        with torch.no_grad():
            train_outputs = model(train_features)
            train_pred = head(train_outputs)
            train_metrics = self._compute_metrics(train_pred, train_targets)

            if val_size > 0:
                val_outputs = model(val_features)
                val_pred = head(val_outputs)
                val_metrics = self._compute_metrics(val_pred, val_targets)
            else:
                val_metrics = None

            latent = model(feature_tensor).cpu().numpy()

        resolved_lstm_params: Dict[str, Any] = {
            "hidden_size": int(hidden_size),
            "num_layers": int(num_layers),
            "dropout": float(dropout),
            "use_bidirectional": use_bidirectional,
            "use_attention": use_attention,
            "attention_dim": attention_dim,
            "loss_type": loss_type,
            "mse_weight": mse_weight,
            "direction_weight": direction_weight,
        }

        return TrainingResult(
            duration_seconds=duration,
            train_metrics=train_metrics,
            val_metrics=val_metrics,
            model_state_dict=model.state_dict(),
            encoded_features=latent,
            train_size=train_size,
            val_size=val_size,
            loss_history=loss_history,
            val_loss_history=val_history,
            resolved_lstm_params=resolved_lstm_params,
        )

    @staticmethod
    def _evaluate(
        model: torch.nn.Module,
        head: torch.nn.Module,
        criterion: torch.nn.Module,
        features: torch.Tensor,
        targets: torch.Tensor,
    ) -> float:
        with torch.no_grad():
            outputs = model(features)
            predictions = head(outputs)
            loss = criterion(predictions, targets)
        return float(loss.item())

    @staticmethod
    def _compute_metrics(
        predictions: torch.Tensor,
        targets: torch.Tensor,
    ) -> TrainingMetrics:
        pred_np = predictions.detach().cpu().numpy()
        target_np = targets.detach().cpu().numpy()

        pred_flat = pred_np.reshape(-1) if pred_np.ndim > 1 else pred_np
        target_flat = target_np.reshape(-1) if target_np.ndim > 1 else target_np

        errors = pred_flat - target_flat
        rmse = float(np.sqrt(np.mean(errors**2))) if errors.size else None
        mae = float(np.mean(np.abs(errors))) if errors.size else None

        if np.allclose(target_flat, 0):
            direction_acc = None
        else:
            direction_acc = float(
                np.mean(np.sign(pred_flat) == np.sign(target_flat))
            )

        return TrainingMetrics(
            rmse=rmse,
            mae=mae,
            direction_accuracy=direction_acc,
        )

