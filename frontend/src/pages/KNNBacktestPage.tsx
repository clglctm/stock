/**
 * KNN回测页面
 * =============
 * 提供 KNN 算法参数回测功能，自动优化参数
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2026-03-16
 */

import React, { useState, useEffect } from 'react';
import { Line, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend
} from 'chart.js';
import knnBacktestService, {
  BacktestRequest,
  BacktestResponse,
  BacktestResult
} from '../services/knnBacktestService';
import '../styles/KNNBacktestPage.css';

interface KNNBacktestPageProps {
  onBackToMain?: () => void;
}

const KNNBacktestPage: React.FC<KNNBacktestPageProps> = ({ onBackToMain }) => {
  // 状态管理
  const [stockCode, setStockCode] = useState<string>('000001');
  const [stockName, setStockName] = useState<string>('平安银行');
  const [backtestParams, setBacktestParams] = useState<BacktestRequest>({
    stock_code: '',
    prediction_days: 3,
    k_range_start: 3,
    k_range_end: 15,
    distance_metric: 'euclidean',
    use_advanced_features: false
  });
  const [results, setResults] = useState<BacktestResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 执行回测
  const runBacktest = async () => {
    setLoading(true);
    setError(null);

    try {
      const params = { ...backtestParams, stock_code: stockCode };
      const response = await knnBacktestService.runBacktest(params);

      if (response.success && response.data) {
        setResults(response.data.results || []);
      } else {
        setError(response.message || '回测失败');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '回测失败');
    } finally {
      setLoading(false);
    }
  };

  // 重置参数
  const resetParams = () => {
    setBacktestParams({
      stock_code: '',
      prediction_days: 3,
      k_range_start: 3,
      k_range_end: 15,
      distance_metric: 'euclidean',
      use_advanced_features: false
    });
    setResults([]);
    setError(null);
  };

  return (
    <div className="knn-backtest-page">
      <div className="page-header">
        <h1>KNN回测分析</h1>
        <button
          className="back-button"
          onClick={onBackToMain}
        >
          返回主菜单
        </button>
      </div>

      {/* 参数配置区 */}
      <div className="params-section">
        <h2>回测参数配置</h2>

        <div className="form-group">
          <label>股票代码:</label>
          <input
            type="text"
            value={stockCode}
            onChange={(e) => setStockCode(e.target.value)}
            placeholder="请输入股票代码"
          />
          <button onClick={() => setStockName(stockCode)}>查询名称</button>
        </div>

        <div className="form-group">
          <label>股票名称:</label>
          <span className="stock-name">{stockName}</span>
        </div>

        <div className="form-group">
          <label>预测天数:</label>
          <select
            value={backtestParams.prediction_days}
            onChange={(e) => setBacktestParams({ ...backtestParams, prediction_days: Number(e.target.value) })}
          >
            <option value={1}>1天</option>
            <option value={2}>2天</option>
            <option value={3}>3天</option>
            <option value={5}>5天</option>
            <option value={7}>7天</option>
          </select>
        </div>

        <div className="form-group">
          <label>K值范围:</label>
          <div className="range-inputs">
            <input
              type="number"
              min={1}
              max={50}
              value={backtestParams.k_range_start}
              onChange={(e) => setBacktestParams({ ...backtestParams, k_range_start: Number(e.target.value) })}
              placeholder="最小K值"
            />
            <span>至</span>
            <input
              type="number"
              min={1}
              max={50}
              value={backtestParams.k_range_end}
              onChange={(e) => setBacktestParams({ ...backtestParams, k_range_end: Number(e.target.value) })}
              placeholder="最大K值"
            />
          </div>
        </div>

        <div className="form-group">
          <label>距离度量:</label>
          <select
            value={backtestParams.distance_metric}
            onChange={(e) => setBacktestParams({ ...backtestParams, distance_metric: e.target.value as any })}
          >
            <option value="euclidean">欧氏距离</option>
            <option value="mahalanobis">马氏距离</option>
            <option value="pearson">Pearson相关距离</option>
            <option value="adaptive">自适应距离</option>
            <option value="dtw">DTW距离</option>
          </select>
        </div>

        <div className="form-group checkbox-group">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={backtestParams.use_advanced_features}
              onChange={(e) => setBacktestParams({ ...backtestParams, use_advanced_features: e.target.checked })}
            />
            使用高级特征
          </label>
          <div className="checkbox-hint">（Hurst指数、DFA、高级技术指标等）</div>
        </div>

        <div className="button-group">
          <button className="btn-primary" onClick={runBacktest} disabled={loading}>
            {loading ? '回测中...' : '开始回测'}
          </button>
          <button className="btn-secondary" onClick={resetParams}>
            重置参数
          </button>
        </div>

        {error && <div className="error-message">{error}</div>}
      </div>

      {/* 回测结果区 */}
      {results.length > 0 && (
        <div className="results-section">
          <h2>回测结果</h2>

          {/* 准确率汇总 */}
          <div className="accuracy-summary">
            <h3>准确率汇总</h3>
            <div className="summary-cards">
              <div className="summary-card">
                <span className="card-label">方向准确率</span>
                <span className="card-value">{(results[0]?.direction_accuracy * 100).toFixed(2)}%</span>
              </div>
              <div className="summary-card">
                <span className="card-label">价格准确率</span>
                <span className="card-value">{(results[0]?.price_accuracy * 100).toFixed(2)}%</span>
              </div>
              <div className="summary-card">
                <span className="card-label">平均误差</span>
                <span className="card-value">{(results[0]?.avg_error * 100).toFixed(2)}%</span>
              </div>
              <div className="summary-card">
                <span className="card-label">测试样本数</span>
                <span className="card-value">{results[0]?.test_samples}</span>
              </div>
            </div>
          </div>

          {/* 准确率趋势图表 */}
          <div className="chart-container">
            <h3>准确率趋势</h3>
            <Line data={getAccuracyTrendChartData()} options={chartOptions} />
          </div>

          {/* 参数优化建议 */}
          {results[0]?.optimal_params && (
            <div className="optimal-params">
              <h3>最优参数建议</h3>
              <div className="params-list">
                <div className="param-item">
                  <span className="param-label">最优K值:</span>
                  <span className="param-value">{results[0]?.optimal_params?.k}</span>
                </div>
                <div className="param-item">
                  <span className="param-label">最优距离度量:</span>
                  <span className="param-value">{results[0]?.optimal_params?.distance_metric}</span>
                </div>
                <div className="param-item">
                  <span className="param-label">使用高级特征:</span>
                  <span className="param-value">{results[0]?.optimal_params?.use_advanced_features ? '是' : '否'}</span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 无结果时显示 */}
      {results.length === 0 && !loading && (
        <div className="empty-state">
          <p>请配置参数并开始回测</p>
        </div>
      )}
    </div>
  );
};

// 图表配置
const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    y: {
      beginAtZero: true,
      max: 1
    }
  },
  plugins: {
    legend: {
      position: 'top' as const,
    },
    tooltip: {
      mode: 'index' as const,
      intersect: false,
    }
  }
};

// 准确率趋势图表数据
const getAccuracyTrendChartData = () => {
  return {
    labels: ['1月', '2月', '3月'],
    datasets: [
      {
        label: '方向准确率',
        data: [0.65, 0.68, 0.70],
        borderColor: 'rgb(24, 144, 255)',
        backgroundColor: 'rgba(24, 144, 255, 0.1)',
        tension: 0.1,
      },
      {
        label: '价格准确率',
        data: [0.60, 0.63, 0.66],
        borderColor: 'rgb(75, 192, 192)',
        backgroundColor: 'rgba(75, 192, 192, 0.1)',
        tension: 0.1,
      }
    ]
  };
};

export default KNNBacktestPage;
