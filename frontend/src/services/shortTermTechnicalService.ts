/**
 * 短线技术选股服务
 * ================
 * 
 * 提供短线技术选股页面的API调用功能
 */

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

// 类型定义
export interface ShortTermInvestingItem {
  id: number;
  stock_code: string;
  stock_name: string;
  current_price: number;
  short_term_technique: string;
  created_at: string;
}

export interface ShortTermInvestingListResponse {
  success: boolean;
  data: ShortTermInvestingItem[];
  total: number;
  selected_date?: string | null;
  message?: string;
}

export interface ReselectRequest {
  technique: string;
}

export interface ReselectResponse {
  success: boolean;
  task_id: string | null;
  message: string;
}

export interface ProgressResponse {
  success: boolean;
  task_id: string;
  status: 'running' | 'completed' | 'failed';
  progress: number; // 0-100
  current: number;
  total: number;
  found: number;
  message?: string;
}

class ShortTermTechnicalService {
  /**
   * 获取选股清单
   * 
   * @param technique 短线技术名称（如：巨力飞天）
   * @param date 选中的日期（YYYY-MM-DD格式，可选）
   * @returns 选股清单
   */
  async getStockList(
    technique: string,
    date?: string
  ): Promise<ShortTermInvestingListResponse> {
    try {
      const params = new URLSearchParams({
        technique,
      });
      
      if (date) {
        params.append('date', date);
      }

      const response = await fetch(`${API_BASE_URL}/short-term-investing/list?${params.toString()}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const data: ShortTermInvestingListResponse = await response.json();
      return data;
    } catch (error) {
      console.error('获取选股清单失败:', error);
      throw error;
    }
  }

  /**
   * 重新选股
   * 
   * @param technique 短线技术名称
   * @returns 任务ID
   */
  async reselectStocks(technique: string): Promise<ReselectResponse> {
    try {
      const request: ReselectRequest = {
        technique,
      };

      const response = await fetch(`${API_BASE_URL}/short-term-investing/reselect`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const data: ReselectResponse = await response.json();
      return data;
    } catch (error) {
      console.error('启动选股任务失败:', error);
      throw error;
    }
  }

  /**
   * 查询选股进度
   * 
   * @param taskId 任务ID
   * @returns 进度信息
   */
  async getProgress(taskId: string): Promise<ProgressResponse> {
    try {
      const params = new URLSearchParams({
        task_id: taskId,
      });

      const response = await fetch(`${API_BASE_URL}/short-term-investing/progress?${params.toString()}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const data: ProgressResponse = await response.json();
      return data;
    } catch (error) {
      console.error('查询选股进度失败:', error);
      throw error;
    }
  }
}

// 导出单例
const shortTermTechnicalService = new ShortTermTechnicalService();
export default shortTermTechnicalService;
