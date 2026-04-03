/**
 * KNN回测服务
 * ============
 * 提供 KNN 回测功能和参数优化建议
 */

import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

export interface BacktestRequest {
  stock_code: string;
  prediction_days: number;
  k_range_start: number;
  k_range_end: number;
  distance_metric: 'euclidean' | 'mahalanobis' | 'pearson' | 'adaptive' | 'dtw';
  use_advanced_features: boolean;
}

export interface BacktestResult {
  k_value: number;
  distance_metric: string;
  direction_accuracy: number;
  price_accuracy: number;
  avg_error: number;
  test_samples: number;
  optimal_params?: {
    k: number;
    distance_metric: string;
    use_advanced_features: boolean;
  };
  results_by_k: Array<{
    k: number;
    accuracy: number;
  }>;
  results_by_metric: Array<{
    metric: string;
    accuracy: number;
  }>;
}

export interface BacktestResponse {
  success: boolean;
  message: string;
  data: {
    results: BacktestResult[];
    optimal_params: BacktestResult['optimal_params'];
  };
}

class KNNBacktestService {
  /**
   * 运行 KNN 回测
   */
  static async runBacktest(params: BacktestRequest): Promise<BacktestResponse> {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/knn-backtest/run`,
        params
      );
      return response.data;
    } catch (error) {
      console.error('KNN回测失败:', error);
      return {
        success: false,
        message: error instanceof Error ? error.message : '回测失败',
        data: {
          results: [],
          optimal_params: {
            k: 0,
            distance_metric: '',
            use_advanced_features: false,
          },
        },
      };
    }
  }

  /**
   * 获取回测进度
   */
  static async getBacktestProgress(): Promise<any> {
    try {
      const response = await axios.get(`${API_BASE_URL}/knn-backtest/progress`);
      return response.data;
    } catch (error) {
      console.error('获取回测进度失败:', error);
      return {
        success: false,
        message: error instanceof Error ? error.message : '获取进度失败',
        data: { current: 0, total: 0, progress: 0 },
      };
    }
  }

  /**
   * 获取回测结果
   */
  static async getBacktestResults(): Promise<any> {
    try {
      const response = await axios.get(`${API_BASE_URL}/knn-backtest/results`);
      return response.data;
    } catch (error) {
      console.error('获取回测结果失败:', error);
      return {
        success: false,
        message: error instanceof Error ? error.message : '获取结果失败',
        data: { results: [] },
      };
    }
  }
}

export default KNNBacktestService;
