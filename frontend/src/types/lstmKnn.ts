/**
 * LSTM-KNN 混合模型相关类型定义
 */

// 导入 lstm.ts 中的类型（仅用于 extends）
import type {
  CrossComparisonItem as LstmCrossComparisonItem,
  LstmAIReport as LstmLstmAIReport,
  MagicNineTurnItem as LstmMagicNineTurnItem,
  LstmAIDatesResponse as LstmLstmAIDatesResponse,
  StrongSignal as LstmStrongSignal,
  StrongSignalListResponse as LstmStrongSignalListResponse,
  TrainingConfigRequest as LstmTrainingConfigRequest,
  TrainingRequest as LstmTrainingRequest,
  TrainingResponse as LstmTrainingResponse,
  TrainingStatus as LstmTrainingStatus,
  PredictionRequest as LstmPredictionRequest,
  PredictionResponse as LstmPredictionResponse,
  ModelVersion as LstmModelVersion,
  ModelListResponse as LstmModelListResponse,
  EvaluationRequest as LstmEvaluationRequest,
  EvaluationResponse as LstmEvaluationResponse,
  BatchRunResponse as LstmBatchRunResponse,
  LstmKnnAIReport as LstmLstmKnnAIReport,
  ApiResponse as LstmApiResponse,
} from './lstm';

// 重新导出所有类型
export type {
  LstmApiResponse as ApiResponse,
  LstmTrainingConfigRequest as TrainingConfigRequest,
  LstmTrainingRequest as TrainingRequest,
  LstmTrainingResponse as TrainingResponse,
  LstmTrainingStatus as TrainingStatus,
  LstmPredictionRequest as PredictionRequest,
  LstmPredictionResponse as PredictionResponse,
  LstmModelVersion as ModelVersion,
  LstmModelListResponse as ModelListResponse,
  LstmEvaluationRequest as EvaluationRequest,
  LstmEvaluationResponse as EvaluationResponse,
  LstmBatchRunResponse as BatchRunResponse,
  LstmStrongSignal as StrongSignal,
  LstmStrongSignalListResponse as StrongSignalListResponse,
  LstmLstmAIReport as LstmAIReport,
  LstmLstmKnnAIReport as LstmKnnAIReport,
  LstmLstmAIDatesResponse as LstmAIDatesResponse,
};

/**
 * 交叉比对结果（lstm_knn_all 表）
 */
export interface CrossComparisonItem {
  id: number;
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

/**
 * 神奇九转结果
 */
export interface MagicNineTurnItem {
  id: number;
  stock_code: string;
  stock_name: string;
  prediction_time: string | null;
  nine_turn_signal: number | null;
  signal_type: 'buy' | 'sell' | 'hold';
  signal_strength: number;
  current_price: number | null;
  created_at: string | null;
}

/**
 * API 响应类型
 */
export interface PredictionsResponse {
  success: boolean;
  data: LstmStrongSignal[];
  total: number;
  batch_time?: string;
}

export interface CrossComparisonResponse {
  success: boolean;
  data: CrossComparisonItem[];
  results?: CrossComparisonItem[];
  total: number;
  comparison_time?: string | null;
}

export interface MagicNineTurnResponse {
  success: boolean;
  data?: MagicNineTurnItem[];
  results?: MagicNineTurnItem[];
  total?: number;
  filter_time?: string | null;
  message?: string;
}

export interface LstmAIAnalysisResponse {
  success: boolean;
  data: LstmLstmAIReport;
  message?: string;
  error?: string | null;
}
