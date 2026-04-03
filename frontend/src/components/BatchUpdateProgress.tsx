/**
 * 批量更新进度显示组件
 * ====================
 *
 * 显示批量更新任务的详细进度信息，支持：
 * 1. 四阶段进度条（新模式）
 * 2. 传统进度条（向后兼容）
 * 3. 总体进度条
 * 4. 当前处理阶段
 * 5. 当前处理的股票
 * 6. 预计剩余时间
 * 7. 成功/失败统计
 * 8. 阶段统计信息
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import React from 'react';
import { motion } from 'framer-motion';
import FourStageProgressBar from './batch-update/FourStageProgressBar';
import '../styles/batch-update-progress.css';

interface BatchUpdateProgressProps {
  progress: BatchUpdateProgressData;
  className?: string;
}

interface BatchUpdateProgressData {
  task_id: string;
  status: string;
  total_stocks: number;
  processed_stocks: number;
  progress_percentage: number;
  current_stage: string;
  current_stock: string;
  estimated_time_remaining: number;
  formatted_time_remaining: string;
  success_rate: number;
  success_count: number;
  error_count: number;
  data_records_count?: number;
  processing_stats: {
    total_logs: number;
    success_logs: number;
    error_logs: number;
    avg_execution_time: number;
  };
  stage_stats: {
    [key: string]: {
      total_count: number;
      success_count: number;
      error_count: number;
      success_rate: number;
      avg_time: number;
    };
  };
  recent_errors: Array<{
    stock_code: string;
    stage: string;
    message: string;
    execution_time_ms: number;
    created_at: string;
  }>;
  last_update_time: string;
  // 新增：四步骤进度信息
  stage_progress: {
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
      data_records_count?: number;
      current_stock?: string;
      estimated_time_remaining?: number;
      recent_errors?: Array<{
        stock_code: string;
        message: string;
        timestamp: string;
      }>;
      execution_time?: number;
      error_message?: string;
    };
  };
  active_stage?: string;
  // 新增：四阶段模式标识
  is_four_stage_mode?: boolean;
}

const BatchUpdateProgress: React.FC<BatchUpdateProgressProps> = ({
  progress,
  className = '',
}) => {
  // 判断是否使用四阶段进度显示
  const isFourStageMode =
    progress.is_four_stage_mode ||
    (progress.stage_progress &&
      Object.keys(progress.stage_progress).length > 0);
  // 获取阶段状态颜色
  const getStageStatusColor = (status: string): string => {
    const colors: { [key: string]: string } = {
      pending: '#6c757d', // 灰色
      active: '#007bff', // 蓝色
      completed: '#28a745', // 绿色
      error: '#dc3545', // 红色
    };
    return colors[status] || '#6c757d';
  };

  // 获取阶段显示名称
  const getStageDisplayName = (stage: string): string => {
    const stageNames: { [key: string]: string } = {
      pending: '等待开始',
      stock_data_update: '股票数据更新',
      roc_table_update: 'ROC表更新',
      roe_table_update: 'ROE表更新',
      magic_sort_update: '神奇排序表更新',
      completed: '已完成',
      cancelled: '已取消',
      failed: '失败',
      // 兼容旧阶段名称
      fetching: '股票数据更新',
      calculating: 'ROC表更新',
      updating: '神奇排序表更新',
    };
    return stageNames[stage] || stage;
  };

  // 获取阶段图标
  const getStageIcon = (stage: string): string => {
    const stageIcons: { [key: string]: string } = {
      pending: '⏳',
      stock_data_update: '📊',
      roc_table_update: '📈',
      roe_table_update: '📉',
      magic_sort_update: '🎯',
      completed: '✅',
      cancelled: '❌',
      failed: '⚠️',
      // 兼容旧阶段名称
      fetching: '📊',
      calculating: '📈',
      updating: '🎯',
    };
    return stageIcons[stage] || '🔄';
  };

  // 格式化执行时间
  const formatExecutionTime = (ms: number): string => {
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${(ms / 60000).toFixed(1)}m`;
  };

  // 格式化成功率
  const formatSuccessRate = (rate: number): string => {
    return `${rate.toFixed(1)}%`;
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className={`batch-update-progress ${className}`}
    >
      {/* 四阶段进度条 */}
      {isFourStageMode && (
        <FourStageProgressBar
          stageProgress={progress.stage_progress || {}}
          activeStage={progress.active_stage}
          className='four-stage-progress-container'
        />
      )}
      {/* 总体进度 - 在四阶段模式下简化显示 */}
      {!isFourStageMode && (
        <div className='progress-overview'>
          <div className='progress-header'>
            <h4>📊 批量更新进度</h4>
            <div className='progress-percentage'>
              {progress.progress_percentage.toFixed(1)}%
            </div>
          </div>

          <div className='progress-bar-container'>
            <div className='progress-bar'>
              <motion.div
                className='progress-fill'
                initial={{ width: 0 }}
                animate={{ width: `${progress.progress_percentage}%` }}
                transition={{ duration: 0.5, ease: 'easeOut' }}
              />
            </div>
            <div className='progress-text'>
              {progress.processed_stocks} / {progress.total_stocks} 个股票
            </div>
          </div>
        </div>
      )}

      {/* 四步骤仪表盘 - 仅在传统模式下显示 */}
      {!isFourStageMode && (
        <div className='stage-dashboard'>
          <h5>🔄 更新步骤</h5>
          <div className='stage-gauges'>
            {Object.entries(progress.stage_progress || {})
              .sort(([, a], [, b]) => a.order - b.order)
              .map(([stageKey, stageInfo]) => (
                <div
                  key={stageKey}
                  className={`stage-gauge ${stageInfo.status}`}
                >
                  <div className='gauge-container'>
                    <div className='gauge-circle'>
                      <svg className='gauge-svg' viewBox='0 0 120 120'>
                        {/* 背景圆环 */}
                        <circle
                          cx='60'
                          cy='60'
                          r='50'
                          fill='none'
                          stroke='#e9ecef'
                          strokeWidth='8'
                        />
                        {/* 进度圆环 */}
                        <circle
                          cx='60'
                          cy='60'
                          r='50'
                          fill='none'
                          stroke={getStageStatusColor(stageInfo.status)}
                          strokeWidth='8'
                          strokeLinecap='round'
                          strokeDasharray={`${2 * Math.PI * 50}`}
                          strokeDashoffset={`${2 * Math.PI * 50 * (1 - stageInfo.progress_percentage / 100)}`}
                          className='gauge-progress'
                        />
                      </svg>
                      <div className='gauge-content'>
                        <div className='gauge-icon'>{stageInfo.icon}</div>
                        <div className='gauge-percentage'>
                          {stageInfo.progress_percentage.toFixed(0)}%
                        </div>
                      </div>
                    </div>
                    <div className='gauge-info'>
                      <div className='gauge-title'>{stageInfo.name}</div>
                      <div className='gauge-description'>
                        {stageInfo.description}
                      </div>
                      <div className='gauge-stats'>
                        {stageInfo.processed_stocks} / {stageInfo.total_stocks}{' '}
                        个股票
                      </div>
                    </div>
                  </div>
                </div>
              ))}
          </div>
        </div>
      )}

      {/* 当前状态 - 在四阶段模式下简化显示 */}
      {!isFourStageMode && (
        <div className='current-status'>
          <div className='status-item'>
            <span className='status-label'>当前阶段：</span>
            <span className='status-value'>
              {progress.active_stage &&
              progress.stage_progress?.[progress.active_stage] ? (
                <>
                  {progress.stage_progress[progress.active_stage].icon}{' '}
                  {progress.stage_progress[progress.active_stage].name}
                </>
              ) : (
                '已完成'
              )}
            </span>
          </div>

          {progress.current_stock && (
            <div className='status-item'>
              <span className='status-label'>当前股票：</span>
              <span className='status-value'>{progress.current_stock}</span>
            </div>
          )}

          <div className='status-item'>
            <span className='status-label'>预计剩余：</span>
            <span className='status-value'>
              {progress.formatted_time_remaining}
            </span>
          </div>
        </div>
      )}

      {/* 最近错误 - 在四阶段模式下简化显示 */}
      {!isFourStageMode && progress.recent_errors.length > 0 && (
        <div className='recent-errors'>
          <h5>⚠️ 最近错误</h5>
          <div className='error-list'>
            {progress.recent_errors.slice(0, 3).map((error, index) => (
              <div key={index} className='error-item'>
                <div className='error-header'>
                  <span className='error-stock'>{error.stock_code}</span>
                  <span className='error-stage'>
                    {getStageDisplayName(error.stage)}
                  </span>
                  <span className='error-time'>
                    {formatExecutionTime(error.execution_time_ms)}
                  </span>
                </div>
                <div className='error-message'>{error.message}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 最后更新时间 - 在四阶段模式下简化显示 */}
      {!isFourStageMode && (
        <div className='last-update'>
          最后更新: {new Date(progress.last_update_time).toLocaleString()}
        </div>
      )}
    </motion.div>
  );
};

export default BatchUpdateProgress;
