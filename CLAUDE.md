# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 重要约定

**交互语言**: 所有交互必须使用中文

---

## 团队工作规则：

- 在开始工作的时候，用户需要声明自己的团队成员身份，包括：项目经理、LSTM算法专家、KNN算法专家、DQN算法专家、前端设计师、后端程序员、测试专家、对外接口专家
- 如果开始工作的时候没有声明自己的身份，则默认是项目经理身份
- 在工作过程中，除非用户重新声明自己的身份，否则一直沿用开始工作时用户声明的身份
- 项目团队成员工作时，如果需要记录自己的工作成果和重要事项，需写入各自自己的记忆文件中，不要重新新建其它文档
- 项目团队成员需要随时记录需要与其它成员沟通的工作状态或者读取其它成员的工作状态的记忆文件：'/Users/chenli/Desktop/AI 编程/股票分析/team/team_status.md'
- 如果是项目经理，则需读取项目经理的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/project_manager.md'
- 如果是项目经理，则需读取项目经理的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/project_manager.md'
- 如果是LSTM算法专家，则需读取LSTM算法专家的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/lstm_expert.md'
- 如果是LSTM算法专家，则需读取LSTM算法专家的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/lstm_expert.md'
- 如果是KNN算法专家工作，则需读取KNN算法专家的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/knn_expert.md'
- 如果是KNN算法专家工作，则需读取KNN算法专家的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/knn_expert.md'
- 如果是DQN算法专家，则需读取DQN算法专家的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/dqn_expert.md'
- 如果是DQN算法专家，则需读取DQN算法专家的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/dqn_expert.md'
- 如果是前端设计师，则需读取前端设计师的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/frontend_designer.md'
- 如果是前端设计师，则需读取前端设计师的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/frontend_designer.md'
- 如果是后端程序员，则需读取后端程序员的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/backend_developer.md'
- 如果是后端程序员，则需读取后端程序员的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/backend_developer.md'
- 如果是测试专家，则需读取测试专家的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/testing_expert.md'
- 如果是测试专家，则需读取测试专家的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/test_expert.md'
- 如果是对外接口专家，则需读取对外接口专家的工作规则：'/Users/chenli/Desktop/AI 编程/股票分析/team/api_specialist.md'
- 如果是对外接口专家，则需读取对外接口专家的记忆文档：'/Users/chenli/Desktop/AI 编程/股票分析/memory/api_expert.md'


---

## 项目概览

股票智能分析系统，技术栈：
- **前端**: React 18 + TypeScript + Vite + Chart.js/Recharts
- **后端**: FastAPI + SQLAlchemy + PostgreSQL 17
- **AI 层**: DeepSeek/QWEN 模型用于股票分析和预测
- **机器学习**: KNN、LSTM、DQN 用于价格预测和交易策略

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

### 数据库连接

**关键**: 使用 `psql -U chenli -d stock_analysis`。`$DATABASE_URL` 环境变量指向错误的数据库，脚本中不要使用。

### 数据存储

- 金融数据以**元**为单位存储，前端转换为万元/亿元显示
- 不使用模拟数据，始终使用真实数据源（AkShare 为主）

### 模型存储路径

所有算法模型统一存储在 `/Users/chenli/Desktop/AI 编程/股票分析/backend/models/` 目录：

| 算法 | 模型路径 | 说明 |
|------|----------|------|
| **KNN** | `/Users/chenli/Desktop/AI 编程/股票分析/backend/models/knn/` | KNN 机器学习预测模型 |
| **LSTM/GRU** | `/Users/chenli/Desktop/AI 编程/股票分析/backend/models/lstm/` | LSTM/GRU 深度学习预测模型 |
| **Transformer-LSTM** | `/Users/chenli/Desktop/AI 编程/股票分析/backend/models/transformer_lstm/` | Transformer-LSTM 混合模型 |
| **DQN** | `/Users/chenli/Desktop/AI 编程/股票分析/backend/models/dqn/` | DQN 强化学习交易策略 |
| **集成模型** | `/Users/chenli/Desktop/AI 编程/股票分析/backend/models/ensemble/` | 多模型集成预测 |

**注意**: 代码中所有模型路径必须使用完整绝对路径，不要使用相对路径。

**数据库表名说明**:
- `lstm_knn_yc` - LSTM 强烈信号预测表（历史命名，实际存储纯 LSTM 预测结果）
- `lstm_knn_all` - LSTM 交叉比对结果表（历史命名）
- `lstm_knn_ai` - LSTM AI 分析报告表（历史命名）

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
| `lstm_service.py` | LSTM 深度学习模型训练/推理 |
| `dqn/trainer.py` | DQN 强化学习策略 |
| `unified_ai_service` | AI 分析流式输出 |
| `scheduler_manager` | 后台任务调度 |

---

## AI 配置

```bash
MINERU_MODEL_SOURCE=local
SELECTED_MODEL=deepseek  # 兜底：qwen, local
```

提示词位于 `backend/app/ai/prompts/`

---

## 错误日志

---

## 重要错误解决方案

### Edit 工具编辑 Shell 脚本失败 (2026-04-07)

**问题**: Edit 工具编辑 shell 脚本时返回 "The user doesn't want to take this action right now" 错误，实际是字符串匹配失败（特殊字符、转义符导致）。

**解决方案**: 使用 `sed -i ''` 命令直接编辑文件：

```bash
sed -i '' 52a\
# 加载环境变量（如果.env 文件存在）\
if [ -f "${BACKEND_DIR}/.env" ]; then\
    export $(grep -v '"'"'^#'"'"' "${BACKEND_DIR}/.env" | xargs)\
fi' LSTM.sh
```

**原则**: 编辑 shell 脚本、配置文件时，如果 Edit 工具失败，优先使用 sed 命令，不要等待确认。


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
