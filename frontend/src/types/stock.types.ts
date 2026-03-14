// 股票相关类型定义

// 基础股票信息
export interface StockBasicInfo {
  code: string;          // 股票代码
  name: string;          // 股票名称
  market: string;        // 市场类型 (SH/SZ)
  industry?: string;     // 所属行业
  concept?: string[];    // 概念标签
}

// 股票价格信息
export interface StockPrice {
  current: number;       // 当前价格
  open: number;         // 开盘价
  high: number;         // 最高价
  low: number;          // 最低价
  close: number;        // 收盘价
  prevClose: number;    // 昨收价
  change: number;       // 涨跌额
  changePercent: number; // 涨跌幅百分比
  volume: number;       // 成交量
  amount: number;       // 成交额
  turnover?: number;    // 换手率
  pe?: number;          // 市盈率
  pb?: number;          // 市净率
}

// K线数据
export interface KLineData {
  date: string;         // 日期
  open: number;         // 开盘价
  high: number;         // 最高价
  low: number;          // 最低价
  close: number;        // 收盘价
  volume: number;       // 成交量
  amount?: number;      // 成交额
}

// 技术指标数据
export interface TechnicalIndicator {
  name: string;         // 指标名称
  period: number;       // 周期参数
  values: number[];     // 指标值数组
  signal?: 'buy' | 'sell' | 'hold'; // 交易信号
}

// 完整股票数据
export interface StockData {
  basic: StockBasicInfo;
  price: StockPrice;
  kline?: KLineData[];
  indicators?: TechnicalIndicator[];
  updateTime: string;   // 更新时间
}

// 股票搜索结果
export interface StockSearchResult {
  code: string;
  name: string;
  market: string;
  pinyin?: string;      // 拼音简拼
  highlight?: boolean;  // 是否高亮显示
}

// 搜索建议项
export interface SearchSuggestion {
  text: string;
  type: 'stock' | 'keyword' | 'history';
  data?: StockBasicInfo;
}

// 股票收藏
export interface StockFavorite {
  code: string;
  name: string;
  addTime: string;
  tags?: string[];
}

// 价格变化方向
export type PriceDirection = 'up' | 'down' | 'flat';

// 市场状态
export type MarketStatus = 'opening' | 'trading' | 'break' | 'closed' | 'pre_market' | 'after_market';

// 数据周期类型
export type DataPeriod = '1m' | '5m' | '15m' | '30m' | '1h' | '4h' | '1d' | '1w' | '1M';

// API响应接口已移至 api.types.ts，此处仅重新导出以便兼容
export type { ApiResponse, SimpleApiResponse, PaginatedResponse, ApiError, BatchOperationResult } from './api.types';