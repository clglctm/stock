/**
 * 排序数据服务
 * =============
 *
 * 专门负责三个排序表（magic_sort、roc、roe）的数据获取和刷新，
 * 与服务批量更新配合使用。
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import type { ApiResponse } from '../types/api.types';

const API_BASE_URL = 'http://localhost:8000';

// 排序结果项
export interface SortingResultItem {
  stock_code: string;
  stock_name: string;
  score: number;
  rank: number;
  last_updated: string;
  indicators?: {
    roc?: number;
    roe?: number;
    magic_score?: number;
  };
}

// 排序结果响应
export interface SortingResultsResponse {
  items: SortingResultItem[];
  total_count: number;
  page: number;
  page_size: number;
  last_refresh_time: string;
}

// 排序类型
export type SortingType = 'magic_sort' | 'roc' | 'roe';

class SortingDataService {
  private baseURL: string;
  private cache: Map<string, { data: SortingResultsResponse; timestamp: number }> = new Map();
  private readonly CACHE_DURATION = 5 * 60 * 1000; // 5分钟缓存

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 获取排序结果数据
   */
  async getSortingResults(
    sortType: SortingType,
    page: number = 1,
    pageSize: number = 100,
    search?: string,
    forceRefresh: boolean = false
  ): Promise<ApiResponse<SortingResultsResponse>> {
    try {
      const cacheKey = `${sortType}_${page}_${pageSize}_${search || 'all'}`;
      
      // 检查缓存
      if (!forceRefresh && this.cache.has(cacheKey)) {
        const cached = this.cache.get(cacheKey)!;
        if (Date.now() - cached.timestamp < this.CACHE_DURATION) {
          return {
            success: true,
            data: cached.data,
            message: '从缓存获取数据'
          };
        }
      }

      // 构建API URL
      const params = new URLSearchParams({
        page: page.toString(),
        page_size: pageSize.toString(),
        sort_type: sortType,
        ...(search && { search })
      });

      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/sorting/results?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '获取排序数据失败');
      }

      // 更新缓存
      this.cache.set(cacheKey, {
        data: result.data,
        timestamp: Date.now()
      });

      return {
        success: true,
        data: result.data,
        message: '获取排序数据成功'
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取排序数据失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 并行获取所有三个排序表的数据
   */
  async getAllSortingResults(
    page: number = 1,
    pageSize: number = 100,
    search?: string,
    forceRefresh: boolean = false
  ): Promise<{
    magic_sort: SortingResultsResponse;
    roc: SortingResultsResponse;
    roe: SortingResultsResponse;
  }> {
    const [magicSortData, rocData, roeData] = await Promise.all([
      this.getSortingResults('magic_sort', page, pageSize, search, forceRefresh),
      this.getSortingResults('roc', page, pageSize, search, forceRefresh),
      this.getSortingResults('roe', page, pageSize, search, forceRefresh)
    ]);

    return {
      magic_sort: magicSortData.data || { items: [], total_count: 0, page, page_size: pageSize, last_refresh_time: new Date().toISOString() },
      roc: rocData.data || { items: [], total_count: 0, page, page_size: pageSize, last_refresh_time: new Date().toISOString() },
      roe: roeData.data || { items: [], total_count: 0, page, page_size: pageSize, last_refresh_time: new Date().toISOString() }
    };
  }

  /**
   * 刷新排序数据（强制刷新所有排序表）
   */
  async refreshSortingData(): Promise<ApiResponse<void>> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/sorting/refresh`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '刷新排序数据失败');
      }

      // 清除所有缓存
      this.clearCache();

      return {
        success: true,
        message: '排序数据刷新成功'
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : '刷新排序数据失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 清除缓存
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * 获取排序表信息
   */
  getSortingTableInfo(): Array<{
    type: SortingType;
    title: string;
    description: string;
    icon: string;
  }> {
    return [
      {
        type: 'magic_sort',
        title: '神奇排序',
        description: '综合得分排名 (ROC排名 + ROE排名)',
        icon: '✨'
      },
      {
        type: 'roc',
        title: 'ROC排序',
        description: '有形资本回报率排名',
        icon: '📈'
      },
      {
        type: 'roe',
        title: 'ROE排序',
        description: '企业收益率排名',
        icon: '💰'
      }
    ];
  }

  /**
   * 验证排序数据完整性
   */
  validateSortingData(data: {
    magic_sort: SortingResultsResponse;
    roc: SortingResultsResponse;
    roe: SortingResultsResponse;
  }): {
    isValid: boolean;
    issues: string[];
    summary: string;
  } {
    const issues: string[] = [];
    
    // 检查数据是否为空
    if (data.magic_sort.items.length === 0) {
      issues.push('神奇排序数据为空');
    }
    if (data.roc.items.length === 0) {
      issues.push('ROC排序数据为空');
    }
    if (data.roe.items.length === 0) {
      issues.push('ROE排序数据为空');
    }

    // 检查数据一致性和时间新鲜度
    const now = new Date();
    const dataTime = new Date(data.magic_sort.last_refresh_time);
    const timeDiff = (now.getTime() - dataTime.getTime()) / (1000 * 60 * 60); // 小时差

    if (timeDiff > 24) {
      issues.push('数据更新时间超过24小时，建议刷新');
    }

    const isValid = issues.length === 0;
    const summary = isValid ? 
      `数据验证通过：神奇排序${data.magic_sort.items.length}条，ROC${data.roc.items.length}条，ROE${data.roe.items.length}条` :
      `发现${issues.length}个问题：${issues.join('，')}`;

    return { isValid, issues, summary };
  }
}

export const sortingDataService = new SortingDataService();
export default sortingDataService;
