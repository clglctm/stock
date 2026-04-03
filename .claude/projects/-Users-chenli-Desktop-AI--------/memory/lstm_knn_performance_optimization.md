---
name: LSTM-KNN 性能优化
description: LSTM-KNN 预测性能优化的 4 项关键措施及效果
type: project
---

# LSTM-KNN 性能优化（2026-04-01）

## 问题背景

在执行脚本"全自动股票分析.sh"过程中，LSTM-KNN 预测阶段运行非常慢，需要数小时才能完成 5000 只股票的预测。

## 优化措施

### 优化 1: 向量化 KNN 预测（P0 优先级）

**文件**: `backend/app/services/lstm_knn/knn_adapter.py`

**问题**: KNN 预测时对每个样本单独调用 `kneighbors()`，无法利用向量化，置信度加权和时间衰减权重在循环内重复计算。

**解决方案**:
- 将 `_predict_with_enhanced_weights()` 改为批量向量化操作
- 一次性获取所有样本的邻居：`distances, indices = model.kneighbors(X)`
- 向量化计算置信度权重和时间衰减权重
- 新增向量化方法：`_apply_confidence_weighted_distance_vectorized()` 和 `_apply_time_decay_weights_vectorized()`

**预期收益**: -70% KNN 预测时间

---

### 优化 2: 共享 LSTM 编码器（P0 优先级）

**文件**: `backend/app/services/lstm_knn/service.py`

**问题**: 预测 1/2/3 天需要分别训练 3 个独立模型，LSTM 训练占总时间的 80% 以上。

**解决方案**:
- 新增方法 `_train_and_predict_from_bundle_shared()`
- 训练 1 次 LSTM 编码器，共享给 3 个 Horizon
- 对每个 horizon 仅重新训练 KNN 适配器（计算成本可忽略）

**预期收益**: -66% 训练时间（3 个 Horizon 场景）

---

### 优化 3: 动态 Epoch 数和激进早停（P1 优先级）

**文件**: `backend/app/services/lstm_knn/trainer.py`

**问题**: 默认 `epochs=30`，每个 epoch 遍历整个训练集，小数据集也训练同样多的轮数。

**解决方案**:
- 根据样本量动态调整最大 Epoch 数：
  - n_samples < 500: 最多 15 轮
  - n_samples < 1000: 最多 20 轮
- 激进早停：`patience=3`（原为 5），`min_delta=1e-3`（原为 1e-4）

**预期收益**: -40% LSTM 训练时间

---

### 优化 4: 移除冗余数据库查询（P1 优先级）

**文件**: `backend/app/services/lstm_knn/service.py` - `run_batch_prediction()`

**问题**: 批量预加载 K 线数据后，仍对每只股票执行 COUNT 查询验证数据量。

**解决方案**:
- 删除 `run_batch_prediction()` 中的 COUNT 查询（行 1250-1274）
- 直接使用预加载的 DataFrame 的 `len()` 获取数据量
- 信任批量预加载的数据验证逻辑

**预期收益**: -5-10% 总时间（5000 只股票约节省 50-250 秒）

---

## 综合效果

| 优化项 | 影响范围 | 预期收益 |
|-------|---------|---------|
| 向量化 KNN 预测 | 每只股票预测阶段 | -70% KNN 预测时间 |
| 共享 LSTM 编码器 | 每只股票训练阶段 | -66% 训练时间 |
| 动态 Epoch 数 | 小数据集训练 | -40% LSTM 训练时间 |
| 移除冗余查询 | 批量预测初始化 | -5-10% 总时间 |

**整体预期**: 从数小时缩短到 1 小时以内（约 5-10 倍提升）

---

## 验证方法

1. 运行单只股票预测，对比优化前后的时间
2. 运行小批量（100 只股票）测试整体性能提升
3. 对比预测准确率（RMSE、方向准确率）确保无明显下降
4. 运行完整脚本"全自动股票分析.sh"验证端到端效果

---

## 注意事项

1. **向后兼容**: 保留了原有的 `_train_and_predict_from_bundle()` 方法，新代码使用 `_train_and_predict_from_bundle_shared()`
2. **KNN 参数调整**: 共享 LSTM 编码器后，KNN 适配器的训练逻辑保持不变，确保预测质量
3. **日志输出**: 添加了详细的日志输出，便于追踪优化效果
