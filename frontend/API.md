# API 文档

## 📋 概述

本文档描述了股票分析大师前端应用的核心API接口，包括财务数据获取、神奇排序算法、台账查询和AI分析等功能。

## 🔗 基础配置

### API基础URL
```
开发环境: http://127.0.0.1:8000
生产环境: https://api.stock-analysis.com
```

### 请求头
```http
Content-Type: application/json
Accept: application/json
```

## 📊 财务数据API

### 获取财务数据

**接口**: `POST /api/v1/stocks/financial-data`

**描述**: 获取指定股票的19项核心财务指标

**请求参数**:
```json
{
  "stock_code": "000001",
  "stock_name": "平安银行",
  "data_source": "akshare"
}
```

**参数说明**:
- `stock_code` (string, 必填): 股票代码，6位数字
- `stock_name` (string, 可选): 股票名称
- `data_source` (string, 可选): 数据源，可选值: "akshare", "alpha_vantage"，默认: "akshare"

**响应示例**:
```json
{
  "success": true,
  "data": {
    "stock_code": "000001",
    "stock_name": "平安银行",
    "market_cap": 1000000,
    "net_profit": 50000,
    "fixed_assets": 200000,
    "accounts_receivable": 30000,
    "other_receivables": 10000,
    "prepaid_expenses": 5000,
    "inventory": 15000,
    "current_liabilities": 80000,
    "short_term_debt": 20000,
    "non_current_liabilities": 10000,
    "notes_payable": 5000,
    "long_term_debt": 30000,
    "bonds_payable": 10000,
    "cash_and_equivalents": 50000,
    "trading_securities": 20000,
    "closing_price": 10.5,
    "highest_price": 11.0,
    "lowest_price": 10.0,
    "trading_volume": 1000000
  },
  "message": "财务数据获取成功",
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "execution_time": "1.2s",
    "cache_hit": false
  }
}
```

## ✨ 神奇排序API

### 执行神奇排序

**接口**: `POST /api/v1/analysis/magic-sort`

**描述**: 执行ROC和ROE计算，生成综合排序得分

**请求参数**:
```json
{
  "stock_code": "000001",
  "stock_name": "平安银行"
}
```

**参数说明**:
- `stock_code` (string, 必填): 股票代码
- `stock_name` (string, 可选): 股票名称

**响应示例**:
```json
{
  "success": true,
  "data": {
    "magicSort": [
      {
        "sequence_number": 1,
        "stock_code": "000001",
        "stock_name": "平安银行",
        "value": 2
      }
    ],
    "roc": [
      {
        "sequence_number": 1,
        "stock_code": "000001",
        "stock_name": "平安银行",
        "value": 15.8
      }
    ],
    "roe": [
      {
        "sequence_number": 1,
        "stock_code": "000001",
        "stock_name": "平安银行",
        "value": 18.2
      }
    ]
  },
  "message": "神奇排序计算成功",
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "execution_time": "2.5s",
    "cache_hit": false
  }
}
```

### 计算公式

**ROC (有形资本回报率)**:
```
ROC = 净利润 / (固定资产 + 应收账款 + 其他应收款 + 预付账款 + 存货 - 流动负债) × 100%
```

**ROE (企业收益率)**:
```
ROE = 净利润 / (股票总市值 + 短期借款 + 一年内到期非流动负债 + 应付票据 + 长期借款 + 应付债券 - 货币资金 - 交易性金融资产) × 100%
```

**神奇得分**:
```
神奇得分 = ROC序号 + ROE序号
```

## 🤖 AI分析API

### 执行AI分析

**接口**: `POST /api/v1/analysis/ai`

**描述**: 基于财务数据执行AI分析

**请求参数**:
```json
{
  "stock_code": "000001",
  "stock_name": "平安银行",
  "model": "deepseek",
  "analysis_type": "comprehensive",
  "financial_data": {
    "market_cap": 1000000,
    "net_profit": 50000
  }
}
```

**参数说明**:
- `stock_code` (string, 必填): 股票代码
- `stock_name` (string, 可选): 股票名称
- `model` (string, 必填): AI模型，可选值: "deepseek", "qwen"
- `analysis_type` (string, 可选): 分析类型，可选值: "financial", "technical", "comprehensive"，默认: "comprehensive"
- `financial_data` (object, 可选): 财务数据

**响应示例**:
```json
{
  "success": true,
  "data": {
    "analysis_result": "# AI智能分析报告\n\n## 基本面分析\n...",
    "analysis_type": "comprehensive",
    "model_used": "deepseek",
    "confidence_score": 0.85,
    "risk_level": "medium",
    "investment_recommendation": "hold"
  },
  "message": "AI分析完成",
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "execution_time": "15.2s",
    "cache_hit": false,
    "tokens_used": 1500
  }
}
```

## 🚨 错误处理

### 错误码定义

| 错误码 | HTTP状态码 | 描述 |
|--------|------------|------|
| 400 | 400 | 请求参数错误 |
| 401 | 401 | 未授权访问 |
| 403 | 403 | 权限不足 |
| 404 | 404 | 资源不存在 |
| 429 | 429 | 请求频率限制 |
| 500 | 500 | 服务器内部错误 |
| 502 | 502 | 网关错误 |
| 503 | 503 | 服务不可用 |

### 错误响应格式

```json
{
  "success": false,
  "data": null,
  "message": "错误描述",
  "error_code": "ERROR_CODE",
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "execution_time": "0.1s",
    "cache_hit": false
  }
}
```

## 📞 技术支持

如有API使用问题，请联系技术支持：

- 邮箱: support@stock-analysis.com
- 文档: https://docs.stock-analysis.com
- 状态页: https://status.stock-analysis.com

---

**股票分析大师API** - 为您的投资决策提供数据支持 🚀