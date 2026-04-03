/**
 * LSTM 新系统前端服务
 * ====================
 *
 * 提供 LSTM 专家系统 v2.0 相关的 API 调用方法
 *
 * 作者：股票分析大师团队
 * 版本：v1.0
 * 创建时间：2026-04-03
 */

import type {
  LSTMPredictionRequest,
  LSTMPredictionResult,
  LSTMTrainingRequest,
  LSTMTrainingResult,
  LSTMModelInfo,
  LSTMModelListResponse,
  LSTMModelDeleteResponse,
  LSTMEvaluationResponse,
  LSTMBacktestRequest,
  LSTMBacktestResult,
} from '../types/lstmNew';
import type { ApiResponse } from '../types/api.types';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1/lstm-new';

/**
 * LSTM 新系统服务类
 */
class LSTMNewService {
  private cache = new Map<string, { data: any; timestamp: number }>();
  private readonly CACHE_DURATION = 10 * 60 * 1000; // 10 分钟缓存（LSTM 预测较慢）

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
      console.log(`📦 [LSTM-New Cache] 命中缓存：${cacheKey}`);
      return cached.data;
    }

    if (cached) {
      console.log(`⏰ [LSTM-New Cache] 缓存过期：${cacheKey}`);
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
    console.log(`💾 [LSTM-New Cache] 缓存数据：${cacheKey}`);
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
      console.log(`🗑️ [LSTM-New Cache] 清除缓存：${stockCode}`);
    } else {
      this.cache.clear();
      console.log('🗑️ [LSTM-New Cache] 清除所有缓存');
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
    request: LSTMPredictionRequest,
    useCache: boolean = true
  ): Promise<ApiResponse<LSTMPredictionResult>> {
    try {
      const cacheKey = `prediction_${request.stock_code}_${request.horizons || '1,2,3'}`;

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

      console.log('📡 [LSTM-New] 调用预测 API:', request);
      const response = await fetch(`${API_BASE_URL}/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data: LSTMPredictionResult = await response.json();
      console.log('✅ [LSTM-New] 预测成功:', data);

      // 缓存结果
      if (useCache && data.success) {
        this.setCachedData('prediction', request.stock_code, data);
      }

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [LSTM-New] 预测失败:', error);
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
    request: LSTMTrainingRequest
  ): Promise<ApiResponse<LSTMTrainingResult>> {
    try {
      console.log('📡 [LSTM-New] 调用训练 API:', request);
      const response = await fetch(`${API_BASE_URL}/train`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data: LSTMTrainingResult = await response.json();
      console.log('✅ [LSTM-New] 训练成功:', data);

      // 清除相关缓存
      this.clearCache(request.stock_code);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [LSTM-New] 训练失败:', error);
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
  ): Promise<ApiResponse<LSTMModelListResponse>> {
    try {
      console.log('📡 [LSTM-New] 获取模型列表:', stockCode, period);
      const response = await fetch(
        `${API_BASE_URL}/models/${stockCode}/${period}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data: LSTMModelListResponse = await response.json();
      console.log('✅ [LSTM-New] 获取模型列表成功:', data);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [LSTM-New] 获取模型列表失败:', error);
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
  ): Promise<ApiResponse<LSTMModelDeleteResponse>> {
    try {
      console.log('📡 [LSTM-New] 删除模型:', stockCode, version);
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

      const data: LSTMModelDeleteResponse = await response.json();
      console.log('✅ [LSTM-New] 删除模型成功:', data);

      // 清除相关缓存
      this.clearCache(stockCode);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [LSTM-New] 删除模型失败:', error);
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
   * 获取模型评估结果
   *
   * @param stockCode 股票代码
   * @param version 模型版本
   * @returns 评估结果
   */
  async getEvaluation(
    stockCode: string,
    version: string
  ): Promise<ApiResponse<LSTMEvaluationResponse>> {
    try {
      const cacheKey = `evaluation_${stockCode}_${version}`;

      // 检查缓存
      const cachedData = this.getCachedData('evaluation', cacheKey);
      if (cachedData) {
        return {
          success: true,
          data: cachedData,
        };
      }

      console.log('📡 [LSTM-New] 获取评估结果:', stockCode, version);
      const response = await fetch(
        `${API_BASE_URL}/evaluation/${stockCode}/${version}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data: LSTMEvaluationResponse = await response.json();
      console.log('✅ [LSTM-New] 获取评估结果成功:', data);

      // 缓存结果
      this.setCachedData('evaluation', cacheKey, data);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [LSTM-New] 获取评估结果失败:', error);
      return {
        success: false,
        error: {
          code: 'FETCH_EVALUATION_ERROR',
          message: error instanceof Error ? error.message : '获取评估结果失败',
        },
      };
    }
  }

  /**
   * 运行回测
   *
   * @param request 回测请求
   * @returns 回测结果
   */
  async runBacktest(
    request: LSTMBacktestRequest
  ): Promise<ApiResponse<LSTMBacktestResult>> {
    try {
      console.log('📡 [LSTM-New] 运行回测:', request);
      const response = await fetch(`${API_BASE_URL}/backtest`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data: LSTMBacktestResult = await response.json();
      console.log('✅ [LSTM-New] 回测成功:', data);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [LSTM-New] 回测失败:', error);
      return {
        success: false,
        error: {
          code: 'BACKTEST_ERROR',
          message: error instanceof Error ? error.message : '回测失败',
        },
      };
    }
  }
}

// 导出服务单例
const lstmNewService = new LSTMNewService();
export default lstmNewService;
