/**
 * AI增强MACD图表组件
 * ==================
 * 
 * 功能特性：
 * - AI增强的MACD指标显示
 * - DIF线和DEA线绘制
 * - MACD柱状图显示
 * - 智能信号标注
 * - AI分析结果集成
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { macdDrawingService, MACDDrawingConfig } from '../../services/macdDrawingService';
import './AIMACDChart.css';

// 导入服务和类型
import aiMacdService, { 
  MACDData, 
  MACDSignal, 
  AIAnalysis,
  AIMACDAnalysisResponse,
  AIMACDService
} from '../../services/aiMacdService';

// K线数据接口
export interface KlineData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  turnover?: number;
}

// 组件属性接口
export interface AIMACDChartProps {
  stockCode: string;
  stockName: string;
  klineData: KlineData[];
  period: string;
  macdParams?: {
    fast: number;
    slow: number;
    signal: number;
  };
  onSignalClick?: (signal: MACDSignal) => void;
  onAnalysisUpdate?: (analysis: AIAnalysis) => void;
  height?: number;
  showAIAnalysis?: boolean;
  autoRefresh?: boolean;
  className?: string;
}

// 图表尺寸接口
export interface ChartDimensions {
  width: number;
  height: number;
  padding: {
    top: number;
    right: number;
    bottom: number;
    left: number;
  };
}

const AIMACDChart: React.FC<AIMACDChartProps> = ({
  stockCode,
  stockName,
  klineData,
  period = 'daily',
  macdParams = { fast: 12, slow: 26, signal: 9 },
  onSignalClick,
  onAnalysisUpdate,
  height = 400,
  showAIAnalysis = true,
  autoRefresh = false,
  className = ''
}) => {
  // 状态管理
  const [macdData, setMacdData] = useState<MACDData | null>(null);
  const [signals, setSignals] = useState<MACDSignal[]>([]);
  const [aiAnalysis, setAiAnalysis] = useState<AIAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSignal, setSelectedSignal] = useState<MACDSignal | null>(null);
  
  // 图表状态
  const [dimensions, setDimensions] = useState<ChartDimensions>({
    width: 0,
    height: height,
    padding: { top: 20, right: 5, bottom: 60, left: 20 }
  });
  
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
  const [hoverPosition, setHoverPosition] = useState<{ x: number; y: number } | null>(null);
  const [mouseX, setMouseX] = useState<number | null>(null);
  const [dataRange, setDataRange] = useState({ min: 0, max: 0 });
  const [priceRange, setPriceRange] = useState({ min: 0, max: 0 });
  
  // 动态范围状态
  const [visiblePriceRange, setVisiblePriceRange] = useState({ min: 0, max: 0 });
  const [visibleMACDRange, setVisibleMACDRange] = useState({ min: 0, max: 0 });
  
  // 时间轴控制状态
  const [visibleRange, setVisibleRange] = useState<{ startIndex: number; endIndex: number } | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [keyboardMode, setKeyboardMode] = useState(false);
  const [dragStartX, setDragStartX] = useState<number | null>(null);
  const [dragStartRange, setDragStartRange] = useState<{ startIndex: number; endIndex: number } | null>(null);
  
  // 用户体验状态
  const [showFirstTimeHint, setShowFirstTimeHint] = useState(true);
  const [hintDismissed, setHintDismissed] = useState(false);

  // 首次使用提示
  useEffect(() => {
    const hasSeenHint = localStorage.getItem('macd-chart-hint-seen');
    if (hasSeenHint) {
      setShowFirstTimeHint(false);
      setHintDismissed(true);
    }
  }, []);

  const dismissHint = useCallback(() => {
    setShowFirstTimeHint(false);
    setHintDismissed(true);
    localStorage.setItem('macd-chart-hint-seen', 'true');
  }, []);

  // 重置提示（用于测试）
  const resetHint = useCallback(() => {
    setShowFirstTimeHint(true);
    setHintDismissed(false);
    localStorage.removeItem('macd-chart-hint-seen');
  }, []);
  
  // Refs
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // 计算图表尺寸
  const chartWidth = dimensions.width - dimensions.padding.left - dimensions.padding.right;
  const chartHeight = dimensions.height - dimensions.padding.top - dimensions.padding.bottom;
  const macdChartHeight = chartHeight * 0.8; // MACD图占70%
  const histogramHeight = chartHeight * 0.2; // 柱状图占30%
  
  // 新的垂直分割布局计算
  const klineHeight = macdChartHeight * 0.5; // K线图占MACD图的40%
  const macdIndicatorHeight = macdChartHeight * 0.5; // MACD指标占MACD图的60%

  // 计算可见范围内的价格范围
  const calculateVisiblePriceRange = useCallback(() => {
    if (!klineData || !visibleRange || klineData.length === 0) {
      return { min: 0, max: 0 };
    }

    try {
      // 获取可见范围内的K线数据
      const visibleKlineData = klineData.slice(visibleRange.startIndex, visibleRange.endIndex + 1);
      
      if (visibleKlineData.length === 0) {
        return { min: 0, max: 0 };
      }

      // 计算可见范围内的最高价和最低价
      const allPrices = visibleKlineData.flatMap(item => [item.open, item.high, item.low, item.close]);
      const minPrice = Math.min(...allPrices);
      const maxPrice = Math.max(...allPrices);
      
      // 添加5%的边距，让K线有更好的显示效果
      const pricePadding = (maxPrice - minPrice) * 0.05;
      
      return {
        min: Math.max(0, minPrice - pricePadding),
        max: maxPrice + pricePadding
      };
    } catch (error) {
      console.error('计算可见价格范围失败:', error);
      return { min: 0, max: 0 };
    }
  }, [klineData, visibleRange]);

  // 数据切片工具函数
  const calculateVisibleRange = useCallback((dataLength: number, months: number = 3) => {
    try {
      if (dataLength === 0) return { startIndex: 0, endIndex: 0 };
      
      // 假设一个月有22个交易日
      const tradingDaysPerMonth = 22;
      const visibleDays = months * tradingDaysPerMonth;
      
      const startIndex = Math.max(0, dataLength - visibleDays);
      const endIndex = Math.max(startIndex, dataLength - 1);
      
      // 边界检查
      if (startIndex < 0 || endIndex >= dataLength || startIndex > endIndex) {
        console.warn('计算可见范围时发现异常:', { dataLength, startIndex, endIndex, months });
        return { startIndex: Math.max(0, dataLength - 1), endIndex: Math.max(0, dataLength - 1) };
      }
      
      return { startIndex, endIndex };
    } catch (error) {
      console.error('计算可见范围失败:', error);
      return { startIndex: 0, endIndex: Math.max(0, dataLength - 1) };
    }
  }, []);

  // 计算可见范围内的MACD范围
  const calculateVisibleMACDRange = useCallback(() => {
    if (!macdData || !visibleRange || macdData.dif.length === 0) {
      return { min: 0, max: 0 };
    }

    try {
      // 获取可见范围内的MACD数据
      const visibleDif = macdData.dif.slice(visibleRange.startIndex, visibleRange.endIndex + 1);
      const visibleDea = macdData.dea.slice(visibleRange.startIndex, visibleRange.endIndex + 1);
      const visibleHistogram = macdData.macdHist.slice(visibleRange.startIndex, visibleRange.endIndex + 1);
      
      if (visibleDif.length === 0) {
        return { min: 0, max: 0 };
      }

      // 计算可见范围内的所有MACD值
      const allValues = [
        ...visibleDif,
        ...visibleDea,
        ...visibleHistogram
      ].filter(v => !isNaN(v));

      if (allValues.length === 0) {
        return { min: 0, max: 0 };
      }

      const min = Math.min(...allValues);
      const max = Math.max(...allValues);
      
      // 添加10%的边距，让MACD线有更好的显示效果
      const padding = (max - min) * 0.1;
      
      return {
        min: min - padding,
        max: max + padding
      };
    } catch (error) {
      console.error('计算可见MACD范围失败:', error);
      return { min: 0, max: 0 };
    }
  }, [macdData, visibleRange]);

  const sliceDataByRange = useCallback((data: any[], range: { startIndex: number; endIndex: number }) => {
    try {
      if (!data || data.length === 0) return data;
      
      // 边界检查
      const safeStartIndex = Math.max(0, Math.min(range.startIndex, data.length - 1));
      const safeEndIndex = Math.max(safeStartIndex, Math.min(range.endIndex, data.length - 1));
      
      return data.slice(safeStartIndex, safeEndIndex + 1);
    } catch (error) {
      console.error('数据切片失败:', error);
      return data;
    }
  }, []);

  // 初始化可见范围
  useEffect(() => {
    if (macdData && macdData.dif.length > 0 && !visibleRange) {
      const range = calculateVisibleRange(macdData.dif.length, 3);
      setVisibleRange(range);
    }
  }, [macdData, visibleRange, calculateVisibleRange]);

  // 更新动态价格范围
  useEffect(() => {
    if (visibleRange && klineData.length > 0) {
      const newPriceRange = calculateVisiblePriceRange();
      setVisiblePriceRange(newPriceRange);
    }
  }, [visibleRange, klineData, calculateVisiblePriceRange]);

  // 更新动态MACD范围
  useEffect(() => {
    if (visibleRange && macdData && macdData.dif.length > 0) {
      const newMACDRange = calculateVisibleMACDRange();
      setVisibleMACDRange(newMACDRange);
    }
  }, [visibleRange, macdData, calculateVisibleMACDRange]);

  // 加载AI MACD分析
  const loadAIMACDAnalysis = useCallback(async () => {
    if (!stockCode || klineData.length === 0) {
      return;
    }

    try {
      setLoading(true);
      setError(null);

      console.log('开始AI MACD分析:', { stockCode, stockName, period });

      const response = await aiMacdService.analyzeMACDWithAI({
        stock_code: stockCode,
        stock_name: stockName,
        backtest_period: period,
        macd_params: macdParams
      });

      console.log('AI MACD分析结果:', response);

      const analysisResult = response.data.analysis_result;
      // 从多时间框架数据中提取日线数据
      const dailyData = analysisResult.multi_timeframe_data.find((tf: any) => tf.timeframe === '1d');
      if (dailyData) {
        // 构造MACD数据格式
        const macdData = {
          dates: [], // 需要从原始数据中获取
          dif: [], // 需要从原始数据中获取
          dea: [], // 需要从原始数据中获取
          macdHist: [] // 需要从原始数据中获取
        };
        setMacdData(macdData);
        setSignals(dailyData.signals);
      }
      
      // 设置AI分析结果
      const aiAnalysis = {
        overall_recommendation: analysisResult.overall_recommendation,
        overall_confidence: analysisResult.overall_confidence,
        risk_assessment: analysisResult.risk_assessment,
        ai_insights: analysisResult.ai_insights,
        technical_factors: {},
        market_context: ''
      };
      setAiAnalysis(aiAnalysis);

      // 回调通知父组件
      if (onAnalysisUpdate) {
        onAnalysisUpdate(aiAnalysis);
      }

      // 计算价格范围（用于K线图）
      if (klineData.length > 0) {
        const allPrices = klineData.flatMap(item => [item.open, item.high, item.low, item.close]);
        const minPrice = Math.min(...allPrices);
        const maxPrice = Math.max(...allPrices);
        const pricePadding = (maxPrice - minPrice) * 0.05; // 5%的边距

        setPriceRange({
          min: minPrice - pricePadding,
          max: maxPrice + pricePadding
        });
      }

      // 计算MACD数据范围
      if (macdData && macdData.dif.length > 0) {
        const allValues = [
          ...macdData.dif,
          ...macdData.dea,
          ...macdData.macdHist
        ].filter(v => !isNaN(v));

        const min = Math.min(...allValues);
        const max = Math.max(...allValues);
        const padding = (max - min) * 0.1;

        setDataRange({
          min: min - padding,
          max: max + padding
        });
      }

    } catch (err: any) {
      console.error('AI MACD分析失败:', err);
      setError(err.message || 'AI MACD分析失败');
    } finally {
      setLoading(false);
    }
  }, [stockCode, stockName, period, macdParams, onAnalysisUpdate]);

  // 组件挂载时加载数据
  useEffect(() => {
    loadAIMACDAnalysis();
  }, [loadAIMACDAnalysis]);

  // 自动刷新
  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(loadAIMACDAnalysis, 30000); // 30秒刷新
      return () => clearInterval(interval);
    }
  }, [autoRefresh, loadAIMACDAnalysis]);

  // 更新Canvas尺寸
  useEffect(() => {
    const updateDimensions = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        const width = Math.max(400, rect.width || 400);
        const availableHeight = Math.max(250, rect.height - 120); // 为图例预留120px空间
        
        setDimensions(prev => ({
          ...prev,
          width: width,
          height: availableHeight
        }));

        if (canvasRef.current) {
          canvasRef.current.width = width;
          canvasRef.current.height = availableHeight;
        }
      }
    };

    updateDimensions();
    const resizeObserver = new ResizeObserver(() => {
      // 使用 setTimeout 避免 ResizeObserver 循环
      setTimeout(updateDimensions, 0);
    });
    
    if (containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    return () => resizeObserver.disconnect();
  }, []);

  // 坐标转换函数
  const indexToX = useCallback((index: number) => {
    try {
      if (!macdData || macdData.dif.length === 0 || !visibleRange) return 0;
      
      // 边界检查
      if (index < visibleRange.startIndex || index > visibleRange.endIndex) {
        console.warn('索引超出可见范围:', { index, visibleRange });
        return 0;
      }
      
      // 计算可见范围内的相对索引
      const relativeIndex = index - visibleRange.startIndex;
      const visibleDataLength = visibleRange.endIndex - visibleRange.startIndex + 1;
      
      if (visibleDataLength === 0) return 0;
      
      const barWidth = chartWidth / visibleDataLength;
      return dimensions.padding.left + relativeIndex * barWidth + barWidth / 2;
    } catch (error) {
      console.error('坐标转换失败:', error);
      return 0;
    }
  }, [chartWidth, macdData, visibleRange, dimensions.padding.left]);

  // 反向坐标转换：X坐标转索引
  const xToIndex = useCallback((x: number) => {
    try {
      if (!macdData || macdData.dif.length === 0 || !visibleRange) return 0;
      
      const chartX = x - dimensions.padding.left;
      const visibleDataLength = visibleRange.endIndex - visibleRange.startIndex + 1;
      
      if (visibleDataLength === 0) return visibleRange.startIndex;
      
      const barWidth = chartWidth / visibleDataLength;
      const relativeIndex = Math.round(chartX / barWidth);
      
      const resultIndex = Math.max(visibleRange.startIndex, Math.min(visibleRange.endIndex, visibleRange.startIndex + relativeIndex));
      
      // 边界检查
      if (resultIndex < visibleRange.startIndex || resultIndex > visibleRange.endIndex) {
        console.warn('转换后的索引超出范围:', { x, resultIndex, visibleRange });
        return Math.max(visibleRange.startIndex, Math.min(visibleRange.endIndex, resultIndex));
      }
      
      return resultIndex;
    } catch (error) {
      console.error('反向坐标转换失败:', error);
      return visibleRange?.startIndex || 0;
    }
  }, [chartWidth, macdData, visibleRange, dimensions.padding.left]);

  // K线图价格坐标转换 - 使用动态范围
  const priceToY = useCallback((price: number) => {
    if (visiblePriceRange.max === visiblePriceRange.min) return dimensions.padding.top + klineHeight / 2;
    
    const range = visiblePriceRange.max - visiblePriceRange.min;
    const normalizedValue = (price - visiblePriceRange.min) / range;
    
    return dimensions.padding.top + klineHeight - (normalizedValue * klineHeight);
  }, [visiblePriceRange, dimensions.padding.top, klineHeight]);

  // MACD指标值坐标转换 - 使用动态范围
  const macdValueToY = useCallback((value: number) => {
    if (visibleMACDRange.max === visibleMACDRange.min) return dimensions.padding.top + klineHeight + macdIndicatorHeight / 2;
    
    const range = visibleMACDRange.max - visibleMACDRange.min;
    const normalizedValue = (value - visibleMACDRange.min) / range;
    
    const macdTop = dimensions.padding.top + klineHeight;
    return macdTop + macdIndicatorHeight - (normalizedValue * macdIndicatorHeight);
  }, [visibleMACDRange, dimensions.padding.top, klineHeight, macdIndicatorHeight]);

  const valueToY = useCallback((value: number, chartType: 'macd' | 'histogram' = 'macd') => {
    if (chartType === 'histogram') {
      // 柱状图使用MACD的动态范围
      if (visibleMACDRange.max === visibleMACDRange.min) return dimensions.padding.top + macdChartHeight + histogramHeight / 2;
    
      const range = visibleMACDRange.max - visibleMACDRange.min;
      const normalizedValue = (value - visibleMACDRange.min) / range;
    
      const histogramTop = dimensions.padding.top + macdChartHeight;
      return histogramTop + histogramHeight - (normalizedValue * histogramHeight);
    } else {
      // MACD线使用MACD的动态范围
      if (visibleMACDRange.max === visibleMACDRange.min) return dimensions.padding.top + klineHeight + macdIndicatorHeight / 2;
      
      const range = visibleMACDRange.max - visibleMACDRange.min;
      const normalizedValue = (value - visibleMACDRange.min) / range;
      
      const macdTop = dimensions.padding.top + klineHeight;
      return macdTop + macdIndicatorHeight - (normalizedValue * macdIndicatorHeight);
    }
  }, [visibleMACDRange, dimensions.padding.top, klineHeight, macdIndicatorHeight, macdChartHeight, histogramHeight]);

  // 绘制K线图
  const drawKlineChart = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!klineData || klineData.length === 0 || !visibleRange) return;

    // 只渲染可见范围内的K线数据
    const visibleKlineData = klineData.slice(visibleRange.startIndex, visibleRange.endIndex + 1);

    // 计算K线宽度
    const barWidth = chartWidth / visibleKlineData.length * 0.8;
    const halfBarWidth = barWidth * 0.4;

    visibleKlineData.forEach((item, index) => {
      const actualIndex = visibleRange.startIndex + index;
      const x = indexToX(actualIndex);
      const openY = priceToY(item.open);
      const closeY = priceToY(item.close);
      const highY = priceToY(item.high);
      const lowY = priceToY(item.low);

      const isUp = item.close >= item.open;
      const color = isUp ? '#FF4444' : '#00AA44';
      const fillColor = isUp ? 'rgba(255, 68, 68, 0.8)' : 'rgba(0, 170, 68, 0.8)';

      // 绘制影线（最高价到最低价的垂直线）
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, highY);
      ctx.lineTo(x, lowY);
      ctx.stroke();

      // 绘制实体（开盘价到收盘价的矩形）
      ctx.fillStyle = fillColor;
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      
      const bodyTop = Math.min(openY, closeY);
      const bodyHeight = Math.max(2, Math.abs(closeY - openY));
      
      ctx.fillRect(x - halfBarWidth, bodyTop, barWidth * 0.8, bodyHeight);
      ctx.strokeRect(x - halfBarWidth, bodyTop, barWidth * 0.8, bodyHeight);
    });
  }, [klineData, visibleRange, indexToX, priceToY, chartWidth]);

  // 绘制MACD线
  const drawMACDLines = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!macdData || !visibleRange) return;

    // 使用统一的MACD绘制服务
    const config: MACDDrawingConfig = {
      macdData,
      visibleRange: {
        startIndex: visibleRange.startIndex,
        endIndex: visibleRange.endIndex
      },
      dimensions: {
        padding: dimensions.padding,
        width: dimensions.width,
        height: dimensions.height
      },
      colors: {
        dif: '#2196F3',
        dea: '#FF9800',
        histogramPositive: '#F44336',
        histogramNegative: '#4CAF50',
        zeroLine: '#666666'
      },
      lineWidth: 2,
      chartWidth,
      macdChartHeight,
      macdOffsetY: dimensions.padding.top + chartHeight
    };
    
    macdDrawingService.drawMACDLines(ctx, config);
  }, [macdData, visibleRange, dimensions, chartWidth, macdChartHeight]);

  // 绘制MACD柱状图
  const drawMACDHistogram = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!macdData || !visibleRange) return;

    // 使用统一的MACD绘制服务
    const config: MACDDrawingConfig = {
      macdData,
      visibleRange: {
        startIndex: visibleRange.startIndex,
        endIndex: visibleRange.endIndex
      },
      dimensions: {
        padding: dimensions.padding,
        width: dimensions.width,
        height: dimensions.height
      },
      colors: {
        dif: '#2196F3',
        dea: '#FF9800',
        histogramPositive: '#F44336',
        histogramNegative: '#4CAF50',
        zeroLine: '#666666'
      },
      lineWidth: 2,
      chartWidth,
      macdChartHeight,
      macdOffsetY: dimensions.padding.top + chartHeight
    };
    
    macdDrawingService.drawMACDHistogram(ctx, config);
  }, [macdData, visibleRange, dimensions, chartWidth, macdChartHeight]);

  // 绘制信号标记
  const drawSignals = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!signals || !macdData || !visibleRange) return;

    signals.forEach(signal => {
      // 找到信号对应的数据点
      const signalIndex = macdData.dates.findIndex((date: string) => date === signal.timestamp);
      if (signalIndex === -1) return;
      
      // 只绘制可见范围内的信号
      if (signalIndex < visibleRange.startIndex || signalIndex > visibleRange.endIndex) return;

      const x = indexToX(signalIndex);
      const difValue = macdData.dif[signalIndex];
      const y = macdValueToY(difValue);

      // 绘制信号箭头
      ctx.save();
      
      const formatted = aiMacdService.formatSignalForDisplay(signal);
      
      // 根据信号类型设置箭头颜色和方向
      let arrowColor = '#FFFFFF';
      let arrowSize = 16; // 增加符号大小，让用户能清楚看到
      
      if (signal.type === 'golden_cross') {
        arrowColor = '#F44336'; // 红色向上箭头
      } else if (signal.type === 'death_cross') {
        arrowColor = '#4CAF50'; // 绿色向下箭头
      }

      // 绘制箭头
      ctx.fillStyle = arrowColor;
      ctx.strokeStyle = arrowColor;
      ctx.lineWidth = 0.5; // 更细的边框
      
      // 计算箭头位置（指向交叉点附近，但稍微偏移避免覆盖线条）
      const arrowOffset = 8; // 箭头距离交叉点的偏移量
      // 死叉▼在上方，金叉▲在下方
      const isGoldenCross = signal.type === 'golden_cross' || (signal.type as string) === '金叉';
      const arrowY = isGoldenCross ? y + arrowOffset : y - arrowOffset;
      
      // 使用文本图标，使用支持Unicode的字体
      ctx.fillStyle = arrowColor;
      ctx.font = `${arrowSize}px "Segoe UI Symbol", "Apple Color Emoji", "Noto Color Emoji", "Arial Unicode MS", sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      
      // 绘制图标文本
      ctx.fillText(formatted.icon, x, arrowY);

      ctx.restore();
    });
  }, [signals, macdData, visibleRange, indexToX, macdValueToY]);

  // 绘制网格
  const drawGrid = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.1)';
    ctx.lineWidth = 1;

    // K线图区域水平网格线
    const klineGridLines = 4;
    for (let i = 0; i <= klineGridLines; i++) {
      const y = dimensions.padding.top + (klineHeight / klineGridLines) * i;
      ctx.beginPath();
      ctx.moveTo(dimensions.padding.left, y);
      ctx.lineTo(dimensions.padding.left + chartWidth, y);
      ctx.stroke();
    }

    // MACD指标区域水平网格线
    const macdGridLines = 4;
    for (let i = 0; i <= macdGridLines; i++) {
      const y = dimensions.padding.top + klineHeight + (macdIndicatorHeight / macdGridLines) * i;
      ctx.beginPath();
      ctx.moveTo(dimensions.padding.left, y);
      ctx.lineTo(dimensions.padding.left + chartWidth, y);
      ctx.stroke();
    }

    // 垂直网格线
    if (macdData) {
      const verticalLines = Math.min(10, macdData.dif.length);
      for (let i = 0; i <= verticalLines; i++) {
        const x = dimensions.padding.left + (chartWidth / verticalLines) * i;
        ctx.beginPath();
        ctx.moveTo(x, dimensions.padding.top);
        ctx.lineTo(x, dimensions.padding.top + chartHeight);
        ctx.stroke();
      }
    }
  }, [dimensions, klineHeight, macdIndicatorHeight, chartHeight, chartWidth, macdData]);

  // 绘制标签
  const drawLabels = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.fillStyle = '#FFFFFF';
    ctx.font = '12px Arial';

    // K线图Y轴标签（价格）- 使用动态范围
    if (visiblePriceRange.max !== visiblePriceRange.min) {
      const klineLabelCount = 4;
      for (let i = 0; i <= klineLabelCount; i++) {
        const price = visiblePriceRange.min + (visiblePriceRange.max - visiblePriceRange.min) * (1 - i / klineLabelCount);
        const y = dimensions.padding.top + (klineHeight / klineLabelCount) * i;
        
        ctx.textAlign = 'right';
        ctx.fillText(price.toFixed(2), dimensions.padding.left - 10, y + 4);
      }
    }

    // MACD指标Y轴标签 - 使用动态范围
    if (visibleMACDRange.max !== visibleMACDRange.min) {
    const macdLabelCount = 4;
    for (let i = 0; i <= macdLabelCount; i++) {
        const value = visibleMACDRange.min + (visibleMACDRange.max - visibleMACDRange.min) * (1 - i / macdLabelCount);
      const y = dimensions.padding.top + klineHeight + (macdIndicatorHeight / macdLabelCount) * i;
      
      ctx.textAlign = 'right';
      ctx.fillText(value.toFixed(3), dimensions.padding.left - 10, y + 4);
      }
    }

    // X轴标签（日期）- 只显示可见范围内的日期
    if (macdData && macdData.dates.length > 0 && visibleRange) {
      const visibleDataLength = visibleRange.endIndex - visibleRange.startIndex + 1;
      const dateCount = Math.min(6, visibleDataLength);
      
      for (let i = 0; i < dateCount; i++) {
        const relativeIndex = Math.floor((visibleDataLength - 1) * i / (dateCount - 1));
        const actualIndex = visibleRange.startIndex + relativeIndex;
        const x = indexToX(actualIndex);
        const date = new Date(macdData.dates[actualIndex]);
        
        ctx.textAlign = 'center';
        ctx.fillText(
          date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' }),
          x,
          dimensions.height - 10
        );
      }
    }
  }, [visiblePriceRange, visibleMACDRange, dimensions, klineHeight, macdIndicatorHeight, macdData, visibleRange, indexToX]);

  // 绘制悬停时间线
  const drawHoverLine = useCallback((ctx: CanvasRenderingContext2D) => {
    if (mouseX === null || !macdData || !canvasRef.current) return;

    // 使用鼠标的实际X坐标，确保时间线与鼠标完全重合
    const x = mouseX;
    const canvasHeight = canvasRef.current.height;
    const paddingTop = 20; // 固定值，与 dimensions.padding.top 保持一致
    const paddingBottom = 60; // 固定值，与 dimensions.padding.bottom 保持一致
    
    
    // 绘制垂直时间线
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.8)';
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(x, paddingTop);
    ctx.lineTo(x, canvasHeight - paddingBottom);
    ctx.stroke();
    ctx.setLineDash([]);

    // 绘制时间点标记
    ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
    ctx.strokeStyle = '#2196F3';
    ctx.lineWidth = 2;
    ctx.beginPath();
    const endpointY = paddingTop + (canvasHeight - paddingTop - paddingBottom) / 2;
    ctx.arc(x, endpointY, 4, 0, 2 * Math.PI);
    ctx.fill();
    ctx.stroke();
  }, [mouseX, macdData]);

  // 主绘制函数
  const drawChart = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || !macdData) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // 清空画布
    ctx.clearRect(0, 0, dimensions.width, dimensions.height);

    // 设置背景
    ctx.fillStyle = 'rgba(10, 22, 40, 0.95)';
    ctx.fillRect(0, 0, dimensions.width, dimensions.height);

    // 绘制网格
    drawGrid(ctx);

    // 绘制K线图
    drawKlineChart(ctx);

    // 绘制MACD线
    drawMACDLines(ctx);

    // 绘制柱状图
    drawMACDHistogram(ctx);

    // 绘制信号标记
    drawSignals(ctx);

    // 绘制标签
    drawLabels(ctx);

    // 绘制悬停时间线
    drawHoverLine(ctx);

  }, [dimensions, macdData, drawGrid, drawKlineChart, drawMACDLines, drawMACDHistogram, drawSignals, drawLabels, drawHoverLine]);

  // 渲染防抖
  const renderTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  
  // 优化的重绘函数
  const debouncedDrawChart = useCallback(() => {
    if (renderTimeoutRef.current) {
      clearTimeout(renderTimeoutRef.current);
    }
    
    renderTimeoutRef.current = setTimeout(() => {
    drawChart();
    }, 16); // 约60fps
  }, [drawChart]);

  // 重绘图表 - 使用防抖版本
  useEffect(() => {
    debouncedDrawChart();
    
    return () => {
      if (renderTimeoutRef.current) {
        clearTimeout(renderTimeoutRef.current);
      }
    };
  }, [debouncedDrawChart, mouseX, visibleRange, isDragging, keyboardMode]);

  // 时间轴控制函数
  const moveTimeAxis = useCallback((direction: 'left' | 'right', step: number = 1) => {
    try {
      if (!visibleRange || !macdData) {
        console.warn('无法移动时间轴：缺少必要数据');
        return;
      }
      
      const stepSize = Math.max(1, Math.floor((visibleRange.endIndex - visibleRange.startIndex) * 0.1));
      const actualStep = step * stepSize;
      
      let newStartIndex = visibleRange.startIndex;
      let newEndIndex = visibleRange.endIndex;
      
      if (direction === 'left') {
        newStartIndex = Math.max(0, visibleRange.startIndex - actualStep);
        newEndIndex = Math.max(0, visibleRange.endIndex - actualStep);
      } else {
        newStartIndex = Math.min(macdData.dif.length - 1, visibleRange.startIndex + actualStep);
        newEndIndex = Math.min(macdData.dif.length - 1, visibleRange.endIndex + actualStep);
      }
      
      // 边界检查
      if (newStartIndex < 0 || newEndIndex >= macdData.dif.length || newStartIndex > newEndIndex) {
        console.warn('移动时间轴时发现边界异常:', { newStartIndex, newEndIndex, dataLength: macdData.dif.length });
        return;
      }
      
      setVisibleRange({ startIndex: newStartIndex, endIndex: newEndIndex });
    } catch (error) {
      console.error('移动时间轴失败:', error);
    }
  }, [visibleRange, macdData]);

  const jumpToTimeRange = useCallback((position: 'start' | 'end' | 'center') => {
    try {
      if (!visibleRange || !macdData) {
        console.warn('无法跳转时间范围：缺少必要数据');
        return;
      }
      
      const dataLength = macdData.dif.length;
      const rangeLength = visibleRange.endIndex - visibleRange.startIndex + 1;
      
      let newStartIndex: number;
      let newEndIndex: number;
      
      switch (position) {
        case 'start':
          newStartIndex = 0;
          newEndIndex = Math.min(dataLength - 1, rangeLength - 1);
          break;
        case 'end':
          newEndIndex = dataLength - 1;
          newStartIndex = Math.max(0, dataLength - rangeLength);
          break;
        case 'center':
          const centerIndex = Math.floor(dataLength / 2);
          newStartIndex = Math.max(0, centerIndex - Math.floor(rangeLength / 2));
          newEndIndex = Math.min(dataLength - 1, newStartIndex + rangeLength - 1);
          break;
        default:
          console.warn('无效的跳转位置:', position);
          return;
      }
      
      // 边界检查
      if (newStartIndex < 0 || newEndIndex >= dataLength || newStartIndex > newEndIndex) {
        console.warn('跳转时间范围时发现边界异常:', { newStartIndex, newEndIndex, dataLength });
        return;
      }
      
      setVisibleRange({ startIndex: newStartIndex, endIndex: newEndIndex });
    } catch (error) {
      console.error('跳转时间范围失败:', error);
    }
  }, [visibleRange, macdData]);

  const updateVisibleRange = useCallback((newRange: { startIndex: number; endIndex: number }) => {
    try {
      if (!macdData) {
        console.warn('无法更新可见范围：缺少MACD数据');
        return;
      }
      
      // 边界检查
      const dataLength = macdData.dif.length;
      const clampedRange = {
        startIndex: Math.max(0, Math.min(dataLength - 1, newRange.startIndex)),
        endIndex: Math.max(0, Math.min(dataLength - 1, newRange.endIndex))
      };
      
      // 确保startIndex <= endIndex
      if (clampedRange.startIndex > clampedRange.endIndex) {
        clampedRange.startIndex = clampedRange.endIndex;
      }
      
      // 最终检查
      if (clampedRange.startIndex < 0 || clampedRange.endIndex >= dataLength) {
        console.warn('更新可见范围时发现边界异常:', { clampedRange, dataLength });
        return;
      }
      
      setVisibleRange(clampedRange);
    } catch (error) {
      console.error('更新可见范围失败:', error);
    }
  }, [macdData]);

  // 处理鼠标按下事件（开始拖动）
  const handleMouseDown = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!macdData || !visibleRange) return;
    
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    
    const x = (event.clientX - rect.left) * (canvasRef.current?.width || 1) / rect.width;
    
    // 检查是否在图表区域内
    if (x >= dimensions.padding.left && x <= dimensions.width - dimensions.padding.right) {
      setIsDragging(true);
      setDragStartX(x);
      setDragStartRange({ ...visibleRange });
    }
  }, [macdData, visibleRange, dimensions]);

  // 处理鼠标移动事件（拖动过程）
  const handleMouseMove = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!macdData || !canvasRef.current) return;

    const rect = canvasRef.current.getBoundingClientRect();
    
    // 计算Canvas的缩放比例
    const scaleX = canvasRef.current.width / rect.width;
    const scaleY = canvasRef.current.height / rect.height;
    
    // 将鼠标坐标转换为Canvas内部坐标
    const x = (event.clientX - rect.left) * scaleX;
    const y = (event.clientY - rect.top) * scaleY;

    // 检查是否在画布区域内 - 使用实际画布尺寸
    if (canvasRef.current && (x < 0 || x > canvasRef.current.width || y < 0 || y > canvasRef.current.height)) {
      setHoveredIndex(null);
      setHoverPosition(null);
      setMouseX(null); // 清除时间线
      return;
    }

    // 如果正在拖动
    if (isDragging && dragStartX !== null && dragStartRange) {
      const deltaX = x - dragStartX;
      const dataLength = macdData.dif.length;
      const visibleDataLength = dragStartRange.endIndex - dragStartRange.startIndex + 1;
      
      // 计算拖动偏移的数据点数量
      const deltaDataPoints = Math.round((deltaX / chartWidth) * visibleDataLength);
      
      // 计算新的范围
      const newStartIndex = Math.max(0, Math.min(dataLength - visibleDataLength, dragStartRange.startIndex - deltaDataPoints));
      const newEndIndex = newStartIndex + visibleDataLength - 1;
      
      updateVisibleRange({ startIndex: newStartIndex, endIndex: newEndIndex });
    } else {
      // 正常的悬停逻辑
    // 检查是否在图表数据区域内（用于数据索引计算）
    const inDataArea = x >= dimensions.padding.left && x <= dimensions.width - dimensions.padding.right &&
                      y >= dimensions.padding.top && y <= dimensions.height - dimensions.padding.bottom;

    // 计算对应的数据索引
      const dataIndex = xToIndex(x);
    
    // 始终设置鼠标X坐标，让时间线跟随鼠标
    setMouseX(x);
    
    // 只有在数据区域内才设置数据索引和悬停位置
    if (inDataArea && dataIndex >= 0 && dataIndex < macdData.dif.length) {
      setHoveredIndex(dataIndex);
      setHoverPosition({ x: event.clientX, y: event.clientY });
    } else {
      setHoveredIndex(null);
      setHoverPosition(null);
    }
    }
  }, [macdData, dimensions, chartWidth, isDragging, dragStartX, dragStartRange, xToIndex, updateVisibleRange]);

  // 处理鼠标抬起事件（结束拖动）
  const handleMouseUp = useCallback(() => {
    setIsDragging(false);
    setDragStartX(null);
    setDragStartRange(null);
  }, []);

  // 鼠标事件节流
  const mouseMoveTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  
  // 节流的鼠标移动处理
  const throttledHandleMouseMove = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (mouseMoveTimeoutRef.current) {
      return; // 如果上一个事件还在处理中，跳过
    }
    
    mouseMoveTimeoutRef.current = setTimeout(() => {
      handleMouseMove(event);
      mouseMoveTimeoutRef.current = null;
    }, 16); // 约60fps
  }, [handleMouseMove]);

  // 处理键盘事件
  const handleKeyDown = useCallback((event: React.KeyboardEvent<HTMLCanvasElement>) => {
    if (!macdData || !visibleRange) return;
    
    // 防止默认行为
    event.preventDefault();
    
    switch (event.key) {
      case 'ArrowLeft':
        moveTimeAxis('left', 1);
        setKeyboardMode(true);
        break;
      case 'ArrowRight':
        moveTimeAxis('right', 1);
        setKeyboardMode(true);
        break;
      case 'Home':
        jumpToTimeRange('start');
        setKeyboardMode(true);
        break;
      case 'End':
        jumpToTimeRange('end');
        setKeyboardMode(true);
        break;
      case 'PageUp':
        moveTimeAxis('left', 3);
        setKeyboardMode(true);
        break;
      case 'PageDown':
        moveTimeAxis('right', 3);
        setKeyboardMode(true);
        break;
      default:
        return;
    }
  }, [macdData, visibleRange, moveTimeAxis, jumpToTimeRange]);

  // 处理键盘抬起事件
  const handleKeyUp = useCallback(() => {
    setKeyboardMode(false);
  }, []);

  // 添加全局键盘事件监听
  useEffect(() => {
    const handleGlobalKeyDown = (event: KeyboardEvent) => {
      // 只在图表获得焦点时响应键盘事件
      if (canvasRef.current && canvasRef.current === document.activeElement) {
        const reactEvent = event as any;
        handleKeyDown(reactEvent);
      }
    };

    const handleGlobalKeyUp = () => {
      setKeyboardMode(false);
    };

    document.addEventListener('keydown', handleGlobalKeyDown);
    document.addEventListener('keyup', handleGlobalKeyUp);

    return () => {
      document.removeEventListener('keydown', handleGlobalKeyDown);
      document.removeEventListener('keyup', handleGlobalKeyUp);
    };
  }, [handleKeyDown]);

  // 处理鼠标离开事件
  const handleMouseLeave = useCallback(() => {
    setHoveredIndex(null);
    setHoverPosition(null);
    setMouseX(null);
  }, []);

  // 处理信号点击
  const handleSignalClick = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!signals || !macdData) return;

    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;

    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    // 查找最近的信号点
    let closestSignal: MACDSignal | null = null;
    let minDistance = Infinity;

    signals.forEach(signal => {
      const signalIndex = macdData.dates.findIndex((date: string) => date === signal.timestamp);
      if (signalIndex === -1) return;

      const signalX = indexToX(signalIndex);
      const difValue = macdData.dif[signalIndex];
      const signalY = valueToY(difValue, 'macd');

      const distance = Math.sqrt(Math.pow(x - signalX, 2) + Math.pow(y - signalY, 2));
      
      if (distance < 15 && distance < minDistance) {
        minDistance = distance;
        closestSignal = signal;
      }
    });

    if (closestSignal) {
      setSelectedSignal(closestSignal);
      if (onSignalClick) {
        onSignalClick(closestSignal);
      }
    }
  }, [signals, macdData, indexToX, valueToY, onSignalClick]);

  // 渲染加载状态
  if (loading) {
    return (
      <div className={`ai-macd-chart loading ${className}`} ref={containerRef}>
        <div className="loading-spinner">
          <div className="spinner" />
          <p>正在进行AI MACD分析...</p>
        </div>
      </div>
    );
  }

  // 渲染错误状态
  if (error) {
    return (
      <div className={`ai-macd-chart error ${className}`} ref={containerRef}>
        <div className="error-message">
          <h4>AI MACD分析失败</h4>
          <p>{error}</p>
          <button onClick={loadAIMACDAnalysis} className="retry-button">
            重试
          </button>
        </div>
      </div>
    );
  }

  // 渲染无数据状态
  if (!macdData) {
    return (
      <div className={`ai-macd-chart no-data ${className}`} ref={containerRef}>
        <div className="no-data-message">
          <h4>暂无MACD数据</h4>
          <p>请检查股票代码或稍后重试</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`ai-macd-chart ${className}`} ref={containerRef}>
      {/* 图表标题 */}
      <div className="chart-header">
        <h3 className="chart-title">
          AI增强MACD分析 - {stockName} ({stockCode})
        </h3>
        <div className="chart-controls">
          <span className="period-badge">{period}</span>
          <button 
            onClick={loadAIMACDAnalysis} 
            className="refresh-button"
            disabled={loading}
          >
            🔄
          </button>
        </div>
      </div>

      {/* 信息面板 - 显示范围和操作说明 */}
      <div className="info-panel">
        {/* 交互提示 */}
        <div className="interaction-hints">
          <div className="hint-item">
            <span className="hint-icon">🖱️</span>
            <span className="hint-text">拖动查看历史数据</span>
          </div>
          <div className="hint-item">
            <span className="hint-icon">⌨️</span>
            <span className="hint-text">←→键移动时间轴</span>
          </div>
          <div className="hint-item">
            <span className="hint-icon">🏠</span>
            <span className="hint-text">Home/End快速定位</span>
          </div>
        </div>
      </div>


      {/* 交互状态指示器 */}
      {(isDragging || keyboardMode) && (
        <div className={`interaction-indicator ${isDragging ? 'dragging' : 'keyboard'}`}>
          {isDragging ? '🖱️ 拖动中...' : '⌨️ 键盘模式'}
        </div>
      )}

      {/* 首次使用提示 */}
      {showFirstTimeHint && !hintDismissed && (
        <motion.div
          className="first-time-hint"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          transition={{ duration: 0.5 }}
        >
          <div className="hint-content">
            <div className="hint-header">
              <span className="hint-icon">💡</span>
              <h4>欢迎使用AI增强MACD分析</h4>
              <button onClick={dismissHint} className="hint-close">×</button>
            </div>
            <div className="hint-body">
              <p>🎯 <strong>默认显示最近3个月数据</strong>，避免图表过于密集</p>
              <p>🖱️ <strong>拖动图表</strong>可以查看历史数据</p>
              <p>⌨️ <strong>使用键盘</strong>精确控制时间轴：</p>
              <ul>
                <li>← → 键：左右移动</li>
                <li>Home/End 键：快速定位到开始/结束</li>
                <li>Page Up/Down：快速移动</li>
              </ul>
              <p>📊 <strong>点击信号点</strong>查看详细信息</p>
            </div>
            <div className="hint-footer">
              <button onClick={dismissHint} className="hint-dismiss">
                我知道了
              </button>
              <button onClick={resetHint} className="hint-reset">
                重置提示
              </button>
            </div>
          </div>
        </motion.div>
      )}

      {/* 参数显示 */}
      <div className="macd-params">
        <span>MACD({macdParams.fast}, {macdParams.slow}, {macdParams.signal})</span>
      </div>

      {/* 图表画布 */}
      <div className="chart-container">
        <canvas
          ref={canvasRef}
          width={dimensions.width}
          height={dimensions.height}
          className="macd-canvas"
          tabIndex={0}
          onClick={handleSignalClick}
          onMouseDown={handleMouseDown}
          onMouseMove={throttledHandleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={handleMouseLeave}
          onKeyDown={handleKeyDown}
          onKeyUp={handleKeyUp}
        />
      </div>

      {/* 图例 */}
      <div className="chart-legend">
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#2196F3' }} />
          <span>DIF(快线)</span>
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#FF9800' }} />
          <span>DEA(慢线)</span>
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#F44336' }} />
          <span>正柱状图</span>
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#4CAF50' }} />
          <span>负柱状图</span>
        </div>
      </div>

      {/* 悬停时间提示 */}
      <AnimatePresence>
        {hoveredIndex !== null && hoverPosition && macdData && (
          <motion.div
            className="hover-tooltip"
            style={{
              position: 'absolute',
              right: '20px',
              top: '20px',
              zIndex: 1000,
              pointerEvents: 'none'
            }}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ duration: 0.15 }}
          >
            <div className="tooltip-content">
              <div className="tooltip-date">
                {new Date(macdData.dates[hoveredIndex]).toLocaleDateString('zh-CN', {
                  year: 'numeric',
                  month: 'short',
                  day: 'numeric',
                  weekday: 'short'
                })}
              </div>
              <div className="tooltip-values">
                {/* K线数据 */}
                {klineData[hoveredIndex] && (
                  <>
                    <div>
                      <span>日期:</span>
                      <span>{klineData[hoveredIndex].date}</span>
                    </div>
                    <div>
                      <span>开盘价:</span>
                      <span>{klineData[hoveredIndex].open.toFixed(2)}</span>
                    </div>
                    <div>
                      <span>收盘价:</span>
                      <span>{klineData[hoveredIndex].close.toFixed(2)}</span>
                    </div>
                    <div>
                      <span>最高价:</span>
                      <span>{klineData[hoveredIndex].high.toFixed(2)}</span>
                    </div>
                    <div>
                      <span>最低价:</span>
                      <span>{klineData[hoveredIndex].low.toFixed(2)}</span>
                    </div>
                    <div>
                      <span>成交量:</span>
                      <span>{(klineData[hoveredIndex].volume / 10000).toFixed(0)}万</span>
                    </div>
                  </>
                )}
                {/* MACD数据 */}
                <div>
                  <span>DIF:</span>
                  <span>{macdData.dif[hoveredIndex]?.toFixed(3)}</span>
                </div>
                <div>
                  <span>DEA:</span>
                  <span>{macdData.dea[hoveredIndex]?.toFixed(3)}</span>
                </div>
                <div>
                  <span>MACD:</span>
                  <span>{macdData.macdHist[hoveredIndex]?.toFixed(3)}</span>
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 信号详情弹窗 */}
      <AnimatePresence>
        {selectedSignal && (
          <motion.div
            className="signal-popup"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ duration: 0.2 }}
          >
            <div className="popup-header">
              <h4>{aiMacdService.formatSignalForDisplay(selectedSignal).type}</h4>
              <button 
                onClick={() => setSelectedSignal(null)}
                className="close-button"
              >
                ×
              </button>
            </div>
            <div className="popup-content">
              <p><strong>时间:</strong> {selectedSignal.timestamp}</p>
              <p><strong>强度:</strong> {aiMacdService.formatSignalForDisplay(selectedSignal).strength}</p>
              <p><strong>置信度:</strong> {aiMacdService.formatSignalForDisplay(selectedSignal).confidence}</p>
              <p><strong>描述:</strong> {selectedSignal.type}</p>
              <p><strong>AI建议:</strong> {selectedSignal.ai_advice}</p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default AIMACDChart;
