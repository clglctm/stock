/**
 * K线数据服务
 * 提供K线数据的获取、缓存和管理功能
 */

// API 基础配置
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// K线数据项接口
export interface KlineDataItem {
  trade_date: string;
  open_price: number;
  close_price: number;
  high_price: number;
  low_price: number;
  volume: number;
  turnover: number;
  amplitude?: number;
  change_percent?: number;
  change_amount?: number;
  turnover_rate?: number;
}

// 分页信息接口
export interface PaginationInfo {
  current_page: number;
  total_pages: number;
  total_count: number;
  page_size: number;
}

// K线数据信息接口
export interface KlineDataInfo {
  stock_code: string;
  period: string;
  data: KlineDataItem[];
  data_source: string;
  timestamp: string;
  data_quality_score?: number;
  data_freshness?: string;
  total_count: number;
  pagination?: PaginationInfo;
}

// K线数据请求接口
export interface KlineDataRequest {
  stock_code: string;
  period?: string;
  limit?: number;
  start_date?: string;
  end_date?: string;
  page?: number;
  page_size?: number;
}

// K线数据响应接口
export interface KlineDataResponse {
  success: boolean;
  data?: KlineDataInfo;
  message: string;
  force_refresh: boolean;
}

// K线数据服务类
class KlineService {
  private baseURL: string;
  private cache: Map<string, { data: KlineDataInfo; timestamp: number }> = new Map();
  private readonly CACHE_DURATION = 5 * 60 * 1000; // 5分钟缓存

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 获取K线数据
   */
  async getKlineData(
    request: KlineDataRequest,
    forceRefresh: boolean = false
  ): Promise<KlineDataResponse> {
    try {
      // 验证股票代码格式
      if (!this.validateStockCode(request.stock_code)) {
        throw new Error('请输入有效的股票代码（如：000001）');
      }

      // 检查缓存（如果不强制刷新）
      if (!forceRefresh) {
        const cachedData = this.getCachedData(request.stock_code, request.period || 'daily');
        if (cachedData) {
          return {
            success: true,
            data: cachedData,
            message: 'K线数据获取成功（缓存）',
            force_refresh: false
          };
        }
      }

      // 构建请求URL
      const url = `${this.baseURL}/api/v1/kline/kline-data?force_refresh=${forceRefresh}`;

      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: request.stock_code,
          period: request.period || 'daily',
          limit: request.limit || 6000,
          start_date: request.start_date,
          end_date: request.end_date,
          page: request.page,
          page_size: request.page_size,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: KlineDataResponse = await response.json();

      // 缓存数据
      if (result.success && result.data) {
        this.setCachedData(request.stock_code, request.period || 'daily', result.data);
      }

      return result;

    } catch (error) {
      console.error('获取K线数据失败:', error);
      return {
        success: false,
        message: error instanceof Error ? error.message : '获取K线数据失败',
        force_refresh: forceRefresh
      };
    }
  }

  /**
   * 更新K线数据 - 从外部数据源获取并存储到数据库
   */
  async updateKlineData(
    request: KlineDataRequest,
    forceRefresh: boolean = true
  ): Promise<KlineDataResponse> {
    try {
      // 验证股票代码格式
      if (!this.validateStockCode(request.stock_code)) {
        throw new Error('请输入有效的股票代码（如：000001）');
      }

      // 构建请求URL
      const url = `${this.baseURL}/api/v1/kline/update-kline-data?force_refresh=${forceRefresh}`;

      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: request.stock_code,
          period: request.period || 'daily',
          limit: request.limit || 6000,
          start_date: request.start_date,
          end_date: request.end_date,
          page: request.page,
          page_size: request.page_size,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: KlineDataResponse = await response.json();

      // 更新成功后清除缓存
      if (result.success && result.data) {
        this.clearStockCache(request.stock_code);
        this.setCachedData(request.stock_code, request.period || 'daily', result.data);
      }

      return result;

    } catch (error) {
      console.error('更新K线数据失败:', error);
      return {
        success: false,
        message: error instanceof Error ? error.message : '更新K线数据失败',
        force_refresh: forceRefresh
      };
    }
  }

