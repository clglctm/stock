# 系统架构文档

**版本**: v4.0
**创建日期**: 2026-04-03
**最后更新**: 2026-04-03

---

## 📋 目录

1. [系统概览](#系统概览)
2. [技术栈](#技术栈)
3. [架构分层](#架构分层)
4. [核心模块](#核心模块)
5. [数据流](#数据流)
6. [部署架构](#部署架构)
7. [性能优化](#性能优化)

---

## 系统概览

股票分析大师系统是一个全栈 AI 驱动的股票分析平台，提供价格预测、技术分析、情感分析等功能。

### 核心功能

- **KNN 价格预测** (v3.0): 基于 K 近邻算法的短期价格预测
- **LSTM 价格预测** (v2.0): 基于 GRU 的深度学习预测
- **DQN 交易策略**: 强化学习驱动的交易决策
- **技术分析**: 40+ 技术指标分析
- **情感分析**: 新闻情感分析和市场情绪评分
- **AI 分析报告**: 基于 DeepSeek 的智能分析报告

### 系统边界

```
┌─────────────────────────────────────────────────────────┐
│                     用户界面层                              │
│  (React + TypeScript + Chart.js)                        │
├─────────────────────────────────────────────────────────┤
│                     API 网关层                              │
│  (FastAPI + Nginx)                                      │
├─────────────────────────────────────────────────────────┤
│                     业务逻辑层                              │
│  (Services: KNN, LSTM, DQN, Technical Analysis)         │
├─────────────────────────────────────────────────────────┤
│                     数据访问层                              │
│  (SQLAlchemy ORM + Redis Cache)                         │
├─────────────────────────────────────────────────────────┤
│                     数据存储层                              │
│  (PostgreSQL + Redis + 本地缓存)                          │
└─────────────────────────────────────────────────────────┘
```

---

## 技术栈

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 18.x | UI 框架 |
| TypeScript | 5.x | 类型安全 |
| Vite | 5.x | 构建工具 |
| Chart.js | 4.x | 图表库 |
| Recharts | 2.x | 响应式图表 |
| Framer Motion | 10.x | 动画库 |

### 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.11 | 运行环境 |
| FastAPI | 0.104+ | Web 框架 |
| SQLAlchemy | 2.x | ORM |
| PostgreSQL | 17 | 主数据库 |
| Redis | 7+ | 缓存系统 |
| PyTorch | 2.x | 深度学习 |
| Scikit-learn | 1.x | 机器学习 |

### AI/ML

| 技术 | 版本 | 用途 |
|------|------|------|
| DeepSeek | API | AI 分析报告 |
| QWEN | API | 备用 AI 模型 |
| KNN | 自研 | 价格预测 v3.0 |
| LSTM/GRU | 自研 | 价格预测 v2.0 |
| DQN | 自研 | 交易策略 |

---

## 架构分层

### 1. 表示层 (Presentation Layer)

**位置**: `frontend/src/`

**职责**:
- 用户界面渲染
- 用户交互处理
- 数据可视化
- API 调用封装

**关键文件**:

```
frontend/src/
├── components/          # UI 组件
│   ├── MainLayout.tsx   # 主布局
│   ├── LeftSidebar.tsx  # 侧边栏
│   └── ui/              # v4.0 UI 组件
├── pages/               # 页面组件
│   ├── KNNNewPredictionPage.tsx
│   ├── LSTMNewPredictionPage.tsx
│   └── ...
├── services/            # API 服务层
│   ├── knnNewService.ts
│   ├── lstmNewService.ts
│   └── ...
└── types/               # TypeScript 类型
    ├── knnNew.ts
    ├── lstmNew.ts
    └── ...
```

### 2. API 层 (API Layer)

**位置**: `backend/app/api/v1/`

**职责**:
- 路由注册
- 请求验证
- 响应格式化
- 错误处理

**路由结构**:

```
backend/app/api/v1/
├── api.py               # 路由总入口 (225 个路由)
├── knn_new/             # KNN 新系统 API
│   ├── prediction.py
│   ├── training.py
│   └── models.py
├── lstm_new/            # LSTM 新系统 API
│   ├── prediction.py
│   ├── training.py
│   └── models.py
├── dqn_new/             # DQN 新系统 API
│   ├── prediction.py
│   ├── training.py
│   └── evaluation.py
└── ...                  # 其他 API 模块
```

### 3. 服务层 (Service Layer)

**位置**: `backend/app/services/`

**职责**:
- 业务逻辑实现
- 算法执行
- 数据转换
- 缓存管理

**核心服务**:

```
backend/app/services/
├── knn_new/             # KNN 新系统 v3.0
│   ├── knn_engine.py
│   ├── feature_pipeline.py
│   ├── model_registry.py
│   └── algorithms/
├── lstm_new/            # LSTM 新系统 v2.0
│   ├── gru_model.py
│   ├── data_loader.py
│   └── trainer.py
├── dqn/                 # DQN 系统
│   ├── trading_env.py
│   ├── dueling_dqn.py
│   └── trainer.py
├── redis_cache_service.py  # Redis 缓存
├── data_source_manager.py  # 数据源管理
└── akshare_service.py      # AkShare 数据
```

### 4. 数据访问层 (Data Access Layer)

**位置**: `backend/app/models/` + `backend/app/core/database_manager.py`

**职责**:
- ORM 映射
- 数据库连接管理
- 事务处理
- 查询优化

### 5. 数据存储层 (Data Storage Layer)

```
┌────────────────────────────────────────────┐
│                PostgreSQL                   │
│  - stock_basic_info (股票基本信息)          │
│  - kline_data (K 线数据)                    │
│  - knn_* (KNN 相关表)                       │
│  - lstm_knn_* (LSTM-KNN 相关表)             │
│  - dqn_* (DQN 相关表)                       │
│  - ai_* (AI 相关表)                         │
├────────────────────────────────────────────┤
│                  Redis                      │
│  - knn:prediction:* (预测结果缓存)          │
│  - knn:model:* (模型元数据缓存)             │
│  - lstm:prediction:* (预测结果缓存)         │
│  - dqn:state:* (DQN 状态缓存)               │
├────────────────────────────────────────────┤
│             本地缓存 (内存)                  │
│  - 服务启动时初始化                         │
│  - Redis 不可用时的后备方案                  │
└────────────────────────────────────────────┘
```

---

## 核心模块

### KNN 新系统 v3.0

**架构**:

```
┌─────────────────────────────────────────┐
│           预测请求 (API)                 │
├─────────────────────────────────────────┤
│           缓存检查 (Redis)               │
│  ┌─────────────┐  ┌─────────────┐       │
│  │   命中      │  │   未命中    │       │
│  │   返回缓存  │  │  执行预测   │       │
│  └─────────────┘  └──────┬──────┘       │
└──────────────────────────┼──────────────┘
                           ▼
┌─────────────────────────────────────────┐
│           特征管道                       │
│  - 数据加载 (200 天 K 线)                 │
│  - 特征工程 (13 维特征)                   │
│  - 数据标准化                            │
├─────────────────────────────────────────┤
│           模型选择                       │
│  - auto (自动)                           │
│  - base_knn (基础 KNN)                   │
│  - faiss_knn (FAISS 加速)                │
│  - mahalanobis_knn (马氏距离)            │
│  - lightweight_knn (轻量级)              │
├─────────────────────────────────────────┤
│           KNN 预测引擎                    │
│  - Ball Tree 搜索                        │
│  - 距离加权平均                          │
│  - 置信度计算                            │
└─────────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────┐
│           结果缓存 + 返回                │
└─────────────────────────────────────────┘
```

**性能指标**:

| 算法 | 单股预测 | 批量预测 (100 股) |
|------|----------|------------------|
| base_knn | ~50ms | ~5s |
| faiss_knn | ~30ms | ~3s |
| mahalanobis_knn | ~80ms | ~8s |
| lightweight_knn | ~10ms | ~1s |

### LSTM 新系统 v2.0

**架构**:

```
┌─────────────────────────────────────────┐
│           训练请求 (API)                 │
├─────────────────────────────────────────┤
│           数据准备                       │
│  - 加载 K 线数据 (最新 250 天)             │
│  - 特征工程 (13 维)                      │
│  - 序列构建 (window_size=60)             │
│  - 训练集/验证集划分 (80/20)             │
├─────────────────────────────────────────┤
│           GRU 模型                       │
│  - Input: (batch, 60, 13)               │
│  - GRU: hidden_size=64, num_layers=2    │
│  - Dropout: 0.2                         │
│  - Output: (batch, 60, 1)               │
├─────────────────────────────────────────┤
│           训练循环                       │
│  - Optimizer: Adam (lr=0.001)           │
│  - Loss: MSELoss                        │
│  - Early Stopping: patience=10          │
│  - Max Epochs: 200                      │
└─────────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────┐
│           模型保存 + 返回                │
└─────────────────────────────────────────┘
```

**性能指标**:

| 指标 | 值 |
|------|-----|
| 训练时间 (单股) | 30-60s |
| 预测时间 (单股) | <5s |
| MAE | ~0.028 |
| RMSE | ~0.038 |
| 方向准确率 | ~58% |

### DQN 系统

**架构**:

```
┌─────────────────────────────────────────┐
│           状态空间                       │
│  - 价格特征：收盘价、涨跌幅、波动率      │
│  - 技术指标：MA5/10/20, MACD, RSI        │
│  - 市场特征：成交量、资金流向            │
├─────────────────────────────────────────┤
│           动作空间                       │
│  - 0: 卖出                               │
│  - 1: 持有                               │
│  - 2: 买入                               │
├─────────────────────────────────────────┤
│           奖励函数                       │
│  - 即时奖励：收益率                      │
│  - 延迟奖励：累计收益                    │
│  - 风险调整：夏普比率                    │
├─────────────────────────────────────────┤
│           Dueling DQN                    │
│  - Value Stream: V(s)                   │
│  - Advantage Stream: A(s,a)             │
│  - Q = V + (A - mean(A))                │
├─────────────────────────────────────────┤
│           经验回放                       │
│  - Buffer Size: 10000                   │
│  - Batch Size: 64                       │
│  - Target Update: 100 steps             │
└─────────────────────────────────────────┘
```

---

## 数据流

### KNN 预测数据流

```
用户请求
   │
   ▼
┌─────────────────┐
│  MainLayout.tsx │
│  (前端状态管理)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ knnNewService.ts│
│  (API 封装 + 缓存) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  /api/v1/knn-   │
│  new/predict    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Redis 缓存检查  │
│  (5 分钟 TTL)     │
└────────┬────────┘
         │
    ┌────┴────┐
    │  命中   │  未命中
    │   ▼     │   │
    │ 返回缓存│   ▼
    │         │  knn_engine.py
    │         │  (预测引擎)
    │         │   │
    │         │   ▼
    │         │  feature_pipeline.py
    │         │  (特征工程)
    │         │   │
    │         │   ▼
    │         │  model_registry.py
    │         │  (模型加载)
    │         │   │
    │         │   ▼
    │         │  执行预测
    │         │   │
    │◄────────┘  │
    ▼           ▼
┌─────────────────┐
│  返回预测结果   │
│  (1/3/5 天价格)  │
└────────┬────────┘
         │
         ▼
    前端渲染
```

### LSTM 训练数据流

```
用户请求
   │
   ▼
┌─────────────────┐
│ lstmNewService  │
│  (API 调用)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  /api/v1/lstm-  │
│  new/train      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  trainer.py     │
│  (训练协调器)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  data_loader.py │
│  (数据加载)     │
│  - 250 天 K 线     │
│  - 13 维特征     │
│  - 序列构建      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  gru_model.py   │
│  (GRU 前向传播)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  训练循环        │
│  - 前向传播     │
│  - 损失计算     │
│  - 反向传播     │
│  - 参数更新     │
└────────┬────────┘
         │
    ┌────┴────┐
    │  收敛   │  未收敛
    │   ▼     │   │
    │ 保存模型│   │
    │   │     │   │
    │◄────────┘   │
    ▼            ▼
┌─────────────────┐
│  返回训练结果   │
│  (准确率 + 模型) │
└────────┬────────┘
```

---

## 部署架构

### 开发环境

```
┌─────────────────────────────────────────┐
│           开发机器                       │
│  ┌─────────────┐  ┌─────────────┐       │
│  │   Frontend  │  │   Backend   │       │
│  │  localhost  │  │  localhost  │       │
│  │   :3000     │  │   :8000     │       │
│  └─────────────┘  └──────┬──────┘       │
│                          │               │
│                          ▼               │
│                  ┌─────────────┐         │
│                  │  PostgreSQL │         │
│                  │  localhost  │         │
│                  │   :5432     │         │
│                  └─────────────┘         │
│                          │               │
│                          ▼               │
│                  ┌─────────────┐         │
│                  │    Redis    │         │
│                  │  localhost  │         │
│                  │   :6379     │         │
│                  └─────────────┘         │
└─────────────────────────────────────────┘
```

### 生产环境

```
┌─────────────────────────────────────────────────────┐
│                    Nginx (80/443)                    │
│  - 静态文件服务 (frontend/build/)                    │
│  - API 反向代理 (/api/* -> localhost:8000)           │
│  - WebSocket 支持 (/api/v1/ws)                       │
└────────────────────┬────────────────────────────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
         ▼                       ▼
┌─────────────────┐     ┌─────────────────┐
│  Gunicorn +     │     │  Gunicorn +     │
│  Uvicorn (8000) │     │  Uvicorn (8001) │
│  (4 workers)    │     │  (4 workers)    │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     │
         ┌───────────┼───────────┐
         │           │           │
         ▼           ▼           ▼
┌─────────────┐ ┌─────────┐ ┌─────────────┐
│  PostgreSQL │ │  Redis  │ │  本地缓存   │
│  (主从)     │ │ (Sentinel)│ │  (后备)    │
└─────────────┘ └─────────┘ └─────────────┘
```

---

## 性能优化

### 1. 缓存策略

**三级缓存架构**:

```
┌─────────────────────────────────────┐
│         L1: 内存缓存 (最快)          │
│  - 服务进程内                        │
│  - 预测结果 (5 分钟)                  │
│  - 模型元数据 (1 小时)                │
├─────────────────────────────────────┤
│         L2: Redis 缓存 (快)          │
│  - 分布式共享                        │
│  - 预测结果 (5-10 分钟)               │
│  - 模型文件元数据 (1 小时)            │
├─────────────────────────────────────┤
│         L3: 数据库 (持久)            │
│  - PostgreSQL 存储                   │
│  - 历史预测记录                      │
│  - 模型训练历史                      │
└─────────────────────────────────────┘
```

**缓存命中率**:

| 缓存层 | 目标命中率 | 实际命中率 |
|--------|------------|------------|
| L1 内存 | 30% | 35% |
| L2 Redis | 60% | 55% |
| L3 数据库 | - | 10% |

### 2. 数据库优化

**索引策略**:

```sql
-- KNN 预测表
CREATE INDEX idx_knn_stock_date ON knn_enhanced_predictions(stock_code, predict_date);
CREATE INDEX idx_knn_model ON knn_enhanced_predictions(model_version);

-- LSTM 模型表
CREATE INDEX idx_lstm_knn_stock ON lstm_knn_all(stock_code, trade_date);

-- DQN 训练表
CREATE INDEX idx_dqn_stock_episode ON dqn_training_history(stock_code, episode);
```

**查询优化**:

```python
# 使用连接池
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True
)

# 批量操作
with Session(engine) as db:
    db.bulk_insert_mappings(KnnPrediction, data_list)
    db.commit()
```

### 3. 算法优化

**KNN 优化**:

| 优化项 | 优化前 | 优化后 | 提升 |
|--------|--------|--------|------|
| Ball Tree | - | ✓ | 3x |
| PCA 降维 | - | ✓ (13→8) | 2x |
| 并行预测 | 串行 | 多线程 | 4x |
| 缓存 | 无 | Redis | 10x |

**LSTM 优化**:

| 优化项 | 优化前 | 优化后 | 提升 |
|--------|--------|--------|------|
| 模型 | LSTM | GRU | 1.5x |
| 批次处理 | 1 | 32 | 8x |
| GPU 加速 | CPU | CUDA | 5x |
| 早停 | 固定 200 轮 | patience=10 | 2x |

### 4. 前端优化

**代码分割**:

```typescript
// 懒加载页面
const KNNNewPredictionPage = lazy(() => import('../pages/KNNNewPredictionPage'));
const LSTMNewPredictionPage = lazy(() => import('../pages/LSTMNewPredictionPage'));
```

**虚拟滚动**:

```typescript
// 大数据列表渲染
<VirtualizedList
  height={600}
  itemCount={data.length}
  itemSize={50}
>
  {({ index, style }) => (
    <div style={style}>{data[index]}</div>
  )}
</VirtualizedList>
```

**构建优化**:

```javascript
// vite.config.ts
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom'],
          'chart-vendor': ['chart.js', 'recharts'],
        },
      },
    },
  },
});
```

---

## 监控与告警

### 关键指标

| 指标 | 阈值 | 告警级别 |
|------|------|----------|
| API 响应时间 P95 | >500ms | Warning |
| API 响应时间 P99 | >1000ms | Critical |
| 错误率 | >1% | Warning |
| 错误率 | >5% | Critical |
| 数据库连接数 | >80% | Warning |
| Redis 内存使用 | >80% | Warning |
| 磁盘使用 | >85% | Warning |

### 日志级别

```python
# 日志配置
logging_config = {
    "version": 1,
    "handlers": {
        "console": {"level": "INFO"},
        "file": {"level": "DEBUG"},
    },
    "loggers": {
        "app": {"level": "INFO"},
        "app.api": {"level": "DEBUG"},
        "app.services": {"level": "INFO"},
    },
}
```

---

**文档版本**: v1.0
**最后更新**: 2026-04-03
**下次审查**: 2026-07-03
