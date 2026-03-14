# 股票分析大师系统 - 后端服务

## 📋 项目概述

这是股票分析大师系统的后端服务，基于 FastAPI 构建，提供财务数据获取、AI 分析、数据融合等核心功能。系统已完成v2.0版本开发，支持19项财务指标获取、神奇排序算法、台账数据展示和统一AI分析服务。

## 🚀 核心功能

### v2.0 已完成功能
- **✅ 财务数据获取** - 19项核心财务指标（多数据源融合）
- **✅ 神奇排序算法** - ROC和ROE计算，生成综合排序得分
- **✅ 台账数据管理** - MagicSort/ROC/ROE三个排序表管理
- **✅ AI分析服务** - 集成DeepSeek和QWEN模型
- **✅ 多数据源架构** - 6个数据源的统一适配器架构
- **✅ 数据融合引擎** - 智能数据融合和质量评估
- **✅ 性能监控** - 实时性能指标监控和自动调整
- **✅ 数据源管理** - 数据源状态监控和配置管理

## 🏗️ 架构设计

### 核心架构
```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI 后端服务                        │
├─────────────────────────────────────────────────────────────┤
│  API 层 (app/api/v1/)                                      │
│  ├── financial.py          # 财务数据 API                  │
│  ├── analysis.py           # AI 分析 API                   │
│  ├── fast_stocks.py        # 高效股票数据 API              │
│  ├── health.py             # 健康检查 API                  │
│  ├── performance.py        # 性能监控 API                  │
│  ├── data_source_monitor.py # 数据源监控 API               │
│  ├── hybrid_data_source.py # 混合数据源 API                │
│  ├── data_source_config.py # 数据源配置 API                │
│  └── system_status.py      # 系统状态 API                  │
├─────────────────────────────────────────────────────────────┤
│  服务层 (app/services/)                                    │
│  ├── financial_service.py  # 财务数据服务（增强版）        │
│  ├── hybrid_data_source_manager.py # 混合数据源管理器      │
│  ├── intelligent_data_selector.py  # 智能数据选择器        │
│  ├── data_fusion/          # 数据融合引擎                  │
│  ├── performance_monitor.py # 性能监控服务                 │
│  └── stock_data_sources/   # 数据源适配器                  │
│      ├── adapters/         # 统一适配器架构                │
│      └── fusion/           # 数据融合引擎                  │
├─────────────────────────────────────────────────────────────┤
│  AI 层 (app/ai/)                                          │
│  ├── ai_service.py         # AI 分析服务                   │
│  ├── deepseek_service.py   # DeepSeek 服务                 │
│  ├── ai_manager.py         # AI 管理器                     │
│  ├── result_processor.py   # 结果处理器                    │
│  └── prompts.py            # 提示词管理                    │
├─────────────────────────────────────────────────────────────┤
│  数据层 (app/models/)                                      │
│  ├── financial.py          # 财务数据模型                  │
│  ├── stock.py              # 股票数据模型                  │
│  ├── analysis.py           # 分析结果模型                  │
│  ├── ai_models.py          # AI 模型数据                   │
│  └── data_source.py        # 数据源模型                    │
├─────────────────────────────────────────────────────────────┤
│  数据库层                                                   │
│  ├── PostgreSQL 17         # 主数据库                      │
│  └── Redis 6.0+            # 缓存数据库                    │
└─────────────────────────────────────────────────────────────┘
```

## 🔌 数据源适配器架构

### 统一适配器设计
所有数据源适配器都继承自 `FinancialDataAdapter` 基类，提供统一的接口：

```python
class FinancialDataAdapter(ABC):
    """财务数据适配器抽象基类"""
    
    @abstractmethod
    async def get_financial_data(self, stock_code: str) -> Dict[str, Any]:
        """获取财务数据"""
        pass
    
    @abstractmethod
    async def get_realtime_data(self, stock_code: str) -> Dict[str, Any]:
        """获取实时交易数据"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """检查数据源健康状态"""
        pass
```

### 支持的数据源

| 数据源 | 类型 | 优先级 | 支持功能 | 描述 |
|--------|------|--------|----------|------|
| AkShare | 主要 | 1 | 财务+实时 | 开源财经数据接口 |
| Tushare Pro | 专业 | 1 | 财务+实时 | A股专业数据服务 |
| Alpha Vantage | 备用 | 2 | 财务+实时 | 国际金融数据API |
| 东方财富 | 备用 | 2 | 财务+实时 | 东方财富网数据接口 |
| 新浪财经 | 备用 | 3 | 实时 | 新浪财经数据接口 |
| 腾讯财经 | 备用 | 3 | 实时 | 腾讯财经数据接口 |

### 数据融合策略

1. **加权平均融合**: 根据数据质量评分进行加权平均
2. **多数投票融合**: 多个数据源投票决定最终数据
3. **质量优先融合**: 优先使用高质量数据源的数据

## 📊 核心功能详解

