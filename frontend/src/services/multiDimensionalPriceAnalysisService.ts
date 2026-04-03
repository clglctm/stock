/**
 * 多维价格分析服务
 * ====================
 *
 * 提供多维价格分析的API调用方法：
 * - 综合分析所有维度
 * - 获取支撑阻力位分析
 * - 获取周期检测结果
 * - 获取形态识别结果
 * - 获取历史结果
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-28
 */

const API_BASE_URL =
  (import.meta as any).env?.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

// 请求接口定义
export interface MultiDimensionalAnalysisRequest {
  stock_code: string;
  period?: string;
  start_date?: string;
  end_date?: string;
  include_pivot_points?: boolean;
  include_cycles?: boolean;
  include_patterns?: boolean;
  use_cache?: boolean;
}

export interface PivotPointRequest {
  stock_code: string;
  period?: string;
  start_date?: string;
  end_date?: string;
  vwap_window?: number;
  alpha_window?: number;
}

export interface WaveletCycleRequest {
  stock_code: string;
  period?: string;
  start_date?: string;
  end_date?: string;
  min_scale?: number;
  max_scale?: number;
  significance_threshold?: number;
}

export interface PatternRecognitionRequest {
  stock_code: string;
  period?: string;
  start_date?: string;
  end_date?: string;
  pattern_types?: string[];
  confidence_threshold?: number;
}

// 响应接口定义
export interface PivotPointLevel {
  trade_date: string;
  pivot_base: number;
  resistance_1: number;
  resistance_2: number;
  support_1: number;
  support_2: number;
  alpha_factor: number;
  market_regime: string;
}

export interface PivotPointResponse {
  stock_code: string;
  period: string;
  start_date: string;
  end_date: string;
  levels: PivotPointLevel[];
  current_pivot: PivotPointLevel | null;
  market_regime: string;
}

export interface WaveletCycle {
  cycle_period_days: number;
  cycle_scale: number;
  cycle_power: number;
  cycle_significance: number;
  cycle_stability: number;
  cycle_start_date?: string;
  cycle_end_date?: string;
}

export interface WaveletCycleResponse {
  stock_code: string;
  period: string;
  start_date: string;
  end_date: string;
  cycles: WaveletCycle[];
  dominant_cycle: WaveletCycle | null;
  wavelet_power_matrix?: number[][];
}

export interface PricePattern {
  pattern_type: string;
  pattern_confidence: number;
  pattern_start_date: string;
  pattern_end_date: string;
  pattern_features: Record<string, any>;
}

export interface PatternRecognitionResponse {
  stock_code: string;
  period: string;
  start_date: string;
  end_date: string;
  patterns: PricePattern[];
  total_patterns: number;
}

export interface TradingDecisionVisualContext {
  latest_close?: number | null;
  support_zone?: [number, number] | null;
  resistance_zone?: [number, number] | null;
  market_regime?: string | null;
  volatility_factor?: number | null;
}

export interface TradingDecision {
  entry_price?: number | null;
  target_price_primary?: number | null;
  target_price_secondary?: number | null;
  stop_loss_price?: number | null;
  risk_level: 'low' | 'medium' | 'high';
  reward_risk_ratio?: number | null;
  decision_summary: string[];
  action_script: string;
  risk_warnings: string[];
  rationale_markdown: string;
  visual_context?: TradingDecisionVisualContext | null;
}

export interface MultiDimensionalAnalysisResponse {
  success: boolean;
  message: string;
  stock_code: string;
  period: string;
  start_date: string;
  end_date: string;
  pivot_points: PivotPointResponse | null;
  wavelet_cycles: WaveletCycleResponse | null;
  patterns: PatternRecognitionResponse | null;
  trading_decision: TradingDecision | null;
  analysis_time: number;
  timestamp: string;
}

