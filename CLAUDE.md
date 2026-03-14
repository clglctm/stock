# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 在此代码库中工作时提供指导。

## 项目概览

这是一个股票智能分析系统，技术栈如下：
- **前端**: React 18 + TypeScript + Vite + React Query + Chart.js/Recharts
- **后端**: FastAPI + SQLAlchemy + PostgreSQL 17
- **AI 层**: DeepSeek/QWEN 模型用于股票分析和预测
- **机器学习模型**: KNN、LSTM-KNN、DQN 用于价格预测和交易策略

系统为个人投资者提供实时股票洞察、AI 驱动报告、技术分析和批量预测功能。

---

## 常用命令

### 开发环境

```bash
# 后端
cd backend
source venv/bin/activate  # Windows 使用 venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 前端
cd frontend
npm install
npm run dev              # http://localhost:3000
npm run build            # 生产环境构建
```

### 数据库操作

```bash
# 重要：使用此命令连接 stock_analysis 数据库
psql -U chenli -d stock_analysis

# 执行迁移
cd backend
psql -U chenli -d stock_analysis < database/migrations/[filename].sql

# 验证表结构
psql -U chenli -d stock_analysis -c "\d [table_name]"

# 重置数据库（谨慎操作！）
cd backend && python init_database.py --reset
```

### 测试与脚本

```bash
# KNN 批量预测
cd backend && python scripts/run_knn_batch_predict.py

# LSTM-KNN 训练
cd backend && python scripts/lstm_knn_backtest.py

# DQN 训练
./DQN_Training.sh

# 服务启动器
./scripts/fast_launcher.sh
./scripts/service_monitor.sh
```

---

## 架构概览

### 后端结构

```
backend/app/
├── api/v1/              # API 路由（40+ 模块）
├── services/            # 业务逻辑层
│   ├── akshare_service.py      # 主要数据源
│   ├── knn_prediction_service.py
│   ├── lstm_knn/service.py
│   ├── data_source_manager.py   # 多源管理
│   └── scheduler_manager.py    # 任务调度
├── models/              # SQLAlchemy ORM 模型
├── ai/                  # AI 服务和提示词
│   ├── deepseek_service.py
│   ├── qwen_service.py
│   └── prompts/                 # 提示词模板
├── core/                # 配置和工具
└── scripts/             # 批处理脚本
```

### 前端结构

前端使用状态管理而非传统路由。主布局 `MainLayout.tsx` 管理所有页面显示，通过 `currentPage` 状态切换。

**重要文件**:
- `MainLayout.tsx` - 主布局组件，管理页面切换和全局状态
- `LeftSidebar.tsx` - 左侧导航菜单，包含可展开的子菜单
- `App.tsx` - 应用根组件，包裹 Context Provider

**添加新页面流程**:
1. 在 `frontend/src/pages/` 中创建新页面组件
2. 在 `MainLayout.tsx` 中导入并添加到状态管理
3. 在 `LeftSidebar.tsx` 中添加对应的菜单按钮

**前端 Context**:
- `LayoutContext` - 布局状态管理
- `ThemeContext` - 主题配置
- `ConfigContext` - 应用配置

### 关键设计模式

**数据源管理**: 使用 `data_source_manager` 进行多源获取（AkShare → 东方财富 → 新浪 → 腾讯 → 本地缓存），支持自动故障切换。

**数据库会话**: API 路由中始终使用 `get_db()` 依赖注入：
```python
@router.post("/predict")
async def predict(request: PredictionRequest, db: Session = Depends(get_db)):
    # 使用 db 会话
```

**服务层**: 业务逻辑位于 `backend/app/services/`。API 路由委托给服务处理。

**AI 服务**: 通过 `unified_ai_service` 统一管理，DeepSeek 优先，QWEN 兜底。

---

## 重要约定
所有的交互过程必须使用中文。

### 数据库连接

**关键**: 直接使用 `psql -U chenli -d stock_analysis`。`$DATABASE_URL` 环境变量指向错误的数据库（`chenli`）。脚本中永远不要使用 `$DATABASE_URL`。

### 数据存储

- 所有金融数据在数据库中以**元**为单位存储
- 前端转换为**万元/亿元**显示
- 不使用模拟数据 - 始终使用真实数据源（AkShare 为主）

### API 端点

