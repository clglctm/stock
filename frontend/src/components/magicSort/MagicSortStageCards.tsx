/**
 * 神奇排序阶段进度卡片组件
 * =======================
 * 
 * 显示四个阶段的详细进度信息：
 * 1. 股票数据更新卡片
 * 2. ROC计算卡片
 * 3. ROE计算卡片
 * 4. 神奇排序更新卡片
 * 
 * 特点：
 * - 每个阶段独立的进度卡片
 * - 实时更新进度和状态
 * - 显示详细的统计信息
 * - 支持错误信息展示
 * 
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import React from 'react';
import { motion } from 'framer-motion';
import '../../styles/magic-sort-stage-cards.css';

interface MagicSortStageCardsProps {
  stageProgress: {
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
      recent_errors?: Array<{
        stock_code: string;
        message: string;
        timestamp: string;
      }>;
    };
  };
  activeStage?: string;
  className?: string;
}

const MagicSortStageCards: React.FC<MagicSortStageCardsProps> = ({
  stageProgress,
  activeStage,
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

  // 获取阶段显示名称
  const getStageDisplayName = (stageKey: string): string => {
    const stageNames: { [key: string]: string } = {
      'stock_data_update': '股票数据更新',
      'roc_table_update': 'ROC计算',
      'roe_table_update': 'ROE计算',
      'magic_sort_update': '神奇排序更新'
    };
    return stageNames[stageKey] || stageKey;
  };

  // 获取阶段描述
  const getStageDescription = (stageKey: string): string => {
    const descriptions: { [key: string]: string } = {
      'stock_data_update': '从外部数据源获取19项核心财务指标的最新数据',
      'roc_table_update': '计算有形资本回报率并更新ROC排序表',
      'roe_table_update': '计算企业收益率并更新ROE排序表',
      'magic_sort_update': '计算神奇得分并更新综合排序表'
    };
    return descriptions[stageKey] || '';
  };

  // 获取阶段图标
  const getStageIcon = (stageKey: string): string => {
    const icons: { [key: string]: string } = {
      'stock_data_update': '📊',
      'roc_table_update': '📈',
      'roe_table_update': '📉',
      'magic_sort_update': '🎯'
    };
    return icons[stageKey] || '🔄';
  };

  // 排序阶段
  const sortedStages = Object.entries(stageProgress).sort((a, b) => a[1].order - b[1].order);

  return (
    <div className={`magic-sort-stage-cards ${className}`}>
      <div className="stage-cards-header">
        <h5>四阶段处理进度</h5>
      </div>
      
      <div className="stage-cards-grid">
        {sortedStages.map(([stageKey, stage], index) => (
          <motion.div
            key={stageKey}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: index * 0.1 }}
            className={`stage-card ${stage.status} ${activeStage === stageKey ? 'active' : ''}`}
            style={{
              borderLeftColor: getStageStatusColor(stage.status),
              backgroundColor: getStageStatusBgColor(stage.status)
            }}
          >
            {/* 卡片头部 */}
            <div className="stage-card-header">
              <div className="stage-info">
                <span className="stage-icon">{stage.icon || getStageIcon(stageKey)}</span>
                <div className="stage-title">
                  <h6>{stage.name || getStageDisplayName(stageKey)}</h6>
                  <p>{stage.description || getStageDescription(stageKey)}</p>
                </div>
              </div>
              <div className="stage-status">
                <span className={`status-badge ${stage.status}`}>
                  {stage.status === 'pending' ? '等待' :
                   stage.status === 'active' ? '进行中' :
                   stage.status === 'completed' ? '已完成' : '出错'}
                </span>
              </div>
            </div>

            {/* 进度条 */}
            <div className="stage-progress-bar-container">
              <div className="stage-progress-bar">
                <motion.div
                  className="stage-progress-fill"
                  initial={{ width: 0 }}
                  animate={{ width: `${stage.progress_percentage}%` }}
                  transition={{ duration: 0.5, ease: "easeOut" }}
                  style={{ backgroundColor: getStageStatusColor(stage.status) }}
                />
              </div>
              <div className="stage-progress-text">
                {stage.progress_percentage.toFixed(1)}%
              </div>
            </div>

            {/* 统计信息 */}
            <div className="stage-stats">
              <div className="stat-row">
                <span className="stat-label">处理进度：</span>
                <span className="stat-value">
                  {stage.processed_stocks} / {stage.total_stocks}
                </span>
              </div>
              <div className="stat-row">
                <span className="stat-label">成功：</span>
                <span className="stat-value success">
                  {stage.success_count}
                  <span className="success-rate">
                    ({formatSuccessRate(stage.success_count, stage.total_stocks)})
                  </span>
                </span>
              </div>
              <div className="stat-row">
                <span className="stat-label">失败：</span>
                <span className="stat-value error">
                  {stage.error_count}
                  <span className="error-rate">
                    ({formatSuccessRate(stage.error_count, stage.total_stocks)})
                  </span>
                </span>
              </div>
            </div>

            {/* 当前处理股票 */}
            {stage.current_stock && stage.status === 'active' && (
              <div className="current-stock">
                <span className="current-stock-label">当前处理：</span>
                <span className="current-stock-value">{stage.current_stock}</span>
              </div>
            )}

            {/* 预计剩余时间 */}
            {stage.estimated_time_remaining && stage.status === 'active' && (
              <div className="estimated-time">
                <span className="time-label">预计剩余：</span>
                <span className="time-value">
                  {formatExecutionTime(stage.estimated_time_remaining)}
                </span>
              </div>
            )}

            {/* 错误信息 */}
            {stage.status === 'error' && stage.error_message && (
              <div className="stage-error">
                <span className="error-icon">⚠️</span>
                <span className="error-text">{stage.error_message}</span>
              </div>
            )}

            {/* 最近错误列表 */}
            {stage.recent_errors && stage.recent_errors.length > 0 && (
              <div className="recent-errors">
                <div className="recent-errors-header">
                  <span className="errors-label">最近错误：</span>
                  <span className="errors-count">({stage.recent_errors.length})</span>
                </div>
                <div className="errors-list">
                  {stage.recent_errors.slice(0, 3).map((error, errorIndex) => (
                    <div key={errorIndex} className="error-item">
                      <span className="error-stock">{error.stock_code}</span>
                      <span className="error-message">{error.message}</span>
                      <span className="error-time">
                        {new Date(error.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                  ))}
                  {stage.recent_errors.length > 3 && (
                    <div className="more-errors">
                      ...还有 {stage.recent_errors.length - 3} 个错误
                    </div>
                  )}
                </div>
              </div>
            )}
          </motion.div>
        ))}
      </div>

      {/* 连接线 */}
      <div className="stage-connectors">
        {sortedStages.slice(0, -1).map(([stageKey, stage], index) => (
          <div
            key={`connector-${index}`}
            className={`connector ${stage.status === 'completed' ? 'completed' : ''}`}
            style={{
              backgroundColor: stage.status === 'completed' ? getStageStatusColor('completed') : '#e0e0e0'
            }}
          />
        ))}
      </div>
    </div>
  );
};

export default MagicSortStageCards;
