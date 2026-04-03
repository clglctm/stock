/**
 * KNN 新系统前端服务
 * ===================
 *
 * 提供 KNN v3.0 新系统相关的 API 调用方法
 *
 * 作者：股票分析大师团队
 * 版本：v1.0
 * 创建时间：2026-04-03
 */

import type {
  KNNPredictionRequest,
  KNNPredictionResult,
  KNNTrainingRequest,
  KNNTrainingResult,
  KNNModelInfo,
  KNNModelListResponse,
  KNNModelDeleteResponse,
  KNNDataSummaryResponse,
} from '../types/knnNew';
import type { ApiResponse } from '../types/api.types';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1/knn-new';

/**
 * KNN 新系统服务类
 */
class KNNNewService {
  private cache = new Map<string, { data: any; timestamp: number }>();
  private readonly CACHE_DURATION = 5 * 60 * 1000; // 5 分钟缓存

  /**
   * 获取缓存键
   */
  private getCacheKey(action: string, stockCode: string): string {
    return `${action}_${stockCode}`;
  }

  /**
   * 检查缓存是否有效
   */
  private isCacheValid(timestamp: number): boolean {
    return Date.now() - timestamp < this.CACHE_DURATION;
  }

  /**
   * 获取缓存数据
   */
  private getCachedData(action: string, stockCode: string): any | null {
    const cacheKey = this.getCacheKey(action, stockCode);
    const cached = this.cache.get(cacheKey);

    if (cached && this.isCacheValid(cached.timestamp)) {
      console.log(`📦 [KNN-New Cache] 命中缓存：${cacheKey}`);
      return cached.data;
    }

    if (cached) {
      console.log(`⏰ [KNN-New Cache] 缓存过期：${cacheKey}`);
      this.cache.delete(cacheKey);
    }

    return null;
  }

  /**
   * 设置缓存数据
   */
  private setCachedData(
    action: string,
    stockCode: string,
    data: any
  ): void {
    const cacheKey = this.getCacheKey(action, stockCode);
    this.cache.set(cacheKey, {
      data: JSON.parse(JSON.stringify(data)), // 深拷贝
      timestamp: Date.now(),
    });
    console.log(`💾 [KNN-New Cache] 缓存数据：${cacheKey}`);
  }

  /**
   * 清除缓存
   */
  public clearCache(stockCode?: string): void {
    if (stockCode) {
      const prefix = `prediction_${stockCode}`;
      for (const key of this.cache.keys()) {
        if (key.startsWith(prefix)) {
          this.cache.delete(key);
        }
      }
      console.log(`🗑️ [KNN-New Cache] 清除缓存：${stockCode}`);
    } else {
      this.cache.clear();
      console.log('🗑️ [KNN-New Cache] 清除所有缓存');
    }
  }