所有 v1 API 都以 `/api/v1/` 为前缀。常用端点：
- `/api/v1/knn-enhanced/predict` - 单股 KNN 预测
- `/api/v1/knn-batch-predict/predict-batch` - 带进度的批量预测
- `/api/v1/ai-reports/generate` - 流式 AI 报告（Markdown）
- `/api/v1/technical-analysis-batch/batch-update-technical-analysis` - 增量数据更新

### WebSocket 通信

WebSocket 位于 `/api/v1/ws?client_id=xxx` 用于实时进度更新。前端使用 `useWebSocketProgress` hook。

### 迁移文件

新迁移文件应遵循命名模式：`XX_description.sql`，其中 XX 为序号（当前：74）。创建 SQL 文件后，执行 `psql -U chenli -d stock_analysis < database/migrations/XX_description.sql`。

### 模型创建

1. 在 `backend/app/models/` 中创建模型文件，继承自 `Base`
2. 在 `backend/app/models/__init__.py` 中导入并添加到 `__all__`
3. 创建 SQL 迁移文件
4. 使用正确的数据库连接执行迁移

---

## 核心服务及其职责

| 服务 | 职责 |
|-----|------|
| `data_source_manager` | 多源协调、健康监控、故障切换 |
| `knn_prediction_service` | 单股价格预测（1/3/5 天） |
| `knn_batch_predict_service` | 带进度追踪的批量预测 |
| `enhanced_knn_service` | 高级 KNN（集成/DTW） |
| `lstm_knn/service.py` | LSTM-KNN 混合模型训练/推理 |
| `dqn/trainer.py` | DQN 强化学习策略 |
| `technical_analysis_batch_update` | 增量数据缺口填充 |
| `unified_ai_service` | AI 分析（DeepSeek/QWEN）流式输出 |
| `scheduler_manager` | 后台任务调度 |
| `ai_stock_selection_service` | AI 智能选股分析 |
| `ai_knn_report_service` | KNN 预测 AI 分析报告 |
| `startup_task_service` | 应用启动时数据初始化任务 |

---

## 常见问题与解决方案

### 导入错误

- **ModuleNotFoundError**: 检查实际文件路径。使用 `app.services.xxx` 格式（下划线，非连字符）。
- **循环导入**: 避免全局单例；使用工厂函数或 `Depends()` 进行延迟初始化。

### 数据库问题

- **序列同步错误**: 批量插入后，运行 `SELECT setval('sequence_name', (SELECT MAX(id) FROM table) + 1)`
- **约束冲突**: 检查模型中的 `CheckConstraint`（如：direction 必须是 '上涨'、'下跌'、'持有'）

### API 路由冲突

- **404 错误**: 验证前端路径与后端路由注册匹配
- **前缀重复**: 只设置一次前缀 - 要么在 `APIRouter()` 中，要么在 `include_router()` 中，不要两边都设置

### 带空格的文件路径

始终用双引号包裹路径：`cd "/path with space"`

**注意**: 项目根目录 `/Users/chenli/Desktop/AI 编程/股票分析/` 包含空格，某些命令或脚本可能需要使用引号。

### 需求理解

**注意用户需求中的位置描述**：当用户明确指出要在某个具体位置（如"左侧侧边栏"、"算法预测抽屉内"）添加功能时，必须在该位置添加，而不是在其他相似位置（如页面内的组件）。避免：

- 在 `AlgorithmPredictionTable.tsx` 组件内部添加按钮，而用户要求的是在 `LeftSidebar.tsx` 的抽屉菜单中
- 错误地理解"算法预测"为页面内的表格，而实际上是指左侧边栏的"算法预测"展开菜单

**操作流程**：
1. 先搜索用户提到的具体位置（如"左侧"、"侧边栏"、"抽屉"）
2. 找到对应的组件文件（通常是 `LeftSidebar.tsx`）
3. 在展开菜单的子菜单中添加按钮/选项
4. 在 `MainLayout.tsx` 中添加对应的处理函数和状态传递

---

## AI 配置

所有 AI 模型存储在 `/Users/chenli/Desktop/AI 编程/AITools/models/`。设置环境变量：
```bash
MINERU_MODEL_SOURCE=local
SELECTED_MODEL=deepseek  # 兜底：qwen, local
```

提示词位于 `backend/app/ai/prompts/`，包含针对不同分析类型的结构化模板。

---

## 测试与质量

