/**
 * 每月涨跌概率统计服务
 * ==============
 * 
 * 提供每月涨跌概率统计的API调用方法
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-29
 */

export interface MonthZdtjData {
  id: number;
  month: number;  // 1=1月，2=2月，...，12=12月
  up_probability: number;  // 上涨概率（小数形式，如0.523表示52.3%）
  down_probability: number;  // 下跌概率（小数形式，如0.523表示52.3%）
  total_trading_days: number;  // 总交易天数
  up_days: number;  // 上涨天数
  down_days: number;  // 下跌天数
  total_stocks: number;  // 参与统计的股票数量
  created_at: string;
  updated_at: string;
}

export interface MonthZdtjStatistics {
  total_stocks: number;
  total_trading_days: number;
  total_up_days: number;
  total_down_days: number;
  month_count: number;
}

export interface MonthZdtjStatisticsResponse {
  success: boolean;
  message: string;
  data: MonthZdtjData[];
  statistics: MonthZdtjStatistics;
}

const API_BASE_URL = 'http://localhost:8000/api/v1/monthly-trading-day-probability';

export const monthlyTradingDayProbabilityService = {
  /**
   * 获取每月涨跌概率数据
   */
  async getData(): Promise<MonthZdtjData[]> {
    try {
      const response = await fetch(`${API_BASE_URL}`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error('获取每月涨跌概率数据失败:', error);
      throw error;
    }
  },

  /**
   * 更新统计数据
   */
  async updateStatistics(): Promise<MonthZdtjStatisticsResponse> {
    try {
      const response = await fetch(`${API_BASE_URL}/update`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error('更新统计数据失败:', error);
      throw error;
    }
  },
};

export default monthlyTradingDayProbabilityService;
