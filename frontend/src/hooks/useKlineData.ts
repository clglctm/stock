/**
 * K线数据管理Hook
 * 提供K线数据的统一状态管理和加载逻辑
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { klineService, KlineDataResponse, KlineDataRequest } from '../services/klineService';

// 数据状态接口
export interface KlineDataState {
  data: any[];
  loading: boolean;
  error: string | null;
  pagination: {
    currentPage: number;
    totalPages: number;
    totalCount: number;
    pageSize: number;
  } | null;
  dateRange: {
    startDate: string | null;
    endDate: string | null;
  };
  hasMoreData: boolean;
}

// Hook参数接口
export interface UseKlineDataOptions {
  stockCode: string;
  period?: string;
  pageSize?: number;
  autoLoad?: boolean;
  cacheEnabled?: boolean;
}

// Hook返回值接口
export interface UseKlineDataReturn {
  state: KlineDataState;
  loadData: (options?: Partial<KlineDataRequest>) => Promise<void>;
  loadMoreData: () => Promise<void>;
  refreshData: () => Promise<void>;
  setDateRange: (startDate: string | null, endDate: string | null) => void;
  setPeriod: (period: string) => void;
  clearData: () => void;
}

export const useKlineData = (options: UseKlineDataOptions): UseKlineDataReturn => {
  const {
    stockCode,
    period = 'daily',
    pageSize = 100,
    autoLoad = true,
    cacheEnabled = true
  } = options;

  // 状态管理
  const [state, setState] = useState<KlineDataState>({
    data: [],
    loading: false,
    error: null,
    pagination: null,
    dateRange: {
      startDate: null,
      endDate: null
    },
    hasMoreData: true
  });

  // 引用管理
  const abortControllerRef = useRef<AbortController | null>(null);
  const currentRequestRef = useRef<string>('');

  // 清理函数
  const cleanup = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
  }, []);

  // 生成请求键
  const generateRequestKey = useCallback((
    code: string, 
    period: string, 
    page: number, 
    pageSize: number,
    startDate?: string | null,
    endDate?: string | null
  ) => {
    return `${code}-${period}-${page}-${pageSize}-${startDate || ''}-${endDate || ''}`;
  }, []);

  // 加载数据
  const loadData = useCallback(async (options: Partial<KlineDataRequest> = {}) => {
    if (!stockCode || stockCode.trim() === '') return;

    // 清理之前的请求
    cleanup();

    // 创建新的AbortController
    abortControllerRef.current = new AbortController();

    const requestKey = generateRequestKey(
      stockCode,
      period,
      options.page || 1,
      options.page_size || pageSize,
      options.start_date || state.dateRange.startDate,
      options.end_date || state.dateRange.endDate
    );

    // 避免重复请求
    if (currentRequestRef.current === requestKey) {
      return;
    }

    currentRequestRef.current = requestKey;

    setState(prev => ({ ...prev, loading: true, error: null }));

    try {
      const request: KlineDataRequest = {
        stock_code: stockCode,
        period: period,
        limit: options.limit || 6000,
        start_date: options.start_date || state.dateRange.startDate || undefined,
        end_date: options.end_date || state.dateRange.endDate || undefined,
        page: options.page || 1,
        page_size: options.page_size || pageSize
      };

      const response: KlineDataResponse = await klineService.getKlineData(request, false);

      // 检查请求是否被取消
      if (abortControllerRef.current?.signal.aborted) {
        return;
      }

      if (response.success && response.data) {
        const newData = response.data.data || [];
        const pagination = response.data.pagination;

        setState(prev => ({
          ...prev,
          data: newData,
          loading: false,
          error: null,
          pagination: pagination ? {
            currentPage: pagination.current_page,
            totalPages: pagination.total_pages,
            totalCount: pagination.total_count,
            pageSize: pagination.page_size
          } : null,
          hasMoreData: pagination ? pagination.current_page < pagination.total_pages : false
        }));
      } else {
        setState(prev => ({
          ...prev,
          loading: false,
          error: response.message || '数据加载失败'
        }));
      }
    } catch (error) {
      if (abortControllerRef.current?.signal.aborted) {
        return;
      }

      console.error('K线数据加载失败:', error);
      setState(prev => ({
        ...prev,
        loading: false,
        error: error instanceof Error ? error.message : '数据加载失败'
      }));
    }
  }, [stockCode, period, pageSize, state.dateRange, cleanup, generateRequestKey]);

  // 加载更多数据
  const loadMoreData = useCallback(async () => {
    if (!state.pagination || !state.hasMoreData || state.loading) {
      return;
    }

    const nextPage = state.pagination.currentPage + 1;
    await loadData({ page: nextPage });
  }, [state.pagination, state.hasMoreData, state.loading, loadData]);

  // 刷新数据
  const refreshData = useCallback(async () => {
    await loadData({ page: 1 });
  }, [loadData]);

  // 设置日期范围
  const setDateRange = useCallback((startDate: string | null, endDate: string | null) => {
    setState(prev => ({
      ...prev,
      dateRange: { startDate, endDate },
      data: [], // 清空数据，重新加载
      pagination: null
    }));
  }, []);

  // 设置周期
  const setPeriod = useCallback((newPeriod: string) => {
    setState(prev => ({
      ...prev,
      data: [], // 清空数据，重新加载
      pagination: null
    }));
  }, []);

  // 清空数据
  const clearData = useCallback(() => {
    setState({
      data: [],
      loading: false,
      error: null,
      pagination: null,
      dateRange: {
        startDate: null,
        endDate: null
      },
      hasMoreData: true
    });
  }, []);

  // 自动加载数据
  useEffect(() => {
    if (autoLoad && stockCode) {
      loadData();
    }
  }, [autoLoad, stockCode, period, state.dateRange.startDate, state.dateRange.endDate]);

  // 清理函数
  useEffect(() => {
    return () => {
      cleanup();
    };
  }, [cleanup]);

  return {
    state,
    loadData,
    loadMoreData,
    refreshData,
    setDateRange,
    setPeriod,
    clearData
  };
};
