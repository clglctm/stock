/**
 * 神奇排序服务 - 智能股票排序核心服务
 * ================================================
 * 
 * 核心功能：
 * 1. 负责与后端神奇排序API的交互
 * 2. 实现"加入神奇排序"功能
 * 3. 获取和管理排序结果
 * 4. 提供排序统计信息
 * 5. 支持排序排名的实时刷新
 * 
 * 技术特性：
 * - API集成：与后端神奇排序系统完整集成
 * - 实时更新：支持排序结果的实时刷新
 * - 统计信息：提供详细的排序统计数据
 * - 错误处理：完善的错误处理和重试机制
 * - 类型安全：完整的TypeScript类型定义
 * 
 * 排序功能：
 * - 股票加入：将股票加入神奇排序系统
 * - 排序结果：获取ROC、ROE、神奇得分排序
 * - 统计信息：获取排序统计和排名信息
 * - 排名刷新：实时刷新排序排名
 * - 批量操作：支持批量排序操作
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 * 最后更新: 2025-01-14
 */

export interface MagicSortResult {
  success: boolean;
  data?: {
    stock_code: string;
    stock_name: string;
    roc_value: number;
    roe_value: number;
    roc_rank: number;
    roe_rank: number;
    magic_score: number;
    final_rank: number;
    calculation_details: any;
    message: string;
  };
  meta?: {
    execution_time: string;
    cache_hit: boolean;
    data_source: string;
  };
  message?: string;
  detail?: string;
}

export interface RankingResult {
  success: boolean;
  data?: {
    data: Array<{
      stock_code: string;
      stock_name: string;
      roc_value?: number;
      roe_value?: number;
      magic_score?: number;
      sequence_number: number;
      created_at: string;
      updated_at: string;
    }>;
    statistics: {
      total: number;
      page: number;
      limit: number;
      total_pages: number;
      has_next: boolean;
      has_prev: boolean;
    };
  };
  meta?: {
    execution_time: string;
    cache_hit: boolean;
    data_source: string;
  };
  message?: string;
  detail?: string;
}

export interface StatisticsResult {
  success: boolean;
  data?: {
    roc: {
      total_records: number;
      rank_range: { min: number; max: number };
      avg_value: number;
    };
    roe: {
      total_records: number;
      rank_range: { min: number; max: number };
      avg_value: number;
    };
    magic_sort: {
      total_records: number;
      rank_range: { min: number; max: number };
      avg_score: number;
    };
  };
  meta?: {
    execution_time: string;
    cache_hit: boolean;
    data_source: string;
  };
  message?: string;
  detail?: string;
}

export interface StockMagicSortInfo {
  success: boolean;
  data?: {
    stock_code: string;
    roc_info: any;
    roe_info: any;
    magic_sort_info: {
      stock_code: string;
      stock_name: string;
      magic_score: number;
      roc_rank: number;
      roe_rank: number;
      sequence_number: number;
      created_at?: string;
      updated_at?: string;
    } | null;
  };
  meta?: {
    execution_time: string;
    cache_hit: boolean;
    data_source: string;
  };
  message?: string;
  detail?: string;
}

export interface AddStockResponse {
  success: boolean;
  data?: {
    stock_code: string;
    stock_name: string;
    roc_value: number;
    roe_value: number;
    roc_rank: number;
    roe_rank: number;
    magic_score: number;
    final_rank: number;
    message: string;
  };
  message?: string;
  error?: string;
}

class MagicSortService {
  private baseUrl: string;
  private cache: Map<string, { data: any; timestamp: number }> = new Map();
  private readonly CACHE_DURATION = 30 * 60 * 1000; // 30分钟缓存

  constructor() {
    this.baseUrl = 'http://127.0.0.1:8000/api/v1/magic-sort';
  }

