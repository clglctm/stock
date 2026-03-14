# KNN每日自动化工作流
## 使用说明

### 功能概述

每天15:30自动执行完整的KNN工作流：

1. **数据更新**：从AkShare获取Magic Sort股票的当天交易数据
2. **预测验证**：验证昨天预测的准确率
3. **算法优化**：当有足够验证数据(20+条)且预期提升>1%时，自动优化算法参数
4. **批量预测**：使用最新配置对所有Magic Sort股票进行批量预测

### 文件结构

```
backend/app/tasks/
  └─ daily_knn_workflow.py      # 主工作流脚本

scripts/
  ├─ daily_knn_task.sh          # Cron定时任务包装脚本
  ├─ install_cron.sh            # Cron安装脚本
  ├─ test_workflow.sh           # 手动测试脚本
  └─ README_DAILY_TASK.md       # 本文档

logs/
  └─ daily_knn_workflow_YYYYMMDD.log  # 每日日志（自动创建）
```

### 安装步骤

#### 1. 安装定时任务

```bash
cd "/Users/chenli/Desktop/AI 编程/股票分析"
bash scripts/install_cron.sh
```

脚本会：
- 检查是否已有相同任务
- 添加每天15:30的定时任务
- 显示当前所有定时任务

#### 2. 验证安装

查看已安装的定时任务：
```bash
crontab -l
```

应该看到类似输出：
```
30 15 * * * /Users/chenli/Desktop/AI\ 编程/股票分析/scripts/daily_knn_task.sh
```

### 使用方法

#### 自动执行（默认）

安装后，系统将在每天15:30自动执行，无需人工干预。

#### 手动测试

在任何时间手动测试工作流：

```bash
# 方式1：使用测试脚本
bash scripts/test_workflow.sh

# 方式2：直接运行Python模块
cd backend
python3 -m app.tasks.daily_knn_workflow
```

#### 查看日志

```bash
# 查看今天的日志
tail -f logs/daily_knn_workflow_$(date +%Y%m%d).log

# 查看最近的日志
ls -lt logs/ | head

# 查看所有日志
ls logs/
```

### 工作流执行时间

预估执行时间（106只股票）：
- 数据更新：约2-5分钟（取决于有多少新数据）
- 预测验证：约5-10秒
- 算法优化：约10-30秒（如果触发）
- 批量预测：约4-5分钟

**总计**：约7-10分钟

### 优化触发条件

算法优化**不是每天都执行**，需要满足条件：

1. ✅ 已验证的预测记录 ≥ 20条
2. ✅ 预期准确率提升 > 1%
3. ✅ 距离上次优化 > 3天（避免频繁调整）

如果条件不满足，系统会：
- 跳过优化步骤
- 使用当前配置执行预测
- 在日志中记录跳过原因

### 常见问题

#### Q1: 如何禁用定时任务？

```bash
crontab -e
# 在编辑器中注释掉或删除相关行，然后保存
```

或完全删除所有定时任务：
```bash
crontab -r  # 警告：会删除所有定时任务！
```

#### Q2: 为什么优化一直不触发？

需要积累验证数据。时间表：
- Day 1-7：积累预测和验证数据
- Day 7+：有足够数据后，系统自动优化

#### Q3: 如何调整执行时间？

编辑crontab：
```bash
crontab -e
```

修改时间（格式：分 时 日 月 星期）：
```
30 15 * * *  # 每天15:30
0 16 * * *   # 每天16:00
30 9 * * 1-5 # 工作日9:30
```

#### Q4: 数据更新失败怎么办？

检查日志：
```bash
tail -100 logs/daily_knn_workflow_$(date +%Y%m%d).log
```

常见原因：
- 网络问题：AkShare无法访问
- 非交易日：今天没有交易数据
- 数据源问题：外部数据源维护

#### Q5: 如何立即执行一次？

```bash
bash scripts/test_workflow.sh
```

### 监控建议

#### 关键日志监控

关注以下日志关键词：
- `✅ 每日KNN工作流成功` - 成功完成
- `❌ 每日KNN工作流失败` - 执行失败  
- `🎯 预期提升X% > 1%，自动应用优化` - 触发优化
- `验证完成: X/Y条记录` - 验证进度

#### 数据质量监控

定期检查：
```bash
# 查看最近7天的预测验证情况
psql -U postgres -d stock_analysis -c "
SELECT batch_date, COUNT(*) as total,
       COUNT(actual_price_1day) as validated_1day,
       COUNT(actual_price_3day) as validated_3day
FROM knn_batch_predict
WHERE batch_date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY batch_date
ORDER BY batch_date DESC;
"
```

### 系统维护

#### 日志清理

自动清理：脚本会自动删除7天前的日志

手动清理：
```bash
find logs/ -name "daily_knn_workflow_*.log" -mtime +7 -delete
```

#### 数据库维护

定期检查knn_batch_predict表大小：
```bash
psql -U postgres -d stock_analysis -c "
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT batch_date) as total_days,
    MIN(batch_date) as earliest,
    MAX(batch_date) as latest
FROM knn_batch_predict;
"
```

### 高级配置

#### 调整并发数

编辑`backend/app/services/knn_batch_predict_service.py`：
```python
self.max_concurrent = 5  # 调整并发预测数
```

#### 调整优化阈值

编辑`backend/app/tasks/daily_knn_workflow.py`：
```python
if expected_improvement > 0.01:  # 改为0.02表示2%
```

### 卸载

```bash
# 删除定时任务
crontab -e
# 删除包含 daily_knn_task.sh 的行

# 删除脚本文件（可选）
# rm scripts/daily_knn_task.sh
# rm backend/app/tasks/daily_knn_workflow.py
```

---

**作者**: 股票分析大师团队  
**版本**: v1.0  
**创建时间**: 2025-10-14  
**最后更新**: 2025-10-14

