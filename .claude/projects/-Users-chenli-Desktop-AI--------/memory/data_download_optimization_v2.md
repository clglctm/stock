---
name: 数据下载优化 v2 - 智能时间判断
description: Baostock 数据下载的 17:30 时间判断规则和 7 天窗口智能检查逻辑
type: project
---

## 优化背景

2026-04-01 用户需求：优化"全自动股票分析.sh"脚本中的数据下载阶段，实现更智能的数据下载策略。

## 需求规则

1. **数据源首选**: Baostock 作为首选外部数据源
2. **Baostock 发布规则**: 每天 17:30 后才允许下载当天的日交易数据
3. **17:30 之后的执行逻辑**: 默认下载 3 天内数据（今天 -2 到今天）
4. **17:30 之前的执行逻辑**:
   - 判断每支股票在 `stock_kline_data` 表中最新日交易数据是否是前一天的数据
   - 如果是前一天数据 → 直接跳过，无需重复下载
   - 如果不是前一天数据 → 补充下载缺失数据，直到前一天的数据
5. **时间范围限制**: 只需要判断 7 天之内的数据是否缺失

## 实现方案

### 修改文件

- `backend/scripts/optimized_data_download.py` - 核心逻辑修改
- `全自动股票分析.sh` - 支持智能模式选项

### 关键函数

#### 1. 时间判断函数

```python
def is_after_market_close() -> bool:
    """判断当前时间是否在 17:30 之后"""
    now = datetime.now()
    market_close_time = now.replace(hour=17, minute=30, second=0, microsecond=0)
    return now >= market_close_time
```

#### 2. 日期范围计算

```python
def calculate_date_range() -> Tuple[date, date]:
    """根据当前时间计算下载日期范围"""
    today = date.today()

    if is_after_market_close():
        # 17:30 之后：下载 3 天内数据（今天 -2 到今天）
        start_date = today - timedelta(days=2)
        end_date = today
    else:
        # 17:30 之前：下载 7 天内数据（截止到前一天）
        start_date = today - timedelta(days=6)
        end_date = today - timedelta(days=1)

    return start_date, end_date
```

#### 3. 数据完整性检查

```python
def check_data_complete(session, code: str, expected_end_date: date) -> Tuple[bool, Optional[str]]:
    """
    检查股票数据是否完整（7 天窗口内）

    Returns:
        (is_complete, missing_start_date):
        - is_complete: True=可跳过，False=需要下载
        - missing_start_date: 缺失数据的起始日期（Baostock 格式）
    """
    check_start = expected_end_date - timedelta(days=6)  # 7 天窗口

    # 查询该股票在 7 天窗口内的最新日期
    result = session.execute(text("""
        SELECT MAX(trade_date) FROM stock_kline_data
        WHERE stock_code = :code
        AND period = 'daily'
        AND trade_date >= :start_date
    """), {
        'code': code,
        'start_date': check_start
    }).scalar()

    if result is None:
        return False, check_start.strftime('%Y%m%d')  # 无数据，下载完整 7 天

    latest_date = datetime.strptime(result, '%Y-%m-%d').date() if isinstance(result, str) else result

    if latest_date >= expected_end_date:
        return True, None  # 数据完整，可跳过

    # 数据不完整，补充缺失部分
    missing_start = latest_date + timedelta(days=1)
    return False, missing_start.strftime('%Y%m%d')
```

### 脚本使用方式

```bash
# 智能模式（默认）：根据当前时间自动判断
./全自动股票分析.sh

# 强制全量下载
./全自动股票分析.sh 1

# 强制本年下载
./全自动股票分析.sh 2

# 强制最近 7 天下载
./全自动股票分析.sh 3
```

## 预期效果

| 场景 | 行为 |
|------|------|
| 17:30 后运行 | 下载 3 天内数据（今天 -2 到今天），已有今天数据的股票跳过 |
| 17:30 前运行 | 检查 7 天窗口，已有前一天数据的股票跳过，缺失的补充下载 |
| 数据库无数据 | 下载完整 7 天窗口数据 |

## 配置参数

| 参数 | 值 | 说明 |
|------|-----|------|
| MARKET_CLOSE_HOUR | 17 | 市场收盘小时 |
| MARKET_CLOSE_MINUTE | 30 | 市场收盘分钟 |
| AFTER_CLOSE_WINDOW_DAYS | 2 | 17:30 后下载窗口（今天 -2 到今天，共 3 天） |
| BEFORE_CLOSE_WINDOW_DAYS | 6 | 17:30 前检查窗口（今天 -6 到昨天，共 7 天） |

## 测试验证

待用户在以下场景验证：
1. 17:30 之前运行脚本，检查是否只补充缺失数据
2. 17:30 之后运行脚本，检查是否下载 3 天内数据
3. 已有完整数据的股票是否被正确跳过
