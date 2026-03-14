import React from 'react';
import BaseDataDownloadCard, { UpdateProgress } from './BaseDataDownloadCard';
import { marketDataService, MarketDataUpdateRequest } from '../services/marketDataService';

const IndexDataCard: React.FC = () => {
  // 定义要下载的指数列表
  const indices = [
    { type: 'shanghai', name: '上证指数' },
    { type: 'shenzhen', name: '深证成指' },
    { type: 'csi300', name: '沪深300' },
    { type: 'gem', name: '创业板指' }
  ];

  // 计算"最近一周"的日期范围
  const calculateWeekDateRange = (): { startDate: string; endDate: string } => {
    const today = new Date();
    const endDate = today.toISOString().split('T')[0];
    const start = new Date(today);
    start.setDate(start.getDate() - 7);
    const startDate = start.toISOString().split('T')[0];
    return { startDate, endDate };
  };

  // 自定义下载启动函数 - 等同于技术分析页面选择"最近一周"后点击"指数数据更新"
  const handleDownloadStart = async () => {
    try {
      // 计算"最近一周"的日期范围
      const dateRange = calculateWeekDateRange();

      // 调用指数数据更新服务（与技术分析页面相同）
      const request: MarketDataUpdateRequest = {
        start_date: dateRange.startDate,
        end_date: dateRange.endDate
      };

      const result = await marketDataService.updateMarketData(request);

      if (result.success) {
        if (result.total_records > 0) {
          return {
            success: true,
            message: `✅ 指数数据更新完成！共更新 ${result.total_records} 条记录，涉及指数：${result.updated_indices.join('、')}`
          };
        } else {
          return {
            success: true,
            message: `⚠️ 指数数据更新完成，但未获取到新数据。可能是：1) 日期范围内无交易数据 2) 数据源暂时不可用。建议尝试更近的日期范围。`
          };
        }
      } else {
        // 检查是否有具体的错误信息
        if (result.errors && result.errors.length > 0) {
          const errorSummary = result.errors.slice(0, 2).join('；');
          throw new Error(`❌ 更新失败：${errorSummary}${result.errors.length > 2 ? '...' : ''}`);
        } else {
          throw new Error(`❌ 更新失败：${result.message}`);
        }
      }
    } catch (error) {
      throw new Error(error instanceof Error ? error.message : '下载失败');
    }
  };

  // 解析进度数据（指数下载可能没有进度跟踪）
  const getProgressData = (response: any): UpdateProgress => {
    const progressData = response.progress || response.data?.progress || {};
    return {
      total: progressData.total || indices.length,
      processed: progressData.processed || 0,
      success: progressData.success || 0,
      errors: progressData.errors || 0,
      percentage: progressData.percentage || 0,
      status: (response.status || progressData.status || 'idle') as 'idle' | 'processing' | 'completed' | 'error'
    };
  };

  return (
    <BaseDataDownloadCard
      title="指数数据下载"
      icon="📉"
      description="下载主要指数数据，包括上证指数、深证成指、沪深300、创业板指等。"
      downloadEndpoint="http://127.0.0.1:8000/api/v1/market-data/query"
      getProgressData={getProgressData}
      onDownloadStart={handleDownloadStart}
      buttonText="下载指数数据"
      requestMethod="GET"
    />
  );
};

export default IndexDataCard;

