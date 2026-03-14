/**
 * KNN预测服务
 * ============
 * 
 * 提供KNN股票价格预测相关的API调用功能：
 * - 创建预测
 * - 查询预测详情
 * - 提交反馈
 * - 查询历史
 * - 获取统计
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { apiClient } from '../core/apiClient';
import { MultiplePredictionResult } from '../types/knnPrediction';

// 类型定义
export interface PredictionRequest {
  stock_code: string;
  stock_name: string;
  prediction_days: number | number[];
  k_value?: number;
}

export interface SimilarCase {
  rank: number;
  date: string;
  change_percent: number;
  similarity_score: number;
  distance: number;
}

export interface PredictionResult {
  prediction_id: string;
  stock_code: string;
  stock_name: string;
  prediction_days: number;
  k_value: number;
  predicted_price: number;
  predicted_change_percent: number;
  confidence_score: number;
  price_range_low: number;
  price_range_high: number;
  current_price: number;
  similar_cases: SimilarCase[];
  feature_importance: Record<string, number>;
  // validation disabled: remove validation_date
  is_validated: boolean;
  actual_price?: number;
  actual_change_percent?: number;
  prediction_error?: number;
  created_at: string;
}

export interface FeedbackRequest {
  prediction_id: string;
  user_rating?: number;
  is_helpful?: boolean;
  feedback_text?: string;
}

export interface PredictionHistoryItem {
  prediction_id: string;
  stock_code: string;
  stock_name: string;
  prediction_days: number;
  predicted_price: number;
  predicted_change_percent: number;
  confidence_score: number;
  is_validated: boolean;
  actual_price?: number;
  actual_change_percent?: number;
  prediction_error?: number;
  // validation disabled: remove validation_date
  created_at: string;
}

export interface PredictionHistoryResponse {
  total: number;
  predictions: PredictionHistoryItem[];
}

export interface AccuracyStatistics {
  stock_code?: string;
  total_predictions: number;
  validated_predictions: number;
  average_price_accuracy: number;
  average_trend_accuracy: number;
  average_error_percent: number;
  accuracy_by_days: Record<string, {
    count: number;
    average_error: number;
    average_price_accuracy: number;
    average_trend_accuracy: number;
  }>;
  start_date: string;
  end_date: string;
  best_prediction?: PredictionHistoryItem;
  worst_prediction?: PredictionHistoryItem;
}

class KNNPredictionService {
  private baseURL = '/api/v1/knn-prediction';

  /**
   * 创建股票价格预测
   */
  async createPrediction(request: PredictionRequest): Promise<PredictionResult> {
    try {
      const response = await apiClient.post<PredictionResult>(
        `${this.baseURL}/predict`,
        request
      );
      return response.data;
    } catch (error) {
      console.error('创建预测失败:', error);
      throw error;
    }
  }

  /**
   * 创建多天数预测
   * 一次请求预测多个时间维度
   */
  async createMultipleDaysPrediction(request: {
    stock_code: string;
    stock_name: string;
    prediction_days: number[];
    k_value?: number;
  }): Promise<MultiplePredictionResult> {
    try {
      const response = await apiClient.post<MultiplePredictionResult>(
        `${this.baseURL}/predict`,
        {
          stock_code: request.stock_code,
          stock_name: request.stock_name,
          prediction_days: request.prediction_days,
          k_value: request.k_value
        }
      );
      return response.data;
    } catch (error) {
      console.error('创建多天数预测失败:', error);
      throw error;
    }
  }

  /**
   * 获取预测详情
   */
  async getPrediction(predictionId: string): Promise<PredictionResult> {
    try {
      const response = await apiClient.get<PredictionResult>(
        `${this.baseURL}/prediction/${predictionId}`
      );
      return response.data;
    } catch (error) {
      console.error('获取预测详情失败:', error);
      throw error;
    }
  }

  /**
   * 提交预测反馈
   */
  async submitFeedback(request: FeedbackRequest): Promise<void> {
    try {
      await apiClient.post(
        `${this.baseURL}/feedback`,
        request
      );
    } catch (error) {
      console.error('提交反馈失败:', error);
      throw error;
    }
  }

  /**
   * 获取预测历史
   */
  async getHistory(
    stockCode?: string,
    limit: number = 50
  ): Promise<PredictionHistoryResponse> {
    try {
      const params: any = { limit };
      if (stockCode) {
        params.stock_code = stockCode;
      }

      const response = await apiClient.get<PredictionHistoryResponse>(
        `${this.baseURL}/history`,
        { params }
      );
      return response.data;
    } catch (error) {
      console.error('获取预测历史失败:', error);
      throw error;
    }
  }

  /**
   * 获取准确率统计
   */
  async getStatistics(
    stockCode?: string,
    days: number = 30
  ): Promise<AccuracyStatistics> {
    try {
      const params: any = { days };
      if (stockCode) {
        params.stock_code = stockCode;
      }

      const response = await apiClient.get<AccuracyStatistics>(
        `${this.baseURL}/statistics`,
        { params }
      );
      return response.data;
    } catch (error) {
      console.error('获取统计数据失败:', error);
      throw error;
    }
  }

  /**
   * 手动触发验证任务
   */
  async triggerValidation(): Promise<{ executed_count: number }> {
    try {
      const response = await apiClient.post<{ executed_count: number }>(
        `${this.baseURL}/validate`,
        {}
      );
      return response.data;
    } catch (error) {
      console.error('触发验证任务失败:', error);
      throw error;
    }
  }
}

export const knnPredictionService = new KNNPredictionService();

