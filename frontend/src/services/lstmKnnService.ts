/**
 * LSTM-KNN 服务
 * =============
 * 提供 LSTM-KNN 混合模型相关的 API 调用方法
 */

import {
  ApiResponse,
  PredictionsResponse,
  CrossComparisonResponse,
  MagicNineTurnResponse,
  LstmAIAnalysisResponse,
  LstmAIDatesResponse,
  TrainingConfigRequest,
  TrainingRequest,
  TrainingResponse,
  TrainingStatus,
  PredictionRequest,
  PredictionResponse,
  ModelListResponse,
  EvaluationRequest,
  EvaluationResponse,
} from '../types/lstmKnn';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1/lstm';

class LstmKnnService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 获取 LSTM 预测结果（lstm_knn_yc 表）
   */
  async getPredictions(): Promise<ApiResponse<PredictionsResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/predictions`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: PredictionsResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取 LSTM 预测结果失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取预测结果失败',
      };
    }
  }

  /**
   * 获取交叉比对结果（lstm_knn_all 表）
   */
  async getAllPredictions(): Promise<ApiResponse<CrossComparisonResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/all-predictions`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: CrossComparisonResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取交叉比对结果失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取交叉比对结果失败',
      };
    }
  }

  /**
   * 获取神奇九转结果
   */
  async getMagicNineTurnResults(): Promise<ApiResponse<MagicNineTurnResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/magic-nine-turn`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        // 404 表示后端尚未实现该功能，静默返回空结果
        if (response.status === 404) {
          return {
            success: false,
            error: '神奇九转功能尚未启用',
          };
        }
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: MagicNineTurnResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      // 非 404 错误才打印日志
      if (error instanceof Error && !error.message.includes('404')) {
        console.error('获取神奇九转结果失败:', error);
      }
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取神奇九转结果失败',
      };
    }
  }

  /**
   * 获取 AI 分析报告可用日期列表
   */
  async getAIDates(): Promise<ApiResponse<LstmAIDatesResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/cross-compare/ai-analysis/dates`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: LstmAIDatesResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取 AI 分析日期失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取 AI 分析日期失败',
      };
    }
  }

  /**
   * 获取最新 AI 分析报告
   */
  async getLatestAIAnalysis(): Promise<ApiResponse<LstmAIAnalysisResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/cross-compare/ai-analysis/latest`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: LstmAIAnalysisResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取最新 AI 分析报告失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取最新 AI 分析报告失败',
      };
    }
  }

  /**
   * 按日期获取 AI 分析报告
   */
  async getAIAnalysisByDate(date: string): Promise<ApiResponse<LstmAIAnalysisResponse>> {
    try {
      const url = new URL(`${this.baseURL}/cross-compare/ai-analysis/by-date`);
      url.searchParams.append('date', date);

      const response = await fetch(url.toString(), {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data: LstmAIAnalysisResponse = await response.json();
      return {
        success: true,
        data,
      };
    } catch (error) {
      console.error('获取指定日期 AI 分析报告失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取 AI 分析报告失败',
      };
    }
  }

  /**
   * 分析交叉比对结果
   */
  async analyzeCrossComparisonResults(): Promise<ApiResponse<LstmAIAnalysisResponse>> {
    return this.getLatestAIAnalysis();
  }

  /**
   * 执行评估（回测）
   */
  async runEvaluation(
    request: EvaluationRequest
  ): Promise<ApiResponse<EvaluationResponse>> {
    return this.post<EvaluationResponse>('/evaluation/backtest', request);
  }

  /**
   * 创建训练配置
   */
  async createTrainingConfig(
    request: TrainingConfigRequest
  ): Promise<ApiResponse<any>> {
    return this.post('/training/config', request);
  }

  /**
   * 启动训练
   */
  async startTraining(
    request: TrainingRequest
  ): Promise<ApiResponse<TrainingResponse>> {
    return this.post<TrainingResponse>('/training/start', request);
  }

  /**
   * 获取训练状态
   */
  async getTrainingStatus(
    modelVersionId: number
  ): Promise<ApiResponse<TrainingStatus>> {
    return this.get<TrainingStatus>(`/training/status/${modelVersionId}`);
  }

  /**
   * 运行预测
   */
  async runPrediction(
    request: PredictionRequest
  ): Promise<ApiResponse<PredictionResponse>> {
    return this.post<PredictionResponse>('/prediction/run', request);
  }

  /**
   * 获取模型列表
   */
  async listModels(
    stockCode: string,
    period: string = 'daily'
  ): Promise<ApiResponse<ModelListResponse>> {
    return this.get<ModelListResponse>(`/prediction/models/${stockCode}?period=${period}`);
  }

  /**
   * 执行回测
   */
  async runBacktest(
    request: EvaluationRequest
  ): Promise<ApiResponse<EvaluationResponse>> {
    return this.post<EvaluationResponse>('/evaluation/backtest', request);
  }

  /**
   * 获取交叉比对结果（别名）
   */
  async getCrossComparisonResults(): Promise<ApiResponse<CrossComparisonResponse>> {
    return this.getAllPredictions();
  }

  /**
   * 获取可用 AI 分析日期
   */
  async getAvailableAIAnalysisDates(): Promise<ApiResponse<LstmAIDatesResponse>> {
    return this.getAIDates();
  }

  /**
   * 通用 GET 请求方法
   */
  private async get<T>(url: string): Promise<ApiResponse<T>> {
    const response = await fetch(`${this.baseURL}${url}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
    }

    return {
      success: true,
      data: await response.json() as T,
    };
  }

  /**
   * 通用 POST 请求方法
   */
  private async post<T>(url: string, data?: any): Promise<ApiResponse<T>> {
    const response = await fetch(`${this.baseURL}${url}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: data ? JSON.stringify(data) : undefined,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
    }

    return {
      success: true,
      data: await response.json() as T,
    };
  }
}

// 导出单例
const lstmKnnService = new LstmKnnService();
export default lstmKnnService;
