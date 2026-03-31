# LSTM-KNN 第二阶段优化报告

**优化日期**: 2026-03-31
**优化阶段**: 第二阶段（针对回测结果的定向优化）

---

## 优化背景

根据第一阶段回测结果（10 只股票，700 秒），发现以下问题：

1. **方向准确率偏低**: 平均 46-48%，低于预期 50-55%
2. **部分股票表现较差**: 000010(美丽生态) 仅 37.3%
3. **未完全启用的优化**:
   - DTW 距离：未启用（use_dtw=False）
   - 门控融合网络：未启用（use_gated_fusion=False）
   - Transformer 编码器：未启用（use_transformer=False）
   - 多尺度特征融合：未启用（multi_scale_features=False）
   - K 值交叉验证：未启用（use_cross_validation=False）

---

## 第二阶段优化方案

### 方案 F: 启用 DTW 距离

**修改内容**:
```python
DEFAULT_KNN_PARAMS = {
    "use_dtw": True,           # 启用 DTW 距离
    "dtw_window": 10,          # DTW 窗口大小（限制对齐范围）
}
```

**预期收益**: 对形态敏感的预测场景提升 5-10%

**原理**: DTW (Dynamic Time Warping) 可以衡量时间序列的形状相似度，对时间轴上的伸缩不变。

---

### 方案 H: 启用门控融合网络

**修改内容**:
```python
DEFAULT_LSTM_PARAMS = {
    "use_gated_fusion": True,  # 启用门控融合网络
}
```

**预期收益**: 相比固定权重融合，RMSE 降低 5-8%

**原理**: 学习一个门控网络，根据输入特征动态决定 LSTM 和 KNN 的权重。

---

### 方案 B: 启用 Transformer 编码器

**修改内容**:
```python
DEFAULT_LSTM_PARAMS = {
    "use_transformer": True,    # 启用 Transformer 编码器
    "transformer_nhead": 8,     # 增加注意力头数（从 4 到 8）
    "transformer_dim_feedforward": 512,  # 明确指定前馈维度
}
```

**预期收益**: 对长序列 (>200 时间步) 效果显著，方向准确率提升 5-8%

**原理**: Self-attention 机制捕捉长距离依赖，补充 LSTM 的不足。

---

### 方案 C: 启用多尺度特征融合

**修改内容**:
```python
# feature_engineering_service.py
default_feature_config = {
    'multi_scale_features': True,  # 启用多尺度特征
    'weekly_lookback': 50,         # 周线回溯 50 周≈1 年
    'monthly_lookback': 24,        # 月线回溯 24 月≈2 年
}
```

**预期收益**: 捕捉多周期趋势，提升中长期预测准确率 5-8%

**新增特征**:
- 周线特征：周收益率、周均线、周动量、周波动率
- 月线特征：月收益率、月均线、月动量、月波动率
- 跨周期比率：日线/周线比率、周线/月线比率

---

### 方案 G: 启用 K 值交叉验证

**修改内容**:
```python
DEFAULT_KNN_PARAMS = {
    "use_cross_validation": True,  # 启用交叉验证选择 K 值
}
```

**预期收益**: RMSE 降低 3-5%

**原理**: 使用 5 折交叉验证选择最优 K 值，比经验法则更精确。

---

## 优化配置汇总

### LSTM 参数

| 参数 | 优化前 | 优化后 | 预期收益 |
|-----|--------|--------|---------|
| use_bidirectional | True | True | ✅ 已启用 |
| use_layer_norm | True | True | ✅ 已启用 |
| use_residual | True | True | ✅ 已启用 |
| use_transformer | False | **True** | ⭐ 方向 +5-8% |
| use_gated_fusion | False | **True** | ⭐ RMSE -5-8% |
| transformer_nhead | 4 | **8** | ⭐ 增强注意力 |

### KNN 参数

| 参数 | 优化前 | 优化后 | 预期收益 |
|-----|--------|--------|---------|
| use_dtw | False | **True** | ⭐ 方向 +5-10% |
| dtw_window | None | **10** | ⭐ 减少计算量 |
| adaptive_k | True | True | ✅ 已启用 |
| use_cross_validation | False | **True** | ⭐ RMSE -3-5% |
| time_decay | True | True | ✅ 已启用 |
| use_confidence_weight | True | True | ✅ 已启用 |

