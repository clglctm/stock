/**
 * 统一数据服务
 * =============
 * 
 * 功能特性：
 * - 统一数据获取接口
 * - 技术指标计算管理
 * - 数据缓存策略
 * - 支持多种数据源
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { klineService, KlineDataItem } from './klineService';
import { technicalIndicatorService, IntegratedMACDData } from './technicalIndicatorService';
import { MovingAverage } from '../components/charts/CandlestickChart';

// 统一图表数据接口
export interface UnifiedChartData {
  klineData: KlineDataItem[];
  indicators: {
    macd?: IntegratedMACDData;
    movingAverages?: MovingAverage[];
    rsi?: {
      values: number[];
      period: number;
    };
    kdj?: {
      k: number[];
      d: number[];
      j: number[];
    };
    bollinger?: {
      upper: number[];
      middle: number[];
      lower: number[];
    };
  };
  metadata: {
    stockCode: string;
    stockName: string;
    period: string;
    dataSource: string;
    lastUpdated: number;
    totalCount: number;
  };
}

// 数据请求参数
export interface UnifiedDataRequest {
  stockCode: string;
  stockName?: string;
  period: string;
  indicators: string[];
  forceRefresh?: boolean;
  limit?: number;
}

// 数据缓存项
interface CacheItem {
  data: UnifiedChartData;
  timestamp: number;
  ttl: number; // 生存时间（毫秒）
}

class UnifiedDataService {
  private cache = new Map<string, CacheItem>();
  private readonly DEFAULT_TTL = 5 * 60 * 1000; // 5分钟缓存
  private readonly MAX_CACHE_SIZE = 50; // 最大缓存项数

  /**
   * 获取统一图表数据
   */
  async getUnifiedData(request: UnifiedDataRequest): Promise<UnifiedChartData> {
    const cacheKey = this.generateCacheKey(request);
    
    // 检查缓存
    if (!request.forceRefresh) {
      const cachedData = this.getFromCache(cacheKey);
      if (cachedData) {
        
        return cachedData;
      }
    }

    

    try {
      // 获取K线数据 - 优化数据量限制
      const klineResponse = await klineService.getKlineDataByCode(
        request.stockCode,
        request.period,
        request.limit || 10000, // 增加默认数据量
        request.forceRefresh || false
      );

      if (!klineResponse.success || !klineResponse.data?.data) {
        throw new Error(`无法获取股票 ${request.stockCode} 的K线数据`);
      }

      const klineData = klineResponse.data.data;
      console.log('UnifiedDataService: K线数据获取成功', {
        stockCode: request.stockCode,
        dataCount: klineData.length,
        dataSource: 'database',
        period: request.period
      });

      // 数据完整性验证
      if (klineData.length < 30) {
        console.warn(`股票 ${request.stockCode} 数据量不足: ${klineData.length} 条`);
      }

      // 检查数据质量
      const validDataCount = klineData.filter(item => 
        item.trade_date && 
        item.open_price && 
        item.close_price && 
        item.high_price && 
        item.low_price && 
        item.volume
      ).length;

      if (validDataCount < klineData.length * 0.9) {
        console.warn(`股票 ${request.stockCode} 数据质量较低: ${validDataCount}/${klineData.length} 有效`);
      }

      // 计算技术指标
      const indicators = await this.calculateIndicators(klineData, request.indicators);

      // 构建统一数据
      const unifiedData: UnifiedChartData = {
        klineData,
        indicators,
        metadata: {
          stockCode: request.stockCode,
          stockName: request.stockName || '',
          period: request.period,
          dataSource: 'unified',
          lastUpdated: Date.now(),
          totalCount: klineData.length
        }
      };

      // 缓存数据
      this.setCache(cacheKey, unifiedData);

      console.log('UnifiedDataService: 统一数据获取完成', {
        stockCode: request.stockCode,
        indicatorsCount: Object.keys(indicators).length,
        dataCount: klineData.length,
        dataSource: 'database',
        cacheHit: false
      });

      return unifiedData;

    } catch (error) {
      
      throw error;
    }
  }

  /**
   * 计算技术指标
   */
  private async calculateIndicators(
    klineData: KlineDataItem[],
    requestedIndicators: string[]
  ): Promise<UnifiedChartData['indicators']> {
    const indicators: UnifiedChartData['indicators'] = {};
    const dataLength = klineData.length;
    
    // 提取收盘价数据
    const closePrices = klineData.map(item => Number(item.close_price));
    
    // 计算移动平均线
    if (requestedIndicators.includes('MA') || requestedIndicators.includes('movingAverages')) {
      indicators.movingAverages = this.calculateMovingAverages(closePrices);
    }

    // 计算MACD
    if (requestedIndicators.includes('MACD')) {
      indicators.macd = technicalIndicatorService.calculateIntegratedMACD(closePrices);
    }

    // 计算RSI
    if (requestedIndicators.includes('RSI')) {
      const rsiResult = technicalIndicatorService.calculateRSI(closePrices);
      indicators.rsi = this.standardizeIndicatorData(rsiResult, dataLength, 'RSI');
    }

    // 计算KDJ
    if (requestedIndicators.includes('KDJ')) {
      
      const kdjResult = technicalIndicatorService.calculateKDJ(
        klineData.map(item => ({
          date: item.trade_date,
          open: Number(item.open_price),
          close: Number(item.close_price),
          high: Number(item.high_price),
          low: Number(item.low_price),
          volume: Number(item.volume),
          turnover: Number(item.turnover || item.volume * item.close_price),
          period: 'daily'
        }))
      );
      console.log('UnifiedDataService: KDJ计算完成', {
        kLength: kdjResult.k.length,
        dLength: kdjResult.d.length,
        jLength: kdjResult.j.length,
        kSample: kdjResult.k.slice(-5),
        dSample: kdjResult.d.slice(-5),
        jSample: kdjResult.j.slice(-5)
      });
      indicators.kdj = {
        k: kdjResult.k,
        d: kdjResult.d,
        j: kdjResult.j
      };
      console.log('UnifiedDataService: KDJ数据已赋值到indicators.kdj', {
        hasKdj: !!indicators.kdj,
        kLength: indicators.kdj?.k?.length,
        dLength: indicators.kdj?.d?.length,
        jLength: indicators.kdj?.j?.length
      });
    }

    // 计算布林带
    if (requestedIndicators.includes('BOLL')) {
      const bollResult = technicalIndicatorService.calculateBollingerBands(closePrices);
      indicators.bollinger = {
        upper: bollResult.upper,
        middle: bollResult.middle,
        lower: bollResult.lower
      };
    }

    return indicators;
  }

  /**
   * 计算移动平均线
   */
  private calculateMovingAverages(closePrices: number[]): MovingAverage[] {
    const periods = [5, 10, 20, 30];
    const movingAverages: MovingAverage[] = [];

    periods.forEach(period => {
      const maData: (number | null)[] = [];
      
      for (let i = 0; i < closePrices.length; i++) {
        if (i < period - 1) {
          maData.push(null);
        } else {
          const sum = closePrices.slice(i - period + 1, i + 1).reduce((acc, price) => acc + price, 0);
          maData.push(Number((sum / period).toFixed(2)));
        }
      }

      movingAverages.push({
        period,
        values: maData,
        color: this.getMAColor(period),
        enabled: true
      });
    });

    return movingAverages;
  }

  /**
   * 标准化技术指标数据
   */
  private standardizeIndicatorData(
    indicatorResult: any, 
    dataLength: number, 
    indicatorName: string
  ): any {
    const standardizedValues: (number | null)[] = new Array(dataLength).fill(null);
    
    // 根据指标类型进行标准化处理
    switch (indicatorName) {
      case 'RSI':
        if (indicatorResult.values && indicatorResult.values.length > 0) {
          // RSI数据已经是标准化的，直接使用
          indicatorResult.values.forEach((value: number | null, index: number) => {
            if (index < dataLength) {
              standardizedValues[index] = value;
            }
          });
        }
        break;
      case 'MACD':
        // MACD标准化处理逻辑（后续实现）
        break;
      case 'KDJ':
        // KDJ标准化处理逻辑（后续实现）
        break;
      case 'BOLL':
        // 布林带标准化处理逻辑（后续实现）
        break;
      default:
        // 默认处理
        if (indicatorResult.values && indicatorResult.values.length > 0) {
          indicatorResult.values.forEach((value: number, index: number) => {
            if (index < dataLength) {
              standardizedValues[index] = value;
            }
          });
        }
    }
    
    return {
      values: standardizedValues,
      period: indicatorResult.period || 14,
      startIndex: indicatorResult.startIndex || 0,
      endIndex: dataLength - 1,
      metadata: {
        calculationMethod: indicatorName,
        dataQuality: this.calculateDataQuality(standardizedValues),
        lastUpdated: new Date().toISOString(),
        isValid: true,
        standardized: true
      }
    };
  }

  /**
   * 计算数据质量分数
   */
  private calculateDataQuality(values: (number | null)[]): number {
    const validValues = values.filter(v => v !== null && v !== undefined && !isNaN(v));
    return validValues.length / values.length;
  }

  /**
   * 获取移动平均线颜色
   */
  private getMAColor(period: number): string {
    const colors: Record<number, string> = {
      5: '#FF6B6B',
      10: '#4ECDC4',
      20: '#45B7D1',
      30: '#96CEB4'
    };
    return colors[period] || '#FFFFFF';
  }

  /**
   * 生成缓存键
   */
  private generateCacheKey(request: UnifiedDataRequest): string {
    const indicatorsKey = request.indicators.sort().join(',');
    return `${request.stockCode}:${request.period}:${indicatorsKey}:${request.limit || 6000}`;
  }

  /**
   * 从缓存获取数据
   */
  private getFromCache(key: string): UnifiedChartData | null {
    const item = this.cache.get(key);
    
    if (!item) {
      return null;
    }

    // 检查是否过期
    if (Date.now() - item.timestamp > item.ttl) {
      this.cache.delete(key);
      return null;
    }

    return item.data;
  }

  /**
   * 设置缓存
   */
  private setCache(key: string, data: UnifiedChartData): void {
    // 检查缓存大小
    if (this.cache.size >= this.MAX_CACHE_SIZE) {
      // 删除最旧的缓存项
      const oldestKey = this.cache.keys().next().value;
      if (oldestKey) {
        this.cache.delete(oldestKey);
      }
    }

    this.cache.set(key, {
      data,
      timestamp: Date.now(),
      ttl: this.DEFAULT_TTL
    });
  }

  /**
   * 清除指定股票的缓存
   */
  clearStockCache(stockCode: string): void {
    const keysToDelete: string[] = [];
    
    for (const key of this.cache.keys()) {
      if (key.startsWith(`${stockCode}:`)) {
        keysToDelete.push(key);
      }
    }

    keysToDelete.forEach(key => this.cache.delete(key));
    
    console.log('UnifiedDataService: 清除股票缓存', {
      stockCode,
      clearedCount: keysToDelete.length
    });
  }

  /**
   * 清除所有缓存
   */
  clearAllCache(): void {
    this.cache.clear();
    
  }

  /**
   * 获取缓存统计信息
   */
  getCacheStats(): {
    size: number;
    maxSize: number;
    keys: string[];
  } {
    return {
      size: this.cache.size,
      maxSize: this.MAX_CACHE_SIZE,
      keys: Array.from(this.cache.keys())
    };
  }

  /**
   * 预加载数据
   */
  async preloadData(requests: UnifiedDataRequest[]): Promise<void> {
    

    const promises = requests.map(request => 
      this.getUnifiedData(request).catch(error => {
        console.warn('UnifiedDataService: 预加载失败', { 
          stockCode: request.stockCode, 
          error: error.message 
        });
      })
    );

    await Promise.allSettled(promises);
    
  }

  /**
   * 批量获取数据
   */
  async getBatchData(requests: UnifiedDataRequest[]): Promise<Map<string, UnifiedChartData>> {
    const results = new Map<string, UnifiedChartData>();
    
    

    const promises = requests.map(async (request) => {
      try {
        const data = await this.getUnifiedData(request);
        const key = `${request.stockCode}:${request.period}`;
        results.set(key, data);
      } catch (error) {
        console.error('UnifiedDataService: 批量获取失败', {
          stockCode: request.stockCode,
          error: error instanceof Error ? error.message : String(error)
        });
      }
    });

    await Promise.allSettled(promises);
    
    console.log('UnifiedDataService: 批量获取完成', {
      requested: requests.length,
      successful: results.size
    });

    return results;
  }
}

// 创建服务实例
export const unifiedDataService = new UnifiedDataService();

// 默认导出
export default unifiedDataService;
