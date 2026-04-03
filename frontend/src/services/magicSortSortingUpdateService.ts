/**
 * 神奇排序专用批量更新服务
 * ===========================
 *
 * 专门负责三个排序表（magic_sort、roc、roe）的完整重新计算和排序，
 * 与K线数据更新完全独立。
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import type { ApiResponse } from '../types/api.types';

const API_BASE_URL = 'http://localhost:8000';

// 排序批量更新请求
export interface MagicSortSortingUpdateRequest {
  force_refresh: boolean;
  recalculate_all: boolean;
}

// 排序批量更新响应
export interface MagicSortSortingUpdateResponse {
  task_id: string;
  operation_type: string;
}

// 阶段统计
export interface StageStats {
  name: string;
  description: string;
  icon: string;
  order: number;
  progress_percentage: number;
  status: 'pending' | 'running' | 'completed' | 'failed';
  processed_stocks: number;
  total_stocks: number;
  success_count: number;
  error_count: number;
  current_stock?: string;
  estimated_time_remaining?: number;
  error_message?: string;
  recent_errors?: Array<{
    stock_code: string;
    message: string;
    timestamp: string;
  }>;
  execution_time?: number;
}

// 排序更新进度
export interface SortingUpdateProgress {
  task_id: string;
  status: 'running' | 'completed' | 'failed' | 'cancelled' | 'pending';
  total_stocks: number;
  initial_total_stocks: number;
  processed_stocks: number;
  success_count: number;
  error_count: number;
  progress_percentage: number;
  active_stage: string;
  stage_progress: {
    stock_data_update: StageStats;
    roc_table_update: StageStats;
    roe_table_update: StageStats;
    magic_sort_update: StageStats;
  };
  processing_stats: {
    avg_execution_time: number;
    total_execution_time: number;
    data_quality_score: number;
    memory_usage: number;
  };
  is_four_stage_mode: boolean;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

class MagicSortSortingUpdateService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 启动神奇排序专用批量更新
   */
  async startSortingBatchUpdate(
    request: MagicSortSortingUpdateRequest
  ): Promise<ApiResponse<MagicSortSortingUpdateResponse>> {
    try {
      const response = await fetch(
        `${this.baseURL}/api/v1/magic-sort/sorting/batch-update/start`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            force_refresh: request.force_refresh || false,
            recalculate_all: request.recalculate_all || false,
          }),
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || result.message || '启动排序批量更新失败'
        );
      }

      // 后端返回格式: { success: true, data: { task_id: ..., ... } }
      return {
        success: true,
        data: result.data || result, // 提取data字段，如果没有则使用整个result
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : '启动排序批量更新失败',
      };
    }
  }

  /**
   * 获取排序更新进度
   */
  async getSortingUpdateProgress(
    taskId: string
  ): Promise<ApiResponse<SortingUpdateProgress>> {
    try {
      const response = await fetch(
        `${this.baseURL}/api/v1/magic-sort/sorting/batch-update/progress/${taskId}`,
        {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '获取进度失败');
      }

      // 后端返回格式: SortingUpdateProgress 或 { data: SortingUpdateProgress }
      return {
        success: true,
        data: result.data || result, // 提取data字段，如果没有则使用整个result
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : '获取进度失败',
      };
    }
  }

  /**
   * 取消排序更新任务
   */
  async cancelSortingUpdateTask(taskId: string): Promise<ApiResponse<void>> {
    try {
      const response = await fetch(
        `${this.baseURL}/api/v1/magic-sort/sorting/batch-update/cancel/${taskId}`,
        {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || result.message || '取消任务失败');
      }

      return {
        success: true,
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : '取消任务失败',
      };
    }
  }

  /**
   * 格式化阶段统计信息
   */
  formatStageStatistics(
    stageProgress: SortingUpdateProgress['stage_progress']
  ): string {
    const stages = Object.entries(stageProgress);
    const stats = stages
      .map(([stageName, stats]) => {
        const stageLabel = this.getStageLabel(stageName);
        const statusIcon =
          stats.status === 'completed'
            ? '✅'
            : stats.status === 'failed'
              ? '❌'
              : stats.status === 'running'
                ? '🔄'
                : '⏳';

        return `${statusIcon} ${stageLabel}: 成功 ${stats.success_count}个, 失败 ${stats.error_count}个, 耗时 ${this.formatTime(stats.execution_time || 0)}`;
      })
      .join('\n');

    return `\n分阶段统计:\n${stats}`;
  }

  /**
   * 格式化总体统计信息
   */
  formatOverallStatistics(progress: SortingUpdateProgress): string {
    const totalTime = progress.processing_stats?.total_execution_time || 0;
    const successRate =
      progress.total_stocks > 0
        ? ((progress.success_count / progress.total_stocks) * 100).toFixed(1)
        : '0';

    return `排序更新完成！总计处理 ${progress.total_stocks} 个股票，成功 ${progress.success_count} 个，失败 ${progress.error_count} 个，成功率 ${successRate}%，总耗时 ${this.formatTime(totalTime)}`;
  }

  /**
   * 获取阶段标签
   */
  private getStageLabel(stageName: string): string {
    const labels: { [key: string]: string } = {
      roc_recalculation: 'ROC重新计算',
      roe_recalculation: 'ROE重新计算',
      magic_sort_update: '神奇排序更新',
    };
    return labels[stageName] || stageName;
  }

  /**
   * 格式化时间
   */
  private formatTime(seconds: number): string {
    if (seconds < 60) {
      return `${seconds.toFixed(1)}秒`;
    } else if (seconds < 3600) {
      return `${(seconds / 60).toFixed(1)}分钟`;
    } else {
      return `${(seconds / 3600).toFixed(1)}小时`;
    }
  }
}

export const magicSortSortingUpdateService =
  new MagicSortSortingUpdateService();
export default magicSortSortingUpdateService;
