/**
 * 批量更新面板组件
 * ==================
 * 
 * 提供批量更新功能的用户界面，包括：
 * 1. 批量更新控制面板
 * 2. 进度显示
 * 3. 任务管理
 * 4. 错误处理
 * 
 * 作者: 股票分析大师团队
 * 版本: v3.3
 * 创建时间: 2025-01-15
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useBatchUpdate } from '../hooks/useBatchUpdate';
import BatchUpdateProgress from './BatchUpdateProgress';
import TimeRangeSelector, { DateRange, DataSourceTimeRange, TimeRangeSuggestion } from './TimeRangeSelector';
import DataSourceInfo, { DataSourceStatus, DataSourceMetrics } from './DataSourceInfo';
import '../styles/batch-update-panel.css';

interface BatchUpdatePanelProps {
  onUpdateComplete?: (result: BatchUpdateResult) => void;
  onUpdateError?: (error: string) => void;
  onHide?: () => void;
  className?: string;
}

interface BatchUpdateResult {
  taskId: string;
  totalStocks: number;
  successCount: number;
  errorCount: number;
  executionTime: number;
}

interface BatchUpdateConfig {
  forceRefresh: boolean;
  batchSize: number;
  dateRange: DateRange;
}

const BatchUpdatePanel: React.FC<BatchUpdatePanelProps> = ({
  onUpdateComplete,
  onUpdateError,
  onHide,
  className = ''
}) => {
  const {
    taskId,
    progress,
    isRunning,
    error,
    startBatchUpdate
  } = useBatchUpdate();

  const [config, setConfig] = useState<BatchUpdateConfig>({
    forceRefresh: false,
    batchSize: 10,
    dateRange: {
      startDate: '2024-01-01',
      endDate: '2024-12-31'
    }
  });

  const [showConfig, setShowConfig] = useState(false);
  const [lastResult, setLastResult] = useState<BatchUpdateResult | null>(null);
  
  // 数据源信息状态
  const [dataSourceInfo] = useState<DataSourceTimeRange | undefined>(undefined);
  const [dataSourceStatus] = useState<DataSourceStatus>({
    name: 'AkShare',
    status: 'online',
    last_check: new Date().toISOString()
  });
  const [dataSourceMetrics] = useState<DataSourceMetrics>({
    total_stocks: 0,
    total_records: 0,
    last_updated: new Date().toISOString(),
    data_quality: 'good',
    coverage_rate: 95.0
  });
  
  // 时间范围建议
  const [timeRangeSuggestions] = useState<TimeRangeSuggestion[]>(() => {
    const today = new Date();
    const formatDate = (date: Date) => date.toISOString().split('T')[0];
    
    const fiveYearsAgo = new Date(today);
    fiveYearsAgo.setFullYear(today.getFullYear() - 5);
    
    const oneYearAgo = new Date(today);
    oneYearAgo.setFullYear(today.getFullYear() - 1);
    
    const oneMonthAgo = new Date(today);
    oneMonthAgo.setMonth(today.getMonth() - 1);

    return [
      {
        name: '最近五年',
        start_date: formatDate(fiveYearsAgo),
        end_date: formatDate(today),
        description: '获取最近五年的完整历史数据'
      },
      {
        name: '最近一年',
        start_date: formatDate(oneYearAgo),
        end_date: formatDate(today),
        description: '获取最近一年的完整数据'
      },
      {
        name: '最近一个月',
        start_date: formatDate(oneMonthAgo),
        end_date: formatDate(today),
        description: '获取最近一个月的数据'
      }
    ];
  });

  // 处理时间范围变化
  const handleDateRangeChange = useCallback((newRange: DateRange) => {
    setConfig(prev => ({ ...prev, dateRange: newRange }));
  }, []);

  // 处理批量更新开始
  const handleStartUpdate = useCallback(async () => {
    try {
      await startBatchUpdate(config.forceRefresh, config.batchSize, config.dateRange);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '启动批量更新失败';
      onUpdateError?.(errorMessage);
    }
  }, [config, startBatchUpdate, onUpdateError]);

  // 处理隐藏面板
  const handleHidePanel = useCallback(() => {
    onHide?.();
  }, [onHide]);

  // 监听任务完成
  useEffect(() => {
    if (progress && progress.status === 'completed' && !isRunning) {
      const result: BatchUpdateResult = {
        taskId: progress.task_id,
        totalStocks: progress.total_stocks,
        successCount: progress.success_count,
        errorCount: progress.error_count,
        executionTime: progress.processing_stats?.avg_execution_time || 0
      };
      
      setLastResult(result);
      onUpdateComplete?.(result);
    }
  }, [progress, isRunning, onUpdateComplete]);

  // 监听错误
  useEffect(() => {
    if (error) {
      onUpdateError?.(error);
    }
  }, [error, onUpdateError]);


  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className={`batch-update-panel ${className}`}
    >
      {/* 面板标题 */}
      <div className="batch-update-header">
        <h3>🔄 批量更新数据</h3>
        <p className="batch-update-description">
          更新stockdatadetail表中所有股票的19项核心指标数据，计算ROC和ROE，并重新排序
        </p>
      </div>

      {/* 数据源信息 */}
      <DataSourceInfo
        status={dataSourceStatus}
        metrics={dataSourceMetrics}
        timeRange={{
          earliest_date: '2020-01-01',
          latest_date: '2025-09-27',
          available_periods: ['daily', 'weekly', 'monthly'],
          update_frequency: '实时'
        }}
        showDetails={true}
        collapsible={true}
        className="data-source-info-section"
      />

      {/* 时间范围选择器 */}
      <div className="time-range-section">
        <h4>📅 选择时间范围</h4>
        <TimeRangeSelector
          value={config.dateRange}
          onRangeChange={handleDateRangeChange}
          dataSourceInfo={dataSourceInfo}
          suggestions={timeRangeSuggestions}
          showDataSourceInfo={false}
          showSuggestions={true}
          disabled={isRunning}
          className="batch-update-time-range"
        />
      </div>

      {/* 配置面板 */}
      <AnimatePresence>
        {showConfig && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="batch-update-config"
          >
            <div className="config-item">
              <label>
                <input
                  type="checkbox"
                  checked={config.forceRefresh}
                  onChange={(e) => setConfig(prev => ({ ...prev, forceRefresh: e.target.checked }))}
                />
                强制刷新所有数据（忽略缓存）
              </label>
            </div>
            
            <div className="config-item">
              <label>
                批处理大小：
                <select
                  value={config.batchSize}
                  onChange={(e) => setConfig(prev => ({ ...prev, batchSize: parseInt(e.target.value) }))}
                >
                  <option value={5}>5个股票/批</option>
                  <option value={10}>10个股票/批</option>
                  <option value={20}>20个股票/批</option>
                  <option value={50}>50个股票/批</option>
                </select>
              </label>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 控制按钮 */}
      <div className="batch-update-controls">
        <button
          onClick={() => setShowConfig(!showConfig)}
          className="config-toggle-btn"
          disabled={isRunning}
        >
          ⚙️ {showConfig ? '隐藏配置' : '显示配置'}
        </button>

        {!isRunning ? (
          <button
            onClick={handleStartUpdate}
            className="start-btn"
            disabled={!!taskId}
          >
            🚀 开始批量更新
          </button>
        ) : (
          <button
            onClick={handleHidePanel}
            className="hide-btn"
          >
            👁️ 隐藏更新面板
          </button>
        )}
      </div>

      {/* 进度显示 */}
      {isRunning && progress && (
        <BatchUpdateProgress
          progress={progress}
          className="batch-update-progress"
        />
      )}

      {/* 错误显示 */}
      {error && (
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="batch-update-error"
        >
          <div className="error-icon">⚠️</div>
          <div className="error-content">
            <h4>更新失败</h4>
            <p>{error}</p>
          </div>
        </motion.div>
      )}

      {/* 完成结果显示 */}
      {lastResult && !isRunning && (
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="batch-update-result"
        >
          <div className="result-icon">✅</div>
          <div className="result-content">
            <h4>批量更新完成</h4>
            <div className="result-stats">
              <div className="stat-item">
                <span className="stat-label">总股票数：</span>
                <span className="stat-value">{lastResult.totalStocks}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">成功：</span>
                <span className="stat-value success">{lastResult.successCount}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">失败：</span>
                <span className="stat-value error">{lastResult.errorCount}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">成功率：</span>
                <span className="stat-value">
                  {lastResult.totalStocks > 0 
                    ? ((lastResult.successCount / lastResult.totalStocks) * 100).toFixed(1)
                    : 0}%
                </span>
              </div>
            </div>
          </div>
        </motion.div>
      )}

      {/* 使用说明 */}
      <div className="batch-update-help">
        <details>
          <summary>📖 使用说明</summary>
          <div className="help-content">
            <h4>批量更新功能说明：</h4>
            <ul>
              <li><strong>数据获取：</strong>从外部数据源获取19项核心财务指标</li>
              <li><strong>指标计算：</strong>计算ROC（有形资本回报率）和ROE（企业收益率）</li>
              <li><strong>排序更新：</strong>更新ROC、ROE、MagicSort三个排序表</li>
              <li><strong>进度跟踪：</strong>实时显示更新进度和预计剩余时间</li>
              <li><strong>错误处理：</strong>单个股票失败不影响整体更新</li>
            </ul>
            
            <h4>配置选项：</h4>
            <ul>
              <li><strong>强制刷新：</strong>忽略缓存，重新获取所有数据</li>
              <li><strong>批处理大小：</strong>控制每批处理的股票数量，影响内存使用和速度</li>
            </ul>
            
            <h4>注意事项：</h4>
            <ul>
              <li>批量更新可能需要较长时间，请耐心等待</li>
              <li>建议在网络状况良好时进行批量更新</li>
              <li>更新过程中可以隐藏面板，任务会在后台继续执行</li>
              <li>更新完成后会自动刷新排序结果</li>
            </ul>
          </div>
        </details>
      </div>
    </motion.div>
  );
};

export default BatchUpdatePanel;
