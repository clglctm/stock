/**
 * 布局计算工具 - 提供视口尺寸计算和响应式断点
 * ================================================
 * 
 * 功能特性：
 * - 视口尺寸计算和响应式断点
 * - 图表高度比例计算算法
 * - 滚动区域和边界计算
 * - 性能优化和内存管理
 * - 设备类型检测和适配
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

// 响应式断点配置
export const BREAKPOINTS = {
  mobile: 768,
  tablet: 1024,
  desktop: 1200,
  large: 1440
} as const;

// 设备类型枚举
export enum DeviceType {
  MOBILE = 'mobile',
  TABLET = 'tablet',
  DESKTOP = 'desktop',
  LARGE = 'large'
}

// 视口信息接口
export interface ViewportInfo {
  width: number;
  height: number;
  deviceType: DeviceType;
  isMobile: boolean;
  isTablet: boolean;
  isDesktop: boolean;
  isLarge: boolean;
  aspectRatio: number;
  orientation: 'portrait' | 'landscape';
}

// 图表高度配置接口
export interface ChartHeightConfig {
  minHeight: number;
  maxHeight: number;
  baseHeight: number;
  klineRatio: number;
  macdRatio: number;
  rsiRatio: number;
  kdjRatio: number;
  bollRatio: number;
}

// 布局计算结果接口
export interface LayoutResult {
  chartHeights: {
    kline: number;
    macd: number;
    rsi: number;
    kdj: number;
    boll: number;
    total: number;
  };
  viewportInfo: ViewportInfo;
  config: ChartHeightConfig;
}

/**
 * 获取当前视口信息
 */
export const getViewportInfo = (): ViewportInfo => {
  const width = window.innerWidth;
  const height = window.innerHeight;
  
  let deviceType: DeviceType;
  if (width < BREAKPOINTS.mobile) {
    deviceType = DeviceType.MOBILE;
  } else if (width < BREAKPOINTS.tablet) {
    deviceType = DeviceType.TABLET;
  } else if (width < BREAKPOINTS.large) {
    deviceType = DeviceType.DESKTOP;
  } else {
    deviceType = DeviceType.LARGE;
  }
  
  return {
    width,
    height,
    deviceType,
    isMobile: deviceType === DeviceType.MOBILE,
    isTablet: deviceType === DeviceType.TABLET,
    isDesktop: deviceType === DeviceType.DESKTOP,
    isLarge: deviceType === DeviceType.LARGE,
    aspectRatio: width / height,
    orientation: width > height ? 'landscape' : 'portrait'
  };
};

/**
 * 根据设备类型获取图表高度配置
 */
export const getChartHeightConfig = (viewportInfo: ViewportInfo): ChartHeightConfig => {
  const { deviceType, width, height } = viewportInfo;
  
  // 基础配置
  let config: ChartHeightConfig;
  
  switch (deviceType) {
    case DeviceType.MOBILE:
      config = {
        minHeight: 200,
        maxHeight: 400,
        baseHeight: 250,
        klineRatio: 1.4,
        macdRatio: 1.2,
        rsiRatio: 0.9,
        kdjRatio: 0.9,
        bollRatio: 0.9
      };
      break;
      
    case DeviceType.TABLET:
      config = {
        minHeight: 250,
        maxHeight: 500,
        baseHeight: 300,
        klineRatio: 1.3,
        macdRatio: 1.1,
        rsiRatio: 0.95,
        kdjRatio: 0.95,
        bollRatio: 0.95
      };
      break;
      
    case DeviceType.DESKTOP:
      config = {
        minHeight: 300,
        maxHeight: 600,
        baseHeight: 350,
        klineRatio: 1.2,
        macdRatio: 1.0,
        rsiRatio: 1.0,
        kdjRatio: 1.0,
        bollRatio: 1.0
      };
      break;
      
    case DeviceType.LARGE:
      config = {
        minHeight: 350,
        maxHeight: 700,
        baseHeight: 400,
        klineRatio: 1.1,
        macdRatio: 0.95,
        rsiRatio: 1.0,
        kdjRatio: 1.0,
        bollRatio: 1.0
      };
      break;
      
    default:
      config = {
        minHeight: 300,
        maxHeight: 600,
        baseHeight: 350,
        klineRatio: 1.2,
        macdRatio: 1.0,
        rsiRatio: 1.0,
        kdjRatio: 1.0,
        bollRatio: 1.0
      };
  }
  
  return config;
};

/**
 * 计算最优图表高度分配
 */
