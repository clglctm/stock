/**
 * 批量更新Hook
 * ============
 * 
 * 提供批量更新功能的状态管理和API调用，包括：
 * 1. 任务状态管理
 * 2. 进度轮询
 * 3. 错误处理
 * 4. 任务取消
 * 5. 结果处理
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.3
 * 创建时间: 2025-01-15
 */

import { useState, useEffect, useCallback, useRef } from 'react';

interface BatchUpdateProgress {
  task_id: string;
  status: string;
  total_stocks: number;
  processed_stocks: number;
  progress_percentage: number;
  current_stage: string;
  current_stock: string;
  estimated_time_remaining: number;
  formatted_time_remaining: string;
  success_rate: number;
  success_count: number;
  error_count: number;
  data_records_count?: number;
  processing_stats: {
    total_logs: number;
    success_logs: number;
    error_logs: number;
    avg_execution_time: number;
  };
  stage_stats: {
    [key: string]: {
      total_count: number;
      success_count: number;
      error_count: number;
      success_rate: number;
      avg_time: number;
    };
  };
  recent_errors: Array<{
    stock_code: string;
    stage: string;
    message: string;
    execution_time_ms: number;
    created_at: string;
  }>;
  last_update_time: string;
  // 新增：四步骤进度信息
  stage_progress: {
    [key: string]: {
      name: string;
      description: string;
      icon: string;
      order: number;
      progress_percentage: number;
      status: 'pending' | 'active' | 'completed' | 'error';
      processed_stocks: number;
      total_stocks: number;
      success_count: number;
      error_count: number;
      current_stock?: string;
      estimated_time_remaining?: number;
      error_message?: string;
      recent_errors?: Array<{
        stock_code: string;
        message: string;
        timestamp: string;
      }>;
    };
  };
  active_stage?: string;
  // 新增：四阶段模式标识
  is_four_stage_mode?: boolean;
}

interface BatchUpdateConfig {
  forceRefresh: boolean;
  batchSize: number;
}

interface UseBatchUpdateReturn {
  // 状态
  taskId: string | null;
  progress: BatchUpdateProgress | null;
  isRunning: boolean;
  error: string | null;
  
  // 方法
  startBatchUpdate: (forceRefresh: boolean, batchSize: number, dateRange?: { startDate: string; endDate: string }) => Promise<void>;
  cancelBatchUpdate: () => Promise<void>;
  getProgress: () => Promise<void>;
  clearError: () => void;
  reset: () => void;
}

const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

