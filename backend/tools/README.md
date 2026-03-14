# 维护工具脚本

本目录包含系统维护和检查相关的工具脚本。

## 脚本说明

### check_data_pollution.py
**功能**：检查数据库中的数据污染情况
**用途**：排查数据质量问题，识别异常数据
**使用方法**：
```bash
cd backend/tools
python check_data_pollution.py
```

### clean_data_pollution.py
**功能**：清理数据库中的污染数据
**用途**：修复和清理识别出的异常数据
**使用方法**：
```bash
cd backend/tools
python clean_data_pollution.py
```
**注意**：此脚本会修改数据库，请谨慎使用，建议先备份数据库

### check_knn_system.py
**功能**：检查KNN预测系统的运行状态
**用途**：验证KNN模型的配置和数据完整性
**使用方法**：
```bash
cd backend/tools
python check_knn_system.py
```

### test_index_knn.py
**功能**：测试指数KNN预测功能
**用途**：验证市场指数的KNN预测是否正常工作
**使用方法**：
```bash
cd backend/tools
python test_index_knn.py
```

## 注意事项

1. 这些脚本直接操作数据库，执行前请确保：
   - 已正确配置数据库连接
   - 理解脚本的作用和影响
   - 对于会修改数据的脚本，先备份数据库

2. 脚本需要在正确的Python环境中运行：
   ```bash
   # 激活虚拟环境
   source ../venv/bin/activate
   # 然后运行脚本
   python script_name.py
   ```

3. 如果遇到导入错误，可能需要调整Python路径：
   ```bash
   export PYTHONPATH="/Users/chenli/Desktop/AI 编程/股票分析/backend:$PYTHONPATH"
   ```

## 维护建议

- 定期运行 `check_data_pollution.py` 检查数据质量
- 定期运行 `check_knn_system.py` 验证KNN系统健康状态
- 在重大数据更新后，运行相关检查脚本确保数据完整性

