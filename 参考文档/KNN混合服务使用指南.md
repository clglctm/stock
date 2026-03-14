# KNN混合服务使用指南

## 概述

项目已实现KNN预测准确度提升方案，包括三个阶段：
- **阶段一**：快速改进（马氏距离、Pearson距离、金融时序特征等）
- **阶段二**：中期优化（增量学习、FAISS加速等）
- **阶段三**：深度学习混合（KNN + Transformer + TCN混合集成）

## 可用的KNN服务

### 1. 基础KNN预测服务
**文件**: `app/services/knn_prediction_service.py`
**特点**:
- 传统KNN算法
- 自动K值优化
- 基础特征工程（约60+特征）

**调用方式**:
```python
from app.services.knn_prediction_service import knn_prediction_service

result = await knn_prediction_service.predict_stock_price(
    stock_code="600519",
    stock_name="",
    prediction_days=3,
    db=db
)
```

### 2. 增强KNN预测服务
**文件**: `app/services/knn/enhanced_knn_service.py`
**特点**:
- 60+特征工程
- 双模式（分类+回归）
- 集成学习（4模型融合）

**调用方式**:
```python
from app.services.knn.enhanced_knn_service import enhanced_knn_service

result = await enhanced_knn_service.predict_with_ensemble(
    stock_code="600519",
    stock_name="",
    prediction_days=3,
    use_feature_selection=True,
    n_features=40,
    db=db
)
```

### 3. KNN混合集成服务 ⭐（最新）
**文件**: `app/services/knn_hybrid_integrated.py`
**特点**:
- KNN + Transformer + TCN 混合模型
- 多模型加权融合（KNN=50%, Transformer=30%, TCN=20%）
- 支持DTW、马氏距离等高级距离度量
- FAISS近似最近邻加速
- **预期准确度提升**: 15-25%

**调用方式**:
```python
from app.services.knn_hybrid_integrated import knn_hybrid_integrated_service

result = await knn_hybrid_integrated_service.predict(
    stock_code="600519",
    prediction_days=3,
    db=db,
    use_knn=True,
    use_transformer=True,
    use_tcn=True
)
```

**批量预测**:
```python
result = await knn_hybrid_integrated_service.batch_predict(
    stock_codes=["600519", "000858"],
    prediction_days=3,
    db=db,
    use_knn=True,
    use_transformer=True,
    use_tcn=True,
    concurrent_limit=10
)
```

## 批量预测脚本

### 方案1: 使用原始脚本（增强KNN）
```bash
./KNN预测.sh
```

### 方案2: 使用混合集成脚本 ⭐（推荐）
```bash
# 使用混合集成服务
./KNN混合预测.sh

# 可选参数
./KNN混合预测.sh --days 5        # 自定义预测天数
./KNN混合预测.sh --concurrent 20  # 自定义并发数
./KNN混合预测.sh --force         # 强制重新预测
```

### 方案3: 使用原始脚本但选择混合服务
```bash
# 环境变量控制
USE_HYBRID=true ./KNN预测.sh
```

## API端点

### 基础KNN预测API
- `POST /api/v1/knn-prediction/predict` - 基础KNN预测
- `GET /api/v1/knn-prediction/accuracy` - 预测准确率
- `GET /api/v1/knn-prediction/batch-status` - 批量状态

### 增强KNN预测API
- `POST /api/v1/knn-enhanced/predict` - 增强KNN预测
- `POST /api/v1/knn-enhanced/batch` - 批量预测

### KNN混合集成API ⭐（最新）
- `POST /api/v1/knn-hybrid-integrated/predict` - 混合预测
- `POST /api/v1/knn-hybrid-integrated/fusion-weights` - 更新融合权重
- `POST /api/v1/knn-hybrid-integrated/train-model` - 训练模型
- `POST /api/v1/knn-hybrid-integrated/evaluate` - 评估模型
- `GET /api/v1/knn-hybrid-integrated/model-status` - 模型状态
- `GET /api/v1/knn-hybrid-integrated/config` - 配置信息
- `GET /api/v1/knn-hybrid-integrated/health` - 健康检查

## 对比总结

| 特性 | 基础KNN | 增强KNN | 混合集成 |
|-----|---------|---------|---------|
| **算法** | KNN | KNN + 集成学习 | KNN + Transformer + TCN |
| **特征数** | ~60+ | 60+ + 特征选择 | 60+ + 融合 |
| **融合策略** | 单模型 | 4模型集成 | 3模型加权融合 |
| **距离度量** | 欧几里得 | 多种（DTW等） | 多种 + FAISS加速 |
| **准确度提升** | 基准 | 5-15% | 15-25% |
| **API端点** | /knn-prediction/* | /knn-enhanced/* | /knn-hybrid-integrated/* |
| **脚本** | KNN预测.sh | - | KNN混合预测.sh |

## 建议使用方式

### 开发/调试
使用基础KNN或增强KNN，便于调试和快速迭代

### 生产环境
**推荐使用混合集成服务**，以获得更高的预测准确度

### 渐进迁移
1. 先使用混合集成脚本进行测试
2. 对比新旧服务的预测准确度
3. 逐步将生产环境迁移到混合服务
4. 保留旧服务作为备用方案

## 技术支持

- 混合服务支持并发控制（默认10）
- 支持自定义预测天数（1-30天）
- 支持动态调整融合权重
- 完整的错误处理和日志记录

## 注意事项

1. **数据库依赖**: 所有服务都需要数据库连接，请确保数据库正常运行
2. **数据质量**: 混合服务对数据质量要求更高，确保股票数据完整性
3. **计算资源**: 混合服务计算量较大，建议在服务器上运行
4. **向后兼容**: 旧版服务和脚本仍然可用，便于平滑迁移

## 版本信息

- 混合集成服务版本: v2.0
- 创建日期: 2026-02-18
- 支持的Python版本: 3.8+
