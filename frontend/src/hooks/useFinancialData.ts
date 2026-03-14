import { useState, useCallback } from 'react';
import { useFinancialData } from './useAppState';
import { financialService, FinancialDataRequest } from '../services/financialService';

// 财务数据 Hook
export const useFinancialDataHook = () => {
  const {
    financialData,
    loading,
    error,
    setFinancialData,
    setLoading,
    setError,
  } = useFinancialData();

  const [isValidating, setIsValidating] = useState(false);
  const [progress, setProgress] = useState(0);
  const [quality, setQuality] = useState<any>(null);

  // 获取财务数据
  const fetchFinancialData = useCallback(async (request: FinancialDataRequest) => {
    try {
      setLoading(true);
      setError(null);
      setIsValidating(true);
      setProgress(0);

      // 验证股票代码
      if (request.stock_code && !financialService.validateStockCode(request.stock_code)) {
        throw new Error('股票代码格式不正确，请输入6位数字');
      }

      setProgress(20);

      // 调用API
      const response = await financialService.getFinancialData(request);

      setProgress(60);

      if (response.success && response.data) {
        // 设置财务数据
        setFinancialData(response.data);
        
        // 获取数据质量信息
        try {
          const qualityResponse = await financialService.getDataQuality(request.stock_code);
          if (qualityResponse.success && qualityResponse.data) {
            setQuality(qualityResponse.data);
          }
        } catch (qualityError) {
        }

        setProgress(100);
        return response.data;
      } else {
        throw new Error(response.message || '获取财务数据失败');
      }
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '获取财务数据失败';
      setError(errorMessage);
      console.error('财务数据获取错误:', error);
      throw error;
    } finally {
      setLoading(false);
      setIsValidating(false);
      setTimeout(() => setProgress(0), 1000); // 延迟重置进度
    }
  }, [setFinancialData, setLoading, setError]);

  // 批量获取财务数据
  const fetchBatchFinancialData = useCallback(async (stockCodes: string[], dataSource: string = 'alpha_vantage') => {
    try {
      setLoading(true);
      setError(null);
      setProgress(0);

      const response = await financialService.getBatchFinancialData(stockCodes, dataSource);

      setProgress(100);

      if (response.success && response.data) {
        return response.data;
      } else {
        throw new Error(response.message || '批量获取财务数据失败');
      }
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '批量获取财务数据失败';
      setError(errorMessage);
      console.error('批量财务数据获取错误:', error);
      throw error;
    } finally {
      setLoading(false);
      setTimeout(() => setProgress(0), 1000);
    }
  }, [setLoading, setError]);

  // 获取数据质量信息
  const fetchDataQuality = useCallback(async (stockCode: string) => {
    try {
      const response = await financialService.getDataQuality(stockCode);
      
      if (response.success && response.data) {
        setQuality(response.data);
        return response.data;
      } else {
        throw new Error(response.message || '获取数据质量信息失败');
      }
    } catch (error) {
      console.error('获取数据质量信息错误:', error);
      throw error;
    }
  }, []);

  // 获取数据源状态
  const fetchDataSourceStatus = useCallback(async () => {
    try {
      const response = await financialService.getDataSourceStatus();
      
      if (response.success && response.data) {
        return response.data;
      } else {
        throw new Error(response.message || '获取数据源状态失败');
      }
    } catch (error) {
      console.error('获取数据源状态错误:', error);
      throw error;
    }
  }, []);

  // 计算排序
  const calculateRankings = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      setProgress(0);

      const response = await financialService.calculateRankings();

      setProgress(100);

      if (response.success && response.data) {
        return response.data;
      } else {
        throw new Error(response.message || '计算排序失败');
      }
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '计算排序失败';
      setError(errorMessage);
      console.error('计算排序错误:', error);
      throw error;
    } finally {
      setLoading(false);
      setTimeout(() => setProgress(0), 1000);
    }
  }, [setLoading, setError]);

  // 获取财务数据摘要
  const getFinancialSummary = useCallback(() => {
    if (!financialData) return null;
    
    return {
      hasData: !!financialData,
      dataQuality: quality?.data_quality_score || financialData?.data_quality_score || 0,
      dataSource: quality?.data_source || financialData?.data_source || 'unknown',
      lastUpdated: quality?.last_updated || financialData?.updated_at,
      completeness: quality?.completeness || 0
    };
  }, [financialData, quality]);

  // 验证股票代码
  const validateStockCode = useCallback((code: string): boolean => {
    return financialService.validateStockCode(code);
  }, []);

  // 重置财务数据
  const resetFinancialData = useCallback(() => {
    setFinancialData(null);
    setError(null);
    setQuality(null);
    setProgress(0);
  }, [setFinancialData, setError]);

  // 刷新财务数据
  const refreshFinancialData = useCallback(async (stockCode: string, stockName?: string) => {
    if (!stockCode) return;
    
    try {
      await fetchFinancialData({
        stock_code: stockCode,
        stock_name: stockName || '',
        data_source: 'alpha_vantage'
      });
    } catch (error) {
      console.error('刷新财务数据失败:', error);
    }
  }, [fetchFinancialData]);

  return {
    // 状态
    financialData,
    loading,
    error,
    isValidating,
    progress,
    quality,
    
    // 计算属性
    hasFinancialData: !!financialData,
    financialSummary: getFinancialSummary(),
    
    // 方法
    fetchFinancialData,
    fetchBatchFinancialData,
    fetchDataQuality,
    fetchDataSourceStatus,
    calculateRankings,
    validateStockCode,
    resetFinancialData,
    refreshFinancialData,
  };
};