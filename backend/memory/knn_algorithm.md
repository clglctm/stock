# KNN 算法核心规范

> 版本：v3.0 | 最后更新：2026-03-30

## 核心服务

**统一使用 v2 服务**: `from app.services.knn.enhanced_knn_v2_service import enhanced_knn_service_v2`

### 关键配置（已优化）

```python
# 动态阈值 - 增大 1 天/2 天差异
DYNAMIC_THRESHOLDS = {
    1: (-0.025, -0.008, 0.008, 0.025),   # 1 天：±0.8%/±2.5%
    2: (-0.05, -0.02, 0.02, 0.05),       # 2 天：±2%/±5%
    3: (-0.06, -0.025, 0.025, 0.06),     # 3 天：±2.5%/±6%
}

# Lookback Days - 差异化
lookback_days = 200 + prediction_days * 100  # 1 天=300, 2 天=400, 3 天=500

# 方向变化率映射 - 动态
base_change = 0.02 + 0.015 * prediction_days
direction_map = {
    'strong_down': -base_change * 2.5,
    'down': -base_change * 1.2,
    'neutral': 0.005 * (prediction_days - 2),  # 1 天=-0.5%, 2 天=0%, 3 天=+0.5%
    'up': base_change * 1.2,
    'strong_up': base_change * 2.5
}
```

## 主要错误与解决方案

### 错误 1: 1 天和 2 天预测结果相同
**解决**: lookback_days差异化 + 动态阈值 + direction_map 动态化

### 错误 2: Edit 工具修改文件失败
**解决**: 使用 Python 脚本进行字符串替换（中文编码问题）

### 错误 3: 百分比/小数单位混淆
**解决**: 在服务层进行单位转换 `predicted_change_percent / 100.0`

## 完整规范文档

详见：`/Users/chenli/Desktop/AI 编程/股票分析/backend/memory/knn_algorithm_spec.md`
