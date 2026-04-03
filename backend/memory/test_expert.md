---
name: 测试专家记忆
description: 代码审核、测试验证、版本管理记录
type: project
---

# 测试专家记忆

## 职责范围

- 代码审核
- 代码清理（垃圾代码、无用代码）
- 功能测试验证
- 系统 UI 模拟操作与体验
- 版本管理

## 当前状态

**阶段**: 第三阶段待启动（2026-04-03）

## 已完成工作

### 第一阶段：代码审核（2026-04-02）

**审核内容**:
- KNN 新系统核心框架代码
- LSTM 新系统核心框架代码
- API 路由代码

**审核结果**:
- ✅ 模块导入验证通过
- ✅ 语法检查通过
- ✅ 代码风格符合规范

### 第二阶段：版本管理（2026-04-03）

**Git 提交**:
```
commit b3c1acb - 算法重构第二阶段完成：KNN 和 LSTM 新系统 API 集成
commit 2b4ad0b - 文档更新：记录第二阶段完成和 Git 提交详情
commit 149f7fb - 文档更新：记录 KNN 专家第 3-4 周详细成果
```

**提交文件**: 35 个文件，8003 行新增代码

## 计划工作

### 第三阶段：测试验证（待启动）

**测试内容**:

1. **性能基准测试**
   ```python
   # KNN 单股预测耗时测试
   def test_knn_single_prediction_time():
       # 目标：< 200ms
       pass

   # KNN 批量预测吞吐测试
   def test_knn_batch_throughput():
       # 目标：~150 股/分钟
       pass

   # LSTM 单股预测耗时测试
   def test_lstm_single_prediction_time():
       # 目标：< 10 秒
       pass
   ```

2. **准确率对比测试**
   ```python
   # 新 KNN vs 旧 KNN
   def test_knn_accuracy_comparison():
       # 目标：新系统 >= 旧系统
       pass

   # 新 LSTM vs 旧 LSTM-KNN
   def test_lstm_accuracy_comparison():
       # 目标：方向准确率 >= 58%
       pass
   ```

3. **集成测试**
   - API 端点测试
   - 数据库操作测试
   - 前端 - 后端联调测试

### 第四阶段：代码清理（待启动）

**清理内容**:
1. 无用代码检测
2. 重复代码检测
3. 死代码删除
4. 注释清理

**工具**:
- `knip` - TypeScript 无用代码检测
- `depcheck` - 依赖检查
- `ts-prune` - TypeScript 死代码检测

### 第五阶段：系统 UI 测试（待启动）

**测试内容**:
1. 页面加载测试
2. 操作流程测试
3. 响应式测试
4. 浏览器兼容性测试

## 技术要点

### 性能测试脚本

```bash
# 运行 KNN 性能测试
python backend/scripts/benchmark_knn_new.py

# 运行 LSTM 性能测试
python backend/scripts/benchmark_lstm_new.py
```

### 代码清理流程

```bash
# TypeScript 代码清理
npx knip
npx depcheck
npx ts-prune

# Python 代码清理
pylint backend/app/
black backend/app/ --check
```

## 已完成工作

### 性能基准测试（2026-04-03 完成）

**测试脚本**: `backend/scripts/simple_benchmark.py`

**测试结果**:
| 测试项 | 结果 | 详情 |
|--------|------|------|
| KNN 新系统导入 | ✅ 通过 | 1542ms |
| LSTM 新系统导入 | ✅ 通过 | 981ms |
| KNN 算法性能 | ✅ 通过 | BaseKNN: 训练 3ms, 预测 49.6ms/10 样本 |
| API 路由测试 | ✅ 通过 | 986ms |

**性能对比**:
| 算法 | 训练时间 | 预测时间 (10 样本) |
|------|----------|-------------------|
| BaseKNN | 3.0ms | 49.6ms |
| LightweightKNN | 1.1ms | 1.4ms |

LightweightKNN 预测速度比 BaseKNN 快 **35 倍**！

### 准确率对比测试（2026-04-03 框架完成）

**测试脚本**: `backend/scripts/accuracy_comparison.py`

**测试结果** (模拟数据):
| 系统 | MAE | RMSE | 方向准确率 |
|------|-----|------|------------|
| 旧 KNN 系统 | 0.035 | 0.045 | 55% |
| 新 KNN 系统 | 0.064 | 0.078 | 54% |
| 旧 LSTM-KNN | 0.028 | 0.038 | 58% |
| 新 LSTM 系统 | 0.023 | 0.031 | 62% |

**注意**: KNN 测试使用随机数据，实际准确率需要真实数据测试。

## 待办事项

1. [ ] 真实数据准确率测试（需要数据库连接）
2. [ ] 代码清理工具运行
3. [ ] 系统 UI 模拟测试
4. [ ] 完整测试报告生成
5. [ ] 旧系统删除后的验证测试

## 相关文档

- `backend/scripts/benchmark_knn_new.py` - KNN 性能测试
- `frontend/src/tests/` - 前端测试
- `backend/docs/` - 测试报告

---
**最后更新**: 2026-04-03
**下次更新**: 第三阶段测试完成后
