import React, { useRef, useState } from 'react';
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
  ArcElement,
} from 'chart.js';
import { Bar, Line, Doughnut, Radar } from 'react-chartjs-2';
import { chartColors, defaultChartOptions, getResponsiveConfig } from '../../utils/chartConfig';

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
  ArcElement
);

interface ComparisonDataPoint {
  name: string;
  value: number;
  category?: string;
  color?: string;
  metadata?: Record<string, any>;
}

interface ComparisonChartProps {
  data: ComparisonDataPoint[];
  type?: 'bar' | 'line' | 'doughnut' | 'radar';
  title?: string;
  xAxisLabel?: string;
  yAxisLabel?: string;
  showLegend?: boolean;
  showValues?: boolean;
  size?: 'small' | 'medium' | 'large';
  showAnimation?: boolean;
  interactive?: boolean;
  sortBy?: 'name' | 'value' | 'category';
  sortOrder?: 'asc' | 'desc';
  maxItems?: number;
}

const ComparisonChart: React.FC<ComparisonChartProps> = ({
  data,
  type = 'bar',
  title,
  xAxisLabel = '项目',
  yAxisLabel = '数值',
  showLegend = true,
  showValues = false,
  size = 'medium',
  showAnimation = true,
  interactive = false,
  sortBy = 'value',
  sortOrder = 'desc',
  maxItems = 10
}) => {
  const chartRef = useRef<any>(null);
  const [selectedItem, setSelectedItem] = useState<number | null>(null);

  // 获取尺寸配置
  const getSizeConfig = () => {
    switch (size) {
      case 'small':
        return { height: 250, fontSize: 10 };
      case 'large':
        return { height: 450, fontSize: 14 };
      case 'medium':
      default:
        return { height: 350, fontSize: 12 };
    }
  };

  const sizeConfig = getSizeConfig();

  // 数据处理
  const processData = () => {
    // 排序
    const sortedData = [...data].sort((a, b) => {
      let aValue: any = a[sortBy];
      let bValue: any = b[sortBy];

      if (sortBy === 'value') {
        aValue = a.value;
        bValue = b.value;
      } else if (sortBy === 'name') {
        aValue = a.name.toLowerCase();
        bValue = b.name.toLowerCase();
      } else if (sortBy === 'category') {
        aValue = a.category || '';
        bValue = b.category || '';
      }

      if (sortOrder === 'asc') {
        return aValue > bValue ? 1 : -1;
      } else {
        return aValue < bValue ? 1 : -1;
      }
    });

    // 限制显示项目数量
    const limitedData = sortedData.slice(0, maxItems);

    // 生成颜色
    const processedData = limitedData.map((item, index) => ({
      ...item,
      color: item.color || chartColors.primary[index % chartColors.primary.length]
    }));

    return processedData;
  };

  const processedData = processData();

  // 准备图表数据
  const prepareChartData = () => {
    const labels = processedData.map(item => item.name);
    const values = processedData.map(item => item.value);
    const colors = processedData.map(item => item.color);

    switch (type) {
      case 'bar':
      case 'line':
        return {
          labels,
          datasets: [{
            label: yAxisLabel,
            data: values,
            backgroundColor: type === 'bar' ? colors.map(color => `${color}80`) : colors[0],
            borderColor: colors.map(color => color),
            borderWidth: type === 'bar' ? 0 : 2,
            pointBackgroundColor: colors,
            pointBorderColor: '#ffffff',
            pointBorderWidth: 2,
            pointRadius: 6,
            pointHoverRadius: 8,
            tension: 0.1,
          }]
        };

      case 'doughnut':
        return {
          labels,
          datasets: [{
            data: values,
            backgroundColor: colors.map(color => `${color}80`),
            borderColor: colors,
            borderWidth: 2,
            hoverOffset: 10,
          }]
        };

      case 'radar':
        return {
          labels,
          datasets: [{
            label: yAxisLabel,
            data: values,
            backgroundColor: colors[0] + '20',
            borderColor: colors[0],
            borderWidth: 2,
            pointBackgroundColor: colors[0],
            pointBorderColor: '#ffffff',
            pointBorderWidth: 2,
            pointRadius: 6,
            pointHoverRadius: 8,
            fill: true,
          }]
        };

      default:
        return { labels: [], datasets: [] };
    }
  };

  // 获取图表选项
  const getChartOptions = () => {
    const baseOptions = {
      responsive: false,
      maintainAspectRatio: false,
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
        legend: {
          display: showLegend && (type === 'doughnut' || type === 'radar'),
          position: 'bottom' as const,
          labels: {
            ...defaultChartOptions.plugins.legend.labels,
            usePointStyle: true,
            padding: 20,
          },
        },
        tooltip: {
          ...defaultChartOptions.plugins.tooltip,
          callbacks: {
            title: (context: any) => {
              return context[0].label;
            },
            label: (context: any) => {
              const item = processedData[context.dataIndex];
              const labels = [`${yAxisLabel}: ${context.parsed.y || context.parsed}`];
              
              if (item?.category) {
                labels.push(`分类: ${item.category}`);
              }
              
              if (item?.metadata) {
                Object.entries(item.metadata).forEach(([key, value]) => {
                  labels.push(`${key}: ${value}`);
                });
              }

              return labels;
            },
          },
        },
      },
      animation: showAnimation ? {
        duration: 1000,
        easing: 'easeInOutQuart' as const,
      } : false as any,
    };

    // 根据图表类型添加特定选项
    if (type === 'bar' || type === 'line') {
      return {
        ...baseOptions,
        scales: {
          x: {
            ...defaultChartOptions.scales?.x,
            title: {
              display: true,
              text: xAxisLabel,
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
            beginAtZero: true,
          },
        },
        interaction: {
          intersect: false,
          mode: 'index' as const,
        },
      };
    }

    if (type === 'doughnut') {
      return {
        ...baseOptions,
        cutout: '50%',
        plugins: {
          ...baseOptions.plugins,
          legend: {
            display: showLegend,
            position: 'bottom' as const,
            labels: {
              ...defaultChartOptions.plugins.legend.labels,
              usePointStyle: true,
              padding: 15,
            },
          },
        },
      };
    }

    if (type === 'radar') {
      return {
        ...baseOptions,
        scales: {
          r: {
            beginAtZero: true,
            grid: {
              color: 'rgba(255, 255, 255, 0.2)',
              lineWidth: 1,
            },
            pointLabels: {
              color: 'rgba(255, 255, 255, 0.9)',
              font: {
                size: 12,
                family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
              }
            },
            ticks: {
              color: 'rgba(255, 255, 255, 0.7)',
              font: {
                size: 10,
                family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
              },
              stepSize: Math.ceil(Math.max(...processedData.map(d => d.value)) / 5),
            },
            angleLines: {
              color: 'rgba(255, 255, 255, 0.3)',
              lineWidth: 1,
            }
          }
        },
      };
    }

    return baseOptions;
  };

  // 处理图表点击
  const handleChartClick = (event: any, elements: any[]) => {
    if (interactive && elements.length > 0) {
      const element = elements[0];
      setSelectedItem(element.index);
    }
  };

  // 渲染图表
  const renderChart = () => {
    const chartData = prepareChartData();
    const options = getChartOptions();

    switch (type) {
      case 'bar':
        return (
          <Bar
            ref={chartRef}
            data={chartData}
            options={options}
            onClick={handleChartClick as any}
          />
        );
      case 'line':
        return (
          <Line
            ref={chartRef}
            data={chartData}
            options={options}
            onClick={handleChartClick as any}
          />
        );
      case 'doughnut':
        return (
          <Doughnut
            ref={chartRef}
            data={chartData}
            options={options}
            onClick={handleChartClick as any}
          />
        );
      case 'radar':
        return (
          <Radar
            ref={chartRef}
            data={chartData}
            options={options}
            onClick={handleChartClick as any}
          />
        );
      default:
        return null;
    }
  };

  return (
    <div className="comparison-chart-container">
      {/* 图表头部 */}
      <div className="chart-header">
        {title && <h3 className="chart-title">{title}</h3>}
        <div className="chart-controls">
          {interactive && selectedItem !== null && (
            <div className="selected-info">
              <span>选中: {processedData[selectedItem]?.name}</span>
            </div>
          )}
        </div>
      </div>

      {/* 图表主体 */}
      <div className="chart-wrapper" style={{ height: sizeConfig.height }}>
        {renderChart()}
      </div>

      {/* 数据表格 */}
      {showValues && (
        <div className="data-table">
          <div className="table-header">
            <span className="col-name">名称</span>
            <span className="col-value">{yAxisLabel}</span>
            {processedData.some(item => item.category) && (
              <span className="col-category">分类</span>
            )}
          </div>
          <div className="table-body">
            {processedData.map((item, index) => (
              <motion.div
                key={item.name}
                className={`table-row ${selectedItem === index ? 'selected' : ''}`}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                onClick={() => interactive && setSelectedItem(index)}
              >
                <span className="col-name">{item.name}</span>
                <span className="col-value">{item.value.toLocaleString()}</span>
                {processedData.some(item => item.category) && (
                  <span className="col-category">{item.category || '-'}</span>
                )}
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* 统计摘要 */}
      <div className="chart-summary">
        <div className="summary-grid">
          <div className="summary-item">
            <span className="summary-label">总计项目</span>
            <span className="summary-value">{processedData.length}</span>
          </div>
          <div className="summary-item">
            <span className="summary-label">最大值</span>
            <span className="summary-value">{Math.max(...processedData.map(d => d.value)).toLocaleString()}</span>
          </div>
          <div className="summary-item">
            <span className="summary-label">最小值</span>
            <span className="summary-value">{Math.min(...processedData.map(d => d.value)).toLocaleString()}</span>
          </div>
          <div className="summary-item">
            <span className="summary-label">平均值</span>
            <span className="summary-value">
              {(processedData.reduce((sum, d) => sum + d.value, 0) / processedData.length).toFixed(2)}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ComparisonChart;
