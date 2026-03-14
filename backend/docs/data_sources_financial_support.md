# 数据源财务数据支持情况

## 概述

本文档总结了系统中各个数据源对财务数据获取的支持情况，特别是针对以下财务数据字段：

### 需要获取的财务数据字段

#### 基础财务数据
- 股票总市值
- 净利润
- 固定资产

#### 流动资产
- 应收账款
- 其他应收款
- 预付账款
- 存货

#### 流动负债
- 流动负债
- 短期借债
- 一年内到期非流动负债

#### 长期负债
- 应付票据
- 长期借款
- 应付债券

#### 现金资产
- 货币资金
- 交易性金融资产

---

## 数据源支持情况

### 1. AkShare（主力数据源）✅

**状态**: 已实现，作为主力数据源

**支持情况**:
- ✅ **完整支持**所有财务数据字段
- ✅ 提供 `get_financial_data()` 方法，一次性获取所有19项数据
- ✅ 支持资产负债表（`stock_balance_sheet_by_report_em`）
- ✅ 支持利润表（`stock_profit_sheet_by_report_em`）
- ✅ 支持实时行情数据（`stock_zh_a_spot_em`）
- ✅ 支持总市值获取（`stock_individual_info_em`）

**实现位置**:
- `backend/app/services/akshare_service.py`
- 方法: `get_financial_data()`, `_fetch_balance_sheet_data()`, `_fetch_profit_data()`, `_fetch_realtime_quote()`

**优点**:
- 数据完整，覆盖所有需要的字段
- 使用智能字段映射，自动识别不同字段名称
- 有IP封禁检测和自动降级机制
- 支持缓存机制

**缺点**:
- 可能面临IP封禁问题（已实现防护机制）
- 响应时间可能较长

**使用示例**:
```python
from app.services.akshare_service import AkShareService
service = AkShareService()
data = await service.get_financial_data("000063")
```

---

### 2. TuShare（备用数据源）✅

**状态**: 已实现，作为AkShare的备用数据源

**支持情况**:
- ✅ **大部分支持**财务数据字段
- ✅ 提供 `fetch_financials()` 方法
- ✅ 支持资产负债表（`balancesheet` API）
- ✅ 支持利润表（`income` API）
- ✅ 支持总市值（`daily_basic` API）

**实现位置**:
- `backend/app/services/tushare_service.py`
- 方法: `fetch_financials()`, `_fetch_balance_sheet()`, `_fetch_income()`

**字段映射**:
- 使用字段映射表，支持多种字段名称变体
- 自动将TuShare字段映射到系统标准字段

**优点**:
- 数据质量较高
- 有完整的字段映射机制
- 作为备用数据源，在AkShare失败时自动切换

**缺点**:
- 需要配置 `TUSHARE_TOKEN`（Pro版本）
- 有API调用频率限制
- 部分字段可能缺失

**使用示例**:
```python
from app.services.tushare_service import TushareService
service = TushareService()
data = await service.fetch_financials("000063")
```

---

### 3. Baostock（交易数据源）⚠️

**状态**: 部分支持，主要用于交易数据

**支持情况**:
- ⚠️ **部分支持**财务数据
- ✅ 提供资产负债表获取方法（`get_balance_sheet()`）
- ✅ 提供利润表获取方法（`get_profit_sheet()`）
- ❌ 不支持总市值（返回None）
- ⚠️ 字段映射可能不完整

**实现位置**:
- `backend/app/services/baostock_service.py`
- 方法: `get_balance_sheet()`, `get_profit_sheet()`

**优点**:
- 免费使用，无需token
- 主要用于交易数据，稳定性较好

**缺点**:
- 财务数据支持不完整
- 字段映射可能存在问题
- 主要用于交易数据，财务数据作为补充

**使用示例**:
```python
from app.services.baostock_service import BaostockService
service = BaostockService()
balance_sheet = await service.get_balance_sheet("000063")
profit_sheet = await service.get_profit_sheet("000063")
```

---

### 4. EastMoney（东方财富）❓

**状态**: 已注册，但财务数据支持情况未知

**支持情况**:
- ❓ 在数据源管理器中注册
- ❓ 财务数据获取方法未明确实现
- ⚠️ 主要用于其他类型数据（如实时行情）

**实现位置**:
- `backend/app/services/eastmoney_service.py`（如果存在）

**建议**:
- 需要进一步检查是否实现了财务数据获取功能
- 可以作为潜在的备用数据源

---

### 5. Sina（新浪财经）❓

**状态**: 已注册，但财务数据支持情况未知

