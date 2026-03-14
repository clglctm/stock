/**
 * 容器高度管理器Hook - 智能高度分配和自适应布局
 * ================================================
 * 
 * 功能特性：
 * - 动态计算可用视口高度
 * - 智能分配五个图表的高度比例
 * - 响应式调整和最小高度保证
 * - 滚动优化和性能监控
 * - 平滑动画过渡效果
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import { useState, useEffect, useCallback, useRef } from 'react';

// 高度管理器配置接口
export interface HeightManagerConfig {
  minChartHeight: number;        // 最小图表高度
  maxChartHeight: number;        // 最大图表高度
  headerHeight: number;          // 头部高度
  paddingHeight: number;         // 内边距高度
  scrollThreshold: number;      // 滚动阈值
  animationDuration: number;    // 动画持续时间
}

// 图表高度配置接口
export interface ChartHeights {
  kline: number;
  macd: number;
  rsi: number;
  kdj: number;
  boll: number;
  total: number;
}

// 视口信息接口
export interface ViewportInfo {
  width: number;
  height: number;
  availableHeight: number;
  isMobile: boolean;
  isTablet: boolean;
  isDesktop: boolean;
  deviceType: 'mobile' | 'tablet' | 'desktop' | 'large';
}

// 内容复杂度信息接口
export interface ContentComplexity {
  dataDensity: number;      // 数据密度 (0-1)
  indicatorCount: number;   // 指标数量
  volumeComplexity: number; // 成交量复杂度 (0-1)
  overallComplexity: number; // 整体复杂度 (0-1)
}

// Hook返回值接口
export interface UseContainerHeightManagerReturn {
  chartHeights: ChartHeights;
  viewportInfo: ViewportInfo;
  isAnimating: boolean;
  updateHeights: () => void;
  setCustomHeights: (heights: Partial<ChartHeights>) => void;
  resetToDefault: () => void;
  analyzeContentComplexity: (dataCount: number, indicators: string[]) => ContentComplexity;
}

// 默认配置
const DEFAULT_CONFIG: HeightManagerConfig = {
  minChartHeight: 300,
  maxChartHeight: 800,
  headerHeight: 80,
  paddingHeight: 40,
  scrollThreshold: 100,
  animationDuration: 300
};

// 响应式断点
const BREAKPOINTS = {
  mobile: 768,
  tablet: 1024,
  desktop: 1200
};

export const useContainerHeightManager = (
  config: Partial<HeightManagerConfig> = {}
): UseContainerHeightManagerReturn => {
  // 合并配置
  const finalConfig = { ...DEFAULT_CONFIG, ...config };
  
  // 状态管理
  const [chartHeights, setChartHeights] = useState<ChartHeights>({
    kline: finalConfig.minChartHeight,
    macd: finalConfig.minChartHeight,
    rsi: finalConfig.minChartHeight,
    kdj: finalConfig.minChartHeight,
    boll: finalConfig.minChartHeight,
    total: finalConfig.minChartHeight * 5
  });
  
  const [viewportInfo, setViewportInfo] = useState<ViewportInfo>(() => {
    const width = window.innerWidth;
    const height = window.innerHeight;
    const availableHeight = height - finalConfig.headerHeight - finalConfig.paddingHeight;
    
    let deviceType: 'mobile' | 'tablet' | 'desktop' | 'large';
    if (width < BREAKPOINTS.mobile) {
      deviceType = 'mobile';
    } else if (width < BREAKPOINTS.tablet) {
      deviceType = 'tablet';
    } else if (width < BREAKPOINTS.desktop) {
      deviceType = 'desktop';
    } else {
      deviceType = 'large';
    }
    
    return {
      width,
      height,
      availableHeight,
      isMobile: deviceType === 'mobile',
      isTablet: deviceType === 'tablet',
      isDesktop: deviceType === 'desktop',
      deviceType
    };
  });
  
  const [isAnimating, setIsAnimating] = useState(false);
  
  // 引用
  const animationFrameRef = useRef<number | null>(null);
  const resizeTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  
  // 计算最优高度分配 - K线图内容自适应
  const calculateOptimalHeights = useCallback((
    viewportHeight: number,
    config: HeightManagerConfig
  ): ChartHeights => {
    const availableHeight = viewportHeight - config.headerHeight - config.paddingHeight;
    const chartCount = 5;
    
    // 基础高度计算
    const baseHeight = Math.max(config.minChartHeight, Math.min(config.maxChartHeight, availableHeight / chartCount));
    
    // K线图内容自适应高度计算
    // 根据视口大小和可用空间动态调整K线图高度
    let klineHeight: number;
    
    if (viewportHeight >= 1200) {
      // 大屏幕：K线图占更多空间
      klineHeight = Math.min(config.maxChartHeight, baseHeight * 2.5);
    } else if (viewportHeight >= 900) {
      // 中等屏幕：K线图适中
      klineHeight = Math.min(config.maxChartHeight, baseHeight * 2.2);
    } else if (viewportHeight >= 600) {
      // 小屏幕：K线图紧凑
      klineHeight = Math.min(config.maxChartHeight, baseHeight * 1.8);
    } else {
      // 极小屏幕：K线图最小
      klineHeight = Math.min(config.maxChartHeight, baseHeight * 1.5);
    }
    
    // 其他图表保持基础高度
    const otherHeight = baseHeight;
    
    const heights: ChartHeights = {
      kline: klineHeight,
      macd: otherHeight,
      rsi: otherHeight,
      kdj: otherHeight,
      boll: otherHeight,
      total: klineHeight + otherHeight * 4
    };
    
    return heights;
  }, []);
  
  // 更新视口信息
  const updateViewportInfo = useCallback(() => {
    const width = window.innerWidth;
    const height = window.innerHeight;
    const availableHeight = height - finalConfig.headerHeight - finalConfig.paddingHeight;
    
    let deviceType: 'mobile' | 'tablet' | 'desktop' | 'large';
    if (width < BREAKPOINTS.mobile) {
      deviceType = 'mobile';
    } else if (width < BREAKPOINTS.tablet) {
      deviceType = 'tablet';
    } else if (width < BREAKPOINTS.desktop) {
      deviceType = 'desktop';
    } else {
      deviceType = 'large';
    }
    
    setViewportInfo({
      width,
      height,
      availableHeight,
      isMobile: deviceType === 'mobile',
      isTablet: deviceType === 'tablet',
      isDesktop: deviceType === 'desktop',
      deviceType
    });
  }, [finalConfig]);
  
  // 更新高度
  const updateHeights = useCallback(() => {
    const newHeights = calculateOptimalHeights(viewportInfo.height, finalConfig);
    
    setIsAnimating(true);
    setChartHeights(newHeights);
    
    // 动画完成后重置状态
    setTimeout(() => {
      setIsAnimating(false);
    }, finalConfig.animationDuration);
  }, [viewportInfo.height, finalConfig, calculateOptimalHeights]);
  
  // 设置自定义高度
  const setCustomHeights = useCallback((customHeights: Partial<ChartHeights>) => {
    setChartHeights(prev => {
      const newHeights = { ...prev, ...customHeights };
      newHeights.total = newHeights.kline + newHeights.macd + newHeights.rsi + newHeights.kdj + newHeights.boll;
      return newHeights;
    });
  }, []);
  
  // 重置为默认高度
  const resetToDefault = useCallback(() => {
    updateHeights();
  }, [updateHeights]);

  // 分析内容复杂度
  const analyzeContentComplexity = useCallback((dataCount: number, indicators: string[]): ContentComplexity => {
    // 数据密度计算 (基于数据量和时间范围)
    const dataDensity = Math.min(1, dataCount / 1000); // 1000个数据点为满密度
    
    // 指标数量影响
    const indicatorCount = indicators.length;
    
    // 成交量复杂度 (K线图包含成交量)
    const volumeComplexity = indicators.includes('VOLUME') ? 0.3 : 0;
    
    // 整体复杂度计算
    const overallComplexity = Math.min(1, 
      (dataDensity * 0.4) + 
      (indicatorCount / 10 * 0.3) + 
      (volumeComplexity * 0.3)
    );
    
    return {
      dataDensity,
      indicatorCount,
      volumeComplexity,
      overallComplexity
    };
  }, []);
  
  // 处理窗口大小变化
  const handleResize = useCallback(() => {
    // 防抖处理
    if (resizeTimeoutRef.current) {
      clearTimeout(resizeTimeoutRef.current);
    }
    
    resizeTimeoutRef.current = setTimeout(() => {
      updateViewportInfo();
      updateHeights();
    }, 150);
  }, [updateViewportInfo, updateHeights]);
  
  // 初始化高度
  useEffect(() => {
    updateViewportInfo();
    updateHeights();
  }, []); // 移除updateViewportInfo和updateHeights依赖，避免无限循环
  
  // 监听窗口大小变化
  useEffect(() => {
    window.addEventListener('resize', handleResize);
    
    return () => {
      window.removeEventListener('resize', handleResize);
      if (resizeTimeoutRef.current) {
        clearTimeout(resizeTimeoutRef.current);
      }
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [handleResize]);
  
  return {
    chartHeights,
    viewportInfo,
    isAnimating,
    updateHeights,
    setCustomHeights,
    resetToDefault,
    analyzeContentComplexity
  };
};

export default useContainerHeightManager;
