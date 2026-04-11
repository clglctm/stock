from fastapi import APIRouter
from app.api.v1 import analysis, config, comprehensive_data, stock_config, financial, health, magic_sort_api
# 导入统一股票API
from app.api.v1 import unified_stock_api
# 导入简化查询API
from app.api.v1 import simple_query
# 导入新的性能监控API
from app.api.v1 import performance as performance_api
# 导入新的用户反馈API
from app.api.v1 import feedback as feedback_api
# 导入技术分析API
from app.api.v1 import technical_analysis
# 导入趋势分析API
from app.api.v1 import trend_analysis
# 导入指数数据API
from app.api.v1 import market_data
# 导入K线数据API
from app.api.v1 import kline
# 导入神奇排序K线数据批量更新API
from app.api.v1 import magic_sort_kline
# 导入神奇排序批量更新API
from app.api.v1 import magic_sort_batch_update
# 导入数据源管理API
from app.api.v1 import data_source
# 导入数据源状态API
from app.api.v1 import data_source_status
# 导入WebSocket API
from app.api.v1 import websocket
# 导入热门股票分析API
from app.api.v1 import hot_stocks
from app.api.v1 import market_sentiment
# 导入股票基本信息API
from app.api.v1 import stock_basic_info
# 导入增强KNN预测API
# 导入KNN批量预测API
# 导入KNN算法优化API
# 导入AI报告API
from app.api.v1 import ai_reports
# 导入AI KNN报告API
# 导入技术分析批量更新API
from app.api.v1 import technical_analysis_batch_update
# 导入指数AI分析API
from app.api.v1 import index_ai_analysis
# 导入数据质量查询API
from app.api.v1 import data_quality
# 导入调度器管理API
from app.api.v1 import scheduler
# 导入数据质量检查API
from app.api.v1 import data_quality_check
# 导入监控API
from app.api.v1 import monitor
# 导入多源数据融合API
from app.api.v1 import multi_source_fusion
# 导入统计分析API
# 导入每周交易日涨跌概率统计API
from app.api.v1 import weekly_trading_day_probability
# 导入多维价格分析API
from app.api.v1 import multi_dimensional_price_analysis
# 导入DQN API
# 导入个股分析专家API
# 已删除注释掉的API模块，简化路由配置

api_router = APIRouter()

# 健康检查API（优先级最高）
api_router.include_router(health.router, tags=["健康检查"])

# 配置管理API（提供系统配置的获取和更新）
api_router.include_router(config.router, tags=["配置管理"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["数据分析（含流式）"])

# 统一股票数据API（整合多个重复的股票API）
api_router.include_router(unified_stock_api.router, prefix="/stocks", tags=["统一股票数据"])

# fast_stocks 兼容层（已整合到 unified_stock_api，前端使用 /stocks 端点）

# 注意：simple_query、stock_query 提供真实数据，需要注册以支持前端调用
# 这些API提供真实的股票数据查询功能，与unified_stock_api互补

# 注册简化查询API（提供真实的股票数据）
api_router.include_router(simple_query.router, tags=["简化查询"])

# 注册简化查询API的兼容端点（/stocks/simple-query）
api_router.include_router(simple_query.router, prefix="/stocks", tags=["简化查询（兼容）"])

# 注意：以下API已整合或迁移
# fast_stocks: 已用兼容层替代
# financial: 已整合到stocks路由

# 神奇排序API（新增）
api_router.include_router(magic_sort_api.router, prefix="/magic-sort", tags=["神奇排序"])

# 神奇排序K线数据批量更新API（新增）
api_router.include_router(magic_sort_kline.router, prefix="/magic-sort", tags=["神奇排序K线数据"])

# 神奇排序批量更新API（新增）
api_router.include_router(magic_sort_batch_update.router, prefix="/magic-sort/batch-update", tags=["神奇排序批量更新"])

# 注意：performance_api 已在第12行导入和注册

# 用户反馈API（新增）
api_router.include_router(feedback_api.router, prefix="/feedback", tags=["用户反馈"])

# 数据源管理API（新增）
api_router.include_router(data_source.router, prefix="/data-source", tags=["数据源管理"])

# 数据源状态API（新增）
api_router.include_router(data_source_status.router, prefix="/data-source-status", tags=["数据源状态"])

# 技术分析API（新增）
api_router.include_router(technical_analysis.router, prefix="/technical-analysis", tags=["技术分析"])

# 趋势分析API（新增）
api_router.include_router(trend_analysis.router, prefix="/trend-analysis", tags=["趋势分析"])

# 指数数据API（新增）
api_router.include_router(market_data.router, prefix="/market-data", tags=["指数数据"])

# K线数据API（新增）
api_router.include_router(kline.router, prefix="/kline", tags=["K线数据"])

# WebSocket API（新增）
api_router.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])

# 热门股票分析API（新增）
api_router.include_router(hot_stocks.router, prefix="/hot-stocks", tags=["热门股票分析"])

# 市场情绪评分API（新增）
api_router.include_router(market_sentiment.router, prefix="/market-sentiment", tags=["市场情绪评分"])

