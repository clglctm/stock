/**
 * KNN增强预测服务 - 智能股票价格预测核心服务
 * ================================================
 * 
 * 核心功能：
 * 1. 提供增强KNN预测的API调用功能
 * 2. 支持多种预测模式和参数配置
 * 3. 提供预测结果和相似案例获取
 * 4. 支持预测准确度统计和反馈
 * 5. 集成DTW距离和特征选择优化
 * 
 * 技术特性：
 * - 多预测模式：支持分类和回归预测
 * - 参数配置：可调节预测天数和模型参数
 * - DTW支持：支持动态时间规整距离计算
 * - 特征选择：智能特征选择优化
 * - 结果分析：详细的预测结果和置信度
 * 
 * 预测功能：
 * - 价格预测：预测未来股票价格走势
 * - 相似案例：获取历史相似情况
 * - 置信度评估：预测结果的可靠性评估
 * - 准确度统计：历史预测准确度统计
 * - 用户反馈：支持用户反馈优化模型
 * 
 * 作者: KNN增强团队
 * 版本: v2.0
 * 创建时间: 2025-10-12
 * 最后更新: 2025-01-14
 */

import { httpClient } from './api';

export interface EnhancedPredictionRequest {
  stock_code: string;
  stock_name?: string;
  prediction_days?: number;
  prediction_type?: 'classification' | 'regression';
  use_dtw?: boolean;
  use_feature_selection?: boolean;
  n_features?: number;
}

export interface EnhancedPredictionResponse {
  prediction_id: string;
  stock_code: string;
  stock_name: string;
  prediction_days: number;
  prediction_type: string;
  model_type: string;
  k_value: number;
  
  // 分类结果
  predicted_direction?: string;
  direction_probability?: number;
  direction_probabilities?: Record<string, number>;
  
  // 回归结果
  predicted_price: number;
  predicted_change_percent: number;
  current_price: number;
  confidence_score: number;
  
  // 特征信息
  feature_count: number;
  selected_features?: string[];
  
  // 其他
  // validation disabled: remove validation_date
  execution_time: number;
  created_at: string;
}

export interface MultiplePredictionRequest {
  stock_code: string;
  stock_name?: string;
  prediction_days: number[];
  prediction_type?: 'classification' | 'regression';
  use_dtw?: boolean;
  use_feature_selection?: boolean;
  n_features?: number;
}

export interface MultiplePredictionResponse {
  stock_code: string;
  stock_name: string;
  current_price: number;
  predictions: EnhancedPredictionResponse[];
}

export interface EnsemblePredictionRequest {
  stock_code: string;
  stock_name?: string;
  prediction_days?: number;
  use_feature_selection?: boolean;
  n_features?: number;
  use_dtw?: boolean;
  ensemble_config?: {
    weights?: {
      knn_regressor: number;
      random_forest: number;
      xgboost: number;
    };
    auto_optimize_weights?: boolean;
  };
}

export interface EnsemblePredictionResponse {
  prediction_id: string;
  stock_code: string;
  stock_name: string;
  prediction_days: number;
  prediction_type: string;
  model_type: string;
  k_value: number;
  
  // 方向预测
  predicted_direction: string;
  direction_probability: number;
  direction_probabilities: Record<string, number>;
  
  // 价格预测
  predicted_price: number;
  predicted_change_percent: number;
  current_price: number;
  
  // 集成信息
  individual_predictions: Record<string, number>;
  model_contributions: Record<string, number>;
  ensemble_weights: Record<string, number>;
  
  // 质量评估
  consistency_score: number;
  uncertainty_score: number;
  confidence_score: number;
  prediction_interval: [number, number];
  
  // 其他
  feature_count: number;
  selected_features: string[];
  // validation disabled: remove validation_date
  execution_time: number;
  created_at: string;
}

class KNNEnhancedService {
  private baseURL = '/api/v1/knn-enhanced';

  /**
   * 创建增强预测（单天数）
   */
  async createEnhancedPrediction(request: EnhancedPredictionRequest): Promise<EnhancedPredictionResponse> {
    try {
      const response = await httpClient.post(`${this.baseURL}/predict/enhanced`, request);
      return response.data;
    } catch (error) {
      console.error('创建增强预测失败:', error);
      throw error;
    }
  }

  /**
   * 创建多天数预测（兼容原始KNN接口）
   */
  async createMultipleDaysPrediction(request: MultiplePredictionRequest): Promise<MultiplePredictionResponse> {
    try {
      const response = await httpClient.post(`${this.baseURL}/predict/multiple`, request);
      return response.data;
    } catch (error) {
      console.error('创建多天数预测失败:', error);
      throw error;
    }
  }

  /**
   * 批量预测
   */
  async createBatchPrediction(
    stock_codes: string[],
    prediction_days: number[] = [1, 2, 3]
  ): Promise<MultiplePredictionResponse[]> {
    try {
      const response = await httpClient.post(`${this.baseURL}/predict/batch`, {
        stock_codes,
        prediction_days
      });
      return response.data.results || [];
    } catch (error) {
      console.error('批量预测失败:', error);
      throw error;
    }
  }

  /**
   * 获取预测详情
   */
  async getPredictionDetail(prediction_id: string): Promise<EnhancedPredictionResponse> {
    try {
      const response = await httpClient.get(`${this.baseURL}/prediction/${prediction_id}`);
      return response.data;
    } catch (error) {
      console.error('获取预测详情失败:', error);
      throw error;
    }
  }

  /**
   * 提交反馈
   */
  async submitFeedback(request: {
    prediction_id: string;
    user_rating?: number;
    is_helpful?: boolean;
    feedback_text?: string;
  }): Promise<any> {
    try {
      const response = await httpClient.post(`${this.baseURL}/feedback`, request);
      return response.data;
    } catch (error) {
      console.error('提交反馈失败:', error);
      throw error;
    }
  }

  /**
   * 获取预测历史
   */
  async getPredictionHistory(
    stock_code?: string,
    limit: number = 50
  ): Promise<any> {
    try {
      const params: any = { limit };
      if (stock_code) {
        params.stock_code = stock_code;
      }
      
      const response = await httpClient.get(`${this.baseURL}/history`, { params });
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
    stock_code?: string,
    days: number = 30
  ): Promise<any> {
    try {
      const params: any = { days };
      if (stock_code) {
        params.stock_code = stock_code;
      }
      
      const response = await httpClient.get(`${this.baseURL}/statistics`, { params });
      return response.data;
    } catch (error) {
      console.error('获取统计数据失败:', error);
      throw error;
    }
  }

  /**
   * 集成预测（v3.0）
   */
  async createEnsemblePrediction(
    request: EnsemblePredictionRequest
  ): Promise<EnsemblePredictionResponse> {
    try {
      const response = await httpClient.post(`${this.baseURL}/predict/ensemble`, request);
      return response.data;
    } catch (error) {
      console.error('集成预测失败:', error);
      throw error;
    }
  }

  /**
   * 健康检查
   */
  async healthCheck(): Promise<any> {
    try {
      const response = await httpClient.get(`${this.baseURL}/health`);
      return response.data;
    } catch (error) {
      console.error('健康检查失败:', error);
      throw error;
    }
  }
}

export const knnEnhancedService = new KNNEnhancedService();
export default knnEnhancedService;

