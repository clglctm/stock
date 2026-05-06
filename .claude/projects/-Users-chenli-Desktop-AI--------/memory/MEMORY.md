# 项目记忆

本文档包含项目相关的重要记忆和经验教训。

## 记忆文件

- [**LSTM-KNN 性能优化**](./lstm_knn_performance_optimization.md) 
- **4 项关键优化措施：向量化 KNN 预测、共享 LSTM 编码器、动态 Epoch 数、移除冗余查询**（2026-04-01 新增）
- [**数据下载优化 v2 - 智能时间判断**](./data_download_optimization_v2.md) 
	- **Baostock 数据下载的 17:30 时间判断规则和 7 天窗口智能检查逻辑**（2026-04-01 新增）
- [**KNN 批量预测筛选条件错误**](./knn_batch_predict_filter_fix.md) 
	- **⚠️ 重要：筛选条件应为 max(1 天，2 天，3 天) > 5%，而非只检查 3 天**（2026-04-01 修复）
- [**项目结构与数据源**](./project_structure.md) 
	- **项目文件结构、数据源使用说明、已废弃功能列表**（2026-03-29 更新）
- [**数据下载优化**](./data_download_optimization.md) 
	- **⚠️ 重要：Baostock 不支持多线程，必须跳过已存在数据**（2026-03-29 新增）
- [UI 设计规范](./ui-design-system.md) 
	- **所有功能模块必须遵循的统一 UI 设计方案**（深海蓝主题、中国股市配色、玻璃拟态风格）（2026-03-29）
- [内存管理](./memory_management.md) 
	- LSTM-KNN 批量预测内存泄漏错误与解决方案
- [后端股票搜索修复](./backend_stock_search_fix.md) 
	- 股票搜索功能相关错误与解决方案
- [**KNN 预测计算逻辑错误**](./knn_prediction_calculation_error.md) 
	- **⚠️ 重要：百分比/小数单位转换错误，价格与涨跌幅不匹配**
- [**项目记忆文档结构**](./project_structure.md) 
	- **项目核心文档路径、团队成员工作规则与记忆文档索引**（2026-04-06 新增）
- [**前端构建错误修复**](./frontend_build_fixes.md) 
	- **Vite 模块解析与 TypeScript 类型错误的 5 类问题与解决方案**（2026-04-06 新增）