### 1. 财务数据获取 ✅ **已完成**
- **✅ 19项财务指标**: 支持完整的财务数据获取
- **✅ 多数据源融合**: 智能融合6个数据源的数据
- **✅ 数据质量评估**: 五维评估（完整性、准确性、一致性、时效性、有效性）
- **✅ 智能降级**: 数据获取失败时的自动降级策略
- **✅ 数据验证**: 财务数据完整性和准确性验证
- **✅ 缓存优化**: 多级缓存（L1内存+L2Redis+L3数据库）
- **✅ 混合数据源管理**: 基于数据类型的智能选择策略

### 2. AI 分析服务 ✅ **已完成**
- **✅ DeepSeek 集成**: 深度学习驱动的专业趋势分析
- **✅ QWEN 模型支持**: 备用AI模型支持
- **✅ 智能提示词**: 基于财务数据生成分析提示词
- **✅ 流式响应**: 实时显示分析过程（类似主流AI网站）
- **✅ 多模型支持**: 支持多种 AI 模型的切换
- **✅ 结果处理**: AI分析结果后处理和增强
- **✅ 无条件分析**: 无论数据是否可用都能进行分析

### 3. 神奇排序算法 ✅ **已完成**
- **✅ ROC计算**: 有形资本回报率计算和排序
- **✅ ROE计算**: 企业收益率计算和排序
- **✅ 神奇得分**: 综合排序得分计算（ROC排名+ROE排名）
- **✅ 动态排序**: 自动更新序号和排序
- **✅ 数据验证**: 排序数据完整性和准确性验证
- **✅ 台账管理**: MagicSort/ROC/ROE三个排序表管理

### 4. 数据融合引擎 ✅ **已完成**
- **✅ 加权平均融合**: 根据数据质量评分进行加权平均
- **✅ 多数投票融合**: 多个数据源投票决定最终数据
- **✅ 质量优先融合**: 优先使用高质量数据源的数据
- **✅ 智能数据选择**: 基于历史性能和实时状态的智能选择
- **✅ 数据源监控**: 实时监控数据源健康状态和性能

### 5. 性能监控 ✅ **已完成**
- **✅ 系统性能监控**: CPU、内存、网络等系统指标
- **✅ API性能监控**: 接口响应时间和成功率
- **✅ 数据源性能**: 各数据源响应时间和质量评分
- **✅ 自动调整**: 基于性能指标的自动优化
- **✅ 实时监控**: 实时性能指标展示和告警

## 🚀 快速开始

### 环境要求
- Python 3.9+
- PostgreSQL 17
- Redis 6.0+

### 安装依赖
```bash
cd backend
pip install -r requirements.txt
```

### 配置数据库
```bash
# 初始化数据库
python init_database.py

# 运行数据库迁移
alembic upgrade head
```

### 启动服务
```bash
# 开发模式
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 生产模式
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 📁 项目结构

```
backend/
├── app/
│   ├── api/v1/              # API 接口层
│   │   ├── financial.py     # 财务数据 API
│   │   ├── analysis.py      # AI 分析 API
│   │   ├── fast_stocks.py   # 高效股票数据 API
│   │   ├── health.py        # 健康检查 API
│   │   ├── performance.py   # 性能监控 API
│   │   ├── data_source_monitor.py # 数据源监控 API
│   │   ├── hybrid_data_source.py # 混合数据源 API
│   │   ├── data_source_config.py # 数据源配置 API
│   │   ├── system_status.py # 系统状态 API
│   │   ├── stocks.py        # 股票数据 API（向后兼容）
│   │   ├── config.py        # 配置管理 API
│   │   └── comprehensive_data.py # 综合数据 API
│   ├── services/            # 服务层
│   │   ├── financial_service.py      # 财务数据服务（增强版）
│   │   ├── hybrid_data_source_manager.py # 混合数据源管理器
│   │   ├── intelligent_data_selector.py  # 智能数据选择器
│   │   ├── performance_monitor.py   # 性能监控服务
│   │   ├── data_quality_assessor.py # 数据质量评估器
│   │   ├── data_source_monitor.py   # 数据源监控器
│   │   ├── data_fusion/             # 数据融合引擎
│   │   │   ├── data_fusion_engine.py
│   │   │   └── astock_fusion_manager.py
│   │   └── stock_data_sources/      # 数据源适配器
│   │       ├── adapters/            # 统一适配器架构
│   │       │   ├── akshare_adapter.py
│   │       │   ├── tushare_pro_adapter.py
│   │       │   ├── alpha_vantage_adapter.py
│   │       │   ├── eastmoney_adapter.py
│   │       │   ├── sina_adapter.py
│   │       │   └── tencent_adapter.py
│   │       └── fusion/              # 数据融合引擎
│   │           ├── data_fusion_engine.py
│   │           └── astock_fusion_manager.py
│   ├── ai/                  # AI 服务层
│   │   ├── ai_service.py    # AI 分析服务
│   │   ├── deepseek_service.py # DeepSeek 服务
│   │   ├── ai_manager.py    # AI 管理器
│   │   ├── result_processor.py # 结果处理器
│   │   └── prompts.py       # 提示词管理
│   ├── models/              # 数据模型层
│   │   ├── financial.py     # 财务数据模型
│   │   ├── stock.py         # 股票数据模型
│   │   ├── analysis.py      # 分析结果模型
│   │   ├── ai_models.py     # AI 模型数据
│   │   ├── data_source.py   # 数据源模型
│   │   ├── cache.py         # 缓存模型
│   │   └── base.py          # 基础模型
│   ├── schemas/             # 数据验证层
│   │   ├── financial.py     # 财务数据验证
│   │   ├── stock.py         # 股票数据验证
│   │   ├── analysis.py      # 分析结果验证
│   │   └── stock_config.py  # 股票配置验证
│   ├── core/                # 核心配置
│   │   ├── config.py        # 基础配置
│   │   ├── config_manager.py # 配置管理器
│   │   ├── database.py      # 数据库配置
│   │   ├── database_manager.py # 数据库管理器
│   │   ├── service_manager.py # 服务管理器
│   │   ├── logging.py       # 日志配置
│   │   ├── security.py      # 安全配置
│   │   └── exceptions.py    # 异常处理
│   └── utils/               # 工具函数
│       ├── helpers.py       # 辅助函数
│       ├── network_manager.py # 网络管理
│       └── system_performance_monitor.py # 系统性能监控
├── database/                # 数据库相关
│   ├── init/                # 初始化脚本
│   │   ├── 01_create_tables.sql
│   │   └── 02_create_financial_tables.sql
│   └── migrations/          # 数据库迁移
│       ├── 03_simplify_data_sources.sql
│       ├── 04_update_data_source_priority.sql
│       ├── 05_add_data_quality_score.sql
│       ├── 06_add_astock_fields.sql
│       ├── 07_add_missing_financial_fields.sql
│       └── 08_add_data_source_tracking.sql
├── tests/                   # 测试文件
│   ├── test_integration.py  # 集成测试
│   └── test_performance.py  # 性能测试
├── logs/                    # 日志文件
├── requirements.txt         # 依赖包
├── requirements-dev.txt     # 开发依赖
├── config.json             # 配置文件
├── init_database.py        # 数据库初始化脚本
└── README.md               # 项目文档
```

## 🔧 配置说明

### 环境变量
```bash
# 数据库配置
DATABASE_URL=postgresql://user:password@localhost:5432/stock_analysis

