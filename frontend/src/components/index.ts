// 组件库完整导出
export * from './ui';

// 核心组件（简化后保留的组件）
export { default as SimpleDataSourceSelector } from './SimpleDataSourceSelector';
export { default as FastDataDisplay } from './FastDataDisplay';
export { default as StockDataDialogComponent } from './StockDataDialog';
export { default as MagicSortResultsComponent } from './MagicSortResults';
export { default as MagicSortDisplayComponent } from './MagicSortDisplay';
export { default as WelcomePage } from './WelcomePage';

// 主题相关
export { ThemeProvider, useTheme } from '../contexts/ThemeContext';

// 类型定义
export type {
  // Stock types
  StockBasicInfo,
  StockPrice,
  KLineData,
  TechnicalIndicator,
  StockData,
  StockSearchResult,
  SearchSuggestion,
  StockFavorite,
  PriceDirection,
  MarketStatus,
  DataPeriod,
  ApiResponse,
  PaginatedResponse,
  ApiError,
} from '../types/stock.types';

export type {
  // Chart types
  ChartType,
  ChartTheme,
  ChartDimensions,
  ChartConfig,
  CandlestickConfig,
  TechnicalIndicatorConfig,
  ChartDataPoint,
  ChartSeries,
  AxisConfig,
  TooltipConfig,
  ZoomConfig,
  CrosshairConfig,
  ChartProps,
  ChartContextType,
  ChartEvent,
} from '../types/chart.types';
