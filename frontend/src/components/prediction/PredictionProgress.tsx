/**
 * 批量预测进度显示组件
 * =======================
 * 
 * 显示批量预测的进度条和统计信息
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-09
 */

import React from 'react';
import { formatDuration } from '../../utils/helpers';
import './PredictionProgress.css';

interface PredictionProgressProps {
  current: number;
  total: number;
  isActive: boolean;
  currentStock?: string;
  estimatedTimeRemaining?: number;
}

const PredictionProgress: React.FC<PredictionProgressProps> = ({
  current,
  total,
  isActive,
  currentStock,
  estimatedTimeRemaining
}) => {
  const percentage = total > 0 ? Math.round((current / total) * 100) : 0;

  if (!isActive && current === 0) {
    return null;
  }

  return (
    <div className="prediction-progress-container">
      <div className="progress-header">
        <span className="progress-title">
          {isActive ? '正在批量预测...' : '预测完成'}
        </span>
        <span className="progress-stats">
          {current} / {total}
        </span>
      </div>

      <div className="progress-bar-container">
        <div 
          className="progress-bar-fill" 
          style={{ width: `${percentage}%` }}
        >
          <span className="progress-percentage">{percentage}%</span>
        </div>
      </div>

      <div className="progress-details">
        {currentStock && isActive && (
          <div className="progress-current-stock">
            当前: {currentStock}
          </div>
        )}
        {estimatedTimeRemaining !== undefined && estimatedTimeRemaining > 0 && isActive && (
          <div className="progress-time-remaining">
            预计剩余: {formatDuration(estimatedTimeRemaining)}
          </div>
        )}
        {!isActive && current === total && (
          <div className="progress-complete-message">
            ✓ 所有股票预测完成
          </div>
        )}
      </div>
    </div>
  );
};

export default PredictionProgress;

