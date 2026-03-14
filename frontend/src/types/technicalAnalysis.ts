/**
 * 技术分析相关的TypeScript类型定义
 */

// 多周期数据请求模型
export interface MultiPeriodDataRequest {
  stock_code: string;
  periods: string[];
}

// K线数据模型
export interface CandlestickData {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
  turnover: number;
  period: string;
}

// 数据质量信息模型
export interface DataQualityInfo {
  score: number;
  issues: string[];
  summary: string;
}

// 周期数据信息模型
export interface PeriodDataInfo {
  data: CandlestickData[];
  quality_score: number;
  issues: string[];
}

// 多周期数据响应模型
export interface MultiPeriodDataResponse {
  stock_code: string;
  multi_period_data: Record<string, PeriodDataInfo>;
  data_source: string;
  message: string;
  timestamp: string;
}

// 技术指标计算请求模型
export interface IndicatorCalculationRequest {
  stock_code: string;
  periods: string[];
  indicators: string[];
  force_recalculate: boolean;
}

// 标准化技术指标数据接口
export interface StandardizedIndicatorData {
  values: (number | null)[];
  period: number;
  startIndex: number;
  endIndex: number;
  metadata: {
    calculationMethod: string;
    dataQuality: number;
    lastUpdated: string;
    isValid: boolean;
    standardized: boolean;
  };
}

// 技术指标值模型
export interface IndicatorValue {
  name: string;
  values: (number | number[])[];
  signals: string[];
  metadata: Record<string, any>;
  calculated_at: string;
}

// 技术指标计算响应模型
export interface IndicatorCalculationResponse {
  stock_code: string;
  indicators: Record<string, Record<string, IndicatorValue>>;
  analysis_reports: Record<string, Record<string, any>>;
  message: string;
  timestamp: string;
}

// 技术分析请求模型
export interface TechnicalAnalysisRequest {
  stock_code: string;
  periods: string[];
  indicators: string[];
  force_recalculate: boolean;
}

// 趋势分析模型
export interface TrendAnalysis {
  direction: string;
  strength: string;
  support_level?: number;
  resistance_level?: number;
  trend_duration?: number;
}

// 动量分析模型
export interface MomentumAnalysis {
  momentum_direction: string;
  momentum_strength: string;
  overbought: boolean;
  oversold: boolean;
  divergence_signals: string[];
}

// 波动性分析模型
export interface VolatilityAnalysis {
  volatility_level: string;
  volatility_trend: string;
  bollinger_position: string;
  volatility_periods: string[];
}

// 成交量分析模型
export interface VolumeAnalysis {
  volume_trend: string;
  volume_pattern: string;
  volume_price_relationship: string;
  abnormal_volume: boolean;
}

// 技术分析报告模型
export interface TechnicalAnalysisReport {
  trend_analysis: TrendAnalysis;
  momentum_analysis: MomentumAnalysis;
  volatility_analysis: VolatilityAnalysis;
  volume_analysis: VolumeAnalysis;
  overall_signal: string;
  confidence_score: number;
  recommendations: string[];
  risk_level: string;
}

// 综合周期报告模型
export interface ComprehensivePeriodReport {
  data_quality: DataQualityInfo;
  indicators: Record<string, IndicatorValue>;
  analysis: TechnicalAnalysisReport;
  data_count: number;
}

// 技术分析响应模型
export interface TechnicalAnalysisResponse {
  stock_code: string;
  periods: string[];
  indicators: string[];
  comprehensive_report: Record<string, ComprehensivePeriodReport>;
  data_source: string;
  message: string;
  timestamp: string;
}

// 技术指标信息模型
export interface IndicatorInfo {
  name: string;
  display_name: string;
  description: string;
  parameters: string[];
  default_periods: number[];
}

// 时间周期信息模型
export interface PeriodInfo {
  value: string;
  display_name: string;
  description: string;
  aggregation: boolean;
}

// 股票基本信息模型
export interface StockInfo {
  stock_code: string;
  stock_name: string;
  market: string;
  industry: string;
  listing_date: string;
  total_shares: number;
  circulating_shares: number;
  pe_ratio?: number;
  pb_ratio?: number;
  market_cap?: number;
}

// 技术指标配置模型
export interface IndicatorConfig {
  name: string;
  parameters: Record<string, any>;
  enabled: boolean;
}

// 图表配置模型
export interface ChartConfig {
  stock_code: string;
  periods: string[];
  indicators: IndicatorConfig[];
  chart_type: string;
  show_volume: boolean;
  show_grid: boolean;
  theme: string;
}

// 图表数据接口
export interface ChartData {
  dates: string[];
  prices: number[][]; // [open, close, low, high]
  volumes: number[];
  maData: Record<number, number[]>; // MA周期 -> 数据
  indicators: Record<string, any>; // 指标名称 -> 数据
}

// 统一图表数据接口（标准化版本）
export interface UnifiedChartData {
  klineData: any[]; // K线数据
  indicators: {
    rsi?: StandardizedIndicatorData;
    macd?: {
      dif: StandardizedIndicatorData;
      dea: StandardizedIndicatorData;
      macdHist: StandardizedIndicatorData;
    };
    kdj?: {
      k: StandardizedIndicatorData;
      d: StandardizedIndicatorData;
      j: StandardizedIndicatorData;
    };
    bollinger?: {
      upper: StandardizedIndicatorData;
      middle: StandardizedIndicatorData;
      lower: StandardizedIndicatorData;
    };
    movingAverages?: StandardizedIndicatorData[];
  };
  metadata: {
    stockCode: string;
    stockName: string;
    period: string;
    dataSource: string;
    lastUpdated: number;
    totalCount: number;
  };
}

// 图表选项接口
export interface ChartOptions {
  title?: string;
  subtitle?: string;
  showLegend?: boolean;
  showGrid?: boolean;
  showVolume?: boolean;
  theme?: 'light' | 'dark';
  responsive?: boolean;
  animation?: boolean;
}

// 技术分析状态接口
export interface TechnicalAnalysisState {
  stockCode: string;
  selectedPeriod: string;
  selectedIndicators: string[];
  chartData: ChartData | null;
  analysisReport: TechnicalAnalysisResponse | null;
  loading: boolean;
  error: string | null;
  lastUpdated: string | null;
}

// 图表事件接口
export interface ChartEvent {
  type: 'click' | 'hover' | 'zoom' | 'pan';
  data: any;
  timestamp: number;
}

// 技术分析Hook返回类型
export interface UseTechnicalAnalysisReturn {
  state: TechnicalAnalysisState;
  actions: {
    setStockCode: (code: string) => void;
    setSelectedPeriod: (period: string) => void;
    setSelectedIndicators: (indicators: string[]) => void;
    fetchData: () => Promise<void>;
    refreshData: () => Promise<void>;
    clearError: () => void;
  };
  loading: boolean;
  error: string | null;
  // 额外提供的计算属性
  isValidStockCode: boolean;
  signalSummary: {
    bullish: number;
    bearish: number;
    neutral: number;
    overall: string;
  };
  dataQuality: {
    score: number;
    issues: string[];
    summary: string;
  };
  // 缓存统计
  cacheStats: {
    size: number;
    keys: string[];
  };
}
