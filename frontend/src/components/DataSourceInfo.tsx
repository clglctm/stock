/**
 * 数据源信息组件
 * ================
 * 
 * 显示数据源状态、时间范围、数据质量等信息
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './DataSourceInfo.css';

// 类型定义
export interface DataSourceStatus {
  name: string;
  status: 'online' | 'offline' | 'error' | 'loading';
  last_check: string;
  response_time?: number;
  error_message?: string;
}

export interface DataSourceMetrics {
  total_stocks: number;
  total_records: number;
  last_updated: string;
  data_quality: 'excellent' | 'good' | 'fair' | 'poor';
  coverage_rate: number;
}

export interface DataSourceTimeRange {
  earliest_date: string;
  latest_date: string;
  available_periods: string[];
  update_frequency: string;
}

export interface DataSourceInfoProps {
  /** 数据源状态 */
  status: DataSourceStatus;
  /** 数据源指标 */
  metrics: DataSourceMetrics;
  /** 时间范围信息 */
  timeRange: DataSourceTimeRange;
  /** 是否显示详细信息 */
  showDetails?: boolean;
  /** 是否可折叠 */
  collapsible?: boolean;
  /** 自定义样式类名 */
  className?: string;
}

const DataSourceInfo: React.FC<DataSourceInfoProps> = ({
  status,
  metrics,
  timeRange,
  showDetails = true,
  collapsible = true,
  className = ''
}) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);

  // 获取状态图标
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'online':
        return '🟢';
      case 'offline':
        return '🔴';
      case 'error':
        return '🟡';
      case 'loading':
        return '🔄';
      default:
        return '⚪';
    }
  };

  // 获取状态文本
  const getStatusText = (status: string) => {
    switch (status) {
      case 'online':
        return '在线';
      case 'offline':
        return '离线';
      case 'error':
        return '错误';
      case 'loading':
        return '加载中';
      default:
        return '未知';
    }
  };

  // 获取数据质量颜色
  const getQualityColor = (quality: string) => {
    switch (quality) {
      case 'excellent':
        return '#4CAF50';
      case 'good':
        return '#8BC34A';
      case 'fair':
        return '#FF9800';
      case 'poor':
        return '#F44336';
      default:
        return '#9E9E9E';
    }
  };

  // 获取数据质量文本
  const getQualityText = (quality: string) => {
    switch (quality) {
      case 'excellent':
        return '优秀';
      case 'good':
        return '良好';
      case 'fair':
        return '一般';
      case 'poor':
        return '较差';
      default:
        return '未知';
    }
  };

  // 刷新数据源状态
  const handleRefresh = async () => {
    setIsRefreshing(true);
    // 这里可以调用API刷新数据源状态
    setTimeout(() => {
      setIsRefreshing(false);
    }, 1000);
  };

  // 格式化时间
  const formatTime = (timeString: string) => {
    return new Date(timeString).toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  };

  // 格式化数字
  const formatNumber = (num: number) => {
    if (num >= 1000000) {
      return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
      return (num / 1000).toFixed(1) + 'K';
    }
    return num.toLocaleString();
  };

  return (
    <div className={`data-source-info ${className}`}>
      {/* 主要状态显示 */}
      <div className="data-source-header">
        <div className="status-section">
          <div className="status-indicator">
            <span className="status-icon">{getStatusIcon(status.status)}</span>
            <span className="status-text">{getStatusText(status.status)}</span>
          </div>
          <div className="data-source-name">{status.name}</div>
        </div>

        <div className="action-buttons">
          <button
            type="button"
            className="refresh-button"
            onClick={handleRefresh}
            disabled={isRefreshing}
          >
            {isRefreshing ? '🔄' : '🔄'}
          </button>
          
          {collapsible && (
            <button
              type="button"
              className="expand-button"
              onClick={() => setIsExpanded(!isExpanded)}
            >
              {isExpanded ? '▲' : '▼'}
            </button>
          )}
        </div>
      </div>

      {/* 错误信息 */}
      {status.status === 'error' && status.error_message && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="error-message"
        >
          <span className="error-icon">⚠️</span>
          <span className="error-text">{status.error_message}</span>
        </motion.div>
      )}

      {/* 响应时间显示 */}
      {status.response_time && (
        <div className="response-time">
          响应时间: {status.response_time}ms
        </div>
      )}

      {/* 详细信息 */}
      <AnimatePresence>
        {(showDetails && !collapsible) || (collapsible && isExpanded) ? (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="data-source-details"
          >
            {/* 数据指标 */}
            <div className="metrics-section">
              <h4 className="section-title">📊 数据指标</h4>
              <div className="metrics-grid">
                <div className="metric-item">
                  <div className="metric-label">股票数量</div>
                  <div className="metric-value">{formatNumber(metrics.total_stocks)}</div>
                </div>
                <div className="metric-item">
                  <div className="metric-label">总记录数</div>
                  <div className="metric-value">{formatNumber(metrics.total_records)}</div>
                </div>
                <div className="metric-item">
                  <div className="metric-label">数据质量</div>
                  <div 
                    className="metric-value quality"
                    style={{ color: getQualityColor(metrics.data_quality) }}
                  >
                    {getQualityText(metrics.data_quality)}
                  </div>
                </div>
                <div className="metric-item">
                  <div className="metric-label">覆盖率</div>
                  <div className="metric-value">{metrics.coverage_rate.toFixed(1)}%</div>
                </div>
              </div>
            </div>

            {/* 时间范围信息 */}
            <div className="time-range-section">
              <h4 className="section-title">⏰ 时间范围</h4>
              <div className="time-range-grid">
                <div className="time-range-item">
                  <div className="time-range-label">最早日期</div>
                  <div className="time-range-value">{timeRange.earliest_date}</div>
                </div>
                <div className="time-range-item">
                  <div className="time-range-label">最新日期</div>
                  <div className="time-range-value">{timeRange.latest_date}</div>
                </div>
                <div className="time-range-item">
                  <div className="time-range-label">更新频率</div>
                  <div className="time-range-value">{timeRange.update_frequency}</div>
                </div>
                <div className="time-range-item">
                  <div className="time-range-label">可用周期</div>
                  <div className="time-range-value">
                    {timeRange.available_periods.join(', ')}
                  </div>
                </div>
              </div>
            </div>

            {/* 最后更新时间 */}
            <div className="last-updated">
              <span className="last-updated-label">最后检查:</span>
              <span className="last-updated-value">{formatTime(status.last_check)}</span>
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
};

export default DataSourceInfo;
