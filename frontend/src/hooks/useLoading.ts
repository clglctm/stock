import { useState, useCallback } from 'react';

// 加载状态 Hook
export const useLoading = (initialState: boolean = false) => {
  const [loading, setLoading] = useState(initialState);

  const startLoading = useCallback(() => {
    setLoading(true);
  }, []);

  const stopLoading = useCallback(() => {
    setLoading(false);
  }, []);

  const toggleLoading = useCallback(() => {
    setLoading(prev => !prev);
  }, []);

  const withLoading = useCallback(async <T>(
    asyncFunction: () => Promise<T>,
    onError?: (error: any) => void,
  ): Promise<T | undefined> => {
    try {
      startLoading();
      const result = await asyncFunction();
      return result;
    } catch (error) {
      if (onError) {
        onError(error);
      }
      throw error;
    } finally {
      stopLoading();
    }
  }, [startLoading, stopLoading]);

  return {
    loading,
    startLoading,
    stopLoading,
    toggleLoading,
    withLoading,
  };
};

// 多状态加载 Hook
export const useMultiLoading = () => {
  const [loadingStates, setLoadingStates] = useState<Record<string, boolean>>({});

  const setLoading = useCallback((key: string, loading: boolean) => {
    setLoadingStates(prev => ({
      ...prev,
      [key]: loading,
    }));
  }, []);

  const startLoading = useCallback((key: string) => {
    setLoading(key, true);
  }, [setLoading]);

  const stopLoading = useCallback((key: string) => {
    setLoading(key, false);
  }, [setLoading]);

  const isLoading = useCallback((key: string) => {
    return loadingStates[key] || false;
  }, [loadingStates]);

  const isAnyLoading = useCallback(() => {
    return Object.values(loadingStates).some(loading => loading);
  }, [loadingStates]);

  const clearLoading = useCallback(() => {
    setLoadingStates({});
  }, []);

  return {
    loadingStates,
    setLoading,
    startLoading,
    stopLoading,
    isLoading,
    isAnyLoading,
    clearLoading,
  };
};

// 进度加载 Hook
export const useProgress = (initialProgress: number = 0) => {
  const [progress, setProgress] = useState(initialProgress);
  const [isComplete, setIsComplete] = useState(false);

  const updateProgress = useCallback((newProgress: number) => {
    const clampedProgress = Math.min(100, Math.max(0, newProgress));
    setProgress(clampedProgress);
    setIsComplete(clampedProgress >= 100);
  }, []);

  const incrementProgress = useCallback((increment: number = 1) => {
    setProgress(prev => {
      const newProgress = Math.min(100, prev + increment);
      setIsComplete(newProgress >= 100);
      return newProgress;
    });
  }, []);

  const resetProgress = useCallback(() => {
    setProgress(0);
    setIsComplete(false);
  }, []);

  const completeProgress = useCallback(() => {
    setProgress(100);
    setIsComplete(true);
  }, []);

  return {
    progress,
    isComplete,
    updateProgress,
    incrementProgress,
    resetProgress,
    completeProgress,
  };
};

// 延迟加载 Hook
export const useDelayedLoading = (delay: number = 300) => {
  const [loading, setLoading] = useState(false);
  const [showLoading, setShowLoading] = useState(false);

  const startLoading = useCallback(() => {
    setLoading(true);
    
    const timer = setTimeout(() => {
      setShowLoading(true);
    }, delay);

    return () => clearTimeout(timer);
  }, [delay]);

  const stopLoading = useCallback(() => {
    setLoading(false);
    setShowLoading(false);
  }, []);

  const withDelayedLoading = useCallback(async <T>(
    asyncFunction: () => Promise<T>,
    onError?: (error: any) => void,
  ): Promise<T | undefined> => {
    const cleanup = startLoading();
    
    try {
      const result = await asyncFunction();
      return result;
    } catch (error) {
      if (onError) {
        onError(error);
      }
      throw error;
    } finally {
      cleanup();
      stopLoading();
    }
  }, [startLoading, stopLoading]);

  return {
    loading,
    showLoading,
    startLoading,
    stopLoading,
    withDelayedLoading,
  };
};

