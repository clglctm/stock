/**
 * 每月涨跌概率统计页面
 * ============
 * 
 * 展示每月（1月到12月）的上涨概率和下跌概率统计
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-29
 */

import React, { useState, useEffect } from 'react';
import { Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import ChartDataLabels from 'chartjs-plugin-datalabels';
import monthlyTradingDayProbabilityService, {
  MonthZdtjData,
  MonthZdtjStatistics
} from '../services/monthlyTradingDayProbabilityService';
import '../styles/MonthlyTradingDayProbabilityPage.css';

// 注册Chart.js组件
ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ChartDataLabels
);

interface MonthlyTradingDayProbabilityPageProps {
  onBackToMain?: () => void;
}

const MonthlyTradingDayProbabilityPage: React.FC<MonthlyTradingDayProbabilityPageProps> = ({
  onBackToMain
}) => {
  // 状态管理
  const [data, setData] = useState<MonthZdtjData[]>([]);
  const [statistics, setStatistics] = useState<MonthZdtjStatistics | null>(null);
  const [loading, setLoading] = useState(false);
  const [updating, setUpdating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 月份名称映射
  const monthNames = ['', '1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'];

  // 加载数据
  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await monthlyTradingDayProbabilityService.getData();
      // 按month排序
      const sortedData = result.sort((a, b) => a.month - b.month);
      setData(sortedData);
      
      // 计算统计信息
      if (sortedData.length > 0) {
        const stats: MonthZdtjStatistics = {
          total_stocks: Math.max(...sortedData.map(d => d.total_stocks)),
          total_trading_days: sortedData.reduce((sum, d) => sum + d.total_trading_days, 0),
          total_up_days: sortedData.reduce((sum, d) => sum + d.up_days, 0),
          total_down_days: sortedData.reduce((sum, d) => sum + d.down_days, 0),
          month_count: sortedData.length
        };
        setStatistics(stats);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载数据失败');
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateStatistics = async () => {
    setUpdating(true);
    setError(null);
    try {
      const result = await monthlyTradingDayProbabilityService.updateStatistics();
      // 更新数据
      const sortedData = result.data.sort((a, b) => a.month - b.month);
      setData(sortedData);
      setStatistics(result.statistics);
      
      // 显示成功消息
      alert('统计数据更新成功！');
    } catch (err) {
      setError(err instanceof Error ? err.message : '更新统计数据失败');
    } finally {
      setUpdating(false);
    }
  };

  // 准备图表数据
  const chartData = data.length > 0 ? {
    labels: data.map(item => monthNames[item.month]),
    datasets: [
      {
        label: '上涨概率',
        data: data.map(item => item.up_probability * 100), // 转换为百分比
        backgroundColor: 'rgba(244, 67, 54, 0.8)', // 红色表示上涨
        borderColor: 'rgba(244, 67, 54, 1)',
        borderWidth: 1
      },
      {
        label: '下跌概率',
        data: data.map(item => item.down_probability * 100), // 转换为百分比
        backgroundColor: 'rgba(76, 175, 80, 0.8)', // 绿色表示下跌
        borderColor: 'rgba(76, 175, 80, 1)',
        borderWidth: 1
      }
    ]
  } : null;

  // 计算X轴最大值（比最大统计数值略高）
  const calculateXAxisMax = () => {
    if (!data || data.length === 0) return 100;
    
    let maxValue = 0;
    data.forEach(item => {
      const upPercent = item.up_probability * 100;
      const downPercent = item.down_probability * 100;
      maxValue = Math.max(maxValue, upPercent, downPercent);
    });
    
    // 比最大值高10%，但至少为10，最大不超过100
    const adjustedMax = Math.min(Math.max(maxValue * 1.1, 10), 100);
    // 向上取整到最近的5的倍数，使刻度更美观
    return Math.ceil(adjustedMax / 5) * 5;
  };

  const chartOptions: any = {
    indexAxis: 'y' as const, // 横向柱状图
    responsive: true,
    maintainAspectRatio: false,
    layout: {
      padding: { left: 16 }
    },
    plugins: {
      legend: {
        display: true,
        position: 'top' as const,
        labels: {
          color: 'rgba(255, 255, 255, 0.9)',
          font: {
            size: 14
          }
        }
      },
      title: {
        display: true,
        text: '每月涨跌概率统计',
        color: 'rgba(255, 255, 255, 0.95)',
        font: {
          size: 18,
          weight: 'bold' as const
        }
      },
      tooltip: {
        backgroundColor: 'rgba(0, 0, 0, 0.85)',
        titleColor: 'rgba(255, 255, 255, 0.95)',
        bodyColor: 'rgba(255, 255, 255, 0.9)',
        borderColor: 'rgba(255, 255, 255, 0.2)',
        borderWidth: 1,
        cornerRadius: 8,
        callbacks: {
          label: function(context: any) {
            const label = context.dataset.label || '';
            const value = context.parsed.x || 0;
            return `${label}: ${value.toFixed(2)}%`;
          }
        }
      },
      datalabels: {
        formatter: (value: any) => {
          const num = typeof value === 'number' ? value : parseFloat(value);
          if (isNaN(num)) return '';
          return num.toFixed(1) + '%';
        },
        color: '#FFFFFF',
        font: {
          size: 11,
          weight: '600' as const
        },
        anchor: 'end' as const,
        align: 'right' as const,
        offset: 4
      }
    },
    scales: {
      y: {
        ticks: {
          color: 'rgba(255, 255, 255, 0.85)',
          font: {
            size: 12
          }
        },
        title: {
          display: true,
          text: '月份',
          color: 'rgba(255, 255, 255, 0.9)',
          font: {
            size: 14
          }
        },
        grid: {
          display: false
        }
      },
      x: {
        beginAtZero: true,
        max: calculateXAxisMax(),
        ticks: {
          color: 'rgba(255, 255, 255, 0.85)',
          font: {
            size: 12
          },
          callback: function(value: any) {
            return value + '%';
          }
        },
        title: {
          display: true,
          text: '概率 (%)',
          color: 'rgba(255, 255, 255, 0.9)',
          font: {
            size: 14
          }
        },
        grid: {
          color: 'rgba(255, 255, 255, 0.1)'
        }
      }
    }
  };

  return (
    <div className="monthly-trading-day-probability-page">
      {/* 页头 */}
      <div className="page-header">
        <h1 className="page-title">每月涨跌概率统计</h1>
        <div className="header-actions">
          <button 
            className="btn-primary" 
            onClick={handleUpdateStatistics}
            disabled={updating || loading}
          >
            {updating ? '更新中...' : '更新统计数据'}
          </button>
        </div>
      </div>

      {/* 错误提示 */}
      {error && (
        <div className="error-message">{error}</div>
      )}

      {/* 统计信息卡片 */}
      {statistics && (
        <div className="statistics-card">
          <h2>统计信息</h2>
          <div className="statistics-grid">
            <div className="stat-item">
              <span className="stat-label">参与统计股票数：</span>
              <span className="stat-value">{statistics.total_stocks.toLocaleString()}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">总交易天数：</span>
              <span className="stat-value">{statistics.total_trading_days.toLocaleString()}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">总上涨天数：</span>
              <span className="stat-value">{statistics.total_up_days.toLocaleString()}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">总下跌天数：</span>
              <span className="stat-value">{statistics.total_down_days.toLocaleString()}</span>
            </div>
          </div>
        </div>
      )}

      {/* 图表卡片 */}
      <div className="card">
        <h2>涨跌概率统计图表</h2>
        {loading ? (
          <div className="loading">加载中...</div>
        ) : chartData ? (
          <div className="chart-container">
            <div className="chart-canvas" style={{ height: '600px', minHeight: '600px' }}>
              <Bar data={chartData} options={chartOptions} style={{ height: '600px' }} />
            </div>
            
            {/* 数据表格 */}
            <div className="data-table-container">
              <table>
                <thead>
                  <tr>
                    <th>月份</th>
                    <th>上涨概率</th>
                    <th>下跌概率</th>
                    <th>总交易天数</th>
                    <th>上涨天数</th>
                    <th>下跌天数</th>
                    <th>股票数量</th>
                  </tr>
                </thead>
                <tbody>
                  {data.map(item => (
                    <tr key={item.id}>
                      <td>{monthNames[item.month]}</td>
                      <td>{(item.up_probability * 100).toFixed(2)}%</td>
                      <td>{(item.down_probability * 100).toFixed(2)}%</td>
                      <td>{item.total_trading_days.toLocaleString()}</td>
                      <td>{item.up_days.toLocaleString()}</td>
                      <td>{item.down_days.toLocaleString()}</td>
                      <td>{item.total_stocks.toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="empty-state">暂无数据，请点击"更新统计数据"按钮生成数据</div>
        )}
      </div>
    </div>
  );
};

export default MonthlyTradingDayProbabilityPage;
