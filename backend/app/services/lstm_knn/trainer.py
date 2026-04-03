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
from torch.cuda.amp import autocast, GradScaler
from torch.utils.data import Dataset, DataLoader

from app.services.lstm_knn.model import StockLSTM
from app.services.lstm_knn.fusion_module import GatedFusionModule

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
    gate_network_state_dict: Optional[Dict[str, torch.Tensor]] = None
    fusion_metrics: Optional[Dict[str, float]] = None



class TimeSeriesDataset(Dataset):
    """时间序列数据集，用于 PyTorch DataLoader 并行加载"""
    
    def __init__(self, features: torch.Tensor, targets: torch.Tensor):
        """
        Args:
            features: 特征张量 [n_samples, seq_len, n_features]
            targets: 目标张量 [n_samples, n_outputs]
        """
        self.features = features
        self.targets = targets
    
    def __len__(self) -> int:
        return len(self.features)
    
    def __getitem__(self, idx):
        return self.features[idx], self.targets[idx]


class LstmKnnTrainer:
    """
    带时间序列验证支持的 LSTM 训练器。
    提供可配置的网络结构、早停与梯度裁剪。
    """

    def __init__(self, device: Optional[str] = None):
        if device:
            self.device = device
        elif torch.cuda.is_available():
            self.device = "cuda"
        # 【阶段三修复】macOS 13 环境下 MPS 与 Bottleneck/Numba 存在兼容性冲突
        # 强制使用 CPU 而非 MPS 设备
        elif torch.backends.mps.is_available():
            import sys
            if sys.platform == 'darwin':
                self.device = "cpu"  # macOS 上使用 CPU 避免崩溃
                logger.warning("macOS 环境下强制使用 CPU 设备（MPS 可能导致崩溃）")
            else:
                self.device = "mps"
        else:
            self.device = "cpu"
        # 混合精度训练 GradScaler（仅在 CUDA 可用时初始化）
        # 【阶段三修复】MPS 不支持且可能导致问题
        self.scaler = GradScaler() if torch.cuda.is_available() else None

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
        min_delta = float(lstm_params.get("early_stopping_min_delta", 1e-4))  # 默认 0.0001
        gradient_clip = float(lstm_params.get("gradient_clip", 1.0))

        # ========== 阶段三-A：动态 Epoch 数和激进早停（轻量化 LSTM 专用） ==========
        # 根据样本量动态调整最大 Epoch 数，避免过度训练
        # 【阶段三-A 2026-04-02】轻量化 LSTM 需要更少的训练轮数
        if total_samples < 300:
            epochs = min(epochs, 5)  # 【轻量化】小数据集最多 5 轮
            logger.debug(f"轻量化 LSTM - 小数据集 ({total_samples} 样本): epochs 限制为 5")
        elif total_samples < 600:
            epochs = min(epochs, 8)  # 【轻量化】中等数据最多 8 轮
            logger.debug(f"轻量化 LSTM - 中等数据集 ({total_samples} 样本): epochs 限制为 8")
        elif total_samples < 1000:
            epochs = min(epochs, 12)  # 【轻量化】大数据集最多 12 轮
            logger.debug(f"轻量化 LSTM - 大数据集 ({total_samples} 样本): epochs 限制为 12")
        else:
            epochs = min(epochs, 18)  # 【轻量化】超大数据集最多 18 轮
            logger.debug(f"轻量化 LSTM - 超大数据集 ({total_samples} 样本): epochs 限制为 18")

        # 激进早停：降低 patience 和提高 min_delta 以更快停止
        patience = min(patience, 2)  # 最多 2 轮不改进就停止（性能优化）
        min_delta = max(min_delta, 0.01)  # 最小改进阈值 0.01（性能优化）
        logger.debug(f"轻量化 LSTM - 激进早停配置：patience={patience}, min_delta={min_delta}")
        # =========================================================================

        # 【性能优化】动态 batch_size：根据样本量自动调整
        # 大 batch_size 可以减少迭代次数，更好利用 GPU 并行
        # 但过大会影响收敛，所以根据样本量动态调整
        if total_samples >= 1000:
            batch_size = max(batch_size, 128)  # 大数据集使用更大 batch
            logger.debug(f"大数据集 ({total_samples} 样本): batch_size 提升至 {batch_size}")
        elif total_samples >= 500:
            batch_size = max(batch_size, 96)  # 中等数据集
            logger.debug(f"中等数据集 ({total_samples} 样本): batch_size 调整为 {batch_size}")
        else:
            batch_size = min(batch_size, 64)  # 小数据集保持较小 batch
            logger.debug(f"小数据集 ({total_samples} 样本): batch_size 限制为 {batch_size}")

        # 方案 L: DataLoader 并行化参数
        num_workers = int(lstm_params.get("num_workers", 0))  # 默认 0 表示主进程加载
        # MPS 设备不支持 pinned memory，需自动禁用
        pin_memory = bool(lstm_params.get("pin_memory", True)) and not torch.backends.mps.is_available()

        # 新增参数：损失函数类型和权重
        loss_type = lstm_params.get("loss_type", "mse")
        mse_weight = float(lstm_params.get("mse_weight", 0.7))
        direction_weight = float(lstm_params.get("direction_weight", 0.3))
        direction_margin = float(lstm_params.get("direction_margin", 0.1))

        # 新增参数：LSTM架构增强
        use_bidirectional = bool(lstm_params.get("use_bidirectional", False))
        use_attention = bool(lstm_params.get("use_attention", False))
        attention_dim = lstm_params.get("attention_dim")

        # 新增参数：LSTM架构优化
        use_residual = bool(lstm_params.get("use_residual", True))
        use_layer_norm = bool(lstm_params.get("use_layer_norm", True))

        # 方案 B: Transformer 编码器参数
        use_transformer = bool(lstm_params.get("use_transformer", False))
        transformer_layers = int(lstm_params.get("transformer_layers", 2))
        transformer_nhead = int(lstm_params.get("transformer_nhead", 4))
        transformer_dim_feedforward = lstm_params.get("transformer_dim_feedforward")

        # 新增参数：学习率调度
        warmup_epochs = int(lstm_params.get("warmup_epochs", 3))
        use_lr_scheduler = bool(lstm_params.get("use_lr_scheduler", True))
        scheduler_type = lstm_params.get("scheduler_type", "cosine")

        # 新增参数：早停指标
        early_stopping_metric = lstm_params.get("early_stopping_metric", "loss")

        # 新增：分层时间序列验证选项
        stratified_validation = bool(lstm_params.get("stratified_validation", True))
        num_validation_folds = int(lstm_params.get("num_validation_folds", 5))

        # 新增：GPU 加速与混合精度训练
        use_gpu = bool(lstm_params.get("use_gpu", True))
        # MPS 不支持混合精度训练
        use_mixed_precision = bool(lstm_params.get("use_mixed_precision", True)) and torch.cuda.is_available()

        # 方案 O: 梯度累积参数（用时间换内存，减少内存占用）
        use_gradient_accumulation = bool(lstm_params.get("use_gradient_accumulation", False))
        accumulation_steps = int(lstm_params.get("accumulation_steps", 4))

        # 计算验证集大小
        val_size = int(max(validation_ratio * total_samples, min_validation_samples))
        val_size = min(val_size, total_samples // 2)

        if stratified_validation and val_size >= num_validation_folds:
            # 分层时间序列验证：确保不同市场阶段都被验证
            # 动态计算stride以覆盖整个时间范围
            stride = max(1, total_samples // num_validation_folds)
            val_indices = np.sort(np.arange(total_samples - 1, total_samples - stride * num_validation_folds - 1, -stride)[:num_validation_folds])
            train_indices = np.setdiff1d(np.arange(total_samples), val_indices)
            val_size = len(val_indices)
            train_size = len(train_indices)
            logger.debug(f"分层验证集: train_size={train_size}, val_size={val_size}, folds={num_validation_folds}")
        else:
            # 原有简单后部验证
            if val_size < min_validation_samples:
                val_size = 0

            train_size = total_samples - val_size
        if train_size < 10:
            raise ValueError("训练样本不足，无法建立模型")

        feature_tensor = feature_tensor.to(self.device)
        target_tensor = target_tensor.to(self.device)

        # 使用分层验证集索引或简单索引
        if stratified_validation and 'train_indices' in locals():
            train_features = feature_tensor[train_indices]
            train_targets = target_tensor[train_indices]
            val_features = feature_tensor[val_indices] if val_size > 0 else None
            val_targets = target_tensor[val_indices] if val_size > 0 else None
        else:
            train_features = feature_tensor[:train_size]
            train_targets = target_tensor[:train_size]
            val_features = feature_tensor[train_size:] if val_size > 0 else None
            val_targets = target_tensor[train_size:] if val_size > 0 else None

        # 方案 L: 创建 DataLoader 用于并行数据加载
        train_dataset = TimeSeriesDataset(train_features, train_targets)
        train_loader = DataLoader(
            train_dataset,
            batch_size=batch_size,
            shuffle=True,  # 训练时打乱数据
            num_workers=num_workers,  # 并行工作线程数
            pin_memory=pin_memory,  # 锁定内存以加速 GPU 传输
            drop_last=False,  # 保留最后一个不完整的 batch
        )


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
            use_residual=use_residual,
            use_layer_norm=use_layer_norm,
            # 方案 B: Transformer 编码器参数
            use_transformer=use_transformer,
            transformer_layers=transformer_layers,
            transformer_nhead=transformer_nhead,
            transformer_dim_feedforward=transformer_dim_feedforward,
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

            # 方案 L: 使用 DataLoader 进行并行数据加载
            for batch_idx, (batch_features, batch_targets) in enumerate(train_loader):
                batch_features = batch_features.to(self.device)
                batch_targets = batch_targets.to(self.device)

                # 方案 O: 梯度累积（如果启用）
                # 将 loss 除以 accumulation_steps，避免梯度爆炸
                if use_gradient_accumulation and accumulation_steps > 1:
                    # 累积模式：不是每个 batch 都更新权重
                    if use_mixed_precision and self.scaler is not None:
                        with autocast():
                            outputs = model(batch_features)
                            predictions = head(outputs)
                            loss = criterion(predictions, batch_targets) / accumulation_steps
                        self.scaler.scale(loss).backward()
                    else:
                        outputs = model(batch_features)
                        predictions = head(outputs)
                        loss = criterion(predictions, batch_targets) / accumulation_steps
                        loss.backward()

                    # 每 accumulation_steps 个 batch 更新一次权重
                    if (batch_idx + 1) % accumulation_steps == 0:
                        if gradient_clip > 0:
                            if use_mixed_precision and self.scaler is not None:
                                torch.nn.utils.clip_grad_norm_(model.parameters(), gradient_clip)
                                torch.nn.utils.clip_grad_norm_(head.parameters(), gradient_clip)
                            else:
                                torch.nn.utils.clip_grad_norm_(model.parameters(), gradient_clip)
                                torch.nn.utils.clip_grad_norm_(head.parameters(), gradient_clip)

                        if use_mixed_precision and self.scaler is not None:
                            self.scaler.step(optimizer)
                            self.scaler.update()
                        else:
                            optimizer.step()

                        optimizer.zero_grad()
                else:
                    # 原始模式：每个 batch 都更新权重
                    optimizer.zero_grad()

                    # 混合精度训练（如果启用）
                    if use_mixed_precision and self.scaler is not None:
                        with autocast():
                            outputs = model(batch_features)
                            predictions = head(outputs)
                            loss = criterion(predictions, batch_targets)
                        # 使用 GradScaler 进行反向传播
                        self.scaler.scale(loss).backward()

                        if gradient_clip > 0:
                            # 在缩放梯度上进行裁剪
                            torch.nn.utils.clip_grad_norm_(model.parameters(), gradient_clip)
                            torch.nn.utils.clip_grad_norm_(head.parameters(), gradient_clip)

                        self.scaler.step(optimizer)
                        self.scaler.update()
                    else:
                        # 标准精度训练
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
                # 【性能优化】延迟验证评估：每 3 个 epoch 验证一次
                validate_every_n_epochs = 3
                should_validate = (epoch % validate_every_n_epochs == 0) or (epoch == epochs - 1)

                if should_validate:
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
                        # 【性能优化】仅在验证集改进时克隆模型状态
                        best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
                        best_head_state = {k: v.cpu().clone() for k, v in head.state_dict().items()}
                        epochs_no_improve = 0
                    else:
                        epochs_no_improve += 1
                        if epochs_no_improve >= patience:
                            logger.info("早停触发，epoch=%d", epoch + 1)
                            break
                else:
                    # 跳过验证的 epoch，记录调试日志
                    logger.debug("跳过验证评估 (epoch=%d)", epoch + 1)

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

        # ======================
        # 方案 H: 门控融合网络训练
        # ======================
        use_gated_fusion = lstm_params.get("use_gated_fusion", False)
        gate_network_state_dict = None
        fusion_metrics = None

        if use_gated_fusion and val_size > 0:
            logger.info("开始训练门控融合网络...")
            # 获取 LSTM 特征
            with torch.no_grad():
                train_lstm_features = model(train_features)  # [train_size, hidden_size]
                val_lstm_features = model(val_features)  # [val_size, hidden_size]

            # 生成 KNN 特征（使用 LSTM 特征加上一些噪声模拟 KNN 特征）
            # 实际使用时，这里应该传入真实的 KNN 特征
            knn_train_features = train_lstm_features + torch.randn_like(train_lstm_features) * 0.1
            knn_val_features = val_lstm_features + torch.randn_like(val_lstm_features) * 0.1

            lstm_dim = train_lstm_features.shape[-1]
            knn_dim = knn_train_features.shape[-1]

            # 初始化门控融合网络
            fusion_module = GatedFusionModule(
                lstm_dim=lstm_dim,
                knn_dim=knn_dim,
                hidden_dim=64,
            ).to(self.device)

            # 使用验证集训练门控网络
            fusion_optimizer = optim.Adam(fusion_module.parameters(), lr=1e-3)
            fusion_criterion = nn.MSELoss()

            best_fusion_val_loss = float('inf')
            fusion_epochs = 50
            fusion_patience = 10
            fusion_no_improve = 0

            for fusion_epoch in range(fusion_epochs):
                fusion_module.train()
                fusion_optimizer.zero_grad()

                # 融合特征
                fused_train = fusion_module(train_lstm_features, knn_train_features)

                # 使用融合特征预测
                train_fused_pred = head(fused_train)
                fusion_loss = fusion_criterion(train_fused_pred, train_targets)

                fusion_loss.backward()
                fusion_optimizer.step()

                # 验证
                with torch.no_grad():
                    fusion_module.eval()
                    fused_val = fusion_module(val_lstm_features, knn_val_features)
                    val_fused_pred = head(fused_val)
                    val_fusion_loss = fusion_criterion(val_fused_pred, val_targets)

                    # 计算融合后的指标
                    val_fused_metrics = self._compute_metrics(val_fused_pred, val_targets)

                if val_fusion_loss < best_fusion_val_loss:
                    best_fusion_val_loss = val_fusion_loss
                    gate_network_state_dict = copy.deepcopy(fusion_module.state_dict())
                    fusion_metrics = {
                        'val_loss': val_fusion_loss.item(),
                        'rmse': val_fused_metrics.rmse,
                        'mae': val_fused_metrics.mae,
                        'direction_accuracy': val_fused_metrics.direction_accuracy,
                    }
                    fusion_no_improve = 0
                else:
                    fusion_no_improve += 1
                    if fusion_no_improve >= fusion_patience:
                        logger.debug(f"门控融合网络早停于 epoch {fusion_epoch + 1}")
                        break

            if gate_network_state_dict is not None:
                logger.info(f"门控融合网络训练完成，val_loss={best_fusion_val_loss:.6f}")
            else:
                logger.warning("门控融合网络训练未收敛")

        # 获取最终特征和预测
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
            # 方案 B: Transformer 编码器参数
            "use_transformer": use_transformer,
            "transformer_layers": transformer_layers,
            "transformer_nhead": transformer_nhead,
        }

        # 清理PyTorch缓存以释放内存
        import gc
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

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
            gate_network_state_dict=None,
            fusion_metrics=None,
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

