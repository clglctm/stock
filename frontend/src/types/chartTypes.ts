/**
 * 图表相关类型定义
 * 用于五个独立图表组件的类型定义
 */

// K线数据项
export interface KlineDataItem {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
  turnover?: number;
}

// 移动平均线数据
export interface MovingAverageData {
  '5': number[];
  '10': number[];
  '20': number[];
  '30': number[];
}

// MACD数据
export interface MACDData {
  dif: number[];
  dea: number[];
  histogram: number[];
  dates: string[];
}

// RSI数据
export interface RSIData {
  rsi6: number[];
  rsi12: number[];
  rsi24: number[];
  dates: string[];
}

// KDJ数据
export interface KDJData {
  k: number[];
  d: number[];
  j: number[];
  dates: string[];
}

// BOLL数据
export interface BOLLData {
  upper: number[];
  middle: number[];
  lower: number[];
  dates: string[];
}

// 信号类型
export type SignalType = 
  | 'buy' 
  | 'sell' 
  | 'golden_cross' 
  | 'death_cross' 
  | 'overbought_sell' 
  | 'oversold_buy'
  | 'break_upper'
  | 'break_lower'
  | 'touch_upper'
  | 'touch_lower';

// 信号
export interface Signal {
  type: SignalType;
  index: number;
  value: number;
  description: string;
}

// 时间轴状态
export interface TimeAxisState {
  startIndex: number;
  endIndex: number;
  displayCount: number;
  totalCount: number;
}

// 图表尺寸
export interface ChartDimensions {
  width: number;
  height: number;
  padding: {
    top: number;
    right: number;
    bottom: number;
    left: number;
  };
}

// 价格范围
export interface PriceRange {
  min: number;
  max: number;
}

// 可见数据范围
export interface VisibleRange {
  startIndex: number;
  endIndex: number;
  displayCount: number;
}

// 技术分析数据
export interface TechnicalAnalysisData {
  klineData: KlineDataItem[];
  movingAverages: MovingAverageData;
  macdData: MACDData;
  rsiData: RSIData;
  kdjData: KDJData;
  bollData: BOLLData;
  loading: boolean;
  error: string | null;
}

// 统一图表数据（用于向后兼容）
export interface UnifiedChartData {
  klineData: KlineDataItem[];
  indicators: {
    movingAverages: MovingAverageData;
    MACD: MACDData;
    RSI: RSIData;
    KDJ: KDJData;
    BOLL: BOLLData;
  };
}

// MACD结果（用于技术指标服务）
export interface MACDResult {
  macd: number[];
  signal: number[];
  macdHist: number[];
  signals: string[];
}

// RSI结果（用于技术指标服务）
export interface RSIResult {
  values: (number | null)[];
  signals: string[];
  overbought: boolean;
  oversold: boolean;
  startIndex: number;
  endIndex: number;
}

// KDJ结果（用于技术指标服务）
export interface KDJResult {
  k: number[];
  d: number[];
  j: number[];
  signals: string[];
}

// 布林带结果（用于技术指标服务）
export interface BollingerBandsResult {
  upper: number[];
  middle: number[];
  lower: number[];
  signals: string[];
}