export const useBatchUpdate = (): UseBatchUpdateReturn => {
  // 状态管理
  const [taskId, setTaskId] = useState<string | null>(null);
  const [progress, setProgress] = useState<BatchUpdateProgress | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // 轮询相关
  const pollingIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const isPollingRef = useRef(false);
  
  // 轮询间隔（毫秒）
  const POLLING_INTERVAL = 2000; // 2秒
  
  // 清除轮询
  const clearPolling = useCallback(() => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }
    isPollingRef.current = false;
  }, []);
  
  // 开始轮询
  const startPolling = useCallback((taskId: string) => {
    if (isPollingRef.current) return;
    
    isPollingRef.current = true;
    
    const poll = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/v1/magic-sort/batch-update-progress/${taskId}`);
        const data = await response.json();
        
        if (response.ok && data.success) {
          setProgress(data.data);
          
          // 如果任务完成，停止轮询
          if (data.data.status === 'completed' || 
              data.data.status === 'failed' || 
              data.data.status === 'cancelled') {
            setIsRunning(false);
            clearPolling();
          }
        } else {
          console.error('获取进度失败:', data.message);
        }
      } catch (err) {
        console.error('轮询进度失败:', err);
      }
    };
    
    // 立即执行一次
    poll();
    
    // 设置定时轮询
    pollingIntervalRef.current = setInterval(poll, POLLING_INTERVAL);
  }, [clearPolling]);
  
  // 启动批量更新
  const startBatchUpdate = useCallback(async (forceRefresh: boolean, batchSize: number, dateRange?: { startDate: string; endDate: string }) => {
    try {
      setError(null);
      setIsRunning(true);
      
      // 设置初始进度状态
      setProgress({
        task_id: '',
        status: 'running',
        total_stocks: 0,
        processed_stocks: 0,
        progress_percentage: 0,
        current_stage: 'initializing',
        current_stock: '',
        estimated_time_remaining: 0,
        formatted_time_remaining: '计算中...',
        success_rate: 0,
        success_count: 0,
        error_count: 0,
        data_records_count: 0,
        processing_stats: {
          total_logs: 0,
          success_logs: 0,
          error_logs: 0,
          avg_execution_time: 0
        },
        stage_stats: {},
        recent_errors: [],
        last_update_time: new Date().toISOString(),
        stage_progress: {},
        is_four_stage_mode: true,
        active_stage: undefined
      });
      
      const response = await fetch(`${API_BASE_URL}/api/v1/magic-sort/batch-update-all`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          force_refresh: forceRefresh,
          batch_size: batchSize,
          start_date: dateRange?.startDate,
          end_date: dateRange?.endDate
        })
      });
      
      const data = await response.json();
      
      if (response.ok && data.success) {
        const newTaskId = data.data.task_id;
        setTaskId(newTaskId);
        
        // 开始轮询进度
        startPolling(newTaskId);
        
        console.log('批量更新任务启动成功:', newTaskId);
      } else {
        throw new Error(data.message || '启动批量更新失败');
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '启动批量更新失败';
      setError(errorMessage);
      setIsRunning(false);
      console.error('启动批量更新失败:', err);
    }
  }, [startPolling]);
  
  // 取消批量更新
  const cancelBatchUpdate = useCallback(async () => {
    if (!taskId) {
      throw new Error('没有正在运行的任务');
    }
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/magic-sort/batch-update-cancel/${taskId}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        }
      });
      
      const data = await response.json();
      
      if (response.ok && data.success) {
        setIsRunning(false);
        clearPolling();
        console.log('批量更新任务已取消:', taskId);
      } else {
        throw new Error(data.message || '取消批量更新失败');
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '取消批量更新失败';
      setError(errorMessage);
      console.error('取消批量更新失败:', err);
    }
  }, [taskId, clearPolling]);
  
  // 获取进度
  const getProgress = useCallback(async () => {
    if (!taskId) {
      throw new Error('没有任务ID');
    }
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/magic-sort/batch-update-progress/${taskId}`);
      const data = await response.json();
      
      if (response.ok && data.success) {
        setProgress(data.data);
        return data.data;
      } else {
        throw new Error(data.message || '获取进度失败');
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '获取进度失败';
      setError(errorMessage);
      console.error('获取进度失败:', err);
      throw err;
    }
  }, [taskId]);
  
  // 清除错误
  const clearError = useCallback(() => {
    setError(null);
  }, []);
  
  // 重置状态
  const reset = useCallback(() => {
    setTaskId(null);
    setProgress(null);
    setIsRunning(false);
    setError(null);
    clearPolling();
  }, [clearPolling]);
  
  // 组件卸载时清理
  useEffect(() => {
    return () => {
      clearPolling();
    };
  }, [clearPolling]);
  
  // 监听任务状态变化
  useEffect(() => {
    if (progress) {
      // 如果任务完成或失败，停止轮询
      if (progress.status === 'completed' || 
          progress.status === 'failed' || 
          progress.status === 'cancelled') {
        setIsRunning(false);
        clearPolling();
      }
    }
  }, [progress, clearPolling]);
  
  // 错误处理
  useEffect(() => {
    if (error) {
      console.error('批量更新错误:', error);
    }
  }, [error]);
  
  return {
    // 状态
    taskId,
    progress,
    isRunning,
    error,
    
    // 方法
    startBatchUpdate,
    cancelBatchUpdate,
    getProgress,
    clearError,
    reset
  };
};

export default useBatchUpdate;
