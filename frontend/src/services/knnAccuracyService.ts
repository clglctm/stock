/**
 * KNN预测准确率服务
 * ==================
 *
 * 与后端API交互，获取KNN预测准确率数据
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2026-02-18
 */

import { httpClient } from './api';

export interface KNNAccuracy {
  direction_accuracy: number;
  price_accuracy: number;
  avg_confidence: number;
  total_predictions: number;
  correct_predictions: number;
  last_updated: string;
  best_stock?: {
    code: string;
    accuracy: number;
  };
  worst_stock?: {
    code: string;
    accuracy: number;
  };
  target_met: boolean;
}

export interface AccuracyTrendData {
  date: string;
  accuracy: number;
}

export interface ParameterSuggestion {
  type: string;
  description: string;
  current_value: string;
  suggested_value: string;
  priority: '高' | '中' | '低';
  expected_improvement: number;
  parameter_name?: string;
  suggested_value_num?: number | string;
}

export interface RecalculateResult {
  updated_count: number;
  status: string;
  error?: string;
}

class KNNAccuracyService {
  /**
   * 获取当前准确率
   */
  static async getCurrentAccuracy(): Promise<KNNAccuracy> {
    try {
      const response = await httpClient.get('/knn-accuracy/current');
      return response.data;
    } catch (error) {
      console.error('获取当前准确率失败:', error);
      throw error;
    }
  }

  /**
   * 获取准确率趋势
   */
  static async getAccuracyTrend(
    timeRange: '7d' | '30d' | '90d',
    metric: 'direction' | 'price'
  ): Promise<AccuracyTrendData[]> {
    try {
      const response = await httpClient.get('/knn-accuracy/trend', {
        params: { time_range: timeRange, metric: metric }
      });
      return response.data;
    } catch (error) {
      console.error('获取准确率趋势失败:', error);
      throw error;
    }
  }

  /**
   * 获取参数建议
   */
  static async getParameterSuggestions(): Promise<ParameterSuggestion[]> {
    try {
      const response = await httpClient.get('/knn-accuracy/suggestions');
      return response.data;
    } catch (error) {
      console.error('获取参数建议失败:', error);
      throw error;
    }
  }

  /**
   * 重新计算准确率
   */
  static async recalculateAccuracy(): Promise<RecalculateResult> {
    try {
      const response = await httpClient.post('/knn-accuracy/recalculate');
      return response.data;
    } catch (error) {
      console.error('重新计算准确率失败:', error);
      throw error;
    }
  }

  /**
   * 应用参数建议
   */
  static async applyParameterSuggestion(suggestion: ParameterSuggestion): Promise<{ success: boolean }> {
    try {
      const response = await httpClient.post('/knn-accuracy/apply-suggestion', suggestion);
      return response.data;
    } catch (error) {
      console.error('应用参数建议失败:', error);
      throw error;
    }
  }
}

export default KNNAccuracyService;
