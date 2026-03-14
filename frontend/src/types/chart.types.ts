// 图表相关类型定义

import { KLineData, TechnicalIndicator } from './stock.types';

// 图表类型
export type ChartType = 'candlestick' | 'line' | 'area' | 'bar' | 'volume';

// 图表主题
export type ChartTheme = 'light' | 'dark';

// 图表尺寸
export interface ChartDimensions {
  width: number;
  height: number;
  margin?: {
    top?: number;
    right?: number;
    bottom?: number;
    left?: number;
  };
}

// 图表配置
export interface ChartConfig {
  type: ChartType;
  theme: ChartTheme;
  dimensions: ChartDimensions;
  responsive?: boolean;
  animation?: boolean;
  interaction?: {
    zoom?: boolean;
    pan?: boolean;
    crosshair?: boolean;
    tooltip?: boolean;
  };
}

// K线图配置
export interface CandlestickConfig extends ChartConfig {
  type: 'candlestick';
  colors: {
    up: string;      // 上涨颜色
    down: string;    // 下跌颜色
    wick: string;    // 影线颜色
  };
  showVolume?: boolean;
  indicators?: TechnicalIndicatorConfig[];
}

// 技术指标配置
export interface TechnicalIndicatorConfig {
  type: 'MA' | 'EMA' | 'RSI' | 'MACD' | 'KDJ' | 'BOLL';
  visible: boolean;
  color: string;
  lineWidth?: number;
  opacity?: number;
  parameters: Record<string, number>; // 指标参数
}

// 图表数据点
export interface ChartDataPoint {
  x: number | string | Date;
  y: number;
  [key: string]: any;
}

// 图表系列数据
export interface ChartSeries {
  id: string;
  name: string;
  type: ChartType;
  data: ChartDataPoint[];
  color?: string;
  visible?: boolean;
  yAxisId?: string;
}

// 图表轴配置
export interface AxisConfig {
  id?: string;
  type: 'number' | 'category' | 'time';
  position: 'left' | 'right' | 'top' | 'bottom';
  domain?: [number, number] | [string, string];
  tickFormatter?: (value: any) => string;
  gridLines?: boolean;
  label?: string;
}

// 图表工具提示
export interface TooltipConfig {
  enabled: boolean;
  formatter?: (data: any) => React.ReactNode;
  position?: 'auto' | 'top' | 'bottom' | 'left' | 'right';
  background?: string;
  border?: string;
}

// 图表缩放配置
export interface ZoomConfig {
  enabled: boolean;
  type: 'x' | 'y' | 'xy';
  minZoom?: number;
  maxZoom?: number;
  wheelStep?: number;
}

// 图表十字线配置
export interface CrosshairConfig {
  enabled: boolean;
  color: string;
  lineWidth: number;
  style: 'solid' | 'dashed' | 'dotted';
}

// 完整图表属性
export interface ChartProps {
  data: KLineData[] | ChartDataPoint[];
  config: ChartConfig;
  series?: ChartSeries[];
  xAxis?: AxisConfig;
  yAxes?: AxisConfig[];
  tooltip?: TooltipConfig;
  zoom?: ZoomConfig;
  crosshair?: CrosshairConfig;
  loading?: boolean;
  error?: string;
  onDataPointClick?: (data: ChartDataPoint) => void;
  onZoomChange?: (domain: [number, number]) => void;
}

// 图表上下文
export interface ChartContextType {
  theme: ChartTheme;
  setTheme: (theme: ChartTheme) => void;
  defaultConfig: Partial<ChartConfig>;
}

// 图表事件
export interface ChartEvent {
  type: 'click' | 'hover' | 'zoom' | 'pan';
  data?: any;
  position?: { x: number; y: number };
  timestamp: number;
}

// 图表性能监控
export interface ChartPerformance {
  renderTime: number;
  dataPointCount: number;
  fps?: number;
  memoryUsage?: number;
}