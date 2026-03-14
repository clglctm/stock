/**
 * 懒加载组件系统
 * ==============
 * 
 * 实现组件懒加载，智能预加载，内存优化
 * 提供用户友好的加载体验和内存管理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useRef, useCallback, Suspense, lazy, ComponentType } from 'react';
// 移除内存监控和资源管理依赖，使用简单的内存检查

// 懒加载配置接口
interface LazyLoadConfig {
  threshold: number;           // 预加载阈值（内存使用率）
  preloadDelay: number;       // 预加载延迟（毫秒）
  maxConcurrent: number;      // 最大并发加载数
  enableMemoryCheck: boolean; // 是否启用内存检查
  fallbackComponent?: ComponentType<any>;
}

// 懒加载状态接口
interface LazyLoadState {
  isLoading: boolean;
  isPreloaded: boolean;
  isVisible: boolean;
  loadTime: number;
  memoryUsage: number;
  error: string | null;
}

// 懒加载组件属性接口
interface LazyLoaderProps {
  children: React.ReactNode;
  fallback?: React.ReactNode;
  config?: Partial<LazyLoadConfig>;
  onLoadStart?: () => void;
  onLoadComplete?: (loadTime: number) => void;
  onLoadError?: (error: Error) => void;
  className?: string;
}

// 默认配置
const defaultConfig: LazyLoadConfig = {
  threshold: 0.7,           // 70%内存使用率时停止预加载
  preloadDelay: 1000,       // 1秒预加载延迟
  maxConcurrent: 3,         // 最多3个并发加载
  enableMemoryCheck: true,  // 启用内存检查
};

/**
 * 懒加载包装器组件
 */
const LazyLoader: React.FC<LazyLoaderProps> = ({
  children,
  fallback = <DefaultFallback />,
  config = {},
  onLoadStart,
  onLoadComplete,
  onLoadError,
  className = '',
}) => {
  const finalConfig = { ...defaultConfig, ...config };
  const [state, setState] = useState<LazyLoadState>({
    isLoading: false,
    isPreloaded: false,
    isVisible: false,
    loadTime: 0,
    memoryUsage: 0,
    error: null,
  });

  const containerRef = useRef<HTMLDivElement>(null);
  const observerRef = useRef<IntersectionObserver | null>(null);
  const loadStartTimeRef = useRef<number>(0);
  // 简化的内存检查，不使用复杂的内存监控

  // 简化的内存检查
  const checkMemoryUsage = useCallback((): boolean => {
    if (!finalConfig.enableMemoryCheck) return true;
    
    // 使用简单的内存检查，避免复杂的内存监控
    if ((performance as any).memory) {
      const memoryUsage = (performance as any).memory.usedJSHeapSize / (performance as any).memory.jsHeapSizeLimit;
      setState(prev => ({ ...prev, memoryUsage }));
      return memoryUsage < finalConfig.threshold;
    }
    return true;
  }, [finalConfig]);

  // 开始加载
  const startLoading = useCallback(async () => {
    if (state.isLoading || !checkMemoryUsage()) return;

    setState(prev => ({ ...prev, isLoading: true, error: null }));
    loadStartTimeRef.current = Date.now();
    onLoadStart?.();

    try {
      // 简化的资源管理，移除复杂的资源管理器依赖

      // 模拟加载延迟（实际应用中这里会是真正的组件加载）
      await new Promise(resolve => setTimeout(resolve, Math.random() * 500 + 200));

      const loadTime = Date.now() - loadStartTimeRef.current;
      setState(prev => ({
        ...prev,
        isLoading: false,
        isPreloaded: true,
        isVisible: true,
        loadTime,
      }));

      onLoadComplete?.(loadTime);
    } catch (error) {
      const loadTime = Date.now() - loadStartTimeRef.current;
      setState(prev => ({
        ...prev,
        isLoading: false,
        error: error instanceof Error ? error.message : '加载失败',
        loadTime,
      }));
      onLoadError?.(error as Error);
    }
  }, [state.isLoading, checkMemoryUsage, onLoadStart, onLoadComplete, onLoadError]);

  // 设置交叉观察器
  useEffect(() => {
    if (!containerRef.current) return;

    observerRef.current = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (entry.isIntersecting && !state.isPreloaded && checkMemoryUsage()) {
          // 延迟预加载以避免阻塞
          setTimeout(startLoading, finalConfig.preloadDelay);
        }
      },
      { threshold: 0.1 }
    );

    observerRef.current.observe(containerRef.current);

    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect();
      }
    };
  }, [startLoading, state.isPreloaded, checkMemoryUsage, finalConfig.preloadDelay]);

  // 内存使用变化时的处理
  // useEffect(() => {
  //   if (!memoryMonitor) return;

  //   const handleMemoryChange = () => {
  //     const stats = memoryMonitor.getStats();
  //     if (stats) {
  //       setState(prev => ({ ...prev, memoryUsage: stats.current.utilization }));
  //     }
  //   };

  //   memoryMonitor.on('stats', handleMemoryChange);
  //   return () => memoryMonitor.off('stats', handleMemoryChange);
  // }, [memoryMonitor]);

  return (
    <div ref={containerRef} className={`lazy-loader ${className}`}>
      {state.isVisible ? (
        <Suspense fallback={fallback}>
          {children}
        </Suspense>
      ) : state.isLoading ? (
        <LoadingState 
          memoryUsage={state.memoryUsage}
          threshold={finalConfig.threshold}
        />
      ) : state.error ? (
        <ErrorState 
          error={state.error}
          onRetry={startLoading}
        />
      ) : (
        <PlaceholderState 
          memoryUsage={state.memoryUsage}
          threshold={finalConfig.threshold}
        />
      )}
    </div>
  );
};

