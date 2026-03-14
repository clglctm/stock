/**
 * RSI图组件 - 独立的RSI指标图表
 * ===========================
 * 
 * 功能特性：
 * - 6日RSI线绘制
 * - 12日RSI线绘制
 * - 24日RSI线绘制
 * - 超买超卖区域标识
 * - RSI信号检测
 * - 时间轴同步
 * - 响应式布局
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import React, { useRef, useEffect, useCallback, useState } from 'react';
import './RSIChart.css';

// 数据类型定义
export interface RSIData {
  rsi6: number[];
  rsi12: number[];
  rsi24: number[];
  dates: string[];
}

export interface TimeAxisState {
  startIndex: number;
  endIndex: number;
  totalDataLength: number;
  visibleDataLength: number;
}

// 组件Props接口
interface RSIChartProps {
  data: RSIData;
  timeAxisState: TimeAxisState;
  stockCode: string;
  stockName: string;
  period: string;
  className?: string;
  height?: number;
  onDataPointClick?: (data: any, index: number) => void;
}

const RSIChart: React.FC<RSIChartProps> = ({
  data,
  timeAxisState,
  stockCode,
  stockName,
  period,
  className = '',
  height = 250,
  onDataPointClick
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });
  const [mousePosition, setMousePosition] = useState<{ x: number; y: number } | null>(null);
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);

  // 计算图表尺寸
  useEffect(() => {
    const updateDimensions = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        setDimensions({ width: rect.width, height: rect.height });
      }
    };

    updateDimensions();
    window.addEventListener('resize', updateDimensions);
    return () => window.removeEventListener('resize', updateDimensions);
  }, []);

  // 坐标转换函数
  const rsiValueToY = useCallback((value: number) => {
    const chartHeight = dimensions.height - 40; // 留出标签空间
    const padding = 20;
    return padding + chartHeight - (value / 100) * chartHeight;
  }, [dimensions.height]);

  const indexToX = useCallback((index: number) => {
    const chartWidth = dimensions.width - 60;
    const padding = 30;
    const barWidth = chartWidth / timeAxisState.visibleDataLength;
    return padding + (index - timeAxisState.startIndex) * barWidth + barWidth / 2;
  }, [dimensions.width, timeAxisState]);

  // 绘制网格
  const drawGrid = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.strokeStyle = '#333';
    ctx.lineWidth = 1;

    const chartHeight = dimensions.height - 40;
    const padding = 20;
    const chartWidth = dimensions.width - 60;

    // 水平网格线
    const gridLines = 5;
    for (let i = 0; i <= gridLines; i++) {
      const y = padding + (chartHeight / gridLines) * i;
      ctx.beginPath();
      ctx.moveTo(30, y);
      ctx.lineTo(dimensions.width - 30, y);
      ctx.stroke();
    }

    // RSI关键水平线
    const keyLevels = [20, 50, 80];
    keyLevels.forEach(level => {
      const y = rsiValueToY(level);
      ctx.strokeStyle = level === 50 ? '#666' : '#555';
      ctx.lineWidth = level === 50 ? 2 : 1;
      ctx.beginPath();
      ctx.moveTo(30, y);
      ctx.lineTo(dimensions.width - 30, y);
      ctx.stroke();
    });

    // 垂直网格线
    const verticalLines = Math.min(10, timeAxisState.visibleDataLength);
    for (let i = 0; i <= verticalLines; i++) {
      const x = 30 + (chartWidth / verticalLines) * i;
      ctx.beginPath();
      ctx.moveTo(x, padding);
      ctx.lineTo(x, padding + chartHeight);
      ctx.stroke();
    }
  }, [dimensions, timeAxisState, rsiValueToY]);

  // 绘制超买超卖区域
  const drawOverboughtOversoldZones = useCallback((ctx: CanvasRenderingContext2D) => {
    const chartHeight = dimensions.height - 40;
    const padding = 20;
    const chartWidth = dimensions.width - 60;

    // 超买区域 (80-100)
    ctx.fillStyle = 'rgba(255, 23, 68, 0.1)';
    ctx.fillRect(30, padding, chartWidth, (chartHeight * 0.2));

    // 超卖区域 (0-20)
    ctx.fillStyle = 'rgba(0, 200, 83, 0.1)';
    ctx.fillRect(30, padding + (chartHeight * 0.8), chartWidth, (chartHeight * 0.2));

    // 区域标签
    ctx.fillStyle = '#FF1744';
    ctx.font = '10px Arial';
    ctx.textAlign = 'left';
    ctx.fillText('超买区', 35, padding + 15);

    ctx.fillStyle = '#00C853';
    ctx.fillText('超卖区', 35, padding + chartHeight - 5);
  }, [dimensions]);

  // 绘制RSI线
  const drawRSILines = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!data || !timeAxisState) return;

    const rsiConfigs = [
      { data: data.rsi6, color: '#FF1744', label: 'RSI6' },
      { data: data.rsi12, color: '#00C853', label: 'RSI12' },
      { data: data.rsi24, color: '#2196F3', label: 'RSI24' }
    ];

    rsiConfigs.forEach(({ data: rsiData, color }) => {
      const visibleRSI = rsiData.slice(timeAxisState.startIndex, timeAxisState.endIndex);
      
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();

      let firstPoint = true;
      visibleRSI.forEach((value, index) => {
        if (value !== null && !isNaN(value)) {
          const x = indexToX(timeAxisState.startIndex + index);
          const y = rsiValueToY(value);
          
          if (firstPoint) {
            ctx.moveTo(x, y);
            firstPoint = false;
          } else {
            ctx.lineTo(x, y);
          }
        }
      });

      ctx.stroke();
    });
  }, [data, timeAxisState, indexToX, rsiValueToY]);

  // 检测RSI信号
  const detectRSISignals = useCallback(() => {
    if (!data || !timeAxisState) return [];

    const signals = [];
    const visibleRSI6 = data.rsi6.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleRSI12 = data.rsi12.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleRSI24 = data.rsi24.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    for (let i = 1; i < visibleRSI6.length; i++) {
      const rsi6 = visibleRSI6[i];
      const rsi12 = visibleRSI12[i];
      const rsi24 = visibleRSI24[i];

      if (rsi6 === null || rsi12 === null || rsi24 === null) continue;

      // 超买信号
      if (rsi6 >= 80 && rsi12 >= 80) {
        signals.push({
          type: 'overbought',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: rsiValueToY(rsi6),
          color: '#FF1744',
          strength: rsi6 >= 90 ? 'strong' : 'medium'
        });
      }

      // 超卖信号
      if (rsi6 <= 20 && rsi12 <= 20) {
        signals.push({
          type: 'oversold',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: rsiValueToY(rsi6),
          color: '#00C853',
          strength: rsi6 <= 10 ? 'strong' : 'medium'
        });
      }

      // 金叉信号（RSI6上穿RSI12）
      if (i > 0) {
        const prevRSI6 = visibleRSI6[i - 1];
        const prevRSI12 = visibleRSI12[i - 1];
        
        if (prevRSI6 !== null && prevRSI12 !== null) {
          if (prevRSI6 <= prevRSI12 && rsi6 > rsi12) {
            signals.push({
              type: 'golden_cross',
              index: timeAxisState.startIndex + i,
              x: indexToX(timeAxisState.startIndex + i),
              y: rsiValueToY(rsi6),
              color: '#FF1744'
            });
          }

          // 死叉信号（RSI6下穿RSI12）
          if (prevRSI6 >= prevRSI12 && rsi6 < rsi12) {
            signals.push({
              type: 'death_cross',
              index: timeAxisState.startIndex + i,
              x: indexToX(timeAxisState.startIndex + i),
              y: rsiValueToY(rsi6),
              color: '#00C853'
            });
          }
        }
      }
    }

    return signals;
  }, [data, timeAxisState, indexToX, rsiValueToY]);

  // 绘制信号标记
  const drawSignals = useCallback((ctx: CanvasRenderingContext2D) => {
    const signals = detectRSISignals();
    
    signals.forEach(signal => {
      // 绘制信号点
      ctx.fillStyle = signal.color;
      ctx.beginPath();
      ctx.arc(signal.x, signal.y, 4, 0, 2 * Math.PI);
      ctx.fill();

      // 绘制信号标签
      ctx.fillStyle = signal.color;
      ctx.font = '10px Arial';
      ctx.textAlign = 'center';
      
      let label = '';
      switch (signal.type) {
        case 'overbought':
          label = '超买';
          break;
        case 'oversold':
          label = '超卖';
          break;
        case 'golden_cross':
          label = '金叉';
          break;
        case 'death_cross':
          label = '死叉';
          break;
      }
      
      ctx.fillText(label, signal.x, signal.y - 8);
    });
  }, [detectRSISignals]);

  // 绘制标签
  const drawLabels = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';

    // RSI值标签
    const chartHeight = dimensions.height - 40;
    const padding = 20;
    const gridLines = 5;

    for (let i = 0; i <= gridLines; i++) {
      const value = (100 / gridLines) * (gridLines - i);
      const y = padding + (chartHeight / gridLines) * i;
      
      ctx.fillText(value.toFixed(0), 25, y + 4);
    }

    // 日期标签
    ctx.textAlign = 'center';
    const chartWidth = dimensions.width - 60;
    const labelCount = Math.min(5, timeAxisState.visibleDataLength);
    const step = Math.floor(timeAxisState.visibleDataLength / labelCount);

    for (let i = 0; i <= labelCount; i++) {
      const index = timeAxisState.startIndex + i * step;
      if (index < data.dates.length) {
        const x = indexToX(index);
        const dateStr = new Date(data.dates[index]).toLocaleDateString('zh-CN', { 
          month: 'short', 
          day: 'numeric' 
        });
        
        ctx.fillText(dateStr, x, dimensions.height - 5);
      }
    }
  }, [dimensions, timeAxisState, data, indexToX]);

  // 绘制悬停信息
  const drawHoverInfo = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!mousePosition) return;

    const x = mousePosition.x;
    const y = mousePosition.y;

    // 绘制十字线
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 1;
    ctx.setLineDash([5, 5]);
    
    // 垂直线 - 从顶部到底部，跟随鼠标X坐标
    ctx.beginPath();
    ctx.moveTo(x, 20);
    ctx.lineTo(x, dimensions.height - 20);
    ctx.stroke();

    // 水平线 - 从左到右，跟随鼠标Y坐标
    ctx.beginPath();
    ctx.moveTo(30, y);
    ctx.lineTo(dimensions.width - 30, y);
    ctx.stroke();

    ctx.setLineDash([]);

    // 绘制信息框 - 只在有效数据点时显示
    if (hoveredIndex !== null) {
      const rsi6Value = data.rsi6[hoveredIndex];
      const rsi12Value = data.rsi12[hoveredIndex];
      const rsi24Value = data.rsi24[hoveredIndex];

      if (rsi6Value !== null && rsi12Value !== null && rsi24Value !== null) {
        const info = [
          `日期: ${data.dates[hoveredIndex]}`,
          `RSI6: ${rsi6Value.toFixed(2)}`,
          `RSI12: ${rsi12Value.toFixed(2)}`,
          `RSI24: ${rsi24Value.toFixed(2)}`
        ];

        const boxWidth = 120;
        const boxHeight = info.length * 20 + 10;
        const boxX = Math.min(x + 10, dimensions.width - boxWidth - 10);
        const boxY = Math.max(y - boxHeight / 2, 10);

        // 背景
        ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
        ctx.fillRect(boxX, boxY, boxWidth, boxHeight);

        // 文字
        ctx.fillStyle = '#fff';
        ctx.font = '12px Arial';
        ctx.textAlign = 'left';

        info.forEach((text, index) => {
          ctx.fillText(text, boxX + 5, boxY + 20 + index * 20);
        });
      }
    }
  }, [mousePosition, hoveredIndex, data, indexToX, rsiValueToY, dimensions]);

  // 主绘制函数
  const drawChart = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || !data || !data.dates || data.dates.length === 0 || !timeAxisState) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // 设置画布尺寸
    canvas.width = dimensions.width;
    canvas.height = dimensions.height;

    // 清空画布
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 设置背景
    ctx.fillStyle = '#2e1a1a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // 绘制图表
    drawGrid(ctx);
    drawOverboughtOversoldZones(ctx);
    drawRSILines(ctx);
    drawSignals(ctx);
    drawLabels(ctx);
    drawHoverInfo(ctx);
  }, [data, timeAxisState, dimensions, drawGrid, drawOverboughtOversoldZones, drawRSILines, drawSignals, drawLabels, drawHoverInfo]);

  // 鼠标事件处理
  const handleMouseMove = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!timeAxisState) return;

    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;

    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    setMousePosition({ x, y });

    // 计算悬停的数据点
    const chartWidth = dimensions.width - 60;
    const barWidth = chartWidth / timeAxisState.visibleDataLength;
    const index = Math.floor((x - 30) / barWidth) + timeAxisState.startIndex;

    if (index >= timeAxisState.startIndex && index < timeAxisState.endIndex && index < data.dates.length) {
      setHoveredIndex(index);
    } else {
      setHoveredIndex(null);
    }
  }, [timeAxisState, dimensions, data]);

  const handleMouseLeave = useCallback(() => {
    setMousePosition(null);
    setHoveredIndex(null);
  }, []);

  const handleClick = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (hoveredIndex !== null && onDataPointClick) {
      const pointData = {
        date: data.dates[hoveredIndex],
        rsi6: data.rsi6[hoveredIndex],
        rsi12: data.rsi12[hoveredIndex],
        rsi24: data.rsi24[hoveredIndex]
      };
      onDataPointClick(pointData, hoveredIndex);
    }
  }, [hoveredIndex, data, onDataPointClick]);

  // 监听数据变化重新绘制
  useEffect(() => {
    drawChart();
  }, [drawChart]);

  return (
    <div className={`rsi-chart ${className}`} ref={containerRef} style={{ height }}>
      <canvas
        ref={canvasRef}
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        onClick={handleClick}
        style={{ width: '100%', height: '100%' }}
      />
    </div>
  );
};

export default RSIChart;
