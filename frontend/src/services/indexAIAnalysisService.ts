/**
 * 指数AI分析服务
 * ================
 * 
 * 专门处理指数AI分析报告的前端服务，与技术分析模块完全独立。
 * 
 * 功能特性：
 * - 生成指数AI分析报告
 * - 获取指数AI分析报告
 * - 更新指数AI分析报告
 * - 完整的错误处理和类型安全
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 请求接口
export interface IndexAIAnalysisRequest {
  index_name: string;
  force_regenerate?: boolean;
}

export interface IndexAIReportUpdateRequest {
  analysis_report: string;
}

// 响应接口
export interface IndexAIAnalysisResponse {
  success: boolean;
  message: string;
  index_code: string;
  index_name: string;
  report_content?: string;
  generated_at?: string;
}

export interface IndexAIReportResponse {
  stock_code: string;
  stock_name: string;
  analysis_report?: string;
  report_status: string;
  generation_completed_at?: string;
  updated_at?: string;
}

export interface SupportedIndicesResponse {
  success: boolean;
  message: string;
  supported_indices: Array<{
    code: string;
    name: string;
    description: string;
  }>;
  total_count: number;
}

// 指数信息映射
export const INDEX_MAPPING: Record<string, string> = {
  '1A0001': '上证指数',
  '399001': '深证成指',
  '1B0300': '沪深300',
  '399006': '创业板指'
};

class IndexAIAnalysisService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 生成指数AI分析报告
   */
  async generateIndexAIReport(
    indexCode: string,
    request: IndexAIAnalysisRequest
  ): Promise<IndexAIAnalysisResponse> {
    try {
      console.log(`[IndexAIAnalysisService] 生成指数AI分析报告: ${indexCode}`, request);

      const response = await fetch(`${this.baseURL}/api/v1/index-analysis/${indexCode}/generate-report`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result: IndexAIAnalysisResponse = await response.json();
      console.log(`[IndexAIAnalysisService] 生成指数AI分析报告成功: ${indexCode}`, result);
      
      return result;

    } catch (error) {
      console.error(`[IndexAIAnalysisService] 生成指数AI分析报告失败: ${indexCode}`, error);
      throw error;
    }
  }

  /**
   * 获取指数AI分析报告
   */
  async getIndexAIReport(indexCode: string): Promise<IndexAIReportResponse> {
    try {
      console.log(`[IndexAIAnalysisService] 获取指数AI分析报告: ${indexCode}`);

      const response = await fetch(`${this.baseURL}/api/v1/index-analysis/${indexCode}/report`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        if (response.status === 404) {
          throw new Error(`未找到指数 ${indexCode} 的AI分析报告`);
        }
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result: IndexAIReportResponse = await response.json();
      console.log(`[IndexAIAnalysisService] 获取指数AI分析报告成功: ${indexCode}`, result);
      
      return result;

    } catch (error) {
      console.error(`[IndexAIAnalysisService] 获取指数AI分析报告失败: ${indexCode}`, error);
      throw error;
    }
  }

  /**
   * 更新指数AI分析报告
   */
  async updateIndexAIReport(
    indexCode: string,
    request: IndexAIReportUpdateRequest
  ): Promise<IndexAIReportResponse> {
    try {
      console.log(`[IndexAIAnalysisService] 更新指数AI分析报告: ${indexCode}`);

      const response = await fetch(`${this.baseURL}/api/v1/index-analysis/${indexCode}/report`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result: IndexAIReportResponse = await response.json();
      console.log(`[IndexAIAnalysisService] 更新指数AI分析报告成功: ${indexCode}`, result);
      
      return result;

    } catch (error) {
      console.error(`[IndexAIAnalysisService] 更新指数AI分析报告失败: ${indexCode}`, error);
      throw error;
    }
  }

  /**
   * 获取支持的指数列表
   */
  async getSupportedIndices(): Promise<SupportedIndicesResponse> {
    try {
      console.log(`[IndexAIAnalysisService] 获取支持的指数列表`);

      const response = await fetch(`${this.baseURL}/api/v1/index-analysis/supported-indices`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result: SupportedIndicesResponse = await response.json();
      console.log(`[IndexAIAnalysisService] 获取支持的指数列表成功`, result);
      
      return result;

    } catch (error) {
      console.error(`[IndexAIAnalysisService] 获取支持的指数列表失败`, error);
      throw error;
    }
  }

  /**
   * 通过AI报告API获取指数报告
   */
  async getIndexReportViaAIReports(indexCode: string): Promise<IndexAIReportResponse> {
    try {
      console.log(`[IndexAIAnalysisService] 通过AI报告API获取指数报告: ${indexCode}`);

      const response = await fetch(`${this.baseURL}/api/v1/ai-reports/index/${indexCode}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        if (response.status === 404) {
          throw new Error(`未找到指数 ${indexCode} 的AI分析报告`);
        }
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result: IndexAIReportResponse = await response.json();
      console.log(`[IndexAIAnalysisService] 通过AI报告API获取指数报告成功: ${indexCode}`, result);
      
      return result;

    } catch (error) {
      console.error(`[IndexAIAnalysisService] 通过AI报告API获取指数报告失败: ${indexCode}`, error);
      throw error;
    }
  }

  /**
   * 通过AI报告API更新指数报告
   */
  async updateIndexReportViaAIReports(
    indexCode: string,
    request: IndexAIReportUpdateRequest
  ): Promise<IndexAIReportResponse> {
    try {
      console.log(`[IndexAIAnalysisService] 通过AI报告API更新指数报告: ${indexCode}`);

      const response = await fetch(`${this.baseURL}/api/v1/ai-reports/index/${indexCode}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const result: IndexAIReportResponse = await response.json();
      console.log(`[IndexAIAnalysisService] 通过AI报告API更新指数报告成功: ${indexCode}`, result);
      
      return result;

    } catch (error) {
      console.error(`[IndexAIAnalysisService] 通过AI报告API更新指数报告失败: ${indexCode}`, error);
      throw error;
    }
  }

  /**
   * 获取指数名称
   */
  getIndexName(indexCode: string): string {
    return INDEX_MAPPING[indexCode] || `指数${indexCode}`;
  }

  /**
   * 验证指数代码是否支持
   */
  isIndexSupported(indexCode: string): boolean {
    return indexCode in INDEX_MAPPING;
  }

  /**
   * 获取所有支持的指数代码
   */
  getSupportedIndexCodes(): string[] {
    return Object.keys(INDEX_MAPPING);
  }

  /**
   * 获取所有支持的指数信息
   */
  getSupportedIndexInfo(): Array<{ code: string; name: string }> {
    return Object.entries(INDEX_MAPPING).map(([code, name]) => ({ code, name }));
  }
}

// 创建服务实例
const indexAIAnalysisService = new IndexAIAnalysisService();

export default indexAIAnalysisService;
export { IndexAIAnalysisService };
