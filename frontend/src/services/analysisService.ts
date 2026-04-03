import { httpClient, ApiResponse, withRetry } from './api';

// 技术指标结果接口
export interface IndicatorResult {
  name: string;
  values: { [key: string]: any };
  signal?: string;
  description?: string;
}

// 技术分析请求参数
export interface TechnicalAnalysisRequest {
  stock_code: string;
  indicators: string[];
  period?: string;
  limit?: number;
}

// 技术分析响应
export interface TechnicalAnalysisResponse {
  stock_code: string;
  stock_name?: string;
  indicators: IndicatorResult[];
  analysis_time: string;
  period: string;
  data_points: number;
}

// 批量操作接口
export interface BatchOperation {
  action: string;
  stock_code: string;
  params?: { [key: string]: any };
}

export interface BatchOperationResult {
  operation_id: string;
  action: string;
  stock_code: string;
  success: boolean;
  data?: any;
  error?: string;
  execution_time?: string;
}

export interface BatchAnalysisResponse {
  total_operations: number;
  successful_operations: number;
  failed_operations: number;
  results: BatchOperationResult[];
  execution_summary: {
    total_time: string;
    average_time_per_operation: string;
  };
}

// AI分析请求参数
export interface AIAnalysisRequest {
  stock_code: string;
  analysis_type: string;
  model?: string;
  time_range?: string;
  include_technical?: boolean;
}

// AI分析响应
export interface AIAnalysisResponse {
  stock_code: string;
  stock_name?: string;
  analysis_type: string;
  model: string;
  summary: string;
  recommendation: string;
  confidence: number;
  risk_level: string;
  key_points: string[];
  technical_support?: { [key: string]: any };
  sentiment_analysis?: {
    score: number;
    label: string;
    confidence: number;
    market_alignment: boolean;
  };
  risk_assessment?: {
    score: number;
    level: string;
    factors: string[];
    volatility_risk: number;
  };
  prediction_results?: {
    short_term: {
      direction: string;
      strength: number;
      confidence: number;
    };
  };
  analysis_time: string;
}

// 技术分析服务类
export class AnalysisService {
  private readonly basePath = '/api/v1/analysis';

  /**
   * 技术指标分析
   */
  async technicalAnalysis(request: TechnicalAnalysisRequest): Promise<TechnicalAnalysisResponse> {
    const response = await withRetry(async () => {
      return httpClient.post<ApiResponse<TechnicalAnalysisResponse>>(
        `${this.basePath}/technical`,
        request,
      );
    });

    if (!response.data.success) {
      throw new Error(typeof response.data.error === 'string' ? response.data.error : response.data.error?.message || '技术分析失败');
    }

    return response.data.data!;
  }

  /**
   * 批量分析
   */
  async batchAnalysis(operations: BatchOperation[]): Promise<BatchAnalysisResponse> {
    const response = await withRetry(async () => {
      return httpClient.post<ApiResponse<BatchAnalysisResponse>>(
        `${this.basePath}/batch`,
        { operations },
      );
    });

    if (!response.data.success) {
      throw new Error(typeof response.data.error === 'string' ? response.data.error : response.data.error?.message || '批量分析失败');
    }

    return response.data.data!;
  }

  // AI分析方法已移除，请使用其他AI服务进行AI分析

  /**
   * AI分析反馈
   */
  async submitFeedback(analysisId: number, rating: number, feedbackText?: string): Promise<any> {
    const response = await withRetry(async () => {
      return httpClient.post<ApiResponse<any>>(
        `${this.basePath}/feedback`,
        {
          analysis_id: analysisId,
          user_rating: rating,
          feedback_text: feedbackText,
        },
      );
    });

    if (!response.data.success) {
      throw new Error(typeof response.data.error === 'string' ? response.data.error : response.data.error?.message || '提交反馈失败');
    }

    return response.data.data!;
  }

  /**
   * 获取支持的技术指标列表
   */
  getSupportedIndicators(): string[] {
    return ['MA', 'EMA', 'RSI', 'MACD', 'KDJ', 'BOLL', 'CCI', 'ROC', 'WILLR'];
  }

  /**
   * 获取支持的AI分析类型
   */
  getSupportedAnalysisTypes(): { value: string; label: string; description: string }[] {
    return [
      {
        value: 'trend',
        label: '趋势分析',
        description: '专注于价格趋势方向和强度分析',
      },
      {
        value: 'pattern',
        label: '形态分析',
        description: '识别K线形态和技术图形',
      },
      {
        value: 'support_resistance',
        label: '支撑阻力分析',
        description: '关键价位识别和交易策略',
      },
      {
        value: 'volatility',
        label: '波动性分析',
        description: '风险评估和波动率分析',
      },
      {
        value: 'comprehensive',
        label: '综合分析',
        description: '全方位多维度分析',
      },
      {
        value: 'industry',
        label: '行业分析',
        description: '行业板块整体分析和股票推荐',
      },
    ];
  }
}

// 创建分析服务实例
export const analysisService = new AnalysisService();