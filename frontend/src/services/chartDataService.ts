/**
 * 图表数据服务
 * 负责处理技术分析相关的数据获取和缓存
 */

import { TechnicalAnalysisRequest, TechnicalAnalysisResponse, MultiPeriodDataRequest, MultiPeriodDataResponse, IndicatorCalculationRequest, IndicatorCalculationResponse } from '../types/technicalAnalysis';

const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 数据缓存接口
interface CacheItem<T> {
  data: T;
  timestamp: number;
  expiry: number;
}

class ChartDataService {
  private cache: Map<string, CacheItem<any>> = new Map();
  private readonly CACHE_DURATION = 5 * 60 * 1000; // 5分钟缓存

  /**
   * 生成缓存键
   */
  private generateCacheKey(endpoint: string, params: any): string {
    return `${endpoint}:${JSON.stringify(params)}`;
  }

  /**
   * 检查缓存是否有效
   */
  private isCacheValid(item: CacheItem<any>): boolean {
    return Date.now() < item.expiry;
  }

  /**
   * 获取缓存数据
   */
  private getCachedData<T>(key: string): T | null {
    const item = this.cache.get(key);
    if (item && this.isCacheValid(item)) {
      return item.data;
    }
    if (item) {
      this.cache.delete(key);
    }
    return null;
  }

  /**
   * 设置缓存数据
   */
  private setCachedData<T>(key: string, data: T): void {
    this.cache.set(key, {
      data,
      timestamp: Date.now(),
      expiry: Date.now() + this.CACHE_DURATION
    });
  }

  /**
   * 清除缓存
   */
  public clearCache(): void {
    this.cache.clear();
  }

  /**
   * 清除特定股票的缓存
   */
  public clearStockCache(stockCode: string): void {
    const keysToDelete: string[] = [];
    for (const key of this.cache.keys()) {
      if (key.includes(stockCode)) {
        keysToDelete.push(key);
      }
    }
    keysToDelete.forEach(key => this.cache.delete(key));
  }

  /**
   * 获取多周期K线数据
   */
  async getMultiPeriodData(request: MultiPeriodDataRequest, useCache: boolean = true): Promise<MultiPeriodDataResponse> {
    const cacheKey = this.generateCacheKey('multi-period-data', request);
    
    if (useCache) {
      const cachedData = this.getCachedData<MultiPeriodDataResponse>(cacheKey);
      if (cachedData) {
        console.log('从缓存获取多周期数据:', request.stock_code);
        return cachedData;
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/multi-period-data`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: MultiPeriodDataResponse = await response.json();
      
      // 缓存数据
      this.setCachedData(cacheKey, data);
      
      return data;
    } catch (error) {
      console.error('获取多周期数据失败:', error);
      throw new Error(`获取多周期数据失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 计算技术指标
   */
  async calculateIndicators(request: IndicatorCalculationRequest, useCache: boolean = true): Promise<IndicatorCalculationResponse> {
    const cacheKey = this.generateCacheKey('calculate-indicators', request);
    
    if (useCache && !request.force_recalculate) {
      const cachedData = this.getCachedData<IndicatorCalculationResponse>(cacheKey);
      if (cachedData) {
        console.log('从缓存获取技术指标:', request.stock_code);
        return cachedData;
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/calculate-indicators`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: IndicatorCalculationResponse = await response.json();
      
      // 缓存数据
      this.setCachedData(cacheKey, data);
      
      return data;
    } catch (error) {
      console.error('计算技术指标失败:', error);
      throw new Error(`计算技术指标失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 获取完整技术分析报告
   */
  async getTechnicalAnalysis(request: TechnicalAnalysisRequest, useCache: boolean = true): Promise<TechnicalAnalysisResponse> {
    const cacheKey = this.generateCacheKey('technical-analysis', request);
    
    if (useCache && !request.force_recalculate) {
      const cachedData = this.getCachedData<TechnicalAnalysisResponse>(cacheKey);
      if (cachedData) {
        console.log('从缓存获取技术分析报告:', request.stock_code);
        return cachedData;
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/technical-analysis`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: TechnicalAnalysisResponse = await response.json();
      
      // 缓存数据
      this.setCachedData(cacheKey, data);
      
      return data;
    } catch (error) {
      console.error('获取技术分析报告失败:', error);
      throw new Error(`获取技术分析报告失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 获取可用技术指标列表
   */
  async getAvailableIndicators(): Promise<any> {
    const cacheKey = this.generateCacheKey('available-indicators', {});
    
    const cachedData = this.getCachedData<any>(cacheKey);
    if (cachedData) {
      return cachedData;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/available-indicators`);

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      // 缓存数据（指标列表变化较少，缓存时间更长）
      this.setCachedData(cacheKey, data);
      
      return data;
    } catch (error) {
      console.error('获取可用指标列表失败:', error);
      throw new Error(`获取可用指标列表失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 获取可用时间周期列表
   */
  async getAvailablePeriods(): Promise<any> {
    const cacheKey = this.generateCacheKey('available-periods', {});
    
    const cachedData = this.getCachedData<any>(cacheKey);
    if (cachedData) {
      return cachedData;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/available-periods`);

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      // 缓存数据
      this.setCachedData(cacheKey, data);
      
      return data;
    } catch (error) {
      console.error('获取可用周期列表失败:', error);
      throw new Error(`获取可用周期列表失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 获取股票基本信息
   */
  async getStockInfo(stockCode: string): Promise<any> {
    const cacheKey = this.generateCacheKey('stock-info', { stockCode });
    
    const cachedData = this.getCachedData<any>(cacheKey);
    if (cachedData) {
      return cachedData;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/stock-info/${stockCode}`);

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      // 缓存数据
      this.setCachedData(cacheKey, data);
      
      return data;
    } catch (error) {
      console.error('获取股票信息失败:', error);
      throw new Error(`获取股票信息失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 通过股票名称获取股票代码
   */
  async getStockCodeByName(stockName: string): Promise<any> {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/stock-code-by-name/${encodeURIComponent(stockName)}`);

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      return data;
    } catch (error) {
      console.error('通过名称获取股票代码失败:', error);
      throw new Error(`通过名称获取股票代码失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 检查股票是否在Magic_sort表中
   */
  async checkStockInMagicSort(stockCode: string): Promise<{
    exists: boolean;
    stock_code: string;
    stock_name?: string;
    message: string;
  }> {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/technical-analysis/check-magic-sort/${stockCode}`);

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      return data;
    } catch (error) {
      console.error('检查Magic_sort表失败:', error);
      throw new Error(`检查Magic_sort表失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 验证股票代码格式
   */
  validateStockCode(stockCode: string): boolean {
    // 简单的股票代码验证
    const codePattern = /^[0-9]{6}$/;
    return codePattern.test(stockCode);
  }

  /**
   * 格式化股票代码
   */
  formatStockCode(stockCode: string): string {
    // 移除空格和特殊字符，只保留数字
    const cleaned = stockCode.replace(/[^0-9]/g, '');
    
    // 确保是6位数字
    if (cleaned.length === 6) {
      return cleaned;
    }
    
    throw new Error('股票代码必须是6位数字');
  }

  /**
   * 获取缓存统计信息
   */
  getCacheStats(): { size: number; keys: string[] } {
    return {
      size: this.cache.size,
      keys: Array.from(this.cache.keys())
    };
  }
}

// 创建单例实例
export const chartDataService = new ChartDataService();
export default chartDataService;