- 运行后端：`pytest`（如果存在测试）或通过 `/docs` 手动 API 测试
- 运行前端：`npm test`（如果已配置）
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

---

## 错误日志与解决方案

### 前端错误记录

#### 2026-03-05: MainLayout.tsx 文件为空导致应用崩溃

**错误信息**:
```
SyntaxError: Importing binding name 'default' cannot be resolved by star export entries.
```

**根本原因**:
`MainLayout.tsx` 文件被清空（0字节），导致 React 无法导入组件。这可能由于：
1. 编辑器操作失误
2. 文件系统错误
3. 代码重构过程中的意外删除

**我犯的错误**:
1. 没有第一时间检查 `MainLayout.tsx` 文件大小和内容
2. 在错误排查时花费时间在错误的路径上（如检查主题配置、插件系统等）
3. 没有立即检查关键文件的存在性和完整性

**解决方法**:
1. 检查文件大小：`ls -la frontend/src/components/MainLayout.tsx`（发现是 0 字节）
2. 重建 `MainLayout.tsx` 文件，基于现有组件结构：
   - 从 `LeftSidebar.tsx` 推断 props 接口
   - 从 `MainLayout.css` 推断布局结构
   - 从各个页面组件推断页面切换逻辑
3. 修复相关类型错误：
   - `IndexStock` 接口使用 `code` 而非 `ts_code`
   - `StockDataDialog` 需要特定的 props 而非 `stock` 对象
   - `IndexAnalysisPage` 需要 `indexType` 和 `onBackToMain` props
4. 清理 `LayoutContext.tsx` 中与 `ThemeContext.tsx` 冲突的 `useTheme` 导出

**预防措施**:
1. 在遇到导入错误时，首先检查目标文件的完整性（文件大小、内容）
2. 使用 `ls -la` 命令检查可疑文件的状态
3. 对于关键组件文件，确保有备份或版本控制
4. 在删除或重构核心文件前，先验证其依赖关系

**经验教训**:
- 空文件导入会导致运行时错误而非编译错误（TypeScript 可能不会立即报错）
- 当遇到 `SyntaxError: Importing binding name 'default'...` 时，应优先检查被导入文件的完整性
- 组件 props 不匹配是常见错误，应仔细检查组件接口定义

#### 2026-03-05: KNN预测页面内容被CSS类隐藏导致不显示

**错误现象**:
KNN预测页面只显示页头（HolographicCard），主要内容区域（统计卡片、控制栏、表格等）不显示。控制台日志显示数据加载成功，状态更新正常，但页面内容闪现后变为空白。

**根本原因**:
`.v4-scroll-fade-in` CSS类（在 `/Users/chenli/Desktop/AI 编程/股票分析/frontend/src/styles/v4-shared.css` 中）设置了 `opacity: 0` 和 `transform: translateY(30px)`，默认状态下会让元素完全不可见。这个类被错误地应用到了以下元素：
- `.v4-stats-grid`（统计卡片，显示总预测数、成功率等）
- `.v4-page-controls`（页面控制栏，包含标签页导航、筛选输入、操作按钮）

这些元素位于页头和表格之间，且渲染在 `.v4-tab-content` 包装器外部，应该始终可见。

**我犯的错误**:
1. **没有第一时间检查CSS类的影响**：一开始怀疑是V4PageWrapper的overflow问题，尝试修复了很多地方的CSS（移除`overflow: hidden`、添加`overflow-y: auto`等），但没有第一时间检查可能导致元素不可见的CSS类
2. **没有系统地分析组件结构**：没有分析清楚哪些元素应该在什么位置显示，哪些元素应该在标签页内/外显示
3. **尝试了太多无关的修复方向**：包括修改高度约束、修复useEffect依赖项、创建独立CSS文件、添加内联样式等，这些都是无关的
4. **没有使用浏览器开发者工具**：如果能直接使用DevTools检查元素的样式，可以更快发现`opacity: 0`的问题

**解决方法**:
1. 搜索使用了 `.v4-scroll-fade-in` 类的代码位置
2. 从统计卡片和页面控制栏中移除该类：
   - `<div className="v4-stats-grid">`（移除 `v4-scroll-fade-in`）
   - `<div className="v4-page-controls">`（移除 `v4-scroll-fade-in`）

