/**
 * 市场情绪量化评分服务
 * ====================
 * 提供市场情绪量化评分相关的API调用
 */

const API_BASE_URL =
  (import.meta as any).env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

// 类型定义
export interface MarketSentimentScore {
  score: number;
  percentile: number;
  cycle: '冰点' | '复苏' | '高潮' | '退潮';
  name?: string;
}

export interface MarketSentimentScheme {
  scheme_1: MarketSentimentScore;
  scheme_2: MarketSentimentScore;
  scheme_3: MarketSentimentScore;
}

export interface MarketSentimentIndicators {
  limit_up_count: number;
  limit_down_count: number;
  limit_up_down_ratio: number;
  continuous_limit_up_avg_change: number;
  explode_rate: number;
  top_stocks_open_premium: number;
  yesterday_limit_up_open_premium: number;
  yesterday_limit_up_close_premium: number;
}

export interface MarketSentimentDivergence {
  has_divergence: boolean;
  index_change_percent: number;
  warning_message: string;
  risk_level: 'none' | 'low' | 'medium' | 'high';
}

export interface OverallSentiment {
  score: number;
  percentile: number;
  cycle: '冰点' | '复苏' | '高潮' | '退潮';
  description: string;
}

export interface MarketSentimentResponse {
  trade_date: string;
  overall_sentiment: OverallSentiment;
  sentiment_scores: MarketSentimentScheme;
  indicators: MarketSentimentIndicators;
  divergence: MarketSentimentDivergence;
}

export interface MarketSentimentHistoryItem {
  id: number;
  trade_date: string;
  sentiment_score_1: number;
  sentiment_score_2: number;
  sentiment_score_3: number;
  limit_up_count: number;
  limit_down_count: number;
  limit_up_down_ratio: number | null;
  continuous_limit_up_avg_change: number | null;
  explode_rate: number | null;
  top_stocks_open_premium: number | null;
  yesterday_limit_up_open_premium: number | null;
  yesterday_limit_up_close_premium: number | null;
  sentiment_percentile_1: number | null;
  sentiment_percentile_2: number | null;
  sentiment_percentile_3: number | null;
  sentiment_cycle_1: string | null;
  sentiment_cycle_2: string | null;
  sentiment_cycle_3: string | null;
  index_change_percent: number | null;
  divergence_warning: boolean;
  created_at: string;
  updated_at: string;
}

export interface MarketSentimentHistoryResponse {
  history: MarketSentimentHistoryItem[];
  total: number;
}

// API响应接口已移至 api.types.ts
import type { ApiResponse } from '../types/api.types';

class MarketSentimentService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 获取市场情绪评分
   */
  async getSentimentScore(
    targetDate?: string
  ): Promise<MarketSentimentResponse> {
    try {
      const params = new URLSearchParams();
      if (targetDate) {
        params.append('target_date', targetDate);
      }

      const response = await fetch(
        `${this.baseURL}/api/v1/market-sentiment/sentiment-score?${params}`,
        {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage =
          errorData.detail ||
          errorData.message ||
          `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: ApiResponse<MarketSentimentResponse> =
        await response.json();

      if (result.success && result.data) {
        return result.data;
      } else {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取市场情绪评分失败');
      }
    } catch (error) {
      console.error('获取市场情绪评分失败:', error);
      throw error;
    }
  }

  /**
   * 获取历史情绪得分
   */
  async getSentimentHistory(
    startDate?: string,
    endDate?: string,
    limit: number = 100
  ): Promise<MarketSentimentHistoryResponse> {
    try {
      const params = new URLSearchParams();
      if (startDate) {
        params.append('start_date', startDate);
      }
      if (endDate) {
        params.append('end_date', endDate);
      }
      params.append('limit', limit.toString());

      const response = await fetch(
        `${this.baseURL}/api/v1/market-sentiment/sentiment-history?${params}`,
        {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage =
          errorData.detail ||
          errorData.message ||
          `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: ApiResponse<MarketSentimentHistoryResponse> =
        await response.json();

      if (result.success && result.data) {
        return result.data;
      } else {
        throw new Error((typeof result.error === "string" ? result.error : result.error?.message) || '获取历史情绪得分失败');
      }
    } catch (error) {
      console.error('获取历史情绪得分失败:', error);
      throw error;
    }
  }
}

// 导出单例实例
export const marketSentimentService = new MarketSentimentService();
