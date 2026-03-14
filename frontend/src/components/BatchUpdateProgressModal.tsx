/**
 * 批量更新进度对话框组件 - 多数据源版本
 * ======================================
 * 
 * 功能：
 * - 实时显示多数据源渐进式更新K线数据的进度
 * - 显示当前处理的股票信息和优先级状态
 * - 显示成功/失败统计和错误分类
 * - 显示处理阶段（渐进式处理中/重试中/完成）
 * - 显示多数据源健康状态和性能指标
 * - 显示数据源切换和故障恢复信息
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-10-11
 * 多数据源优化: 2025-01-20
 */

import React, { useState, useEffect } from 'react';
import './BatchUpdateProgressModal.css';

interface ErrorTypeDistribution {
  [errorType: string]: number;
}

interface NetworkHealthStatus {
  network_health_score: number;
  success_rate: number;
  total_attempts: number;
  error_type_distribution: ErrorTypeDistribution;
}

interface MicroBatchInfo {
  batch_size: number;
  total_batches: number;
  batch_delay: number;
}

interface DataSourceStatus {
  enabled: boolean;
  status: string;
  health_score: number;
  priority: number;
  weight: number;
  total_requests: number;
  successful_requests: number;
  failed_requests: number;
  success_rate: number;
  avg_response_time: number;
  consecutive_failures: number;
  last_success_time: string | null;
  last_failure_time: string | null;
  error_counts: { [key: string]: number };
}

interface HealthSummary {
  timestamp: string;
  total_sources: number;
  source_status: { [sourceType: string]: DataSourceStatus };
  overall_health: string;
  active_alerts: number;
  health_distribution: {
    excellent: number;
    good: number;
    fair: number;
    poor: number;
    critical: number;
  };
}

interface ProgressiveReport {
  total_tasks: number;
  successful_tasks: number;
  failed_tasks: number;
  success_rate: number;
  processing_time: number;
  priority_summary: {
    [priority: string]: {
      total: number;
      successful: number;
      failed: number;
    };
  };
  start_time: string | null;
  end_time: string | null;
}

interface BatchUpdateProgressModalProps {
  visible: boolean;
  progress: number;
  currentStock: string;
  currentStockName: string;
  totalStocks: number;
  processedCount: number;
  successfulCount: number;
  failedCount: number;
  dataRecordsCount?: number;  // 本次获取的数据条数（保留用于兼容）
  newRecordsCount?: number;    // 新增数据总量
  totalKlineRecords?: number;  // 已获取数据总量（从数据库查询）
  totalExpectedRecords?: number;  // 完整数据总量
  completenessScore?: number;  // 股票数据完整度（0-1）
  stage: string;
  message: string;
  // 新增多数据源相关属性
  currentBatch?: number;
  totalBatches?: number;
  errorTypeDistribution?: ErrorTypeDistribution;
  networkHealthStatus?: NetworkHealthStatus;
  microBatchInfo?: MicroBatchInfo;
  dataSourceStatus?: { [sourceType: string]: DataSourceStatus };
  healthSummary?: HealthSummary;
  progressiveReport?: ProgressiveReport;
  onCancel?: () => void;
}

