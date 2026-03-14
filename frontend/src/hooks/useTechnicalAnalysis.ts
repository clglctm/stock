/**
 * 技术分析Hook
 * 提供技术分析的状态管理、数据缓存和性能优化
 */

import { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import { chartDataService } from '../services/chartDataService';
import { technicalIndicatorService } from '../services/technicalIndicatorService';
import { 
  TechnicalAnalysisState, 
  UseTechnicalAnalysisReturn,
  CandlestickData,
  ChartData,
  TechnicalAnalysisRequest,
  TechnicalAnalysisResponse
} from '../types/technicalAnalysis';

interface UseTechnicalAnalysisOptions {
  initialStockCode?: string;
  initialPeriod?: string;
  initialIndicators?: string[];
  cacheEnabled?: boolean;
  autoRefresh?: boolean;
  refreshInterval?: number;
}

export const useTechnicalAnalysis = (options: UseTechnicalAnalysisOptions = {}): UseTechnicalAnalysisReturn => {
  const {
    initialStockCode = '000001',
    initialPeriod = 'daily',
    initialIndicators = ['MA', 'RSI', 'MACD'],
    cacheEnabled = true,
    autoRefresh = false,
    refreshInterval = 300000 // 5分钟
  } = options;

  // 状态管理
  const [state, setState] = useState<TechnicalAnalysisState>({
    stockCode: initialStockCode,
    selectedPeriod: initialPeriod,
    selectedIndicators: initialIndicators,
    chartData: null,
    analysisReport: null,
    loading: false,
    error: null,
    lastUpdated: null
  });

  // 引用管理
  const abortControllerRef = useRef<AbortController | null>(null);
  const refreshTimerRef = useRef<NodeJS.Timeout | null>(null);
  const lastRequestRef = useRef<string>('');

  // 清理函数
  const cleanup = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    if (refreshTimerRef.current) {
      clearTimeout(refreshTimerRef.current);
      refreshTimerRef.current = null;
    }
  }, []);

  // 设置自动刷新
  useEffect(() => {
    if (autoRefresh && state.lastUpdated) {
      refreshTimerRef.current = setTimeout(() => {
        fetchData(true); // 静默刷新
      }, refreshInterval);
    }

    return () => {
      if (refreshTimerRef.current) {
        clearTimeout(refreshTimerRef.current);
      }
    };
  }, [autoRefresh, refreshInterval, state.lastUpdated]);

  // 组件卸载时清理
  useEffect(() => {
    return cleanup;
  }, [cleanup]);

  // 生成请求键
  const generateRequestKey = useCallback((stockCode: string, period: string, indicators: string[]) => {
    return `${stockCode}:${period}:${indicators.sort().join(',')}`;
  }, []);

  // 获取数据
  const fetchData = useCallback(async (silent: boolean = false) => {
    const requestKey = generateRequestKey(state.stockCode, state.selectedPeriod, state.selectedIndicators);
    
    // 避免重复请求
    if (lastRequestRef.current === requestKey && !silent) {
      return;
    }

    // 取消之前的请求
    cleanup();

    // 创建新的AbortController
    abortControllerRef.current = new AbortController();

    if (!silent) {
      setState(prev => ({ ...prev, loading: true, error: null }));
    }

    try {
      const request: TechnicalAnalysisRequest = {
        stock_code: state.stockCode,
        periods: [state.selectedPeriod],
        indicators: state.selectedIndicators,
        force_recalculate: false
      };

      // 获取技术分析数据
      const response = await chartDataService.getTechnicalAnalysis(request, cacheEnabled);
      
      // 检查请求是否被取消
      if (abortControllerRef.current?.signal.aborted) {
        return;
      }

      // 处理数据
      const periodData = response.comprehensive_report[state.selectedPeriod];
      if (!periodData) {
        throw new Error(`未找到${state.selectedPeriod}周期的数据`);
      }

      // 获取真实K线数据
      const klineServiceModule = await import('../services/klineService');
      const klineService = klineServiceModule.klineService;
      const klineResponse = await klineService.getKlineDataByCode(state.stockCode, state.selectedPeriod, 6000, false);
      
      if (!klineResponse.success || !klineResponse.data || klineResponse.data.data.length === 0) {
        throw new Error(`无法获取股票 ${state.stockCode} 的K线数据`);
      }

      // 转换真实K线数据格式
      const realKlineData: CandlestickData[] = klineResponse.data.data.map((item: any) => ({
        date: item.trade_date,
        open: Number(item.open_price),
        close: Number(item.close_price),
        high: Number(item.high_price),
        low: Number(item.low_price),
        volume: Number(item.volume),
        turnover: Number(item.turnover || item.volume * item.close_price),
        period: state.selectedPeriod
      }));

      // 转换为图表数据格式
      const chartData: ChartData = technicalIndicatorService.processChartData(
        realKlineData,
        state.selectedIndicators
      );

      // 更新状态
      setState(prev => ({
        ...prev,
        chartData,
        analysisReport: response,
        loading: false,
        error: null,
        lastUpdated: new Date().toISOString()
      }));

      lastRequestRef.current = requestKey;

    } catch (error) {
      if (abortControllerRef.current?.signal.aborted) {
        return; // 请求被取消，不更新状态
      }

      const errorMessage = error instanceof Error ? error.message : '获取数据失败';
      setState(prev => ({
        ...prev,
        loading: false,
        error: errorMessage
      }));
    }
  }, [state.stockCode, state.selectedPeriod, state.selectedIndicators, cacheEnabled, cleanup, generateRequestKey]);

  // 刷新数据
  const refreshData = useCallback(async () => {
    // 清除缓存
    chartDataService.clearStockCache(state.stockCode);
    
    // 强制重新获取数据
    const request: TechnicalAnalysisRequest = {
      stock_code: state.stockCode,
      periods: [state.selectedPeriod],
      indicators: state.selectedIndicators,
      force_recalculate: true
    };

    setState(prev => ({ ...prev, loading: true, error: null }));

    try {
      const response = await chartDataService.getTechnicalAnalysis(request, false);
      
      const periodData = response.comprehensive_report[state.selectedPeriod];
      if (!periodData) {
        throw new Error(`未找到${state.selectedPeriod}周期的数据`);
      }

      // 获取真实K线数据
      const klineServiceModule = await import('../services/klineService');
      const klineService = klineServiceModule.klineService;
      const klineResponse = await klineService.getKlineDataByCode(state.stockCode, state.selectedPeriod, 6000, false);
      
      if (!klineResponse.success || !klineResponse.data || klineResponse.data.data.length === 0) {
        throw new Error(`无法获取股票 ${state.stockCode} 的K线数据`);
      }

      // 转换真实K线数据格式
      const realKlineData: CandlestickData[] = klineResponse.data.data.map((item: any) => ({
        date: item.trade_date,
        open: Number(item.open_price),
        close: Number(item.close_price),
        high: Number(item.high_price),
        low: Number(item.low_price),
        volume: Number(item.volume),
        turnover: Number(item.turnover || item.volume * item.close_price),
        period: state.selectedPeriod
      }));

      const chartData: ChartData = technicalIndicatorService.processChartData(
        realKlineData,
        state.selectedIndicators
      );

      setState(prev => ({
        ...prev,
        chartData,
        analysisReport: response,
        loading: false,
        error: null,
        lastUpdated: new Date().toISOString()
      }));

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '刷新数据失败';
      setState(prev => ({
        ...prev,
        loading: false,
        error: errorMessage
      }));
    }
  }, [state.stockCode, state.selectedPeriod, state.selectedIndicators]);

  // 设置股票代码
  const setStockCode = useCallback((code: string) => {
    const formattedCode = chartDataService.formatStockCode(code);
    setState(prev => ({
      ...prev,
      stockCode: formattedCode,
      chartData: null,
      analysisReport: null,
      error: null,
      lastUpdated: null
    }));
  }, []);

  // 设置选中周期
  const setSelectedPeriod = useCallback((period: string) => {
    setState(prev => ({
      ...prev,
      selectedPeriod: period,
      chartData: null,
      analysisReport: null,
      error: null,
      lastUpdated: null
    }));
  }, []);

  // 设置选中指标
  const setSelectedIndicators = useCallback((indicators: string[]) => {
    setState(prev => ({
      ...prev,
      selectedIndicators: indicators,
      chartData: null,
      analysisReport: null,
      error: null,
      lastUpdated: null
    }));
  }, []);

  // 清除错误
  const clearError = useCallback(() => {
    setState(prev => ({ ...prev, error: null }));
  }, []);

  // 验证股票代码
  const isValidStockCode = useMemo(() => {
    return chartDataService.validateStockCode(state.stockCode);
  }, [state.stockCode]);

  // 计算信号摘要
  const signalSummary = useMemo(() => {
    if (!state.chartData?.indicators) {
      return { bullish: 0, bearish: 0, neutral: 0, overall: 'neutral' };
    }
    return technicalIndicatorService.generateSignalSummary(state.chartData.indicators);
  }, [state.chartData]);

  // 数据质量评分
  const dataQuality = useMemo(() => {
    if (!state.analysisReport?.comprehensive_report[state.selectedPeriod]) {
      return { score: 0, issues: [], summary: '无数据' };
    }
    return state.analysisReport.comprehensive_report[state.selectedPeriod].data_quality;
  }, [state.analysisReport, state.selectedPeriod]);

  // 当依赖项变化时自动获取数据
  useEffect(() => {
    if (isValidStockCode && state.selectedIndicators.length > 0) {
      fetchData();
    }
  }, [state.stockCode, state.selectedPeriod, state.selectedIndicators, isValidStockCode, fetchData]);

  // 返回Hook接口
  return {
    state,
    actions: {
      setStockCode,
      setSelectedPeriod,
      setSelectedIndicators,
      fetchData,
      refreshData,
      clearError
    },
    loading: state.loading,
    error: state.error,
    // 额外提供的计算属性
    isValidStockCode,
    signalSummary,
    dataQuality,
    // 缓存统计
    cacheStats: chartDataService.getCacheStats()
  };
};

export default useTechnicalAnalysis;
