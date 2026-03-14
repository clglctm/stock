// API响应接口已移至 api.types.ts，此处仅重新导出以便兼容
export type { ApiResponse, SimpleApiResponse, PaginatedResponse, BatchOperationResult } from './api.types';

export interface TrainingConfigRequest {
  stock_code: string;
  period: string;
  config_name: string;
  window_size?: number;
  lookahead_days?: number;
  lstm_params?: Record<string, any>;
  knn_params?: Record<string, any>;
  batch_threshold_seconds?: number;
}

export interface TrainingConfigResponse {
  config_id: number;
  stock_code: string;
  period: string;
  config_name: string;
  window_size: number;
  lookahead_days: number;
  lstm_params: Record<string, any>;
  knn_params: Record<string, any>;
  batch_threshold_seconds: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TrainingRequest {
  stock_code: string;
  period: string;
  config_id?: number;
}

export interface TrainingResponse {
  success: boolean;
  model_version_id: number;
  version: string;
  model_path: string;
  training_duration: number;
  rmse?: number;
  mae?: number;
  direction_accuracy?: number;
}

export interface TrainingStatus {
  id: number;
  stock_code: string;
  period: string;
  version: string;
  status: string;
  training_duration?: number;
  rmse?: number;
  mae?: number;
  direction_accuracy?: number;
  created_at: string;
  updated_at: string;
}

export interface PredictionRequest {
  stock_code: string;
  period: string;
  model_version?: string;
  lookahead_days?: number;
}

export interface PredictionResponse {
  stock_code: string;
  period: string;
  version: string;
  predicted_price: number;
  predicted_change_percent: number;
  confidence: number;
  current_price: number;
  prediction_time: string;
  extra_outputs: Record<string, any>;
}

export interface ModelVersion {
  id: number;
  version: string;
  status: string;
  training_duration?: number;
  rmse?: number;
  mae?: number;
  direction_accuracy?: number;
  created_at: string;
}

export interface ModelListResponse {
  stock_code: string;
  period: string;
  models: ModelVersion[];
}

export interface EvaluationRequest {
  stock_code: string;
  period: string;
  model_version: string;
  start_date: string;
  end_date: string;
}

export interface EvaluationMetrics {
  rmse: number;
  mae: number;
  direction_accuracy: number;
  sample_size: number;
}

export interface EvaluationResponse {
  stock_code: string;
  period: string;
  model_version: string;
  metrics: EvaluationMetrics;
  evaluation_time: string;
}

export interface BatchRunResponse {
  success: boolean;
  batch_time: string;
  total_stocks: number;
  completed: number;
  failures: number;
  strong_signals: number;
  duration_seconds: number;
}

export interface StrongSignal {
  batch_time: string;
  stock_code: string;
  stock_name: string;
  current_price: number;
  prediction_1d_price: number;
  prediction_2d_price: number;
  prediction_3d_price: number;
  change_percent_1d: number;
  change_percent_2d: number;
  change_percent_3d: number;
  created_at: string;
}

export interface StrongSignalListResponse {
  batch_time: string;
  total: number;
  signals: StrongSignal[];
}

export interface CrossComparisonItem {
  stock_code: string;
  stock_name: string;
  prediction_time: string;
  current_price: number;
  knn_prediction_1d_price: number | null;
  knn_change_percent_1d: number | null;
  lstm_prediction_1d_price: number | null;
  lstm_change_percent_1d: number | null;
  knn_prediction_2d_price: number | null;
  knn_change_percent_2d: number | null;
  lstm_prediction_2d_price: number | null;
  lstm_change_percent_2d: number | null;
  knn_prediction_3d_price: number | null;
  knn_change_percent_3d: number | null;
  lstm_prediction_3d_price: number | null;
  lstm_change_percent_3d: number | null;
  confidence_3day: number | null;
  created_at: string;
}

export interface CrossComparisonResponse {
  success: boolean;
  total: number;
  comparison_time: string | null;
  lstm_batch_time: string | null;
  knn_batch_date: string | null;
  results: CrossComparisonItem[];
}

export interface CrossComparisonStatsResponse {
  success: boolean;
  total: number;
  comparison_time: string | null;
  lstm_batch_time: string | null;
  knn_batch_date: string | null;
}

export interface LstmKnnAIResponse {
  success: boolean;
  report_id: number | null;
  message: string;
  created_at: string | null;
}

export interface LstmKnnAIReport {
  id: number;
  created_at: string;
  ai_report: string;
}

export interface LstmKnnAIReportResponse {
  success: boolean;
  data: LstmKnnAIReport | null;
  error: string | null;
}

export interface LstmKnnAIDatesResponse {
  success: boolean;
  data: string[];  // 日期字符串数组，格式为 "YYYY-MM-DD"
  error?: string;
}

export interface MagicNineTurnItem {
  stock_code: string;
  stock_name: string;
  nine_turn_signal: number;
}

export interface MagicNineTurnResponse {
  success: boolean;
  message?: string;
  total: number;
  results: MagicNineTurnItem[];
  filter_time: string | null;
}

