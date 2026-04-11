/**
 * DQN 类型定义
 * ===========
 * 定义 DQN 交易策略系统相关的 TypeScript 类型接口
 */

// 通用 API 响应类型已移至 api.types.ts
import type { ApiResponse } from './api.types';

// 重新导出 ApiResponse 供其他模块使用
export type { ApiResponse };

// 训练请求
export interface TrainingRequest {
  stock_code: string;
  config_id: number;
  total_timesteps?: number;
}

// 自动创建配置的训练请求
export interface TrainingRequestWithAutoConfig {
  stock_code: string;
  stock_name: string;
  total_timesteps?: number;
  max_steps?: number;
  required_days?: number;
}

// 训练响应
export interface TrainingResponse {
  success: boolean;
  model_version_id: number;
  version: string;
  model_path: string;
  training_time: number;
  training_episodes: number;
  metrics: Record<string, any>;
}

// 训练状态
export interface TrainingStatus {
  id: number;
  stock_code: string;
  version: string;
  status: 'training' | 'completed' | 'failed';
  training_episodes?: number;
  training_time?: number;
  total_return?: number;
  sharpe_ratio?: number;
  max_drawdown?: number;
  created_at?: string;
  updated_at?: string;
}

// 训练配置请求
export interface TrainingConfigRequest {
  stock_code: string;
  config_name: string;
  state_features?: Record<string, any>;
  reward_config?: Record<string, any>;
  hyperparameters?: Record<string, any>;
}

// 训练配置响应
export interface TrainingConfigResponse {
  config_id: number;
  stock_code: string;
  config_name: string;
}

// 预测请求
export interface PredictionRequest {
  stock_code: string;
  model_version?: string;
}

// 预测响应
export interface PredictionResponse {
  success: boolean;
  stock_code: string;
  action: number;
  action_name: string;
  q_values: {
    sell: number;
    hold: number;
    buy: number;
  };
  confidence: number;
  state_features: Record<string, any>;
}

// 预测历史项
export interface PredictionHistoryItem {
  id: number;
  stock_code: string;
  trade_date: string;
  action: number;
  action_name: string;
  q_values: {
    sell: number;
    hold: number;
    buy: number;
  };
  confidence: number;
  created_at: string;
}

// 预测历史响应
export interface PredictionHistoryResponse {
  success: boolean;
  stock_code: string;
  signals: PredictionHistoryItem[];
  total: number;
}

// 回测请求
export interface BacktestRequest {
  stock_code: string;
  model_version: string;
  start_date: string;
  end_date: string;
  initial_balance?: number;
}

// 回测指标
export interface BacktestMetrics {
  total_return: number;
  sharpe_ratio: number;
  max_drawdown: number;
  final_balance: number;
  max_balance: number;
  min_balance: number;
  total_steps: number;
  buy_count: number;
  sell_count: number;
  hold_count: number;
  total_trades: number;
  avg_reward: number;
  total_reward: number;
}

// 回测历史项
export interface BacktestHistoryItem {
  step: number;
  action: number;
  reward: number;
  cash: number;
  shares_held: number;
  total_asset: number;
  date?: string;
  return_pct: number;
}

// 回测响应
export interface BacktestResponse {
  success: boolean;
  stock_code: string;
  start_date: string;
  end_date: string;
  initial_balance: number;
  final_balance: number;
  metrics: BacktestMetrics;
  history: BacktestHistoryItem[];
}

// 模型版本
export interface ModelVersion {
  id: number;
  version: string;
  status: 'training' | 'completed' | 'failed';
  training_episodes?: number;
  total_return?: number;
  sharpe_ratio?: number;
  max_drawdown?: number;
  created_at?: string;
}

// 模型列表响应
export interface ModelListResponse {
  success: boolean;
  stock_code: string;
  models: ModelVersion[];
}

// 清理响应
export interface CleanupResponse {
  success: boolean;
  stock_code: string;
  deleted_models: number;
  deleted_signals: number;
  deleted_configs: number;
  message?: string;
}
