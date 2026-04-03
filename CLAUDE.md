# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概览

股票智能分析系统，技术栈：
- **前端**: React 18 + TypeScript + Vite + Chart.js/Recharts
- **后端**: FastAPI + SQLAlchemy + PostgreSQL 17
- **AI 层**: DeepSeek/QWEN 模型用于股票分析和预测
- **机器学习**: KNN、LSTM-KNN、DQN 用于价格预测和交易策略

---

## 常用命令

### 后端开发

```bash
cd backend
source venv/bin/activate                    # 激活虚拟环境
pip install -r requirements.txt             # 安装依赖
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000  # 启动开发服务器

# 测试
pytest                                      # 运行所有测试
pytest tests/test_xxx.py -v                 # 运行单个测试
pytest --cov=app tests/                     # 测试覆盖率
```

### 前端开发

```bash
cd frontend
npm install                                 # 安装依赖
npm run dev                                 # 启动开发服务器 (http://localhost:3000)
npm run build                               # 生产环境构建
npm run preview                             # 预览生产构建
```

### 数据库操作

```bash
# 连接数据库 (重要：直接指定数据库名)
psql -U chenli -d stock_analysis

# 执行迁移
psql -U chenli -d stock_analysis < backend/database/migrations/XX_description.sql

# 验证表结构
psql -U chenli -d stock_analysis -c "\d table_name"

# 重置数据库（谨慎！）
cd backend && python init_database.py --reset
```

### ML 脚本

```bash
cd backend && python scripts/run_knn_batch_predict.py    # KNN 批量预测
cd backend && python scripts/lstm_knn_backtest.py        # LSTM-KNN 训练
./DQN_Training.sh                                         # DQN 训练
```

---

## 架构概览

### 后端结构

```
backend/app/
├── api/v1/              # API 路由（60+ 模块）
├── services/            # 业务逻辑层（111 个服务）
│   ├── akshare_service.py      # 主要数据源
│   ├── data_source_manager.py  # 多源管理、故障切换
│   ├── knn_prediction_service.py
│   ├── lstm_knn/               # LSTM-KNN 混合模型
│   └── dqn/                    # DQN 强化学习
├── models/              # SQLAlchemy ORM 模型
├── ai/                  # AI 服务（DeepSeek/QWEN）
│   └── prompts/                 # 提示词模板
└── core/                # 配置和工具
```

### 前端结构

前端使用状态管理而非传统路由。`MainLayout.tsx` 通过 `currentPage` 状态管理页面切换。

**添加新页面**:
1. 在 `frontend/src/pages/` 创建页面组件
2. 在 `MainLayout.tsx` 中导入并添加到状态管理
3. 在 `LeftSidebar.tsx` 中添加菜单按钮

**CSS 文件约定**: 所有 CSS 放在 `frontend/src/styles/`，从 pages 导入时使用 `import '../styles/XXX.css'`

### 数据源架构

**故障切换顺序**: AkShare → 东方财富 → 新浪 → 腾讯 → 本地缓存

由 `data_source_manager` 统一管理，支持自动健康监控和故障切换。

### 关键设计模式

**数据库会话**: API 路由使用 `get_db()` 依赖注入
```python
@router.post("/predict")
async def predict(request: PredictionRequest, db: Session = Depends(get_db)):
```

**AI 服务**: 通过 `unified_ai_service` 统一管理，DeepSeek 优先，QWEN 兜底

---

## 重要约定

**交互语言**: 所有交互必须使用中文

### 数据库连接

**关键**: 使用 `psql -U chenli -d stock_analysis`。`$DATABASE_URL` 环境变量指向错误的数据库，脚本中不要使用。

### 数据存储

- 金融数据以**元**为单位存储，前端转换为万元/亿元显示
- 不使用模拟数据，始终使用真实数据源（AkShare 为主）

### API 端点

所有 API 以 `/api/v1/` 为前缀：
- `/api/v1/knn-enhanced/predict` - 单股 KNN 预测
- `/api/v1/knn-batch-predict/predict-batch` - 批量预测
- `/api/v1/ai-reports/generate` - 流式 AI 报告
- `/api/v1/ws?client_id=xxx` - WebSocket 进度更新

### 数据库迁移

迁移文件命名: `XX_description.sql`（当前序号：74）

### 模型创建流程

1. 在 `backend/app/models/` 创建模型，继承自 `Base`
2. 在 `backend/app/models/__init__.py` 导入并添加到 `__all__`
3. 创建 SQL 迁移文件
4. 用正确的数据库连接执行迁移

### 路径空格处理

项目根目录包含空格，命令中用双引号包裹路径：`cd "/path with space"`

---

## 核心服务

| 服务 | 职责 |
|-----|------|
| `data_source_manager` | 多源协调、健康监控、故障切换 |
| `knn_prediction_service` | 单股价格预测（1/3/5 天） |
| `knn_batch_predict_service` | 带进度追踪的批量预测 |
| `lstm_knn/service.py` | LSTM-KNN 混合模型训练/推理 |
| `dqn/trainer.py` | DQN 强化学习策略 |
| `unified_ai_service` | AI 分析流式输出 |
| `scheduler_manager` | 后台任务调度 |

---

## 常见问题

### 导入错误

- **ModuleNotFoundError**: 检查实际文件路径，使用 `app.services.xxx` 格式（下划线）
- **循环导入**: 避免全局单例，使用工厂函数或 `Depends()` 延迟初始化

### 数据库问题

- **序列同步错误**: `SELECT setval('sequence_name', (SELECT MAX(id) FROM table) + 1)`
- **约束冲突**: 检查模型中的 `CheckConstraint`

### API 路由冲突

- **404**: 验证前端路径与后端路由注册匹配
- **前缀重复**: 只在 `APIRouter()` 或 `include_router()` 中设置前缀，不要两边都设置

### 需求理解

当用户指定位置（如"左侧侧边栏"）时，必须在该位置添加，而非其他相似位置。操作流程：
1. 搜索用户提到的位置关键词
2. 找到对应组件文件（通常是 `LeftSidebar.tsx`）
3. 在展开菜单的子菜单中添加

---

## AI 配置

模型存储: `/Users/chenli/Desktop/AI 编程/AITools/models/`

```bash
MINERU_MODEL_SOURCE=local
SELECTED_MODEL=deepseek  # 兜底：qwen, local
```

提示词位于 `backend/app/ai/prompts/`

---

## 错误日志

详细的错误记录和解决方案见 `CLAUDE_errors_log.md`，包含：
- MainLayout.tsx 文件为空导致应用崩溃
- CSS 类隐藏导致页面不显示
- CSS 导入路径错误
- 布局样式不完整导致空白
- 配色未更新问题
- API 参数和路径错误

---

## 端点参考

- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health
- 前端开发: http://localhost:3000
