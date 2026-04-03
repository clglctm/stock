// 简单的内存缓存实现
import type { ApiResponse } from '../types/api.types';

class SimpleCache {
  private cache = new Map<string, any>();
  private maxSize: number;
  private maxItems: number;

  constructor(options: { maxSize: number; maxItems: number }) {
    this.maxSize = options.maxSize;
    this.maxItems = options.maxItems;
  }

  get(key: string): any {
    return this.cache.get(key);
  }

  set(key: string, value: any): void {
    if (this.cache.size >= this.maxItems) {
      const firstKey = this.cache.keys().next().value;
      this.cache.delete(firstKey);
    }
    this.cache.set(key, value);
  }

  clear(): void {
    this.cache.clear();
  }

  delete(key: string): void {
    this.cache.delete(key);
  }

  keys(): IterableIterator<string> {
    return this.cache.keys();
  }
}

// API基础URL
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 排序类型定义
export type SortType = 'magicSort' | 'roc' | 'roe';

// 排序结果数据类型定义
export interface SortResult {
  id: number;
  sequence_number: number;
  stock_code: string;
  stock_name: string;
  value?: number;
  roc_value?: number;
  roe_value?: number;
  roc_rank?: number;
  roe_rank?: number;
  magic_score?: number;
  created_at?: string;
  updated_at?: string;
}

export interface SortStatistics {
  total: number;
  page: number;
  limit: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface SortResultsResponse {
  data: SortResult[];
  statistics: SortStatistics;
  sort_type: string;
}

export interface SortStatisticsResponse {
  magicSort: {
    total: number;
    last_updated: string | null;
  };
  roc: {
    total: number;
    last_updated: string | null;
  };
  roe: {
    total: number;
    last_updated: string | null;
  };
}

// 排序结果服务类
class SortResultsService {
  private baseURL: string;
  private cacheManager: SimpleCache;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
    
    // 初始化缓存管理器
    this.cacheManager = new SimpleCache({
      maxSize: 10 * 1024 * 1024,      // 10MB最大缓存
      maxItems: 500                     // 最多500个缓存项
    });
  }

  // 获取排序结果
  async getSortResults(
    sortType: 'magicSort' | 'roc' | 'roe',
    page: number = 1,
    limit: number = 50,
    search?: string,
    forceRefresh: boolean = false,
  ): Promise<SortResultsResponse> {
    const cacheKey = `sort_results_${sortType}_${page}_${limit}_${search || ''}`;
    
    // 检查缓存（除非强制刷新）
    if (!forceRefresh) {
      const cached = this.cacheManager.get(cacheKey);
      if (cached) {
        return cached;
      }
    }

    try {
      const params = new URLSearchParams({
        page: page.toString(),
        limit: limit.toString(),
        sort_type: sortType,
      });

      if (search) {
        params.append('search', search);
      }

      const response = await fetch(`${this.baseURL}/api/v1/stocks/financial-data/sort-results?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        let errorMessage = `HTTP error! status: ${response.status}`;
        
        // 处理不同的错误格式
        if (errorData.detail) {
          if (typeof errorData.detail === 'string') {
            errorMessage = errorData.detail;
          } else if (errorData.detail.message) {
            errorMessage = errorData.detail.message;
          } else if (errorData.detail.error) {
            errorMessage = errorData.detail.error;
          }
        } else if (errorData.message) {
          errorMessage = errorData.message;
        } else if (errorData.error) {
          errorMessage = errorData.error;
        }
        
        throw new Error(errorMessage);
      }

      const result: ApiResponse<SortResultsResponse> = await response.json();
      
      if (!result.success) {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取排序结果失败');
      }

      // 缓存结果
      this.cacheManager.set(cacheKey, result.data);

      return result.data;
    } catch (error) {
      console.error('获取排序结果失败:', error);
      throw error;
    }
  }

  // 获取排序统计信息
  async getSortStatistics(): Promise<SortStatisticsResponse> {
    const cacheKey = 'sort_statistics';
    
    // 检查缓存
    const cached = this.cacheManager.get(cacheKey);
    if (cached) {
      return cached;
    }

    try {
      const response = await fetch(`${this.baseURL}/api/v1/stocks/financial-data/sort-statistics`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        let errorMessage = `HTTP error! status: ${response.status}`;
        
        // 处理不同的错误格式
        if (errorData.detail) {
          if (typeof errorData.detail === 'string') {
            errorMessage = errorData.detail;
          } else if (errorData.detail.message) {
            errorMessage = errorData.detail.message;
          } else if (errorData.detail.error) {
            errorMessage = errorData.detail.error;
          }
        } else if (errorData.message) {
          errorMessage = errorData.message;
        } else if (errorData.error) {
          errorMessage = errorData.error;
        }
        
        throw new Error(errorMessage);
      }

      const result: ApiResponse<SortStatisticsResponse> = await response.json();
      
      if (!result.success) {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取排序统计信息失败');
      }

      // 缓存结果
      this.cacheManager.set(cacheKey, result.data);

      return result.data;
    } catch (error) {
      console.error('获取排序统计信息失败:', error);
      throw error;
    }
  }

  // 搜索股票
  async searchStocks(
    query: string,
    sortType: 'magicSort' | 'roc' | 'roe' = 'magicSort',
  ): Promise<SortResult[]> {
    try {
      const result = await this.getSortResults(sortType, 1, 50, query);
      return result.data;
    } catch (error) {
      console.error('搜索股票失败:', error);
      throw error;
    }
  }

  // 刷新缓存
  clearCache(): void {
    this.cacheManager.clear();
  }

  // 刷新特定缓存
  clearCacheForType(sortType: 'magicSort' | 'roc' | 'roe'): void {
    const keysToDelete: string[] = [];
    for (const key of this.cacheManager.keys()) {
      if (key.includes(sortType)) {
        keysToDelete.push(key);
      }
    }
    keysToDelete.forEach(key => this.cacheManager.delete(key));
  }

  // 格式化排序结果
  formatSortResults(results: SortResult[]): SortResult[] {
    return results.map((item, index) => ({
      ...item,
      // 确保序号正确
      sequence_number: item.sequence_number || index + 1,
    }));
  }

  // 获取排序结果摘要
  getSortSummary(results: SortResult[], sortType: 'magicSort' | 'roc' | 'roe'): {
    total: number;
    average: number;
    topStock: SortResult | null;
    bottomStock: SortResult | null;
  } {
    if (results.length === 0) {
      return {
        total: 0,
        average: 0,
        topStock: null,
        bottomStock: null,
      };
    }

    const values = results.map(item => {
      switch (sortType) {
        case 'magicSort':
          return item.magic_score || 0;
        case 'roc':
          return item.roc_value || 0;
        case 'roe':
          return item.roe_value || 0;
        default:
          return 0;
      }
    });

    const average = values.reduce((sum, val) => sum + val, 0) / values.length;
    const topStock = results[0] || null;
    const bottomStock = results[results.length - 1] || null;

    return {
      total: results.length,
      average: Number(average.toFixed(2)),
      topStock,
      bottomStock,
    };
  }

}

// 创建单例实例
export const sortResultsService = new SortResultsService();
export default sortResultsService;
