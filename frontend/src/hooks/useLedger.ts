import { useState, useCallback } from 'react';
import { ledgerService, LedgerQueryParams, LedgerResponse, LedgerStatistics } from '../services/ledgerService';

// 台账查询 Hook
export const useLedgerHook = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<{
    magicSort: LedgerResponse;
    roc: LedgerResponse;
    roe: LedgerResponse;
  } | null>(null);

  // 获取台账数据
  const fetchLedgerData = useCallback(async (params: LedgerQueryParams = {}) => {
    try {
      setLoading(true);
      setError(null);

      const result = await ledgerService.getAllLedgers(params);
      setData(result);
      return result;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '获取台账数据失败';
      setError(errorMessage);
      console.error('台账数据获取错误:', error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  // 获取特定台账数据
  const fetchSpecificLedger = useCallback(async (
    type: 'magicSort' | 'roc' | 'roe',
    params: LedgerQueryParams = {},
  ) => {
    try {
      setLoading(true);
      setError(null);

      let result: LedgerResponse;
      
      switch (type) {
        case 'magicSort':
          result = await ledgerService.getMagicSortLedger(params);
          break;
        case 'roc':
          result = await ledgerService.getROCLedger(params);
          break;
        case 'roe':
          result = await ledgerService.getROELedger(params);
          break;
      }

      return result;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '获取台账数据失败';
      setError(errorMessage);
      console.error('台账数据获取错误:', error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  // 搜索股票
  const searchStock = useCallback(async (
    query: string,
    type: 'magicSort' | 'roc' | 'roe' = 'magicSort',
  ) => {
    try {
      setLoading(true);
      setError(null);

      const results = await ledgerService.searchStock(query, type);
      return results;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '搜索股票失败';
      setError(errorMessage);
      console.error('股票搜索错误:', error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  // 获取统计信息
  const getStatistics = useCallback((type: 'magicSort' | 'roc' | 'roe'): LedgerStatistics | null => {
    if (!data) return null;
    
    const ledgerData = data[type];
    if (!ledgerData.success) return null;
    
    return ledgerService.getLedgerStatistics(ledgerData.data);
  }, [data]);

  // 导出台账数据
  const exportLedgerData = useCallback((type: 'magicSort' | 'roc' | 'roe', filename?: string) => {
    if (!data) return;
    
    const ledgerData = data[type];
    if (!ledgerData.success) return;
    
    ledgerService.downloadLedgerData(ledgerData.data, type, filename);
  }, [data]);

  // 刷新台账数据
  const refreshLedgerData = useCallback(async (params: LedgerQueryParams = {}) => {
    return await fetchLedgerData(params);
  }, [fetchLedgerData]);

  // 重置台账数据
  const resetLedgerData = useCallback(() => {
    setData(null);
    setError(null);
  }, []);

  return {
    // 状态
    data,
    loading,
    error,
    
    // 计算属性
    hasData: !!data,
    magicSortData: data?.magicSort.data || [],
    rocData: data?.roc.data || [],
    roeData: data?.roe.data || [],
    magicSortStats: getStatistics('magicSort'),
    rocStats: getStatistics('roc'),
    roeStats: getStatistics('roe'),
    
    // 方法
    fetchLedgerData,
    fetchSpecificLedger,
    searchStock,
    exportLedgerData,
    refreshLedgerData,
    resetLedgerData,
  };
};
