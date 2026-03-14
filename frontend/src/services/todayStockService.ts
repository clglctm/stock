/**
 * 当天预测结果服务
 * ===============
 */

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

export interface TodayStock {
  stock_code: string;
  stock_name: string;
  direction: string;
  nine_turn_signal: number | null;
  created_at: string;
}

export interface TodayStockResponse {
  success: boolean;
  data: TodayStock[];
  latest_date: string;
}

class TodayStockService {
  /**
   * 获取最新日期的股票预测结果
   * @param limit 返回记录数量
   */
  async getLatestStocks(limit: number = 10): Promise<TodayStock[]> {
    try {
      const response = await fetch(
        `${API_BASE_URL}/today-stock/latest?limit=${limit}`
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: TodayStockResponse = await response.json();
      return data.data || [];
    } catch (error) {
      console.error('获取当天预测结果失败:', error);
      throw error;
    }
  }
}

export default new TodayStockService();
