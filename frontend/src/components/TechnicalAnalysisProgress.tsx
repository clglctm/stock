/**
 * 技术分析进度显示组件
 * ====================
 * 
 * 功能特性：
 * - 步骤列表可视化显示
 * - 实时进度条更新
 * - 预估时间显示
 * - 当前步骤高亮
 * - 完成状态动画
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ProgressStep, ProgressUpdate } from '../services/technicalAnalysisProgressManager';
import './TechnicalAnalysisProgress.css';

interface TechnicalAnalysisProgressProps {
  steps: ProgressStep[];
  currentStep: number;
  totalProgress: number;
  estimatedRemainingTime: number;
  onStepClick?: (stepId: string) => void;
  showTimeEstimate?: boolean;
  compactMode?: boolean;
  className?: string;
}

const TechnicalAnalysisProgress: React.FC<TechnicalAnalysisProgressProps> = ({
  steps,
  currentStep,
  totalProgress,
  estimatedRemainingTime,
  onStepClick,
  showTimeEstimate = true,
  compactMode = false,
  className = ''
}) => {
  const [isExpanded, setIsExpanded] = useState(!compactMode);

  // 格式化时间显示
  const formatTime = (seconds: number): string => {
    if (seconds < 60) {
      return `${seconds}秒`;
    } else if (seconds < 3600) {
      const minutes = Math.floor(seconds / 60);
      const remainingSeconds = seconds % 60;
      return `${minutes}分${remainingSeconds}秒`;
    } else {
      const hours = Math.floor(seconds / 3600);
      const minutes = Math.floor((seconds % 3600) / 60);
      return `${hours}小时${minutes}分钟`;
    }
  };

  // 获取步骤状态图标
  const getStepIcon = (step: ProgressStep): string => {
    switch (step.status) {
      case 'completed':
        return '✅';
      case 'running':
        return '🔄';
      case 'failed':
        return '❌';
      default:
        return '⏳';
    }
  };

  // 获取步骤状态颜色
  const getStepStatusColor = (step: ProgressStep): string => {
    switch (step.status) {
      case 'completed':
        return '#4CAF50';
      case 'running':
        return '#2196F3';
      case 'failed':
        return '#F44336';
      default:
        return '#9E9E9E';
    }
  };

  return (
    <div className={`technical-analysis-progress ${compactMode ? 'compact' : ''} ${className}`}>
      {/* 总体进度条 */}
      <div className="progress-header">
        <div className="progress-title">
          <span className="progress-icon">📊</span>
          <span className="progress-text">技术分析报告生成进度</span>
        </div>
        <div className="progress-stats">
          <span className="progress-percentage">{totalProgress}%</span>
          {showTimeEstimate && estimatedRemainingTime > 0 && (
            <span className="time-estimate">
              预计剩余: {formatTime(estimatedRemainingTime)}
            </span>
          )}
        </div>
      </div>

      {/* 总体进度条 */}
      <div className="overall-progress-bar">
        <motion.div
          className="progress-fill"
          initial={{ width: 0 }}
          animate={{ width: `${totalProgress}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        />
      </div>

      {/* 步骤列表 */}
      <div className="steps-container">
        {!compactMode && (
          <button
            className="expand-toggle"
            onClick={() => setIsExpanded(!isExpanded)}
          >
            <span className="toggle-icon">
              {isExpanded ? '▼' : '▶'}
            </span>
            <span className="toggle-text">
              {isExpanded ? '收起详情' : '查看详情'}
            </span>
          </button>
        )}

        <AnimatePresence>
          {(isExpanded || compactMode) && (
            <motion.div
              className="steps-list"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              {steps.map((step, index) => (
                <motion.div
                  key={step.id}
                  className={`step-item ${step.status} ${index === currentStep ? 'current' : ''}`}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.1 }}
                  onClick={() => onStepClick?.(step.id)}
                >
                  {/* 步骤连接线 */}
                  {index < steps.length - 1 && (
                    <div className="step-connector" />
                  )}

                  {/* 步骤图标 */}
                  <div className="step-icon">
                    <motion.span
                      className="icon"
                      animate={step.status === 'running' ? { rotate: 360 } : { rotate: 0 }}
                      transition={{ duration: 1, repeat: step.status === 'running' ? Infinity : 0 }}
                    >
                      {getStepIcon(step)}
                    </motion.span>
                  </div>

                  {/* 步骤内容 */}
                  <div className="step-content">
                    <div className="step-header">
                      <span className="step-name">{step.name}</span>
                      <span className="step-status" style={{ color: getStepStatusColor(step) }}>
                        {step.status === 'running' ? '进行中' :
                         step.status === 'completed' ? '已完成' :
                         step.status === 'failed' ? '失败' : '等待中'}
                      </span>
                    </div>
                    
                    <div className="step-description">
                      {step.description}
                    </div>

                    {/* 步骤进度条 */}
                    {step.status === 'running' && (
                      <div className="step-progress-bar">
                        <motion.div
                          className="step-progress-fill"
                          initial={{ width: 0 }}
                          animate={{ width: `${step.progress}%` }}
                          transition={{ duration: 0.3 }}
                        />
                      </div>
                    )}

                    {/* 步骤时间信息 */}
                    <div className="step-time-info">
                      {step.status === 'completed' && step.actualTime && (
                        <span className="actual-time">
                          耗时: {formatTime(Math.round(step.actualTime / 1000))}
                        </span>
                      )}
                      {step.status === 'pending' && (
                        <span className="estimated-time">
                          预计: {formatTime(step.estimatedTime)}
                        </span>
                      )}
                    </div>
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* 完成状态 */}
      {totalProgress === 100 && (
        <motion.div
          className="completion-message"
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.5 }}
        >
          <span className="completion-icon">🎉</span>
          <span className="completion-text">技术分析报告生成完成！</span>
        </motion.div>
      )}
    </div>
  );
};

export default TechnicalAnalysisProgress;