export const calculateOptimalChartHeights = (
  availableHeight: number,
  config: ChartHeightConfig
): LayoutResult['chartHeights'] => {
  const { minHeight, maxHeight, baseHeight, klineRatio, macdRatio, rsiRatio, kdjRatio, bollRatio } = config;
  
  // 计算总权重
  const totalWeight = klineRatio + macdRatio + rsiRatio + kdjRatio + bollRatio;
  
  // 计算基础高度
  const baseAllocation = availableHeight / totalWeight;
  
  // 计算各图表高度
  let chartHeights = {
    kline: Math.max(minHeight, Math.min(maxHeight, baseAllocation * klineRatio)),
    macd: Math.max(minHeight, Math.min(maxHeight, baseAllocation * macdRatio)),
    rsi: Math.max(minHeight, Math.min(maxHeight, baseAllocation * rsiRatio)),
    kdj: Math.max(minHeight, Math.min(maxHeight, baseAllocation * kdjRatio)),
    boll: Math.max(minHeight, Math.min(maxHeight, baseAllocation * bollRatio)),
    total: 0
  };
  
  // 计算总高度
  chartHeights.total = chartHeights.kline + chartHeights.macd + chartHeights.rsi + chartHeights.kdj + chartHeights.boll;
  
  // 如果总高度超过可用高度，按比例缩放
  if (chartHeights.total > availableHeight) {
    const scaleFactor = availableHeight / chartHeights.total;
    chartHeights.kline *= scaleFactor;
    chartHeights.macd *= scaleFactor;
    chartHeights.rsi *= scaleFactor;
    chartHeights.kdj *= scaleFactor;
    chartHeights.boll *= scaleFactor;
    chartHeights.total = availableHeight;
  }
  
  return chartHeights;
};

/**
 * 计算完整布局
 */
export const calculateLayout = (
  containerHeight: number,
  headerHeight: number = 80,
  paddingHeight: number = 40
): LayoutResult => {
  const viewportInfo = getViewportInfo();
  const config = getChartHeightConfig(viewportInfo);
  
  const availableHeight = containerHeight - headerHeight - paddingHeight;
  const chartHeights = calculateOptimalChartHeights(availableHeight, config);
  
  return {
    chartHeights,
    viewportInfo,
    config
  };
};

/**
 * 响应式高度计算
 */
export const calculateResponsiveHeights = (
  containerHeight: number,
  deviceType?: DeviceType
): LayoutResult['chartHeights'] => {
  const viewportInfo = getViewportInfo();
  const effectiveDeviceType = deviceType || viewportInfo.deviceType;
  
  // 根据设备类型调整视口信息
  const adjustedViewportInfo = {
    ...viewportInfo,
    deviceType: effectiveDeviceType,
    isMobile: effectiveDeviceType === DeviceType.MOBILE,
    isTablet: effectiveDeviceType === DeviceType.TABLET,
    isDesktop: effectiveDeviceType === DeviceType.DESKTOP,
    isLarge: effectiveDeviceType === DeviceType.LARGE
  };
  
  const config = getChartHeightConfig(adjustedViewportInfo);
  const availableHeight = containerHeight - 80 - 40; // 默认头部和边距
  
  return calculateOptimalChartHeights(availableHeight, config);
};

/**
 * 滚动区域计算
 */
export const calculateScrollArea = (
  containerHeight: number,
  chartHeights: LayoutResult['chartHeights']
): {
  scrollable: boolean;
  scrollHeight: number;
  scrollThreshold: number;
} => {
  const totalContentHeight = chartHeights.total;
  const scrollable = totalContentHeight > containerHeight;
  const scrollHeight = Math.max(0, totalContentHeight - containerHeight);
  const scrollThreshold = containerHeight * 0.1; // 10%的滚动阈值
  
  return {
    scrollable,
    scrollHeight,
    scrollThreshold
  };
};

/**
 * 性能优化：防抖计算
 */
export const debounceLayoutCalculation = (
  callback: (result: LayoutResult) => void,
  delay: number = 150
): (() => void) => {
  let timeoutId: NodeJS.Timeout;
  
  return () => {
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => {
      const result = calculateLayout(window.innerHeight);
      callback(result);
    }, delay);
  };
};

/**
 * 性能优化：节流计算
 */
export const throttleLayoutCalculation = (
  callback: (result: LayoutResult) => void,
  delay: number = 100
): (() => void) => {
  let lastCallTime = 0;
  
  return () => {
    const now = Date.now();
    if (now - lastCallTime >= delay) {
      lastCallTime = now;
      const result = calculateLayout(window.innerHeight);
      callback(result);
    }
  };
};

/**
 * 内存管理：清理计算缓存
 */
export const clearLayoutCache = (): void => {
  // 这里可以清理任何布局计算的缓存
  // 目前没有缓存，但为将来扩展预留
};

export default {
  getViewportInfo,
  getChartHeightConfig,
  calculateOptimalChartHeights,
  calculateLayout,
  calculateResponsiveHeights,
  calculateScrollArea,
  debounceLayoutCalculation,
  throttleLayoutCalculation,
  clearLayoutCache,
  BREAKPOINTS,
  DeviceType
};
