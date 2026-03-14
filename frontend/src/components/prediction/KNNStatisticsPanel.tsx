/**
 * KNN预测统计面板
 * ==================
 * 统一显示预测统计和最近周期统计信息
 */

import React from 'react';

interface StatisticsData {
  total: number;
  success: number;
  failed: number;
  avgConfidence: number;
}

interface PeriodStatistics {
  period: string;
  successRate: number;
  lastUpdate?: string;
}

interface KNNStatisticsPanelProps {
  currentStats: StatisticsData;
  periodStats?: PeriodStatistics;
}

const KNNStatisticsPanel: React.FC<KNNStatisticsPanelProps> = ({
  currentStats,
  periodStats
}) => {
  // 计算准确率
  const accuracy = currentStats.total > 0
    ? (currentStats.success / currentStats.total) * 100
    : 0;

  // 格式化日期
  const formatDate = (dateStr?: string) => {
    if (!dateStr) return '--';
    try {
      const date = new Date(dateStr);
      return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
      });
    } catch {
      return '--';
    }
  };

  return (
    <div className="knn-statistics-panel">
      {/* 统计标题 */}
      <div className="statistics-header">
        <h3 className="statistics-title">📊 预测统计</h3>
        {periodStats?.lastUpdate && (
          <span className="statistics-date">
            更新日期: {formatDate(periodStats.lastUpdate)}
          </span>
        )}
      </div>

      {/* 统计内容区域 */}
      <div className="statistics-content">
        {/* 当前预测统计 */}
        <div className="statistics-section">
          <div className="statistics-section-title">当前预测</div>
          <div className="statistics-row">
            <div className="stat-item stat-success">
              <span className="stat-label">预测成功:</span>
              <span className="stat-value">{currentStats.success}</span>
            </div>
            <div className="stat-item stat-failed">
              <span className="stat-label">预测失败:</span>
              <span className="stat-value">{currentStats.failed}</span>
            </div>
            <div className="stat-item stat-accuracy">
              <span className="stat-label">准确率:</span>
              <span className="stat-value">{accuracy.toFixed(2)}%</span>
            </div>
          </div>
          <div className="statistics-meta">
            <span>总预测数: {currentStats.total}</span>
            <span>平均置信度: {(currentStats.avgConfidence * 100).toFixed(1)}%</span>
          </div>
        </div>

        {/* 周期统计 */}
        {periodStats && (
          <div className="statistics-section">
            <div className="statistics-section-title">{periodStats.period}统计</div>
            <div className="statistics-row">
              <div className="stat-item stat-period-rate">
                <span className="stat-label">成功率:</span>
                <span className="stat-value">{periodStats.successRate.toFixed(2)}%</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default KNNStatisticsPanel;
