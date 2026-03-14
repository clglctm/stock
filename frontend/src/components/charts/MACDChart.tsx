/**
 * MACD图组件 - 独立的MACD指标图表
 * =============================
 * 
 * 功能特性：
 * - DIF线（快线）绘制
 * - DEA线（慢线）绘制
 * - MACD柱状图绘制
 * - 金叉死叉信号标注
 * - 零轴标识
 * - 时间轴同步
 * - 响应式布局
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import React, { useRef, useEffect, useCallback, useState } from 'react';
import './MACDChart.css';

// 数据类型定义
export interface MACDData {
  dif: number[];
  dea: number[];
  histogram: number[];
  dates: string[];
}

export interface TimeAxisState {
  startIndex: number;
  endIndex: number;
  totalDataLength: number;
  visibleDataLength: number;
}

// 组件Props接口
interface MACDChartProps {
  data: MACDData;
  timeAxisState: TimeAxisState;
  stockCode: string;
  stockName: string;
  period: string;
  className?: string;
  height?: number;
  onDataPointClick?: (data: any, index: number) => void;
}

const MACDChart: React.FC<MACDChartProps> = ({
  data,
  timeAxisState,
  stockCode,
  stockName,
  period,
  className = '',
  height = 300,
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

  // 计算MACD范围
  // 计算MACD范围 - 分离DIF/DEA和柱状图范围
  const calculateMACDRange = useCallback(() => {
    if (!data || !timeAxisState) {
      return { 
        difDeaRange: { min: 0, max: 0 },
        histogramRange: { min: 0, max: 0 },
        zeroLineY: dimensions.height * 0.6
      };
    }

    const visibleDIF = data.dif.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleDEA = data.dea.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleHistogram = data.histogram.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    // 计算DIF/DEA范围（用于上半部分线条）
    const difDeaValues = [...visibleDIF, ...visibleDEA]
      .filter(value => value !== null && !isNaN(value));

    let difDeaRange = { min: 0, max: 0 };
    if (difDeaValues.length > 0) {
      const min = Math.min(...difDeaValues);
      const max = Math.max(...difDeaValues);
      const padding = Math.max(Math.abs(max - min) * 0.1, 0.01);
      difDeaRange = {
        min: min - padding,
        max: max + padding
      };
    }

    // 计算柱状图范围（用于下半部分柱状图）
    const histogramValues = visibleHistogram
      .filter(value => value !== null && !isNaN(value));

    let histogramRange = { min: 0, max: 0 };
    if (histogramValues.length > 0) {
      const min = Math.min(...histogramValues);
      const max = Math.max(...histogramValues);
      const padding = Math.max(Math.abs(max - min) * 0.1, 0.01);
      histogramRange = {
        min: min - padding,
        max: max + padding
      };
    }

    return {
      difDeaRange,
      histogramRange,
      zeroLineY: dimensions.height * 0.6 // 60%位置作为0值基准线
    };
  }, [data, timeAxisState, dimensions.height]);

  // 坐标转换函数 - DIF/DEA线，0值与柱状图0轴重合
  const macdValueToY = useCallback((value: number, difDeaRange: { min: number; max: number }) => {
    const zeroLineY = dimensions.height * 0.6; // 0值基准线位置，与柱状图0轴重合
    const lineAreaHeight = dimensions.height * 0.5; // 50%用于DIF/DEA线
    const padding = dimensions.height * 0.1; // 10%顶部边距
    
    if (difDeaRange.max === difDeaRange.min) {
      return zeroLineY; // 如果范围为零，显示在0轴
    }
    
    // 计算0值在范围内的位置
    const range = difDeaRange.max - difDeaRange.min;
    const zeroPosition = -difDeaRange.min / range; // 0值在范围内的相对位置
    
    // 0值对应zeroLineY，其他值按比例计算
    if (value === 0) {
      return zeroLineY;
    } else if (value > 0) {
      // 正值向上
      const positiveRange = difDeaRange.max;
      const normalizedValue = value / positiveRange;
      return zeroLineY - normalizedValue * (zeroLineY - padding);
    } else {
      // 负值向下
      const negativeRange = Math.abs(difDeaRange.min);
      const normalizedValue = Math.abs(value) / negativeRange;
      return zeroLineY + normalizedValue * (dimensions.height * 0.3); // 向下30%的空间
    }
  }, [dimensions.height]);

  // 柱状图坐标转换函数 - 以0值为基准
  const histogramValueToY = useCallback((value: number, histogramRange: { min: number; max: number }) => {
    const histogramAreaHeight = dimensions.height * 0.4; // 40%用于柱状图
    const zeroLineY = dimensions.height * 0.6; // 0值基准线位置
    const maxHeight = histogramAreaHeight * 0.8; // 80%的最大高度，留出边距
    
    if (value >= 0) {
      // 正值向上绘制（从基准线向上）
      if (histogramRange.max <= 0) {
        return zeroLineY; // 如果最大值为0或负数，显示在基准线
      }
      const height = (value / histogramRange.max) * maxHeight;
      return zeroLineY - height;
    } else {
      // 负值向下绘制（从基准线向下）
      if (histogramRange.min >= 0) {
        return zeroLineY; // 如果最小值为0或正数，显示在基准线
      }
      const height = (Math.abs(value) / Math.abs(histogramRange.min)) * maxHeight;
      return zeroLineY + height;
    }
  }, [dimensions.height]);

  const indexToX = useCallback((index: number) => {
    const chartWidth = dimensions.width - 60;
    const padding = 30;
    const barWidth = chartWidth / timeAxisState.visibleDataLength;
    return padding + (index - timeAxisState.startIndex) * barWidth + barWidth / 2;
  }, [dimensions.width, timeAxisState]);

  // 绘制网格 - 适应新的坐标系统
  const drawGrid = useCallback((ctx: CanvasRenderingContext2D, macdRanges: { difDeaRange: { min: number; max: number }, histogramRange: { min: number; max: number }, zeroLineY: number }) => {
    ctx.strokeStyle = '#333';
    ctx.lineWidth = 1;

    // DIF/DEA区域的水平网格线（上半部分）
    const lineAreaHeight = dimensions.height * 0.6;
    const padding = dimensions.height * 0.1;
    const gridLines = 4;

    for (let i = 0; i <= gridLines; i++) {
      const y = padding + (lineAreaHeight / gridLines) * i;
      ctx.beginPath();
      ctx.moveTo(30, y);
      ctx.lineTo(dimensions.width - 30, y);
      ctx.stroke();
    }

    // 柱状图区域的水平网格线（下半部分）
    const histogramAreaHeight = dimensions.height * 0.4;
    const histogramStartY = macdRanges.zeroLineY;
    const histogramGridLines = 2;

    for (let i = 0; i <= histogramGridLines; i++) {
      const y = histogramStartY + (histogramAreaHeight / histogramGridLines) * i;
      ctx.beginPath();
      ctx.moveTo(30, y);
      ctx.lineTo(dimensions.width - 30, y);
      ctx.stroke();
    }

    // 垂直网格线
    const chartWidth = dimensions.width - 60;
    const verticalLines = Math.min(10, timeAxisState.visibleDataLength);

    for (let i = 0; i <= verticalLines; i++) {
      const x = 30 + (chartWidth / verticalLines) * i;
      ctx.beginPath();
      ctx.moveTo(x, padding);
      ctx.lineTo(x, dimensions.height - padding);
      ctx.stroke();
    }
  }, [dimensions, timeAxisState]);

  // 绘制DIF和DEA线 - 确保完整绘制
  const drawMACDLines = useCallback((ctx: CanvasRenderingContext2D, macdRanges: { difDeaRange: { min: number; max: number }, histogramRange: { min: number; max: number }, zeroLineY: number }) => {
    if (!data || !timeAxisState) return;

    const visibleDIF = data.dif.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleDEA = data.dea.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    // 绘制DIF线（快线）
    ctx.strokeStyle = '#FF1744'; // 红色
    ctx.lineWidth = 2;
    ctx.beginPath();

    let firstPoint = true;
    visibleDIF.forEach((value, index) => {
      if (value !== null && !isNaN(value)) {
        const x = indexToX(timeAxisState.startIndex + index);
        const y = macdValueToY(value, macdRanges.difDeaRange);
        
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
      }
    });

    ctx.stroke();

    // 绘制DEA线（慢线）
    ctx.strokeStyle = '#00C853'; // 绿色
    ctx.lineWidth = 2;
    ctx.beginPath();

    firstPoint = true;
    visibleDEA.forEach((value, index) => {
      if (value !== null && !isNaN(value)) {
        const x = indexToX(timeAxisState.startIndex + index);
        const y = macdValueToY(value, macdRanges.difDeaRange);
        
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
      }
    });

    ctx.stroke();
  }, [data, timeAxisState, indexToX, macdValueToY]);

  // 绘制MACD柱状图 - 以0值为基准
  const drawMACDHistogram = useCallback((ctx: CanvasRenderingContext2D, macdRanges: { difDeaRange: { min: number; max: number }, histogramRange: { min: number; max: number }, zeroLineY: number }) => {
    if (!data || !timeAxisState) return;

    const visibleHistogram = data.histogram.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const chartWidth = dimensions.width - 60;
    const barWidth = chartWidth / timeAxisState.visibleDataLength * 0.8;

    visibleHistogram.forEach((value, index) => {
      if (value !== null && !isNaN(value)) {
        const x = indexToX(timeAxisState.startIndex + index);
        const y = histogramValueToY(value, macdRanges.histogramRange);
        const zeroY = macdRanges.zeroLineY;

        // 确定颜色：红色表示正值，绿色表示负值
        const color = value >= 0 ? '#FF1744' : '#00C853';
        ctx.fillStyle = color;

        // 绘制柱状图：从基准线到计算出的Y位置
        if (value >= 0) {
          // 正值：从基准线向上绘制
          ctx.fillRect(x - barWidth / 2, y, barWidth, zeroY - y);
        } else {
          // 负值：从基准线向下绘制
          ctx.fillRect(x - barWidth / 2, zeroY, barWidth, y - zeroY);
        }
      }
    });
  }, [data, timeAxisState, indexToX, histogramValueToY, dimensions]);

  // 绘制0值基准线
  const drawZeroLine = useCallback((ctx: CanvasRenderingContext2D, zeroLineY: number) => {
    ctx.strokeStyle = '#FFFFFF'; // 白色
    ctx.lineWidth = 2;
    ctx.setLineDash([5, 5]); // 虚线样式
    
    ctx.beginPath();
    ctx.moveTo(30, zeroLineY);
    ctx.lineTo(dimensions.width - 30, zeroLineY);
    ctx.stroke();
    
    ctx.setLineDash([]); // 重置线条样式
  }, [dimensions.width]);

  // 检测金叉死叉信号
  const detectCrossSignals = useCallback(() => {
    if (!data || !timeAxisState) return [];

    const signals = [];
    const visibleDIF = data.dif.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleDEA = data.dea.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    for (let i = 1; i < visibleDIF.length; i++) {
      const prevDIF = visibleDIF[i - 1];
      const currDIF = visibleDIF[i];
      const prevDEA = visibleDEA[i - 1];
      const currDEA = visibleDEA[i];

      if (prevDIF === null || currDIF === null || prevDEA === null || currDEA === null) {
        continue;
      }

      // 金叉：DIF从下向上穿越DEA
      if (prevDIF <= prevDEA && currDIF > currDEA) {
        signals.push({
          type: 'golden_cross',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: macdValueToY(currDIF, calculateMACDRange().difDeaRange),
          color: '#FF1744'
        });
      }

      // 死叉：DIF从上向下穿越DEA
      if (prevDIF >= prevDEA && currDIF < currDEA) {
        signals.push({
          type: 'death_cross',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: macdValueToY(currDIF, calculateMACDRange().difDeaRange),
          color: '#00C853'
        });
      }
    }

    return signals;
  }, [data, timeAxisState, indexToX, macdValueToY]);

  // 绘制信号标记
  const drawSignals = useCallback((ctx: CanvasRenderingContext2D) => {
    const signals = detectCrossSignals();
    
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
      const label = signal.type === 'golden_cross' ? '金叉' : '死叉';
      ctx.fillText(label, signal.x, signal.y - 8);
    });
  }, [detectCrossSignals]);

  // 绘制标签 - 突出显示0值标签
  const drawLabels = useCallback((ctx: CanvasRenderingContext2D, macdRanges: { difDeaRange: { min: number; max: number }, histogramRange: { min: number; max: number }, zeroLineY: number }) => {
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';

    // DIF/DEA值标签（上半部分）
    const lineAreaHeight = dimensions.height * 0.6;
    const padding = dimensions.height * 0.1;
    const gridLines = 4;

    for (let i = 0; i <= gridLines; i++) {
      const value = macdRanges.difDeaRange.min + (macdRanges.difDeaRange.max - macdRanges.difDeaRange.min) * (1 - i / gridLines);
      const y = padding + (lineAreaHeight / gridLines) * i;
      
      ctx.fillText(value.toFixed(3), 25, y + 4);
    }

    // 柱状图值标签（下半部分）
    const histogramAreaHeight = dimensions.height * 0.4;
    const histogramGridLines = 2;

    for (let i = 0; i <= histogramGridLines; i++) {
      const value = macdRanges.histogramRange.min + (macdRanges.histogramRange.max - macdRanges.histogramRange.min) * (1 - i / histogramGridLines);
      const y = macdRanges.zeroLineY + (histogramAreaHeight / histogramGridLines) * i;
      
      // 突出显示0值标签
      if (Math.abs(value) < 0.001) {
        ctx.fillStyle = '#FFFFFF'; // 白色突出显示0值
        ctx.font = 'bold 12px Arial';
      } else {
        ctx.fillStyle = '#888';
        ctx.font = '12px Arial';
      }
      
      ctx.fillText(value.toFixed(3), 25, y + 4);
    }

    // 日期标签
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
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
  const drawHoverInfo = useCallback((ctx: CanvasRenderingContext2D, macdRanges: { difDeaRange: { min: number; max: number }, histogramRange: { min: number; max: number }, zeroLineY: number }) => {
    if (!mousePosition) return;

    const x = mousePosition.x;
    const y = mousePosition.y;

    // 绘制十字线
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 1;
    ctx.setLineDash([5, 5]);
    
    // 垂直线 - 从顶部到底部，跟随鼠标X坐标
    ctx.beginPath();
    ctx.moveTo(x, dimensions.height * 0.1);
    ctx.lineTo(x, dimensions.height * 0.9);
    ctx.stroke();

    // 水平线 - 从左到右，跟随鼠标Y坐标
    ctx.beginPath();
    ctx.moveTo(30, y);
    ctx.lineTo(dimensions.width - 30, y);
    ctx.stroke();

    ctx.setLineDash([]);

    // 绘制信息框 - 只在有效数据点时显示
    if (hoveredIndex !== null) {
      const difValue = data.dif[hoveredIndex];
      const deaValue = data.dea[hoveredIndex];
      const histogramValue = data.histogram[hoveredIndex];

      if (difValue !== null && deaValue !== null && histogramValue !== null) {
        const info = [
          `日期: ${data.dates[hoveredIndex]}`,
          `DIF: ${difValue.toFixed(3)}`,
          `DEA: ${deaValue.toFixed(3)}`,
          `MACD: ${histogramValue.toFixed(3)}`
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
  }, [mousePosition, hoveredIndex, data, dimensions]);

  // 主绘制函数 - 整合所有修改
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
    ctx.fillStyle = '#1a1a2e';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // 计算MACD范围
    const macdRanges = calculateMACDRange();

    // 绘制图表 - 按正确顺序
    drawGrid(ctx, macdRanges);
    drawMACDLines(ctx, macdRanges);
    drawMACDHistogram(ctx, macdRanges);
    drawZeroLine(ctx, macdRanges.zeroLineY); // 在柱状图后绘制0值基准线
    drawSignals(ctx);
    drawLabels(ctx, macdRanges);
    drawHoverInfo(ctx, macdRanges);
  }, [data, timeAxisState, dimensions, calculateMACDRange, drawGrid, drawMACDLines, drawMACDHistogram, drawZeroLine, drawSignals, drawLabels, drawHoverInfo]);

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
        dif: data.dif[hoveredIndex],
        dea: data.dea[hoveredIndex],
        histogram: data.histogram[hoveredIndex]
      };
      onDataPointClick(pointData, hoveredIndex);
    }
  }, [hoveredIndex, data, onDataPointClick]);

  // 监听数据变化重新绘制
  useEffect(() => {
    drawChart();
  }, [drawChart]);

  return (
    <div className={`macd-chart ${className}`} ref={containerRef} style={{ height }}>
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

export default MACDChart;