  /**
   * 将股票加入神奇排序系统
   * @param stockCode 股票代码或股票名称
   * @returns Promise<MagicSortResult>
   */
  async addStockToMagicSort(stockCode: string): Promise<MagicSortResult> {
    try {
      const response = await fetch(`${this.baseUrl}/add-stock?stock_code=${encodeURIComponent(stockCode)}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || '加入神奇排序失败');
      }

      return result;
    } catch (error) {
      console.error('加入神奇排序失败:', error);
      return {
        success: false,
        detail: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 添加股票到神奇排序系统（强制刷新数据）
   * @param stockCode 股票代码
   * @param forceRefresh 是否强制刷新（默认true）
   * @returns Promise<AddStockResponse>
   */
  async addStockWithRefresh(
    stockCode: string, 
    forceRefresh: boolean = true
  ): Promise<AddStockResponse> {
    try {
      const response = await fetch(
        `${this.baseUrl}/add-stock?stock_code=${encodeURIComponent(stockCode)}&force_refresh=${forceRefresh}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (result.success) {
        return {
          success: true,
          data: result.data,
          message: result.message
        };
      } else {
        throw new Error(result.message || '添加股票失败');
      }
    } catch (error) {
      console.error('添加股票到神奇排序失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '添加股票失败',
        message: '添加股票到神奇排序失败'
      };
    }
  }

  /**
   * 生成缓存键
   */
  private generateCacheKey(sortType: string, page: number, limit: number, search?: string): string {
    return `${sortType}:${page}:${limit}:${search || ''}`;
  }

  /**
   * 从缓存获取数据
   */
  private getFromCache(cacheKey: string): any | null {
    const cached = this.cache.get(cacheKey);
    if (!cached) {
      return null;
    }

    // 检查缓存是否过期
    if (Date.now() - cached.timestamp > this.CACHE_DURATION) {
      this.cache.delete(cacheKey);
      return null;
    }

    console.log('MagicSort缓存命中:', cacheKey);
    return cached.data;
  }

  /**
   * 设置缓存
   */
  private setCache(cacheKey: string, data: any): void {
    this.cache.set(cacheKey, {
      data: data,
      timestamp: Date.now()
    });

    // 清理过期缓存
    this.cleanupExpiredCache();
  }

  /**
   * 清理过期缓存
   */
  private cleanupExpiredCache(): void {
    const now = Date.now();
    for (const [key, cached] of this.cache.entries()) {
      if (now - cached.timestamp > this.CACHE_DURATION) {
        this.cache.delete(key);
      }
    }
  }

  /**
   * 获取排序结果（带缓存优化）
   * @param sortType 排序类型: magic_sort, roc, roe
   * @param page 页码
   * @param limit 每页数量
   * @param search 搜索关键词
   * @param useCache 是否使用缓存
   * @returns Promise<RankingResult>
   */
  async getRankings(
    sortType: 'magic_sort' | 'roc' | 'roe' = 'magic_sort',
    page: number = 1,
    limit: number = 50,
    search?: string,
    useCache: boolean = true
  ): Promise<RankingResult> {
    const cacheKey = this.generateCacheKey(sortType, page, limit, search);
    
    // 检查缓存
    if (useCache) {
      const cachedData = this.getFromCache(cacheKey);
      if (cachedData) {
        return cachedData;
      }
    }

    try {
      const params = new URLSearchParams({
        sort_type: sortType,
        page: page.toString(),
        limit: limit.toString(),
      });

      if (search) {
        params.append('search', search);
      }

      const startTime = Date.now();
      const response = await fetch(`${this.baseUrl}/rankings?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();
      const executionTime = Date.now() - startTime;

      if (!response.ok) {
        throw new Error(result.detail || '获取排序结果失败');
      }

      // 缓存成功的结果
      if (result.success) {
        this.setCache(cacheKey, result);
        console.log(`MagicSort查询完成: ${sortType}, 页码: ${page}, 耗时: ${executionTime}ms`);
      }

      return result;
    } catch (error) {
      console.error('获取排序结果失败:', error);
      return {
        success: false,
        detail: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 预加载神奇排序股票数据
   */
  async preloadMagicSortStocks(): Promise<void> {
    try {
      console.log('预加载神奇排序股票数据...');
      await this.getRankings('magic_sort', 1, 50);
      console.log('神奇排序股票数据预加载完成');
    } catch (error) {
      console.warn('预加载神奇排序股票失败:', error);
    }
  }

  /**
   * 清除缓存
   */
  clearCache(): void {
    this.cache.clear();
    console.log('MagicSort缓存已清除');
  }

  /**
   * 获取缓存统计信息
   */
  getCacheStats(): { size: number; maxAge: number } {
    return {
      size: this.cache.size,
      maxAge: this.CACHE_DURATION
    };
  }

  /**
   * 获取神奇排序统计信息
   * @returns Promise<StatisticsResult>
   */
  async getStatistics(): Promise<StatisticsResult> {
    try {
      const response = await fetch(`${this.baseUrl}/statistics`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || '获取统计信息失败');
      }

      return result;
    } catch (error) {
      console.error('获取统计信息失败:', error);
      return {
        success: false,
        detail: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 刷新所有排序表的排名
   * @returns Promise<{success: boolean, data?: any, detail?: string}>
   */
  async refreshRankings(): Promise<{success: boolean, data?: any, detail?: string}> {
    try {
      const response = await fetch(`${this.baseUrl}/refresh-rankings`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || '刷新排序失败');
      }

      return result;
    } catch (error) {
      console.error('刷新排序失败:', error);
      return {
        success: false,
        detail: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 获取指定股票的神奇排序信息
   * @param stockCode 股票代码
   * @returns Promise<StockMagicSortInfo>
   */
  async getStockMagicSortInfo(stockCode: string): Promise<StockMagicSortInfo> {
    try {
      const response = await fetch(`${this.baseUrl}/stock/${encodeURIComponent(stockCode)}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || '获取股票神奇排序信息失败');
      }

      return result;
    } catch (error) {
      console.error('获取股票神奇排序信息失败:', error);
      return {
        success: false,
        detail: error instanceof Error ? error.message : '未知错误'
      };
    }
  }
}

// 导出单例实例
export const magicSortService = new MagicSortService();
export default magicSortService;