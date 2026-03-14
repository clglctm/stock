import React from 'react';
import BaseDataDownloadCard, { UpdateProgress } from './BaseDataDownloadCard';

const StockDailyDataCard: React.FC = () => {
  // 自定义下载启动函数
  const handleDownloadStart = async () => {
    // 使用技术分析的批量更新API，它会自动从stocks表获取所有股票代码
    // 等同于运行数据下载.sh脚本并选择"最近7天"的选项
    const endDate = new Date().toISOString().split('T')[0]; // 今天
    const startDate = new Date(Date.now() - 6 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]; // 今天往前6天（最近7天）

    const response = await fetch('http://127.0.0.1:8000/api/v1/technical-analysis/batch-update-technical-analysis', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        start_date: startDate,
        end_date: endDate,
        period: 'daily'
      })
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
    }

    const result = await response.json();
    
    // 技术分析批量更新API可能不返回task_id，而是直接完成
    // 如果返回了task_id，使用它；否则任务可能已经完成或使用WebSocket推送进度
    if (result.success) {
      if (result.data?.task_id) {
        return { task_id: result.data.task_id };
      } else {
        // 如果没有task_id，说明任务可能已经完成或使用其他方式跟踪进度
        // 返回成功，但不设置task_id，这样BaseDataDownloadCard会认为任务已完成
        return { success: true, message: result.message || '下载任务已启动' };
      }
    } else {
      throw new Error(result.message || '下载任务启动失败');
    }
  };

  // 解析进度数据
  const getProgressData = (response: any): UpdateProgress => {
    const progressData = response.progress || response.data?.progress || {};
    return {
      total: progressData.total || 0,
      processed: progressData.processed || 0,
      success: progressData.success || 0,
      errors: progressData.errors || 0,
      percentage: progressData.percentage || 0,
      status: (response.status || progressData.status || 'idle') as 'idle' | 'processing' | 'completed' | 'error'
    };
  };

  // 解析统计数据
  const getStatsData = (response: any) => {
    if (response.success && response.data) {
      return {
        count: response.data.total_count || 0,
        lastUpdate: response.data.last_update_time
      };
    }
    return { count: 0 };
  };

  return (
    <BaseDataDownloadCard
      title="股票日交易数据下载"
      icon="📊"
      description="下载所有股票的日K线交易数据，包括开盘价、收盘价、最高价、最低价、成交量等信息。系统会自动从stocks表获取所有股票代码进行批量下载。"
      statsEndpoint="http://127.0.0.1:8000/api/v1/stock-basic-info/stats"
      downloadEndpoint="http://127.0.0.1:8000/api/v1/technical-analysis/batch-update-technical-analysis"
      progressEndpoint={(taskId: string) => `http://127.0.0.1:8000/api/v1/batch-update-tasks/progress/${taskId}`}
      getStatsData={getStatsData}
      getProgressData={getProgressData}
      onDownloadStart={handleDownloadStart}
      buttonText="下载股票日交易数据"
      requestMethod="POST"
      requestBody={{
        start_date: new Date(Date.now() - 6 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 最近7天：今天往前6天
        end_date: new Date().toISOString().split('T')[0], // 今天
        period: 'daily'
      }}
    />
  );
};

export default StockDailyDataCard;

