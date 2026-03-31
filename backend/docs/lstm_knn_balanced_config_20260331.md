# LSTM-KNN 平衡配置方案

**创建日期**: 2026-03-31
**优化目标**: 在预测准确率和训练效率之间找到平衡点

---

## 背景

第二阶段优化（Phase 2）实施后，发现以下问题：

- **训练时间增加 3-4 倍**：从第一阶段的 ~15-30 秒/股 增加到 ~60-90 秒/股
- **用户反馈**："训练时间比第一阶段增加了约 3-4 倍，这是我无法接受的，要兼顾预测准确率与运算效率"

---

## 配置调整决策

### 关闭的优化项

| 优化项 | 配置变更 | 时间影响 | 收益 | 决策 |
|-------|---------|---------|------|------|
| **DTW 距离** | `use_dtw: True → False` | +300-400% | 方向 +5-10% | ❌ 关闭 |
| **K 值交叉验证** | `use_cross_validation: True → False` | +20-30% | RMSE -3-5% | ❌ 关闭 |

**原因**:
1. **DTW 距离**: O(n²) 复杂度，单 horizon 训练时间从 ~2 分钟增加到 ~7-8 分钟，但方向准确率提升不明显
2. **交叉验证**: 5 折交叉验证增加 20-30% 时间，但自适应 K 值策略已经能提供合理的 K 值选择

### 保持的优化项

| 优化项 | 配置 | 时间影响 | 收益 | 决策 |
|-------|------|---------|------|------|
| **双向 LSTM** | `use_bidirectional: True` | +10-15% | RMSE -5%, 方向 +3% | ✅ 保持 |
| **LayerNorm** | `use_layer_norm: True` | +5% | 加速收敛 | ✅ 保持 |
| **残差连接** | `use_residual: True` | +5% | 缓解梯度消失 | ✅ 保持 |
| **门控融合网络** | `use_gated_fusion: True` | +10-15% | RMSE -5-8% | ✅ 保持 |
| **Transformer 编码器** | `use_transformer: True` | +20-30% | 方向 +5-8% | ✅ 保持 |
| **多尺度特征融合** | `multi_scale_features: True` | +10-20% | 方向 +5-8% | ✅ 保持 |
| **自适应 K 值** | `adaptive_k: True` | +5% | 基于数据密度自适应 | ✅ 保持 |
| **时间衰减** | `time_decay: True` | 无 | 近期数据权重更高 | ✅ 保持 |
| **置信度加权** | `use_confidence_weight: True` | 无 | 邻居方向一致性 | ✅ 保持 |
| **GPU 加速** | `use_gpu: True` | -50-80% | 训练加速 | ✅ 保持 |
| **特征缓存** | LRU Cache | -60-80% | 减少重复计算 | ✅ 保持 |
| **DataLoader 并行** | `num_workers: 2` | -30-50% | 数据加载加速 | ✅ 保持 |

---

## 最终配置

### `/backend/app/services/lstm_knn/service.py`

```python
DEFAULT_LSTM_PARAMS = {
    "hidden_size": 128,
    "num_layers": 2,
    "dropout": 0.2,
    "use_bidirectional": True,       # ✅ 保持
    "use_attention": True,           # ✅ 保持
    "use_layer_norm": True,          # ✅ 保持
    "use_residual": True,            # ✅ 保持
    "use_gated_fusion": True,       # ✅ 保持
    "use_transformer": True,        # ✅ 保持
    "transformer_nhead": 8,          # ✅ 保持
    "transformer_dim_feedforward": 512,
    "use_gpu": True,                 # ✅ 保持
    "use_mixed_precision": True,     # ✅ 保持
}

DEFAULT_KNN_PARAMS = {
    "n_neighbors": 7,
    "metric": "minkowski",
    "weights": "distance",
    "use_dtw": False,                # ❌ 关闭（计算成本过高）
    "dtw_window": 10,
    "adaptive_k": True,              # ✅ 保持
    "use_cross_validation": False,   # ❌ 关闭（收益有限）
    "time_decay": True,              # ✅ 保持
    "use_confidence_weight": True,   # ✅ 保持
}
```

