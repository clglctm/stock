/**
 * 指数数据服务
 * 专门用于处理指数数据更新和查询
 */

import type { ApiResponse } from '../types/api.types';

// API基础URL
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

export interface MarketDataUpdateRequest {
  start_date: string;
  end_date: string;
}

export interface MarketDataUpdateResponse {
  success: boolean;
  total_records: number;
  updated_indices: string[];
  errors: string[];
  message: string;
}

export interface MarketDataSummary {
  [indexName: string]: {
    code: string;
    total_records: number;
    latest_date: string | null;
  };
}

// 指数数据服务类
class MarketDataService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 更新指数数据
   */
  async updateMarketData(request: MarketDataUpdateRequest): Promise<MarketDataUpdateResponse> {
    try {
      console.log('开始更新指数数据:', request);

      const response = await fetch(`${this.baseURL}/api/v1/market-data/update?start_date=${request.start_date}&end_date=${request.end_date}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: ApiResponse<MarketDataUpdateResponse> = await response.json();
      
      if (result.success && result.data) {
        console.log('指数数据更新成功:', result.data);
        return result.data;
      } else if (result.success) {
        // 如果后端直接返回MarketDataUpdateResponse结构（没有包装在data中）
        const directResult = result as any;
        if (directResult.total_records !== undefined) {
          console.log('指数数据更新成功（直接结构）:', directResult);
          return {
            success: directResult.success,
            total_records: directResult.total_records,
            updated_indices: directResult.updated_indices || [],
            errors: directResult.errors || [],
            message: directResult.error || '更新完成'
          };
        }
      }
      
      throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '更新失败');

    } catch (error) {
      console.error('更新指数数据失败:', error);
      return {
        success: false,
        total_records: 0,
        updated_indices: [],
        errors: [error instanceof Error ? error.message : '更新失败'],
        message: error instanceof Error ? error.message : '更新失败'
      };
    }
  }

  /**
   * 获取指数数据摘要
   */
  async getMarketDataSummary(): Promise<MarketDataSummary> {
    try {
      console.log('获取指数数据摘要');

      const response = await fetch(`${this.baseURL}/api/v1/market-data/summary`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: ApiResponse<MarketDataSummary> = await response.json();
      
      if (result.success && result.data) {
        console.log('获取指数数据摘要成功:', result.data);
        return result.data;
      } else {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取摘要失败');
      }

    } catch (error) {
      console.error('获取指数数据摘要失败:', error);
      return {};
    }
  }

  /**
   * 获取可用的指数列表
   */
  async getAvailableIndices(): Promise<Array<{id: string, code: string, name: string}>> {
    try {
      console.log('获取可用指数列表');

      const response = await fetch(`${this.baseURL}/api/v1/market-data/indices`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result = await response.json();
      
      if (result.indices) {
        console.log('获取指数列表成功:', result.indices);
        return result.indices;
      } else {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取指数列表失败');
      }

    } catch (error) {
      console.error('获取指数列表失败:', error);
      return [];
    }
  }

  /**
   * 获取指数市场数据
   */
  async getMarketData(
    indexType: string,
    startDate?: string,
    endDate?: string,
    limit: number = 1000
  ): Promise<Array<{
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
    turnover: number;
  }>> {
    try {
      console.log('获取指数市场数据:', { indexType, startDate, endDate, limit });

      const params = new URLSearchParams({
        index_type: indexType,
        limit: limit.toString()
      });

      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);

      const response = await fetch(`${this.baseURL}/api/v1/market-data/query?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: ApiResponse<{ market_data: any[] }> = await response.json();
      
      if (result.success && result.data) {
        console.log('获取指数市场数据成功:', result.data.market_data.length);
        return result.data.market_data;
      } else {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取市场数据失败');
      }

    } catch (error) {
      console.error('获取指数市场数据失败:', error);
      return [];
    }
  }

  /**
   * 获取指数技术指标
   */
  async getMarketIndicators(
    indexType: string,
    indicators: string[] = ['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'],
    limit: number = 1000
  ): Promise<any> {
    try {
      console.log('获取指数技术指标:', { indexType, indicators, limit });

      const params = new URLSearchParams({
        index_type: indexType,
        indicators: indicators.join(','),
        limit: limit.toString()
      });

      const response = await fetch(`${this.baseURL}/api/v1/market-data/indicators?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: ApiResponse<{ indicators: any }> = await response.json();
      
      if (result.success && result.data) {
        console.log('获取指数技术指标成功:', Object.keys(result.data.indicators));
        return result.data.indicators;
      } else {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取技术指标失败');
      }

    } catch (error) {
      console.error('获取指数技术指标失败:', error);
      return {};
    }
  }

  /**
   * 获取指数完整分析数据
   */
  async getMarketAnalysis(
    indexType: string,
    indicators: string[] = ['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'],
    limit: number = 1000
  ): Promise<any> {
    try {
      console.log('获取指数完整分析数据:', { indexType, indicators, limit });

      const params = new URLSearchParams({
        indicators: indicators.join(','),
        limit: limit.toString()
      });

      const response = await fetch(`${this.baseURL}/api/v1/market-data/analysis/${indexType}?${params}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: ApiResponse<any> = await response.json();
      
      if (result.success && result.data) {
        console.log('获取指数完整分析数据成功:', result.data);
        return result.data;
      } else {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取分析数据失败');
      }

    } catch (error) {
      console.error('获取指数完整分析数据失败:', error);
      return {};
    }
  }
}

// 导出服务实例
export const marketDataService = new MarketDataService();
export default MarketDataService;