# AI智能选股API（新增）
from app.api.v1.ai_stock_selection import router as ai_stock_selection_router
api_router.include_router(ai_stock_selection_router, prefix="/ai-stock-selection", tags=["AI智能选股"])

# 股票基本信息API（新增）
api_router.include_router(stock_basic_info.router, tags=["股票基本信息"])

# 增强KNN预测API（v2.0）

# KNN批量预测API（自动预测功能）

# KNN算法优化API（算法持续进化）

# AI报告API（新增）
api_router.include_router(ai_reports.router, prefix="/ai-reports", tags=["AI分析报告"])

# AI KNN报告API（新增）

# 技术分析批量更新API（新增）
api_router.include_router(technical_analysis_batch_update.router, prefix="/technical-analysis-batch", tags=["技术分析批量更新"])

# 指数AI分析API（新增）
api_router.include_router(index_ai_analysis.router, tags=["指数AI分析"])

# 数据质量查询API（新增）
api_router.include_router(data_quality.router, prefix="/data-quality", tags=["数据质量"])

# 调度器管理API（新增）
api_router.include_router(scheduler.router, prefix="/scheduler", tags=["调度器管理"])

# 数据质量检查API（新增）
api_router.include_router(data_quality_check.router, prefix="/quality-check", tags=["数据质量检查"])

# 监控API（新增）
api_router.include_router(monitor.router, prefix="/monitor", tags=["监控"])

# 多源数据融合API（阶段3新增）
api_router.include_router(multi_source_fusion.router, prefix="/multi-source", tags=["多源数据融合"])

# 统计分析API（新增）

# 每周交易日涨跌概率统计API（新增）
api_router.include_router(weekly_trading_day_probability.router, prefix="/weekly-trading-day-probability", tags=["每周交易日涨跌概率"])

# 每月涨跌概率统计API（新增）
from app.api.v1 import monthly_trading_day_probability
api_router.include_router(monthly_trading_day_probability.router, prefix="/monthly-trading-day-probability", tags=["每月涨跌概率"])

# 多维价格分析API（新增）
api_router.include_router(multi_dimensional_price_analysis.router, prefix="/multi-dimensional-analysis", tags=["多维价格分析"])

# KNN回测API（新增）

# 新闻情感分析API（新增）
from app.api.v1 import news_sentiment
api_router.include_router(news_sentiment.router, tags=["新闻情感分析"])


# DQN 新系统 API（v2.0 重构版）
from app.api.v1.dqn_new import training as dqn_new_training, prediction as dqn_new_prediction, evaluation as dqn_new_evaluation, models as dqn_new_models
api_router.include_router(dqn_new_training.router, prefix="/dqn-new", tags=["DQN 新系统 - 训练"])
api_router.include_router(dqn_new_prediction.router, prefix="/dqn-new", tags=["DQN 新系统 - 预测"])
api_router.include_router(dqn_new_evaluation.router, prefix="/dqn-new", tags=["DQN 新系统 - 评估"])
api_router.include_router(dqn_new_models.router, prefix="/dqn-new", tags=["DQN 新系统 - 模型管理"])

# LSTM 新系统 API（v5.0 重构版）
from app.api.v1.lstm import router as lstm_router
api_router.include_router(lstm_router, prefix="/lstm", tags=["LSTM 新系统"])


# KNN 新系统 API（v3.0 重构版）
from app.api.v1.knn_new import prediction as knn_new_prediction, training as knn_new_training, models as knn_new_models
api_router.include_router(knn_new_prediction.router, prefix="/knn-new", tags=["KNN 新系统 - 预测"])
api_router.include_router(knn_new_training.router, prefix="/knn-new", tags=["KNN 新系统 - 训练"])
api_router.include_router(knn_new_models.router, prefix="/knn-new", tags=["KNN 新系统 - 模型管理"])

# 个股分析专家 API（新增）
from app.api.v1 import stock_expert_analysis
api_router.include_router(stock_expert_analysis.router, prefix="/stock-expert-analysis", tags=["个股分析专家"])
# 短线技术选股API（新增）
from app.api.v1 import short_term_investing
api_router.include_router(short_term_investing.router, prefix="/short-term-investing", tags=["短线技术选股"])

# 当天预测结果API（新增）
from app.api.v1 import today_stock
api_router.include_router(today_stock.router, prefix="/today-stock", tags=["当天预测结果"])

# 模型集成预测 API（新增）
from app.api.v1.ensemble import prediction as ensemble_prediction
api_router.include_router(ensemble_prediction.router, tags=["模型集成预测"])

# LSTM 统一预测 API（v2.0 重构版）
from app.api.v1.lstm import router as lstm_router
api_router.include_router(lstm_router, prefix="/lstm", tags=["LSTM 统一预测"])

# 已删除注释掉的API路由，简化系统架构
# KNN 批量预测 API（新增）
from app.api.v1.knn_batch_predict import router as knn_batch_predict_router
api_router.include_router(knn_batch_predict_router, tags=["KNN 批量预测"])

# 准确率监控 API（新增）
from app.api.v1.accuracy_monitoring import router as accuracy_monitoring_router
api_router.include_router(accuracy_monitoring_router, tags=["准确率监控"])