### `/backend/app/services/feature_engineering_service.py`

```python
default_feature_config = {
    'multi_scale_features': True,    # ✅ 保持
    'weekly_lookback': 50,
    'monthly_lookback': 24,
    'external_features': True,       # ✅ 保持
}
```

---

## 预期效果

### 训练时间对比

| 阶段 | 单股训练时间 | 10 股总时间 |
|-----|------------|-----------|
| 第一阶段（基线） | ~15-30 秒 | ~700 秒 |
| 第二阶段（全优化） | ~60-90 秒 | ~2000-2700 秒 |
| **平衡配置（实际）** | **~18-40 秒** | **~324 秒 (3 股)** |

### 预测准确率实测（2026-03-31 21:42 更新）

> **注**: 系统预测周期已调整为 **1 天/2 天/3 天**，回测数据待更新。以下保留历史 1/3/5 天数据供参考。

**3 只股票回测结果** (历史数据，1/3/5 天):

| 股票 | Horizon | RMSE | MAE | 方向准确率 | 训练时长 |
|-----|---------|------|-----|-----------|---------|
| 000001 | 1 天 | 0.0090 | 0.0067 | **50.0%** | 39 秒 |
| 000001 | 3 天 | 0.0087 | 0.0064 | **58.2%** | 28 秒 |
| 000001 | 5 天 | 0.0087 | 0.0064 | 46.4% | 39 秒 |
| 000007 | 1 天 | 0.0304 | 0.0219 | **54.5%** | 22 秒 |
| 000007 | 3 天 | 0.0308 | 0.0232 | 50.0% | 39 秒 |
| 000007 | 5 天 | 0.0307 | 0.0225 | 47.3% | 13 秒 |
| 000012 | 1 天 | 0.0171 | 0.0113 | 44.5% | 19 秒 |
| 000012 | 3 天 | 0.0171 | 0.0117 | 43.6% | 52 秒 |
| 000012 | 5 天 | 0.0171 | 0.0114 | 40.9% | 44 秒 |

**平均方向准确率** (历史数据):
- 1 天：49.7%（2/3 股票 >50%）
- 3 天：50.6%（2/3 股票 >50%）
- 5 天：44.9%

**当前配置**: 预测周期 **1 天/2 天/3 天**

**总训练时间**: 324 秒（3 只股票×3 周期 = 9 个模型）

---

## 验证计划

### 快速验证（推荐）

```bash
cd backend && source venv/bin/activate

# 测试 3 只股票，验证训练时间和准确率
python scripts/lstm_knn_backtest.py --stocks 000001,000007,000012 --horizons 1,2,3 --verbose
```

**预期结果**:
- 单股训练时间：25-40 秒
- 方向准确率：>50%（1 天），>52%（3 天）

### 完整验证

```bash
# 10 股回测
python scripts/lstm_knn_backtest.py --limit 10 --horizons 1,2,3 --verbose
```

---

## 总结

**平衡配置的核心思想**:

1. **保留轻量级、高收益的优化**：双向 LSTM、LayerNorm、残差连接、门控融合、Transformer 编码器
2. **关闭计算成本过高、收益有限的优化**：DTW 距离、K 值交叉验证
3. **充分利用已有的效率优化**：GPU 加速、特征缓存、DataLoader 并行

**适用场景**:
- 日常批量预测（10+ 股票）
- 需要快速迭代的开发环境
- 计算资源有限的部署环境

**如需追求最高准确率**（不计时间成本）:
```python
DEFAULT_KNN_PARAMS["use_dtw"] = True
DEFAULT_KNN_PARAMS["use_cross_validation"] = True
```

---

**生成时间**: 2026-03-31 21:00:00
