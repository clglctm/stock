/**
 * 准确率图表组件（简化版）
 */
import React from 'react';
import { AccuracyStatistics } from '../../services/knnPredictionService';

interface AccuracyChartProps {
  statistics: AccuracyStatistics;
}

const AccuracyChart: React.FC<AccuracyChartProps> = ({ statistics }) => {
  return (
    <div className="accuracy-chart">
      <h3>准确率统计</h3>
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">总预测次数</div>
          <div className="stat-value">{statistics.total_predictions}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">平均价格准确率</div>
          <div className="stat-value">{(statistics.average_price_accuracy * 100).toFixed(1)}%</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">平均趋势准确率</div>
          <div className="stat-value">{(statistics.average_trend_accuracy * 100).toFixed(1)}%</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">平均误差</div>
          <div className="stat-value">{statistics.average_error_percent.toFixed(2)}%</div>
        </div>
      </div>
    </div>
  );
};

export default AccuracyChart;

