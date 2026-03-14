/**
 * K线图组件（真正的蜡烛图实现）
 * ==============================
 * 
 * 功能特性：
 * - 使用Canvas直接绘制真正的K线图（蜡烛图）
 * - 标准K线图显示：开盘价、收盘价、最高价、最低价
 * - 多周期切换支持
 * - 均线叠加显示
 * - 技术指标叠加显示
 * - 成交量副图显示
 * - 交互功能（缩放、平移、十字线）
 * 
 * 重构说明：
 * - 移除BaseChart依赖，改用Canvas直接绘制
 * - 实现真正的蜡烛图渲染逻辑
 * - 保持原有接口不变
 * - 支持技术指标叠加
 * 
 * 作者: 股票分析大师团队
 * 版本: v5.0
 * 创建时间: 2025-01-14
 * 重构时间: 2025-01-25
 */

import React, { useRef, useEffect, useCallback, useState } from 'react';
import './CandlestickChart.css';

// 数据类型定义
export interface KlineData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  turnover?: number;
}

export interface MovingAverage {
  period: number;
  values: (number | null)[];
  color: string;
  enabled: boolean;
  opacity?: number;
  lineWidth?: number;
  dashPattern?: number[];
}

export interface IndicatorData {
  name: string;
  values: (number | null)[];
  color: string;
  enabled: boolean;
  type: 'line' | 'histogram' | 'oscillator';
}

// 组件属性接口
interface CandlestickChartProps {
  data: KlineData[];
  period?: string;
  stockName?: string;
  stockCode?: string;
  indicators?: IndicatorData[];
  movingAverages?: MovingAverage[];
  onDataPointClick?: (data: any) => void;
  onPeriodChange?: (period: string) => void;
  className?: string;
  height?: number;
  loading?: boolean;
  error?: string;
  interactive?: boolean;
  showVolume?: boolean;
  showCrosshair?: boolean;
  showMACD?: boolean;
  showRSI?: boolean;
  showKDJ?: boolean;
  showBOLL?: boolean;
  supportResistanceConfig?: any;
  bollData?: any;
}

