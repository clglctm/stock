/**
 * 技术数据提供者Hook - 统一数据管理和分发
 * =====================================
 * 
 * 功能特性：
 * - 从UnifiedDataService获取K线数据
 * - 计算所有技术指标（MACD、RSI、KDJ、BOLL、MA）
 * - 数据缓存和性能优化
 * - 错误处理和重试机制
 * - 三个月数据范围控制
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { unifiedDataService } from '../services/unifiedDataService';
import { technicalIndicatorService } from '../services/technicalIndicatorService';

// 数据类型定义
export interface TechnicalAnalysisData {
  klineData: KlineDataItem[];
  macdData: MACDData;
  rsiData: RSIData;
  kdjData: KDJData;
  bollData: BOLLData;
  movingAverages: MovingAverageData;
  metadata: {
    stockCode: string;
    stockName: string;
    period: string;
    dataSource: string;
    lastUpdated: number;
    totalCount: number;
    threeMonthCount: number;
  };
}

export interface KlineDataItem {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
  turnover?: number;
}

export interface MACDData {
  dif: number[];
  dea: number[];
  histogram: number[];
  dates: string[];
}

export interface RSIData {
  rsi6: number[];
  rsi12: number[];
  rsi24: number[];
  dates: string[];
}

export interface KDJData {
  k: number[];
  d: number[];
  j: number[];
  dates: string[];
}

export interface BOLLData {
  upper: number[];
  middle: number[];
  lower: number[];
  dates: string[];
}

export interface MovingAverageData {
  ma5: number[];
  ma10: number[];
  ma20: number[];
  ma30: number[];
  dates: string[];
}

// Hook配置接口
interface UseTechnicalDataProviderConfig {
  cacheTTL?: number; // 缓存生存时间（毫秒）
  retryAttempts?: number; // 重试次数
  retryDelay?: number; // 重试延迟（毫秒）
  threeMonthDays?: number; // 三个月天数（默认90天）
}

// Hook返回值接口
interface UseTechnicalDataProviderReturn {
  technicalData: TechnicalAnalysisData | null;
  loading: boolean;
  error: string | null;
  refreshData: () => Promise<void>;
  lastUpdated: number | null;
}

// 缓存项接口
interface CacheItem {
  data: TechnicalAnalysisData;
  timestamp: number;
  ttl: number;
}

export const useTechnicalDataProvider = (
  stockCode: string,
  period: string = 'daily',
  config: UseTechnicalDataProviderConfig = {}
): UseTechnicalDataProviderReturn => {
  // 配置默认值
  const {
    cacheTTL = 5 * 60 * 1000, // 5分钟缓存
    retryAttempts = 3,
    retryDelay = 1000,
    threeMonthDays = 90
  } = config;

  // 状态管理
  const [technicalData, setTechnicalData] = useState<TechnicalAnalysisData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<number | null>(null);

  // 缓存管理
  const cacheRef = useRef<Map<string, CacheItem>>(new Map());
  const abortControllerRef = useRef<AbortController | null>(null);

  // 生成缓存键
  const generateCacheKey = useCallback((code: string, period: string): string => {
    return `technical_data_${code}_${period}`;
  }, []);

  // 从缓存获取数据
  const getFromCache = useCallback((cacheKey: string): TechnicalAnalysisData | null => {
    const cached = cacheRef.current.get(cacheKey);
    if (!cached) return null;

    const now = Date.now();
    if (now - cached.timestamp > cached.ttl) {
      cacheRef.current.delete(cacheKey);
      return null;
    }

    return cached.data;
  }, []);

  // 设置缓存
  const setCache = useCallback((cacheKey: string, data: TechnicalAnalysisData): void => {
    cacheRef.current.set(cacheKey, {
      data,
      timestamp: Date.now(),
      ttl: cacheTTL
    });
  }, [cacheTTL]);

  // 获取三个月数据范围 - 修复：返回完整数据，不限制范围
  const getThreeMonthDataRange = useCallback((data: KlineDataItem[], expandRange: number = 0): KlineDataItem[] => {
    // 直接返回完整数据，不进行范围限制
    return data;
  }, []);

  // 数据验证函数
  const validateKlineData = useCallback((data: KlineDataItem[]): { valid: boolean; error?: string } => {
    if (!data || data.length === 0) {
      return { valid: false, error: '数据为空' };
    }

    // 检查最小数据量
    if (data.length < 30) {
      return { valid: false, error: '数据量不足，至少需要30个数据点' };
    }

    // 检查字段完整性
    const requiredFields: (keyof KlineDataItem)[] = ['date', 'open', 'close', 'high', 'low', 'volume'];
    for (let i = 0; i < Math.min(10, data.length); i++) {
      const item = data[i];
      for (const field of requiredFields) {
        const value = item[field];
        if (value === null || value === undefined || (typeof value === 'number' && isNaN(value))) {
          return { valid: false, error: `数据字段不完整: ${field} at index ${i}` };
        }
      }
    }

    // 检查价格逻辑
    for (let i = 0; i < Math.min(10, data.length); i++) {
      const item = data[i];
      if (item.high < item.low || item.high < item.open || item.high < item.close || 
          item.low > item.open || item.low > item.close) {
        return { valid: false, error: `价格逻辑错误 at index ${i}` };
      }
    }

    return { valid: true };
  }, []);

  // 计算技术指标
  const calculateTechnicalIndicators = useCallback((klineData: KlineDataItem[]): {
    macdData: MACDData;
    rsiData: RSIData;
    kdjData: KDJData;
    bollData: BOLLData;
    movingAverages: MovingAverageData;
  } => {
    const dates = klineData.map(item => item.date);
    const closePrices = klineData.map(item => item.close);
    const highPrices = klineData.map(item => item.high);
    const lowPrices = klineData.map(item => item.low);

    // 计算MACD
    const macdResult = technicalIndicatorService.calculateMACD(closePrices);
    const macdData: MACDData = {
      dif: macdResult.macd,
      dea: macdResult.signal,
      histogram: macdResult.macdHist,
      dates
    };

    // 计算RSI
    const rsi6Result = technicalIndicatorService.calculateRSI(closePrices, 6);
    const rsi12Result = technicalIndicatorService.calculateRSI(closePrices, 12);
    const rsi24Result = technicalIndicatorService.calculateRSI(closePrices, 24);
    const rsiData: RSIData = {
      rsi6: rsi6Result.values.map(v => v || 0),
      rsi12: rsi12Result.values.map(v => v || 0),
      rsi24: rsi24Result.values.map(v => v || 0),
      dates
    };

    // 计算KDJ
    const kdjResult = technicalIndicatorService.calculateKDJ(klineData as any);
    const kdjData: KDJData = {
      k: kdjResult.k,
      d: kdjResult.d,
      j: kdjResult.j,
      dates
    };

    // 计算BOLL
    const bollResult = technicalIndicatorService.calculateBollingerBands(closePrices);
    const bollData: BOLLData = {
      upper: bollResult.upper,
      middle: bollResult.middle,
      lower: bollResult.lower,
      dates
    };

    // 计算移动平均线
    const movingAverages: MovingAverageData = {
      ma5: technicalIndicatorService.calculateSMA(closePrices, 5),
      ma10: technicalIndicatorService.calculateSMA(closePrices, 10),
      ma20: technicalIndicatorService.calculateSMA(closePrices, 20),
      ma30: technicalIndicatorService.calculateSMA(closePrices, 30),
      dates
    };

    return {
      macdData,
      rsiData,
      kdjData,
      bollData,
      movingAverages
    };
  }, []);

  // 获取技术分析数据
  const fetchTechnicalData = useCallback(async (forceRefresh: boolean = false): Promise<void> => {
    if (!stockCode) return;

    const cacheKey = generateCacheKey(stockCode, period);
    
    // 检查缓存
    if (!forceRefresh) {
      const cachedData = getFromCache(cacheKey);
      if (cachedData) {
        setTechnicalData(cachedData);
        setError(null);
        return;
      }
    }

    setLoading(true);
    setError(null);

    try {
      // 取消之前的请求
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }

      // 创建新的AbortController
      abortControllerRef.current = new AbortController();

      // 获取统一数据 - 增加数据量限制
      const unifiedData = await unifiedDataService.getUnifiedData({
        stockCode,
        stockName: '', // 将在后续获取
        period,
        indicators: ['MA', 'MACD', 'RSI', 'KDJ', 'BOLL'],
        forceRefresh,
        limit: 10000 // 增加数据量，支持更多历史数据
      });

      // 转换K线数据格式
      const klineData: KlineDataItem[] = unifiedData.klineData.map((item: any) => ({
        date: item.trade_date,
        open: item.open_price,
        close: item.close_price,
        high: item.high_price,
        low: item.low_price,
        volume: item.volume,
        turnover: item.turnover || item.volume * item.close_price
      }));

      // 验证数据完整性
      const validation = validateKlineData(klineData);
      if (!validation.valid) {
        throw new Error(`数据验证失败: ${validation.error}`);
      }

      // 获取三个月数据 - 支持扩展范围
      const threeMonthKlineData = getThreeMonthDataRange(klineData, 0);

      // 计算技术指标 - 使用完整数据计算，确保指标准确性
      const indicators = calculateTechnicalIndicators(klineData);

      // 构建技术分析数据
      const technicalAnalysisData: TechnicalAnalysisData = {
        klineData: threeMonthKlineData,
        macdData: indicators.macdData,
        rsiData: indicators.rsiData,
        kdjData: indicators.kdjData,
        bollData: indicators.bollData,
        movingAverages: indicators.movingAverages,
        metadata: {
          stockCode,
          stockName: unifiedData.metadata.stockName || '',
          period,
          dataSource: 'database',
          lastUpdated: Date.now(),
          totalCount: klineData.length,
          threeMonthCount: threeMonthKlineData.length
        }
      };

      // 设置数据和缓存
      setTechnicalData(technicalAnalysisData);
      setCache(cacheKey, technicalAnalysisData);
      setLastUpdated(Date.now());

    } catch (err: any) {
      if (err.name === 'AbortError') {
        return; // 请求被取消，不处理错误
      }

      const errorMessage = err.message || '获取技术分析数据失败';
      setError(errorMessage);
      console.error('useTechnicalDataProvider: 获取数据失败', err);
    } finally {
      setLoading(false);
    }
  }, [stockCode, period, generateCacheKey, getFromCache, setCache, getThreeMonthDataRange, calculateTechnicalIndicators]);

  // 重试机制
  const fetchWithRetry = useCallback(async (forceRefresh: boolean = false): Promise<void> => {
    let attempts = 0;
    
    while (attempts < retryAttempts) {
      try {
        await fetchTechnicalData(forceRefresh);
        return; // 成功则退出
      } catch (err) {
        attempts++;
        if (attempts >= retryAttempts) {
          throw err; // 最后一次尝试失败，抛出错误
        }
        
        // 等待后重试
        await new Promise(resolve => setTimeout(resolve, retryDelay));
      }
    }
  }, [fetchTechnicalData, retryAttempts, retryDelay]);

  // 刷新数据
  const refreshData = useCallback(async (): Promise<void> => {
    await fetchWithRetry(true);
  }, [fetchWithRetry]);

  // 初始数据加载
  useEffect(() => {
    if (stockCode) {
      fetchWithRetry(false);
    }
  }, [stockCode, period, fetchWithRetry]);

  // 清理函数
  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  return {
    technicalData,
    loading,
    error,
    refreshData,
    lastUpdated
  };
};
