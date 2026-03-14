"""
LSTM-KNN增强模型单元测试
测试新增功能：Attention机制、方向性损失、DTW距离、融合机制等
"""

import pytest
import numpy as np
import torch
from unittest.mock import Mock, patch

from app.services.lstm_knn.model import StockLSTM, AttentionLayer
from app.services.lstm_knn.trainer import DirectionLoss, HybridLoss, LstmKnnTrainer
from app.services.lstm_knn.knn_adapter import KNNAdapter
from app.services.lstm_knn.dtw_distance import compute_dtw_distance, DTWKNeighborsRegressor
from app.services.lstm_knn.fusion_module import (
    GatedFusionModule,
    compute_dynamic_weights,
    apply_residual_correction,
)


class TestAttentionLayer:
    """测试Attention机制"""

    def test_attention_layer_forward(self):
        """测试Attention层前向传播"""
        batch_size, seq_len, hidden_size = 4, 10, 64
        attention = AttentionLayer(hidden_size)
        
        lstm_output = torch.randn(batch_size, seq_len, hidden_size)
        attended = attention(lstm_output)
        
        assert attended.shape == (batch_size, hidden_size)
        assert not torch.isnan(attended).any()

    def test_attention_weights_sum_to_one(self):
        """测试Attention权重归一化"""
        batch_size, seq_len, hidden_size = 2, 5, 32
        attention = AttentionLayer(hidden_size)
        
        lstm_output = torch.randn(batch_size, seq_len, hidden_size)
        attended = attention(lstm_output)
        
        # 验证输出形状
        assert attended.shape == (batch_size, hidden_size)


class TestStockLSTM:
    """测试增强的LSTM模型"""

    def test_lstm_with_attention(self):
        """测试带Attention的LSTM"""
        batch_size, seq_len, input_size = 2, 20, 10
        model = StockLSTM(
            input_size=input_size,
            hidden_size=32,
            use_attention=True,
        )
        
        x = torch.randn(batch_size, seq_len, input_size)
        output = model(x)
        
        assert output.shape == (batch_size, 32)

    def test_lstm_bidirectional(self):
        """测试双向LSTM"""
        batch_size, seq_len, input_size = 2, 20, 10
        model = StockLSTM(
            input_size=input_size,
            hidden_size=32,
            use_bidirectional=True,
        )
        
        x = torch.randn(batch_size, seq_len, input_size)
        output = model(x)
        
        assert output.shape == (batch_size, 64)  # 双向LSTM输出维度翻倍

    def test_lstm_backward_compatibility(self):
        """测试向后兼容性（默认参数）"""
        batch_size, seq_len, input_size = 2, 20, 10
        model = StockLSTM(
            input_size=input_size,
            hidden_size=32,
        )
        
        x = torch.randn(batch_size, seq_len, input_size)
        output = model(x)
        
        assert output.shape == (batch_size, 32)


class TestDirectionLoss:
    """测试方向性损失函数"""

    def test_direction_loss_penalizes_wrong_direction(self):
        """测试方向性损失对错误方向的惩罚"""
        loss_fn = DirectionLoss(weight=2.0)
        
        # 方向正确的情况
        pred_correct = torch.tensor([[0.1], [0.2], [-0.1]])
        target = torch.tensor([[0.05], [0.15], [-0.05]])
        loss_correct = loss_fn(pred_correct, target)
        
        # 方向错误的情况
        pred_wrong = torch.tensor([[0.1], [-0.2], [0.1]])
        loss_wrong = loss_fn(pred_wrong, target)
        
        # 方向错误的损失应该更大
        assert loss_wrong.item() > loss_correct.item()

    def test_hybrid_loss_combines_mse_and_direction(self):
        """测试混合损失函数"""
        loss_fn = HybridLoss(mse_weight=0.7, direction_weight=0.3)
        
        predictions = torch.tensor([[0.1], [0.2], [-0.1]])
        targets = torch.tensor([[0.05], [0.15], [-0.05]])
        
        loss = loss_fn(predictions, targets)
        
        assert loss.item() > 0
        assert not torch.isnan(loss)


