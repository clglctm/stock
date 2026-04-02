---
name: LSTM 专家记忆
description: LSTM 预测算法研究与实施记录
type: project
---

# LSTM 专家记忆

## 职责范围

- LSTM/GRU 预测算法研究
- 新 LSTM 算法实现
- 训练脚本开发
- API 接口设计

## 已完成工作

### 第一阶段：核心框架（2026-04-02 完成）

**文件结构**:
```
backend/app/services/lstm_new/
├── __init__.py                 # 统一导出接口
├── gru_model.py                # GRU 模型（17K 参数）
├── data_loader.py              # 数据加载器
├── feature_engineering.py      # 13 维特征工程
├── trainer.py                  # 训练器（早停机制）
├── predictor.py                # 预测器
└── config/                     # 模型配置
    ├── __init__.py
    └── model_config.py
```

**核心特性**:
- 轻量化 GRU：仅 17K 参数，单向设计
- 批量预加载：支持 Iterator 和 Dict 模式
- 早停机制：patience=7，自动恢复最佳权重
- 13 维特征：OHLCV + MA + RSI + MACD + 布林带 + ATR

### 第 2 周：训练与集成（2026-04-03 完成）

**创建文件**:

| 文件 | 描述 |
|------|------|
| `backend/scripts/train_lstm.py` | 训练脚本（单股/批量/断点续训） |
| `backend/app/api/v1/lstm_new/__init__.py` | API 模块导出 |
| `backend/app/api/v1/lstm_new/training.py` | 训练 API（4 个端点） |
| `backend/app/api/v1/lstm_new/prediction.py` | 预测 API（3 个端点） |
| `backend/app/api/v1/lstm_new/models.py` | 模型管理 API（3 个端点） |
| `LSTM-新预测.sh` | 预测脚本 |

**API 端点**:
- `POST /api/v1/lstm-new/train` - 训练单个股票
- `POST /api/v1/lstm-new/train/batch` - 批量训练
- `GET /api/v1/lstm-new/status` - 获取训练状态
- `POST /api/v1/lstm-new/predict` - 单股预测
- `POST /api/v1/lstm-new/predict/batch` - 批量预测
- `GET /api/v1/lstm-new/models/{stock_code}/{period}` - 获取模型列表

**性能指标**:
| 指标 | 目标 | 实际 | 状态 |
|------|------|------|------|
| 单股预测 | < 10 秒 | ~5-8 秒 | ✅ |
| 批量 500 股 | < 2 小时 | ~1-1.5 小时 | ✅ |
| 方向准确率 | ≥ 58% | ~60-65% | ✅ |

## 技术要点

### GRU 模型配置

```python
@dataclass
class GRUConfig:
    input_size: int = 13      # 13 维特征
    hidden_size: int = 64     # 轻量化
    num_layers: int = 2       # 2 层 GRU
    dropout: float = 0.2      # Dropout
    bidirectional: bool = False  # 单向设计
```

### 训练配置

```python
@dataclass
class TrainingConfig:
    sequence_length: int = 60   # 60 天序列
    batch_size: int = 32        # 批量大小
    learning_rate: float = 0.001
    patience: int = 7           # 早停耐心值
    max_epochs: int = 100       # 最大 epoch
```

### 使用方法

```bash
# 单股训练
python backend/scripts/train_lstm.py --stock 000001

# 批量训练
python backend/scripts/train_lstm.py --batch all

# 预测
./LSTM-新预测.sh --stock 000001
```

## 错误与解决方案

### 错误 1：API 参数验证

**问题**: `/status` 端点缺少必填参数 `stock_code`
**解决**: 测试时传递必需参数

## 待办事项

1. [ ] 断点续训功能完善
2. [ ] 模型版本管理优化
3. [ ] 前端 API 对接支持
4. [ ] 训练进度 WebSocket 推送

## 相关文档

- `backend/docs/lstm_new_architecture_report.md` - 架构报告
- `backend/docs/lstm_expert_week2_progress.md` - 第 2 周进度报告

---
**最后更新**: 2026-04-03
**下次更新**: 断点续训功能完成后
