"""
LSTM 专家系统 API 路由模块（第 2 周新实现）
========================================

提供简化的 LSTM 训练和预测接口：
- POST /api/v1/lstm-new/train - 训练模型
- POST /api/v1/lstm-new/predict - 执行预测
- GET /api/v1/lstm-new/models/{stock_code}/{period} - 获取模型列表
- DELETE /api/v1/lstm-new/models/{stock_code}/{period}/{version} - 删除模型
- GET /api/v1/lstm-new/status - 获取训练状态
"""

from app.api.v1.lstm_new import training, prediction, models

__all__ = ["training", "prediction", "models"]