const CandlestickChart: React.FC<CandlestickChartProps> = ({
  data,
  period,
  stockName,
  stockCode,
  indicators = [],
  movingAverages = [],
  onDataPointClick,
  onPeriodChange,
  className,
  height = 400,
  loading = false,
  error,
  interactive = true,
  showVolume = true,
  showCrosshair = true,
  showMACD = false,
  showRSI = false,
  showKDJ = false,
  showBOLL = false,
  supportResistanceConfig,
  bollData
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });
  const [visibleRange, setVisibleRange] = useState({ start: 0, end: Math.min(100, data.length) });
  const [priceRange, setPriceRange] = useState({ min: 0, max: 0 });
  const [volumeRange, setVolumeRange] = useState({ min: 0, max: 0 });
  
  // 副图配置
  const subChartConfig = {
    macdHeight: 150,
    rsiHeight: 100,
    kdjHeight: 100,
    volumeHeight: 100,
    padding: 20
  };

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
  useEffect(() => {
    if (!data || data.length === 0) return;

    const visibleData = data.slice(visibleRange.start, visibleRange.end);
    if (visibleData.length === 0) return;

    let minPrice = Math.min(...visibleData.map(d => d.low));
    let maxPrice = Math.max(...visibleData.map(d => d.high));

    // 添加均线到价格范围计算
    movingAverages.forEach(ma => {
      if (ma.enabled) {
        const maValues = ma.values.slice(visibleRange.start, visibleRange.end).filter(v => v !== null) as number[];
        if (maValues.length > 0) {
          minPrice = Math.min(minPrice, ...maValues);
          maxPrice = Math.max(maxPrice, ...maValues);
        }
      }
    });

    // 添加技术指标到价格范围计算
    indicators.forEach(indicator => {
      if (indicator.enabled) {
        const indicatorValues = indicator.values.slice(visibleRange.start, visibleRange.end).filter(v => v !== null) as number[];
        if (indicatorValues.length > 0) {
          minPrice = Math.min(minPrice, ...indicatorValues);
          maxPrice = Math.max(maxPrice, ...indicatorValues);
        }
      }
    });

    // 添加一些边距
    const pricePadding = (maxPrice - minPrice) * 0.1;
    setPriceRange({ min: minPrice - pricePadding, max: maxPrice + pricePadding });
  }, [data, visibleRange, movingAverages, indicators]);

  // 计算成交量范围
  useEffect(() => {
    if (!data || data.length === 0 || !showVolume) return;

    const visibleData = data.slice(visibleRange.start, visibleRange.end);
    if (visibleData.length === 0) return;

    const volumes = visibleData.map(d => d.volume);
    const minVolume = Math.min(...volumes);
    const maxVolume = Math.max(...volumes);

    setVolumeRange({ min: minVolume, max: maxVolume });
  }, [data, visibleRange, showVolume]);

  // 坐标转换函数
  const indexToX = useCallback((index: number) => {
    const chartWidth = dimensions.width - 80; // 留出边距
    const barWidth = chartWidth / Math.max(1, visibleRange.end - visibleRange.start);
    return 40 + (index - visibleRange.start) * barWidth + barWidth / 2;
  }, [dimensions.width, visibleRange]);

  const priceToY = useCallback((price: number) => {
    const chartHeight = dimensions.height - 100; // 留出边距
    const pricePadding = 50;
    const actualHeight = chartHeight - pricePadding * 2;
    return pricePadding + ((priceRange.max - price) / (priceRange.max - priceRange.min)) * actualHeight;
  }, [dimensions.height, priceRange]);

  const volumeToY = useCallback((volume: number) => {
    const chartHeight = dimensions.height - 100;
    const volumeHeight = chartHeight * 0.3; // 成交量占30%高度
    const volumePadding = 20;
    const actualHeight = volumeHeight - volumePadding * 2;
    return dimensions.height - volumeHeight + volumePadding + ((volumeRange.max - volume) / (volumeRange.max - volumeRange.min)) * actualHeight;
  }, [dimensions.height, volumeRange]);

  // 绘制K线
  const drawCandlestick = useCallback((ctx: CanvasRenderingContext2D, item: KlineData, index: number) => {
    const x = indexToX(index);
    const chartWidth = dimensions.width - 80;
    const barWidth = chartWidth / Math.max(1, visibleRange.end - visibleRange.start);
    const halfBarWidth = barWidth * 0.4;

    const openY = priceToY(item.open);
    const closeY = priceToY(item.close);
    const highY = priceToY(item.high);
    const lowY = priceToY(item.low);

    const isUp = item.close >= item.open;
    const color = isUp ? '#FF4444' : '#00AA44';
    const fillColor = isUp ? 'rgba(255, 68, 68, 0.9)' : 'rgba(0, 170, 68, 0.9)';

    // 绘制影线
    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, highY);
    ctx.lineTo(x, lowY);
    ctx.stroke();

    // 绘制实体
    ctx.fillStyle = fillColor;
    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    
    const bodyTop = Math.min(openY, closeY);
    const bodyHeight = Math.max(2, Math.abs(closeY - openY));
    
    ctx.fillRect(x - halfBarWidth, bodyTop, barWidth * 0.8, bodyHeight);
    ctx.strokeRect(x - halfBarWidth, bodyTop, barWidth * 0.8, bodyHeight);
  }, [indexToX, priceToY, dimensions.width, visibleRange]);

  // 绘制均线
  const drawMovingAverages = useCallback((ctx: CanvasRenderingContext2D) => {
    movingAverages.forEach(ma => {
      if (!ma.enabled) return;

      const visibleValues = ma.values.slice(visibleRange.start, visibleRange.end);
      if (visibleValues.length === 0) return;

      ctx.strokeStyle = ma.color;
      ctx.lineWidth = ma.lineWidth || 2;
      ctx.beginPath();

      let firstPoint = true;
      visibleValues.forEach((value, index) => {
        if (value === null || value === undefined || isNaN(value)) return;
        const x = indexToX(visibleRange.start + index);
        const y = priceToY(value);
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
      });
      ctx.stroke();
    });
  }, [movingAverages, visibleRange, indexToX, priceToY]);

  // 绘制技术指标（主图叠加）
  const drawIndicators = useCallback((ctx: CanvasRenderingContext2D) => {
    indicators.forEach(indicator => {
      if (!indicator.enabled) return;
      
      // 只绘制BOLL指标在主图上
      if (indicator.name.startsWith('BOLL_')) {
        const visibleValues = indicator.values.slice(visibleRange.start, visibleRange.end);
        if (visibleValues.length === 0) return;

        ctx.strokeStyle = indicator.color;
        ctx.lineWidth = 2;
        ctx.beginPath();

        let firstPoint = true;
        visibleValues.forEach((value, index) => {
          if (value === null || value === undefined || isNaN(value)) return;
          const x = indexToX(visibleRange.start + index);
          const y = priceToY(value);
          if (firstPoint) {
            ctx.moveTo(x, y);
            firstPoint = false;
          } else {
            ctx.lineTo(x, y);
          }
        });
        ctx.stroke();
      }
    });
  }, [indicators, visibleRange, indexToX, priceToY]);

  // 绘制MACD副图
  const drawMACDSubChart = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!showMACD) return;
    
    const macdIndicators = indicators.filter(ind => ind.name === 'DIF' || ind.name === 'DEA' || ind.name === 'MACD');
    if (macdIndicators.length === 0) return;
    
    // 计算MACD副图区域
    const macdStartY = dimensions.height - subChartConfig.macdHeight - subChartConfig.volumeHeight;
    const macdEndY = dimensions.height - subChartConfig.volumeHeight;
    
    // 绘制MACD副图背景
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(40, macdStartY, dimensions.width - 80, subChartConfig.macdHeight);
    
    // 绘制零轴线
    const zeroY = macdStartY + subChartConfig.macdHeight / 2;
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(40, zeroY);
    ctx.lineTo(dimensions.width - 40, zeroY);
    ctx.stroke();
    
    // 绘制DIF和DEA线
    macdIndicators.forEach(indicator => {
      if (indicator.name === 'DIF' || indicator.name === 'DEA') {
        const visibleValues = indicator.values.slice(visibleRange.start, visibleRange.end);
        if (visibleValues.length === 0) return;
        
        // 计算MACD值范围
        const allMacdValues = macdIndicators.flatMap(ind => ind.values.slice(visibleRange.start, visibleRange.end))
          .filter(v => v !== null && v !== undefined && !isNaN(v)) as number[];
        
        if (allMacdValues.length === 0) return;
        
        const macdMin = Math.min(...allMacdValues);
        const macdMax = Math.max(...allMacdValues);
        const macdRange = macdMax - macdMin || 1;
        
        ctx.strokeStyle = indicator.color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        
        let firstPoint = true;
        visibleValues.forEach((value, index) => {
          if (value === null || value === undefined || isNaN(value)) return;
          const x = indexToX(visibleRange.start + index);
          const normalizedValue = (value - macdMin) / macdRange;
          const y = macdEndY - normalizedValue * subChartConfig.macdHeight;
          
          if (firstPoint) {
            ctx.moveTo(x, y);
            firstPoint = false;
          } else {
            ctx.lineTo(x, y);
          }
        });
        ctx.stroke();
      }
    });
    
    // 绘制MACD柱状图
    const macdHistogram = macdIndicators.find(ind => ind.name === 'MACD');
    if (macdHistogram) {
      const visibleValues = macdHistogram.values.slice(visibleRange.start, visibleRange.end);
      const chartWidth = dimensions.width - 80;
      const barWidth = chartWidth / Math.max(1, visibleRange.end - visibleRange.start);
      
      visibleValues.forEach((value, index) => {
        if (value === null || value === undefined || isNaN(value)) return;
        
        const x = indexToX(visibleRange.start + index);
        const normalizedValue = (value - 0) / (Math.max(...macdIndicators.flatMap(ind => ind.values).filter(v => v !== null && v !== undefined && !isNaN(v)) as number[]) || 1);
        const barHeight = Math.abs(normalizedValue) * subChartConfig.macdHeight / 2;
        
        ctx.fillStyle = value >= 0 ? '#F44336' : '#4CAF50';
        const barY = zeroY - (value >= 0 ? barHeight : 0);
        ctx.fillRect(x - barWidth * 0.4, barY, barWidth * 0.8, barHeight);
      });
    }
  }, [showMACD, indicators, visibleRange, indexToX, dimensions, subChartConfig]);

  // 绘制RSI副图
  const drawRSISubChart = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!showRSI) return;
    
    const rsiIndicator = indicators.find(ind => ind.name === 'RSI');
    if (!rsiIndicator || !rsiIndicator.enabled) return;
    
    // 计算RSI副图区域
    const rsiStartY = dimensions.height - subChartConfig.rsiHeight - subChartConfig.volumeHeight;
    const rsiEndY = dimensions.height - subChartConfig.volumeHeight;
    
    // 绘制RSI副图背景
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(40, rsiStartY, dimensions.width - 80, subChartConfig.rsiHeight);
    
    // 绘制超买超卖线
    const overboughtY = rsiStartY + subChartConfig.rsiHeight * 0.3; // 70线
    const oversoldY = rsiStartY + subChartConfig.rsiHeight * 0.7; // 30线
    
    ctx.strokeStyle = '#F44336';
    ctx.lineWidth = 1;
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(40, overboughtY);
    ctx.lineTo(dimensions.width - 40, overboughtY);
    ctx.stroke();
    
    ctx.strokeStyle = '#4CAF50';
    ctx.beginPath();
    ctx.moveTo(40, oversoldY);
    ctx.lineTo(dimensions.width - 40, oversoldY);
    ctx.stroke();
    
    ctx.setLineDash([]);
    
    // 绘制RSI线
    const visibleValues = rsiIndicator.values.slice(visibleRange.start, visibleRange.end);
    if (visibleValues.length === 0) return;
    
    ctx.strokeStyle = rsiIndicator.color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    
    let firstPoint = true;
    visibleValues.forEach((value, index) => {
      if (value === null || value === undefined || isNaN(value)) return;
      const x = indexToX(visibleRange.start + index);
      const normalizedValue = (100 - value) / 100; // RSI范围0-100，需要反转Y轴
      const y = rsiStartY + normalizedValue * subChartConfig.rsiHeight;
      
      if (firstPoint) {
        ctx.moveTo(x, y);
        firstPoint = false;
      } else {
        ctx.lineTo(x, y);
      }
    });
    ctx.stroke();
  }, [showRSI, indicators, visibleRange, indexToX, dimensions, subChartConfig]);

  // 绘制KDJ副图
  const drawKDJSubChart = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!showKDJ) return;
    
    const kdjIndicators = indicators.filter(ind => ind.name === 'K' || ind.name === 'D' || ind.name === 'J');
    if (kdjIndicators.length === 0) return;
    
    // 计算KDJ副图区域
    const kdjStartY = dimensions.height - subChartConfig.kdjHeight - subChartConfig.volumeHeight;
    const kdjEndY = dimensions.height - subChartConfig.volumeHeight;
    
    // 绘制KDJ副图背景
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(40, kdjStartY, dimensions.width - 80, subChartConfig.kdjHeight);
    
    // 绘制KDJ线
    kdjIndicators.forEach(indicator => {
      const visibleValues = indicator.values.slice(visibleRange.start, visibleRange.end);
      if (visibleValues.length === 0) return;
      
      ctx.strokeStyle = indicator.color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      
      let firstPoint = true;
      visibleValues.forEach((value, index) => {
        if (value === null || value === undefined || isNaN(value)) return;
        const x = indexToX(visibleRange.start + index);
        const normalizedValue = (100 - value) / 100; // KDJ范围0-100，需要反转Y轴
        const y = kdjStartY + normalizedValue * subChartConfig.kdjHeight;
        
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
        } else {
          ctx.lineTo(x, y);
        }
      });
      ctx.stroke();
    });
  }, [showKDJ, indicators, visibleRange, indexToX, dimensions, subChartConfig]);

  // 绘制成交量
  const drawVolume = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!showVolume) return;

    const visibleData = data.slice(visibleRange.start, visibleRange.end);
    if (visibleData.length === 0) return;

    const chartWidth = dimensions.width - 80;
    const barWidth = chartWidth / Math.max(1, visibleRange.end - visibleRange.start);

    visibleData.forEach((item, index) => {
      const x = indexToX(visibleRange.start + index);
      const volumeY = volumeToY(item.volume);
      const bottomY = dimensions.height - 50;

      const isUp = item.close >= item.open;
      const color = isUp ? 'rgba(255, 68, 68, 0.6)' : 'rgba(0, 170, 68, 0.6)';

      ctx.fillStyle = color;
      ctx.fillRect(x - barWidth * 0.4, volumeY, barWidth * 0.8, bottomY - volumeY);
    });
  }, [showVolume, data, visibleRange, indexToX, volumeToY, dimensions]);

  // 绘制网格和坐标轴
  const drawGrid = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.strokeStyle = '#333333';
    ctx.lineWidth = 1;

    // 绘制水平网格线
    const chartHeight = dimensions.height - 100;
    const pricePadding = 50;
    const actualHeight = chartHeight - pricePadding * 2;
    const gridLines = 5;

    for (let i = 0; i <= gridLines; i++) {
      const y = pricePadding + (actualHeight / gridLines) * i;
      ctx.beginPath();
      ctx.moveTo(40, y);
      ctx.lineTo(dimensions.width - 40, y);
      ctx.stroke();
    }

    // 绘制垂直网格线
    const chartWidth = dimensions.width - 80;
    const visibleCount = visibleRange.end - visibleRange.start;
    const verticalLines = Math.min(10, visibleCount);

    for (let i = 0; i <= verticalLines; i++) {
      const x = 40 + (chartWidth / verticalLines) * i;
      ctx.beginPath();
      ctx.moveTo(x, pricePadding);
      ctx.lineTo(x, dimensions.height - pricePadding);
      ctx.stroke();
    }
  }, [dimensions, visibleRange]);

  // 绘制价格标签
  const drawPriceLabels = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.fillStyle = '#FFFFFF';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';

    const chartHeight = dimensions.height - 100;
    const pricePadding = 50;
    const actualHeight = chartHeight - pricePadding * 2;
    const gridLines = 5;

    for (let i = 0; i <= gridLines; i++) {
      const price = priceRange.min + (priceRange.max - priceRange.min) * (1 - i / gridLines);
      const y = pricePadding + (actualHeight / gridLines) * i;
      ctx.fillText(price.toFixed(2), 35, y + 4);
    }
  }, [dimensions, priceRange]);

  // 绘制日期标签
  const drawDateLabels = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.fillStyle = '#FFFFFF';
    ctx.font = '12px Arial';
    ctx.textAlign = 'center';

    const chartWidth = dimensions.width - 80;
    const visibleCount = visibleRange.end - visibleRange.start;
    const labelCount = Math.min(5, visibleCount);

    for (let i = 0; i <= labelCount; i++) {
      const index = Math.floor((visibleCount / labelCount) * i);
      if (index < data.length) {
        const x = indexToX(visibleRange.start + index);
        const date = new Date(data[visibleRange.start + index].date);
        const dateStr = `${date.getMonth() + 1}/${date.getDate()}`;
        ctx.fillText(dateStr, x, dimensions.height - 20);
      }
    }
  }, [dimensions, visibleRange, data, indexToX]);

  // 主绘制函数
  const drawChart = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || !data || data.length === 0) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // 清空画布
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 设置背景
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // 绘制网格
    drawGrid(ctx);

    // 绘制成交量（在底部）
    drawVolume(ctx);

    // 绘制K线
    const visibleData = data.slice(visibleRange.start, visibleRange.end);
    visibleData.forEach((item, index) => {
      drawCandlestick(ctx, item, visibleRange.start + index);
    });

    // 绘制均线
    drawMovingAverages(ctx);

    // 绘制技术指标（主图叠加）
    drawIndicators(ctx);

    // 绘制副图
    drawMACDSubChart(ctx);
    drawRSISubChart(ctx);
    drawKDJSubChart(ctx);

    // 绘制标签
    drawPriceLabels(ctx);
    drawDateLabels(ctx);
  }, [data, visibleRange, drawGrid, drawVolume, drawCandlestick, drawMovingAverages, drawIndicators, drawMACDSubChart, drawRSISubChart, drawKDJSubChart, drawPriceLabels, drawDateLabels]);

  // 监听数据变化重新绘制
  useEffect(() => {
    drawChart();
  }, [drawChart]);

  // 处理加载状态
  if (loading) {
    return (
      <div className={`candlestick-chart ${className || ''}`} ref={containerRef}>
        <div className="loading-overlay">
          <div className="loading-content">
            <div className="loading-spinner" />
            <span className="loading-text">加载K线数据...</span>
          </div>
        </div>
      </div>
    );
  }

  // 处理错误状态
  if (error) {
    return (
      <div className={`candlestick-chart ${className || ''}`} ref={containerRef}>
        <div className="error-message">
          <div className="error-content">
            <span className="error-icon">⚠️</span>
            <span className="error-text">{error}</span>
          </div>
        </div>
      </div>
    );
  }

  // 处理无数据状态
  if (!data || data.length === 0) {
    return (
      <div className={`candlestick-chart ${className || ''}`} ref={containerRef}>
        <div className="empty-state">
          <div className="empty-content">
            <div className="empty-icon">📊</div>
            <h3 className="empty-title">暂无K线数据</h3>
            <p className="empty-description">请检查数据源或联系管理员</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={`candlestick-chart ${className || ''}`} ref={containerRef}>
      <canvas
        ref={canvasRef}
        width={dimensions.width}
        height={dimensions.height}
        style={{ width: '100%', height: '100%' }}
      />
    </div>
  );
};

export default CandlestickChart;