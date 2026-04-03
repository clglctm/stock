/**
 * 股票数据服务 - 股票数据获取和管理核心服务
 * ================================================
 *
 * 核心功能：
 * 1. 提供股票数据的统一获取接口
 * 2. 支持股票搜索和详情查询
 * 3. 提供历史数据和实时数据获取
 * 4. 支持多种数据源的集成
 * 5. 提供数据缓存和错误处理
 *
 * 技术特性：
 * - 统一接口：标准化的股票数据接口
 * - 多源支持：支持多种数据源的数据获取
 * - 缓存机制：智能数据缓存提高性能
 * - 错误处理：完善的错误处理和重试机制
 * - 类型安全：完整的TypeScript类型定义
 *
 * 支持的数据类型：
 * - 股票基础信息（代码、名称、市场）
 * - 实时价格数据（当前价、涨跌幅、成交量）
 * - 历史价格数据（开高低收、成交量）
 * - 财务指标数据（ROE、ROA、PE、PB等）
 * - 技术指标数据（MACD、RSI、KDJ等）
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 * 最后更新: 2025-01-14
 */

import { httpClient, ApiResponse, withRetry } from './api';

// 股票数据接口定义
export interface Stock {
  code: string;
  name: string;
  market: string;
  industry?: string;
}

export interface StockDetail {
  basic_info: {
    code: string;
    name: string;
    market: string;
    industry: string;
  };
  realtime_data: {
    current_price: number;
    change_amount: number;
    change_percent: number;
    volume: number;
    high: number;
    low: number;
  };
}

export interface HistoryData {
  date: string;
  open_price: number;
  close_price: number;
  high_price: number;
  low_price: number;
  volume: number;
  turnover: number;
}

export interface SearchResult {
  stocks: Stock[];
  total: number;
}

// 股票搜索参数
export interface SearchParams {
  q: string;
  limit?: number;
  intelligent?: boolean;
}

// 历史数据查询参数
export interface HistoryParams {
  start_date?: string;
  end_date?: string;
  limit?: number;
}

// 股票服务类
export class StockService {
  private readonly basePath = '/stocks';

  /**
   * 搜索股票
   */
  async searchStocks(params: SearchParams): Promise<SearchResult> {
    const response = await httpClient.get<ApiResponse<SearchResult>>(
      `${this.basePath}/search`,
      {
        params: {
          q: params.q,
          limit: params.limit || 10,
          intelligent: params.intelligent || false,
        },
      }
    );

    if (!response.data.success) {
      throw new Error(typeof response.data.error === 'string' ? response.data.error : response.data.error?.message || '搜索失败');
    }

    return response.data.data!;
  }

  /**
   * 获取股票详情
   *
   * 获取指定股票的详细信息，包括基础信息和实时行情数据
   *
   * @param stockCode - 股票代码，格式如"000001"或"000001.SZ"
   * @returns Promise<StockDetail> - 股票详情对象，包含：
   *   - basic_info: 股票基础信息（代码、名称、市场、行业）
   *   - realtime_data: 实时行情数据（当前价、涨跌幅、成交量等）
   * @throws Error - 当API调用失败或数据获取失败时抛出错误
   *
   * @example
   * ```typescript
   * const stockDetail = await stockService.getStockDetail("000001");
   * console.log(stockDetail.basic_info.name); // "平安银行"
   * console.log(stockDetail.realtime_data.current_price); // 12.50
   * ```
   */
  async getStockDetail(stockCode: string): Promise<StockDetail> {
    const response = await withRetry(async () => {
      return httpClient.get<ApiResponse<StockDetail>>(
        `${this.basePath}/${stockCode}`
      );
    });

    if (!response.data.success) {
      throw new Error(typeof response.data.error === 'string' ? response.data.error : response.data.error?.message || '获取股票详情失败');
    }

    return response.data.data!;
  }

  /**
   * 获取历史数据
   *
   * 获取指定股票的历史价格数据，支持多种时间范围和参数配置
   *
   * @param stockCode - 股票代码，格式如"000001"或"000001.SZ"
   * @param params - 可选参数对象，包含：
   *   - start_date?: string - 开始日期，格式"YYYY-MM-DD"
   *   - end_date?: string - 结束日期，格式"YYYY-MM-DD"
   *   - period?: string - 数据周期，如"daily"、"weekly"、"monthly"
   *   - limit?: number - 最大数据条数
   * @returns Promise<HistoryData[]> - 历史数据数组，每个元素包含：
   *   - date: string - 交易日期
   *   - open_price: number - 开盘价
   *   - close_price: number - 收盘价
   *   - high_price: number - 最高价
   *   - low_price: number - 最低价
   *   - volume: number - 成交量
   *   - turnover: number - 成交额
   * @throws Error - 当API调用失败或数据获取失败时抛出错误
   *
   * @example
   * ```typescript
   * const historyData = await stockService.getHistoryData("000001", {
   *   start_date: "2024-01-01",
   *   end_date: "2024-12-31",
   *   period: "daily"
   * });
   * console.log(historyData.length); // 历史数据条数
   * ```
   */
  async getHistoryData(
    stockCode: string,
    params?: HistoryParams
  ): Promise<HistoryData[]> {
    const response = await withRetry(async () => {
      return httpClient.get<ApiResponse<{ data: HistoryData[] }>>(
        `${this.basePath}/${stockCode}/history`,
        { params }
      );
    });

    if (!response.data.success) {
      throw new Error(typeof response.data.error === 'string' ? response.data.error : response.data.error?.message || '获取历史数据失败');
    }

    return response.data.data!.data;
  }

  /**
   * 获取实时行情
   */
  async getRealtimeData(
    stockCode: string
  ): Promise<StockDetail['realtime_data']> {
    const response = await withRetry(async () => {
      return httpClient.get<
        ApiResponse<{ realtime_data: StockDetail['realtime_data'] }>
      >(`${this.basePath}/${stockCode}/realtime`);
    });

    if (!response.data.success) {
      throw new Error(typeof response.data.error === 'string' ? response.data.error : response.data.error?.message || '获取实时数据失败');
    }

    return response.data.data!.realtime_data;
  }

  /**
   * 健康检查
   */
  async healthCheck(): Promise<{ status: string; message: string }> {
    const response = await httpClient.get<{ status: string; message: string }>(
      `${this.basePath}/health`
    );
    return response.data;
  }
}

// 创建股票服务实例
export const stockService = new StockService();
