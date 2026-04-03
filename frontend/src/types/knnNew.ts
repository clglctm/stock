/**
 * KNN 新系统类型定义
 * ===================
 * 定义 KNN v3.0 重构版相关的 TypeScript 类型接口
 */

import type { ApiResponse } from './api.types';

// 重新导出 ApiResponse
export type { ApiResponse };

// ==================== 预测相关类型 ====================

/**
 * KNN 预测请求
 */
export interface KNNPredictionRequest {
  stock_code: string;
  stock_name?: string;
  prediction_days?: number;
  model_type?: 'auto' | 'base_knn' | 'faiss_knn' | 'mahalanobis_knn' | 'lightweight_knn';
  use_gpu?: boolean;
  use_cache?: boolean;
  profile?: 'performance' | 'accuracy' | 'balanced';
}

/**
 * KNN 预测结果
 */
export interface KNNPredictionResult {
  success: boolean;
  stock_code: string;
  stock_name: string;
  predictions: Array<{
    day: number;
    price: number;
    change_percent: number;
  }>;
  model_type: string;
  profile: string;
  execution_time_ms: number;
  use_cache: boolean;
}

// ==================== 训练相关类型 ====================

/**
 * KNN 训练请求
 */
export interface KNNTrainingRequest {
  stock_code: string;
  stock_name?: string;
  period?: string;
  k_value?: number;
  use_gpu?: boolean;
}

/**
 * KNN 训练结果
 */
export interface KNNTrainingResult {
  success: boolean;
  stock_code: string;
  stock_name: string;
  k_value: number;
  accuracy: number;
  training_time_ms: number;
  model_path?: string;
  message?: string;
}

// ==================== 模型管理相关类型 ====================

/**
 * KNN 模型信息
 */
export interface KNNModelInfo {
  version: string;
  created_at: string;
  status: 'training' | 'completed' | 'failed';
  k_value?: number;
  accuracy?: number;
  execution_time_ms?: number;
}

/**
 * KNN 模型列表响应
 */
export interface KNNModelListResponse {
  success: boolean;
  stock_code: string;
  period: string;
  models: KNNModelInfo[];
  total_models: number;
}

/**
 * KNN 模型删除响应
 */
export interface KNNModelDeleteResponse {
  success: boolean;
  message: string;
}

// ==================== 数据摘要相关类型 ====================

/**
 * KNN 数据摘要响应
 */
export interface KNNDataSummaryResponse {
  success: boolean;
  stock_code: string;
  period: string;
  total_records: number;
  date_range: {
    start: string;
    end: string;
  };
  price_stats: {
    current: number;
    min: number;
    max: number;
    avg: number;
  };
  volatility: number;
}
