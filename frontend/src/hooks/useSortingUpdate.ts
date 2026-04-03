/**
 * 排序更新专用Hook
 * ================
 * 
 * 专门管理排序表的批量更新状态和进度，
 * 与K线更新完全独立。
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import {
  MagicSortSortingUpdateRequest,
  SortingUpdateProgress,
  magicSortSortingUpdateService
} from '../services/magicSortSortingUpdateService';

export interface UseSortingUpdateReturn {
  // 状态
  taskId: string | null;
  progress: SortingUpdateProgress | null;
  isRunning: boolean;
  error: string | null;
  
  // 方法
  startSortingUpdate: (forceRefresh?: boolean) => Promise<void>;
  cancelSortingUpdate: () => Promise<void>;
  getProgress: (taskId: string) => Promise<void>;
  clearError: () => void;
  reset: () => void;
}

export interface UseSortingUpdateOptions {
  progressInterval?: number; // 进度查询间隔，毫秒
  maxRetries?: number; // 最大重试次数
  retryDelay?: number; // 重试延迟，毫秒
  autoCleanupDelay?: number; // 自动清理延迟，毫秒
}

export const useSortingUpdate = (
  options: UseSortingUpdateOptions = {}
): UseSortingUpdateReturn => {
  const {
    progressInterval = 2000,
    maxRetries = 5,
    retryDelay = 1000,
    autoCleanupDelay = 30000
  } = options;

  // 状态管理
  const [taskId, setTaskId] = useState<string | null>(null);
  const [progress, setProgress] = useState<SortingUpdateProgress | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Refs for timers and cleanup
  const progressTimerRef = useRef<NodeJS.Timeout | null>(null);
  const cleanupTimerRef = useRef<NodeJS.Timeout | null>(null);

  // 清理定时器
  const clearTimers = useCallback(() => {
    if (progressTimerRef.current) {
      clearInterval(progressTimerRef.current);
      progressTimerRef.current = null;
    }
    if (cleanupTimerRef.current) {
      clearTimeout(cleanupTimerRef.current);
      cleanupTimerRef.current = null;
    }
  }, []);

  // 查询进度
  const queryProgress = useCallback(async (currentTaskId: string) => {
    try {
      const result = await magicSortSortingUpdateService.getSortingUpdateProgress(currentTaskId);
      
      if (result.success && result.data) {
        setProgress(result.data);
        
        // 如果任务完成或失败，停止查询
        if (result.data.status === 'completed' || 
            result.data.status === 'failed' || 
            result.data.status === 'cancelled') {
          clearTimers();
          setIsRunning(false);
          
          // 设置自动清理定时器
          cleanupTimerRef.current = setTimeout(() => {
            reset();
          }, autoCleanupDelay);
        }
      } else {
        console.error('查询排序更新进度失败:', result.error);
      }
    } catch (err) {
      console.error('查询排序更新进度异常:', err);
    }
  }, [clearTimers, autoCleanupDelay]);

  // 重置状态
  const reset = useCallback(() => {
    setTaskId(null);
    setProgress(null);
    setIsRunning(false);
    setError(null);
    clearTimers();
  }, [clearTimers]);

  // 启动排序更新
  const startSortingUpdate = useCallback(async (forceRefresh: boolean = false) => {
    try {
      // 重置状态
      reset();
      setError(null);
      setIsRunning(true);

      // 启动任务
      const result = await magicSortSortingUpdateService.startSortingBatchUpdate({
        force_refresh: forceRefresh,
        recalculate_all: true
      });

      if (result.success && result.data) {
        const newTaskId = result.data.task_id;
        setTaskId(newTaskId);
        
        console.log('排序批量更新任务启动成功:', newTaskId);
        
        // 开始查询进度
        progressTimerRef.current = setInterval(() => {
          queryProgress(newTaskId);
        }, progressInterval);
        
        // 立即查询一次进度
        queryProgress(newTaskId);
      } else {
        const errorMsg = typeof result.error === 'string' ? result.error : (result.error as any)?.message || '启动排序批量更新失败'; throw new Error(errorMsg);
      }
    } catch (err) {
      console.error('启动排序批量更新失败:', err);
      setError(err instanceof Error ? err.message : '启动排序批量更新失败');
      setIsRunning(false);
      setTaskId(null);
    }
  }, [reset, progressInterval, queryProgress]);

  // 取消任务
  const cancelSortingUpdate = useCallback(async () => {
    if (!taskId) return;

    try {
      const result = await magicSortSortingUpdateService.cancelSortingUpdateTask(taskId);
      
      if (result.success) {
        console.log('排序批量更新任务取消成功');
        clearTimers();
        setIsRunning(false);
        
        // 设置自动清理定时器
        cleanupTimerRef.current = setTimeout(() => {
          reset();
        }, autoCleanupDelay);
      } else {
        const errorMsg = typeof result.error === 'string' ? result.error : (result.error as any)?.message || '取消任务失败'; throw new Error(errorMsg);
      }
    } catch (err) {
      console.error('取消排序批量更新任务失败:', err);
      setError(err instanceof Error ? err.message : '取消任务失败');
    }
  }, [taskId, clearTimers, autoCleanupDelay, reset]);

  // 手动获取进度
  const getProgress = useCallback(async (taskIdParam: string) => {
    try {
      const result = await magicSortSortingUpdateService.getSortingUpdateProgress(taskIdParam);
      
      if (result.success && result.data) {
        setProgress(result.data);
        
        // 更新任务状态
        if (result.data.status === 'completed' || 
            result.data.status === 'failed' || 
            result.data.status === 'cancelled') {
          setIsRunning(false);
        }
      } else {
        const errorMsg = typeof result.error === 'string' ? result.error : (result.error as any)?.message || '获取进度失败'; throw new Error(errorMsg);
      }
    } catch (err) {
      console.error('获取排序更新进度失败:', err);
      setError(err instanceof Error ? err.message : '获取进度失败');
    }
  }, []);

  // 清除错误
  const clearError = useCallback(() => {
    setError(null);
  }, []);

  // 组件卸载时清理
  useEffect(() => {
    return () => {
      clearTimers();
    };
  }, [clearTimers]);

  // 监听错误
  useEffect(() => {
    if (error) {
      console.error('排序更新错误:', error);
    }
  }, [error]);

  return {
    // 状态
    taskId,
    progress,
    isRunning,
    error,
    
    // 方法
    startSortingUpdate,
    cancelSortingUpdate,
    getProgress,
    clearError,
    reset
  };
};

export default useSortingUpdate;

// 导出排序结果类型定义
export interface SortingUpdateResult {
  taskId: string;
  stageResults: {
    dataUpdate: StageResult;
    rocCalculation: StageResult;
    roeCalculation: StageResult;
    magicSortUpdate: StageResult;
  };
  overallStats: OverallStats;
}

export interface StageResult {
  stageName: string;
  status: 'completed' | 'failed' | 'running' | 'pending';
  processedStocks: number;
  successCount: number;
  errorCount: number;
  executionTime: number;
  errors: Array<{
    stockCode: string;
    reason: string;
    timestamp: string;
  }>;
}

export interface OverallStats {
  successCount: number;
  errorCount: number;
  executionTime: number;
  dataQualityScore?: number;
}
