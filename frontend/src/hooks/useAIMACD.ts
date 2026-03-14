/**
 * AI MACD React Hooks
 * ===================
 * 
 * 功能特性：
 * - AI MACD分析Hook
 * - 信号强度计算Hook
 * - 实时数据更新Hook
 * - 参数优化Hook
 * - 回测结果Hook
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { aiMacdService, type AIEnhancedMACDResult, type AISignal, type SignalStrength, type BacktestResult, type OptimizedParams, type MarketEnvironment, type PerformanceSummary } from '../services/aiMacdService';

// AI MACD分析Hook
export const useAIMACDAnalysis = (
  stockCode: string,
  options: {
    timeframes?: string[];
    includeBacktest?: boolean;
    autoRefresh?: boolean;
    refreshInterval?: number;
  } = {}
) => {
  const [data, setData] = useState<AIEnhancedMACDResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const analyze = useCallback(async () => {
    if (!stockCode) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const response = await aiMacdService.analyzeMACDWithAI({
        stock_code: stockCode,
        timeframes: options.timeframes || ['1m', '5m', '15m', '1h', '1d'],
        include_backtest: options.includeBacktest ?? true,
        save_results: false
      });
      
      setData(response.data.analysis_result);
      setLastUpdate(new Date());
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [stockCode, options.timeframes, options.includeBacktest]);

  // 自动刷新
  useEffect(() => {
    if (options.autoRefresh && options.refreshInterval) {
      intervalRef.current = setInterval(analyze, options.refreshInterval);
      
      return () => {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
      };
    }
  }, [analyze, options.autoRefresh, options.refreshInterval]);

  // 初始分析
  useEffect(() => {
    analyze();
  }, [analyze]);

  return {
    data,
    loading,
    error,
    lastUpdate,
    refresh: analyze,
    clearError: () => setError(null)
  };
};

// AI信号列表Hook
export const useAISignals = (
  stockCode: string,
  timeframe: string = '1d',
  options: {
    limit?: number;
    signalType?: string;
    riskLevel?: string;
    autoRefresh?: boolean;
    refreshInterval?: number;
  } = {}
) => {
  const [signals, setSignals] = useState<AISignal[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const fetchSignals = useCallback(async () => {
    if (!stockCode) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const data = await aiMacdService.getAIMACDSignals(
        stockCode,
        timeframe,
        options.limit || 50,
        options.signalType,
        options.riskLevel
      );
      
      setSignals(data);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [stockCode, timeframe, options.limit, options.signalType, options.riskLevel]);

  // 自动刷新
  useEffect(() => {
    if (options.autoRefresh && options.refreshInterval) {
      intervalRef.current = setInterval(fetchSignals, options.refreshInterval);
      
      return () => {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
      };
    }
  }, [fetchSignals, options.autoRefresh, options.refreshInterval]);

  // 初始获取
  useEffect(() => {
    fetchSignals();
  }, [fetchSignals]);

  return {
    signals,
    loading,
    error,
    refresh: fetchSignals,
    clearError: () => setError(null)
  };
};

// 信号强度计算Hook
export const useSignalStrength = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const calculateStrength = useCallback(async (
    signal: Record<string, any>,
    macdData: Record<string, any>,
    klineData: any[],
    marketContext?: Record<string, any>
  ): Promise<SignalStrength | null> => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await aiMacdService.calculateSignalStrength({
        signal,
        macd_data: macdData,
        kline_data: klineData,
        market_context: marketContext
      });
      
      return {
        strength: response.data.strength,
        confidence: response.data.confidence,
        risk_level: response.data.risk_level as 'low' | 'medium' | 'high' | 'critical',
        quality_score: response.data.quality_score,
        reliability: response.data.reliability,
        market_context: response.data.market_context,
        ai_advice: response.data.ai_advice,
        technical_factors: response.data.technical_factors,
        fundamental_factors: response.data.fundamental_factors
      };
    } catch (err) {
      setError(err as Error);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    calculateStrength,
    loading,
    error,
    clearError: () => setError(null)
  };
};

// 回测结果Hook
export const useBacktestResults = (
  stockCode: string,
  period: string = '1y',
  options: {
    limit?: number;
    autoRefresh?: boolean;
    refreshInterval?: number;
  } = {}
) => {
  const [results, setResults] = useState<BacktestResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const fetchResults = useCallback(async () => {
    if (!stockCode) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const data = await aiMacdService.getBacktestResults(
        stockCode,
        period,
        options.limit || 10
      );
      
      setResults(data);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [stockCode, period, options.limit]);

  // 自动刷新
  useEffect(() => {
    if (options.autoRefresh && options.refreshInterval) {
      intervalRef.current = setInterval(fetchResults, options.refreshInterval);
      
      return () => {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
      };
    }
  }, [fetchResults, options.autoRefresh, options.refreshInterval]);

  // 初始获取
  useEffect(() => {
    fetchResults();
  }, [fetchResults]);

  return {
    results,
    loading,
    error,
    refresh: fetchResults,
    clearError: () => setError(null)
  };
};

// 参数优化Hook
export const useParameterOptimization = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const optimizeParameters = useCallback(async (
    stockCode: string,
    optimizationType: string = 'market_adaptive',
    marketCondition?: Record<string, any>,
    originalParams?: Record<string, number>
  ): Promise<OptimizedParams | null> => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await aiMacdService.optimizeMACDParameters({
        stock_code: stockCode,
        optimization_type: optimizationType,
        market_condition: marketCondition,
        original_params: originalParams
      });
      
      return {
        fast: response.data.optimized_params.fast || 12,
        slow: response.data.optimized_params.slow || 26,
        signal: response.data.optimized_params.signal || 9,
        confidence: response.data.confidence,
        expected_performance: response.data.expected_performance,
        volatility_adjustment: response.data.volatility_adjustment,
        stock_characteristics: response.data.stock_characteristics
      };
    } catch (err) {
      setError(err as Error);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    optimizeParameters,
    loading,
    error,
    clearError: () => setError(null)
  };
};

// 市场环境Hook
export const useMarketEnvironment = (options: {
  autoRefresh?: boolean;
  refreshInterval?: number;
} = {}) => {
  const [environment, setEnvironment] = useState<MarketEnvironment | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const fetchEnvironment = useCallback(async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await aiMacdService.getMarketEnvironment();
      setEnvironment(response.data);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, []);

  // 自动刷新
  useEffect(() => {
    if (options.autoRefresh && options.refreshInterval) {
      intervalRef.current = setInterval(fetchEnvironment, options.refreshInterval);
      
      return () => {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
      };
    }
  }, [fetchEnvironment, options.autoRefresh, options.refreshInterval]);

  // 初始获取
  useEffect(() => {
    fetchEnvironment();
  }, [fetchEnvironment]);

  return {
    environment,
    loading,
    error,
    refresh: fetchEnvironment,
    clearError: () => setError(null)
  };
};

// 表现摘要Hook
export const usePerformanceSummary = (
  stockCode: string,
  period: string = '1y',
  options: {
    autoRefresh?: boolean;
    refreshInterval?: number;
  } = {}
) => {
  const [summary, setSummary] = useState<PerformanceSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const fetchSummary = useCallback(async () => {
    if (!stockCode) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const response = await aiMacdService.getPerformanceSummary(stockCode, period);
      setSummary(response.data);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [stockCode, period]);

  // 自动刷新
  useEffect(() => {
    if (options.autoRefresh && options.refreshInterval) {
      intervalRef.current = setInterval(fetchSummary, options.refreshInterval);
      
      return () => {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
      };
    }
  }, [fetchSummary, options.autoRefresh, options.refreshInterval]);

  // 初始获取
  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  return {
    summary,
    loading,
    error,
    refresh: fetchSummary,
    clearError: () => setError(null)
  };
};

// 实时数据更新Hook
export const useRealTimeAIMACD = (
  stockCode: string,
  onUpdate: (data: AIEnhancedMACDResult) => void,
  onError?: (error: Error) => void
) => {
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const unsubscribeRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (!stockCode) return;

    const unsubscribe = aiMacdService.subscribeToRealTimeAnalysis(
      stockCode,
      (data: AIEnhancedMACDResult) => {
        setConnected(true);
        setError(null);
        onUpdate(data);
      },
      (err: Error) => {
        setConnected(false);
        setError(err);
        onError?.(err);
      }
    );

    unsubscribeRef.current = unsubscribe;

    return () => {
      if (unsubscribeRef.current) {
        unsubscribeRef.current();
      }
    };
  }, [stockCode, onUpdate, onError]);

  const disconnect = useCallback(() => {
    if (unsubscribeRef.current) {
      unsubscribeRef.current();
      unsubscribeRef.current = null;
      setConnected(false);
    }
  }, []);

  return {
    connected,
    error,
    disconnect
  };
};

// 批量分析Hook
export const useBatchAnalysis = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [results, setResults] = useState<Record<string, AIEnhancedMACDResult>>({});

  const analyzeStocks = useCallback(async (
    stockCodes: string[],
    options: Partial<{
      timeframes: string[];
      includeBacktest: boolean;
      saveResults: boolean;
    }> = {}
  ) => {
    setLoading(true);
    setError(null);
    setResults({});
    
    try {
      const batchResults = await aiMacdService.batchAnalyzeStocks(stockCodes, {
        timeframes: options.timeframes || ['1d'],
        include_backtest: options.includeBacktest ?? true,
        save_results: options.saveResults ?? false
      });
      
      setResults(batchResults);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    results,
    loading,
    error,
    analyzeStocks,
    clearError: () => setError(null),
    clearResults: () => setResults({})
  };
};

// 股票比较Hook
export const useStockComparison = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [comparison, setComparison] = useState<Record<string, PerformanceSummary>>({});

  const compareStocks = useCallback(async (
    stockCodes: string[],
    period: string = '1y'
  ) => {
    setLoading(true);
    setError(null);
    setComparison({});
    
    try {
      const comparisonResults = await aiMacdService.compareStocksPerformance(stockCodes, period);
      setComparison(comparisonResults);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    comparison,
    loading,
    error,
    compareStocks,
    clearError: () => setError(null),
    clearComparison: () => setComparison({})
  };
};

// 配置管理Hook
export const useAIMACDConfig = () => {
  const [config, setConfig] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const fetchConfig = useCallback(async () => {
    setLoading(true);
    setError(null);
    
    try {
      const configData = await aiMacdService.getAIMACDConfig();
      setConfig(configData);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, []);

  const updateConfig = useCallback(async (newConfig: Record<string, any>) => {
    setLoading(true);
    setError(null);
    
    try {
      await aiMacdService.updateAIMACDConfig(newConfig);
      setConfig(newConfig);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchConfig();
  }, [fetchConfig]);

  return {
    config,
    loading,
    error,
    updateConfig,
    refresh: fetchConfig,
    clearError: () => setError(null)
  };
};
