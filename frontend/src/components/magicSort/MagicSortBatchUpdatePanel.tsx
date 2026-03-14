/**
 * 神奇排序批量更新面板组件
 * ===========================
 * 
 * 独立的神奇排序批量更新模块，专门用于：
 * 1. 更新stockdatadetail表中所有股票的19项核心指标数据
 * 2. 计算ROC和ROE值并重新排序
 * 3. 计算神奇得分并更新排序
 * 4. 提供详细的四阶段进度跟踪和错误分析
 * 
 * 特点：
 * - 完全独立于其他批量更新模块
 * - 只获取最新数据，不需要历史数据
 * - 简化的用户界面，移除时间范围选择器和数据源选择
 * 
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useMagicSortBatchUpdate } from '../../hooks/useMagicSortBatchUpdate';
import MagicSortProgressTracker from './MagicSortProgressTracker';
import MagicSortErrorAnalyzer from './MagicSortErrorAnalyzer';
import '../../styles/magic-sort-batch-update.css';

interface MagicSortBatchUpdateProgress {
  task_id: string;
  status: string;
  total_stocks: number;
  processed_stocks: number;
  success_count: number;
  error_count: number;
  progress_percentage: number;
  active_stage?: string;
  stage_progress?: {
    [key: string]: {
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
    };
  };
  processing_stats?: {
    avg_execution_time: number;
    total_execution_time: number;
    data_quality_score: number;
    memory_usage: number;
  };
  is_four_stage_mode?: boolean;
}

interface MagicSortBatchUpdatePanelProps {
  onUpdateComplete?: (result: MagicSortBatchUpdateResult) => void;
  onUpdateError?: (error: string) => void;
  className?: string;
}

interface MagicSortBatchUpdateResult {
  taskId: string;
  totalStocks: number;
  stageResults: {
    stockDataUpdate: StageResult;
    rocCalculation: StageResult;
    roeCalculation: StageResult;
    magicSortUpdate: StageResult;
  };
  overallStats: {
    successCount: number;
    errorCount: number;
    executionTime: number;
    dataQualityScore: number;
  };
}

interface StageResult {
  stageName: string;
  status: 'completed' | 'failed';
  processedStocks: number;
  successCount: number;
  errorCount: number;
  executionTime: number;
  errors?: Array<{
    stockCode: string;
    reason: string;
    timestamp: string;
  }>;
}

const MagicSortBatchUpdatePanel: React.FC<MagicSortBatchUpdatePanelProps> = ({
  onUpdateComplete,
  onUpdateError,
  className = ''
}) => {
  const {
    taskId,
    progress,
    isRunning,
    error,
    startMagicSortBatchUpdate
  } = useMagicSortBatchUpdate();

  const [forceRefresh, setForceRefresh] = useState(false);
  const [lastResult, setLastResult] = useState<MagicSortBatchUpdateResult | null>(null);
  const [showErrorAnalyzer, setShowErrorAnalyzer] = useState(false);

  // 处理批量更新开始
  const handleStartUpdate = useCallback(async () => {
    try {
      await startMagicSortBatchUpdate(forceRefresh);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '启动批量更新失败';
      onUpdateError?.(errorMessage);
    }
  }, [forceRefresh, startMagicSortBatchUpdate, onUpdateError]);

  // 监听任务完成
  useEffect(() => {
    if (progress && progress.status === 'completed' && !isRunning) {
      const result: MagicSortBatchUpdateResult = {
        taskId: progress.task_id,
        totalStocks: progress.total_stocks,
        stageResults: {
          stockDataUpdate: {
            stageName: '股票数据更新',
            status: progress.stage_progress?.stock_data_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.stock_data_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.stock_data_update?.success_count || 0,
            errorCount: progress.stage_progress?.stock_data_update?.error_count || 0,
            executionTime: progress.stage_progress?.stock_data_update?.execution_time || 0,
            errors: progress.stage_progress?.stock_data_update?.recent_errors?.map(error => ({
              stockCode: error.stock_code,
              reason: error.message,
              timestamp: error.timestamp
            })) || []
          },
          rocCalculation: {
            stageName: 'ROC计算',
            status: progress.stage_progress?.roc_table_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.roc_table_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.roc_table_update?.success_count || 0,
            errorCount: progress.stage_progress?.roc_table_update?.error_count || 0,
            executionTime: progress.stage_progress?.roc_table_update?.execution_time || 0,
            errors: progress.stage_progress?.roc_table_update?.recent_errors?.map(error => ({
              stockCode: error.stock_code,
              reason: error.message,
              timestamp: error.timestamp
            })) || []
          },
          roeCalculation: {
            stageName: 'ROE计算',
            status: progress.stage_progress?.roe_table_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.roe_table_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.roe_table_update?.success_count || 0,
            errorCount: progress.stage_progress?.roe_table_update?.error_count || 0,
            executionTime: progress.stage_progress?.roe_table_update?.execution_time || 0,
            errors: progress.stage_progress?.roe_table_update?.recent_errors?.map(error => ({
              stockCode: error.stock_code,
              reason: error.message,
              timestamp: error.timestamp
            })) || []
          },
          magicSortUpdate: {
            stageName: '神奇排序更新',
            status: progress.stage_progress?.magic_sort_update?.status === 'completed' ? 'completed' : 'failed',
            processedStocks: progress.stage_progress?.magic_sort_update?.processed_stocks || 0,
            successCount: progress.stage_progress?.magic_sort_update?.success_count || 0,
            errorCount: progress.stage_progress?.magic_sort_update?.error_count || 0,
            executionTime: progress.stage_progress?.magic_sort_update?.execution_time || 0,
            errors: progress.stage_progress?.magic_sort_update?.recent_errors?.map(error => ({
              stockCode: error.stock_code,
              reason: error.message,
              timestamp: error.timestamp
            })) || []
          }
        },
        overallStats: {
          successCount: progress.success_count,
          errorCount: progress.error_count,
          executionTime: progress.processing_stats?.total_execution_time || 0,
          dataQualityScore: progress.processing_stats?.data_quality_score || 0
        }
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
      className={`magic-sort-batch-update-panel ${className}`}
    >
      {/* 面板标题 */}
      <div className="batch-update-header">
        <h3>🔄 神奇排序批量更新</h3>
        <p className="batch-update-description">
          更新stockdatadetail表中所有股票的19项核心指标数据，计算ROC和ROE，并重新排序
        </p>
      </div>

      {/* 功能说明 */}
      <div className="feature-description">
        <div className="feature-item">
          <span className="feature-icon">📊</span>
          <span className="feature-text">获取19项核心指标的最新数据</span>
        </div>
        <div className="feature-item">
          <span className="feature-icon">🧮</span>
          <span className="feature-text">计算ROC和ROE值并重新排序</span>
        </div>
        <div className="feature-item">
          <span className="feature-icon">🎯</span>
          <span className="feature-text">更新神奇得分排序表</span>
        </div>
      </div>

      {/* 配置选项 */}
      <div className="config-section">
        <div className="config-item">
          <label>
            <input
              type="checkbox"
              checked={forceRefresh}
              onChange={(e) => setForceRefresh(e.target.checked)}
              disabled={isRunning}
            />
            <span className="config-label">强制刷新所有数据（忽略缓存）</span>
          </label>
        </div>
      </div>

      {/* 控制按钮 */}
      <div className="batch-update-controls">
        {!isRunning ? (
          <button
            onClick={handleStartUpdate}
            className="start-btn"
            disabled={!!taskId}
          >
            🚀 开始批量更新
          </button>
        ) : (
          <button className="running-btn" disabled>
            🔄 批量更新进行中...
          </button>
        )}
      </div>

      {/* 进度显示 */}
      {isRunning && progress && (
        <MagicSortProgressTracker
          progress={progress}
          className="magic-sort-progress-tracker"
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
                <span className="stat-value success">{lastResult.overallStats.successCount}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">失败：</span>
                <span className="stat-value error">{lastResult.overallStats.errorCount}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">数据质量：</span>
                <span className="stat-value">
                  {(lastResult.overallStats.dataQualityScore * 100).toFixed(1)}%
                </span>
              </div>
              <div className="stat-item">
                <span className="stat-label">执行时间：</span>
                <span className="stat-value">
                  {(lastResult.overallStats.executionTime / 1000).toFixed(1)}s
                </span>
              </div>
            </div>
            
            {/* 错误分析按钮 */}
            {lastResult.overallStats.errorCount > 0 && (
              <div className="error-analysis-section">
                <button
                  onClick={() => setShowErrorAnalyzer(!showErrorAnalyzer)}
                  className="error-analysis-btn"
                >
                  🔍 {showErrorAnalyzer ? '隐藏' : '查看'}失败详情
                </button>
              </div>
            )}
          </div>
        </motion.div>
      )}

      {/* 错误分析器 */}
      <AnimatePresence>
        {showErrorAnalyzer && lastResult && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="error-analyzer-container"
          >
            <MagicSortErrorAnalyzer
              stageResults={lastResult.stageResults}
              totalErrors={lastResult.overallStats.errorCount}
            />
          </motion.div>
        )}
      </AnimatePresence>

      {/* 使用说明 */}
      <div className="batch-update-help">
        <details>
          <summary>📖 使用说明</summary>
          <div className="help-content">
            <h4>神奇排序批量更新功能说明：</h4>
            <ul>
              <li><strong>第一阶段：</strong>从外部数据源获取19项核心财务指标的最新数据，更新stockdatadetail表</li>
              <li><strong>第二阶段：</strong>重新计算所有股票的ROC值，更新ROC表并重新排序</li>
              <li><strong>第三阶段：</strong>重新计算所有股票的ROE值，更新ROE表并重新排序</li>
              <li><strong>第四阶段：</strong>计算每支股票的神奇得分，更新MagicSort表并重新排序</li>
            </ul>
            
            <h4>特点：</h4>
            <ul>
              <li><strong>独立模块：</strong>不受其他板块的批量更新影响</li>
              <li><strong>最新数据：</strong>只获取外部数据源中最新发布的数据</li>
              <li><strong>详细统计：</strong>每个阶段的成功/失败数量和详细原因</li>
              <li><strong>智能分析：</strong>自动分析失败原因并提供改进建议</li>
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

export default MagicSortBatchUpdatePanel;