**预防措施**:
1. **遇到元素"闪现后变为空白"时，优先检查CSS类**：
   - 搜索是否有设置 `opacity: 0` 或 `display: none` 的类
   - 检查是否有动画类设置了初始隐藏状态
   - 使用浏览器开发者工具检查元素的computed styles
2. **理解CSS类的语义和用途**：
   - `.v4-scroll-fade-in` 是滚动触发动画的类，应该只在元素进入视口时添加
   - 默认应该是可见状态，通过JavaScript/IntersectionObserver动态添加类
3. **分析组件结构和元素位置**：
   - 区分哪些元素应该在标签页内，哪些应该在标签页外
   - 标签页外的元素应该始终可见，不应该有初始隐藏状态
4. **系统性调试而非尝试式修复**：
   - 先分析问题可能的原因（CSS、JS逻辑、数据流）
   - 确定最可能的原因后，针对性验证
   - 避免在不理解问题的情况下进行多处修改

**经验教训**:
- CSS动画类（如`*-fade-in`、`*-slide-up`）通常设置初始隐藏状态（opacity: 0），需要触发机制才能显示
- 当页面元素"闪现后消失"时，优先检查是否被CSS类设置为隐藏
- 共享CSS文件中的类可能被多个组件使用，修改时要考虑全局影响
- 使用浏览器开发者工具的Elements面板和Computed Styles可以快速定位CSS问题

#### 2026-03-05: CSS导入路径错误导致Vite解析失败

**错误信息**:
```
Failed to resolve import "./TodayPredictionResultsPage.css" from "src/pages/TodayPredictionResultsPage.tsx". Does the file exist?
Internal Server Error
```

**根本原因**:
在 `TodayPredictionResultsPage.tsx` 中使用了错误的CSS导入路径 `./TodayPredictionResultsPage.css`，但CSS文件实际位于 `styles/` 目录下，应该是 `../styles/TodayPredictionResultsPage.css`。

项目中CSS文件统一放在 `frontend/src/styles/` 目录，而页面组件放在 `frontend/src/pages/` 目录。

**我犯的错误**:
1. **没有检查项目目录结构**：没有确认CSS文件的实际位置，直接沿用了旧版本的导入方式
2. **没有参考其他页面的导入方式**：没有通过Grep搜索其他页面如何导入CSS，导致使用了错误的路径模式
3. **没有验证文件路径**：写入代码后没有验证导入路径是否与实际文件位置匹配
4. **盲目复制旧代码模式**：旧版本的文件可能有不同的目录结构，直接复制导致路径错误

**解决方法**:
1. 检查CSS文件实际路径：`ls -la frontend/src/styles/TodayPredictionResultsPage.css`
2. 修改导入路径从 `./TodayPredictionResultsPage.css` 改为 `../styles/TodayPredictionResultsPage.css`
3. 使用Grep搜索其他页面的CSS导入模式确认正确性

**预防措施**:
1. **在添加导入语句前，先确认目标文件的实际位置**：
   - 使用 `Glob` 工具搜索文件位置
   - 使用 `Read` 工具确认文件存在
   - 检查项目目录结构（`frontend/src/pages/` vs `frontend/src/styles/`）
2. **参考现有代码模式**：
   - 使用 `Grep` 搜索类似的导入语句
   - 确认项目中的一致性约定
   - 不要盲目复制旧代码，要验证是否仍然适用
3. **理解项目目录结构**：
   - `frontend/src/pages/` - 页面组件
   - `frontend/src/styles/` - CSS样式文件
   - `frontend/src/components/` - 通用组件
   - `frontend/src/services/` - API服务
4. **路径导入规则**：
   - 从 `pages/` 导入 `styles/` 中的CSS：`import '../styles/XXX.css'`
   - 从 `pages/` 导入同目录CSS（不推荐）：`import './XXX.css'`
   - 优先使用 `../styles/` 方式保持一致性

**经验教训**:
- 项目中CSS文件统一放在 `styles/` 目录，这是约定
- 导入路径 `./` 表示当前目录，`../` 表示上一级目录
- 从 `pages/` 到 `styles/` 需要使用 `../styles/` 路径
- 在添加新导入前，先确认文件位置和参考现有代码模式
- Vite对路径解析很严格，路径错误会导致500错误

#### 2026-03-05: KNN预测页面左侧菜单栏右边出现多余空白

