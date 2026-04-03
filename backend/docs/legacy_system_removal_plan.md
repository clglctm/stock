# 旧系统下线计划

**创建时间**: 2026-04-03
**负责人**: 后端高级程序员、测试专家
**状态**: 准备中

---

## 下线目标

完全删除旧 KNN 和旧 LSTM-KNN 系统代码，由新系统替代。

---

## 待删除文件清单

### 1. 旧 KNN 相关文件

**核心服务文件** (待确认删除):
```
backend/app/services/knn/
├── enhanced_knn_service.py         # 旧 v1.0 服务
├── enhanced_knn_v2_service.py      # 旧 v2.0 服务
├── faiss_knn_service.py            # 旧 Faiss 服务
├── knn_engine.py                   # 旧 KNN 引擎（与新 knn_new 重复）
├── prediction_cache.py             # 旧预测缓存
├── k_value_cache.py                # 旧 K 值缓存
├── knn_optimal_params_cache.py     # 旧参数缓存
└── __init__.py                     # 旧导出
```

**算法模块** (待确认删除):
```
backend/app/services/knn/
├── advanced/                       # 旧高级 KNN
│   ├── lightweight_knn.py         # ⚠️ 注意：与新系统有重叠
│   ├── quantile_knn.py
│   ├── incremental_knn.py
│   └── adaptive_window_knn.py
├── ann/                            # 旧 ANN 加速
│   ├── faiss_enhanced.py          # ⚠️ 注意：与新系统有重叠
│   └── hnsw_index.py
├── distance_metrics/               # 旧距离度量
│   ├── mahalanobis_enhanced.py    # ⚠️ 注意：与新系统有重叠
│   └── ...
└── feature_engineering/            # 旧特征工程
```

**API 路由** (待确认删除):
```
backend/app/api/v1/
├── knn_enhanced.py                 # 旧 KNN 增强 API
├── knn_batch_predict.py            # 旧批量预测 API
├── knn_backtest.py                 # 旧回测 API
├── ai_knn_report.py                # 旧 AI 报告 API
├── knn_optimization.py             # 旧优化 API
└── knn_new/                        # ⚠️ 注意：这是新系统，保留
```

**模型文件** (待确认删除):
```
backend/app/models/
├── knn_enhanced_models.py          # 旧 KNN 模型
└── knn_batch_prediction.py         # 旧批量预测模型
```

### 2. 旧 LSTM-KNN 相关文件

**核心服务文件** (待确认删除):
```
backend/app/services/lstm_knn/
├── __init__.py
├── data_loader.py
├── dtw_distance.py
├── hyperparameter_tuner.py
├── fusion_module.py
├── model.py
├── knn_adapter.py                  # KNN 适配器（不再需要）
├── model_manager.py
├── trainer.py
└── service.py
```

**API 路由** (待确认删除):
```
backend/app/api/v1/lstm_knn/
├── __init__.py
├── training.py
├── prediction.py
├── evaluation.py
└── batch.py
```

**模型文件** (待确认删除):
```
backend/app/models/
└── lstm_knn.py                     # 旧 LSTM-KNN 模型
```

### 3. 旧脚本文件 (待确认删除)

```
backend/scripts/
├── run_lstm_knn_prediction.py      # 旧 LSTM-KNN 预测脚本
└── run_knn_batch_predict.py        # 旧 KNN 批量预测脚本
```

---

## 保留文件清单

以下文件与新系统有重叠，需要仔细评估后决定是否保留：

| 文件 | 说明 | 建议 |
|------|------|------|
| `knn/advanced/lightweight_knn.py` | 与新 knn_new 算法重叠 | 待评估 |
| `knn/ann/faiss_enhanced.py` | 与新 faiss 实现重叠 | 待评估 |
| `knn/distance_metrics/mahalanobis_enhanced.py` | 与新马氏距离重叠 | 待评估 |

---

## 下线步骤

### 步骤 1: 代码审查（2026-04-04 ~ 2026-04-05）

- [ ] 确认新旧系统功能对照
- [ ] 确认新系统已完全覆盖旧系统功能
- [ ] 确认新系统测试通过

### 步骤 2: 备份旧代码（2026-04-06）

- [ ] 创建旧代码备份分支 `backup-old-knn-lstm`
- [ ] 导出旧模型文件到备份目录

### 步骤 3: 删除旧文件（2026-04-07）

- [ ] 删除旧 KNN 服务文件
- [ ] 删除旧 LSTM-KNN 服务文件
- [ ] 删除旧 API 路由
- [ ] 删除旧模型文件
- [ ] 删除旧脚本

### 步骤 4: 清理导入引用（2026-04-08）

- [ ] 更新 `api.py` 中的导入
- [ ] 更新其他引用旧系统的代码
- [ ] 运行导入检查

### 步骤 5: 验证测试（2026-04-09）

- [ ] 运行单元测试
- [ ] 运行集成测试
- [ ] 验证前端功能

### 步骤 6: 提交代码（2026-04-10）

- [ ] 提交删除变更
- [ ] 更新文档
- [ ] 通知团队成员

---

## 风险评估

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|----------|
| 新系统功能不完整 | 高 | 低 | 完整测试覆盖 |
| 旧模型数据丢失 | 中 | 中 | 提前备份 |
| 前端兼容性问题 | 中 | 中 | 前端同步更新 |
| API 端点变更影响 | 高 | 低 | 保持 API 兼容 |

---

## 回滚计划

如果下线后发现问题：

1. **立即回滚**: `git revert <commit-hash>`
2. **恢复备份**: 从备份分支恢复旧代码
3. **问题修复**: 修复问题后重新执行下线

---

**最后更新**: 2026-04-03
**下次更新**: 代码审查完成后
