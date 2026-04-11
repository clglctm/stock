"""
数据模型模块
"""

# 只导入最核心的模型，避免循环依赖和语法错误
from app.models.ai_report import AIReport
from app.models.stock_date import StockDate
from app.models.dqn_model import (
    DQNTrainingConfig,
    DQNModelVersion,
    DQNTrainingHistory,
    DQNTradingSignal
)
from app.models.stock_expert_analysis import StockExpertAnalysis
from app.models.short_term_investing import ShortTermInvesting
from app.models.today_stock import TodayStock
from app.models.knn_optimization import (
    KNNAlgorithmConfig,
    KnnOptimizationHistory,
    KnnModelPerformanceTracking
)
from app.models.knn_batch_prediction import KNNBatchPrediction
from app.models.prediction_accuracy import PredictionAccuracyRecord, AccuracyStatistics

__all__ = [
    'AIReport',
    'StockDate',
    'DQNTrainingConfig',
    'DQNModelVersion',
    'DQNTrainingHistory',
    'DQNTradingSignal',
    'StockExpertAnalysis',
    'ShortTermInvesting',
    'TodayStock',
    'KNNAlgorithmConfig',
    'KnnOptimizationHistory',
    'KnnModelPerformanceTracking',
    'KNNBatchPrediction',
    'PredictionAccuracyRecord',
    'AccuracyStatistics',
]

