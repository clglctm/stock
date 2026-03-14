/**
 * 基础图表组件（简化版）
 * ======================
 * 
 * 提供通用的图表功能：
 * 1. 数据格式化
 * 2. 图表渲染
 * 3. 交互处理
 * 4. 响应式布局
 * 
 * 重构说明：
 * - 消除多个图表组件的重复逻辑
 * - 提供统一的图表接口
 * - 支持多种图表类型
 */

import React, { useMemo, useRef } from 'react';
import { Chart as ChartJS, ChartOptions, ChartData, registerables } from 'chart.js';
import { Chart } from 'react-chartjs-2';

// 注册Chart.js组件
ChartJS.register(...registerables);

export interface BaseChartProps {
  data: any;
  options?: any;
  type: 'line' | 'bar' | 'radar' | 'doughnut' | 'pie';
  height?: number;
  width?: number;
  onDataPointClick?: (data: any) => void;
  className?: string;
  loading?: boolean;
  error?: string;
}

const BaseChart: React.FC<BaseChartProps> = ({
  data,
  options,
  type,
  height = 400,
  width,
  onDataPointClick,
  className,
  loading = false,
  error
}) => {
  const chartRef = useRef<ChartJS>(null);

  // 通用图表配置
  const defaultOptions = useMemo(() => ({
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        display: true,
        position: 'top' as const,
      },
      tooltip: {
        enabled: true,
        mode: 'index' as const,
        intersect: false,
      },
    },
    scales: {
      x: {
        display: true,
        grid: {
          display: false,
        },
      },
      y: {
        display: true,
        grid: {
          display: true,
        },
      },
    },
    onClick: onDataPointClick,
    ...options,
  }), [options, onDataPointClick]);

  // 处理加载状态
  if (loading) {
    return (
      <div 
        className={`base-chart loading ${className || ''}`}
        style={{ height, width }}
      >
        <div className="flex items-center justify-center h-full">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
          <span className="ml-2 text-gray-600">加载中...</span>
        </div>
      </div>
    );
  }

  // 处理错误状态
  if (error) {
    return (
      <div 
        className={`base-chart error ${className || ''}`}
        style={{ height, width }}
      >
        <div className="flex items-center justify-center h-full">
          <div className="text-red-500 text-center">
            <div className="text-lg font-semibold">图表加载失败</div>
            <div className="text-sm mt-1">{error}</div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div 
      className={`base-chart ${className || ''}`}
      style={{ height, width }}
    >
      <Chart
        ref={chartRef}
        type={type}
        data={data}
        options={defaultOptions}
      />
    </div>
  );
};

export default BaseChart;