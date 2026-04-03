---
name: KNN 批量预测筛选条件错误
description: KNN 批量预测筛选条件错误：只检查 3 天涨幅而非任意一天，已修复为 max(1 天，2 天，3 天) > 5%
type: feedback
---

## 问题描述

KNN 批量预测阶段已完成 4000 多支股票的预测，但数据库 `knn_batch_predict` 表仍然是空的，一支满足条件的股票都没有选出来。

## 根本原因

筛选条件逻辑错误：代码中**只检查 3 天预测涨幅是否超过 5%**，但业务规则要求是：

> "可能大涨"的股票条件是：股票在预测结果里，无论是 1 天、2 天、还是 3 天，**任何一个预测结果比当前价格上涨 5%**，就可以满足条件。

## 错误代码位置

`backend/app/services/knn_batch_predict_service.py` 中有 4 处筛选逻辑都犯了同样的错误：

```python
# ❌ 错误：只检查 3 天
change_percent_3day = float(result_for_db.get('change_percent_3day', 0.0)) / 100.0
if change_percent_3day <= 0.05:
    return  # 不保存
```

## 正确代码

```python
# ✅ 正确：检查 1 天、2 天、3 天中任意一天的最大涨幅
change_percent_1day = float(result_for_db.get('change_percent_1day', 0.0)) / 100.0
change_percent_2day = float(result_for_db.get('change_percent_2day', 0.0)) / 100.0
change_percent_3day = float(result_for_db.get('change_percent_3day', 0.0)) / 100.0

max_change = max(change_percent_1day, change_percent_2day, change_percent_3day)
if max_change <= 0.05:
    return  # 不保存
```

## 修改的 4 个方法

| 方法 | 行号 | 用途 |
|------|------|------|
| `save_prediction_result` | 1147-1161 | 单条保存时的筛选 |
| `add_to_batch_save` | 1635-1654 | 批量保存队列添加时的筛选 |
| `_flush_batch_save` | 1677-1704 | 批量刷新时的筛选 |
| `_fallback_individual_save` | 1766-1781 | 降级逐条保存时的筛选 |

## 适用范围

此规则适用于以下 3 个入口：
1. 脚本 `./全自动股票分析.sh`
2. 脚本 `./KNN 预测.sh`
3. KNN 智能预测页面中的"重新执行预测"按钮

## 验证方法

执行预测后查询数据库：
```bash
psql -U chenli -d stock_analysis -c "SELECT count(*) FROM knn_batch_predict WHERE batch_date = CURRENT_DATE;"
```

正常情况下应该有数百支股票满足条件入库（取决于市场行情）。

## 关键教训

**涉及多维度筛选条件时，必须仔细核对业务规则**：
- "任意一天涨幅 > 5%" ≠ "3 天涨幅 > 5%"
- 筛选逻辑分散在多个方法中，修改时需保持一致性
- 批量预测入库前的筛选条件是核心业务逻辑，不应只依赖单一维度
