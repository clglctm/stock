import {
  ApiResponse,
  TrainingConfigRequest,
  TrainingConfigResponse,
  TrainingRequest,
  TrainingResponse,
  TrainingStatus,
  PredictionRequest,
  PredictionResponse,
  ModelListResponse,
  EvaluationRequest,
  EvaluationResponse,
  BatchRunResponse,
  StrongSignalListResponse,
  CrossComparisonResponse,
  CrossComparisonStatsResponse,
  LstmKnnAIResponse,
  LstmKnnAIReportResponse,
  LstmKnnAIDatesResponse,
  MagicNineTurnResponse,
} from '../types/lstmKnn';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1/lstm-knn';

class LstmKnnService {
  constructor(private baseURL: string = API_BASE_URL) {}

  async createTrainingConfig(
    request: TrainingConfigRequest
  ): Promise<ApiResponse<TrainingConfigResponse>> {
    return this.post<TrainingConfigResponse>('/training/config', request);
  }

  async startTraining(
    request: TrainingRequest
  ): Promise<ApiResponse<TrainingResponse>> {
    return this.post<TrainingResponse>('/training/start', request);
  }

  async getTrainingStatus(
    modelVersionId: number
  ): Promise<ApiResponse<TrainingStatus>> {
    return this.get<TrainingStatus>(`/training/status/${modelVersionId}`);
  }

  async runPrediction(
    request: PredictionRequest
  ): Promise<ApiResponse<PredictionResponse>> {
    return this.post<PredictionResponse>('/prediction/run', request);
  }

  async listModels(
    stockCode: string,
    period: string
  ): Promise<ApiResponse<ModelListResponse>> {
    return this.get<ModelListResponse>(`/models/${stockCode}/${period}`);
  }

  async runEvaluation(
    request: EvaluationRequest
  ): Promise<ApiResponse<EvaluationResponse>> {
    return this.post<EvaluationResponse>('/evaluation/report', request);
  }

  async runBatchPrediction(): Promise<ApiResponse<BatchRunResponse>> {
    return this.post<BatchRunResponse>('/batch/run', {});
  }

  async getLatestSignals(): Promise<ApiResponse<StrongSignalListResponse>> {
    return this.get<StrongSignalListResponse>('/signal/latest');
  }

  async crossCompareSignals(): Promise<
    ApiResponse<CrossComparisonStatsResponse>
  > {
    return this.post<CrossComparisonStatsResponse>('/cross-compare', {});
  }

  async getCrossComparisonResults(): Promise<
    ApiResponse<CrossComparisonResponse>
  > {
    return this.get<CrossComparisonResponse>('/cross-compare/results');
  }

  async analyzeCrossComparisonResults(): Promise<
    ApiResponse<LstmKnnAIResponse>
  > {
    return this.post<LstmKnnAIResponse>('/cross-compare/ai-analysis', {});
  }

  async generatePrompt(): Promise<
    ApiResponse<{ prompt: string; total_stocks: number; message: string }>
  > {
    return this.post<{ prompt: string; total_stocks: number; message: string }>(
      '/cross-compare/ai-analysis/generate-prompt',
      {}
    );
  }

  async getLatestAIAnalysis(): Promise<ApiResponse<LstmKnnAIReportResponse>> {
    return this.get<LstmKnnAIReportResponse>(
      '/cross-compare/ai-analysis/latest'
    );
  }

  async getAvailableAIAnalysisDates(): Promise<ApiResponse<string[]>> {
    const response = await this.get<LstmKnnAIDatesResponse>(
      '/cross-compare/ai-analysis/dates'
    );
    if (response.success && response.data) {
      return {
        success: true,
        data: response.data.data || [],
      };
    }
    return {
      success: false,
      error: {
        code: 'FETCH_ERROR',
        message:
          (response.error as any)?.message ||
          response.error ||
          '获取日期列表失败',
      },
      data: [],
    };
  }

  async getAIAnalysisByDate(
    date: string
  ): Promise<ApiResponse<LstmKnnAIReportResponse>> {
    return this.get<LstmKnnAIReportResponse>(
      `/cross-compare/ai-analysis/by-date?date=${encodeURIComponent(date)}`
    );
  }

  async filterMagicNineTurn(): Promise<ApiResponse<MagicNineTurnResponse>> {
    return this.post<MagicNineTurnResponse>('/magic-nine-turn/filter', {});
  }

  async getMagicNineTurnResults(): Promise<ApiResponse<MagicNineTurnResponse>> {
    return this.get<MagicNineTurnResponse>('/magic-nine-turn/results');
  }

  private async get<T>(path: string): Promise<ApiResponse<T>> {
    try {
      const response = await fetch(`${this.baseURL}${path}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
      });
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || err.message || `HTTP ${response.status}`);
      }
      const data: T = await response.json();
      return { success: true, data };
    } catch (error) {
      return {
        success: false,
        error: {
          code: 'REQUEST_ERROR',
          message: error instanceof Error ? error.message : '请求失败',
        },
      };
    }
  }

  private async post<T>(path: string, body: unknown): Promise<ApiResponse<T>> {
    try {
      const response = await fetch(`${this.baseURL}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || err.message || `HTTP ${response.status}`);
      }
      const data: T = await response.json();
      return { success: true, data };
    } catch (error) {
      return {
        success: false,
        error: {
          code: 'REQUEST_ERROR',
          message: error instanceof Error ? error.message : '请求失败',
        },
      };
    }
  }
}

const lstmKnnService = new LstmKnnService();
export default lstmKnnService;
