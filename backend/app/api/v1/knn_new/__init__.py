"""
KNN 新系统 API 路由模块（v3.0 重构版）
========================================

提供简化的 KNN 训练和预测接口：
- POST /api/v1/knn-new/predict - 执行预测
- POST /api/v1/knn-new/train - 训练模型
- GET /api/v1/knn-new/models/{stock_code} - 获取模型列表
- DELETE /api/v1/knn-new/models/{stock_code} - 删除模型
- GET /api/v1/knn-new/stats - 获取统计信息
"""

from app.api.v1.knn_new import prediction, training, models

__all__ = ["prediction", "training", "models"]
