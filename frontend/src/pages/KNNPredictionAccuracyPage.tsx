/**
 * KNN预测准确率页面
 * =============
 *
 * 展示KNN预测的历史准确率、趋势图表和参数调整建议
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2026-02-18
 */

import React, { useState, useEffect } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Line } from 'react-chartjs-2';
import knnAccuracyService, {
  KNNAccuracy,
  AccuracyTrendData,
  ParameterSuggestion,
} from '../services/knnAccuracyService';

// 参数建议的类型保护
function isParameterSuggestion(obj: any): obj is ParameterSuggestion {
  return obj && typeof obj === 'object' && 'type' in obj;
}
import '../styles/KNNPredictionAccuracyPage.css';

// 注册Chart.js组件
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

interface KNNPredictionAccuracyPageProps {
  onBackToMain?: () => void;
}

const KNNPredictionAccuracyPage: React.FC<KNNPredictionAccuracyPageProps> = ({
  onBackToMain,
}) => {
  // 状态管理
  const [accuracyData, setAccuracyData] = useState<KNNAccuracy | null>(null);
  const [trendData, setTrendData] = useState<AccuracyTrendData[]>([]);
  const [suggestions, setSuggestions] = useState<ParameterSuggestion[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedMetric, setSelectedMetric] = useState<'direction' | 'price'>(
    'direction'
  );
  const [timeRange, setTimeRange] = useState<'7d' | '30d' | '90d'>('30d');

  // 加载数据
  useEffect(() => {
    loadAccuracyData();
  }, []);

  // 选择变化时重新加载
  useEffect(() => {
    loadAccuracyData();
  }, [selectedMetric, timeRange]);

  const loadAccuracyData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [accuracy, trend, params] = await Promise.all([
        knnAccuracyService.getCurrentAccuracy(),
        knnAccuracyService.getAccuracyTrend(timeRange, selectedMetric),
        knnAccuracyService.getParameterSuggestions(),
      ]);
      setAccuracyData(accuracy);
      setTrendData(trend);
      setSuggestions(params);
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载数据失败');
      console.error('加载准确率数据失败:', err);
    } finally {
      setLoading(false);
    }
  };

  const getAccuracyColor = (accuracy: number) => {
    if (accuracy >= 80) return '#4ade80'; // 绿色 - 达到目标
    if (accuracy >= 60) return '#f7c844'; // 黄色 - 中等
    return '#f44336'; // 红色 - 需要改进
  };

  const getAccuracyLevel = (accuracy: number) => {
    if (accuracy >= 80) return '优秀';
    if (accuracy >= 60) return '良好';
    if (accuracy >= 40) return '一般';
    return '需要改进';
  };

  const handleRecalculate = async () => {
    setLoading(true);
    try {
      await knnAccuracyService.recalculateAccuracy();
      await loadAccuracyData();
      alert('准确率重新计算完成！');
    } catch (err) {
      setError(err instanceof Error ? err.message : '重新计算失败');
    } finally {
      setLoading(false);
    }
  };

  const handleApplySuggestion = async (suggestion: ParameterSuggestion) => {
    setLoading(true);
    try {
      await knnAccuracyService.applyParameterSuggestion(suggestion);
      await loadAccuracyData();
      alert(`已应用参数建议：${suggestion.description}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : '应用建议失败');
    } finally {
      setLoading(false);
    }
  };

  // 准备趋势图表数据
  const trendChartData = {
    labels: trendData.map(d => new Date(d.date).toLocaleDateString()),
    datasets: [
      {
        label: selectedMetric === 'direction' ? '方向准确率' : '价格准确率',
        data: trendData.map(d => d.accuracy),
        borderColor: '#4da6ff',
        backgroundColor: 'rgba(77, 166, 255, 0.1)',
        fill: true,
        tension: 0.4,
      },
    ],
  };

  const trendChartOptions: any = {
    responsive: true,
    maintainAspectRatio: false,
    layout: {
      padding: { top: 20 },
    },
    plugins: {
      legend: {
        display: true,
        labels: {
          color: 'rgba(255, 255, 255, 0.9)',
        },
      },
      title: {
        display: true,
        text: 'KNN预测准确率趋势',
        color: 'rgba(255, 255, 255, 0.95)',
        font: { size: 16 },
      },
      tooltip: {
        backgroundColor: 'rgba(0, 0, 0, 0.85)',
        titleColor: 'rgba(255, 255, 255, 0.95)',
        bodyColor: 'rgba(255, 255, 255, 0.9)',
        borderColor: 'rgba(255, 255, 255, 0.2)',
        borderWidth: 1,
        cornerRadius: 8,
      },
    },
    scales: {
      x: {
        ticks: {
          color: 'rgba(255, 255, 255, 0.85)',
        },
        grid: {
          color: 'rgba(255, 255, 255, 0.1)',
        },
      },
      y: {
        beginAtZero: false,
        min: 30,
        max: 100,
        ticks: {
          color: 'rgba(255, 255, 255, 0.85)',
          callback: function (value: any) {
            return value + '%';
          },
        },
        grid: {
          color: 'rgba(255, 255, 255, 0.1)',
        },
        title: {
          display: true,
          text: '准确率 (%)',
          color: 'rgba(255, 255, 255, 0.9)',
        },
      },
    },
  };

  return (
    <div className='knn-accuracy-page'>
      {/* 页头 */}
      <div className='page-header'>
        <h1 className='page-title'>KNN预测准确率</h1>
        <div className='header-actions'>
          <div className='metric-selector'>
            <label>准确率类型：</label>
            <select
              value={selectedMetric}
              onChange={e =>
                setSelectedMetric(e.target.value as 'direction' | 'price')
              }
            >
              <option value='direction'>方向准确率</option>
              <option value='price'>价格准确率</option>
            </select>
          </div>
          <div className='time-range-selector'>
            <label>时间范围：</label>
            <select
              value={timeRange}
              onChange={e =>
                setTimeRange(e.target.value as '7d' | '30d' | '90d')
              }
            >
              <option value='7d'>最近7天</option>
              <option value='30d'>最近30天</option>
              <option value='90d'>最近90天</option>
            </select>
          </div>
          <button
            className='btn-primary'
            onClick={handleRecalculate}
            disabled={loading}
          >
            {loading ? '计算中...' : '重新计算准确率'}
          </button>
        </div>
      </div>

      {/* 错误提示 */}
      {error && <div className='error-message'>{error}</div>}

      {/* 当前准确率卡片 */}
      <div className='accuracy-summary-section'>
        <div className='card'>
          <h2>当前准确率</h2>
          {accuracyData ? (
            <>
              <div
                className='accuracy-display'
                style={{
                  borderColor: getAccuracyColor(
                    accuracyData.direction_accuracy
                  ),
                }}
              >
                <div className='accuracy-value'>
                  {accuracyData.direction_accuracy.toFixed(2)}%
                </div>
                <div className='accuracy-level'>
                  {getAccuracyLevel(accuracyData.direction_accuracy)}
                </div>
              </div>
              <div className='accuracy-details'>
                <div className='detail-item'>
                  <span className='detail-label'>方向准确率：</span>
                  <span className='detail-value'>
                    {accuracyData.direction_accuracy.toFixed(2)}%
                  </span>
                </div>
                <div className='detail-item'>
                  <span className='detail-label'>价格准确率：</span>
                  <span className='detail-value'>
                    {accuracyData.price_accuracy.toFixed(2)}%
                  </span>
                </div>
                <div className='detail-item'>
                  <span className='detail-label'>平均置信度：</span>
                  <span className='detail-value'>
                    {accuracyData.avg_confidence.toFixed(2)}
                  </span>
                </div>
                <div className='detail-item'>
                  <span className='detail-label'>总预测次数：</span>
                  <span className='detail-value'>
                    {accuracyData.total_predictions}
                  </span>
                </div>
                <div className='detail-item'>
                  <span className='detail-label'>准确预测次数：</span>
                  <span className='detail-value'>
                    {accuracyData.correct_predictions}
                  </span>
                </div>
                <div className='detail-item'>
                  <span className='detail-label'>最后更新：</span>
                  <span className='detail-value'>
                    {accuracyData.last_updated
                      ? new Date(accuracyData.last_updated).toLocaleString()
                      : 'N/A'}
                  </span>
                </div>
              </div>
            </>
          ) : (
            <div className='empty-state'>暂无准确率数据</div>
          )}
        </div>

        {/* 目标进度 */}
        {accuracyData && (
          <div className='card target-progress-card'>
            <h2>目标进度</h2>
            <div className='progress-container'>
              <div className='progress-bar-container'>
                <div
                  className='progress-bar'
                  style={{
                    width: `${Math.min(100, accuracyData.direction_accuracy)}%`,
                    backgroundColor: getAccuracyColor(
                      accuracyData.direction_accuracy
                    ),
                  }}
                >
                  <span className='progress-text'>
                    {accuracyData.direction_accuracy.toFixed(1)}%
                  </span>
                </div>
                <div className='target-line' style={{ left: '80%' }} />
                <span className='target-label'>目标80%</span>
              </div>
              <div className='progress-status'>
                {accuracyData.direction_accuracy >= 80 ? (
                  <span className='status-success'>🎉 已达到目标！</span>
                ) : (
                  <span className='status-warning'>
                    ⚠️ 还需 {(80 - accuracyData.direction_accuracy).toFixed(1)}%
                    才能达到目标
                  </span>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 趋势图表 */}
      <div className='card'>
        <h2>准确率趋势</h2>
        {trendData.length > 0 ? (
          <div className='chart-container'>
            <div className='chart-canvas' style={{ height: '400px' }}>
              <Line
                data={trendChartData}
                options={trendChartOptions}
                style={{ height: '100%' }}
              />
            </div>
          </div>
        ) : (
          <div className='empty-state'>暂无趋势数据</div>
        )}
      </div>

      {/* 参数建议 */}
      <div className='card'>
        <h2>参数优化建议</h2>
        {suggestions.length > 0 ? (
          <div className='suggestions-container'>
            {suggestions.map((suggestion, index) => (
              <div key={index} className='suggestion-item'>
                <div className='suggestion-header'>
                  <span className='suggestion-type'>{suggestion.type}</span>
                  <span className='suggestion-priority'>
                    优先级: {suggestion.priority}
                  </span>
                </div>
                <div className='suggestion-description'>
                  {suggestion.description}
                </div>
                <div className='suggestion-details'>
                  <div className='detail-row'>
                    <span className='detail-label'>
                      {suggestion.parameter_name === 'k_value'
                        ? 'K的当前值：'
                        : '当前值：'}
                    </span>
                    <span className='detail-value'>
                      {suggestion.current_value}
                    </span>
                  </div>
                  <div className='detail-row'>
                    <span className='detail-label'>建议值：</span>
                    <span className='detail-value suggestion-value'>
                      {suggestion.suggested_value}
                    </span>
                  </div>
                  <div className='detail-row'>
                    <span className='detail-label'>预期提升：</span>
                    <span className='detail-value improvement'>
                      +{suggestion.expected_improvement}%
                    </span>
                  </div>
                </div>
                <button
                  className='btn-apply'
                  onClick={() => handleApplySuggestion(suggestion)}
                  disabled={loading}
                >
                  应用建议
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div className='empty-state'>暂无参数建议，当前参数配置良好</div>
        )}
      </div>
    </div>
  );
};

export default KNNPredictionAccuracyPage;
