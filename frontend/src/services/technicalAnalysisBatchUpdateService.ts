/**
 * 技术分析批量更新服务
 * ====================
 * 
 * 实现用户要求的"技术分析数据准备"页面批量更新功能：
 * 1. 根据用户在时间区间选择器中的选择结果，确定需要获取的数据范围
 * 2. 从stocks表读取所有需要更新的股票代码
 * 3. 逐个获取数据：遍历每只股票，从外部数据源获取指定时间范围的K线数据，本系统必须获取真实数据，不允许使用模拟数据
 * 4. 数据过滤：过滤出用户指定时间范围内的数据
 * 5. 数据保存：对每只股票的K线数据执行"存在则更新，不存在则新增"的操作到stock_kline_data表
 * 6. 返回结果：返回更新统计信息（总股票数、成功数、失败数、K线记录数、处理时间等）
 * 7. 前端展示：前端显示更新成功的摘要信息
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-20
 */

import { ENV } from '../utils/env';
import type { ApiResponse } from '../types/api.types';

export interface TechnicalAnalysisBatchUpdateRequest {
  start_date?: string;  // 可选，默认2022-01-01
  end_date?: string;    // 可选，默认当前日期
  period?: string;
}

export interface TechnicalAnalysisBatchUpdateResponse {
  total_stocks: number;
  processed_stocks: number;
  successful_stocks: number;
  failed_stocks: number;
  success_rate: number;
  total_kline_records: number;      // 已获取数据总量
  new_records_count?: number;       // 新增数据总量
  total_expected_records?: number;  // 完整数据总量（估算）
  completeness_score?: number;      // 股票数量完整度（0-1）
  processing_time: string;
  results: Array<{
    stock_code: string;
    success: boolean;
    data_count?: number;
    error?: string;
  }>;
}

export interface ProgressData {
  progress: number;
  stage: string;
  message: string;
  processed_count?: number;
  successful_count?: number;
  failed_count?: number;
  data_records_count?: number;
  current_stock?: string;
  current_stock_name?: string;
  total_stocks?: number;
}

class TechnicalAnalysisBatchUpdateService {
  private baseUrl: string;
  private wsClientId: string;
  private websocket: WebSocket | null = null;
  private progressCallback: ((data: ProgressData) => void) | null = null;

  constructor() {
    // 使用环境变量工具获取API URL
    this.baseUrl = ENV.API_URL;
    this.wsClientId = `client_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 验证时间范围
   */
  validateDateRange(startDate: string, endDate: string): { valid: boolean; message?: string } {
    if (!startDate || !endDate) {
      return { valid: false, message: '请选择开始日期和结束日期' };
    }

    const start = new Date(startDate);
    const end = new Date(endDate);

    if (start > end) {
      return { valid: false, message: '开始日期不能晚于结束日期' };
    }

    const daysDiff = (end.getTime() - start.getTime()) / (1000 * 60 * 60 * 24);
    if (daysDiff > 365 * 3) {
      return { valid: false, message: '时间范围不能超过3年' };
    }

    return { valid: true };
  }

  /**
   * 建立WebSocket连接
   */
  async connectWebSocket(clientId: string, progressCallback: (data: ProgressData) => void): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        const wsUrl = `${this.baseUrl.replace('http', 'ws')}/api/v1/ws/${clientId}`;
        this.websocket = new WebSocket(wsUrl);
        this.progressCallback = progressCallback;

        this.websocket.onopen = () => {
          console.log('技术分析批量更新WebSocket连接已建立');
          resolve();
        };

        this.websocket.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data.type === 'progress_update') {
              this.progressCallback?.(data);
            }
          } catch (error) {
            console.error('解析WebSocket消息失败:', error);
          }
        };

        this.websocket.onerror = (error) => {
          console.error('技术分析批量更新WebSocket连接错误:', error);
          reject(error);
        };

        this.websocket.onclose = () => {
          console.log('技术分析批量更新WebSocket连接已关闭');
        };

        // 设置超时
        setTimeout(() => {
          if (this.websocket?.readyState !== WebSocket.OPEN) {
            reject(new Error('WebSocket连接超时'));
          }
        }, 5000);

      } catch (error) {
        reject(error);
      }
    });
  }

  /**
   * 断开WebSocket连接
   */
  disconnectWebSocket(): void {
    if (this.websocket) {
      this.websocket.close();
      this.websocket = null;
      this.progressCallback = null;
    }
  }

  /**
   * 执行技术分析批量更新
   */
  async batchUpdateTechnicalAnalysis(
    request: TechnicalAnalysisBatchUpdateRequest,
    clientId?: string,
    taskId?: string
  ): Promise<ApiResponse<TechnicalAnalysisBatchUpdateResponse>> {
    try {
      const url = `${this.baseUrl}/api/v1/technical-analysis-batch/batch-update-technical-analysis`;
      const params = new URLSearchParams();
      
      if (clientId) params.append('client_id', clientId);
      if (taskId) params.append('task_id', taskId);
      params.append('timeout', '3600'); // 60分钟超时

      const response = await fetch(`${url}?${params}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`);
      }

      const result = await response.json();
      return result;

    } catch (error) {
      console.error('技术分析批量更新失败:', error);
      throw error;
    }
  }

  /**
   * 获取stocks表中的股票总数
   */
  async getStocksCount(): Promise<ApiResponse<{ count: number }>> {
    try {
      const response = await fetch(`${this.baseUrl}/api/v1/technical-analysis-batch/stocks-count`);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      return await response.json();
    } catch (error) {
      console.error('获取股票总数失败:', error);
      throw error;
    }
  }

  /**
   * 获取K线数据摘要
   */
  async getKlineDataSummary(
    startDate?: string,
    endDate?: string
  ): Promise<ApiResponse<{
    total_records: number;
    unique_stocks: number;
    date_range: {
      start_date: string | null;
      end_date: string | null;
    };
  }>> {
    try {
      const params = new URLSearchParams();
      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);

      const response = await fetch(`${this.baseUrl}/api/v1/technical-analysis-batch/kline-data-summary?${params}`);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      return await response.json();
    } catch (error) {
      console.error('获取K线数据摘要失败:', error);
      throw error;
    }
  }

  /**
   * 生成成功摘要信息
   */
  generateSummary(data: TechnicalAnalysisBatchUpdateResponse): string {
    const { 
      total_stocks, 
      successful_stocks, 
      failed_stocks, 
      success_rate, 
      total_kline_records, 
      new_records_count = 0,
      total_expected_records = 0,
      completeness_score = 0,
      processing_time 
    } = data;
    
    let summary = `总计${total_stocks}只股票，成功${successful_stocks}只，失败${failed_stocks}只，成功率${success_rate.toFixed(1)}%，共获取${total_kline_records}条数据`;
    
    if (new_records_count > 0) {
      summary += `，新增${new_records_count}条`;
    }
    
    if (total_expected_records > 0 && completeness_score > 0) {
      summary += `，完整度${(completeness_score * 100).toFixed(1)}%`;
    }
    
    summary += `，耗时${processing_time}`;
    
    return summary;
  }
}

// 创建全局实例
export const technicalAnalysisBatchUpdateService = new TechnicalAnalysisBatchUpdateService();
export default technicalAnalysisBatchUpdateService;