**错误现象**:
KNN预测页面左侧菜单栏和页面内容之间出现大量空白区域。页面内容没有从侧边栏右侧开始显示，而是向右偏移。

**根本原因**:
`.main-content.knn-prediction-layout` 的样式不完整，缺少与 `today-prediction-results-layout` 相同的布局属性：
- 缺少 `position: fixed`
- 缺少 `top: 0`
- 缺少 `right: 0`
- 缺少 `width: calc(100vw - var(--sidebar-width))`
- 缺少 `z-index: 1`

这些属性确保页面从侧边栏右侧开始，占据到屏幕右边的整个区域。

**我犯的错误**:
1. **没有仔细查看图片**：用户提供了图片，但我没有仔细分析空白的具体位置，一开始误以为是标题上方的空白
2. **问题理解错误**：一开始以为是 `.v4-page-header`、`.v4-page-content` 的 padding/margin 问题
3. **尝试了错误的修复方向**：
   - 修改了 `.v4-page-header` 的 padding 和 margin
   - 修改了 `.v4-page-content` 的 padding 和 max-width
   - 添加了各种 `!important` 样式
   - 修改了 `.v4-page-wrapper` 的属性
4. **没有正确对比其他页面的布局**：检查了 `TodayPredictionResultsPage` 使用了相同的 V4PageWrapper，但没有及时发现两者在 MainLayout.css 中的样式差异
5. **没有使用图片分析工具**：可以使用 `mcp__4_5v_mcp__analyze_image` 工具来分析图片，确定空白的具体位置

**解决方法**:
为 `.main-content.knn-prediction-layout` 添加与 `today-prediction-results-layout` 相同的布局样式：
```css
.main-content.knn-prediction-layout {
  margin-left: var(--sidebar-width);
  padding-top: 0;
  background: transparent;
  color: var(--text-color-light);
  height: 100vh;
  overflow-y: auto !important;
  overflow-x: hidden !important;
  position: fixed;      /* 新增 */
  top: 0;              /* 新增 */
  right: 0;            /* 新增 */
  width: calc(100vw - var(--sidebar-width));  /* 新增 */
  z-index: 1;           /* 新增 */
}
```

**预防措施**:
1. **遇到布局问题时，优先查看参考页面**：
   - 找到功能正常的类似页面
   - 对比两者的布局差异
   - 特别注意 `.main-content.*-layout` 的样式定义
2. **仔细分析用户提供的图片**：
   - 使用图片分析工具确定空白的具体位置
   - 注意空白是相对于哪个元素的
   - 不要凭猜测确定问题位置
3. **系统性对比而非盲目修改**：
   - 先找出不同页面的样式差异
   - 确定哪些属性是必需的
   - 统一布局模式，而不是逐个修改
4. **理解 MainLayout 布局系统**：
   - `.main-layout` - 整体容器，使用 flexbox
   - `.main-content` - 内容区域，默认 `flex-grow: 1`
   - `.main-content.*-layout` - 特定页面的布局覆盖
   - 某些页面需要 `position: fixed` 来固定位置和宽度
5. **检查 `.main-content.*-layout` 样式一致性**：
   - 确保所有需要占据完整右侧区域的页面都有相同的布局属性
   - `position: fixed`、`top: 0`、`right: 0`、`width: calc(100vw - var(--sidebar-width))` 是常用组合
   - `z-index: 1` 确保内容在背景之上

**经验教训**:
- MainLayout 中不同页面的布局样式需要保持一致
- `.main-content.knn-prediction-layout` 应该与 `.main-content.today-prediction-results-layout` 使用相同的布局模式
- `position: fixed` + `width: calc(100vw - var(--sidebar-width))` 是确保内容占据完整右侧区域的标准做法
- 在遇到布局问题时，先对比正常工作的类似页面，找出差异
- 不要盲目修改 V4PageWrapper 等组件的内部样式，问题可能在外层容器
- 用户提供图片时，应该仔细分析图片，确定问题的具体位置和性质

#### 2026-03-05: 左侧菜单栏和最底层容器配色未更新为最新 UI 设计

**错误现象**:
用户指出左侧菜单栏（行业板块推荐、价值投资、技术分析、算法预测、数据分析等展开菜单按钮）和系统最底层页面的 UI 风格没有改变，还是原来的配色，没有更新为欢迎页面的深色科技感 UI 风格。