// 重试加载 Hook
export const useRetryLoading = (maxRetries: number = 3) => {
  const [loading, setLoading] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const [error, setError] = useState<any>(null);

  const executeWithRetry = useCallback(async <T>(
    asyncFunction: () => Promise<T>,
    onRetry?: (attempt: number) => void,
  ): Promise<T | undefined> => {
    setLoading(true);
    setError(null);

    for (let attempt = 0; attempt < maxRetries; attempt++) {
      try {
        setRetryCount(attempt);
        if (onRetry) {
          onRetry(attempt);
        }
        
        const result = await asyncFunction();
        setRetryCount(0);
        return result;
      } catch (error) {
        setError(error);
        
        if (attempt < maxRetries - 1) {
          // 指数退避延迟
          const delay = Math.min(1000 * Math.pow(2, attempt), 5000);
          await new Promise(resolve => setTimeout(resolve, delay));
        }
      }
    }

    setLoading(false);
    throw error;
  }, [maxRetries]);

  const resetRetry = useCallback(() => {
    setRetryCount(0);
    setError(null);
  }, []);

  return {
    loading,
    retryCount,
    error,
    executeWithRetry,
    resetRetry,
    canRetry: retryCount < maxRetries,
  };
};

// 批量加载 Hook
export const useBatchLoading = () => {
  const [loadingStates, setLoadingStates] = useState<Record<string, boolean>>({});
  const [completedTasks, setCompletedTasks] = useState<Set<string>>(new Set());
  const [failedTasks, setFailedTasks] = useState<Set<string>>(new Set());

  const startTask = useCallback((taskId: string) => {
    setLoadingStates(prev => ({
      ...prev,
      [taskId]: true,
    }));
    setCompletedTasks(prev => {
      const newSet = new Set(prev);
      newSet.delete(taskId);
      return newSet;
    });
    setFailedTasks(prev => {
      const newSet = new Set(prev);
      newSet.delete(taskId);
      return newSet;
    });
  }, []);

  const completeTask = useCallback((taskId: string) => {
    setLoadingStates(prev => ({
      ...prev,
      [taskId]: false,
    }));
    setCompletedTasks(prev => new Set(prev).add(taskId));
  }, []);

  const failTask = useCallback((taskId: string) => {
    setLoadingStates(prev => ({
      ...prev,
      [taskId]: false,
    }));
    setFailedTasks(prev => new Set(prev).add(taskId));
  }, []);

  const isTaskLoading = useCallback((taskId: string) => {
    return loadingStates[taskId] || false;
  }, [loadingStates]);

  const isTaskCompleted = useCallback((taskId: string) => {
    return completedTasks.has(taskId);
  }, [completedTasks]);

  const isTaskFailed = useCallback((taskId: string) => {
    return failedTasks.has(taskId);
  }, [failedTasks]);

  const getTaskStatus = useCallback((taskId: string) => {
    if (isTaskLoading(taskId)) return 'loading';
    if (isTaskCompleted(taskId)) return 'completed';
    if (isTaskFailed(taskId)) return 'failed';
    return 'idle';
  }, [isTaskLoading, isTaskCompleted, isTaskFailed]);

  const getOverallProgress = useCallback(() => {
    const totalTasks = Object.keys(loadingStates).length;
    const completedCount = completedTasks.size;
    const failedCount = failedTasks.size;
    
    if (totalTasks === 0) return 0;
    
    return Math.round(((completedCount + failedCount) / totalTasks) * 100);
  }, [loadingStates, completedTasks, failedTasks]);

  const resetBatch = useCallback(() => {
    setLoadingStates({});
    setCompletedTasks(new Set());
    setFailedTasks(new Set());
  }, []);

  return {
    loadingStates,
    completedTasks,
    failedTasks,
    startTask,
    completeTask,
    failTask,
    isTaskLoading,
    isTaskCompleted,
    isTaskFailed,
    getTaskStatus,
    getOverallProgress,
    resetBatch,
  };
};