**支持情况**:
- ❓ 在数据源管理器中注册
- ❓ 财务数据获取方法未明确实现
- ⚠️ 主要用于实时行情数据

**实现位置**:
- `backend/app/services/sina_service.py`（如果存在）

**建议**:
- 需要进一步检查是否实现了财务数据获取功能

---

### 6. Tencent（腾讯财经）❓

**状态**: 已注册，但财务数据支持情况未知

**支持情况**:
- ❓ 在数据源管理器中注册
- ❓ 财务数据获取方法未明确实现
- ⚠️ 主要用于实时行情数据

**实现位置**:
- `backend/app/services/tencent_service.py`（如果存在）

**建议**:
- 需要进一步检查是否实现了财务数据获取功能

---

## 数据源优先级和故障切换

根据 `data_source_manager.py` 的配置，故障切换链如下：

1. **AkShare** - 主力数据源（优先级1）
2. **EastMoney** - 备用数据源（优先级1）
3. **Sina** - 备用数据源（优先级2）
4. **YFinance** - 备用数据源（优先级3）
5. **Tencent** - 备用数据源（优先级4）
6. **Local Cache** - 本地缓存（优先级5）

**注意**: 目前只有 AkShare 和 TuShare 实现了完整的财务数据获取功能。

---

## 推荐使用方案

### 方案1：AkShare（推荐）✅

**适用场景**: 默认使用，数据最完整

```python
from app.services.akshare_service import AkShareService
from sqlalchemy.orm import Session

# 初始化服务（传入db以启用缓存）
service = AkShareService(db=db_session)
data = await service.get_financial_data("000063")
```

**返回数据包含**:
- 所有19项财务数据字段
- 股票代码和名称
- 数据来源标识
- 时间戳

### 方案2：AkShare + TuShare 自动降级

**适用场景**: 当AkShare IP被封禁时自动切换

```python
from app.services.financial_service import FinancialDataService

service = FinancialDataService(db=db_session)
data = await service.get_financial_data("000063", force_refresh=False)
```

**自动降级机制**:
- 优先使用AkShare
- 如果AkShare IP被封禁，自动切换到TuShare
- 如果TuShare也失败，抛出异常

### 方案3：手动选择数据源

**适用场景**: 需要明确指定数据源

```python
# 使用AkShare
from app.services.akshare_service import AkShareService
akshare_service = AkShareService()
data = await akshare_service.get_financial_data("000063")

# 使用TuShare
from app.services.tushare_service import TushareService
tushare_service = TushareService()
data = await tushare_service.fetch_financials("000063")
```

---

## 数据字段映射对照表

| 系统字段名 | AkShare字段 | TuShare字段 | Baostock字段 |
|-----------|------------|------------|-------------|
| cash_and_equivalents | MONETARYFUNDS | monetaryfund, money_cap | 货币资金 |
| trading_securities | TRADE_FINASSET | tradable_fnncl_assets | - |
| accounts_receivable | ACCOUNTS_RECE | accounts_receiv | 应收账款 |
| other_receivables | OTHER_RECE | oth_receiv | - |
| prepaid_expenses | PREPAYMENT | prepayment | - |
| inventory | INVENTORY | inventories | - |
| fixed_assets | FIXED_ASSET | fix_assets | - |
| short_term_debt | SHORT_LOAN | short_term_loan | - |
| notes_payable | NOTE_PAYABLE | notes_payable | - |
| long_term_debt | LONG_LOAN | lt_borrow | - |
| bonds_payable | BOND_PAYABLE | bonds_payable | - |
| current_liabilities | TOTAL_CURRENT_LIAB | total_cur_liab | - |
| non_current_liabilities | NONCURRENT_LIAB_1YEAR | ncl_due_in1y | - |
| net_profit | PARENT_NETPROFIT | net_profit | - |
| market_cap | 总市值 | total_mv | - |

---

## 测试建议

建议对每个数据源进行实际测试，验证数据获取的完整性和准确性：

1. **AkShare测试**: 测试所有19项字段是否都能成功获取
2. **TuShare测试**: 测试字段映射是否正确，数据是否完整
3. **故障切换测试**: 测试AkShare失败时是否能正确切换到TuShare
4. **数据准确性测试**: 对比不同数据源返回的数据，验证一致性

---

## 总结

**目前能够成功获取财务数据的数据源**:

1. ✅ **AkShare** - 主力数据源，完整支持所有字段
2. ✅ **TuShare** - 备用数据源，大部分字段支持
3. ⚠️ **Baostock** - 部分支持，主要用于交易数据

**推荐使用**: AkShare作为主力，TuShare作为备用，实现自动故障切换。
