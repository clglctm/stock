/**
 * LSTM 新系统类型定义
 * ====================
 * 定义 LSTM 专家系统 v2.0 相关的 TypeScript 类型接口
 */

import type { ApiResponse } from './api.types';

// 重新导出 ApiResponse
export type { ApiResponse };

// ==================== 预测相关类型 ====================

/**
 * LSTM 预测请求
 */
export interface LSTMPredictionRequest {
  stock_code: string;
  period?: 'daily' | 'weekly' | 'monthly';
  horizons?: string;  // 逗号分隔的天数，如 "1,2,3"
  model_version?: string;
}

/**
 * LSTM 预测结果
 */
export interface LSTMPredictionResult {
  success: boolean;
  stock_code: string;
  stock_name: string;
  predictions: Array<{
    horizon: number;
    predicted_price: number;
    change_percent?: number;
  }>;
  model_version: string;
  prediction_time: string;
}

// ==================== 训练相关类型 ====================

/**
 * LSTM 训练请求
 */
export interface LSTMTrainingRequest {
  stock_code: string;
  stock_name?: string;
  period?: 'daily' | 'weekly' | 'monthly';
  epochs?: number;
  batch_size?: number;
  sequence_length?: number;
  use_cache?: boolean;
}

/**
 * LSTM 训练结果
 */
export interface LSTMTrainingResult {
  success: boolean;
  stock_code: string;
  stock_name: string;
  version: string;
  rmse?: number;
  mae?: number;
  direction_accuracy?: number;
  training_time: number;
  epochs_completed: number;
  model_path?: string;
  message?: string;
}

// ==================== 模型管理相关类型 ====================

/**
 * LSTM 模型信息
 */
export interface LSTMModelInfo {
  version: string;
  created_at: string;
  status: 'training' | 'completed' | 'failed';
  rmse?: number;
  mae?: number;
  direction_accuracy?: number;
}

/**
 * LSTM 模型列表响应
 */
export interface LSTMModelListResponse {
  success: boolean;
  stock_code: string;
  period: string;
  models: LSTMModelInfo[];
  total_models: number;
}

/**
 * LSTM 模型删除响应
 */
export interface LSTMModelDeleteResponse {
  success: boolean;
  message: string;
}

// ==================== 评估相关类型 ====================

/**
 * LSTM 评估指标
 */
export interface LSTMEvaluationMetrics {
  rmse: number;
  mae: number;
  direction_accuracy: number;
  final_balance?: number;
  total_return?: number;
  sharpe_ratio?: number;
  max_drawdown?: number;
}

/**
 * LSTM 评估响应
 */
export interface LSTMEvaluationResponse {
  success: boolean;
  stock_code: string;
  version: string;
  metrics: LSTMEvaluationMetrics;
}

// ==================== 回测相关类型 ====================

/**
 * LSTM 回测请求
 */
export interface LSTMBacktestRequest {
  stock_code: string;
  model_version?: string;
  start_date?: string;
  end_date?: string;
  initial_balance?: number;
}

/**
 * LSTM 回测结果
 */
export interface LSTMBacktestResult {
  success: boolean;
  stock_code: string;
  model_version: string;
  backtest_result: {
    final_balance: number;
    total_return: number;
    sharpe_ratio: number;
    max_drawdown: number;
    num_trades: number;
    win_rate: number;
    message?: string;
  };
}
