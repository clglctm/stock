/**
 * 市场趋势分析服务
 * 专门用于处理指数趋势分析数据获取和处理
 */

import type { ApiResponse } from '../types/api.types';

// API基础URL
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 指数类型映射
export const INDEX_TYPE_MAP = {
  'shanghai': { code: '1A0001', name: '上证指数' },
  'shenzhen': { code: '399001', name: '深证成指' },
  'csi300': { code: '1B0300', name: '沪深300' },
  'gem': { code: '399006', name: '创业板指' }
};

// 数据类型定义
export interface MarketDataItem {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  turnover: number;
}

export interface MACDData {
  dif: number[];
  dea: number[];
  macdHist: number[];
}

export interface RSIData {
  values: number[];
  period: number;
}

export interface KDJData {
  k: number[];
  d: number[];
  j: number[];
}

export interface BOLLData {
  upper: number[];
  middle: number[];
  lower: number[];
}

export interface MAData {
  ma5: number[];
  ma10: number[];
  ma20: number[];
  ma30: number[];
}

export interface MarketIndicators {
  macd?: MACDData;
  rsi?: RSIData;
  kdj?: KDJData;
  boll?: BOLLData;
  ma?: MAData;
}

export interface IndexInfo {
  id: string;
  code: string;
  name: string;
}

export interface MarketSummary {
  total_records: number;
  current_price: number;
  price_change: number;
  price_change_percent: number;
}

export interface MarketAnalysisData {
  index_info: IndexInfo;
  market_data: MarketDataItem[];
  indicators: MarketIndicators;
  summary: MarketSummary;
}

// 市场趋势服务类
class MarketTrendService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 获取指数市场数据
   */
  async getMarketData(
    indexType: string,
    startDate?: string,
    endDate?: string,
    limit: number = 1000
  ): Promise<MarketDataItem[]> {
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

      const result: ApiResponse<{ market_data: MarketDataItem[] }> = await response.json();
      
      if (result.success && result.data) {
        console.log('获取指数市场数据成功:', result.data.market_data.length);
        return result.data.market_data;
      } else {
        throw new Error(result.message || '获取市场数据失败');
      }

    } catch (error) {
      console.error('获取指数市场数据失败:', error);
      throw error;
    }
  }

  /**
   * 获取指数技术指标
   */
  async getMarketIndicators(
    indexType: string,
    indicators: string[] = ['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'],
    limit: number = 1000
  ): Promise<MarketIndicators> {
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

      const result: ApiResponse<{ indicators: MarketIndicators }> = await response.json();
      
      if (result.success && result.data) {
        console.log('获取指数技术指标成功:', Object.keys(result.data.indicators));
        return result.data.indicators;
      } else {
        throw new Error(result.message || '获取技术指标失败');
      }

    } catch (error) {
      console.error('获取指数技术指标失败:', error);
      throw error;
    }
  }

  /**
   * 获取指数完整分析数据
   */
  async getMarketAnalysis(
    indexType: string,
    indicators: string[] = ['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'],
    limit: number = 1000
  ): Promise<MarketAnalysisData> {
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

      const result: ApiResponse<MarketAnalysisData> = await response.json();
      
      if (result.success && result.data) {
        console.log('获取指数完整分析数据成功:', result.data);
        return result.data;
      } else {
        throw new Error(result.message || '获取分析数据失败');
      }

    } catch (error) {
      console.error('获取指数完整分析数据失败:', error);
      throw error;
    }
  }

  /**
   * 获取指数信息
   */
  getIndexInfo(indexType: string): IndexInfo | null {
    const indexInfo = INDEX_TYPE_MAP[indexType as keyof typeof INDEX_TYPE_MAP];
    if (!indexInfo) {
      return null;
    }

    return {
      id: indexType,
      code: indexInfo.code,
      name: indexInfo.name
    };
  }

  /**
   * 验证指数类型
   */
  isValidIndexType(indexType: string): boolean {
    return indexType in INDEX_TYPE_MAP;
  }

  /**
   * 获取所有支持的指数类型
   */
  getSupportedIndexTypes(): string[] {
    return Object.keys(INDEX_TYPE_MAP);
  }

  /**
   * 转换数据格式为图表组件需要的格式
   */
  convertToChartData(marketData: MarketDataItem[]): any[] {
    return marketData.map(item => ({
      date: item.date,
      open: item.open,
      high: item.high,
      low: item.low,
      close: item.close,
      volume: item.volume,
      turnover: item.turnover
    }));
  }

  /**
   * 转换技术指标数据格式
   */
  convertIndicatorsToChartFormat(indicators: MarketIndicators): any {
    const result: any = {};

    if (indicators.macd) {
      result.macd = {
        dif: indicators.macd.dif,
        dea: indicators.macd.dea,
        macdHist: indicators.macd.macdHist
      };
    }

    if (indicators.rsi) {
      result.rsi = {
        values: indicators.rsi.values,
        period: indicators.rsi.period
      };
    }

    if (indicators.kdj) {
      result.kdj = {
        k: indicators.kdj.k,
        d: indicators.kdj.d,
        j: indicators.kdj.j
      };
    }

    if (indicators.boll) {
      result.bollinger = {
        upper: indicators.boll.upper,
        middle: indicators.boll.middle,
        lower: indicators.boll.lower
      };
    }

    if (indicators.ma) {
      result.movingAverages = [
        { 
          period: 5, 
          values: indicators.ma.ma5, 
          color: '#FF6B6B',
          enabled: true,
          opacity: 1.0,
          lineWidth: 3
        },
        { 
          period: 10, 
          values: indicators.ma.ma10, 
          color: '#4ECDC4',
          enabled: true,
          opacity: 0.9,
          lineWidth: 2.5
        },
        { 
          period: 20, 
          values: indicators.ma.ma20, 
          color: '#45B7D1',
          enabled: true,
          opacity: 0.8,
          lineWidth: 2
        },
        { 
          period: 30, 
          values: indicators.ma.ma30, 
          color: '#96CEB4',
          enabled: true,
          opacity: 0.7,
          lineWidth: 1.5,
          dashPattern: [5, 5]
        }
      ];
    }

    return result;
  }
}

// 导出服务实例
export const marketTrendService = new MarketTrendService();
export default MarketTrendService;
