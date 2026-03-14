/**
 * 数据源状态显示组件
 * ====================
 * 
 * 显示数据源状态信息，包括：
 * 1. 数据源连接状态
 * 2. 可用时间范围
 * 3. 性能指标
 * 4. 错误历史
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './DataSourceStatus.css';

// 类型定义
export interface DataSourceStatus {
  name: string;
  status: 'online' | 'offline' | 'degraded' | 'unknown';
  earliest_date: string;
  latest_date: string;
  total_records: number;
  last_updated?: string;
  metrics: {
    response_time: number;
    success_rate: number;
    error_rate: number;
    total_requests: number;
    successful_requests: number;
    failed_requests: number;
    last_check?: string;
    last_error?: string;
  };
  error_history: string[];
}

export interface DataSourceStatusProps {
  /** 是否显示详细信息 */
  showDetails?: boolean;
  /** 是否自动刷新 */
  autoRefresh?: boolean;
  /** 刷新间隔（毫秒） */
  refreshInterval?: number;
  /** 自定义样式类名 */
  className?: string;
}

const DataSourceStatusComponent: React.FC<DataSourceStatusProps> = ({
  showDetails = false,
  autoRefresh = true,
  refreshInterval = 30000, // 30秒
  className = ''
}) => {
  // 状态管理
  const [dataSourceStatus, setDataSourceStatus] = useState<DataSourceStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);

  // API基础URL
  const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

  /**
   * 获取数据源状态
   */
  const fetchDataSourceStatus = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await fetch(`${API_BASE_URL}/api/v1/data-source-status/status?source_name=akshare`);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (result.success && result.data) {
        setDataSourceStatus(result.data);
        setLastUpdate(new Date());
      } else {
        throw new Error(result.message || '获取数据源状态失败');
      }

    } catch (err) {
      console.error('获取数据源状态失败:', err);
      setError(err instanceof Error ? err.message : '未知错误');
    } finally {
      setLoading(false);
    }
  }, [API_BASE_URL]);

  /**
   * 测试数据源连接
   */
  const testDataSource = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await fetch(`${API_BASE_URL}/api/v1/data-source/test`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          source_name: 'akshare',
          test_params: {
            stock_code: '000001',
            period: 'daily'
          }
        })
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (result.success) {
        // 测试成功后刷新状态
        await fetchDataSourceStatus();
      } else {
        throw new Error(result.message || '数据源测试失败');
      }

    } catch (err) {
      console.error('数据源测试失败:', err);
      setError(err instanceof Error ? err.message : '未知错误');
    } finally {
      setLoading(false);
    }
  }, [API_BASE_URL, fetchDataSourceStatus]);

  /**
   * 清除错误历史
   */
  const clearErrorHistory = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/data-source/error-history?source_name=akshare`, {
        method: 'DELETE'
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (result.success) {
        // 清除成功后刷新状态
        await fetchDataSourceStatus();
      } else {
        throw new Error(result.message || '清除错误历史失败');
      }

    } catch (err) {
      console.error('清除错误历史失败:', err);
      setError(err instanceof Error ? err.message : '未知错误');
    }
  }, [API_BASE_URL, fetchDataSourceStatus]);

  // 初始加载
  useEffect(() => {
    fetchDataSourceStatus();
  }, [fetchDataSourceStatus]);

  // 自动刷新
  useEffect(() => {
    if (!autoRefresh) return;

    const interval = setInterval(() => {
      fetchDataSourceStatus();
    }, refreshInterval);

    return () => clearInterval(interval);
  }, [autoRefresh, refreshInterval, fetchDataSourceStatus]);

  /**
   * 获取状态图标
   */
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'online':
        return '🟢';
      case 'offline':
        return '🔴';
      case 'degraded':
        return '🟡';
      default:
        return '⚪';
    }
  };

  /**
   * 获取状态文本
   */
  const getStatusText = (status: string) => {
    switch (status) {
      case 'online':
        return '在线';
      case 'offline':
        return '离线';
      case 'degraded':
        return '降级';
      default:
        return '未知';
    }
  };

  /**
   * 格式化时间
   */
  const formatTime = (timeString?: string) => {
    if (!timeString) return '未知';
    return new Date(timeString).toLocaleString('zh-CN');
  };

  /**
   * 格式化响应时间
   */
  const formatResponseTime = (time: number) => {
    if (time < 1) {
      return `${(time * 1000).toFixed(0)}ms`;
    } else {
      return `${time.toFixed(2)}s`;
    }
  };

  if (loading && !dataSourceStatus) {
    return (
      <div className={`data-source-status ${className}`}>
        <div className="status-loading">
          <div className="spinner" />
          <span>正在加载数据源状态...</span>
        </div>
      </div>
    );
  }

  if (error && !dataSourceStatus) {
    return (
      <div className={`data-source-status ${className}`}>
        <div className="status-error">
          <div className="error-icon">⚠️</div>
          <div className="error-content">
            <div className="error-title">数据源状态获取失败</div>
            <div className="error-message">{error}</div>
            <button 
              className="retry-button"
              onClick={fetchDataSourceStatus}
            >
              重试
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!dataSourceStatus) {
    return null;
  }

  return (
    <div className={`data-source-status ${className}`}>
      {/* 主要状态显示 */}
      <div className="status-main">
        <div className="status-header">
          <div className="status-info">
            <span className="status-icon">{getStatusIcon(dataSourceStatus.status)}</span>
            <span className="status-name">{dataSourceStatus.name}</span>
            <span className={`status-badge ${dataSourceStatus.status}`}>
              {getStatusText(dataSourceStatus.status)}
            </span>
          </div>
          <div className="status-actions">
            <button 
              className="test-button"
              onClick={testDataSource}
              disabled={loading}
              title="测试数据源连接"
            >
              {loading ? '测试中...' : '测试'}
            </button>
            <button 
              className="refresh-button"
              onClick={fetchDataSourceStatus}
              disabled={loading}
              title="刷新状态"
            >
              🔄
            </button>
          </div>
        </div>

        {/* 基本信息 */}
        <div className="status-basic-info">
          <div className="info-item">
            <span className="info-label">可用时间范围:</span>
            <span className="info-value">
              {dataSourceStatus.earliest_date} 至 {dataSourceStatus.latest_date}
            </span>
          </div>
          <div className="info-item">
            <span className="info-label">总记录数:</span>
            <span className="info-value">
              {dataSourceStatus.total_records.toLocaleString()}
            </span>
          </div>
          <div className="info-item">
            <span className="info-label">最后更新:</span>
            <span className="info-value">
              {formatTime(dataSourceStatus.last_updated)}
            </span>
          </div>
        </div>

        {/* 错误信息 */}
        {error && (
          <div className="status-error-message">
            <div className="error-icon">⚠️</div>
            <div className="error-text">{error}</div>
          </div>
        )}
      </div>

      {/* 详细信息 */}
      <AnimatePresence>
        {showDetails && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="status-details"
          >
            {/* 性能指标 */}
            <div className="metrics-section">
              <h4 className="section-title">性能指标</h4>
              <div className="metrics-grid">
                <div className="metric-item">
                  <span className="metric-label">响应时间:</span>
                  <span className="metric-value">
                    {formatResponseTime(dataSourceStatus.metrics.response_time)}
                  </span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">成功率:</span>
                  <span className="metric-value">
                    {(dataSourceStatus.metrics.success_rate * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">错误率:</span>
                  <span className="metric-value">
                    {(dataSourceStatus.metrics.error_rate * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">总请求数:</span>
                  <span className="metric-value">
                    {dataSourceStatus.metrics.total_requests}
                  </span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">成功请求:</span>
                  <span className="metric-value">
                    {dataSourceStatus.metrics.successful_requests}
                  </span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">失败请求:</span>
                  <span className="metric-value">
                    {dataSourceStatus.metrics.failed_requests}
                  </span>
                </div>
              </div>
            </div>

            {/* 错误历史 */}
            {dataSourceStatus.error_history.length > 0 && (
              <div className="error-history-section">
                <div className="section-header">
                  <h4 className="section-title">错误历史</h4>
                  <button 
                    className="clear-button"
                    onClick={clearErrorHistory}
                    title="清除错误历史"
                  >
                    清除
                  </button>
                </div>
                <div className="error-history-list">
                  {dataSourceStatus.error_history.map((error, index) => (
                    <div key={index} className="error-history-item">
                      <span className="error-time">
                        {(() => {
                          const parts = error.split(': ');
                          if (parts.length > 0 && parts[0]) {
                            try {
                              return new Date(parts[0]).toLocaleString('zh-CN');
                            } catch (e) {
                              return '时间解析失败';
                            }
                          }
                          return '未知时间';
                        })()}
                      </span>
                      <span className="error-message">
                        {error.split(': ').slice(1).join(': ') || error}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* 最后检查时间 */}
            <div className="last-check-info">
              <span className="last-check-label">最后检查:</span>
              <span className="last-check-value">
                {formatTime(dataSourceStatus.metrics.last_check)}
              </span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 最后更新时间 */}
      {lastUpdate && (
        <div className="last-update">
          最后更新: {lastUpdate.toLocaleString('zh-CN')}
        </div>
      )}
    </div>
  );
};

export default DataSourceStatusComponent;