const BatchUpdateProgressModal: React.FC<BatchUpdateProgressModalProps> = ({
  visible,
  progress,
  currentStock,
  currentStockName,
  totalStocks,
  processedCount,
  successfulCount,
  failedCount,
  dataRecordsCount = 0,
  newRecordsCount = 0,
  totalKlineRecords = 0,
  totalExpectedRecords = 0,
  completenessScore = 0,
  stage,
  message,
  currentBatch,
  totalBatches,
  errorTypeDistribution,
  networkHealthStatus,
  microBatchInfo,
  dataSourceStatus,
  healthSummary,
  progressiveReport,
  onCancel
}) => {
  // 添加自动关闭逻辑：当处理完成时自动关闭对话框
  useEffect(() => {
    if (visible && stage === 'completed' && progress === 100) {
      const timer = setTimeout(() => {
        // 通知父组件关闭对话框
        if (onCancel) {
          onCancel();
        }
      }, 3000); // 3秒后自动关闭
      
      return () => clearTimeout(timer);
    }
  }, [visible, stage, progress, onCancel]);

  if (!visible) return null;

  // 根据阶段显示不同的提示
  const getStageText = () => {
    switch (stage) {
      case 'processing':
        return '多数据源渐进式处理中...';
      case 'retrying':
        return '正在重试失败股票...';
      case 'completed':
        return '处理完成';
      case 'failed':
        return '处理失败';
      default:
        return '处理中...';
    }
  };

  // 获取数据源状态描述
  const getDataSourceStatusDescription = (status: string) => {
    const descriptions: { [key: string]: string } = {
      'healthy': '健康',
      'degraded': '降级',
      'unhealthy': '不健康',
      'offline': '离线'
    };
    return descriptions[status] || status;
  };

  // 获取数据源健康度颜色
  const getDataSourceHealthColor = (healthScore: number) => {
    if (healthScore >= 0.8) return '#52c41a';  // 绿色
    if (healthScore >= 0.6) return '#1890ff';  // 蓝色
    if (healthScore >= 0.4) return '#faad14';  // 橙色
    if (healthScore >= 0.2) return '#ff7a45';  // 红色
    return '#ff4d4f';  // 深红色
  };

  // 获取优先级描述
  const getPriorityDescription = (priority: string) => {
    const descriptions: { [key: string]: string } = {
      'critical': '关键',
      'high': '高',
      'medium': '中',
      'low': '低',
      'unknown': '未知'
    };
    return descriptions[priority] || priority;
  };

  // 获取错误类型的中文描述
  const getErrorTypeDescription = (errorType: string) => {
    const descriptions: { [key: string]: string } = {
      'network_error': '网络连接错误',
      'parse_error': '数据解析错误',
      'rate_limit': 'API限流错误',
      'server_error': '服务器错误',
      'timeout_error': '请求超时错误',
      'unknown_error': '未知错误'
    };
    return descriptions[errorType] || errorType;
  };

  // 获取网络健康状态描述
  const getNetworkHealthDescription = (score: number) => {
    if (score >= 0.8) return '优秀';
    if (score >= 0.6) return '良好';
    if (score >= 0.4) return '一般';
    return '较差';
  };

  // 计算成功率
  const successRate = processedCount > 0 ? (successfulCount / processedCount * 100).toFixed(1) : '0.0';

  // 根据进度显示不同的颜色
  const getProgressColor = () => {
    if (progress === 100) return '#52c41a';
    if (stage === 'retrying') return '#faad14';
    return '#1890ff';
  };

  return (
    <div className="batch-update-modal-overlay">
      <div className="batch-update-modal">
        {/* 标题 */}
        <div className="modal-header">
          <h2 className="modal-title">批量更新K线数据</h2>
          <span className="stage-badge" style={{ backgroundColor: getProgressColor() }}>
            {getStageText()}
          </span>
        </div>

        {/* 进度条 */}
        <div className="progress-section">
          <div className="progress-bar-container">
            <div 
              className="progress-bar-fill" 
              style={{ 
                width: `${progress}%`,
                backgroundColor: getProgressColor()
              }}
            />
          </div>
          <div className="progress-text">{progress}%</div>
        </div>

        {/* 多数据源状态 */}
        {dataSourceStatus && (
          <div className="data-sources-status">
            <div className="data-sources-title">数据源状态：</div>
            <div className="data-sources-grid">
              {Object.entries(dataSourceStatus).map(([sourceType, status]) => (
                <div key={sourceType} className="data-source-item">
                  <div className="data-source-name">{sourceType}</div>
                  <div className="data-source-status" 
                       style={{ color: getDataSourceHealthColor(status.health_score) }}>
                    {getDataSourceStatusDescription(status.status)}
                  </div>
                  <div className="data-source-metrics">
                    <span>健康度: {(status.health_score * 100).toFixed(1)}%</span>
                    <span>成功率: {(status.success_rate * 100).toFixed(1)}%</span>
                    <span>响应时间: {status.avg_response_time.toFixed(0)}ms</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 整体健康状态 */}
        {healthSummary && (
          <div className="overall-health">
            <div className="health-title">整体健康状态：</div>
            <div className="health-info">
              <span className="health-status" 
                    style={{ color: getDataSourceHealthColor(0) }}>
                {healthSummary.overall_health}
              </span>
              {/* 总体健康度数值字段已移除，仅展示状态 */}
              {healthSummary.active_alerts > 0 && (
                <span className="active-alerts">
                  活跃告警: {healthSummary.active_alerts}
                </span>
              )}
            </div>
          </div>
        )}

        {/* 渐进式更新信息 */}
        {progressiveReport && (
          <div className="progressive-update-info">
            <div className="progressive-title">渐进式更新报告：</div>
            <div className="progressive-details">
              <div className="priority-summary">
                {Object.entries(progressiveReport.priority_summary).map(([priority, summary]) => (
                  <div key={priority} className="priority-item">
                    <span className="priority-name">{getPriorityDescription(priority)}优先级:</span>
                    <span className="priority-stats">
                      总计{summary.total} | 成功{summary.successful} | 失败{summary.failed}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* 当前批次信息 */}
        {currentBatch && totalBatches && (
          <div className="batch-info">
            <div className="batch-label">当前批次：</div>
            <div className="batch-value">
              第 {currentBatch} / {totalBatches} 批次
            </div>
          </div>
        )}

        {/* 当前股票信息 */}
        {currentStock && (
          <div className="stock-info">
            <div className="stock-info-label">当前股票：</div>
            <div className="stock-info-value">
              {currentStockName} ({currentStock})
            </div>
          </div>
        )}

        {/* 网络健康状态 */}
        {networkHealthStatus && (
          <div className="network-health">
            <div className="network-health-label">网络健康度：</div>
            <div className="network-health-value">
              {getNetworkHealthDescription(networkHealthStatus.network_health_score)} 
              ({networkHealthStatus.network_health_score.toFixed(2)})
            </div>
          </div>
        )}

        {/* 统计信息 - 显示5个统计块 */}
        <div className="stats-grid">
          {/* 第一排 */}
          <div className="stat-item stat-total">
            <div className="stat-label">全部股票数量</div>
            <div className="stat-value">{totalStocks}</div>
          </div>
          <div className="stat-item stat-processed">
            <div className="stat-label">已经处理股票数量</div>
            <div className="stat-value">{processedCount}</div>
          </div>
          
          {/* 第二排 */}
          <div className="stat-item stat-total-data">
            <div className="stat-label">已经获取到的数量总量</div>
            <div className="stat-value">{totalKlineRecords.toLocaleString()}</div>
          </div>
          <div className="stat-item stat-new-data">
            <div className="stat-label">新增数据总量</div>
            <div className="stat-value">{newRecordsCount.toLocaleString()}</div>
          </div>
          <div className="stat-item stat-completeness">
            <div className="stat-label">股票数据完整度</div>
            <div className="stat-value">
              {totalExpectedRecords > 0 && completenessScore >= 0
                ? `${(completenessScore * 100).toFixed(1)}%`
                : '计算中...'}
            </div>
          </div>
        </div>

        {/* 错误分类统计 */}
        {errorTypeDistribution && Object.keys(errorTypeDistribution).length > 0 && (
          <div className="error-distribution">
            <div className="error-distribution-title">错误分类统计：</div>
            <div className="error-distribution-list">
              {Object.entries(errorTypeDistribution).map(([errorType, count]) => (
                <div key={errorType} className="error-distribution-item">
                  <span className="error-type">{getErrorTypeDescription(errorType)}</span>
                  <span className="error-count">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 取消按钮 */}
        {onCancel && progress < 100 && (
          <div className="modal-footer">
            <button 
              className="cancel-button" 
              onClick={onCancel}
            >
              取消
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default BatchUpdateProgressModal;

