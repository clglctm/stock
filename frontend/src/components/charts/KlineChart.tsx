/**
 * K线图组件 - 独立的K线图渲染
 * ==========================
 * 
 * 功能特性：
 * - 独立的K线图渲染（开盘价、收盘价、最高价、最低价）
 * - MA5、MA10、MA20、MA30移动平均线显示
 * - 成交量副图显示
 * - 买卖信号标注
 * - 时间轴同步
 * - 响应式布局
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import React, { useRef, useEffect, useCallback, useState } from 'react';
import './KlineChart.css';

// 数据类型定义
export interface KlineDataItem {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
  turnover?: number;
}

export interface MovingAverageData {
  ma5: number[];
  ma10: number[];
  ma20: number[];
  ma30: number[];
  dates: string[];
}

export interface TimeAxisState {
  startIndex: number;
  endIndex: number;
  totalDataLength: number;
  visibleDataLength: number;
}

// 组件Props接口
interface KlineChartProps {
  data: KlineDataItem[];
  movingAverages: MovingAverageData;
  timeAxisState: TimeAxisState;
  stockCode: string;
  stockName: string;
  period: string;
  className?: string;
  height?: number;
  onDataPointClick?: (data: KlineDataItem, index: number) => void;
}

const KlineChart: React.FC<KlineChartProps> = ({
  data,
  movingAverages,
  timeAxisState,
  stockCode,
  stockName,
  period,
  className = '',
  height = 500,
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
    if (!data || data.length === 0 || !timeAxisState) {
      return { min: 0, max: 0 };
    }

    const visibleData = data.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    if (visibleData.length === 0) {
      return { min: 0, max: 0 };
    }

    let minPrice = Infinity;
    let maxPrice = -Infinity;

    // 计算K线价格范围
    visibleData.forEach(item => {
      minPrice = Math.min(minPrice, item.low);
      maxPrice = Math.max(maxPrice, item.high);
    });

    // 计算均线价格范围
    const maData = [
      ...movingAverages.ma5.slice(timeAxisState.startIndex, timeAxisState.endIndex),
      ...movingAverages.ma10.slice(timeAxisState.startIndex, timeAxisState.endIndex),
      ...movingAverages.ma20.slice(timeAxisState.startIndex, timeAxisState.endIndex),
      ...movingAverages.ma30.slice(timeAxisState.startIndex, timeAxisState.endIndex)
    ].filter(value => value !== null && !isNaN(value as number));

    maData.forEach(value => {
      minPrice = Math.min(minPrice, value as number);
      maxPrice = Math.max(maxPrice, value as number);
    });

    // 添加边距
    const padding = (maxPrice - minPrice) * 0.1;
    return {
      min: minPrice - padding,
      max: maxPrice + padding
    };
  }, [data, movingAverages, timeAxisState]);

  // 计算成交量范围
  const calculateVolumeRange = useCallback(() => {
    if (!data || data.length === 0 || !timeAxisState) {
      return { min: 0, max: 1 };
    }

    const visibleData = data.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    if (visibleData.length === 0) {
      return { min: 0, max: 1 };
    }

    const volumes = visibleData.map(item => item.volume);
    const maxVolume = Math.max(...volumes);
    const minVolume = Math.min(...volumes);
    
    // 确保有足够的范围来显示成交量
    return {
      min: minVolume,
      max: maxVolume > minVolume ? maxVolume : minVolume + 1
    };
  }, [data, timeAxisState]);

  // 坐标转换函数 - 调整价格区域比例
  const priceToY = useCallback((price: number, priceRange: { min: number; max: number }) => {
    // 根据数据密度和复杂度动态调整K线图区域比例
    const dataCount = data?.length || 0;
    const complexity = Math.min(1, dataCount / 500); // 500个数据点为基准
    
    // 基础比例75%，根据复杂度调整（减少价格区域，为成交量让出空间）
    const baseRatio = 0.75; // 从85%减少到75%
    const adaptiveRatio = baseRatio - (complexity * 0.05); // 最多减少到70%
    const chartHeight = dimensions.height * adaptiveRatio;
    
    const padding = dimensions.height * 0.1;
    return padding + chartHeight - ((price - priceRange.min) / (priceRange.max - priceRange.min)) * chartHeight;
  }, [dimensions.height, data]);

  const volumeToY = useCallback((volume: number, volumeRange: { min: number; max: number }) => {
    const volumeHeight = dimensions.height * 0.25; // 25%用于成交量（调整高度比例）
    const volumeStartY = dimensions.height * 0.75; // K线图占75%
    
    // 防止除零错误
    const range = volumeRange.max - volumeRange.min;
    if (range === 0) {
      return volumeStartY + volumeHeight * 0.5; // 如果范围为零，显示在中间
    }
    
    const normalizedVolume = (volume - volumeRange.min) / range;
    return volumeStartY + volumeHeight - (normalizedVolume * volumeHeight);
  }, [dimensions.height]);

  const indexToX = useCallback((index: number) => {
    const chartWidth = dimensions.width - 60; // 留出标签空间
    const padding = 30;
    const visibleDataLength = timeAxisState ? timeAxisState.endIndex - timeAxisState.startIndex : 1;
    const barWidth = chartWidth / visibleDataLength;
    return padding + (index - timeAxisState.startIndex) * barWidth + barWidth / 2;
  }, [dimensions.width, timeAxisState]);

  // 绘制网格
  const drawGrid = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    ctx.strokeStyle = '#333';
    ctx.lineWidth = 1;

    // 水平网格线
    const chartHeight = dimensions.height * 0.7;
    const padding = dimensions.height * 0.1;
    const gridLines = 5;

    for (let i = 0; i <= gridLines; i++) {
      const y = padding + (chartHeight / gridLines) * i;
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
      ctx.lineTo(x, padding + chartHeight);
      ctx.stroke();
    }
  }, [dimensions, timeAxisState]);

  // 绘制K线
  const drawCandlesticks = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    if (!data || !timeAxisState) return;

    const visibleData = data.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const chartWidth = dimensions.width - 60;
    const barWidth = chartWidth / timeAxisState.visibleDataLength * 0.8;

    visibleData.forEach((item, index) => {
      const x = indexToX(timeAxisState.startIndex + index);
      const openY = priceToY(item.open, priceRange);
      const closeY = priceToY(item.close, priceRange);
      const highY = priceToY(item.high, priceRange);
      const lowY = priceToY(item.low, priceRange);

      const isUp = item.close >= item.open;
      const color = isUp ? '#FF1744' : '#00C853'; // 红色上涨，绿色下跌（符合用户要求）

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
  }, [data, timeAxisState, indexToX, priceToY, dimensions]);

  // 绘制移动平均线
  const drawMovingAverages = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    if (!movingAverages || !timeAxisState) return;

    const maConfigs = [
      { data: movingAverages.ma5, color: '#FFC107', label: 'MA5' },
      { data: movingAverages.ma10, color: '#2196F3', label: 'MA10' },
      { data: movingAverages.ma20, color: '#9C27B0', label: 'MA20' },
      { data: movingAverages.ma30, color: '#FF9800', label: 'MA30' }
    ];

    maConfigs.forEach(({ data: maData, color }) => {
      const visibleMA = maData.slice(timeAxisState.startIndex, timeAxisState.endIndex);
      
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();

      let firstPoint = true;
      visibleMA.forEach((value, index) => {
        if (value !== null && !isNaN(value as number)) {
          const x = indexToX(timeAxisState.startIndex + index);
          const y = priceToY(value as number, priceRange);
          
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
  }, [movingAverages, timeAxisState, indexToX, priceToY]);

  // 绘制成交量 - 扩大成交量区域覆盖黑色区域
  const drawVolume = useCallback((ctx: CanvasRenderingContext2D, volumeRange: { min: number; max: number }) => {
    if (!data || !timeAxisState) return;

    const visibleData = data.slice(timeAxisState.startIndex, timeAxisState.endIndex);
    const chartWidth = dimensions.width - 60;
    const barWidth = chartWidth / visibleData.length * 0.8;
    
    // 扩大成交量区域比例，覆盖黑色区域
    const dataCount = data.length;
    const complexity = Math.min(1, dataCount / 500); // 500个数据点为基准
    
    // 基础比例25%，根据复杂度调整（增加成交量区域）
    const baseVolumeRatio = 0.25; // 从15%增加到25%
    const adaptiveVolumeRatio = baseVolumeRatio + (complexity * 0.05); // 最多增加到30%
    const volumeStartY = dimensions.height * (1 - adaptiveVolumeRatio); // 成交量区域开始位置
    const volumeHeight = dimensions.height * adaptiveVolumeRatio; // 成交量区域高度
    const volumeBottomY = dimensions.height; // 成交量区域底部

    visibleData.forEach((item, index) => {
      const x = indexToX(timeAxisState.startIndex + index);
      
      // 计算成交量柱状图的高度
      const range = volumeRange.max - volumeRange.min;
      if (range === 0) return; // 避免除零
      
      const normalizedVolume = (item.volume - volumeRange.min) / range;
      const barHeight = normalizedVolume * volumeHeight;
      const barTopY = volumeBottomY - barHeight;

      const isUp = item.close >= item.open;
      const color = isUp ? '#FF1744' : '#00C853'; // 红色上涨，绿色下跌

      ctx.fillStyle = color;
      // 绘制成交量柱状图：从底部向上
      ctx.fillRect(x - barWidth / 2, barTopY, barWidth, barHeight);
    });
  }, [data, timeAxisState, indexToX, dimensions]);

  // 绘制成交量标签 - 扩大成交量区域
  const drawVolumeLabels = useCallback((ctx: CanvasRenderingContext2D, volumeRange: { min: number; max: number }) => {
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';

    // 根据数据密度动态调整成交量区域比例
    const dataCount = data?.length || 0;
    const complexity = Math.min(1, dataCount / 500);
    const baseVolumeRatio = 0.25; // 从15%增加到25%
    const adaptiveVolumeRatio = baseVolumeRatio + (complexity * 0.05); // 最多增加到30%
    const volumeStartY = dimensions.height * (1 - adaptiveVolumeRatio);
    const volumeHeight = dimensions.height * adaptiveVolumeRatio;
    const gridLines = 3;

    for (let i = 0; i <= gridLines; i++) {
      const volume = volumeRange.min + (volumeRange.max - volumeRange.min) * (1 - i / gridLines);
      const y = volumeStartY + (volumeHeight / gridLines) * i;
      
      ctx.fillText(Math.round(volume).toString(), 25, y + 4);
    }
  }, [dimensions, data]);

  // 绘制价格标签 - 调整价格区域比例
  const drawPriceLabels = useCallback((ctx: CanvasRenderingContext2D, priceRange: { min: number; max: number }) => {
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';

    // 根据数据密度动态调整K线图区域比例
    const dataCount = data?.length || 0;
    const complexity = Math.min(1, dataCount / 500);
    const baseRatio = 0.75; // 从85%减少到75%
    const adaptiveRatio = baseRatio - (complexity * 0.05); // 最多减少到70%
    const chartHeight = dimensions.height * adaptiveRatio;
    const padding = dimensions.height * 0.1;
    const gridLines = 5;

    for (let i = 0; i <= gridLines; i++) {
      const price = priceRange.min + (priceRange.max - priceRange.min) * (1 - i / gridLines);
      const y = padding + (chartHeight / gridLines) * i;
      
      ctx.fillText(price.toFixed(2), 25, y + 4);
    }
  }, [dimensions, data]);

  // 绘制日期标签
  const drawDateLabels = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.fillStyle = '#888';
    ctx.font = '12px Arial';
    ctx.textAlign = 'center';

    const chartWidth = dimensions.width - 60;
    const labelCount = Math.min(5, timeAxisState.visibleDataLength);
    const step = Math.floor(timeAxisState.visibleDataLength / labelCount);

    for (let i = 0; i <= labelCount; i++) {
      const index = timeAxisState.startIndex + i * step;
      if (index < data.length) {
        const x = indexToX(index);
        const dateStr = new Date(data[index].date).toLocaleDateString('zh-CN', { 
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

    // 绘制十字线 - 始终跟随鼠标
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
      const item = data[hoveredIndex];
      if (item) {
        const info = [
          `日期: ${item.date}`,
          `开盘: ${item.open.toFixed(2)}`,
          `收盘: ${item.close.toFixed(2)}`,
          `最高: ${item.high.toFixed(2)}`,
          `最低: ${item.low.toFixed(2)}`,
          `成交量: ${item.volume.toLocaleString()}`
        ];

        const boxWidth = 150;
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

  // 主绘制函数
  const drawChart = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || !data || data.length === 0 || !timeAxisState) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // 设置画布尺寸
    canvas.width = dimensions.width;
    canvas.height = dimensions.height;

    // 清空画布
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 设置背景
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // 计算范围
    const priceRange = calculatePriceRange();
    const volumeRange = calculateVolumeRange();

    // 绘制图表
    drawGrid(ctx, priceRange);
    drawVolume(ctx, volumeRange);
    drawCandlesticks(ctx, priceRange);
    drawMovingAverages(ctx, priceRange);
    drawPriceLabels(ctx, priceRange);
    drawVolumeLabels(ctx, volumeRange);
    drawDateLabels(ctx);
    drawHoverInfo(ctx, priceRange);
  }, [data, timeAxisState, dimensions, calculatePriceRange, calculateVolumeRange, drawGrid, drawVolume, drawCandlesticks, drawMovingAverages, drawPriceLabels, drawVolumeLabels, drawDateLabels, drawHoverInfo]);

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

    if (index >= timeAxisState.startIndex && index < timeAxisState.endIndex && index < data.length) {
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
      onDataPointClick(data[hoveredIndex], hoveredIndex);
    }
  }, [hoveredIndex, data, onDataPointClick]);

  // 监听数据变化重新绘制
  useEffect(() => {
    drawChart();
  }, [drawChart]);

  return (
    <div className={`kline-chart ${className}`} ref={containerRef} style={{ height }}>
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

export default KlineChart;
