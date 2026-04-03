---
name: 后端高级程序员记忆
description: 后端服务、API 接口、系统集成记录
type: project
---

# 后端高级程序员记忆

## 职责范围

- 后端服务开发（除 KNN/LSTM 外）
- API 接口设计
- 系统集成
- 数据库管理
- 旧系统下线

## 当前状态

**阶段**: 第三阶段已完成（2026-04-03）

## 计划工作

### 第一阶段：后端服务维护

**负责的服务**:
```
backend/app/services/
├── akshare_service.py          # 数据源服务
├── stock_service.py            # 股票服务
├── market_sentiment_service.py # 市场情绪服务
├── news_sentiment_service.py   # 新闻情感服务
└── ...                         # 其他服务
```

### 第二阶段：系统集成

**集成内容**:
1. 新 KNN 系统集成到主系统
2. 新 LSTM 系统集成到主系统
3. 数据库迁移管理
4. 配置管理

### 第三阶段：旧系统下线

**待删除文件清单**:

**旧 KNN 相关文件**:
```
backend/app/services/knn/
├── enhanced_knn_service.py
├── enhanced_knn_v2_service.py
├── faiss_knn_service.py
├── k_value_cache.py
├── knn_optimal_params_cache.py
├── feature_engineering/
├── distance_metrics/
├── advanced/
├── k_selection/
├── fusion/
└── ensemble_helper.py
```

**旧 LSTM-KNN 相关文件**:
```
backend/app/services/lstm_knn/
├── __init__.py
├── data_loader.py
├── dtw_distance.py
├── hyperparameter_tuner.py
├── fusion_module.py
├── model.py
├── knn_adapter.py
├── model_manager.py
├── trainer.py
└── service.py
```

**旧 API 路由**:
```
backend/app/api/v1/
├── knn_enhanced.py
├── knn_batch_predict.py
├── knn_backtest.py
├── ai_knn_report.py
└── lstm_knn/
```

### 第四阶段：DQN 系统重构支持

**配合 DQN 专家**:
1. API 路由注册
2. 数据库模型创建
3. 配置文件更新

## 技术要点

### 数据库迁移

```bash
# 执行迁移
psql -U chenli -d stock_analysis < backend/database/migrations/XX_description.sql

# 验证表结构
psql -U chenli -d stock_analysis -c "\d table_name"
```

### API 路由注册

```python
# backend/app/api/v1/api.py
from app.api.v1.knn_new import prediction as knn_new_prediction
api_router.include_router(knn_new_prediction.router, prefix="/knn-new", tags=["KNN 新系统"])
```

## 已完成工作

### 旧系统代码审查（2026-04-03 完成）

**审查报告生成**: 完整的旧系统文件清单和引用分析

**待删除文件统计**:
- 旧 KNN 服务文件：~49 个
- 旧 LSTM-KNN 服务文件：10 个
- 旧 API 路由文件：10 个
- 旧模型文件：12 个
- 旧服务文件：5 个
- 旧脚本文件：~6 个
- 旧测试文件：~5 个
- **总计：~97 个文件**

**删除优先级**:
- **P0 (最高)**: `enhanced_knn_service.py`, `enhanced_knn_v2_service.py`, `faiss_knn_service.py`, `lstm_knn/` 整个目录，`knn_enhanced.py`, `lstm_knn/` API 目录
- **P1 (高)**: 其他旧 KNN 算法模块、旧 API 路由、旧批量预测服务
- **P2 (中)**: 旧模型文件（需确认数据库表依赖）
- **P3 (低)**: 旧脚本和测试文件

**重叠文件评估**:
- `knn/advanced/lightweight_knn.py` - 可删除，新系统已覆盖
- `knn/ann/faiss_enhanced.py` - 可删除，新系统已覆盖
- `knn/distance_metrics/mahalanobis_enhanced.py` - 可删除，新系统已覆盖

**需要更新的引用**:
- `backend/app/api/v1/api.py` - 删除 10+ 处旧系统导入和路由注册
- `backend/app/models/__init__.py` - 删除旧模型导入
- `backend/app/services/stock_expert_analysis_service.py` - 更新为新系统引用
- 多个旧服务文件需整体删除

## 已完成工作

### 旧系统下线（2026-04-03 完成）

**删除文件统计**:
- 旧 KNN 服务文件：~50 个（整个 `backend/app/services/knn/` 目录）
- 旧 LSTM-KNN 服务文件：~15 个（整个 `backend/app/services/lstm_knn/` 目录及 API）
- 旧 API 路由文件：10 个
- 旧模型文件：12 个
- **总计：~87 个文件**

**更新的文件**:
- `backend/app/models/__init__.py` - 删除旧模型导入
- `backend/app/api/v1/api.py` - 删除旧系统路由注册
- `backend/app/api/v1/lstm_new/*` - 更新为新 LSTM 系统接口
- `backend/app/api/v1/knn_new/prediction.py` - 更新为新 KNN 系统接口

**验证结果**:
- API 导入成功：210 个路由
- 新 KNN 系统路由：`/api/v1/knn-new/*`
- 新 LSTM 系统路由：`/api/v1/lstm-new/*`

**备份**:
- 备份分支：`backup-old-knn-lstm` (本地)

## 待办事项

1. [ ] DQN 系统重构支持
2. [ ] 数据库模型清理（确认废弃表）
3. [ ] 前端 API 调用迁移验证

## 相关文档

- `backend/database/migrations/` - 数据库迁移
- `backend/app/api/v1/api.py` - API 路由配置
- `backend/app/models/` - 数据模型

---
**最后更新**: 2026-04-03
**下次更新**: 旧系统下线完成后
