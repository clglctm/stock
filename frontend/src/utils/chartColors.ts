/**
 * 统一颜色配置文件 - 技术分析图表颜色规范
 * =====================================
 * 
 * 功能特性：
 * - 统一的颜色主题和样式
 * - 符合用户要求的颜色规则
 * - 支持深色主题
 * - 高对比度模式支持
 * - 颜色语义化定义
 * 
 * 颜色规则：
 * - 红色 (#FF1744): 上涨、买入信号、金叉信号
 * - 绿色 (#00C853): 下跌、卖出信号、死叉信号
 * - 蓝色 (#2196F3): 中性指标线
 * - 黄色 (#FFC107): 警告信号
 * - 灰色 (#757575): 网格线和标签
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

// 基础颜色定义
export const COLORS = {
  // 主要颜色 - 符合用户要求的颜色规则
  RED: '#FF1744',        // 红色：上涨、买入信号、金叉信号
  GREEN: '#00C853',      // 绿色：下跌、卖出信号、死叉信号
  BLUE: '#2196F3',       // 蓝色：中性指标线
  YELLOW: '#FFC107',     // 黄色：警告信号
  GRAY: '#757575',       // 灰色：网格线和标签
  
  // 辅助颜色
  WHITE: '#FFFFFF',
  BLACK: '#000000',
  DARK_GRAY: '#333333',
  LIGHT_GRAY: '#888888',
  
  // 背景颜色
  BACKGROUND_PRIMARY: '#1a1a1a',
  BACKGROUND_SECONDARY: '#222222',
  BACKGROUND_TERTIARY: '#2a2a2a',
  
  // 图表特定背景
  KLINE_BACKGROUND: '#1a1a1a',
  MACD_BACKGROUND: '#1a1a2e',
  RSI_BACKGROUND: '#2e1a1a',
  KDJ_BACKGROUND: '#1a2e1a',
  BOLL_BACKGROUND: '#2e2e1a',
  
  // 透明度变体
  RED_ALPHA_10: 'rgba(255, 23, 68, 0.1)',
  RED_ALPHA_20: 'rgba(255, 23, 68, 0.2)',
  RED_ALPHA_50: 'rgba(255, 23, 68, 0.5)',
  
  GREEN_ALPHA_10: 'rgba(0, 200, 83, 0.1)',
  GREEN_ALPHA_20: 'rgba(0, 200, 83, 0.2)',
  GREEN_ALPHA_50: 'rgba(0, 200, 83, 0.5)',
  
  BLUE_ALPHA_10: 'rgba(33, 150, 243, 0.1)',
  BLUE_ALPHA_20: 'rgba(33, 150, 243, 0.2)',
  BLUE_ALPHA_50: 'rgba(33, 150, 243, 0.5)',
  
  // 信号强度颜色
  STRONG_SIGNAL: '#FF1744',
  MEDIUM_SIGNAL: '#FF9800',
  WEAK_SIGNAL: '#FFC107',
  
  // 状态颜色
  SUCCESS: '#00C853',
  WARNING: '#FFC107',
  ERROR: '#FF1744',
  INFO: '#2196F3',
  
  // 交互状态
  HOVER: '#4a90e2',
  ACTIVE: '#357abd',
  DISABLED: '#666666',
  
  // 文本颜色
  TEXT_PRIMARY: '#FFFFFF',
  TEXT_SECONDARY: '#888888',
  TEXT_DISABLED: '#666666',
  
  // 边框颜色
  BORDER_PRIMARY: '#333333',
  BORDER_SECONDARY: '#555555',
  BORDER_ACCENT: '#4a90e2'
} as const;

// K线图颜色配置
export const KLINE_COLORS = {
  UP: COLORS.RED,           // 上涨K线
  DOWN: COLORS.GREEN,       // 下跌K线
  VOLUME_UP: COLORS.RED,    // 上涨成交量
  VOLUME_DOWN: COLORS.GREEN, // 下跌成交量
  
  // 移动平均线颜色
  MA5: COLORS.YELLOW,       // MA5
  MA10: COLORS.BLUE,        // MA10
  MA20: COLORS.YELLOW,      // MA20 (使用紫色)
  MA30: COLORS.YELLOW,      // MA30 (使用橙色)
  
  // 网格和标签
  GRID: COLORS.DARK_GRAY,
  LABEL: COLORS.LIGHT_GRAY,
  BACKGROUND: COLORS.KLINE_BACKGROUND
} as const;

// MACD图颜色配置
export const MACD_COLORS = {
  DIF: COLORS.RED,          // DIF线（快线）
  DEA: COLORS.GREEN,        // DEA线（慢线）
  HISTOGRAM_UP: COLORS.RED, // MACD柱状图上涨
  HISTOGRAM_DOWN: COLORS.GREEN, // MACD柱状图下跌
  
  // 信号颜色
  GOLDEN_CROSS: COLORS.RED, // 金叉信号
  DEATH_CROSS: COLORS.GREEN, // 死叉信号
  
  // 网格和标签
  GRID: COLORS.DARK_GRAY,
  LABEL: COLORS.LIGHT_GRAY,
  BACKGROUND: COLORS.MACD_BACKGROUND,
  ZERO_LINE: COLORS.GRAY
} as const;

// RSI图颜色配置
export const RSI_COLORS = {
  RSI6: COLORS.RED,         // 6日RSI
  RSI12: COLORS.GREEN,      // 12日RSI
  RSI24: COLORS.BLUE,       // 24日RSI
  
  // 区域颜色
  OVERBOUGHT_ZONE: COLORS.RED_ALPHA_10,  // 超买区域
  OVERSOLD_ZONE: COLORS.GREEN_ALPHA_10,  // 超卖区域
  
  // 信号颜色
  OVERBOUGHT_SIGNAL: COLORS.RED,         // 超买信号
  OVERSOLD_SIGNAL: COLORS.GREEN,         // 超卖信号
  GOLDEN_CROSS: COLORS.RED,              // 金叉信号
  DEATH_CROSS: COLORS.GREEN,             // 死叉信号
  
  // 网格和标签
  GRID: COLORS.DARK_GRAY,
  LABEL: COLORS.LIGHT_GRAY,
  BACKGROUND: COLORS.RSI_BACKGROUND,
  KEY_LINE_50: COLORS.GRAY,
  KEY_LINE_80: COLORS.DARK_GRAY,
  KEY_LINE_20: COLORS.DARK_GRAY
} as const;

// KDJ图颜色配置
export const KDJ_COLORS = {
  K: COLORS.RED,            // K值线
  D: COLORS.GREEN,          // D值线
  J: COLORS.BLUE,           // J值线
  
  // 区域颜色
  OVERBOUGHT_ZONE: COLORS.RED_ALPHA_10,  // 超买区域
  OVERSOLD_ZONE: COLORS.GREEN_ALPHA_10,  // 超卖区域
  
  // 信号颜色
  GOLDEN_CROSS: COLORS.RED,              // 金叉信号
  DEATH_CROSS: COLORS.GREEN,             // 死叉信号
  OVERBOUGHT_SIGNAL: COLORS.RED,         // 超买信号
  OVERSOLD_SIGNAL: COLORS.GREEN,         // 超卖信号
  J_EXTREME_OVERBOUGHT: COLORS.YELLOW,   // J值极度超买
  J_EXTREME_OVERSOLD: COLORS.YELLOW,     // J值极度超卖
  
  // 网格和标签
  GRID: COLORS.DARK_GRAY,
  LABEL: COLORS.LIGHT_GRAY,
  BACKGROUND: COLORS.KDJ_BACKGROUND,
  KEY_LINE_50: COLORS.GRAY,
  KEY_LINE_80: COLORS.DARK_GRAY,
  KEY_LINE_20: COLORS.DARK_GRAY
} as const;

// BOLL图颜色配置
export const BOLL_COLORS = {
  UPPER: COLORS.RED,        // 上轨线
  MIDDLE: COLORS.BLUE,      // 中轨线
  LOWER: COLORS.GREEN,      // 下轨线
  BAND_FILL: COLORS.BLUE_ALPHA_10, // BOLL带填充
  
  // K线颜色（叠加显示）
  KLINE_UP: COLORS.RED,     // 上涨K线
  KLINE_DOWN: COLORS.GREEN, // 下跌K线
  
  // 信号颜色
  UPPER_BREAKOUT: COLORS.RED,        // 上轨突破
  LOWER_BREAKOUT: COLORS.GREEN,      // 下轨突破
  MIDDLE_SUPPORT: COLORS.BLUE,       // 中轨支撑
  MIDDLE_RESISTANCE: COLORS.BLUE,    // 中轨阻力
  
  // 网格和标签
  GRID: COLORS.DARK_GRAY,
  LABEL: COLORS.LIGHT_GRAY,
  BACKGROUND: COLORS.BOLL_BACKGROUND
} as const;

// 通用信号颜色配置
export const SIGNAL_COLORS = {
  BUY: COLORS.RED,          // 买入信号
  SELL: COLORS.GREEN,       // 卖出信号
  GOLDEN_CROSS: COLORS.RED, // 金叉信号
  DEATH_CROSS: COLORS.GREEN, // 死叉信号
  STRONG_BUY: COLORS.RED,   // 强烈买入
  STRONG_SELL: COLORS.GREEN, // 强烈卖出
  NEUTRAL: COLORS.BLUE,     // 中性
  WARNING: COLORS.YELLOW    // 警告
} as const;

// 主题配置
export const THEMES = {
  DARK: {
    background: COLORS.BACKGROUND_PRIMARY,
    surface: COLORS.BACKGROUND_SECONDARY,
    text: COLORS.TEXT_PRIMARY,
    textSecondary: COLORS.TEXT_SECONDARY,
    border: COLORS.BORDER_PRIMARY
  },
  LIGHT: {
    background: '#FFFFFF',
    surface: '#F5F5F5',
    text: '#000000',
    textSecondary: '#666666',
    border: '#E0E0E0'
  }
} as const;

// 响应式颜色配置
export const RESPONSIVE_COLORS = {
  MOBILE: {
    // 移动端可能需要更鲜明的颜色
    RED: '#FF1744',
    GREEN: '#00C853',
    BLUE: '#2196F3'
  },
  DESKTOP: {
    // 桌面端可以使用更柔和的颜色
    RED: '#FF1744',
    GREEN: '#00C853',
    BLUE: '#2196F3'
  }
} as const;

// 高对比度模式颜色
export const HIGH_CONTRAST_COLORS = {
  RED: '#FF0000',
  GREEN: '#00FF00',
  BLUE: '#0000FF',
  YELLOW: '#FFFF00',
  WHITE: '#FFFFFF',
  BLACK: '#000000',
  BACKGROUND: '#000000',
  TEXT: '#FFFFFF'
} as const;

// 颜色工具函数
export const ColorUtils = {
  // 获取信号颜色
  getSignalColor: (signalType: 'buy' | 'sell' | 'golden_cross' | 'death_cross'): string => {
    switch (signalType) {
      case 'buy':
      case 'golden_cross':
        return COLORS.RED;
      case 'sell':
      case 'death_cross':
        return COLORS.GREEN;
      default:
        return COLORS.BLUE;
    }
  },
  
  // 获取K线颜色
  getKlineColor: (isUp: boolean): string => {
    return isUp ? COLORS.RED : COLORS.GREEN;
  },
  
  // 获取成交量颜色
  getVolumeColor: (isUp: boolean): string => {
    return isUp ? COLORS.RED : COLORS.GREEN;
  },
  
  // 获取移动平均线颜色
  getMAColor: (period: number): string => {
    switch (period) {
      case 5: return COLORS.YELLOW;
      case 10: return COLORS.BLUE;
      case 20: return '#9C27B0'; // 紫色
      case 30: return '#FF9800'; // 橙色
      default: return COLORS.BLUE;
    }
  },
  
  // 获取透明度颜色
  getAlphaColor: (color: string, alpha: number): string => {
    const hex = color.replace('#', '');
    const r = parseInt(hex.substr(0, 2), 16);
    const g = parseInt(hex.substr(2, 2), 16);
    const b = parseInt(hex.substr(4, 2), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  },
  
  // 检查是否为高对比度模式
  isHighContrastMode: (): boolean => {
    return window.matchMedia('(prefers-contrast: high)').matches;
  },
  
  // 检查是否为深色模式
  isDarkMode: (): boolean => {
    return window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
};

// 导出所有颜色配置
export default {
  COLORS,
  KLINE_COLORS,
  MACD_COLORS,
  RSI_COLORS,
  KDJ_COLORS,
  BOLL_COLORS,
  SIGNAL_COLORS,
  THEMES,
  RESPONSIVE_COLORS,
  HIGH_CONTRAST_COLORS,
  ColorUtils
};
