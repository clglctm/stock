// API基础URL配置
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

export interface PromptPreviewRequest {
  stock_code: string;
  stock_name?: string;
  model?: string;
  analysis_type?: string;
  financial_data?: any;
}

export interface PromptPreviewResponse {
  success: boolean;
  data: {
    prompt: string;
    stock_code: string;
    stock_name: string;
    analysis_type: string;
    model: string;
    prompt_length: number;
    has_financial_data: boolean;
  } | null;
  message: string;
  meta: {
    execution_time: string;
    cache_hit: boolean;
    data_source: string;
  };
}

class PromptPreviewService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 预览AI分析提示词
   */
  async previewPrompt(request: PromptPreviewRequest): Promise<PromptPreviewResponse> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/analysis/ai/preview-prompt`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: request.stock_code,
          stock_name: request.stock_name,
          model: request.model || 'deepseek',
          analysis_type: request.analysis_type || 'comprehensive',
          financial_data: request.financial_data,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result: PromptPreviewResponse = await response.json();
      return result;
    } catch (error) {
      console.error('预览提示词失败:', error);
      return {
        success: false,
        data: null,
        message: error instanceof Error ? error.message : '预览提示词失败',
        meta: {
          execution_time: '0ms',
          cache_hit: false,
          data_source: 'error',
        },
      };
    }
  }
}

// 创建单例实例
export const promptPreviewService = new PromptPreviewService();
