# KNN v3.0 测试指南

## 运行测试

### 单元测试
```bash
cd backend
source venv/bin/activate

# 运行所有测试
pytest tests/ -v

# 运行特定测试
pytest tests/test_ensemble_regressor.py -v
pytest tests/test_prediction_fusion.py -v
pytest tests/test_ensemble_api.py -v
```

### 性能测试

```bash
# 测试响应时间
time curl -X POST http://127.0.0.1:8000/api/v1/knn-enhanced/predict/ensemble \
  -H "Content-Type: application/json" \
  -d '{"stock_code": "600519", "prediction_days": 3}'

# 预期: <2秒
```

### 准确率验证

**方法**: 使用历史数据回测

```python
# 示例代码
from datetime import datetime, timedelta

# 1. 选择验证期（如最近30天）
validation_period = 30

# 2. 对每天进行预测
# 3. 等待实际结果
# 4. 计算准确率

# 方向准确率 = 正确预测方向的次数 / 总预测次数
# 价格MAPE = mean(|预测价格 - 实际价格| / 实际价格)
```

**待实施**: 完整的回测框架