class MultiDimensionalPriceAnalysisService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 综合分析所有维度
   */
  async analyzeAllDimensions(
    request: MultiDimensionalAnalysisRequest
  ): Promise<MultiDimensionalAnalysisResponse> {
    try {
      const response = await fetch(
        `${this.baseURL}/multi-dimensional-analysis/analyze`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            stock_code: request.stock_code,
            period: request.period || 'daily',
            start_date: request.start_date,
            end_date: request.end_date,
            include_pivot_points: request.include_pivot_points !== false,
            include_cycles: request.include_cycles !== false,
            include_patterns: request.include_patterns !== false,
            use_cache: request.use_cache !== false,
          }),
        }
      );

      if (!response.ok) {
        const errorData = await response
          .json()
          .catch(() => ({ detail: '请求失败' }));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('综合分析失败:', error);
      throw error;
    }
  }

  /**
   * 获取支撑阻力位分析
   */
  async getPivotPoints(
    request: PivotPointRequest
  ): Promise<PivotPointResponse> {
    try {
      const response = await fetch(
        `${this.baseURL}/multi-dimensional-analysis/pivot-points`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            stock_code: request.stock_code,
            period: request.period || 'daily',
            start_date: request.start_date,
            end_date: request.end_date,
            vwap_window: request.vwap_window || 20,
            alpha_window: request.alpha_window || 20,
          }),
        }
      );

      if (!response.ok) {
        const errorData = await response
          .json()
          .catch(() => ({ detail: '请求失败' }));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('获取支撑阻力位失败:', error);
      throw error;
    }
  }

  /**
   * 获取周期检测结果
   */
  async getWaveletCycles(
    request: WaveletCycleRequest
  ): Promise<WaveletCycleResponse> {
    try {
      const response = await fetch(
        `${this.baseURL}/multi-dimensional-analysis/cycles`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            stock_code: request.stock_code,
            period: request.period || 'daily',
            start_date: request.start_date,
            end_date: request.end_date,
            min_scale: request.min_scale || 1,
            max_scale: request.max_scale || 128,
            significance_threshold: request.significance_threshold || 0.7,
          }),
        }
      );

      if (!response.ok) {
        const errorData = await response
          .json()
          .catch(() => ({ detail: '请求失败' }));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('获取周期检测失败:', error);
      throw error;
    }
  }

  /**
   * 获取形态识别结果
   */
  async recognizePatterns(
    request: PatternRecognitionRequest
  ): Promise<PatternRecognitionResponse> {
    try {
      const response = await fetch(
        `${this.baseURL}/multi-dimensional-analysis/patterns`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            stock_code: request.stock_code,
            period: request.period || 'daily',
            start_date: request.start_date,
            end_date: request.end_date,
            pattern_types: request.pattern_types,
            confidence_threshold: request.confidence_threshold || 0.85,
          }),
        }
      );

      if (!response.ok) {
        const errorData = await response
          .json()
          .catch(() => ({ detail: '请求失败' }));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('获取形态识别失败:', error);
      throw error;
    }
  }

  /**
   * 流式分析（SSE）
   */
  streamAnalysis(
    stockCode: string,
    callback: (data: any) => void,
    period: string = 'daily'
  ): EventSource {
    const eventSource = new EventSource(
      `${this.baseURL}/multi-dimensional-analysis/stream/${stockCode}?period=${period}`
    );

    eventSource.onmessage = event => {
      try {
        const data = JSON.parse(event.data);
        callback(data);
      } catch (error) {
        console.error('解析流式数据失败:', error);
      }
    };

    eventSource.onerror = error => {
      console.error('流式连接错误:', error);
      eventSource.close();
    };

    return eventSource;
  }

  /**
   * 获取历史结果
   */
  async getHistoryResults(
    stockCode: string,
    period: string = 'daily'
  ): Promise<MultiDimensionalAnalysisResponse | null> {
    try {
      const response = await fetch(
        `${this.baseURL}/multi-dimensional-analysis/history/${stockCode}?period=${period}`
      );

      if (!response.ok) {
        if (response.status === 404) {
          return null;
        }
        const errorData = await response
          .json()
          .catch(() => ({ detail: '请求失败' }));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      const result = await response.json();
      if (result.success && result.data) {
        return result.data;
      }
      return null;
    } catch (error) {
      console.error('获取历史结果失败:', error);
      return null;
    }
  }
}

// 导出单例
const multiDimensionalPriceAnalysisService =
  new MultiDimensionalPriceAnalysisService();
export default multiDimensionalPriceAnalysisService;
