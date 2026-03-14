/**
 * BOLL图组件 - 独立的BOLL指标图表
 * ==============================
 * 
 * 功能特性：
 * - 上轨线绘制
 * - 中轨线绘制
 * - 下轨线绘制
 * - K线叠加显示（不包括均线）
 * - BOLL突破信号检测
 * - 时间轴同步
 * - 响应式布局
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import React, { useRef, useEffect, useCallback, useState } from 'react';
import './BOLLChart.css';

// 数据类型定义
export interface BOLLData {
  upper: number[];
  middle: number[];
  lower: number[];
  dates: string[];
}

export interface KlineDataItem {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
  turnover?: number;
}

export interface TimeAxisState {
  startIndex: number;
  endIndex: number;
  totalDataLength: number;
  visibleDataLength: number;
}

// 组件Props接口
interface BOLLChartProps {
  data: BOLLData;
  klineData: KlineDataItem[];
  timeAxisState: TimeAxisState;
  stockCode: string;
  stockName: string;
  period: string;
  className?: string;
  height?: number;
  onDataPointClick?: (data: any, index: number) => void;
}

const BOLLChart: React.FC<BOLLChartProps> = ({
  data,
  klineData,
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

  // 计算价格范围
  const calculatePriceRange = useCallback(() => {
    if (!data || !klineData || !timeAxisState) {
      return { min: 0, max: 0 };
    }

    const visibleKline = klineData.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleUpper = data.upper.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleLower = data.lower.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    let minPrice = Infinity;
    let maxPrice = -Infinity;

    // 计算K线价格范围
    visibleKline.forEach(item => {
      minPrice = Math.min(minPrice, item.low);
      maxPrice = Math.max(maxPrice, item.high);
    });

    // 计算BOLL带价格范围
    [...visibleUpper, ...visibleLower].forEach(value => {
      if (value !== null && !isNaN(value)) {
        minPrice = Math.min(minPrice, value);
        maxPrice = Math.max(maxPrice, value);
      }
    });

    // 添加边距
    const padding = (maxPrice - minPrice) * 0.1;
    return {
      min: minPrice - padding,
      max: maxPrice + padding
    };
  }, [data, klineData, timeAxisState]);

  // 坐标转换函数
  const priceToY = useCallback((price: number, priceRange: { min: number; max: number }) => {
    const chartHeight = dimensions.height - 40; // 留出标签空间
    const padding = 20;
    return padding + chartHeight - ((price - priceRange.min) / (priceRange.max - priceRange.min)) * chartHeight;
  }, [dimensions.height]);

  const indexToX = useCallback((index: number) => {
    const chartWidth = dimensions.width - 60;
    const padding = 30;
    const barWidth = chartWidth / timeAxisState.visibleDataLength;
    return padding + (index - timeAxisState.startIndex) * barWidth + barWidth / 2;
  }, [dimensions.width, timeAxisState]);

  // 绘制网格
  const drawGrid = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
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

    // 垂直网格线
    const verticalLines = Math.min(10, timeAxisState.visibleDataLength);
    for (let i = 0; i <= verticalLines; i++) {
      const x = 30 + (chartWidth / verticalLines) * i;
      ctx.beginPath();
      ctx.moveTo(x, padding);
      ctx.lineTo(x, padding + chartHeight);
      ctx.stroke();
    }
  }, [dimensions, timeAxisState]);

  // 绘制BOLL带
  const drawBOLLBands = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    if (!data || !timeAxisState) return;

    const visibleUpper = data.upper.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleMiddle = data.middle.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleLower = data.lower.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    // 绘制上轨线
    ctx.strokeStyle = '#FF1744'; // 红色
    ctx.lineWidth = 2;
    ctx.beginPath();

    let firstPoint = true;
    visibleUpper.forEach((value, index) => {
      if (value !== null && !isNaN(value)) {
        const x = indexToX(timeAxisState.startIndex + index);
        const y = priceToY(value, priceRange);
        
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
      }
    });

    ctx.stroke();

    // 绘制中轨线
    ctx.strokeStyle = '#2196F3'; // 蓝色
    ctx.lineWidth = 2;
    ctx.beginPath();

    firstPoint = true;
    visibleMiddle.forEach((value, index) => {
      if (value !== null && !isNaN(value)) {
        const x = indexToX(timeAxisState.startIndex + index);
        const y = priceToY(value, priceRange);
        
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
      }
    });

    ctx.stroke();

    // 绘制下轨线
    ctx.strokeStyle = '#00C853'; // 绿色
    ctx.lineWidth = 2;
    ctx.beginPath();

    firstPoint = true;
    visibleLower.forEach((value, index) => {
      if (value !== null && !isNaN(value)) {
        const x = indexToX(timeAxisState.startIndex + index);
        const y = priceToY(value, priceRange);
        
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
      }
    });

    ctx.stroke();

    // 绘制BOLL带填充区域
    ctx.fillStyle = 'rgba(33, 150, 243, 0.1)';
    ctx.beginPath();

    // 上轨到下轨的填充
    for (let i = 0; i < visibleUpper.length; i++) {
      const upperValue = visibleUpper[i];
      const lowerValue = visibleLower[i];
      
      if (upperValue !== null && lowerValue !== null && !isNaN(upperValue) && !isNaN(lowerValue)) {
        const x = indexToX(timeAxisState.startIndex + i);
        const upperY = priceToY(upperValue, priceRange);
        const lowerY = priceToY(lowerValue, priceRange);
        
        if (i === 0) {
          ctx.moveTo(x, upperY);
        } else {
          ctx.lineTo(x, upperY);
        }
      }
    }

    // 下轨线
    for (let i = visibleLower.length - 1; i >= 0; i--) {
      const lowerValue = visibleLower[i];
      
      if (lowerValue !== null && !isNaN(lowerValue)) {
        const x = indexToX(timeAxisState.startIndex + i);
        const lowerY = priceToY(lowerValue, priceRange);
        ctx.lineTo(x, lowerY);
      }
    }

    ctx.closePath();
    ctx.fill();
  }, [data, timeAxisState, indexToX, priceToY]);

  // 绘制K线叠加
  const drawKlineOverlay = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    if (!klineData || !timeAxisState) return;

    const visibleKline = klineData.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const chartWidth = dimensions.width - 60;
    const barWidth = chartWidth / timeAxisState.visibleDataLength * 0.6; // 缩小K线宽度

    visibleKline.forEach((item, index) => {
      const x = indexToX(timeAxisState.startIndex + index);
      const openY = priceToY(item.open, priceRange);
      const closeY = priceToY(item.close, priceRange);
      const highY = priceToY(item.high, priceRange);
      const lowY = priceToY(item.low, priceRange);

      const isUp = item.close >= item.open;
      const color = isUp ? '#FF1744' : '#00C853'; // 红色上涨，绿色下跌

      // 绘制影线
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, highY);
      ctx.lineTo(x, lowY);
      ctx.stroke();

      // 绘制实体
      const bodyHeight = Math.abs(closeY - openY);
      const bodyTop = Math.min(openY, closeY);

      if (isUp) {
        // 上涨：空心矩形
        ctx.strokeStyle = color;
        ctx.strokeRect(x - barWidth / 2, bodyTop, barWidth, bodyHeight);
      } else {
        // 下跌：实心矩形
        ctx.fillStyle = color;
        ctx.fillRect(x - barWidth / 2, bodyTop, barWidth, bodyHeight);
      }
    });
  }, [klineData, timeAxisState, indexToX, priceToY, dimensions]);

  // 检测BOLL信号
  const detectBOLLSignals = useCallback((priceRange: { min: number; max: number }) => {
    if (!data || !klineData || !timeAxisState) return [];

    const signals = [];
    const visibleKline = klineData.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleUpper = data.upper.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const visibleLower = data.lower.slice(timeAxisState.startIndex, timeAxisState.endIndex);

    for (let i = 0; i < visibleKline.length; i++) {
      const kline = visibleKline[i];
      const upper = visibleUpper[i];
      const lower = visibleLower[i];

      if (upper === null || lower === null) continue;

      // 上轨突破信号
      if (kline.high > upper) {
        signals.push({
          type: 'upper_breakout',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: priceToY(kline.high, priceRange),
          color: '#FF1744'
        });
      }

      // 下轨突破信号
      if (kline.low < lower) {
        signals.push({
          type: 'lower_breakout',
          index: timeAxisState.startIndex + i,
          x: indexToX(timeAxisState.startIndex + i),
          y: priceToY(kline.low, priceRange),
          color: '#00C853'
        });
      }

      // 中轨支撑/阻力信号
      const middle = data.middle[i];
      if (middle !== null) {
        if (kline.close > middle && kline.open <= middle) {
          signals.push({
            type: 'middle_support',
            index: timeAxisState.startIndex + i,
            x: indexToX(timeAxisState.startIndex + i),
            y: priceToY(kline.close, priceRange),
            color: '#2196F3'
          });
        }

        if (kline.close < middle && kline.open >= middle) {
          signals.push({
            type: 'middle_resistance',
            index: timeAxisState.startIndex + i,
            x: indexToX(timeAxisState.startIndex + i),
            y: priceToY(kline.close, priceRange),
            color: '#2196F3'
          });
        }
      }
    }

    return signals;
  }, [data, klineData, timeAxisState, indexToX, priceToY]);

  // 绘制信号标记
  const drawSignals = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    const signals = detectBOLLSignals(priceRange);
    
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
        case 'upper_breakout':
          label = '上破';
          break;
        case 'lower_breakout':
          label = '下破';
          break;
        case 'middle_support':
          label = '支撑';
          break;
        case 'middle_resistance':
          label = '阻力';
          break;
      }
      
      ctx.fillText(label, signal.x, signal.y - 8);
    });
  }, [detectBOLLSignals]);

  // 绘制标签
  const drawLabels = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';

    // 价格标签
    const chartHeight = dimensions.height - 40;
    const padding = 20;
    const gridLines = 5;

    for (let i = 0; i <= gridLines; i++) {
      const price = priceRange.min + (priceRange.max - priceRange.min) * (1 - i / gridLines);
      const y = padding + (chartHeight / gridLines) * i;
      
      ctx.fillText(price.toFixed(2), 25, y + 4);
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
  const drawHoverInfo = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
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
      const kline = klineData[hoveredIndex];
      const upper = data.upper[hoveredIndex];
      const middle = data.middle[hoveredIndex];
      const lower = data.lower[hoveredIndex];

      if (kline && upper !== null && middle !== null && lower !== null) {
        const info = [
          `日期: ${data.dates[hoveredIndex]}`,
          `收盘: ${kline.close.toFixed(2)}`,
          `上轨: ${upper.toFixed(2)}`,
          `中轨: ${middle.toFixed(2)}`,
          `下轨: ${lower.toFixed(2)}`
        ];

        const boxWidth = 140;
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
  }, [mousePosition, hoveredIndex, klineData, data, indexToX, priceToY, dimensions]);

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
    ctx.fillStyle = '#2e2e1a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // 计算价格范围
    const priceRange = calculatePriceRange();

    // 绘制图表
    drawGrid(ctx, priceRange);
    drawBOLLBands(ctx, priceRange);
    drawKlineOverlay(ctx, priceRange);
    drawSignals(ctx, priceRange);
    drawLabels(ctx, priceRange);
    drawHoverInfo(ctx, priceRange);
  }, [data, timeAxisState, dimensions, calculatePriceRange, drawGrid, drawBOLLBands, drawKlineOverlay, drawSignals, drawLabels, drawHoverInfo]);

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
        kline: klineData[hoveredIndex],
        upper: data.upper[hoveredIndex],
        middle: data.middle[hoveredIndex],
        lower: data.lower[hoveredIndex]
      };
      onDataPointClick(pointData, hoveredIndex);
    }
  }, [hoveredIndex, data, klineData, onDataPointClick]);

  // 监听数据变化重新绘制
  useEffect(() => {
    drawChart();
  }, [drawChart]);

  return (
    <div className={`boll-chart ${className}`} ref={containerRef} style={{ height }}>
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

export default BOLLChart;