  /**
   * 单股预测
   *
   * @param request 预测请求
   * @param useCache 是否使用缓存（默认 true）
   * @returns 预测结果
   */
  async getPrediction(
    request: KNNPredictionRequest,
    useCache: boolean = true
  ): Promise<ApiResponse<KNNPredictionResult>> {
    try {
      const cacheKey = `prediction_${request.stock_code}_${request.prediction_days || 3}_${request.model_type || 'auto'}`;

      // 检查缓存
      if (useCache) {
        const cachedData = this.getCachedData('prediction', request.stock_code);
        if (cachedData) {
          return {
            success: true,
            data: cachedData,
          };
        }
      }

      console.log('📡 [KNN-New] 调用预测 API:', request);
      const response = await fetch(`${API_BASE_URL}/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data: KNNPredictionResult = await response.json();
      console.log('✅ [KNN-New] 预测成功:', data);

      // 缓存结果
      if (useCache && data.success) {
        this.setCachedData('prediction', request.stock_code, data);
      }

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [KNN-New] 预测失败:', error);
      return {
        success: false,
        error: {
          code: 'PREDICTION_ERROR',
          message: error instanceof Error ? error.message : '预测失败',
        },
      };
    }
  }

  /**
   * 开始训练
   *
   * @param request 训练请求
   * @returns 训练结果
   */
  async startTraining(
    request: KNNTrainingRequest
  ): Promise<ApiResponse<KNNTrainingResult>> {
    try {
      console.log('📡 [KNN-New] 调用训练 API:', request);
      const response = await fetch(`${API_BASE_URL}/train`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data: KNNTrainingResult = await response.json();
      console.log('✅ [KNN-New] 训练成功:', data);

      // 清除相关缓存
      this.clearCache(request.stock_code);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [KNN-New] 训练失败:', error);
      return {
        success: false,
        error: {
          code: 'TRAINING_ERROR',
          message: error instanceof Error ? error.message : '训练失败',
        },
      };
    }
  }

  /**
   * 获取模型列表
   *
   * @param stockCode 股票代码
   * @param period 周期（daily/weekly/monthly）
   * @returns 模型列表
   */
  async getModels(
    stockCode: string,
    period: string = 'daily'
  ): Promise<ApiResponse<KNNModelListResponse>> {
    try {
      console.log('📡 [KNN-New] 获取模型列表:', stockCode, period);
      const response = await fetch(
        `${API_BASE_URL}/models/${stockCode}/${period}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data: KNNModelListResponse = await response.json();
      console.log('✅ [KNN-New] 获取模型列表成功:', data);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [KNN-New] 获取模型列表失败:', error);
      return {
        success: false,
        error: {
          code: 'FETCH_MODELS_ERROR',
          message: error instanceof Error ? error.message : '获取模型列表失败',
        },
      };
    }
  }

  /**
   * 删除模型
   *
   * @param stockCode 股票代码
   * @param version 模型版本
   * @returns 删除结果
   */
  async deleteModel(
    stockCode: string,
    version: string
  ): Promise<ApiResponse<KNNModelDeleteResponse>> {
    try {
      console.log('📡 [KNN-New] 删除模型:', stockCode, version);
      const response = await fetch(
        `${API_BASE_URL}/models/${stockCode}/${version}`,
        {
          method: 'DELETE',
        }
      );

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data: KNNModelDeleteResponse = await response.json();
      console.log('✅ [KNN-New] 删除模型成功:', data);

      // 清除相关缓存
      this.clearCache(stockCode);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [KNN-New] 删除模型失败:', error);
      return {
        success: false,
        error: {
          code: 'DELETE_MODEL_ERROR',
          message: error instanceof Error ? error.message : '删除模型失败',
        },
      };
    }
  }

  /**
   * 获取数据摘要
   *
   * @param stockCode 股票代码
   * @param period 周期
   * @returns 数据摘要
   */
  async getDataSummary(
    stockCode: string,
    period: string = 'daily'
  ): Promise<ApiResponse<KNNDataSummaryResponse>> {
    try {
      const cacheKey = `summary_${stockCode}_${period}`;

      // 检查缓存
      const cachedData = this.getCachedData('summary', cacheKey);
      if (cachedData) {
        return {
          success: true,
          data: cachedData,
        };
      }

      console.log('📡 [KNN-New] 获取数据摘要:', stockCode, period);
      const response = await fetch(
        `${API_BASE_URL}/data-summary/${stockCode}?period=${period}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data: KNNDataSummaryResponse = await response.json();
      console.log('✅ [KNN-New] 获取数据摘要成功:', data);

      // 缓存结果
      this.setCachedData('summary', cacheKey, data);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [KNN-New] 获取数据摘要失败:', error);
      return {
        success: false,
        error: {
          code: 'FETCH_SUMMARY_ERROR',
          message: error instanceof Error ? error.message : '获取数据摘要失败',
        },
      };
    }
  }
}

// 导出服务单例
const knnNewService = new KNNNewService();
export default knnNewService;
