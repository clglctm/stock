import React, { useRef, useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from 'chart.js';
import { Line, Bar } from 'react-chartjs-2';
import { chartColors, defaultChartOptions, createGradient, getResponsiveConfig } from '../../utils/chartConfig';

// 注册Chart.js组件
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

interface TrendDataPoint {
  date: string;
  price: number;
  volume?: number;
  change?: number;
  changePercent?: number;
}

interface TrendChartProps {
  data: TrendDataPoint[];
  type?: 'line' | 'bar' | 'candlestick';
  showVolume?: boolean;
  showMovingAverage?: boolean;
  movingAveragePeriod?: number;
  size?: 'small' | 'medium' | 'large';
  showAnimation?: boolean;
  interactive?: boolean;
  title?: string;
  yAxisLabel?: string;
}

const TrendChart: React.FC<TrendChartProps> = ({
  data,
  type = 'line',
  showVolume = false,
  showMovingAverage = false,
  movingAveragePeriod = 20,
  size = 'medium',
  showAnimation = true,
  interactive = false,
  title,
  yAxisLabel = '价格'
}) => {
  const chartRef = useRef<any>(null);
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);

  // 获取尺寸配置
  const getSizeConfig = () => {
    switch (size) {
      case 'small':
        return { height: 200, fontSize: 10 };
      case 'large':
        return { height: 400, fontSize: 14 };
      case 'medium':
      default:
        return { height: 300, fontSize: 12 };
    }
  };

  const sizeConfig = getSizeConfig();

  // 计算移动平均线
  const calculateMovingAverage = (data: number[], period: number) => {
    const result: number[] = [];
    for (let i = period - 1; i < data.length; i++) {
      const sum = data.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
      result.push(sum / period);
    }
    return result;
  };

  // 准备图表数据
  const prepareChartData = () => {
    const labels = data.map(point => point.date);
    const prices = data.map(point => point.price);
    const volumes = data.map(point => point.volume || 0);
    
    const datasets: any[] = [];

    // 主要价格数据
    if (type === 'line') {
      datasets.push({
        label: '股价',
        data: prices,
        borderColor: chartColors.primary[0],
        backgroundColor: chartRef.current?.ctx ? createGradient(chartRef.current.ctx, chartColors.primary[0] || '#3b82f6', 0.1) : chartColors.primary[0],
        borderWidth: 2,
        fill: true,
        tension: 0.1,
        pointRadius: 4,
        pointHoverRadius: 6,
        pointBackgroundColor: chartColors.primary[0],
        pointBorderColor: '#ffffff',
        pointBorderWidth: 2,
      });
    } else if (type === 'bar') {
      datasets.push({
        label: '股价',
        data: prices,
        backgroundColor: prices.map((price, index) => {
          if (index === 0) return chartColors.primary[0];
          const prevPrice = prices[index - 1];
          if (prevPrice === undefined) return chartColors.primary[0];
          return price >= prevPrice ? chartColors.financial.positive : chartColors.financial.negative;
        }),
        borderColor: prices.map((price, index) => {
          if (index === 0) return chartColors.primary[0];
          const prevPrice = prices[index - 1];
          if (prevPrice === undefined) return chartColors.primary[0];
          return price >= prevPrice ? chartColors.financial.positive : chartColors.financial.negative;
        }),
        borderWidth: 1,
        borderRadius: 2,
      });
    }

    // 移动平均线
    if (showMovingAverage && prices.length >= movingAveragePeriod) {
      const maData = calculateMovingAverage(prices, movingAveragePeriod);
      const maLabels = labels.slice(movingAveragePeriod - 1);
      
      datasets.push({
        label: `MA${movingAveragePeriod}`,
        data: maData,
        borderColor: chartColors.primary[1],
        backgroundColor: 'transparent',
        borderWidth: 2,
        borderDash: [5, 5],
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0.1,
      });
    }

    // 成交量
    if (showVolume && volumes.some(v => v > 0)) {
      datasets.push({
        label: '成交量',
        data: volumes,
        type: 'bar' as const,
        backgroundColor: volumes.map((volume, index) => {
          if (index === 0) return chartColors.primary[2];
          const prevVolume = volumes[index - 1];
          if (prevVolume === undefined) return chartColors.primary[2];
          return volume >= prevVolume ? chartColors.primary[2] : chartColors.primary[3];
        }),
        borderColor: volumes.map((volume, index) => {
          if (index === 0) return chartColors.primary[2];
          const prevVolume = volumes[index - 1];
          if (prevVolume === undefined) return chartColors.primary[2];
          return volume >= prevVolume ? chartColors.primary[2] : chartColors.primary[3];
        }),
        borderWidth: 1,
        borderRadius: 2,
        yAxisID: 'y1',
      });
    }

    return {
      labels,
      datasets,
    };
  };

  // 获取图表选项
  const getChartOptions = () => {
    const baseOptions = {
      responsive: false,
      maintainAspectRatio: false,
      interaction: {
        intersect: false,
        mode: 'index' as const,
      },
      plugins: {
        ...defaultChartOptions.plugins,
        title: title ? {
          display: true,
          text: title,
          color: 'rgba(255, 255, 255, 0.9)',
          font: {
            size: 16,
            weight: 'bold' as const,
          },
        } : { display: false },
        tooltip: {
          ...defaultChartOptions.plugins.tooltip,
          callbacks: {
            title: (context: any) => {
              return `日期: ${context[0].label}`;
            },
            label: (context: any) => {
              const dataIndex = context.dataIndex;
              const point = data[dataIndex];
              const labels = [];

              if (context.dataset.label === '股价') {
                labels.push(`股价: ¥${context.parsed.y.toFixed(2)}`);
                if (point && point.change !== undefined) {
                  const changeText = point.change >= 0 ? '+' : '';
                  labels.push(`涨跌: ${changeText}¥${point.change.toFixed(2)}`);
                }
                if (point && point.changePercent !== undefined) {
                  const percentText = point.changePercent >= 0 ? '+' : '';
                  labels.push(`涨跌幅: ${percentText}${point.changePercent.toFixed(2)}%`);
                }
              } else if (context.dataset.label?.startsWith('MA')) {
                labels.push(`移动平均: ¥${context.parsed.y.toFixed(2)}`);
              } else if (context.dataset.label === '成交量') {
                labels.push(`成交量: ${(context.parsed.y / 10000).toFixed(2)}万`);
              }

              return labels;
            },
          },
        },
      },
      scales: {
        x: {
          ...defaultChartOptions.scales?.x,
          title: {
            display: true,
            text: '日期',
            color: 'rgba(255, 255, 255, 0.7)',
          },
        },
        y: {
          ...defaultChartOptions.scales?.y,
          title: {
            display: true,
            text: yAxisLabel,
            color: 'rgba(255, 255, 255, 0.7)',
          },
          ticks: {
            ...defaultChartOptions.scales?.y?.ticks,
            callback: function(value: any) {
              return `¥${value.toFixed(2)}`;
            },
          },
        },
        ...(showVolume && {
          y1: {
            type: 'linear' as const,
            display: true,
            position: 'right' as const,
            title: {
              display: true,
              text: '成交量',
              color: 'rgba(255, 255, 255, 0.7)',
            },
            grid: {
              drawOnChartArea: false,
            },
            ticks: {
              color: 'rgba(255, 255, 255, 0.7)',
              callback: function(value: any) {
                return `${(value / 10000).toFixed(0)}万`;
              },
            },
          },
        }),
      },
      animation: showAnimation ? {
        duration: 1000,
        easing: 'easeInOutQuart' as const,
      } : false as any,
    };

    return baseOptions;
  };

  // 处理图表点击
  const handleChartClick = (event: any, elements: any[]) => {
    if (interactive && elements.length > 0) {
      const element = elements[0];
      setHoveredIndex(element.index);
      
      // 可以在这里添加更多的交互逻辑
    }
  };

  return (
    <div className="trend-chart-container">
      <div className="chart-header">
        {title && <h3 className="chart-title">{title}</h3>}
        <div className="chart-controls">
          {interactive && hoveredIndex !== null && (
            <div className="hover-info">
              <span>选中: {data[hoveredIndex]?.date}</span>
            </div>
          )}
        </div>
      </div>

      <div className="chart-wrapper" style={{ height: sizeConfig.height }}>
        {type === 'line' ? (
          <Line
            ref={chartRef}
            data={prepareChartData()}
            options={getChartOptions()}
            onClick={handleChartClick as any}
          />
        ) : (
          <Bar
            ref={chartRef}
            data={prepareChartData()}
            options={getChartOptions()}
            onClick={handleChartClick as any}
          />
        )}
      </div>

      {/* 图例信息 */}
      <div className="chart-legend">
        <div className="legend-items">
          <div className="legend-item">
            <span className="legend-color" style={{ backgroundColor: chartColors.primary[0] }}></span>
            <span className="legend-label">股价</span>
          </div>
          {showMovingAverage && (
            <div className="legend-item">
              <span className="legend-color" style={{ backgroundColor: chartColors.primary[1] }}></span>
              <span className="legend-label">移动平均线</span>
            </div>
          )}
          {showVolume && (
            <div className="legend-item">
              <span className="legend-color" style={{ backgroundColor: chartColors.primary[2] }}></span>
              <span className="legend-label">成交量</span>
            </div>
          )}
        </div>
      </div>

      {/* 统计信息 */}
      <div className="chart-stats">
        {data.length > 0 && (
          <div className="stats-grid">
            <div className="stat-item">
              <span className="stat-label">当前价格</span>
              <span className="stat-value">¥{data[data.length - 1]?.price.toFixed(2)}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">最高价</span>
              <span className="stat-value">¥{Math.max(...data.map(d => d.price)).toFixed(2)}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">最低价</span>
              <span className="stat-value">¥{Math.min(...data.map(d => d.price)).toFixed(2)}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">平均价</span>
              <span className="stat-value">¥{(data.reduce((sum, d) => sum + d.price, 0) / data.length).toFixed(2)}</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TrendChart;
