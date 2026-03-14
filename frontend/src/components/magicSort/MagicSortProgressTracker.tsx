/**
 * 神奇排序进度跟踪组件
 * ===================
 * 
 * 专门用于神奇排序批量更新的四阶段进度跟踪：
 * 1. 股票数据更新进度
 * 2. ROC计算进度
 * 3. ROE计算进度
 * 4. 神奇排序更新进度
 * 
 * 特点：
 * - 实时显示每个阶段的详细进度
 * - 显示当前处理的股票
 * - 统计成功/失败数量
 * - 显示预计剩余时间
 * 
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import React from 'react';
import { motion } from 'framer-motion';
import MagicSortStageCards from './MagicSortStageCards';
import '../../styles/magic-sort-progress-tracker.css';

interface MagicSortProgressTrackerProps {
  progress: MagicSortBatchUpdateProgress;
  className?: string;
}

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

const MagicSortProgressTracker: React.FC<MagicSortProgressTrackerProps> = ({
  progress,
  className = ''
}) => {
  // 获取阶段状态颜色
  const getStageStatusColor = (status: string): string => {
    const colors: { [key: string]: string } = {
      'pending': '#6c757d',    // 灰色
      'active': '#007bff',     // 蓝色
      'completed': '#28a745',  // 绿色
      'error': '#dc3545'       // 红色
    };
    return colors[status] || '#6c757d';
  };

  // 获取阶段状态背景色
  const getStageStatusBgColor = (status: string): string => {
    const colors: { [key: string]: string } = {
      'pending': '#f8f9fa',    // 浅灰色
      'active': '#e3f2fd',     // 浅蓝色
      'completed': '#e8f5e8',  // 浅绿色
      'error': '#ffebee'       // 浅红色
    };
    return colors[status] || '#f8f9fa';
  };

  // 格式化执行时间
  const formatExecutionTime = (ms: number): string => {
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${(ms / 60000).toFixed(1)}m`;
  };

  // 格式化成功率
  const formatSuccessRate = (success: number, total: number): string => {
    if (total === 0) return '0%';
    return `${((success / total) * 100).toFixed(1)}%`;
  };

  // 计算总体进度
  const overallProgress = progress.progress_percentage || 0;

  // 获取当前活跃阶段
  const activeStage = progress.active_stage || '';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className={`magic-sort-progress-tracker ${className}`}
    >
      {/* 总体进度标题 */}
      <div className="progress-header">
        <h4>🔄 神奇排序批量更新进度</h4>
        <div className="overall-progress">
          <span className="progress-label">总体进度：</span>
          <span className="progress-percentage">{overallProgress.toFixed(1)}%</span>
        </div>
      </div>

      {/* 总体进度条 */}
      <div className="overall-progress-bar-container">
        <div className="overall-progress-bar">
          <motion.div
            className="overall-progress-fill"
            initial={{ width: 0 }}
            animate={{ width: `${overallProgress}%` }}
            transition={{ duration: 0.5, ease: "easeOut" }}
          />
        </div>
        <div className="overall-progress-text">
          {progress.processed_stocks} / {progress.total_stocks} 个股票
        </div>
      </div>

      {/* 四阶段进度卡片 */}
      {progress.stage_progress && (
        <MagicSortStageCards
          stageProgress={progress.stage_progress}
          activeStage={activeStage}
          className="stage-cards-container"
        />
      )}

      {/* 当前活跃阶段信息 */}
      {activeStage && progress.stage_progress && progress.stage_progress[activeStage] && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="active-stage-info"
          style={{
            borderLeftColor: getStageStatusColor(progress.stage_progress[activeStage].status),
            backgroundColor: getStageStatusBgColor(progress.stage_progress[activeStage].status)
          }}
        >
          <div className="active-stage-header">
            <span className="active-stage-icon">
              {progress.stage_progress[activeStage].icon}
            </span>
            <span className="active-stage-name">
              当前阶段：{progress.stage_progress[activeStage].name}
            </span>
            <span className="active-stage-status">
              {progress.stage_progress[activeStage].status === 'active' ? '进行中' : 
               progress.stage_progress[activeStage].status === 'completed' ? '已完成' :
               progress.stage_progress[activeStage].status === 'error' ? '出错' : '等待中'}
            </span>
          </div>
          
          <div className="active-stage-details">
            <div className="stage-progress-info">
              <span>进度：{progress.stage_progress[activeStage].progress_percentage.toFixed(1)}%</span>
              <span>成功：{progress.stage_progress[activeStage].success_count}</span>
              <span>失败：{progress.stage_progress[activeStage].error_count}</span>
              {progress.stage_progress[activeStage].current_stock && (
                <span>当前股票：{progress.stage_progress[activeStage].current_stock}</span>
              )}
            </div>
            
            {progress.stage_progress[activeStage].estimated_time_remaining && (
              <div className="estimated-time">
                预计剩余时间：{formatExecutionTime(progress.stage_progress[activeStage].estimated_time_remaining!)}
              </div>
            )}
          </div>
        </motion.div>
      )}

      {/* 处理统计信息 */}
      {progress.processing_stats && (
        <div className="processing-stats">
          <div className="stats-grid">
            <div className="stat-item">
              <span className="stat-label">平均执行时间：</span>
              <span className="stat-value">
                {formatExecutionTime(progress.processing_stats.avg_execution_time)}
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">总执行时间：</span>
              <span className="stat-value">
                {formatExecutionTime(progress.processing_stats.total_execution_time)}
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">数据质量评分：</span>
              <span className="stat-value">
                {(progress.processing_stats.data_quality_score * 100).toFixed(1)}%
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">内存使用：</span>
              <span className="stat-value">
                {(progress.processing_stats.memory_usage / 1024 / 1024).toFixed(1)}MB
              </span>
            </div>
          </div>
        </div>
      )}

      {/* 总体统计 */}
      <div className="overall-stats">
        <div className="stats-summary">
          <div className="summary-item success">
            <span className="summary-icon">✅</span>
            <span className="summary-label">成功：</span>
            <span className="summary-value">{progress.success_count}</span>
            <span className="summary-percentage">
              ({formatSuccessRate(progress.success_count, progress.total_stocks)})
            </span>
          </div>
          <div className="summary-item error">
            <span className="summary-icon">❌</span>
            <span className="summary-label">失败：</span>
            <span className="summary-value">{progress.error_count}</span>
            <span className="summary-percentage">
              ({formatSuccessRate(progress.error_count, progress.total_stocks)})
            </span>
          </div>
        </div>
      </div>
    </motion.div>
  );
};

export default MagicSortProgressTracker;
