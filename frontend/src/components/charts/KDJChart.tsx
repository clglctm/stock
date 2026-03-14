/**
 * KDJ图组件 - 独立的KDJ指标图表
 * ===========================
 * 
 * 功能特性：
 * - K值线绘制
 * - D值线绘制
 * - J值线绘制
 * - 金叉死叉信号标注
 * - 超买超卖区域标识
 * - 时间轴同步
 * - 响应式布局
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import React, { useRef, useEffect, useCallback, useState } from 'react';
import './KDJChart.css';

// 数据类型定义
export interface KDJData {
  k: number[];
  d: number[];
  j: number[];
  dates: string[];
}

export interface TimeAxisState {
  startIndex: number;
  endIndex: number;
  totalDataLength: number;
  visibleDataLength: number;
}

// 组件Props接口
interface KDJChartProps {
  data: KDJData;
  timeAxisState: TimeAxisState;
  stockCode: string;
  stockName: string;
  period: string;
  className?: string;
  height?: number;
  onDataPointClick?: (data: any, index: number) => void;
}

const KDJChart: React.FC<KDJChartProps> = ({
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
  const kdjValueToY = useCallback((value: number) => {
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

    // KDJ关键水平线
    const keyLevels = [20, 50, 80];
    keyLevels.forEach(level => {
      const y = kdjValueToY(level);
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
  }, [dimensions, timeAxisState, kdjValueToY]);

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

  // 绘制KDJ线
  const drawKDJLines = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!data || !timeAxisState) return;

    const kdjConfigs = [
      { data: data.k, color: '#FF1744', label: 'K' },
      { data: data.d, color: '#00C853', label: 'D' },
      { data: data.j, color: '#2196F3', label: 'J' }
    ];

    kdjConfigs.forEach(({ data: kdjData, color }) => {
      const visibleKDJ = kdjData.slice(timeAxisState.startIndex, timeAxisState.endIndex);
      
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();

      let firstPoint = true;
      visibleKDJ.forEach((value, index) => {
        if (value !== null && !isNaN(value)) {
          const x = indexToX(timeAxisState.startIndex + index);
          const y = kdjValueToY(value);
          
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
  }, [data, timeAxisState, indexToX, kdjValueToY]);

  // 检测KDJ金叉死叉信号
  const detectKDJCrossSignals = useCallback(() => {
    if (!data || !timeAxisState) return [];

    const signals = [];
    const visibleK = data.k.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleD = data.d.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleJ = data.j.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    for (let i = 1; i < visibleK.length; i++) {
      const k = visibleK[i];
      const d = visibleD[i];
      const j = visibleJ[i];

      if (k === null || d === null || j === null) continue;

      // 金叉：K上穿D
      if (i > 0) {
        const prevK = visibleK[i - 1];
        const prevD = visibleD[i - 1];
        
        if (prevK !== null && prevD !== null) {
          if (prevK <= prevD && k > d) {
            signals.push({
              type: 'golden_cross',
              index: timeAxisState.startIndex + i,
              x: indexToX(timeAxisState.startIndex + i),
              y: kdjValueToY(k),
              color: '#FF1744',
              strength: k <= 20 && d <= 20 ? 'strong' : 'medium'
            });
          }

          // 死叉：K下穿D
          if (prevK >= prevD && k < d) {
            signals.push({
              type: 'death_cross',
              index: timeAxisState.startIndex + i,
              x: indexToX(timeAxisState.startIndex + i),
              y: kdjValueToY(k),
              color: '#00C853',
              strength: k >= 80 && d >= 80 ? 'strong' : 'medium'
            });
          }
        }
      }

      // 超买信号
      if (k >= 80 && d >= 80) {
        signals.push({
          type: 'overbought',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: kdjValueToY(k),
          color: '#FF1744',
          strength: k >= 90 ? 'strong' : 'medium'
        });
      }

      // 超卖信号
      if (k <= 20 && d <= 20) {
        signals.push({
          type: 'oversold',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: kdjValueToY(k),
          color: '#00C853',
          strength: k <= 10 ? 'strong' : 'medium'
        });
      }

      // J值极端值信号
      if (j >= 100) {
        signals.push({
          type: 'j_extreme_overbought',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: kdjValueToY(j),
          color: '#FF9800'
        });
      }

      if (j <= 0) {
        signals.push({
          type: 'j_extreme_oversold',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: kdjValueToY(j),
          color: '#FF9800'
        });
      }
    }

    return signals;
  }, [data, timeAxisState, indexToX, kdjValueToY]);

  // 绘制信号标记
  const drawSignals = useCallback((ctx: CanvasRenderingContext2D) => {
    const signals = detectKDJCrossSignals();
    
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
        case 'golden_cross':
          label = '金叉';
          break;
        case 'death_cross':
          label = '死叉';
          break;
        case 'overbought':
          label = '超买';
          break;
        case 'oversold':
          label = '超卖';
          break;
        case 'j_extreme_overbought':
          label = 'J超买';
          break;
        case 'j_extreme_oversold':
          label = 'J超卖';
          break;
      }
      
      ctx.fillText(label, signal.x, signal.y - 8);
    });
  }, [detectKDJCrossSignals]);

  // 绘制标签
  const drawLabels = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';

    // KDJ值标签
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
      const kValue = data.k[hoveredIndex];
      const dValue = data.d[hoveredIndex];
      const jValue = data.j[hoveredIndex];

      if (kValue !== null && dValue !== null && jValue !== null) {
        const info = [
          `日期: ${data.dates[hoveredIndex]}`,
          `K: ${kValue.toFixed(2)}`,
          `D: ${dValue.toFixed(2)}`,
          `J: ${jValue.toFixed(2)}`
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
  }, [mousePosition, hoveredIndex, data, indexToX, kdjValueToY, dimensions]);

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
    ctx.fillStyle = '#1a2e1a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // 绘制图表
    drawGrid(ctx);
    drawOverboughtOversoldZones(ctx);
    drawKDJLines(ctx);
    drawSignals(ctx);
    drawLabels(ctx);
    drawHoverInfo(ctx);
  }, [data, timeAxisState, dimensions, drawGrid, drawOverboughtOversoldZones, drawKDJLines, drawSignals, drawLabels, drawHoverInfo]);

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
        k: data.k[hoveredIndex],
        d: data.d[hoveredIndex],
        j: data.j[hoveredIndex]
      };
      onDataPointClick(pointData, hoveredIndex);
    }
  }, [hoveredIndex, data, onDataPointClick]);

  // 监听数据变化重新绘制
  useEffect(() => {
    drawChart();
  }, [drawChart]);

  return (
    <div className={`kdj-chart ${className}`} ref={containerRef} style={{ height }}>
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

export default KDJChart;