/**
 * 默认加载回退组件
 */
const DefaultFallback: React.FC = () => (
  <div className="flex items-center justify-center p-8">
    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
    <span className="ml-2 text-gray-600">加载中...</span>
  </div>
);

/**
 * 加载状态组件
 */
const LoadingState: React.FC<{ memoryUsage: number; threshold: number }> = ({ 
  memoryUsage, 
  threshold 
}) => (
  <div className="flex flex-col items-center justify-center p-8 space-y-4">
    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
    <div className="text-center">
      <p className="text-gray-600 mb-2">正在加载组件...</p>
      <div className="w-48 bg-gray-200 rounded-full h-2">
        <div 
          className={`h-2 rounded-full transition-all duration-300 ${
            memoryUsage > threshold ? 'bg-red-500' : 'bg-blue-500'
          }`}
          style={{ width: `${Math.min(memoryUsage * 100, 100)}%` }}
        ></div>
      </div>
      <p className="text-sm text-gray-500 mt-1">
        内存使用: {(memoryUsage * 100).toFixed(1)}%
      </p>
    </div>
  </div>
);

/**
 * 占位符状态组件
 */
const PlaceholderState: React.FC<{ memoryUsage: number; threshold: number }> = ({ 
  memoryUsage, 
  threshold 
}) => (
  <div className="flex flex-col items-center justify-center p-8 space-y-4 border-2 border-dashed border-gray-300 rounded-lg">
    <div className="text-gray-400">
      <svg className="w-16 h-16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
      </svg>
    </div>
    <div className="text-center">
      <p className="text-gray-500 mb-2">组件待加载</p>
      <div className="flex items-center space-x-2">
        <div className={`w-3 h-3 rounded-full ${
          memoryUsage > threshold ? 'bg-red-400' : 'bg-green-400'
        }`}></div>
        <span className="text-sm text-gray-400">
          {memoryUsage > threshold ? '内存使用较高，延迟加载' : '准备就绪'}
        </span>
      </div>
    </div>
  </div>
);

/**
 * 错误状态组件
 */
const ErrorState: React.FC<{ error: string; onRetry: () => void }> = ({ error, onRetry }) => (
  <div className="flex flex-col items-center justify-center p-8 space-y-4 border-2 border-red-200 rounded-lg bg-red-50">
    <div className="text-red-500">
      <svg className="w-16 h-16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    </div>
    <div className="text-center">
      <p className="text-red-700 font-medium mb-2">加载失败</p>
      <p className="text-red-600 text-sm mb-4">{error}</p>
      <button
        onClick={onRetry}
        className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700 transition-colors"
      >
        重试
      </button>
    </div>
  </div>
);

/**
 * 懒加载Hook
 */
export const useLazyLoad = (config: Partial<LazyLoadConfig> = {}) => {
  const [isLoaded, setIsLoaded] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (isLoading || isLoaded) return;

    setIsLoading(true);
    setError(null);

    try {
      // 这里可以添加实际的懒加载逻辑
      await new Promise(resolve => setTimeout(resolve, 1000));
      setIsLoaded(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败');
    } finally {
      setIsLoading(false);
    }
  }, [isLoading, isLoaded]);

  return {
    isLoaded,
    isLoading,
    error,
    load,
  };
};

/**
 * 预加载Hook
 */
export const usePreload = (components: string[], config: Partial<LazyLoadConfig> = {}) => {
  const [preloadedComponents, setPreloadedComponents] = useState<Set<string>>(new Set());
  const [isPreloading, setIsPreloading] = useState(false);
  // 移除内存监控依赖

  const preloadComponents = useCallback(async () => {
    if (isPreloading) return;

    setIsPreloading(true);

    try {
      for (const component of components) {
        // 简化的内存检查
        if ((performance as any).memory) {
          const memoryUsage = (performance as any).memory.usedJSHeapSize / (performance as any).memory.jsHeapSizeLimit;
          if (memoryUsage > (config.threshold || 0.7)) {
            console.log('内存使用过高，停止预加载');
            break;
          }
        }

        // 模拟预加载
        await new Promise(resolve => setTimeout(resolve, 200));
        setPreloadedComponents(prev => new Set([...prev, component]));
      }
    } finally {
      setIsPreloading(false);
    }
  }, [components, isPreloading, config.threshold]);

  useEffect(() => {
    preloadComponents();
  }, [preloadComponents]);

  return {
    preloadedComponents,
    isPreloading,
    preloadComponents,
  };
};

export default LazyLoader;
