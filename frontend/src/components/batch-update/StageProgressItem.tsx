/**
 * 单个阶段进度项组件
 * ==================
 * 
 * 显示单个阶段的详细进度信息
 * 
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import React from 'react';
import { motion } from 'framer-motion';

interface StageProgressItemProps {
  stage: {
    key: string;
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
    data_records_count: number;
    current_stock?: string;
    estimated_time_remaining?: number;
    statusColor: string;
    statusBgColor: string;
  };
  isActive: boolean;
}

const StageProgressItem: React.FC<StageProgressItemProps> = ({ stage, isActive }) => {
  // 获取状态文本
  const getStatusText = (status: string): string => {
    const statusTexts: { [key: string]: string } = {
      'pending': '等待开始',
      'active': '进行中',
      'completed': '已完成',
      'error': '处理失败'
    };
    return statusTexts[status] || '未知状态';
  };

  // 获取状态图标
  const getStatusIcon = (status: string): string => {
    const statusIcons: { [key: string]: string } = {
      'pending': '⏳',
      'active': '🔄',
      'completed': '✅',
      'error': '❌'
    };
    return statusIcons[status] || '❓';
  };

  // 计算成功率
  const calculateSuccessRate = (): number => {
    const total = stage.success_count + stage.error_count;
    return total > 0 ? (stage.success_count / total) * 100 : 0;
  };

  const successRate = calculateSuccessRate();

  return (
    <div className="stage-progress-item">
      {/* 阶段头部信息 */}
      <div className="stage-header">
        <div className="stage-title">
          <span className="stage-icon">{stage.icon}</span>
          <span className="stage-name">{stage.name}</span>
        </div>
        <div className="stage-status">
          <span className={`status-badge ${stage.status}`}>
            {getStatusIcon(stage.status)} {getStatusText(stage.status)}
          </span>
        </div>
      </div>

      {/* 进度条 */}
      <div className="stage-progress-bar">
        <div className="progress-bar-container">
          <motion.div
            className={`progress-fill ${stage.status}`}
            initial={{ width: 0 }}
            animate={{ width: `${stage.progress_percentage}%` }}
            transition={{ duration: 0.8, ease: "easeOut" }}
            style={{
              backgroundColor: stage.statusColor,
              boxShadow: isActive ? `0 0 10px ${stage.statusColor}` : 'none'
            }}
          />
          <div className="progress-text">
            {Number(stage.progress_percentage).toFixed(1)}%
          </div>
        </div>
      </div>

      {/* 详细统计信息 */}
      <div className="stage-stats">
        <div className="stat-item">
          <span className="stat-label">处理进度:</span>
          <span className="stat-value">
            {stage.processed_stocks} / {stage.total_stocks}
          </span>
        </div>
        <div className="stat-item">
          <span className="stat-label">成功率:</span>
          <span className="stat-value">
            {successRate.toFixed(1)}%
          </span>
        </div>
        <div className="stat-item">
          <span className="stat-label">成功:</span>
          <span className="stat-value success">
            {stage.success_count}
          </span>
        </div>
        <div className="stat-item">
          <span className="stat-label">失败:</span>
          <span className="stat-value">
            {stage.error_count}
          </span>
        </div>
        <div className="stat-item">
          <span className="stat-label">数据条数:</span>
          <span className="stat-value success">
            {stage.data_records_count}
          </span>
        </div>

        {/* 当前处理股票信息（仅在active状态时显示） */}
        {stage.status === 'active' && stage.current_stock && (
          <div className="current-stock-info">
            <span className="current-label">当前处理:</span>
            <span className="current-stock">{stage.current_stock}</span>
          </div>
        )}

        {/* 预计剩余时间（仅在active状态时显示） */}
        {stage.status === 'active' && stage.estimated_time_remaining && stage.estimated_time_remaining > 0 && (
          <div className="estimated-time">
            <span className="time-label">预计剩余:</span>
            <span className="time-value">
              {formatTimeRemaining(stage.estimated_time_remaining)}
            </span>
          </div>
        )}
      </div>

      {/* 阶段描述 */}
      <div className="stage-description">
        <p>{stage.description}</p>
      </div>
    </div>
  );
};

// 格式化剩余时间显示
const formatTimeRemaining = (seconds: number): string => {
  if (seconds <= 0) return "即将完成";
  
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = seconds % 60;
  
  if (hours > 0) {
    return `${hours}小时${minutes}分钟`;
  } else if (minutes > 0) {
    return `${minutes}分钟${secs}秒`;
  } else {
    return `${secs}秒`;
  }
};

export default StageProgressItem;
