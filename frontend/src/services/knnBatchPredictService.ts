/**
 * KNN批量预测服务
 * ==================
 *
 * 提供KNN批量预测相关的API调用方法
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-13
 */

import { BatchPredictionResult } from '../types/knnPrediction';
import type { ApiResponse } from '../types/api.types';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1/knn-batch-predict';

/**
 * 启动任务状态接口
 */
export interface StartupTaskStatus {
  current_status: string;
  is_running: boolean;
  last_run_time: string | null;
  last_run_date: string | null;
  last_result: any | null;
}

/**
 * 执行响应接口
 */
interface ExecuteResponse {
  success: boolean;
  error?: string;
  message?: string;
  data: any;
}

/**
 * 验证结果接口
 */
export interface ValidationResult {
  success: boolean;
  total: number;
  validated: number;
  // validation disabled: remove validation_date
}

/**
 * KNN批量预测服务类
 */
class KNNBatchPredictService {
  private cache = new Map<
    string,
    { data: BatchPredictionResult[]; timestamp: number }
  >();
  private readonly CACHE_DURATION = 5 * 60 * 1000; // 5分钟缓存

  /**
   * 获取缓存键
   */
  private getCacheKey(dataType: string, dataCode: string): string {
    return `${dataType}_${dataCode}`;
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
  private getCachedData(
    dataType: string,
    dataCode: string
  ): BatchPredictionResult[] | null {
    const cacheKey = this.getCacheKey(dataType, dataCode);
    const cached = this.cache.get(cacheKey);

    if (cached && this.isCacheValid(cached.timestamp)) {
      console.log(`📦 [Cache] 命中缓存: ${cacheKey}`);
      return cached.data;
    }

    if (cached) {
      console.log(`⏰ [Cache] 缓存过期: ${cacheKey}`);
      this.cache.delete(cacheKey);
    }

    return null;
  }

  /**
   * 设置缓存数据
   */
  private setCachedData(
    dataType: string,
    dataCode: string,
    data: BatchPredictionResult[]
  ): void {
    const cacheKey = this.getCacheKey(dataType, dataCode);
    this.cache.set(cacheKey, {
      data: [...data], // 深拷贝避免引用问题
      timestamp: Date.now(),
    });
    console.log(`💾 [Cache] 缓存数据: ${cacheKey}, 数量: ${data.length}`);
  }

  /**
   * 清除缓存
   */
  public clearCache(): void {
    this.cache.clear();
    console.log('🗑️ [Cache] 清除所有缓存');
  }

  /**
   * 获取与指定数据类型相关的预测结果
   *
   * @param dataType 数据类型 ('index' 或 'stock')
   * @param dataCode 数据代码 (指数代码或股票代码)
   * @returns 相关预测结果列表
   */
  async getRelevantPredictions(
    dataType: string,
    dataCode: string
  ): Promise<ApiResponse<BatchPredictionResult[]>> {
    try {
      console.log(
        `🔍 [Service] 获取相关预测结果: dataType=${dataType}, dataCode=${dataCode}`
      );

      // 检查缓存
      const cachedData = this.getCachedData(dataType, dataCode);
      if (cachedData) {
        return {
          success: true,
          data: cachedData,
        };
      }

      const response = await fetch(
        `${API_BASE_URL}/relevant/${dataType}/${dataCode}`
      );

      console.log(
        '📡 [Service] 响应状态:',
        response.status,
        response.statusText
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data: BatchPredictionResult[] = await response.json();
      console.log(`✅ [Service] 获取到${data.length}条相关预测结果`);

      // 缓存数据
      this.setCachedData(dataType, dataCode, data);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error(`❌ [Service] 获取相关预测失败:`, error);
      return {
        success: false,
        data: [],
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 刷新指定类型的预测结果
   *
   * @param dataType 数据类型 ('index' 或 'stock')
   * @param dataCode 数据代码 (指数代码或股票代码)
   * @returns 刷新结果
   */
  async refreshPredictions(
    dataType: string,
    dataCode: string
  ): Promise<ApiResponse<any>> {
    try {
      console.log(
        `🔄 [Service] 刷新预测结果: dataType=${dataType}, dataCode=${dataCode}`
      );

      // 清除相关缓存
      const cacheKey = this.getCacheKey(dataType, dataCode);
      this.cache.delete(cacheKey);
      console.log(`🗑️ [Cache] 清除缓存: ${cacheKey}`);

      // 先执行批量预测，然后获取相关结果
      const executeResult = await this.executeBatchPrediction(true);

      if (!executeResult.success) {
        throw new Error((executeResult as any).error || '批量预测执行失败');
      }

      // 等待一段时间让预测完成
      await new Promise(resolve => setTimeout(resolve, 2000));

      // 获取刷新后的相关预测结果
      const relevantResult = await this.getRelevantPredictions(
        dataType,
        dataCode
      );

      return {
        success: true,
        data: {
          executeResult: executeResult.data,
          relevantPredictions: relevantResult.data,
        },
      };
    } catch (error: any) {
      console.error(`❌ [Service] 刷新预测失败:`, error);
      return {
        success: false,
        data: null,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 获取当日批量预测结果
   *
   * @returns 当日预测结果列表
   */
  async getTodayPredictions(): Promise<ApiResponse<BatchPredictionResult[]>> {
    try {
      console.log('🔍 [Service] 开始调用API:', `${API_BASE_URL}/today`);
      const response = await fetch(`${API_BASE_URL}/today`);

      console.log(
        '📡 [Service] 响应状态:',
        response.status,
        response.statusText
      );
      console.log(
        '📡 [Service] Content-Type:',
        response.headers.get('content-type')
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const text = await response.text();
      console.log('📄 [Service] 响应文本长度:', text.length);
      console.log('📄 [Service] 响应前100字符:', text.substring(0, 100));

      const data: BatchPredictionResult[] = JSON.parse(text);
      console.log('✅ [Service] JSON解析成功，数据数量:', data.length);

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [Service] 获取当日预测失败:', error);
      console.error('❌ [Service] 错误详情:', error.stack);
      return {
        success: false,
        data: [],
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 获取最近一次的批量预测结果（全部数据，用于导出）
   *
   * @returns 最近一次的预测结果列表（全部数据）
   */
  async getLatestPredictions(): Promise<ApiResponse<BatchPredictionResult[]>> {
    try {
      // 使用分页方式获取全部数据
      console.log('🔍 [Service] 开始调用API: 获取全部预测数据（分页方式）');

      let allData: BatchPredictionResult[] = [];
      let currentPage = 1;
      const pageSize = 100; // 使用后端允许的最大值

      while (true) {
        const response = await fetch(
          `${API_BASE_URL}/latest?page=${currentPage}&page_size=${pageSize}`
        );

        console.log(
          `📡 [Service] 第${currentPage}页响应状态:`,
          response.status,
          response.statusText
        );

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const pageData: BatchPredictionResult[] = await response.json();
        console.log(
          `✅ [Service] 第${currentPage}页JSON解析成功，数据数量: ${pageData.length}`
        );

        if (pageData.length === 0) {
          break; // 没有更多数据了
        }

        allData = allData.concat(pageData);

        // 如果返回的数据少于pageSize，说明已经是最后一页
        if (pageData.length < pageSize) {
          break;
        }

        currentPage++;
      }

      console.log(`✅ [Service] 全部数据获取完成，总计: ${allData.length}条`);

      return {
        success: true,
        data: allData,
      };
    } catch (error: any) {
      console.error('❌ [Service] 获取最新预测失败:', error);
      console.error('❌ [Service] 错误详情:', error.stack);
      return {
        success: false,
        data: [],
        error: error.message,
      };
    }
  }

  /**
   * 获取最近一次的批量预测结果（分页）
   *
   * @param page 页码，从1开始
   * @param pageSize 每页数据条数，默认50
   * @param recommendationFilter 建议筛选条件
   * @param highPotentialOnly 是否只显示高潜力股票
   * @returns 最近一次的预测结果列表
   */
  async getLatestPredictionsPaginated(
    page: number = 1,
    pageSize: number = 50,
    recommendationFilter?: string,
    highPotentialOnly?: boolean,
    useOptimization?: boolean
  ): Promise<ApiResponse<BatchPredictionResult[]>> {
    try {
      const filterParam = recommendationFilter
        ? `&recommendation_filter=${encodeURIComponent(recommendationFilter)}`
        : '';
      const highPotentialParam = highPotentialOnly
        ? `&high_potential_only=true`
        : '';
      const optimizationParam = useOptimization
        ? `&use_optimization=true`
        : '';
      console.log(
        '🔍 [Service] 开始调用API:',
        `${API_BASE_URL}/latest?page=${page}&page_size=${pageSize}${filterParam}${highPotentialParam}${optimizationParam}`
      );
      const response = await fetch(
        `${API_BASE_URL}/latest?page=${page}&page_size=${pageSize}${filterParam}${highPotentialParam}${optimizationParam}`
      );

      console.log(
        '📡 [Service] 响应状态:',
        response.status,
        response.statusText
      );
      console.log(
        '📡 [Service] Content-Type:',
        response.headers.get('content-type')
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const text = await response.text();
      console.log('📄 [Service] 响应文本长度:', text.length);
      console.log('📄 [Service] 响应前100字符:', text.substring(0, 100));

      const data: BatchPredictionResult[] = JSON.parse(text);
      console.log(
        `✅ [Service] JSON解析成功，数据数量: ${data.length}（第${page}页${recommendationFilter ? `，筛选: ${recommendationFilter}` : ''}）`
      );

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('❌ [Service] 获取最新预测失败:', error);
      console.error('❌ [Service] 错误详情:', error.stack);
      return {
        success: false,
        data: [],
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 获取最近一次批量预测结果的总数
   *
   * @param recommendationFilter 建议筛选条件
   * @param highPotentialOnly 是否只统计高潜力股票
   * @returns 预测结果总数
   */
  async getLatestPredictionsCount(
    recommendationFilter?: string,
    highPotentialOnly?: boolean,
    useOptimization?: boolean
  ): Promise<ApiResponse<number>> {
    try {
      const params = new URLSearchParams();
      if (recommendationFilter) {
        params.append('recommendation_filter', recommendationFilter);
      }
      if (highPotentialOnly) {
        params.append('high_potential_only', 'true');
      }
      const queryString = params.toString() ? `?${params.toString()}` : '';
      console.log(
        '🔍 [Service] 开始调用API:',
        `${API_BASE_URL}/latest/count${queryString}`
      );
      const response = await fetch(
        `${API_BASE_URL}/latest/count${queryString}`
      );

      console.log(
        '📡 [Service] 响应状态:',
        response.status,
        response.statusText
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      console.log(
        `✅ [Service] 获取总数成功: ${data.total}${recommendationFilter ? `（筛选: ${recommendationFilter}）` : ''}`
      );

      return {
        success: true,
        data: data.total,
      };
    } catch (error: any) {
      console.error('❌ [Service] 获取预测结果总数失败:', error);
      return {
        success: false,
        data: 0,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 获取指定日期的预测结果
   *
   * @param date 日期字符串（YYYY-MM-DD）
   * @returns 预测结果列表
   */
  async getPredictionsByDate(
    date: string
  ): Promise<ApiResponse<BatchPredictionResult[]>> {
    try {
      const response = await fetch(`${API_BASE_URL}/history/${date}`);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data: BatchPredictionResult[] = await response.json();

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error(`获取${date}的预测失败:`, error);
      return {
        success: false,
        data: [],
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 手动触发批量预测
   *
   * @param force 是否强制重新预测（默认true）
   * @returns 执行结果
   */
  async executeBatchPrediction(
    force: boolean = true
  ): Promise<ApiResponse<ExecuteResponse>> {
    try {
      const response = await fetch(`${API_BASE_URL}/execute?force=${force}`, {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data: ExecuteResponse = await response.json();

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('执行批量预测失败:', error);
      return {
        success: false,
        data: {
          success: false,
          error: error instanceof Error ? error.message : String(error),
          data: null,
        },
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 获取启动任务状态
   *
   * @returns 启动任务状态
   */
  async getStartupTaskStatus(): Promise<ApiResponse<StartupTaskStatus>> {
    try {
      const response = await fetch(`${API_BASE_URL}/status`);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data: StartupTaskStatus = await response.json();

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error('获取启动任务状态失败:', error);
      return {
        success: false,
        data: {
          current_status: 'unknown',
          is_running: false,
          last_run_time: null,
          last_run_date: null,
          last_result: null,
        },
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 验证指定日期的预测准确性
   *
   * @param date 日期字符串（YYYY-MM-DD）
   * @returns 验证结果
   */
  async validatePredictions(
    date: string
  ): Promise<ApiResponse<ValidationResult>> {
    try {
      const response = await fetch(`${API_BASE_URL}/validate/${date}`, {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data: ValidationResult = await response.json();

      return {
        success: true,
        data: data,
      };
    } catch (error: any) {
      console.error(`验证${date}的预测失败:`, error);
      return {
        success: false,
        data: {
          success: false,
          total: 0,
          validated: 0,
          // validation_date removed
        },
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 获取批量预测进度
   *
   * @returns 进度信息
   */
  async getPredictionProgress(): Promise<any> {
    try {
      const response = await fetch(`${API_BASE_URL}/progress`, {
        method: 'GET',
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data;
    } catch (error: any) {
      console.error('获取预测进度失败:', error);
      throw error;
    }
  }
}

// 导出服务单例实例
const knnBatchPredictService = new KNNBatchPredictService();
export default knnBatchPredictService;
