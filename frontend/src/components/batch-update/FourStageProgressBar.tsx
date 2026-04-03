/**
 * 四阶段进度条组件
 * =================
 *
 * 显示四阶段批量更新的进度：
 * 1. 股票数据更新进度条
 * 2. ROC表更新进度条
 * 3. ROE表更新进度条
 * 4. 神奇排序表更新进度条
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-25
 */

import React from 'react';
import { motion } from 'framer-motion';
import StageProgressItem from './StageProgressItem';
import '../../styles/four-stage-progress.css';

interface FourStageProgressBarProps {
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
      data_records_count?: number;
      current_stock?: string;
      estimated_time_remaining?: number;
      error_message?: string;
      recent_errors?: Array<{
        stock_code: string;
        message: string;
        timestamp: string;
      }>;
      execution_time?: number;
    };
  };
  activeStage?: string;
  className?: string;
}

const FourStageProgressBar: React.FC<FourStageProgressBarProps> = ({
  stageProgress,
  activeStage,
  className = '',
}) => {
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

  // 获取阶段状态背景色
  const getStageStatusBgColor = (status: string): string => {
    const colors: { [key: string]: string } = {
      pending: 'rgba(108, 117, 125, 0.1)',
      active: 'rgba(0, 123, 255, 0.1)',
      completed: 'rgba(40, 167, 69, 0.1)',
      error: 'rgba(220, 53, 69, 0.1)',
    };
    return colors[status] || 'rgba(108, 117, 125, 0.1)';
  };

  // 计算总体进度
  const calculateOverallProgress = (): number => {
    if (!stageProgress || Object.keys(stageProgress).length === 0) {
      return 0;
    }

    const stages = Object.values(stageProgress);
    const totalProgress = stages.reduce(
      (sum, stage) => sum + Number(stage.progress_percentage),
      0
    );
    return totalProgress / stages.length;
  };

  // 获取阶段列表（按顺序排列）
  const getStagesInOrder = () => {
    if (!stageProgress) return [];

    return Object.entries(stageProgress)
      .sort(([, a], [, b]) => a.order - b.order)
      .map(([stageKey, stageInfo]) => ({
        key: stageKey,
        name: stageInfo.name,
        description: stageInfo.description,
        icon: stageInfo.icon,
        order: stageInfo.order,
        progress_percentage: stageInfo.progress_percentage,
        status: stageInfo.status,
        processed_stocks: stageInfo.processed_stocks,
        total_stocks: stageInfo.total_stocks,
        success_count: stageInfo.success_count,
        error_count: stageInfo.error_count,
        data_records_count: stageInfo.data_records_count,
        current_stock: stageInfo.current_stock,
        estimated_time_remaining: stageInfo.estimated_time_remaining,
        error_message: stageInfo.error_message,
        recent_errors: stageInfo.recent_errors,
        execution_time: stageInfo.execution_time,
        statusColor: getStageStatusColor(stageInfo.status),
        statusBgColor: getStageStatusBgColor(stageInfo.status),
      }));
  };

  const stages = getStagesInOrder();
  const overallProgress = calculateOverallProgress();

  if (stages.length === 0) {
    return (
      <div className={`four-stage-progress ${className}`}>
        <div className='progress-placeholder'>
          <p>暂无进度信息</p>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className={`four-stage-progress ${className}`}
    >
      {/* 总体进度标题 */}
      <div className='progress-header'>
        <h4>🔄 四阶段批量更新进度</h4>
        <div className='overall-progress'>
          <span className='progress-label'>总体进度：</span>
          <span className='progress-percentage'>
            {Number(overallProgress).toFixed(1)}%
          </span>
        </div>
      </div>

      {/* 四阶段进度条列表 */}
      <div className='stages-container'>
        {stages.map((stage, index) => (
          <motion.div
            key={stage.key}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3, delay: index * 0.1 }}
            className={`stage-item ${stage.status} ${activeStage === stage.key ? 'active' : ''}`}
            style={{
              borderLeftColor: stage.statusColor,
              backgroundColor: stage.statusBgColor,
            }}
          >
            <StageProgressItem
              stage={stage}
              isActive={activeStage === stage.key}
            />
          </motion.div>
        ))}
      </div>

      {/* 连接线 */}
      <div className='stage-connectors'>
        {stages.slice(0, -1).map((stage, index) => (
          <div
            key={`connector-${index}`}
            className={`connector ${stage.status === 'completed' ? 'completed' : ''}`}
          />
        ))}
      </div>

      {/* 当前活跃阶段信息 */}
      {activeStage && stageProgress[activeStage] && (
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.3 }}
          className='active-stage-info'
        >
          <div className='info-header'>
            <span className='stage-icon'>
              {stageProgress[activeStage].icon}
            </span>
            <span className='stage-name'>
              {stageProgress[activeStage].name}
            </span>
            <span className='stage-status status-active'>进行中</span>
          </div>
          <div className='info-details'>
            <p className='stage-description'>
              {stageProgress[activeStage].description}
            </p>
            <div className='stage-stats'>
              <span className='stat-item'>
                进度:{' '}
                {Number(stageProgress[activeStage].progress_percentage).toFixed(
                  1
                )}
                %
              </span>
              <span className='stat-item'>
                已处理: {stageProgress[activeStage].processed_stocks} /{' '}
                {stageProgress[activeStage].total_stocks}
              </span>
              <span className='stat-item'>
                成功: {stageProgress[activeStage].success_count}
              </span>
              <span className='stat-item'>
                失败: {stageProgress[activeStage].error_count}
              </span>
              <span className='stat-item'>
                数据条数: {stageProgress[activeStage].data_records_count}
              </span>
            </div>
          </div>
        </motion.div>
      )}

      {/* 错误信息显示 */}
      {(() => {
        const errorStages = stages.filter(
          stage => stage.status === 'error' || stage.error_count > 0
        );
        if (errorStages.length === 0) return null;

        return (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className='error-summary'
          >
            <div className='error-header'>
              <h4>⚠️ 执行错误说明</h4>
            </div>
            <div className='error-content'>
              {errorStages.map(stage => (
                <div key={stage.key} className='error-stage'>
                  <div className='error-stage-header'>
                    <span className='error-stage-icon'>{stage.icon}</span>
                    <span className='error-stage-name'>{stage.name}</span>
                    <span className='error-count'>
                      失败: {stage.error_count} 个
                    </span>
                  </div>
                  {stage.error_message && (
                    <div className='error-message'>
                      <strong>错误原因：</strong>
                      {stage.error_message}
                    </div>
                  )}
                  {stage.recent_errors && stage.recent_errors.length > 0 && (
                    <div className='recent-errors'>
                      <div className='recent-errors-title'>最近错误：</div>
                      <div className='error-list'>
                        {stage.recent_errors.slice(0, 3).map((error, index) => (
                          <div key={index} className='error-item'>
                            <span className='error-stock'>
                              {error.stock_code}
                            </span>
                            <span className='error-detail'>
                              {error.message}
                            </span>
                            <span className='error-time'>
                              {new Date(error.timestamp).toLocaleTimeString()}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </motion.div>
        );
      })()}
    </motion.div>
  );
};

export default FourStageProgressBar;