**根本原因**:
1. **最底层容器配色未更新**：`body`、`.main-layout` 等最底层容器还在使用旧的配色
   - `themes/index.css` 中的 `--gradient-primary` 变量定义为 `linear-gradient(135deg, #0A1628 0%, #1890FF 100%)`，是从深蓝色到蓝色的渐变，而不是欢迎页面的三色深色渐变
   - `body` 使用 `var(--color-bg-primary, #0A1628)`，这只是单一颜色，不是渐变

2. **LeftSidebar.css 文件几乎为空**：该文件只有注释，没有实际的样式定义，导致样式覆盖未生效

3. **MainLayout.css 中硬编码的背景样式**：多个页面布局样式使用 `background: var(--glass-bg, rgba(24, 144, 255, 0.08))`，由于有回退值，即使更新了变量也不会生效

**我犯的错误**:
1. **没有第一时间检查 LeftSidebar.css 文件内容**：没有发现该文件几乎是空的，导致样式覆盖没有正确应用
2. **没有理解用户说的"最底层容器"**：一开始只更新了按钮和侧边栏的样式，没有理解用户指的是 `body`、`.main-layout` 等最外层容器
3. **没有系统性地检查 CSS 变量和样式定义**：没有先全面搜索所有使用旧配色的地方
4. **多次尝试不相关的修复方向**：盲目地尝试了多种不同的修复方式，没有定位到问题根源
5. **没有使用更高优先级的选择器**：在处理样式覆盖时，特别是多个 CSS 文件的情况下，没有考虑使用 `!important` 提高优先级
6. **忽略了硬编码的回退值**：`var(--glass-bg, rgba(24, 144, 255, 0.08))` 中有硬编码的回退值，更新变量不会影响它

**解决方法**:
1. 更新 `themes/index.css` 中的 CSS 变量：
   ```css
   --gradient-primary: linear-gradient(135deg, #0A1628 0%, #0F1B2E 50%, #1A2332 100%);
   --gradient-secondary: linear-gradient(135deg, #0F1B2E 0%, #1A2332 100%);
   --gradient-card: linear-gradient(135deg, rgba(24, 144, 255, 0.08) 0%, rgba(114, 46, 209, 0.08) 100%);
   --glass-bg: rgba(24, 144, 255, 0.05);
   --glass-border: rgba(24, 144, 255, 0.15);
   ```

2. 更新 `styles.css` 中最底层容器的背景：
   ```css
   body {
     background: linear-gradient(135deg, #0A1628 0%, #0F1B2E 50%, #1A2332 100%);
   }
   .main-layout {
     background: linear-gradient(135deg, #0A1628 0%, #0F1B2E 50%, #1A2332 100%);
   }
   ```

3. 在 `LeftSidebar.css` 中添加样式覆盖，使用 `!important` 确保优先级：
   ```css
   .sidebar .action-button.expandable-button {
     background: linear-gradient(135deg, rgba(24, 144, 255, 0.05), rgba(114, 46, 209, 0.05)) !important;
     border: 1px solid rgba(24, 144, 255, 0.15) !important;
   }
   ```

4. 批量替换 `MainLayout.css` 中的硬编码背景样式为 `transparent`，让它们继承底层的深色渐变

**预防措施**:
1. **在开始样式更新前，先全面检查相关文件**：
   - 使用 `Read` 工具检查所有相关 CSS 文件的内容
   - 使用 `Grep` 工具搜索所有相关的样式定义
   - 了解当前 CSS 结构和依赖关系

2. **理解用户的需求是"最底层容器"时，优先检查最外层容器**：
   - `body` - 页面主体
   - `html` - HTML 元素
   - `.main-layout` - 主布局容器
   - `:root` - CSS 变量定义

3. **系统性地分析 CSS 变量和样式依赖**：
   - 使用 `Grep` 搜索变量使用位置
   - 检查变量是否有硬编码的回退值
   - 确认变量更新后能正确传播

4. **在处理样式覆盖时，考虑使用 `!important`**：
   - 当多个 CSS 文件可能定义相同样式时
   - 当需要确保特定组件样式优先级时
   - 特别是在组件级 CSS 文件中

5. **避免硬编码的回退值**：
   - 使用 `var(--variable)` 而非 `var(--variable, hardcoded-value)`
   - 或者确保回退值是正确的最新值
   - 使用 `Edit` 工具的 `replace_all` 参数批量更新

