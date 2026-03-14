/**
 * 神奇排序批量更新服务
 * ===================
 *
 * 专门用于神奇排序批量更新的前端服务接口：
 * 1. 启动批量更新任务
 * 2. 查询更新进度
 * 3. 获取错误详情
 * 4. 取消更新任务
 *
 * 特点：
 * - 独立于其他批量更新服务
 * - 支持实时进度查询
 * - 详细的错误信息获取
 * - 智能重试机制
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import type { ApiResponse } from '../types/api.types';

// 使用环境变量或默认API地址
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 批量更新请求接口
export interface MagicSortBatchUpdateRequest {
  force_refresh?: boolean;
}

// 批量更新响应接口
export interface MagicSortBatchUpdateResponse {
  task_id: string;
  message: string;
  estimated_time: number;
  total_stocks: number;
}

// 阶段进度接口
export interface StageProgress {
  name: string;
  description: string;
  icon: string;
  order: number;
  progress_percentage: number;
  status: 'pending' | 'active' | 'completed' | 'error';
  processed_stocks: number;
  total_stocks: number;
  success_count: number;
  error_count: number;
  current_stock?: string;
  estimated_time_remaining?: number;
  error_message?: string;
  execution_time?: number;
  recent_errors?: Array<{
    stock_code: string;
    message: string;
    timestamp: string;
  }>;
}

// 批量更新进度接口
export interface MagicSortBatchUpdateProgress {
  task_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  total_stocks: number;
  processed_stocks: number;
  success_count: number;
  error_count: number;
  progress_percentage: number;
  active_stage?: string;
  stage_progress?: {
    [key: string]: StageProgress;
  };
  processing_stats?: {
    avg_execution_time: number;
    total_execution_time: number;
    data_quality_score: number;
    memory_usage: number;
  };
  is_four_stage_mode?: boolean;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

// 错误详情接口
export interface ErrorDetail {
  stock_code: string;
  stage: string;
  error_type: string;
  error_message: string;
  timestamp: string;
  retry_count: number;
  suggestion?: string;
}

// 错误摘要接口
export interface ErrorSummary {
  task_id: string;
  total_errors: number;
  error_types: {
    [key: string]: number;
  };
  stage_errors: {
    [stage: string]: number;
  };
  detailed_errors: ErrorDetail[];
  recommendations: string[];
}

// 任务状态接口
export interface TaskStatus {
  task_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  progress_percentage: number;
  current_stage?: string;
  estimated_completion?: string;
}

class MagicSortBatchUpdateService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 启动神奇排序批量更新
   */
  async startBatchUpdate(
    request: MagicSortBatchUpdateRequest = {}
  ): Promise<ApiResponse<MagicSortBatchUpdateResponse>> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/batch-update/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          force_refresh: request.force_refresh || false
        }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '启动批量更新失败');
      }

      return {
        success: true,
        data: result,
        message: '批量更新任务启动成功'
      };
    } catch (error) {
      console.error('启动神奇排序批量更新失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '启动批量更新失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 获取批量更新进度
   */
  async getProgress(taskId: string): Promise<ApiResponse<MagicSortBatchUpdateProgress>> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/batch-update/progress/${taskId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '获取进度失败');
      }

      return {
        success: true,
        data: result.data || result
      };
    } catch (error) {
      console.error('获取神奇排序批量更新进度失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取进度失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 获取错误详情
   */
  async getErrors(taskId: string): Promise<ApiResponse<ErrorSummary>> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/batch-update/errors/${taskId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '获取错误详情失败');
      }

      return {
        success: true,
        data: result
      };
    } catch (error) {
      console.error('获取神奇排序批量更新错误详情失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取错误详情失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 取消批量更新任务
   */
  async cancelTask(taskId: string): Promise<ApiResponse<{ message: string }>> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/batch-update/cancel/${taskId}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '取消任务失败');
      }

      return {
        success: true,
        data: result,
        message: '任务取消成功'
      };
    } catch (error) {
      console.error('取消神奇排序批量更新任务失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '取消任务失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 获取任务状态
   */
  async getTaskStatus(taskId: string): Promise<ApiResponse<TaskStatus>> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/batch-update/status/${taskId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '获取任务状态失败');
      }

      return {
        success: true,
        data: result
      };
    } catch (error) {
      console.error('获取神奇排序批量更新任务状态失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取任务状态失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 获取批量更新历史记录
   */
  async getHistory(limit: number = 10, offset: number = 0): Promise<ApiResponse<{
    tasks: Array<{
      task_id: string;
      status: string;
      total_stocks: number;
      success_count: number;
      error_count: number;
      created_at: string;
      completed_at?: string;
      execution_time?: number;
    }>;
    total: number;
  }>> {
    try {
      const response = await fetch(`${this.baseURL}/api/v1/magic-sort/batch-update/history?limit=${limit}&offset=${offset}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '获取历史记录失败');
      }

      return {
        success: true,
        data: result
      };
    } catch (error) {
      console.error('获取神奇排序批量更新历史记录失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取历史记录失败',
        detail: '网络错误或服务器异常'
      };
    }
  }

  /**
   * 验证日期范围（保留接口兼容性）
   */
  validateDateRange(startDate: string, endDate: string): { valid: boolean; message?: string } {
    // 神奇排序批量更新不需要日期范围验证
    return { valid: true };
  }

  /**
   * 生成摘要信息
   */
  generateSummary(progress: MagicSortBatchUpdateProgress): string {
    if (!progress) return '';

    // 使用权威初始总数，如果不存在则使用 current total_stocks
    const totalStocks = progress.total_stocks;
    const successCount = progress.success_count;
    const errorCount = progress.error_count;
    
    // 数据一致性检查
    const calculatedTotal = successCount + errorCount;
    if (totalStocks > 0 && Math.abs(totalStocks - calculatedTotal) > totalStocks * 0.1) {
      console.warn(`统计数据不一致: 初始总数=${totalStocks}, 计算总数=${calculatedTotal}`);
    }
    
    const successRate = totalStocks > 0 ? ((successCount / totalStocks) * 100).toFixed(1) : '0';

    return `处理了 ${totalStocks} 个股票，成功 ${successCount} 个，失败 ${errorCount} 个，成功率 ${successRate}%`;
  }

  /**
   * 格式化执行时间
   */
  formatExecutionTime(ms: number): string {
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${(ms / 60000).toFixed(1)}m`;
  }

  /**
   * 获取阶段显示名称
   */
  getStageDisplayName(stage: string): string {
    const stageNames: { [key: string]: string } = {
      'stock_data_update': '股票数据更新',
      'roc_table_update': 'ROC计算',
      'roe_table_update': 'ROE计算',
      'magic_sort_update': '神奇排序更新'
    };
    return stageNames[stage] || stage;
  }

  /**
   * 获取阶段图标
   */
  getStageIcon(stage: string): string {
    const stageIcons: { [key: string]: string } = {
      'stock_data_update': '📊',
      'roc_table_update': '📈',
      'roe_table_update': '📉',
      'magic_sort_update': '🎯'
    };
    return stageIcons[stage] || '🔄';
  }
}

// 创建单例实例
export const magicSortBatchUpdateService = new MagicSortBatchUpdateService();

export default magicSortBatchUpdateService;
