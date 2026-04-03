/**
 * 排序专用批量更新组件
 * =====================
 * 
 * 专门负责排序表的批量更新操作，与K线数据更新完全独立。
 * 提供详细的阶段统计和进度显示。
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useSortingUpdate, SortingUpdateResult, StageResult } from '../../hooks/useSortingUpdate';
import './SortingBatchUpdatePanel.css';

interface SortingBatchUpdatePanelProps {
  onSortingUpdateComplete: (result: SortingUpdateResult) => void;
  onSortingUpdateError: (error: string) => void;
  className?: string;
}


const SortingBatchUpdatePanel: React.FC<SortingBatchUpdatePanelProps> = ({
  onSortingUpdateComplete,
  onSortingUpdateError,
  className = ''
}) => {
  const {
    taskId,
    progress,
    isRunning,
    error,
    startSortingUpdate,
    cancelSortingUpdate,
    clearError
  } = useSortingUpdate();

  const [lastResult, setLastResult] = useState<SortingUpdateResult | null>(null);
  const [showStageDetails, setShowStageDetails] = useState(false);

  // 处理批量更新开始
  const handleStartUpdate = useCallback(async () => {
    try {
      // 始终强制刷新，每次都从外部数据源获取最新数据
      await startSortingUpdate(true);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '启动排序批量更新失败';
      onSortingUpdateError?.(errorMessage);
    }
  }, [startSortingUpdate, onSortingUpdateError]);

  // 监听任务完成
  useEffect(() => {
    if (progress && progress.status === 'completed' && !isRunning) {
      const result: SortingUpdateResult = {
        taskId: progress.task_id,
        stageResults: {
          dataUpdate: {
            stageName: '数据获取与更新',
            status: progress.stage_progress?.stock_data_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.stock_data_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.stock_data_update?.success_count || 0,
            errorCount: progress.stage_progress?.stock_data_update?.error_count || 0,
            executionTime: progress.stage_progress?.stock_data_update?.execution_time || 0,
            errors: progress.stage_progress?.stock_data_update?.recent_errors
              ?.filter(error => error && error.stock_code)
              ?.map(error => ({
                stockCode: error.stock_code.split(':')[0] || error.stock_code || 'Unknown',
                reason: error.stock_code || '未知错误',
                timestamp: error.timestamp || new Date().toISOString()
              })) || []
          },
          rocCalculation: {
            stageName: 'ROC计算',
            status: progress.stage_progress?.roc_table_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.roc_table_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.roc_table_update?.success_count || 0,
            errorCount: progress.stage_progress?.roc_table_update?.error_count || 0,
            executionTime: progress.stage_progress?.roc_table_update?.execution_time || 0,
            errors: progress.stage_progress?.roc_table_update?.recent_errors
              ?.filter(error => error && error.stock_code)
              ?.map(error => ({
                stockCode: error.stock_code.split(':')[0] || error.stock_code || 'Unknown',
                reason: error.stock_code || '未知错误',
                timestamp: error.timestamp || new Date().toISOString()
              })) || []
          },
          roeCalculation: {
            stageName: 'ROE计算',
            status: progress.stage_progress?.roe_table_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.roe_table_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.roe_table_update?.success_count || 0,
            errorCount: progress.stage_progress?.roe_table_update?.error_count || 0,
            executionTime: progress.stage_progress?.roe_table_update?.execution_time || 0,
            errors: progress.stage_progress?.roe_table_update?.recent_errors
              ?.filter(error => error && error.stock_code)
              ?.map(error => ({
                stockCode: error.stock_code.split(':')[0] || error.stock_code || 'Unknown',
                reason: error.stock_code || '未知错误',
                timestamp: error.timestamp || new Date().toISOString()
              })) || []
          },
          magicSortUpdate: {
            stageName: '神奇排序更新',
            status: progress.stage_progress?.magic_sort_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.magic_sort_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.magic_sort_update?.success_count || 0,
            errorCount: progress.stage_progress?.magic_sort_update?.error_count || 0,
            executionTime: progress.stage_progress?.magic_sort_update?.execution_time || 0,
            errors: progress.stage_progress?.magic_sort_update?.recent_errors
              ?.filter(error => error && error.stock_code)
              ?.map(error => ({
                stockCode: error.stock_code.split(':')[0] || error.stock_code || 'Unknown',
                reason: error.stock_code || '未知错误',
                timestamp: error.timestamp || new Date().toISOString()
              })) || []
          }
        },
        overallStats: {
          successCount: progress.success_count || 0,
          errorCount: progress.error_count || 0,
          executionTime: progress.processing_stats?.total_execution_time || 0,
          dataQualityScore: 95 // 默认质量分数，实际应该从后端获取
        }
      };
      
      setLastResult(result);
      onSortingUpdateComplete?.(result);
    }
  }, [progress, isRunning, onSortingUpdateComplete]);

  // 监听错误
  useEffect(() => {
    if (error) {
      onSortingUpdateError?.(error);
    }
  }, [error, onSortingUpdateError]);

  // 格式化时间
  const formatTime = (seconds: number): string => {
    if (seconds < 60) {
      return `${seconds.toFixed(1)}秒`;
    } else if (seconds < 3600) {
      return `${(seconds / 60).toFixed(1)}分钟`;
    } else {
      return `${(seconds / 3600).toFixed(1)}小时`;
    }
  };

  // 获取阶段状态图标
  const getStageStatusIcon = (status: string): string => {
    switch (status) {
      case 'completed': return '✅';
      case 'failed': return '❌';
      case 'running': return '🔄';
      case 'pending': return '⏳';
      default: return '❓';
    }
  };

  // 获取当前阶段显示
  const getCurrentStageDisplay = (): string => {
    if (!progress) return '';
    
    const stageLabels: { [key: string]: string } = {
      stock_data_update: '数据获取与更新',
      roc_table_update: 'ROC重新计算',
      roe_table_update: 'ROE重新计算',
      magic_sort_update: '神奇排序更新'
    };
    
    const stageLabel = stageLabels[progress.active_stage] || progress.active_stage;
    return `当前阶段: ${stageLabel}`;
  };

  return (
    <div className={`sorting-batch-update-panel ${className}`}>
      <div className="panel-header">
        <h3 className="panel-title">
          <span className="panel-icon">🔁</span>
          排序数据批量更新
        </h3>
        <p className="panel-description">
          专门处理三个排序表的完整重新计算和排序更新
        </p>
      </div>

      {/* 错误显示 */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="error-message"
          >
            <span className="error-icon">❌</span>
            {error}
            <button
              className="close-error"
              onClick={clearError}
              title="关闭错误信息"
            >
              ×
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 操作按钮 */}
      <div className="panel-actions">
        <button
          className={`start-button ${isRunning ? 'running' : ''}`}
          onClick={handleStartUpdate}
          disabled={isRunning}
        >
          {isRunning ? (
            <>
              <span className="spinner">🔄</span>
              批量更新中...
            </>
          ) : (
            <>
              <span>🚀</span>
              开始批量更新
            </>
          )}
        </button>

        {isRunning && taskId && (
          <button
            className="cancel-button"
            onClick={cancelSortingUpdate}
            title="取消更新任务"
          >
            <span>⏹️</span>
            取消更新
          </button>
        )}
      </div>

      {/* 进度显示 */}
      <AnimatePresence>
        {progress && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="progress-section"
          >
            <div className="progress-header">
              <h4>更新进度</h4>
              <span className="current-stage">{getCurrentStageDisplay()}</span>
            </div>

            {/* 阶段统计 */}
            <div className="stage-progress">
              {Object.entries(progress.stage_progress).map(([stageKey, stage]) => (
                <div
                  key={stageKey}
                  className={`stage-item ${stage.status}`}
                >
                  <div className="stage-header">
                    <span className="stage-icon">{getStageStatusIcon(stage.status)}</span>
                    <span className="stage-name">
                      {stageKey === 'stock_data_update' ? '数据获取与更新' :
                       stageKey === 'roc_table_update' ? 'ROC重新计算' :
                       stageKey === 'roe_table_update' ? 'ROE重新计算' :
                       '神奇排序更新'}
                    </span>
                    <span className="stage-status">{stage.status}</span>
                  </div>
                  
                  <div className="stage-stats">
                    <span>处理: {stage.processed_stocks}个</span>
                    <span>成功: {stage.success_count}个</span>
                    <span>失败: {stage.error_count}个</span>
                    <span>耗时: {formatTime(stage.execution_time || 0)}</span>
                  </div>
                </div>
              ))}
            </div>

            {/* 详细统计开关 */}
            <button
              className="toggle-details"
              onClick={() => setShowStageDetails(!showStageDetails)}
            >
              {showStageDetails ? '收起详细统计' : '显示详细统计'}
            </button>

            {/* 详细统计 */}
            <AnimatePresence>
              {showStageDetails && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="detailed-stats"
                >
                  {Object.entries(progress.stage_progress).map(([stageKey, stage]) => (
                    <div key={stageKey} className="stage-details">
                      <h5>
                        {stageKey === 'stock_data_update' ? '数据获取与更新详细统计' :
                         stageKey === 'roc_table_update' ? 'ROC重新计算详细统计' :
                         stageKey === 'roe_table_update' ? 'ROE重新计算详细统计' :
                         '神奇排序更新详细统计'}
                      </h5>
                      <div className="detailed-info">
                        <div className="stat-item">
                          <span className="stat-label">状态:</span>
                          <span className="stat-value">{stage.status}</span>
                        </div>
                        <div className="stat-item">
                          <span className="stat-label">处理股票数:</span>
                          <span className="stat-value">{stage.processed_stocks}</span>
                        </div>
                        <div className="stat-item">
                          <span className="stat-label">成功率:</span>
                          <span className="stat-value">
                            {stage.processed_stocks > 0 ? 
                              ((stage.success_count / stage.processed_stocks) * 100).toFixed(1) + '%' : '0%'}
                          </span>
                        </div>
                        <div className="stat-item">
                          <span className="stat-label">平均处理时间:</span>
                          <span className="stat-value">
                            {stage.processed_stocks > 0 ? 
                              formatTime((stage.execution_time || 0) / stage.processed_stocks) : '0秒'}
                          </span>
                        </div>
                      </div>

                      {/* 错误列表 */}
                      {stage.recent_errors && stage.recent_errors.length > 0 && (
                        <div className="error-list">
                          <h6>最近错误:</h6>
                          <ul>
                            {stage.recent_errors.map((error: any, index: number) => (
                              <li key={index}>
                                <span className="error-time">{error.timestamp}</span>
                                <span className="error-message">{error.stock_code}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>

          </motion.div>
        )}
      </AnimatePresence>

      {/* 最后结果摘要 */}
      <AnimatePresence>
        {lastResult && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="result-summary"
          >
            <h4>更新结果摘要</h4>
            <div className="summary-stats">
              <div className="overall-summary">
                总处理: {progress?.total_stocks || (lastResult.overallStats.successCount + lastResult.overallStats.errorCount)}个股票 |
                成功: {lastResult.overallStats.successCount}个 |
                失败: {lastResult.overallStats.errorCount}个 |
                总耗时: {formatTime(lastResult.overallStats.executionTime)}
              </div>
              
              <div className="stage-summary">
                {Object.entries(lastResult.stageResults).map(([stageKey, stage]) => (
                  <div key={stageKey} className="stage-summary-item">
                    <span className="stage-result-icon">{getStageStatusIcon(stage.status)}</span>
                    <span className="stage-result-name">{stage.stageName}</span>
                    <span className="stage-result-stats">
                      {stage.successCount}成功, {stage.errorCount}失败, {formatTime(stage.executionTime)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

    </div>
  );
};

export default SortingBatchUpdatePanel;
