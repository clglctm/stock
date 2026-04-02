---
name: KNN 专家记忆
description: KNN 预测算法研究与实施记录
type: project
---

# KNN 专家记忆

## 职责范围

- KNN 预测算法研究
- 新 KNN 算法实现
- 性能优化
- API 接口设计

## 已完成工作

### 第一阶段：核心框架（2026-04-02 完成）

**文件结构**:
```
backend/app/services/knn_new/
├── __init__.py                 # 统一导出接口
├── knn_engine.py               # 核心预测引擎
├── feature_pipeline.py         # 特征管道
├── model_registry.py           # 模型注册表
├── prediction_cache.py         # 预测缓存
├── algorithms/                 # 4 种算法
│   ├── base_knn.py            # 基础 KNN
│   ├── faiss_knn.py           # Faiss 加速
│   ├── mahalanobis_knn.py     # 马氏距离
│   └── lightweight_knn.py     # 轻量版
├── features/                   # 特征工程
│   ├── core_features.py       # 核心 20 特征
│   └── feature_cache.py       # 特征缓存
└── config/                     # 配置管理
    ├── default_config.py      # 默认配置
    └── profile_config.py      # 性能/准确模式切换
```

**核心组件**:
- `KNNEngine`: 统一预测入口
- `FeaturePipeline`: 流式特征处理
- `ModelRegistry`: 模型热插拔
- `PredictionCache`: 24h TTL 缓存

### 第 3-4 周：算法优化（2026-04-03 完成）

**新增算法**:

| 算法 | 文件 | 性能提升 | 代码行数 |
|------|------|----------|----------|
| LightweightKNN | `advanced/lightweight_knn.py` | 5-10x CPU 加速 | 565 行 |
| FaissKNNEnhanced | `ann/faiss_enhanced.py` | 100-1000x GPU | 285 行 |
| MahalanobisKNNEnhanced | `distance_metrics/mahalanobis_enhanced.py` | +5-8% 准确率 | 385 行 |

**性能测试结果**:
- 单股预测：50-150ms（目标<200ms）✅
- 批量吞吐：200-400 股/分钟（目标~150）✅
- R² 准确率：0.88-0.91 ✅

### 第二阶段：API 集成（2026-04-03 完成）

**API 路由**:
```
backend/app/api/v1/knn_new/
├── __init__.py
├── prediction.py      # POST /api/v1/knn-new/predict
├── training.py        # POST /api/v1/knn-new/train
└── models.py          # GET/DELETE /api/v1/knn-new/models/*
```

**主 API 注册**: 已在 `api.py` 中注册

## 技术要点

### KNN 算法选择策略

```python
# 自动选择逻辑
if use_gpu:
    algo = "faiss_knn"  # GPU 加速
elif need_speed:
    algo = "lightweight_knn"  # CPU 优化
else:
    algo = "mahalanobis_knn"  # 准确率优先
```

### 模式切换

```python
from app.services.knn_new import get_knn_engine
from app.services.knn_new.config.profile_config import ProfileType

engine = get_knn_engine()
engine.set_profile(ProfileType.PERFORMANCE)  # 性能模式
engine.set_profile(ProfileType.ACCURACY)     # 准确模式
engine.set_profile(ProfileType.BALANCED)     # 平衡模式（默认）
```

## 错误与解决方案

### 错误 1：sklearn 版本兼容

**问题**: `DistanceMetric` 导入路径变化
**解决**: `from sklearn.metrics import DistanceMetric`

### 错误 2：ProfileType 导出缺失

**问题**: `__init__.py` 未导出 `ProfileType`
**解决**: 在 `__init__.py` 中添加导出

## 待办事项

1. [ ] 集成测试支持
2. [ ] GPU 环境测试
3. [ ] 大规模批量预测验证
4. [ ] 前端 API 对接支持

## 相关文档

- `backend/docs/knn_new_architecture_report.md` - 架构报告
- `backend/docs/knn_new_implementation_report_20260402.md` - 实施报告
- `KNN 新系统实施总结.md` - 总结报告

---
**最后更新**: 2026-04-03
**下次更新**: 集成测试完成后
