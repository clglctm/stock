/**
 * 神奇排序批量更新Hook
 * ===================
 *
 * 专门用于神奇排序批量更新的React Hook：
 * 1. 管理批量更新状态
 * 2. 处理进度查询
 * 3. 错误处理
 * 4. 自动重试机制
 *
 * 特点：
 * - 实时进度更新
 * - 自动错误重试
 * - 状态管理
 * - 内存清理
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import {
  magicSortBatchUpdateService,
  MagicSortBatchUpdateProgress,
} from '../services/magicSortBatchUpdateService';

// Hook返回接口
export interface UseMagicSortBatchUpdateReturn {
  // 状态
  taskId: string | null;
  progress: MagicSortBatchUpdateProgress | null;
  isRunning: boolean;
  error: string | null;

  // 方法
  startMagicSortBatchUpdate: (forceRefresh?: boolean) => Promise<void>;
  cancelTask: () => Promise<void>;
  clearError: () => void;
  reset: () => void;
}

// Hook配置选项
interface UseMagicSortBatchUpdateOptions {
  // 进度查询间隔（毫秒）
  progressInterval?: number;
  // 最大重试次数
  maxRetries?: number;
  // 重试延迟（毫秒）
  retryDelay?: number;
  // 自动清理时间（毫秒）
  autoCleanupDelay?: number;
}

export const useMagicSortBatchUpdate = (
  options: UseMagicSortBatchUpdateOptions = {}
): UseMagicSortBatchUpdateReturn => {
  const {
    progressInterval = 2000, // 2秒查询一次进度
    maxRetries = 3,
    retryDelay = 1000,
    autoCleanupDelay = 30000, // 30秒后自动清理
  } = options;

  // 状态管理
  const [taskId, setTaskId] = useState<string | null>(null);
  const [progress, setProgress] = useState<MagicSortBatchUpdateProgress | null>(
    null
  );
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 引用管理
  const progressTimerRef = useRef<NodeJS.Timeout | null>(null);
  const retryCountRef = useRef(0);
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

  // 重置状态
  const reset = useCallback(() => {
    clearTimers();
    setTaskId(null);
    setProgress(null);
    setIsRunning(false);
    setError(null);
    retryCountRef.current = 0;
  }, [clearTimers]);

  // 清除错误
  const clearError = useCallback(() => {
    setError(null);
  }, []);

  // 查询进度
  const queryProgress = useCallback(
    async (currentTaskId: string) => {
      try {
        const result =
          await magicSortBatchUpdateService.getProgress(currentTaskId);

        if (result.success && result.data) {
          setProgress(result.data);

          // 如果任务完成或失败，停止查询
          if (
            ['completed', 'failed', 'cancelled'].includes(result.data.status)
          ) {
            clearTimers();
            setIsRunning(false);

            // 设置自动清理定时器
            cleanupTimerRef.current = setTimeout(() => {
              reset();
            }, autoCleanupDelay);
          }

          // 重置重试计数
          retryCountRef.current = 0;
        } else {
          const errorMsg =
            typeof result.error === 'string'
              ? result.error
              : (result.error as any)?.message || '获取进度失败';
          throw new Error(errorMsg);
        }
      } catch (err) {
        console.error('查询进度失败:', err);

        // 重试机制
        if (retryCountRef.current < maxRetries) {
          retryCountRef.current++;
          console.log(`进度查询重试 ${retryCountRef.current}/${maxRetries}`);

          setTimeout(() => {
            queryProgress(currentTaskId);
          }, retryDelay);
        } else {
          console.error('进度查询重试次数已达上限');
          setError('无法获取更新进度，请刷新页面查看状态');
          clearTimers();
          setIsRunning(false);
        }
      }
    },
    [clearTimers, maxRetries, retryDelay, autoCleanupDelay, reset]
  );

  // 启动批量更新
  const startMagicSortBatchUpdate = useCallback(
    async (forceRefresh: boolean = false) => {
      try {
        // 重置状态
        reset();
        setError(null);
        setIsRunning(true);

        // 启动任务
        const result = await magicSortBatchUpdateService.startBatchUpdate({
          force_refresh: forceRefresh,
        });

        if (result.success && result.data) {
          const newTaskId = result.data.task_id;
          setTaskId(newTaskId);

          console.log('神奇排序批量更新任务启动成功:', newTaskId);

          // 开始查询进度
          progressTimerRef.current = setInterval(() => {
            queryProgress(newTaskId);
          }, progressInterval);

          // 立即查询一次进度
          queryProgress(newTaskId);
        } else {
          const errorMsg =
            typeof result.error === 'string'
              ? result.error
              : (result.error as any)?.message || '启动批量更新失败';
          throw new Error(errorMsg);
        }
      } catch (err) {
        console.error('启动神奇排序批量更新失败:', err);
        setError(err instanceof Error ? err.message : '启动批量更新失败');
        setIsRunning(false);
        setTaskId(null);
      }
    },
    [reset, progressInterval, queryProgress]
  );

  // 取消任务
  const cancelTask = useCallback(async () => {
    if (!taskId) return;

    try {
      const result = await magicSortBatchUpdateService.cancelTask(taskId);

      if (result.success) {
        console.log('神奇排序批量更新任务取消成功');
        clearTimers();
        setIsRunning(false);

        // 设置自动清理定时器
        cleanupTimerRef.current = setTimeout(() => {
          reset();
        }, autoCleanupDelay);
      } else {
        const errorMsg =
          typeof result.error === 'string'
            ? result.error
            : (result.error as any)?.message || '取消任务失败';
        throw new Error(errorMsg);
      }
    } catch (err) {
      console.error('取消神奇排序批量更新任务失败:', err);
      setError(err instanceof Error ? err.message : '取消任务失败');
    }
  }, [taskId, clearTimers, autoCleanupDelay, reset]);

  // 组件卸载时清理
  useEffect(() => {
    return () => {
      clearTimers();
    };
  }, [clearTimers]);

  // 监听任务ID变化，自动开始进度查询
  useEffect(() => {
    if (taskId && isRunning && !progressTimerRef.current) {
      progressTimerRef.current = setInterval(() => {
        queryProgress(taskId);
      }, progressInterval);
    }
  }, [taskId, isRunning, progressInterval, queryProgress]);

  // 调试信息
  useEffect(() => {
    if ('development' === 'development') {
      console.log('useMagicSortBatchUpdate状态:', {
        taskId,
        isRunning,
        error,
        progress: progress
          ? {
              status: progress.status,
              progress_percentage: progress.progress_percentage,
              active_stage: progress.active_stage,
            }
          : null,
      });
    }
  }, [taskId, isRunning, error, progress]);

  return {
    // 状态
    taskId,
    progress,
    isRunning,
    error,

    // 方法
    startMagicSortBatchUpdate,
    cancelTask,
    clearError,
    reset,
  };
};

export default useMagicSortBatchUpdate;
