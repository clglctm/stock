/**
 * 财务数据服务（简化版 - 保持向后兼容）
 * ============================================
 * 
 * 核心功能：极简的财务数据查询服务
 * 兼容性：保留必要的方法接口供其他组件使用
 */

// API 基础配置
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 导出接口定义（保持兼容性）
export interface FinancialDataRequest {
  stock_code: string;
  stock_name?: string;
  data_source?: 'akshare' | 'alpha_vantage';
}

export interface FinancialDataResponse {
  success: boolean;
  data: any | null;
  message: string;
  retryCount?: number;
  meta?: {
    timestamp: string;
    execution_time: string;
    cache_hit: boolean;
  };
}

// 财务数据服务类
class FinancialService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 查询财务数据（极简版 - 主要方法）
   */
  async viewFinancialData(stockCode: string): Promise<FinancialDataResponse> {
    try {
      if (!this.validateStockCode(stockCode)) {
        throw new Error('请输入有效的股票代码（如：000001）');
      }
      
      const url = `${this.baseURL}/api/v1/stocks/simple-query`;
      
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: stockCode,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const result: FinancialDataResponse = await response.json();
      return result;
    } catch (error) {
      console.error('查询财务数据失败:', error);
      return {
        success: false,
        data: null,
        message: error instanceof Error ? error.message : '查询财务数据失败',
      };
    }
  }

  /**
   * 获取财务数据（兼容方法 - 调用简化API）
   */
  async getFinancialData(
    request: FinancialDataRequest, 
    retryCount: number = 0,
    forceRefresh: boolean = false
  ): Promise<FinancialDataResponse> {
    // 直接调用简化查询
    return this.viewFinancialData(request.stock_code);
  }

  /**
   * 获取股票财务详细数据（兼容方法）
   */
  async getStockFinancialDetails(stockCode: string): Promise<{
    success: boolean;
    data?: any;
    error?: string;
  }> {
    try {
      if (!this.validateStockCode(stockCode)) {
        throw new Error('请输入有效的股票代码（如：000001）');
      }
      
      const result = await this.viewFinancialData(stockCode);
      
      if (result.success) {
        return {
          success: true,
          data: {
            stock_code: result.data?.stock_code,
            stock_name: result.data?.stock_name,
            indicators: result.data,
            data_source: 'akshare',
            updated_at: new Date().toISOString()
          }
        };
      } else {
        return {
          success: false,
          error: result.message
        };
      }
    } catch (error) {
      console.error('获取股票财务详细数据失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 批量获取财务数据（兼容方法 - 简化实现）
   */
  async getBatchFinancialData(stockCodes: string[], dataSource: string = 'akshare'): Promise<FinancialDataResponse> {
    console.warn('批量获取已简化，建议逐个查询');
    return {
      success: false,
      data: null,
      message: '批量获取功能已简化，请使用单个查询',
    };
  }

  /**
   * 获取数据质量信息（兼容方法 - 简化实现）
   */
  async getDataQuality(stockCode: string): Promise<FinancialDataResponse> {
    console.warn('数据质量查询已简化');
    return {
      success: false,
      data: null,
      message: '数据质量查询功能已简化',
    };
  }

  /**
   * 获取数据源状态（兼容方法 - 简化实现）
   */
  async getDataSourceStatus(): Promise<FinancialDataResponse> {
    console.warn('数据源状态查询已简化');
    return {
      success: true,
      data: {
        akshare: { status: 'active', message: '正常' }
      },
      message: '数据源正常',
    };
  }

  /**
   * 计算排序（兼容方法 - 简化实现）
   */
  async calculateRankings(): Promise<FinancialDataResponse> {
    console.warn('计算排序功能已简化');
    return {
      success: false,
      data: null,
      message: '排序计算功能已简化',
    };
  }

  /**
   * 验证股票代码格式
   */
  validateStockCode(stockCode: string): boolean {
    if (!stockCode) return false;
    const codePattern = /^\d{6}$/;
    return codePattern.test(stockCode);
  }
}

// 创建服务实例
export const financialService = new FinancialService();

// 导出服务类
export default FinancialService;
