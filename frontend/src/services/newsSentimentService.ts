/**
 * 新闻情感分析服务
 * ============
 * 提供新闻获取、情感分析、趋势查询等功能
 *
 * 版本: v2.0
 * 更新时间: 2026-03-28
 */

import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

// ==================== 类型定义 ====================

export interface NewsSentiment {
  id: number;
  stock_code: string;
  stock_name?: string;
  title: string;
  content: string;
  source: string;
  sentiment_label: 'positive' | 'negative' | 'neutral';
  sentiment_score: number;
  confidence: number;
  impact_level?: 'high' | 'medium' | 'low';
  impact_duration?: 'short' | 'medium' | 'long';
  key_factors?: string[];
  reasoning?: string;
  analyzed_by?: 'keyword' | 'llm' | 'fallback';
  publish_time?: string;
  url?: string;
}

export interface SentimentData {
  success: boolean;
  news_count: number;
  results: NewsSentiment[];
  stats?: {
    total: number;
    positive: number;
    negative: number;
    neutral: number;
    positive_rate: number;
    negative_rate: number;
  };
}

export interface SentimentTrend {
  date: string;
  avg_score: number;
  count: number;
}

export interface SentimentTrendResponse {
  success: boolean;
  stock_code: string;
  trends: SentimentTrend[];
  average_score: number;
  total_news: number;
}

export interface NewsSource {
  id: string;
  name: string;
  description: string;
  status: 'active' | 'pending' | 'inactive';
  features?: string[];
  url?: string;
}

export interface Analyzer {
  id: string;
  name: string;
  description: string;
  status: 'active' | 'inactive';
  speed: 'fast' | 'slow';
  accuracy: 'low' | 'medium' | 'high';
  features?: string[];
}

export interface SourcesResponse {
  success: boolean;
  sources: NewsSource[];
  analyzers?: Analyzer[];
}

export interface SentimentSummary {
  success: boolean;
  stock_code: string;
  period_days: number;
  total_news: number;
  sentiment_distribution: {
    positive: number;
    negative: number;
    neutral: number;
    positive_rate: number;
    negative_rate: number;
    neutral_rate: number;
  };
  average_score: number;
  sentiment_trend: 'positive' | 'negative' | 'neutral';
  high_impact_count: number;
  llm_analyzed_count: number;
  top_factors: Array<{ factor: string; count: number }>;
  latest_news: Array<{
    title: string;
    sentiment_label: string;
    publish_time?: string;
  }>;
}

// ==================== 服务类 ====================

class NewsSentimentService {
  /**
   * 获取新闻列表
   */
  static async fetchNews(
    dateRange: string,
    stockCode?: string
  ): Promise<SentimentData> {
    try {
      const days = this.parseDateRange(dateRange);
      let url = `${API_BASE_URL}/news-sentiment/list?days=${days}`;
      if (stockCode) {
        url += `&stock_code=${stockCode}`;
      }

      const response = await axios.get(url);
      return response.data;
    } catch (error) {
      console.error('获取新闻列表失败:', error);
      return {
        success: false,
        news_count: 0,
        results: [],
      };
    }
  }

  /**
   * 获取情感趋势
   */
  static async getSentimentTrend(
    stockCode: string,
    days: number = 30
  ): Promise<SentimentTrendResponse> {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/news-sentiment/trend?stock_code=${stockCode}&days=${days}`
      );
      return response.data;
    } catch (error) {
      console.error('获取情感趋势失败:', error);
      return {
        success: false,
        stock_code: stockCode,
        trends: [],
        average_score: 0,
        total_news: 0,
      };
    }
  }

  /**
   * 获取可用数据源
   */
  static async getSources(): Promise<SourcesResponse> {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/news-sentiment/sources`
      );
      return response.data;
    } catch (error) {
      console.error('获取数据源失败:', error);
      return {
        success: false,
        sources: [],
      };
    }
  }

  /**
   * 分析单条新闻（使用 LLM）
   */
  static async analyzeNews(
    newsId: number,
    useLlm: boolean = true
  ): Promise<{
    success: boolean;
    news_id?: number;
    sentiment?: any;
    error?: string;
  }> {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/news-sentiment/analyze`,
        { news_id: newsId, use_llm: useLlm }
      );
      return response.data;
    } catch (error) {
      console.error('分析新闻失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '分析失败',
      };
    }
  }

  /**
   * 获取股票情感汇总
   */
  static async getStockSentimentSummary(
    stockCode: string,
    days: number = 7
  ): Promise<SentimentSummary> {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/news-sentiment/summary?stock_code=${stockCode}&days=${days}`
      );
      return response.data;
    } catch (error) {
      console.error('获取情感汇总失败:', error);
      return {
        success: false,
        stock_code: stockCode,
        period_days: days,
        total_news: 0,
        sentiment_distribution: {
          positive: 0,
          negative: 0,
          neutral: 0,
          positive_rate: 0,
          negative_rate: 0,
          neutral_rate: 0,
        },
        average_score: 0,
        sentiment_trend: 'neutral',
        high_impact_count: 0,
        llm_analyzed_count: 0,
        top_factors: [],
        latest_news: [],
      };
    }
  }

  /**
   * 抓取新闻
   */
  static async fetchAndSaveNews(
    stockCode: string,
    days: number = 7,
    useLlm: boolean = false
  ): Promise<{
    success: boolean;
    saved_count?: number;
    llm_analyzed_count?: number;
    message?: string;
    error?: string;
  }> {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/news-sentiment/fetch`,
        {
          stock_code: stockCode,
          days: days,
          use_llm: useLlm,
        }
      );
      return response.data;
    } catch (error) {
      console.error('抓取新闻失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '抓取失败',
      };
    }
  }

  /**
   * 解析日期范围字符串
   */
  private static parseDateRange(dateRange: string): number {
    const match = dateRange.match(/^(\d+)([dmy])$/);
    if (!match) return 7;

    const value = parseInt(match[1], 10);
    const unit = match[2];

    switch (unit) {
      case 'd':
        return value;
      case 'm':
        return value * 30;
      case 'y':
        return value * 365;
      default:
        return 7;
    }
  }
}

// 导出类和默认实例
export default NewsSentimentService;

// 创建并导出默认实例，方便直接使用
const newsSentimentService = NewsSentimentService;
export { newsSentimentService };
