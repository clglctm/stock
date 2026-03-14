/**
 * 神奇排序K线数据批量更新服务
 * ================================
 * 
 * 负责与后端神奇排序K线数据批量更新API的交互
 * 实现用户要求的"更新神奇排序中股票的数据"功能
 * 
 * 主要功能：
 * 1. 批量更新神奇排序中所有股票的K线数据
 * 2. 获取MagicSort表中的股票信息
 * 3. 处理时间范围参数
 * 4. 提供进度反馈和错误处理
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 */

// API基础URL
const API_BASE_URL = 'http://127.0.0.1:8000';

export interface BatchUpdateRequest {
  start_date: string;
  end_date: string;
  period?: string;
  force_refresh?: boolean;
}

export interface BatchUpdateResponse {
  success: boolean;
  data?: {
    total_stocks: number;
    processed_stocks: number;
    successful_stocks: number;
    failed_stocks: number;
    total_kline_records: number;
    processing_time: string;
    results: Array<{
      stock_code: string;
      stock_name: string;
      status: 'success' | 'failed' | 'no_data' | 'no_data_in_range';
      kline_records: number;
      message: string;
    }>;
  };
  message?: string;
  detail?: string;
}

export interface MagicSortStock {
  stock_code: string;
  stock_name: string;
  magic_score: number;
  roc_rank: number;
  roe_rank: number;
  sequence_number: number;
  updated_at: string;
}

export interface MagicSortStocksResponse {
  success: boolean;
  data?: {
    total_count: number;
    stocks: MagicSortStock[];
  };
  message?: string;
  detail?: string;
}

// 神奇排序K线数据服务类
class MagicSortKlineService {
  private baseURL: string;
  private wsConnection: WebSocket | null = null;
  private progressCallback: ((progress: any) => void) | null = null;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 建立WebSocket连接
   */
  async connectWebSocket(clientId: string, onProgress: (progress: any) => void): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        const wsURL = this.baseURL.replace('http://', 'ws://').replace('https://', 'wss://');
        const wsEndpoint = `${wsURL}/api/v1/ws/ws/${clientId}`;
        
        console.log('正在建立WebSocket连接:', wsEndpoint);
        
        this.progressCallback = onProgress;
        this.wsConnection = new WebSocket(wsEndpoint);

        this.wsConnection.onopen = () => {
          console.log('WebSocket连接已建立');
          resolve();
        };

        this.wsConnection.onmessage = (event) => {
          try {
            const message = JSON.parse(event.data);
            console.log('收到WebSocket消息:', message);
            
            if (message.type === 'progress_update' && this.progressCallback) {
              this.progressCallback(message);
            }
          } catch (error) {
            console.error('解析WebSocket消息失败:', error);
          }
        };

        this.wsConnection.onerror = (error) => {
          console.error('WebSocket连接错误:', error);
          reject(error);
        };

        this.wsConnection.onclose = () => {
          console.log('WebSocket连接已关闭');
        };

        // 设置连接超时
        setTimeout(() => {
          if (this.wsConnection?.readyState !== WebSocket.OPEN) {
            reject(new Error('WebSocket连接超时'));
          }
        }, 5000);
      } catch (error) {
        console.error('建立WebSocket连接失败:', error);
        reject(error);
      }
    });
  }

  /**
   * 断开WebSocket连接
   */
  disconnectWebSocket(): void {
    if (this.wsConnection) {
      try {
        this.wsConnection.close();
      } catch (error) {
        console.error('关闭WebSocket连接失败:', error);
      }
      this.wsConnection = null;
      this.progressCallback = null;
    }
  }

  /**
   * 批量更新神奇排序中所有股票的K线数据
   */
  async batchUpdateKlineData(
    request: BatchUpdateRequest,
    clientId?: string,
    taskId?: string
  ): Promise<BatchUpdateResponse> {
    // 强制版本检查 - 确保使用最新的超时设置
    console.log('🚀 MagicSortKlineService v1.4.0 - 超时设置: 600秒');
    
    try {
      console.log('开始批量更新神奇排序K线数据:', request, { clientId, taskId });

      // 构建URL，添加查询参数
      const url = new URL(`${this.baseURL}/api/v1/magic-sort/batch-update-kline`);
      if (clientId) {
        url.searchParams.append('client_id', clientId);
      }
      if (taskId) {
        url.searchParams.append('task_id', taskId);
      }

      const response = await fetch(url.toString(), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          start_date: request.start_date,
          end_date: request.end_date,
          period: request.period || 'daily',
          force_refresh: request.force_refresh !== false
        }),
        // 添加超时控制 - 600秒（10分钟，适应大批量更新）
        signal: AbortSignal.timeout(600000)
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }

      const result: BatchUpdateResponse = await response.json();
      console.log('批量更新结果:', result);

      return result;

    } catch (error) {
      console.error('批量更新神奇排序K线数据失败:', error);
      
      // 处理AbortError（超时）
      if (error instanceof Error && error.name === 'AbortError') {
        return {
          success: false,
          message: '请求超时，请稍后重试',
          detail: '批量更新超时 (600秒)，请稍后重试'
        };
      }
      
      return {
        success: false,
        message: error instanceof Error ? error.message : '批量更新失败',
        detail: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 获取MagicSort表中的所有股票信息
   */
  async getMagicSortStocks(): Promise<MagicSortStocksResponse> {
    try {
      console.log('获取神奇排序股票信息');

      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/magic-sort-stocks`, {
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

      const result: MagicSortStocksResponse = await response.json();
      console.log('获取神奇排序股票信息结果:', result);

      return result;

    } catch (error) {
      console.error('获取神奇排序股票信息失败:', error);
      return {
        success: false,
        message: error instanceof Error ? error.message : '获取股票信息失败',
        detail: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 验证日期格式
   */
  validateDateRange(startDate: string, endDate: string): { valid: boolean; message?: string } {
    try {
      const start = new Date(startDate);
      const end = new Date(endDate);
      
      if (isNaN(start.getTime()) || isNaN(end.getTime())) {
        return { valid: false, message: '日期格式错误，请使用YYYY-MM-DD格式' };
      }
      
      if (start > end) {
        return { valid: false, message: '开始日期不能晚于结束日期' };
      }
      
      return { valid: true };
    } catch (error) {
      return { valid: false, message: '日期格式验证失败' };
    }
  }

  /**
   * 格式化处理时间显示
   */
  formatProcessingTime(timeStr: string): string {
    try {
      const time = parseFloat(timeStr);
      if (time < 1) {
        return `${Math.round(time * 1000)}毫秒`;
      } else if (time < 60) {
        return `${time.toFixed(1)}秒`;
      } else {
        const minutes = Math.floor(time / 60);
        const seconds = time % 60;
        return `${minutes}分${seconds.toFixed(1)}秒`;
      }
    } catch (error) {
      return timeStr;
    }
  }

  /**
   * 生成更新结果摘要
   */
  generateSummary(data: BatchUpdateResponse['data']): string {
    if (!data) return '无数据';
    
    const { total_stocks, successful_stocks, failed_stocks, total_kline_records, processing_time } = data;
    const successRate = total_stocks > 0 ? ((successful_stocks / total_stocks) * 100).toFixed(1) : '0';
    
    return `总计${total_stocks}只股票，成功${successful_stocks}只，失败${failed_stocks}只，成功率${successRate}%，共保存${total_kline_records}条K线记录，耗时${this.formatProcessingTime(processing_time)}`;
  }
}

// 导出服务实例
export const magicSortKlineService = new MagicSortKlineService();
export default magicSortKlineService;
