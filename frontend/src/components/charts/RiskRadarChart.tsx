import React, { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  Chart as ChartJS,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from 'chart.js';
import { Radar } from 'react-chartjs-2';
import { chartColors, defaultChartOptions, createGradient } from '../../utils/chartConfig';

// 注册Chart.js组件
ChartJS.register(
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend
);

interface RiskFactor {
  factor: string;
  level: 'low' | 'medium' | 'high';
  score: number;
  description: string;
}

interface RiskRadarChartProps {
  riskFactors: RiskFactor[];
  overallRisk?: 'low' | 'medium' | 'high';
  riskScore?: number;
  chartType?: 'radar' | 'polar' | 'doughnut'; // 新增图表类型
  size?: 'small' | 'medium' | 'large'; // 尺寸选项
  showAnimation?: boolean; // 是否显示动画
  interactive?: boolean; // 是否支持交互
}

const RiskRadarChart: React.FC<RiskRadarChartProps> = ({
  riskFactors,
  overallRisk = 'medium',
  riskScore,
  chartType = 'radar',
  size = 'medium',
  showAnimation = true,
  interactive = false}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const chartRef = useRef<any>(null);

  // 获取尺寸配置
  const getSizeConfig = () => {
    switch (size) {
      case 'small':
        return { width: 250, height: 250 };
      case 'large':
        return { width: 400, height: 400 };
      case 'medium':
      default:
        return { width: 300, height: 300 };
    }
  };

  const sizeConfig = getSizeConfig();

  // 准备Chart.js数据
  const prepareChartData = () => {
    const labels = riskFactors.map(factor => factor.factor);
    const data = riskFactors.map(factor => factor.score);
    const backgroundColors = riskFactors.map(factor => {
      switch (factor.level) {
        case 'low': return chartColors.risk.low;
        case 'high': return chartColors.risk.high;
        case 'medium':
        default: return chartColors.risk.medium;
      }
    });

    return {
      labels,
      datasets: [{
        label: '风险评分',
        data,
        backgroundColor: backgroundColors.map(color => `${color}20`),
        borderColor: backgroundColors,
        borderWidth: 2,
        pointBackgroundColor: backgroundColors,
        pointBorderColor: '#ffffff',
        pointBorderWidth: 2,
        pointRadius: 6,
        pointHoverRadius: 8,
        fill: true,
      }]
    };
  };

  // Chart.js选项配置
  const getChartOptions = () => {
    return {
      responsive: false,
      maintainAspectRatio: false,
      plugins: {
        ...defaultChartOptions.plugins,
        legend: {
          display: false,
        },
        tooltip: {
          ...defaultChartOptions.plugins.tooltip,
          callbacks: {
            title: (context: any) => {
              return context[0].label;
            },
            label: (context: any) => {
              const factor = riskFactors[context.dataIndex];
              if (!factor) return ['数据不可用'];
              return [
                `风险评分: ${factor.score.toFixed(1)}/3.0`,
                `风险等级: ${factor.level === 'low' ? '低' : factor.level === 'high' ? '高' : '中'}`,
                `描述: ${factor.description}`
              ];
            }
          }
        }
      },
      scales: {
        r: {
          beginAtZero: true,
          max: 3,
          min: 0,
          stepSize: 1,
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
            stepSize: 1,
            callback: function(value: any) {
              return value;
            }
          },
          angleLines: {
            color: 'rgba(255, 255, 255, 0.3)',
            lineWidth: 1,
          }
        }
      },
      animation: showAnimation ? {
        duration: 1000,
        easing: 'easeInOutQuart',
      } : false as any,
      interaction: {
        intersect: false,
        mode: 'point' as const,
      }
    };
  };


  // 获取整体风险配置
  const getOverallRiskConfig = (level: string) => {
    switch (level) {
      case 'low':
        return {
          icon: '🟢',
          label: '低风险',
          color: '#10b981',
          bgColor: 'rgba(16, 185, 129, 0.1)'
        };
      case 'high':
        return {
          icon: '🔴',
          label: '高风险',
          color: '#ef4444',
          bgColor: 'rgba(239, 68, 68, 0.1)'
        };
      case 'medium':
      default:
        return {
          icon: '🟡',
          label: '中等风险',
          color: '#f59e0b',
          bgColor: 'rgba(245, 158, 11, 0.1)'
        };
    }
  };

  const riskConfig = getOverallRiskConfig(overallRisk);

  return (
    <div className="risk-radar-chart">
      <div className="chart-header">
        <h4>🎯 风险评估雷达图</h4>
        <div className="overall-risk">
          <span className="risk-icon">{riskConfig.icon}</span>
          <span 
            className="risk-label"
            style={{ color: riskConfig.color }}
          >
            {riskConfig.label}
          </span>
          {riskScore && (
            <span className="risk-score">
              ({riskScore.toFixed(1)}分)
            </span>
          )}
        </div>
      </div>

      <div className="chart-container" style={{ width: sizeConfig.width, height: sizeConfig.height }}>
        <Radar
          ref={chartRef}
          data={prepareChartData()}
          options={getChartOptions()}
        />
      </div>

      <div className="risk-legend">
        <div className="legend-title">风险等级说明</div>
        <div className="legend-items">
          <div className="legend-item">
            <span className="legend-color low" />
            <span className="legend-label">低风险</span>
          </div>
          <div className="legend-item">
            <span className="legend-color medium" />
            <span className="legend-label">中等风险</span>
          </div>
          <div className="legend-item">
            <span className="legend-color high" />
            <span className="legend-label">高风险</span>
          </div>
        </div>
      </div>

      <div className="risk-factors-detail">
        <h5>📋 风险因素详情</h5>
        <div className="factors-list">
          {riskFactors.map((factor, index) => (
            <motion.div
              key={index}
              className={`factor-item ${factor.level}`}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.1 }}
            >
              <div className="factor-header">
                <span className="factor-name">{factor.factor}</span>
                <span className={`factor-level ${factor.level}`}>
                  {factor.level === 'low' ? '🟢 低' : 
                   factor.level === 'high' ? '🔴 高' : '🟡 中'}
                </span>
              </div>
              <div className="factor-score">
                风险评分: {factor.score.toFixed(1)}/3.0
              </div>
              <div className="factor-description">
                {factor.description}
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default RiskRadarChart;
