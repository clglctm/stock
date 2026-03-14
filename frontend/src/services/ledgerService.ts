import { SortResult } from '../contexts/AppContext';

// API 基础配置
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 台账查询服务接口
export interface LedgerQueryParams {
  page?: number;
  limit?: number;
  sort_by?: 'sequence_number' | 'value' | 'stock_code';
  sort_order?: 'asc' | 'desc';
  search?: string;
}

export interface LedgerResponse {
  success: boolean;
  data: SortResult[];
  meta: {
    total: number;
    page: number;
    limit: number;
    total_pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
  message: string;
}

export interface LedgerStatistics {
  totalStocks: number;
  averageValue: number;
  maxValue: number;
  minValue: number;
  topPerformer: SortResult | null;
  bottomPerformer: SortResult | null;
  valueDistribution: {
    excellent: number; // 前20%
    good: number;      // 20%-40%
    average: number;   // 40%-60%
    below: number;     // 60%-80%
    poor: number;      // 后20%
  };
}

// 台账查询服务类
class LedgerService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  // 获取神奇得分排序
  async getMagicSortLedger(params: LedgerQueryParams = {}): Promise<LedgerResponse> {
    try {
      const queryString = this.buildQueryString(params);
      const response = await fetch(`${this.baseURL}/api/v1/stocks/financial-data/sort-results?sort_type=magicSort&${queryString}`);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      if (result.success) {
        return {
          success: true,
          data: result.data.data,
          meta: result.data.statistics,
          message: result.message
        };
      } else {
        throw new Error(result.message || '获取数据失败');
      }
    } catch (error) {
      console.error('获取神奇得分台账失败:', error);
      return {
        success: false,
        data: [],
        meta: {
          total: 0,
          page: 1,
          limit: 20,
          total_pages: 0,
          has_next: false,
          has_prev: false,
        },
        message: error instanceof Error ? error.message : '获取神奇得分台账失败',
      };
    }
  }

  // 获取ROC排序台账
  async getROCLedger(params: LedgerQueryParams = {}): Promise<LedgerResponse> {
    try {
      const queryString = this.buildQueryString(params);
      const response = await fetch(`${this.baseURL}/api/v1/stocks/financial-data/sort-results?sort_type=roc&${queryString}`);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      if (result.success) {
        return {
          success: true,
          data: result.data.data,
          meta: result.data.statistics,
          message: result.message
        };
      } else {
        throw new Error(result.message || '获取数据失败');
      }
    } catch (error) {
      console.error('获取ROC台账失败:', error);
      return {
        success: false,
        data: [],
        meta: {
          total: 0,
          page: 1,
          limit: 20,
          total_pages: 0,
          has_next: false,
          has_prev: false,
        },
        message: error instanceof Error ? error.message : '获取ROC台账失败',
      };
    }
  }

  // 获取ROE排序台账
  async getROELedger(params: LedgerQueryParams = {}): Promise<LedgerResponse> {
    try {
      const queryString = this.buildQueryString(params);
      const response = await fetch(`${this.baseURL}/api/v1/stocks/financial-data/sort-results?sort_type=roe&${queryString}`);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      if (result.success) {
        return {
          success: true,
          data: result.data.data,
          meta: result.data.statistics,
          message: result.message
        };
      } else {
        throw new Error(result.message || '获取数据失败');
      }
    } catch (error) {
      console.error('获取ROE台账失败:', error);
      return {
        success: false,
        data: [],
        meta: {
          total: 0,
          page: 1,
          limit: 20,
          total_pages: 0,
          has_next: false,
          has_prev: false,
        },
        message: error instanceof Error ? error.message : '获取ROE台账失败',
      };
    }
  }

  // 批量获取所有台账数据
  async getAllLedgers(params: LedgerQueryParams = {}): Promise<{
    magicSort: LedgerResponse;
    roc: LedgerResponse;
    roe: LedgerResponse;
  }> {
    try {
      const [magicSort, roc, roe] = await Promise.all([
        this.getMagicSortLedger(params),
        this.getROCLedger(params),
        this.getROELedger(params),
      ]);

      return { magicSort, roc, roe };
    } catch (error) {
      console.error('批量获取台账数据失败:', error);
      throw error;
    }
  }