### 特征工程参数

| 参数 | 优化前 | 优化后 | 预期收益 |
|-----|--------|--------|---------|
| multi_scale_features | False | **True** | ⭐ 方向 +5-8% |
| weekly_lookback | 50 | 50 | ✅ 已配置 |
| monthly_lookback | 24 | 24 | ✅ 已配置 |
| external_features | True | True | ✅ 已启用 |

---

## 预期综合收益

根据各方案的独立预期收益，第二阶段优化后的**理论收益**：

| 指标 | 第一阶段 | 第二阶段预期 | 总提升 |
|-----|---------|-------------|--------|
| 方向准确率 (1 天) | 46.4% | 55-60% | +8-14% |
| 方向准确率 (3 天) | 48.7% | 55-62% | +6-13% |
| 方向准确率 (5 天) | 45.8% | 52-58% | +6-12% |
| RMSE (1 天) | 0.0224 | 0.018-0.020 | -10-20% |

---

## 验证计划

### 第一阶段：单股验证（推荐）

选择 1-2 只股票进行快速验证：

```bash
cd backend && source venv/bin/activate

# 测试单股（约 3-5 分钟）
python scripts/lstm_knn_backtest.py --stocks 000001,000007 --horizons 1,3,5 --verbose
```

### 第二阶段：10 股回测

验证通过后进行 10 股回测：

```bash
# 10 股回测（约 15-20 分钟）
python scripts/lstm_knn_backtest.py --limit 10 --horizons 1,3,5 --verbose
```

### 第三阶段：全量回测

最终进行全量回测：

```bash
# 全量回测（约 2-3 小时）
python scripts/lstm_knn_backtest.py --horizons 1,3,5 --output backtest_results.json
```

---

## 风险与注意事项

### 计算时间增加

| 优化项 | 时间影响 | 说明 |
|-------|---------|------|
| DTW 距离 | +30-50% | O(n²) 复杂度 |
| 交叉验证 | +20-30% | 5 折交叉验证 |
| 门控融合 | +10-15% | 额外训练网络 |
| Transformer | +20-30% | Self-attention 计算 |
| 多尺度特征 | +10-20% | 多周期数据计算 |

**总时间增加**: 预计 +80-150%

### 内存占用

- Transformer 编码器：+10-20%
- 多尺度特征：+15-25%
- 门控网络：+5-10%

**建议**: 如有内存压力，可调整以下参数：
```python
# 减少 Transformer 头数
"transformer_nhead": 4,  # 从 8 降到 4

# 关闭梯度累积
"use_gradient_accumulation": False,

# 减少 DataLoader 工作线程
"num_workers": 0,  # 从 2 降到 0
```

---

## 回测对比

### 第一阶段回测结果（基准）

| 股票 | Horizon | RMSE | MAE | 方向准确率 |
|-----|---------|------|-----|-----------|
| 000001 | 1 天 | 0.0087 | 0.0064 | 51.8% |
| 000001 | 3 天 | 0.0089 | 0.0065 | 55.5% |
| 000007 | 3 天 | 0.0311 | 0.0231 | **57.3%** |
| 000011 | 3 天 | 0.0248 | 0.0171 | 52.7% |
| 000012 | 1 天 | 0.0170 | 0.0113 | 50.9% |

**平均方向准确率**: 46-49%

### 第二阶段回测目标

| 指标 | 基准 | 目标 |
|-----|------|------|
| 平均方向准确率 (1 天) | 46.4% | >55% |
| 平均方向准确率 (3 天) | 48.7% | >55% |
| 平均方向准确率 (5 天) | 45.8% | >50% |
| 最佳个股准确率 | 57.3% | >60% |

---

## 下一步行动

1. **立即执行**: 单股验证优化效果（1-2 只股票）
2. **验证通过**: 10 股回测对比第一阶段结果
3. **结果分析**: 输出详细对比报告
4. **参数调优**: 根据回测结果微调超参数

---

## 优化团队

- **优化设计**: LSTM-KNN 优化小组
- **实施时间**: 2026-03-31
- **文档位置**: `backend/docs/lstm_knn_optimization_phase2_20260331.md`

**生成时间**: 2026-03-31 20:30:00