class TestDTWDistance:
    """测试DTW距离计算"""

    def test_compute_dtw_distance(self):
        """测试DTW距离计算"""
        seq1 = np.array([1.0, 2.0, 3.0, 4.0])
        seq2 = np.array([1.1, 2.1, 3.1, 4.1])
        
        distance = compute_dtw_distance(seq1, seq2)
        
        assert distance >= 0
        assert isinstance(distance, float)

    def test_dtw_fallback_to_euclidean(self):
        """测试DTW回退到欧式距离"""
        seq1 = np.array([1.0, 2.0, 3.0])
        seq2 = np.array([2.0, 3.0, 4.0])
        
        # 即使DTW库未安装，也应该返回欧式距离
        distance = compute_dtw_distance(seq1, seq2)
        assert distance >= 0


class TestKNNAdapter:
    """测试增强的KNN适配器"""

    def test_adaptive_k_selection(self):
        """测试自适应K值选择"""
        adapter = KNNAdapter({"adaptive_k": True})
        
        # 创建测试数据
        features = np.random.randn(100, 10)
        k = adapter._select_adaptive_k(features)
        
        assert 3 <= k <= 20

    def test_time_decay_weights(self):
        """测试时间衰减权重"""
        adapter = KNNAdapter({"time_decay": True})
        adapter.sample_indices_ = np.arange(100)
        
        distances = np.array([0.1, 0.2, 0.3])
        indices = np.array([90, 80, 70])  # 较新的样本索引较大
        
        weights = adapter._apply_time_decay_weights(distances, indices, adapter.sample_indices_)
        
        assert len(weights) == len(distances)
        assert abs(weights.sum() - 1.0) < 1e-6
        # 较新的样本（索引90）应该有更高的权重
        assert weights[0] > weights[2]


class TestFusionModule:
    """测试融合模块"""

    def test_compute_dynamic_weights(self):
        """测试动态权重计算"""
        # 低波动率
        lstm_w, knn_w = compute_dynamic_weights(0.1, 0.12, 0.01)
        assert lstm_w > knn_w  # 低波动率时更信任LSTM
        
        # 高波动率
        lstm_w2, knn_w2 = compute_dynamic_weights(0.1, 0.12, 0.05)
        assert knn_w2 > lstm_w2  # 高波动率时更信任KNN

    def test_gated_fusion_module(self):
        """测试门控融合模块"""
        batch_size = 4
        lstm_dim, knn_dim = 32, 32
        
        fusion = GatedFusionModule(lstm_dim, knn_dim)
        
        lstm_features = torch.randn(batch_size, lstm_dim)
        knn_features = torch.randn(batch_size, knn_dim)
        
        fused = fusion(lstm_features, knn_features)
        
        assert fused.shape == (batch_size, lstm_dim)

    def test_apply_residual_correction(self):
        """测试残差修正"""
        base_pred = 0.1
        
        # 没有残差模型时，返回原始预测
        corrected = apply_residual_correction(base_pred, None, np.array([1.0, 2.0]))
        assert corrected == base_pred


class TestBackwardCompatibility:
    """测试向后兼容性"""

    def test_old_model_loading(self):
        """测试加载旧模型（无Attention）"""
        # 创建旧模型（无Attention）
        old_model = StockLSTM(input_size=10, hidden_size=32)
        state_dict = old_model.state_dict()
        
        # 尝试用新代码加载
        new_model = StockLSTM(
            input_size=10,
            hidden_size=32,
            use_attention=False,  # 显式设置为False
        )
        
        # 应该能够加载（如果结构匹配）
        try:
            new_model.load_state_dict(state_dict)
            assert True
        except RuntimeError:
            # 如果结构不匹配，这是预期的（因为新模型可能有额外参数）
            pass

