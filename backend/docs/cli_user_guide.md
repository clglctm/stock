# CLI 工具使用指南

**工具版本**: v1.0
**创建日期**: 2026-04-03
**框架**: Typer (Python)

---

## 📋 目录

1. [安装与配置](#安装与配置)
2. [命令概览](#命令概览)
3. [版本命令组](#版本命令组)
4. [服务器命令组](#服务器命令组)
5. [预测命令组](#预测命令组)
6. [训练命令组](#训练命令组)
7. [数据命令组](#数据命令组)
8. [模型命令组](#模型命令组)
9. [最佳实践](#最佳实践)

---

## 安装与配置

### 1. 安装 CLI 工具

```bash
cd backend
source venv/bin/activate
pip install -e .
```

### 2. 验证安装

```bash
stock-cli --help
```

### 3. 配置环境变量

确保 `.env` 文件配置正确:

```bash
DATABASE_URL=postgresql://chenli@localhost:5432/stock_analysis
REDIS_URL=redis://localhost:6379/0
```

---

## 命令概览

CLI 工具包含 6 个命令组，12+ 子命令:

```
stock-cli/
├── version          # 版本信息
├── server           # 服务器管理
│   ├── start        # 启动服务
│   └── health       # 健康检查
├── predict          # 预测功能
│   ├── knn          # KNN 预测
│   ├── lstm         # LSTM 预测
│   └── dqn          # DQN 预测
├── train            # 训练功能
│   ├── knn          # KNN 训练
│   ├── lstm         # LSTM 训练
│   └── dqn          # DQN 训练
├── data             # 数据管理
│   ├── download     # 下载数据
│   └── summary      # 数据摘要
└── model            # 模型管理
    ├── list         # 列出模型
    └── delete       # 删除模型
```

---

## 版本命令组

### 查看版本信息

```bash
stock-cli version
```

**输出示例**:

```
股票分析大师 CLI 工具
版本：v1.0
构建日期：2026-04-03
Python: 3.11.0
FastAPI: 0.104.1
```

---

## 服务器命令组

### 启动开发服务器

```bash
stock-cli server start --port 8000 --reload
```

**参数**:
- `--port`: 端口号 (默认：8000)
- `--reload`: 启用热重载 (开发模式)
- `--workers`: Worker 数量 (默认：1)

### 健康检查

```bash
stock-cli server health
```

**输出示例**:

```
✅ 后端服务正常
   - 路由数量：225
   - 数据库连接：正常
   - Redis 缓存：未启用 (使用内存缓存)
   - 运行时间：2h 15m
```

---

## 预测命令组

### KNN 预测

```bash
# 单股预测
stock-cli predict knn --stock 000001 --name "平安银行" --days 3

# 批量预测
stock-cli predict knn --batch stocks.txt --output results.csv

# 使用特定模型
stock-cli predict knn --stock 000001 --model lightweight_knn --use-gpu
```

**参数**:
- `--stock`: 股票代码 (必需)
- `--name`: 股票名称 (可选)
- `--days`: 预测天数 (1/3/5, 默认：3)
- `--model`: 模型类型 (auto/base_knn/faiss_knn/mahalanobis_knn/lightweight_knn)
- `--use-gpu`: 启用 GPU 加速
- `--use-cache`: 使用缓存 (默认：启用)
- `--profile`: 性能配置 (performance/balanced/accuracy)
- `--batch`: 批量预测文件
- `--output`: 输出文件路径

**输出示例**:

```
📊 KNN 预测结果 - 平安银行 (000001)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
模型类型：lightweight_knn
执行时间：52.3ms
缓存状态：未命中

预测详情:
  第 1 天：¥12.34 (+1.23%)
  第 2 天：¥12.56 (+1.78%)
  第 3 天：¥12.45 (-0.88%)
```

### LSTM 预测

```bash
stock-cli predict lstm --stock 000001 --days 5 --period daily
```

**参数**:
- `--stock`: 股票代码 (必需)
- `--days`: 预测天数 (默认：5)
- `--period`: 数据周期 (daily/weekly/monthly)
- `--use-gpu`: 启用 GPU 加速

### DQN 预测

```bash
stock-cli predict dqn --stock 000001 --horizon 10
```

**参数**:
- `--stock`: 股票代码 (必需)
- `--horizon`: 预测步长 (默认：10)
- `--checkpoint`: 检查点版本

---

## 训练命令组

### KNN 训练

```bash
# 基础训练
stock-cli train knn --stock 000001 --name "平安银行"

# 自定义参数
stock-cli train knn --stock 000001 --k 7 --period daily

# 使用 GPU
stock-cli train knn --stock 000001 --use-gpu --algorithm faiss_knn
```

**参数**:
- `--stock`: 股票代码 (必需)
- `--name`: 股票名称 (可选)
- `--k`: K 值 (默认：5, 范围：3-20)
- `--period`: 数据周期 (daily/weekly/monthly)
- `--use-gpu`: 启用 GPU 加速
- `--algorithm`: 算法类型 (base_knn/faiss_knn/mahalanobis_knn/lightweight_knn)

**输出示例**:

```
🎯 开始训练 KNN 模型 - 平安银行 (000001)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
数据周期：daily
训练样本：200 天
K 值：5
算法：lightweight_knn

训练进度:
  [1/4] 加载数据... ✓
  [2/4] 特征工程... ✓
  [3/4] 模型训练... ✓
  [4/4] 保存模型... ✓

✅ 训练完成!
   - 准确率：67.5%
   - 训练时间：1.23s
   - 模型版本：v20260403_143022
```

### LSTM 训练

```bash
stock-cli train lstm --stock 000001 --epochs 100 --batch-size 32
```

**参数**:
- `--stock`: 股票代码 (必需)
- `--epochs`: 训练轮数 (默认：100)
- `--batch-size`: 批次大小 (默认：32)
- `--lr`: 学习率 (默认：0.001)
- `--early-stopping`: 启用早停

### DQN 训练

```bash
stock-cli train dqn --stock 000001 --episodes 1000
```

**参数**:
- `--stock`: 股票代码 (必需)
- `--episodes`: 训练回合数 (默认：1000)
- `--gamma`: 折扣因子 (默认：0.99)
- `--lr`: 学习率 (默认：0.0001)
- `--buffer-size`: 回放缓冲区大小 (默认：10000)

---

## 数据命令组

### 下载数据

```bash
# 下载单只股票
stock-cli data download --stock 000001

# 下载多只股票
stock-cli data download --batch stocks.txt

# 全市场下载
stock-cli data download --all
```

**参数**:
- `--stock`: 股票代码
- `--batch`: 批量文件
- `--all`: 全市场
- `--start-date`: 开始日期 (YYYY-MM-DD)
- `--end-date`: 结束日期 (YYYY-MM-DD)
- `--force`: 强制覆盖已存在数据

### 数据摘要

```bash
stock-cli data summary --stock 000001
```

**输出示例**:

```
📊 数据摘要 - 平安银行 (000001)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
数据范围：2024-01-01 ~ 2026-04-03
总记录数：520 条
最新价格：¥12.34
52 周最高：¥15.67
52 周最低：¥10.23

数据质量:
  - 缺失天数：0
  - 异常值：0
  - 完整性：100%
```

---

## 模型命令组

### 列出模型

```bash
# 列出所有 KNN 模型
stock-cli model list --type knn

# 列出特定股票模型
stock-cli model list --stock 000001

# 列出所有模型
stock-cli model list
```

**输出示例**:

```
📦 模型列表
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[1] KNN - 平安银行 (000001)
    版本：v20260403_143022
    算法：lightweight_knn
    准确率：67.5%
    创建时间：2026-04-03 14:30:22

[2] LSTM - 平安银行 (000001)
    版本：v20260403_120000
    准确率：72.3%
    创建时间：2026-04-03 12:00:00
```

### 删除模型

```bash
# 删除特定模型
stock-cli model delete --stock 000001 --version v20260403_143022

# 删除股票所有模型
stock-cli model delete --stock 000001 --all

# 删除所有 KNN 模型
stock-cli model delete --type knn --all
```

**警告**: 删除操作不可恢复，请谨慎使用。

---

## 最佳实践

### 1. 批量预测

创建 `stocks.txt` 文件:

```
000001 平安银行
000002 万科 A
600036 招商银行
```

执行批量预测:

```bash
stock-cli predict knn --batch stocks.txt --output predictions.csv
```

### 2. 自动化脚本

创建 `daily_prediction.sh`:

```bash
#!/bin/bash
cd /path/to/backend
source venv/bin/activate

# 每日预测
stock-cli predict knn --batch top100.txt --output /data/predictions/$(date +%Y%m%d).csv

# 清理 7 天前数据
find /data/predictions -name "*.csv" -mtime +7 -delete
```

添加到 crontab:

```bash
0 9 * * 1-5 /path/to/daily_prediction.sh
```

### 3. 模型训练流水线

```bash
#!/bin/bash
# train_all.sh

STOCKS=(000001 000002 600036 600057)

for stock in "${STOCKS[@]}"; do
    echo "训练 $stock..."
    stock-cli train knn --stock $stock --algorithm lightweight_knn
    stock-cli train lstm --stock $stock
done

echo "所有模型训练完成!"
```

### 4. 性能优化

**使用缓存**:

```bash
# 首次预测（无缓存）
stock-cli predict knn --stock 000001

# 5 分钟内再次预测（使用缓存）
stock-cli predict knn --stock 000001 --use-cache
```

**GPU 加速**:

```bash
# KNN GPU 预测
stock-cli predict knn --stock 000001 --use-gpu --algorithm faiss_knn

# LSTM GPU 训练
stock-cli train lstm --stock 000001 --use-gpu
```

---

## 故障排查

### 常见问题

**1. 命令未找到**

```bash
# 确保已安装 CLI
pip install -e backend/

# 验证 PATH
which stock-cli
```

**2. 数据库连接失败**

```bash
# 检查.env 配置
cat backend/.env | grep DATABASE_URL

# 测试连接
psql -U chenli -d stock_analysis -c "SELECT 1"
```

**3. 模型训练失败**

```bash
# 检查数据完整性
stock-cli data summary --stock 000001

# 查看详细错误
stock-cli train knn --stock 000001 --verbose
```

---

## 命令速查表

| 功能 | 命令 |
|------|------|
| 查看版本 | `stock-cli version` |
| 健康检查 | `stock-cli server health` |
| KNN 预测 | `stock-cli predict knn --stock CODE` |
| LSTM 预测 | `stock-cli predict lstm --stock CODE` |
| DQN 预测 | `stock-cli predict dqn --stock CODE` |
| KNN 训练 | `stock-cli train knn --stock CODE` |
| LSTM 训练 | `stock-cli train lstm --stock CODE` |
| DQN 训练 | `stock-cli train dqn --stock CODE` |
| 下载数据 | `stock-cli data download --stock CODE` |
| 数据摘要 | `stock-cli data summary --stock CODE` |
| 列出模型 | `stock-cli model list` |
| 删除模型 | `stock-cli model delete --stock CODE` |

---

**文档更新日期**: 2026-04-03
**CLI 版本**: v1.0
