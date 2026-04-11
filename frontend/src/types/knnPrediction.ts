/**
 * KNN 预测相关类型定义
 * ====================
 *
 * 定义批量预测和 Magic_sort 股票相关的 TypeScript 类型
 *
 * 作者：股票分析大师团队
 * 版本：v1.0
 * 创建时间：2025-10-09
 */

import { PredictionResult } from '../services/knnPredictionService';

/**
 * Magic_sort 表中的股票信息
 */
export interface MagicSortStock {
  stock_code: string;
  stock_name: string;
  magic_score: number;
  roc_rank: number;
  roe_rank: number;
  sequence_number: number;
  updated_at: string;
}

/**
 * 批量预测结果
 */
export interface BatchPredictionResult {
  stock_code: string;
  stock_name: string;
  current_price: number;
  current_trade_date?: string; // 当前价格所在的交易日期（YYYY-MM-DD 格式）

  // 三个时间维度的预测
  prediction_1day: number;
  prediction_2day: number;
  prediction_3day: number;

  // 三个时间维度的涨跌幅
  change_percent_1day: number;
  change_percent_2day: number;
  change_percent_3day: number;

  // 3 天预测的置信度（作为主要参考）
  confidence_3day: number;

  // 操作建议
  recommendation: string;
  recommendation_color: string;

  // 状态
  status: 'success' | 'failed' | 'pending';
  error_message?: string;

  // 预测 ID（用于查看详情）
  prediction_ids?: {
    day1?: string;
    day2?: string;
    day3?: string;
  };

  // Phase 1 + Phase 2 优化信息（KNN-UI-001 新增）
  optimization_enabled?: boolean; // 是否启用优化
  feature_dim?: number; // 特征维度
  attention_weights?: Record<string, number>; // 注意力权重
  selected_k?: number; // 自适应 K 值
  sample_quality?: number; // 样本质量评分
  time_decay_applied?: boolean; // 是否应用时间衰减
}

/**
 * 多天数预测响应
 */
export interface MultiplePredictionResult {
  stock_code: string;
  stock_name: string;
  predictions: PredictionResult[];
  current_price: number;
}

/**
 * 批量预测进度
 */
export interface BatchPredictionProgress {
  current: number;
  total: number;
  currentStock?: string;
  estimatedTimeRemaining?: number;
}

/**
 * 预测状态
 */
export type PredictionStatus =
  | 'idle'
  | 'loading'
  | 'predicting'
  | 'completed'
  | 'error';
