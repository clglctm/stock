/**
 * 定时器管理器Hook
 * ================
 * 
 * 统一管理所有定时器，自动清理机制，防止定时器泄漏
 * 解决定时器内存泄漏问题
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { useCallback, useRef, useEffect, useState } from 'react';

// 定时器类型枚举
export enum TimerType {
  TIMEOUT = 'timeout',
  INTERVAL = 'interval',
  ANIMATION_FRAME = 'animation_frame'
}

// 定时器信息接口
interface TimerInfo {
  id: number;
  type: TimerType;
  callback: () => void;
  delay?: number;
  startTime: number;
  cleanup: () => void;
}

// 定时器管理器Hook返回值接口
interface UseTimerManagerReturn {
  setTimeout: (callback: () => void, delay: number) => string;
  setInterval: (callback: () => void, delay: number) => string;
  requestAnimationFrame: (callback: () => void) => string;
  clearTimer: (key: string) => void;
  clearAllTimers: () => void;
  getActiveTimers: () => string[];
  getTimerInfo: (key: string) => TimerInfo | undefined;
  pauseTimer: (key: string) => boolean;
  resumeTimer: (key: string) => boolean;
}

/**
 * 定时器管理器Hook
 * 提供统一的定时器管理，自动清理机制
 */
export const useTimerManager = (): UseTimerManagerReturn => {
  // 存储定时器的Map，key为唯一标识符
  const timersRef = useRef<Map<string, TimerInfo>>(new Map());
  
  /**
   * 设置超时定时器
   */
  const setTimeout = useCallback((callback: () => void, delay: number): string => {
    const key = `timeout_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    const timerId = window.setTimeout(() => {
      callback();
      timersRef.current.delete(key);
    }, delay);
    
    // 创建清理函数
    const cleanup = () => {
      window.clearTimeout(timerId);
    };
    
    // 存储定时器信息
    const timerInfo: TimerInfo = {
      id: timerId,
      type: TimerType.TIMEOUT,
      callback,
      delay,
      startTime: Date.now(),
      cleanup
    };
    
    timersRef.current.set(key, timerInfo);
    
    return key;
  }, []);
  
  /**
   * 设置间隔定时器
   */
  const setInterval = useCallback((callback: () => void, delay: number): string => {
    const key = `interval_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    const timerId = window.setInterval(callback, delay);
    
    // 创建清理函数
    const cleanup = () => {
      window.clearInterval(timerId);
    };
    
    // 存储定时器信息
    const timerInfo: TimerInfo = {
      id: timerId,
      type: TimerType.INTERVAL,
      callback,
      delay,
      startTime: Date.now(),
      cleanup
    };
    
    timersRef.current.set(key, timerInfo);
    
    return key;
  }, []);
  
  /**
   * 请求动画帧
   */
  const requestAnimationFrame = useCallback((callback: () => void): string => {
    const key = `raf_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    const timerId = window.requestAnimationFrame(() => {
      callback();
      timersRef.current.delete(key);
    });
    
    // 创建清理函数
    const cleanup = () => {
      window.cancelAnimationFrame(timerId);
    };
    
    // 存储定时器信息
    const timerInfo: TimerInfo = {
      id: timerId,
      type: TimerType.ANIMATION_FRAME,
      callback,
      startTime: Date.now(),
      cleanup
    };
    
    timersRef.current.set(key, timerInfo);
    
    return key;
  }, []);
  
  /**
   * 清除指定定时器
   */
  const clearTimer = useCallback((key: string): void => {
    const timerInfo = timersRef.current.get(key);
    if (timerInfo) {
      timerInfo.cleanup();
      timersRef.current.delete(key);
    }
  }, []);
  
  /**
   * 清除所有定时器
   */
  const clearAllTimers = useCallback((): void => {
    timersRef.current.forEach((timerInfo) => {
      timerInfo.cleanup();
    });
    timersRef.current.clear();
  }, []);
  
  /**
   * 获取活跃的定时器列表
   */
  const getActiveTimers = useCallback((): string[] => {
    return Array.from(timersRef.current.keys());
  }, []);
  
  /**
   * 获取指定定时器的信息
   */
  const getTimerInfo = useCallback((key: string): TimerInfo | undefined => {
    return timersRef.current.get(key);
  }, []);
  
  /**
   * 暂停定时器（仅适用于间隔定时器）
   */
  const pauseTimer = useCallback((key: string): boolean => {
    const timerInfo = timersRef.current.get(key);
    if (timerInfo && timerInfo.type === TimerType.INTERVAL) {
      timerInfo.cleanup();
      return true;
    }
    return false;
  }, []);
  
  /**
   * 恢复定时器（仅适用于间隔定时器）
   */
  const resumeTimer = useCallback((key: string): boolean => {
    const timerInfo = timersRef.current.get(key);
    if (timerInfo && timerInfo.type === TimerType.INTERVAL) {
      const newTimerId = window.setInterval(timerInfo.callback, timerInfo.delay);
      timerInfo.id = newTimerId;
      timerInfo.cleanup = () => window.clearInterval(newTimerId);
      return true;
    }
    return false;
  }, []);
  
  // 组件卸载时自动清理所有定时器
  useEffect(() => {
    return () => {
      clearAllTimers();
    };
  }, [clearAllTimers]);
  
  return {
    setTimeout,
    setInterval,
    requestAnimationFrame,
    clearTimer,
    clearAllTimers,
    getActiveTimers,
    getTimerInfo,
    pauseTimer,
    resumeTimer
  };
};

/**
 * 便捷的超时Hook
 */
export const useTimeout = (
  callback: () => void,
  delay: number | null
): void => {
  const { setTimeout: setTimer, clearTimer } = useTimerManager();
  const keyRef = useRef<string | null>(null);
  
  useEffect(() => {
    if (delay === null) return;
    
    // 清除之前的定时器
    if (keyRef.current) {
      clearTimer(keyRef.current);
    }
    
    // 设置新的定时器
    keyRef.current = setTimer(callback, delay);
    
    // 清理函数
    return () => {
      if (keyRef.current) {
        clearTimer(keyRef.current);
        keyRef.current = null;
      }
    };
  }, [callback, delay, setTimer, clearTimer]);
};

/**
 * 便捷的间隔Hook
 */
export const useInterval = (
  callback: () => void,
  delay: number | null
): void => {
  const { setInterval: setTimer, clearTimer } = useTimerManager();
  const keyRef = useRef<string | null>(null);
  
  useEffect(() => {
    if (delay === null) return;
    
    // 清除之前的定时器
    if (keyRef.current) {
      clearTimer(keyRef.current);
    }
    
    // 设置新的定时器
    keyRef.current = setTimer(callback, delay);
    
    // 清理函数
    return () => {
      if (keyRef.current) {
        clearTimer(keyRef.current);
        keyRef.current = null;
      }
    };
  }, [callback, delay, setTimer, clearTimer]);
};

/**
 * 便捷的动画帧Hook
 */
export const useAnimationFrame = (
  callback: () => void,
  enabled: boolean = true
): void => {
  const { requestAnimationFrame: requestFrame, clearTimer } = useTimerManager();
  const keyRef = useRef<string | null>(null);
  
  useEffect(() => {
    if (!enabled) return;
    
    // 清除之前的动画帧
    if (keyRef.current) {
      clearTimer(keyRef.current);
    }
    
    // 请求新的动画帧
    keyRef.current = requestFrame(callback);
    
    // 清理函数
    return () => {
      if (keyRef.current) {
        clearTimer(keyRef.current);
        keyRef.current = null;
      }
    };
  }, [callback, enabled, requestFrame, clearTimer]);
};

/**
 * 防抖Hook
 */
export const useDebounce = <T>(
  value: T,
  delay: number
): T => {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);
  const { setTimeout: setTimer, clearTimer } = useTimerManager();
  const keyRef = useRef<string | null>(null);
  
  useEffect(() => {
    // 清除之前的定时器
    if (keyRef.current) {
      clearTimer(keyRef.current);
    }
    
    // 设置新的定时器
    keyRef.current = setTimer(() => {
      setDebouncedValue(value);
    }, delay);
    
    // 清理函数
    return () => {
      if (keyRef.current) {
        clearTimer(keyRef.current);
        keyRef.current = null;
      }
    };
  }, [value, delay, setTimer, clearTimer]);
  
  return debouncedValue;
};

/**
 * 节流Hook
 */
export const useThrottle = <T>(
  value: T,
  delay: number
): T => {
  const [throttledValue, setThrottledValue] = useState<T>(value);
  const { setTimeout: setTimer, clearTimer } = useTimerManager();
  const keyRef = useRef<string | null>(null);
  const lastRunRef = useRef<number>(0);
  
  useEffect(() => {
    const now = Date.now();
    const timeSinceLastRun = now - lastRunRef.current;
    
    if (timeSinceLastRun >= delay) {
      setThrottledValue(value);
      lastRunRef.current = now;
    } else {
      // 清除之前的定时器
      if (keyRef.current) {
        clearTimer(keyRef.current);
      }
      
      // 设置新的定时器
      keyRef.current = setTimer(() => {
        setThrottledValue(value);
        lastRunRef.current = Date.now();
      }, delay - timeSinceLastRun);
    }
    
    // 清理函数
    return () => {
      if (keyRef.current) {
        clearTimer(keyRef.current);
        keyRef.current = null;
      }
    };
  }, [value, delay, setTimer, clearTimer]);
  
  return throttledValue;
};

export default useTimerManager;