  // 搜索股票
  async searchStock(query: string, type: 'magicSort' | 'roc' | 'roe' = 'magicSort'): Promise<SortResult[]> {
    try {
      const params: LedgerQueryParams = {
        search: query,
        limit: 50,
      };

      let response: LedgerResponse;
      
      switch (type) {
        case 'magicSort':
          response = await this.getMagicSortLedger(params);
          break;
        case 'roc':
          response = await this.getROCLedger(params);
          break;
        case 'roe':
          response = await this.getROELedger(params);
          break;
        default:
          response = await this.getMagicSortLedger(params);
      }

      return response.success ? response.data : [];
    } catch (error) {
      console.error('搜索股票失败:', error);
      return [];
    }
  }

  // 获取台账统计信息
  getLedgerStatistics(data: SortResult[]): LedgerStatistics {
    if (data.length === 0) {
      return {
        totalStocks: 0,
        averageValue: 0,
        maxValue: 0,
        minValue: 0,
        topPerformer: null,
        bottomPerformer: null,
        valueDistribution: {
          excellent: 0,
          good: 0,
          average: 0,
          below: 0,
          poor: 0,
        },
      };
    }

    const values = data.map(item => item.value);
    const sortedData = [...data].sort((a, b) => b.value - a.value);
    
    const totalStocks = data.length;
    const averageValue = values.reduce((sum, val) => sum + val, 0) / values.length;
    const maxValue = Math.max(...values);
    const minValue = Math.min(...values);
    const topPerformer = sortedData[0];
    const bottomPerformer = sortedData[sortedData.length - 1];

    // 计算价值分布
    const percentile20 = Math.ceil(totalStocks * 0.2);
    const percentile40 = Math.ceil(totalStocks * 0.4);
    const percentile60 = Math.ceil(totalStocks * 0.6);
    const percentile80 = Math.ceil(totalStocks * 0.8);

    const valueDistribution = {
      excellent: sortedData.slice(0, percentile20).length,
      good: sortedData.slice(percentile20, percentile40).length,
      average: sortedData.slice(percentile40, percentile60).length,
      below: sortedData.slice(percentile60, percentile80).length,
      poor: sortedData.slice(percentile80).length,
    };

    return {
      totalStocks,
      averageValue: Math.round(averageValue * 100) / 100,
      maxValue: Math.round(maxValue * 100) / 100,
      minValue: Math.round(minValue * 100) / 100,
      topPerformer: topPerformer || null,
      bottomPerformer: bottomPerformer || null,
      valueDistribution,
    };
  }

  // 导出台账数据
  exportLedgerData(data: SortResult[], type: 'magicSort' | 'roc' | 'roe'): string {
    const headers = ['序号', '股票代码', '股票名称', '数值'];
    const csvContent = [
      headers.join(','),
      ...data.map(item => [
        item.sequence_number,
        item.stock_code,
        item.stock_name,
        item.value,
      ].join(',')),
    ].join('\n');

    return csvContent;
  }

  // 下载台账数据
  downloadLedgerData(data: SortResult[], type: 'magicSort' | 'roc' | 'roe', filename?: string): void {
    const csvContent = this.exportLedgerData(data, type);
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    
    if (link.download !== undefined) {
      const url = URL.createObjectURL(blob);
      link.setAttribute('href', url);
      link.setAttribute('download', filename || `${type}_ledger_${new Date().toISOString().split('T')[0]}.csv`);
      link.style.visibility = 'hidden';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }
  }

  // 构建查询字符串
  private buildQueryString(params: LedgerQueryParams): string {
    const searchParams = new URLSearchParams();
    
    if (params.page) searchParams.append('page', params.page.toString());
    if (params.limit) searchParams.append('limit', params.limit.toString());
    if (params.sort_by) searchParams.append('sort_by', params.sort_by);
    if (params.sort_order) searchParams.append('sort_order', params.sort_order);
    if (params.search) searchParams.append('search', params.search);
    
    return searchParams.toString();
  }

  // 验证台账数据
  validateLedgerData(data: SortResult[]): boolean {
    return data.every(item => 
      item.sequence_number > 0 &&
      item.stock_code &&
      item.stock_name &&
      typeof item.value === 'number',
    );
  }
}

// 创建服务实例
export const ledgerService = new LedgerService();

// 导出服务类
export default LedgerService;