# Redis 配置
REDIS_URL=redis://localhost:6379/0

# AI 模型配置
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_BASE_URL=https://api.deepseek.com

# 数据源配置
TUSHARE_TOKEN=your_tushare_token
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key
```

### 配置文件
主要配置在 `config.json` 中：
```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "name": "stock_analysis",
    "user": "postgres",
    "password": "password"
  },
  "ai_models": {
    "deepseek": {
      "api_key": "your_api_key",
      "base_url": "https://api.deepseek.com"
    }
  },
  "data_sources": {
    "tushare_pro": {
      "token": "your_token"
    },
    "alpha_vantage": {
      "api_key": "your_api_key"
    }
  }
}
```

## 🧪 测试

### 运行测试
```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_financial_service.py

# 运行集成测试
pytest tests/test_integration.py
```

### 测试覆盖率
```bash
pytest --cov=app tests/
```

## 📈 性能监控

### 性能指标
- **响应时间**: API 接口响应时间监控
- **数据质量**: 数据源质量评分和监控
- **缓存命中率**: 缓存系统性能监控
- **错误率**: 系统错误率监控

### 监控接口
- `GET /api/v1/health` - 健康检查
- `GET /api/v1/performance/stats` - 性能指标
- `GET /api/v1/system/status` - 系统状态
- `GET /api/v1/data-sources/monitor` - 数据源监控
- `GET /api/v1/data-source-config` - 数据源配置

## 🔒 安全特性

- **API 认证**: JWT Token 认证
- **数据验证**: Pydantic 数据验证
- **SQL 注入防护**: SQLAlchemy ORM 防护
- **XSS 防护**: 输入数据清理和转义
- **CORS 配置**: 跨域请求安全配置

## 🚀 部署

### Docker 部署
```bash
# 构建镜像
docker build -t stock-analysis-backend .

# 运行容器
docker run -p 8000:8000 stock-analysis-backend
```

### Podman 部署
```bash
# 使用 Podman Compose
podman-compose -f docker-compose.local.yml up -d
```

## 📚 API 文档

启动服务后访问：
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 支持

如有问题或建议，请：
1. 查看 [Issues](../../issues) 页面
2. 创建新的 Issue
3. 联系开发团队

## 🔄 更新日志

### v2.0 (2025-01-14)
- ✅ 新增AI服务层（DeepSeek + QWEN）
- ✅ 新增数据融合引擎
- ✅ 新增性能监控系统
- ✅ 新增数据源管理功能
- ✅ 增强财务数据服务
- ✅ 完善神奇排序算法

### v1.0 (2025-01-01)
- ✅ 基础财务数据获取
- ✅ 神奇排序算法
- ✅ 多数据源支持
- ✅ 基础AI分析功能
- ✅ 数据缓存系统