  /**
   * 根据股票代码获取K线数据
   */
  async getKlineDataByCode(
    stockCode: string,
    period: string = 'daily',
    limit: number = 6000,
    forceRefresh: boolean = false,
    startDate?: string,
    endDate?: string,
    page?: number,
    pageSize?: number
  ): Promise<KlineDataResponse> {
    return this.getKlineData({
      stock_code: stockCode,
      period: period,
      limit: limit,
      start_date: startDate,
      end_date: endDate,
      page: page,
      page_size: pageSize
    }, forceRefresh);
  }

  /**
   * 验证股票代码格式（支持股票代码和指数代码）
   */
  private validateStockCode(stockCode: string): boolean {
    if (!stockCode || typeof stockCode !== 'string') {
      return false;
    }
    
    const trimmedCode = stockCode.trim();
    
    // 检查是否为6位数字（股票代码）
    const stockCodePattern = /^\d{6}$/;
    if (stockCodePattern.test(trimmedCode)) {
      return true;
    }
    
    // 检查是否为指数代码（如1A0001, 399001, 1B0300, 399006）
    const indexCodePattern = /^(1A0001|399001|1B0300|399006)$/;
    if (indexCodePattern.test(trimmedCode)) {
      return true;
    }
    
    return false;
  }

  /**
   * 获取缓存数据
   */
  private getCachedData(stockCode: string, period: string): KlineDataInfo | null {
    const cacheKey = `${stockCode}_${period}`;
    const cached = this.cache.get(cacheKey);
    
    if (!cached) {
      return null;
    }

    // 检查缓存是否过期
    const now = Date.now();
    if (now - cached.timestamp > this.CACHE_DURATION) {
      this.cache.delete(cacheKey);
      return null;
    }

    return cached.data;
  }

  /**
   * 设置缓存数据
   */
  private setCachedData(stockCode: string, period: string, data: KlineDataInfo): void {
    const cacheKey = `${stockCode}_${period}`;
    this.cache.set(cacheKey, {
      data: data,
      timestamp: Date.now()
    });
  }

  /**
   * 清除缓存
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * 清除特定股票的缓存
   */
  clearStockCache(stockCode: string): void {
    const keysToDelete: string[] = [];
    for (const key of this.cache.keys()) {
      if (key.startsWith(`${stockCode}_`)) {
        keysToDelete.push(key);
      }
    }
    keysToDelete.forEach(key => this.cache.delete(key));
  }

  /**
   * 格式化K线数据用于图表显示
   */
  formatKlineDataForChart(klineData: KlineDataItem[]): any[] {
    return klineData.map(item => ({
      date: item.trade_date,
      open: item.open_price,
      high: item.high_price,
      low: item.low_price,
      close: item.close_price,
      volume: item.volume,
      turnover: item.turnover,
      changePercent: item.change_percent || 0,
      changeAmount: item.change_amount || 0,
      amplitude: item.amplitude || 0,
      turnoverRate: item.turnover_rate || 0
    }));
  }

  /**
   * 计算技术指标（简单移动平均线）
   */
  calculateMA(data: any[], period: number): number[] {
    const ma: number[] = [];
    
    for (let i = 0; i < data.length; i++) {
      if (i < period - 1) {
        ma.push(NaN);
      } else {
        let sum = 0;
        for (let j = 0; j < period; j++) {
          sum += data[i - j].close;
        }
        ma.push(sum / period);
      }
    }
    
    return ma;
  }

  /**
   * 计算EMA（指数移动平均线）
   */
  calculateEMA(data: any[], period: number): number[] {
    const ema: number[] = [];
    const multiplier = 2 / (period + 1);
    
    for (let i = 0; i < data.length; i++) {
      if (i === 0) {
        ema.push(data[i].close);
      } else {
        ema.push((data[i].close - ema[i - 1]) * multiplier + ema[i - 1]);
      }
    }
    
    return ema;
  }
}

// 创建单例实例
export const klineService = new KlineService();

// 导出类型和实例
export default klineService;
