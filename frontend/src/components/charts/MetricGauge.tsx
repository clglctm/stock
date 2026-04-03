import React, { useEffect, useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';
import { Doughnut } from 'react-chartjs-2';
import {
  chartColors,
  defaultChartOptions,
  getResponsiveConfig,
} from '../../utils/chartConfig';

// 注册Chart.js组件
ChartJS.register(ArcElement, Tooltip, Legend);

interface MetricGaugeProps {
  value: number;
  label: string;
  threshold: { good: number; warning: number };
  color: 'blue' | 'green' | 'red' | 'purple' | 'orange';
  reverse?: boolean; // 对于负债率等指标，数值越低越好
  unit?: string;
  description?: string;
  chartType?: 'gauge' | 'doughnut' | 'progress' | 'mini'; // 新增图表类型选项
  size?: 'small' | 'medium' | 'large'; // 尺寸选项
  showAnimation?: boolean; // 是否显示动画
  interactive?: boolean; // 是否支持交互
}

const MetricGauge: React.FC<MetricGaugeProps> = ({
  value,
  label,
  threshold,
  color,
  reverse = false,
  unit = '%',
  description,
  chartType = 'gauge',
  size = 'medium',
  showAnimation = true,
  interactive = false,
}) => {
  const [animatedValue, setAnimatedValue] = useState(0);
  const [status, setStatus] = useState<'good' | 'warning' | 'poor'>('good');
  const [hovered, setHovered] = useState(false);
  const chartRef = useRef<ChartJS<'doughnut'>>(null);

  // 计算状态和百分比
  useEffect(() => {
    // 确定状态
    let newStatus: 'good' | 'warning' | 'poor';
    if (reverse) {
      // 对于反向指标（如负债率），数值越低越好
      if (value <= threshold.good) {
        newStatus = 'good';
      } else if (value <= threshold.warning) {
        newStatus = 'warning';
      } else {
        newStatus = 'poor';
      }
    } else {
      // 对于正向指标（如ROE），数值越高越好
      if (value >= threshold.good) {
        newStatus = 'good';
      } else if (value >= threshold.warning) {
        newStatus = 'warning';
      } else {
        newStatus = 'poor';
      }
    }

    setStatus(newStatus);

    // 计算显示百分比（基于最大值的150%作为满量程）
    const maxValue = Math.max(threshold.good * 1.5, value * 1.2);
    const percentage = Math.min((value / maxValue) * 100, 100);

    // 动画效果
    const timer = setTimeout(() => {
      setAnimatedValue(percentage);
    }, 100);

    return () => clearTimeout(timer);
  }, [value, threshold, reverse]);

  // 获取颜色配置
  const getColorConfig = () => {
    const colorMap = {
      blue: {
        good: '#3b82f6',
        warning: '#f59e0b',
        poor: '#ef4444',
        bg: 'rgba(59, 130, 246, 0.1)',
        border: 'rgba(59, 130, 246, 0.3)',
      },
      green: {
        good: '#10b981',
        warning: '#f59e0b',
        poor: '#ef4444',
        bg: 'rgba(16, 185, 129, 0.1)',
        border: 'rgba(16, 185, 129, 0.3)',
      },
      red: {
        good: '#ef4444',
        warning: '#f59e0b',
        poor: '#10b981',
        bg: 'rgba(239, 68, 68, 0.1)',
        border: 'rgba(239, 68, 68, 0.3)',
      },
      purple: {
        good: '#8b5cf6',
        warning: '#f59e0b',
        poor: '#ef4444',
        bg: 'rgba(139, 92, 246, 0.1)',
        border: 'rgba(139, 92, 246, 0.3)',
      },
      orange: {
        good: '#f59e0b',
        warning: '#ef4444',
        poor: '#6b7280',
        bg: 'rgba(245, 158, 11, 0.1)',
        border: 'rgba(245, 158, 11, 0.3)',
      },
    };

    return colorMap[color];
  };

  // 获取状态图标
  const getStatusIcon = () => {
    switch (status) {
      case 'good':
        return '✅';
      case 'warning':
        return '⚠️';
      case 'poor':
        return '❌';
      default:
        return '📊';
    }
  };

  // 获取状态文本
  const getStatusText = () => {
    switch (status) {
      case 'good':
        return '良好';
      case 'warning':
        return '注意';
      case 'poor':
        return '需关注';
      default:
        return '正常';
    }
  };

  const colorConfig = getColorConfig();
  const currentColor = colorConfig[status];

  // 获取尺寸配置
  const getSizeConfig = () => {
    switch (size) {
      case 'small':
        return { width: 120, height: 120, fontSize: 14 };
      case 'large':
        return { width: 200, height: 200, fontSize: 18 };
      case 'medium':
      default:
        return { width: 150, height: 150, fontSize: 16 };
    }
  };

  const sizeConfig = getSizeConfig();

  // 渲染甜甜圈图表
  const renderDoughnutChart = () => {
    const maxValue = Math.max(threshold.good * 1.5, value * 1.2);
    const percentage = Math.min((value / maxValue) * 100, 100);

    const data = {
      datasets: [
        {
          data: [percentage, 100 - percentage],
          backgroundColor: [currentColor, 'rgba(255, 255, 255, 0.1)'],
          borderColor: [currentColor, 'rgba(255, 255, 255, 0.2)'],
          borderWidth: 2,
          cutout: '70%',
        },
      ],
    };

    const options = {
      ...defaultChartOptions,
      plugins: {
        ...defaultChartOptions.plugins,
        legend: { display: false },
        tooltip: {
          ...defaultChartOptions.plugins.tooltip,
          callbacks: {
            label: (context: any) => {
              return `${label}: ${value.toFixed(1)}${unit}`;
            },
          },
        },
      },
      animation: showAnimation
        ? {
            duration: 1000,
            easing: 'easeInOutQuart' as const,
          }
        : false,
    };

    return (
      <div
        className='doughnut-chart-container'
        style={{ width: sizeConfig.width, height: sizeConfig.height }}
      >
        <Doughnut ref={chartRef} data={data} options={options} />
        <div className='chart-center-text'>
          <span className='chart-value'>{value?.toFixed(1) || 'N/A'}</span>
          <span className='chart-unit'>{unit}</span>
        </div>
      </div>
    );
  };

  // 渲染进度条
  const renderProgressBar = () => {
    const maxValue = Math.max(threshold.good * 1.5, value * 1.2);
    const percentage = Math.min((value / maxValue) * 100, 100);

    return (
      <div className='progress-container'>
        <div className='progress-bar'>
          <motion.div
            className='progress-fill'
            style={{ backgroundColor: currentColor }}
            initial={{ width: 0 }}
            animate={{ width: `${percentage}%` }}
            transition={{ duration: showAnimation ? 1.5 : 0, ease: 'easeOut' }}
          />
        </div>
        <div className='progress-value'>
          <span className='value-number'>{value?.toFixed(1) || 'N/A'}</span>
          <span className='value-unit'>{unit}</span>
        </div>
      </div>
    );
  };

  // 渲染迷你图表
  const renderMiniChart = () => {
    return (
      <div className='mini-chart'>
        <div
          className='mini-indicator'
          style={{ backgroundColor: currentColor }}
        >
          <span className='mini-value'>{value?.toFixed(1) || 'N/A'}</span>
        </div>
        <div className='mini-label'>{label}</div>
      </div>
    );
  };

  // 根据图表类型渲染
  const renderChart = () => {
    switch (chartType) {
      case 'doughnut':
        return renderDoughnutChart();
      case 'progress':
        return renderProgressBar();
      case 'mini':
        return renderMiniChart();
      case 'gauge':
      default:
        return renderGaugeChart();
    }
  };

  // 渲染传统仪表盘图表
  const renderGaugeChart = () => (
    <div className='gauge-container'>
      {/* SVG仪表盘 */}
      <svg className='gauge-svg' viewBox='0 0 200 100'>
        {/* 背景弧 */}
        <path
          className='gauge-background'
          d='M 20 80 A 80 80 0 0 1 180 80'
          stroke='currentColor'
          strokeWidth='8'
          fill='none'
          opacity='0.2'
        />

        {/* 进度弧 */}
        <motion.path
          className='gauge-fill'
          d='M 20 80 A 80 80 0 0 1 180 80'
          stroke='currentColor'
          strokeWidth='8'
          fill='none'
          strokeLinecap='round'
          initial={{ strokeDasharray: '0 251' }}
          animate={{ strokeDasharray: `${animatedValue * 2.51} 251` }}
          transition={{ duration: showAnimation ? 1 : 0, ease: 'easeOut' }}
        />

        {/* 中心圆点 */}
        <motion.circle
          className='gauge-center'
          cx='100'
          cy='80'
          r='4'
          fill='currentColor'
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: showAnimation ? 0.5 : 0 }}
        />
      </svg>

      {/* 数值显示 */}
      <div className='gauge-value'>
        <motion.div
          className='value-display'
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: showAnimation ? 0.3 : 0 }}
        >
          <span className='value-number'>{value?.toFixed(1) || 'N/A'}</span>
          <span className='value-unit'>{unit}</span>
        </motion.div>

        <div className='value-label'>{label}</div>
      </div>

      {/* 状态指示器 */}
      <div className='status-indicator'>
        <span className='status-icon'>{getStatusIcon()}</span>
        <span className='status-text'>{getStatusText()}</span>
      </div>
    </div>
  );

  return (
    <motion.div
      className={`metric-gauge metric-gauge--${chartType} metric-gauge--${size} ${hovered ? 'hovered' : ''}`}
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.3 }}
      style={
        {
          '--gauge-color': currentColor,
          '--gauge-bg': colorConfig.bg,
          '--gauge-border': colorConfig.border,
        } as any
      }
      onMouseEnter={() => interactive && setHovered(true)}
      onMouseLeave={() => interactive && setHovered(false)}
    >
      {renderChart()}

      {/* 描述信息 */}
      {description && (
        <div className='gauge-description'>
          <p>{description}</p>
        </div>
      )}

      {/* 阈值参考 */}
      <div className='threshold-info'>
        <div className='threshold-item'>
          <span className='threshold-label'>良好:</span>
          <span className='threshold-value'>
            {threshold.good}
            {unit}
          </span>
        </div>
        <div className='threshold-item'>
          <span className='threshold-label'>警告:</span>
          <span className='threshold-value'>
            {threshold.warning}
            {unit}
          </span>
        </div>
      </div>
    </motion.div>
  );
};

export default MetricGauge;
