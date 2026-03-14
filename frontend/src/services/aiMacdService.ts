/**
 * 前端AI MACD服务
 * ================
 * 
 * 功能特性：
 * - AI增强MACD分析
 * - 信号强度计算
 * - 参数优化
 * - 回测结果获取
 * - 实时数据更新
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { apiClient } from '../core/apiClient';

// 类型定义
export interface KlineData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

// 兼容性类型定义
export interface MACDData {
  dates: string[];
  dif: number[];
  dea: number[];
  macdHist: number[];
}

export interface MACDSignal {
  id: string;
  type: string;
  position: 'bullish' | 'bearish' | 'neutral';
  strength: number;
  confidence: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  timestamp: string;
  dif_value: number;
  dea_value: number;
  histogram_value: number;
  ai_advice: string;
  technical_factors: Record<string, number>;
  timeframe: string;
}

export interface AIAnalysis {
  overall_recommendation: string;
  overall_confidence: number;
  risk_assessment: string;
  ai_insights: string;
  technical_factors: Record<string, number>;
  market_context: string;
}

export interface AIMACDAnalysisResponse {
  stock_code: string;
  stock_name: string;
  macd_data: MACDData;
  signals: MACDSignal[];
  ai_analysis: AIAnalysis;
  backtest_summary: Record<string, any>;
  analysis_timestamp: string;
}

export interface AISignal {
  id: string;
  type: string;
  position: 'bullish' | 'bearish' | 'neutral';
  strength: number;
  confidence: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  timestamp: string;
  dif_value: number;
  dea_value: number;
  histogram_value: number;
  ai_advice: string;
  technical_factors: Record<string, number>;
  timeframe: string;
}

export interface MultiTimeframeData {
  timeframe: string;
  signals: AISignal[];
  strength: {
    strength: number;
    confidence: number;
    risk_level: string;
    ai_advice: string;
    market_context: string;
  };
}

export interface AIEnhancedMACDResult {
  stock_code: string;
  stock_name: string;
  multi_timeframe_data: MultiTimeframeData[];
  fused_signals: AISignal[];
  overall_recommendation: string;
  overall_confidence: number;
  risk_assessment: string;
  ai_insights: string;
  backtest_summary: Record<string, any>;
}

export interface SignalStrength {
  strength: number;
  confidence: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  quality_score: number;
  reliability: number;
  market_context: string;
  ai_advice: string;
  technical_factors: Record<string, number>;
  fundamental_factors: Record<string, number>;
}

export interface BacktestResult {
  id: number;
  stock_code: string;
  stock_name: string;
  period: string;
  start_date: string;
  end_date: string;
  macd_params: Record<string, any>;
  total_signals: number;
  profitable_signals: number;
  loss_signals: number;
  breakeven_signals: number;
  success_rate: number;
  total_return: number;
  average_return: number;
  max_profit: number;
  max_loss: number;
  profit_factor: number;
  sharpe_ratio: number;
  max_drawdown: number;
  risk_metrics: Record<string, number>;
  average_holding_period: number;
  win_rate: number;
  loss_rate: number;
  backtest_summary: string;
  recommendations: string[];
  created_at: string;
}

export interface OptimizedParams {
  fast: number;
  slow: number;
  signal: number;
  confidence: number;
  expected_performance: number;
  volatility_adjustment: number;
  stock_characteristics: Record<string, any>;
}

export interface MarketEnvironment {
  volatility_regime: string;
  trend_regime: string;
  market_stress: number;
  liquidity_level: string;
  sector_performance: string;
  environment_score: number;
  risk_level: string;
  trading_recommendations: string[];
  timestamp: string;
}

export interface PerformanceSummary {
  stock_code: string;
  period: string;
  total_signals: number;
  signal_types: Record<string, number>;
  risk_levels: Record<string, number>;
  average_strength: number;
  average_confidence: number;
  latest_backtest: Record<string, any> | null;
  summary_timestamp: string;
}

// API请求接口
export interface AIMACDAnalysisRequest {
  stock_code: string;
  stock_name?: string;
  timeframes?: string[];
  macd_params?: Record<string, number>;
  include_backtest?: boolean;
  backtest_period?: string;
  save_results?: boolean;
}

export interface ParameterOptimizationRequest {
  stock_code: string;
  optimization_type?: string;
  market_condition?: Record<string, any>;
  original_params?: Record<string, number>;
  historical_data?: KlineData[];
}

export interface SignalStrengthRequest {
  signal: Record<string, any>;
  macd_data: Record<string, any>;
  kline_data: KlineData[];
  market_context?: Record<string, any>;
}

// API响应接口
export interface APIResponse<T> {
  success: boolean;
  message: string;
  data: T;
}

export interface ErrorResponse {
  success: false;
  message: string;
  error_code?: string;
  details?: Record<string, any>;
  timestamp: string;
}

class AIMACDService {
  private baseUrl = '/api/v1/ai-macd';

  /**
   * AI增强MACD分析
   */
  async analyzeMACDWithAI(request: AIMACDAnalysisRequest): Promise<APIResponse<{
    analysis_result: AIEnhancedMACDResult;
    backtest_result: BacktestResult | null;
    analysis_timestamp: string;
    processing_time: number;
  }>> {
    try {
      const response = await apiClient.post(`${this.baseUrl}/analyze`, request);
      return response.data;
    } catch (error) {
      console.error('AI MACD分析失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 获取AI MACD信号列表
   */
  async getAIMACDSignals(
    stockCode: string,
    timeframe: string = '1d',
    limit: number = 50,
    signalType?: string,
    riskLevel?: string
  ): Promise<AISignal[]> {
    try {
      const params = new URLSearchParams({
        timeframe,
        limit: limit.toString(),
        ...(signalType && { signal_type: signalType }),
        ...(riskLevel && { risk_level: riskLevel })
      });

      const response = await apiClient.get(`${this.baseUrl}/signals/${stockCode}?${params}`);
      return response.data;
    } catch (error) {
      console.error('获取AI MACD信号失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 获取回测结果
   */
  async getBacktestResults(
    stockCode: string,
    period: string = '1y',
    limit: number = 10
  ): Promise<BacktestResult[]> {
    try {
      const params = new URLSearchParams({
        period,
        limit: limit.toString()
      });

      const response = await apiClient.get(`${this.baseUrl}/backtest/${stockCode}?${params}`);
      return response.data;
    } catch (error) {
      console.error('获取回测结果失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 优化MACD参数
   */
  async optimizeMACDParameters(request: ParameterOptimizationRequest): Promise<APIResponse<{
    stock_code: string;
    original_params: Record<string, number>;
    optimized_params: Record<string, number>;
    confidence: number;
    expected_performance: number;
    volatility_adjustment: number;
    stock_characteristics: Record<string, any>;
    optimization_timestamp: string;
  }>> {
    try {
      const response = await apiClient.post(`${this.baseUrl}/optimize-params`, request);
      return response.data;
    } catch (error) {
      console.error('MACD参数优化失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 计算信号强度
   */
  async calculateSignalStrength(request: SignalStrengthRequest): Promise<APIResponse<{
    strength: number;
    confidence: number;
    risk_level: 'low' | 'medium' | 'high' | 'critical';
    quality_score: number;
    reliability: number;
    market_context: string;
    ai_advice: string;
    technical_factors: Record<string, number>;
    fundamental_factors: Record<string, number>;
    calculation_timestamp: string;
  }>> {
    try {
      const response = await apiClient.post(`${this.baseUrl}/calculate-strength`, request);
      return response.data;
    } catch (error) {
      console.error('计算信号强度失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 获取市场环境
   */
  async getMarketEnvironment(): Promise<APIResponse<MarketEnvironment>> {
    try {
      const response = await apiClient.get(`${this.baseUrl}/market-environment`);
      return response.data;
    } catch (error) {
      console.error('获取市场环境失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 获取表现摘要
   */
  async getPerformanceSummary(
    stockCode: string,
    period: string = '1y'
  ): Promise<APIResponse<PerformanceSummary>> {
    try {
      const params = new URLSearchParams({ period });
      const response = await apiClient.get(`${this.baseUrl}/performance-summary/${stockCode}?${params}`);
      return response.data;
    } catch (error) {
      console.error('获取表现摘要失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 实时获取AI MACD分析（WebSocket）
   */
  subscribeToRealTimeAnalysis(
    stockCode: string,
    onUpdate: (data: AIEnhancedMACDResult) => void,
    onError?: (error: Error) => void
  ): () => void {
    const ws = new WebSocket(`ws://localhost:8000/ws/ai-macd/${stockCode}`);
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'analysis_update') {
          onUpdate(data.payload);
        }
      } catch (error) {
        console.error('解析WebSocket消息失败:', error);
        onError?.(error as Error);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket连接错误:', error);
      onError?.(error as unknown as Error);
    };

    ws.onclose = () => {
      console.log('WebSocket连接已关闭');
    };

    // 返回关闭函数
    return () => {
      ws.close();
    };
  }

  /**
   * 批量分析多个股票
   */
  async batchAnalyzeStocks(
    stockCodes: string[],
    options: Partial<AIMACDAnalysisRequest> = {}
  ): Promise<Record<string, AIEnhancedMACDResult>> {
    try {
      const promises = stockCodes.map(async (stockCode) => {
        const request: AIMACDAnalysisRequest = {
          stock_code: stockCode,
          ...options
        };
        
        const response = await this.analyzeMACDWithAI(request);
        return { stockCode, result: response.data.analysis_result };
      });

      const results = await Promise.allSettled(promises);
      const batchResults: Record<string, AIEnhancedMACDResult> = {};

      results.forEach((result, index) => {
        if (result.status === 'fulfilled') {
          batchResults[result.value.stockCode] = result.value.result;
        } else {
          console.error(`股票 ${stockCodes[index]} 分析失败:`, result.reason);
        }
      });

      return batchResults;
    } catch (error) {
      console.error('批量分析失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 获取历史信号表现
   */
  async getHistoricalSignalPerformance(
    stockCode: string,
    startDate: string,
    endDate: string
  ): Promise<AISignal[]> {
    try {
      const params = new URLSearchParams({
        start_date: startDate,
        end_date: endDate
      });

      const response = await apiClient.get(`${this.baseUrl}/historical-performance/${stockCode}?${params}`);
      return response.data;
    } catch (error) {
      console.error('获取历史信号表现失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 比较多个股票的MACD表现
   */
  async compareStocksPerformance(
    stockCodes: string[],
    period: string = '1y'
  ): Promise<Record<string, PerformanceSummary>> {
    try {
      const promises = stockCodes.map(async (stockCode) => {
        const summary = await this.getPerformanceSummary(stockCode, period);
        return { stockCode, summary: summary.data };
      });

      const results = await Promise.allSettled(promises);
      const comparison: Record<string, PerformanceSummary> = {};

      results.forEach((result, index) => {
        if (result.status === 'fulfilled') {
          comparison[result.value.stockCode] = result.value.summary;
        } else {
          console.error(`股票 ${stockCodes[index]} 表现获取失败:`, result.reason);
        }
      });

      return comparison;
    } catch (error) {
      console.error('股票表现比较失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 获取AI MACD配置
   */
  async getAIMACDConfig(): Promise<Record<string, any>> {
    try {
      const response = await apiClient.get(`${this.baseUrl}/config`);
      return response.data;
    } catch (error) {
      console.error('获取AI MACD配置失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 更新AI MACD配置
   */
  async updateAIMACDConfig(config: Record<string, any>): Promise<void> {
    try {
      await apiClient.put(`${this.baseUrl}/config`, config);
    } catch (error) {
      console.error('更新AI MACD配置失败:', error);
      throw this.handleError(error);
    }
  }

  /**
   * 错误处理
   */
  private handleError(error: any): Error {
    if (error.response) {
      // 服务器响应错误
      const errorData = error.response.data;
      return new Error(errorData.message || '服务器错误');
    } else if (error.request) {
      // 网络错误
      return new Error('网络连接失败，请检查网络设置');
    } else {
      // 其他错误
      return new Error(error.message || '未知错误');
    }
  }

  /**
   * 工具方法：格式化信号类型
   */
  static formatSignalType(signalType: string): string {
    const typeMap: Record<string, string> = {
      'golden_cross': '金叉',
      'death_cross': '死叉',
      'zero_line_cross_up': '零轴上穿',
      'zero_line_cross_down': '零轴下穿',
      'divergence_bullish': '看涨背离',
      'divergence_bearish': '看跌背离'
    };
    return typeMap[signalType] || signalType;
  }

  /**
   * 工具方法：格式化风险等级
   */
  static formatRiskLevel(riskLevel: string): string {
    const levelMap: Record<string, string> = {
      'low': '低风险',
      'medium': '中等风险',
      'high': '高风险',
      'critical': '极高风险'
    };
    return levelMap[riskLevel] || riskLevel;
  }

  /**
   * 工具方法：获取信号颜色
   */
  static getSignalColor(position: string): string {
    const colorMap: Record<string, string> = {
      'bullish': '#4CAF50',
      'bearish': '#F44336',
      'neutral': '#FF9800'
    };
    return colorMap[position] || '#666';
  }

  /**
   * 工具方法：获取风险颜色
   */
  static getRiskColor(riskLevel: string): string {
    const colorMap: Record<string, string> = {
      'low': '#4CAF50',
      'medium': '#FF9800',
      'high': '#FF5722',
      'critical': '#F44336'
    };
    return colorMap[riskLevel] || '#666';
  }

  /**
   * 工具方法：计算信号强度等级
   */
  static getStrengthLevel(strength: number): string {
    if (strength >= 80) return '强';
    if (strength >= 60) return '中';
    if (strength >= 40) return '弱';
    return '极弱';
  }

  /**
   * 工具方法：格式化时间框架
   */
  static formatTimeframe(timeframe: string): string {
    const timeframeMap: Record<string, string> = {
      '1m': '1分钟',
      '5m': '5分钟',
      '15m': '15分钟',
      '1h': '1小时',
      '4h': '4小时',
      '1d': '日线',
      '1w': '周线',
      '1M': '月线'
    };
    return timeframeMap[timeframe] || timeframe;
  }

  /**
   * 计算MACD统计信息
   */
  calculateMACDStatistics(macdData: MACDData): {
    totalSignals: number;
    averageStrength: number;
    signalTypes: Record<string, number>;
    riskDistribution: Record<string, number>;
    difStats: {
      current: number;
      average: number;
      max: number;
      min: number;
    };
    deaStats: {
      current: number;
      average: number;
      max: number;
      min: number;
    };
    histogramStats: {
      current: number;
      average: number;
      max: number;
      min: number;
    };
    zeroLineCrossings: number;
    trendDirection: 'up' | 'down' | 'sideways';
  } {
    // 计算DIF统计信息
    const difValues = macdData.dif.filter(v => !isNaN(v));
    const deaValues = macdData.dea.filter(v => !isNaN(v));
    const histogramValues = macdData.macdHist.filter(v => !isNaN(v));

    return {
      totalSignals: 0,
      averageStrength: 0,
      signalTypes: {},
      riskDistribution: {},
      difStats: {
        current: difValues.length > 0 ? difValues[difValues.length - 1] : 0,
        average: difValues.length > 0 ? difValues.reduce((a, b) => a + b, 0) / difValues.length : 0,
        max: difValues.length > 0 ? Math.max(...difValues) : 0,
        min: difValues.length > 0 ? Math.min(...difValues) : 0
      },
      deaStats: {
        current: deaValues.length > 0 ? deaValues[deaValues.length - 1] : 0,
        average: deaValues.length > 0 ? deaValues.reduce((a, b) => a + b, 0) / deaValues.length : 0,
        max: deaValues.length > 0 ? Math.max(...deaValues) : 0,
        min: deaValues.length > 0 ? Math.min(...deaValues) : 0
      },
      histogramStats: {
        current: histogramValues.length > 0 ? histogramValues[histogramValues.length - 1] : 0,
        average: histogramValues.length > 0 ? histogramValues.reduce((a, b) => a + b, 0) / histogramValues.length : 0,
        max: histogramValues.length > 0 ? Math.max(...histogramValues) : 0,
        min: histogramValues.length > 0 ? Math.min(...histogramValues) : 0
      },
      zeroLineCrossings: 0,
      trendDirection: (() => {
        if (difValues.length < 2) return 'sideways';
        const current = difValues[difValues.length - 1];
        const previous = difValues[difValues.length - 2];
        if (current > previous) return 'up';
        if (current < previous) return 'down';
        return 'sideways';
      })()
    };
  }

  /**
   * 工具方法：格式化信号用于显示
   */
  formatSignalForDisplay(signal: MACDSignal): {
    type: string;
    strength: string;
    confidence: string;
    risk: string;
    color: string;
    icon: string;
  } {
    // 根据信号类型选择图标
    let icon = '●';
    if (signal.type === 'golden_cross') {
      icon = '▲';
    } else if (signal.type === 'death_cross') {
      icon = '▼';
    } else if (signal.type === 'zero_line_cross_up') {
      icon = '↗';
    } else if (signal.type === 'zero_line_cross_down') {
      icon = '↘';
    } else if (signal.type === 'divergence_bullish') {
      icon = '↖';
    } else if (signal.type === 'divergence_bearish') {
      icon = '↙';
    }

    return {
      type: AIMACDService.formatSignalType(signal.type),
      strength: AIMACDService.getStrengthLevel(signal.strength),
      confidence: `${(signal.confidence * 100).toFixed(1)}%`,
      risk: AIMACDService.formatRiskLevel(signal.risk_level),
      color: AIMACDService.getSignalColor(signal.position),
      icon: icon
    };
  }
}

// 创建服务实例
const aiMacdService = new AIMACDService();

// 默认导出
export default aiMacdService;

// 命名导出
export { aiMacdService, AIMACDService };