6. **系统性调试而非尝试式修复**：
   - 先分析问题可能的原因（CSS 变量、硬编码值、样式优先级）
   - 确定最可能的原因后，针对性验证
   - 避免在不理解问题的情况下进行多处修改

**经验教训**:
- 最底层容器（`body`、`.main-layout`）的背景颜色决定了整个页面的基础风格
- CSS 变量 `--gradient-primary` 等需要在 `themes/index.css` 中正确定义
- 硬编码的回退值 `var(--variable, fallback)` 不会受变量更新影响
- 在多个 CSS 文件中定义相同样式时，需要使用 `!important` 提高优先级
- 组件级 CSS 文件（如 `LeftSidebar.css`）可能需要覆盖全局样式
- 使用 Bash 命令检查文件中的精确字符串格式，避免 Edit 工具匹配失败

---

#### 2026-03-05: 个股分析股票代码输入框下拉筛选无响应

**错误现象**:
在个股分析专家页面中，股票代码输入框输入过程中没有下拉筛选信息出现。

**根本原因**:
1. 后端 `get_stock_service` 函数传递了不存在的 `db` 参数
2. API 响应格式与前端期望不匹配
3. 前端 API 路径重复导致 404 错误
4. 后端服务环境配置问题
5. 多个后端进程导致端口冲突

**详细分析与解决**:

##### 错误1: StockDataService.__init__() 参数错误
- **文件**: `backend/app/api/v1/unified_stock_api.py`
- **代码**: `return StockDataService(db=db)`
- **问题**: StockDataService.__init__() 不接受 db 参数
- **错误信息**: `StockDataService.__init__() got an unexpected keyword argument 'db'`
- **原因**: 没有先检查构造函数签名就假设可以传递 db 参数
- **解决**: 修改为 `return StockDataService()`

##### 错误2: MetaInfo 格式错误
- **文件**: `backend/app/api/v1/unified_stock_api.py`
- **代码**: `meta=MetaInfo(total=..., page=1, ...)`
- **问题**: build_api_response 期望 dict，但传递了 Pydantic 对象
- **原因**: 没有检查 MetaInfo 类的实际字段
- **解决**: 改用字典 `{'total': ..., 'page': 1, ...}`

##### 错误3: 前端 API 路径重复
- **文件**: `frontend/src/services/stockService.ts`
- **代码**: `basePath = '/api/v1/stocks'`
- **问题**: baseURL 已是 `/api/v1`，导致 URL 变成 `/api/v1/api/v1/stocks/search`
- **原因**: 没有检查 basePath 与 baseURL 的关系
- **解决**: 改为 `basePath = '/stocks'`

##### 错误4: 后端数据格式不匹配
- **文件**: `backend/app/api/v1/unified_stock_api.py`
- **代码**: `data=result.get('stocks', [])`
- **问题**: 直接返回数组，前端期望 `{stocks: [...], total: ...}`
- **原因**: 没有检查前端 SearchResult 接口定义
- **解决**: 改为 `data={'stocks': result.get('stocks', []), 'total': result.get('total', 0)}`

##### 错误5: 虚拟环境配置问题
- **问题**: 后端启动失败，提示 ModuleNotFoundError
- **原因**: 没有激活正确的虚拟环境或安装依赖
- **解决**: 
  1. 找到正确的 venv 路径
  2. 使用 `source venv/bin/activate` 激活
  3. 安装缺失的依赖（sqlalchemy, uvicorn, fastapi 等）

##### 错误6: 多个进程端口冲突
- **问题**: 多个 uvicorn 进程在 8000 端口运行
- **原因**: 重启服务时没有正确停止旧进程
- **解决**: 使用 `pkill -f "uvicorn app.main:app"` 彻底停止所有进程后再启动

**预防措施**:
1. 在修改涉及后端 API 的代码前，先检查：
   - 服务类的构造函数签名
   - 数据模型的字段定义
   - 前后端接口格式的对应关系

2. 修改 API 路径配置时：
   - 确认 basePath 与 baseURL 不重复
   - 验证最终拼接的 URL 是否正确

3. 启动/重启后端服务时：
   - 先停止所有旧进程
   - 确保使用正确的虚拟环境
   - 验证依赖已安装

4. 测试 API 变更时：
   - 使用 curl 测试 API 响应格式
   - 验证前端能正确解析返回数据
