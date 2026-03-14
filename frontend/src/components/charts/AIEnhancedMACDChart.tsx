/**
 * AI增强MACD图表组件
 * ==================
 * 
 * 功能特性：
 * - 智能信号标注
 * - 交互式信号探索
 * - 实时信号提醒
 * - 多时间框架显示
 * - AI分析结果展示
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { macdDrawingService, MACDDrawingConfig } from '../../services/macdDrawingService';
import { IntegratedMACDData } from '../../services/technicalIndicatorService';
import './AIEnhancedMACDChart.css';

// 类型定义
interface KlineData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface AISignal {
  id: string;
  type: string;
  position: 'bullish' | 'bearish' | 'neutral';
  strength: number;
  confidence: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  timestamp: string;
  dif_value: number;
  dea_value: number;
  histogram_value: number;
  ai_advice: string;
  technical_factors: Record<string, number>;
  timeframe: string;
}

interface MultiTimeframeData {
  timeframe: string;
  signals: AISignal[];
  strength: {
    strength: number;
    confidence: number;
    risk_level: string;
    ai_advice: string;
    market_context: string;
  };
}

interface AIEnhancedMACDResult {
  stock_code: string;
  stock_name: string;
  multi_timeframe_data: MultiTimeframeData[];
  fused_signals: AISignal[];
  overall_recommendation: string;
  overall_confidence: number;
  risk_assessment: string;
  ai_insights: string;
}

interface AIEnhancedMACDChartProps {
  stockCode: string;
  stockName: string;
  klineData: KlineData[];
  macdData?: IntegratedMACDData;
  aiAnalysis: AIEnhancedMACDResult | null;
  timeframes: string[];
  onSignalClick?: (signal: AISignal) => void;
  showAIInsights?: boolean;
  height?: number;
  className?: string;
}

interface ChartDimensions {
  width: number;
  height: number;
  padding: {
    top: number;
    right: number;
    bottom: number;
    left: number;
  };
}

interface VisibleRange {
  startIndex: number;
  endIndex: number;
}

const AIEnhancedMACDChart: React.FC<AIEnhancedMACDChartProps> = ({
  stockCode,
  stockName,
  klineData,
  macdData,
  aiAnalysis,
  timeframes = ['1m', '5m', '15m', '1h', '1d'],
  onSignalClick,
  showAIInsights = true,
  height = 600,
  className = ''
}) => {
  // 状态管理
  const [dimensions, setDimensions] = useState<ChartDimensions>({
    width: 0,
    height: height,
    padding: { top: 20, right: 5, bottom: 60, left: 20 }
  });
  
  const [visibleRange, setVisibleRange] = useState<VisibleRange>({
    startIndex: 0,
    endIndex: 100
  });
  
  const [selectedSignal, setSelectedSignal] = useState<AISignal | null>(null);
  const [hoveredSignal, setHoveredSignal] = useState<AISignal | null>(null);
  const [showSignalDetails, setShowSignalDetails] = useState(false);
  const [selectedTimeframe, setSelectedTimeframe] = useState<string>('1d');
  
  // 引用
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  
  // 计算图表尺寸
  const chartWidth = dimensions.width - dimensions.padding.left - dimensions.padding.right;
  const chartHeight = dimensions.height - dimensions.padding.top - dimensions.padding.bottom;
  const macdChartHeight = chartHeight * 0.3;
  const mainChartHeight = chartHeight * 0.7;
  
  // 获取当前时间框架的数据
  const currentTimeframeData = aiAnalysis?.multi_timeframe_data.find(
    data => data.timeframe === selectedTimeframe
  );
  
  // 坐标转换函数
  const indexToX = useCallback((index: number) => {
    const visibleData = klineData.slice(visibleRange.startIndex, visibleRange.endIndex);
    const barWidth = chartWidth / visibleData.length;
    return dimensions.padding.left + (index - visibleRange.startIndex) * barWidth + barWidth / 2;
  }, [chartWidth, dimensions.padding.left, visibleRange, klineData.length]);
  
  const priceToY = useCallback((price: number) => {
    const visibleData = klineData.slice(visibleRange.startIndex, visibleRange.endIndex);
    const prices = visibleData.map(d => d.close);
    const minPrice = Math.min(...prices);
    const maxPrice = Math.max(...prices);
    const range = maxPrice - minPrice;
    
    return dimensions.padding.top + mainChartHeight - 
           ((price - minPrice) / range) * mainChartHeight;
  }, [mainChartHeight, dimensions.padding.top, visibleRange, klineData]);
  
  const macdValueToY = useCallback((value: number) => {
    const macdRange = { min: -0.1, max: 0.1 }; // 简化的MACD范围
    const range = macdRange.max - macdRange.min;
    
    return dimensions.padding.top + mainChartHeight + 
           ((value - macdRange.min) / range) * macdChartHeight;
  }, [macdChartHeight, dimensions.padding.top, mainChartHeight]);
  
  // 绘制K线图
  const drawKlineChart = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!klineData.length) return;
    
    const visibleData = klineData.slice(visibleRange.startIndex, visibleRange.endIndex);
    const barWidth = chartWidth / visibleData.length;
    
    ctx.clearRect(0, 0, dimensions.width, dimensions.height);
    
    // 绘制K线
    visibleData.forEach((item, index) => {
      const x = indexToX(visibleRange.startIndex + index);
      const openY = priceToY(item.open);
      const closeY = priceToY(item.close);
      const highY = priceToY(item.high);
      const lowY = priceToY(item.low);
      
      const isUp = item.close >= item.open;
      ctx.strokeStyle = isUp ? '#00C853' : '#FF1744';
      ctx.fillStyle = isUp ? '#00C853' : '#FF1744';
      ctx.lineWidth = 1;
      
      // 绘制影线
      ctx.beginPath();
      ctx.moveTo(x, highY);
      ctx.lineTo(x, lowY);
      ctx.stroke();
      
      // 绘制实体
      const bodyHeight = Math.abs(closeY - openY);
      const bodyTop = Math.min(openY, closeY);
      
      if (isUp) {
        ctx.strokeRect(x - barWidth * 0.4, bodyTop, barWidth * 0.8, bodyHeight);
      } else {
        ctx.fillRect(x - barWidth * 0.4, bodyTop, barWidth * 0.8, bodyHeight);
      }
    });
  }, [klineData, visibleRange, indexToX, priceToY, chartWidth, dimensions]);
  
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
  
  // 绘制AI信号标注
  const drawAISignalAnnotations = useCallback((ctx: CanvasRenderingContext2D) => {
    if (!currentTimeframeData?.signals) return;
    
    currentTimeframeData.signals.forEach(signal => {
      const signalIndex = klineData.findIndex(item => 
        new Date(item.date).getTime() >= new Date(signal.timestamp).getTime()
      );
      
      if (signalIndex === -1 || signalIndex < visibleRange.startIndex || signalIndex >= visibleRange.endIndex) {
        return;
      }
      
      const x = indexToX(signalIndex);
      const y = priceToY(klineData[signalIndex].close);
      
      // 信号强度颜色
      const strengthColor = signal.strength > 80 ? '#4CAF50' : 
                           signal.strength > 60 ? '#FF9800' : '#F44336';
      
      // 绘制信号点
      ctx.fillStyle = strengthColor;
      ctx.beginPath();
      ctx.arc(x, y, 6, 0, 2 * Math.PI);
      ctx.fill();
      
      // 绘制信号边框
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 2;
      ctx.stroke();
      
      // 绘制信号类型图标
      ctx.fillStyle = '#FFFFFF';
      ctx.font = '12px Arial';
      ctx.textAlign = 'center';
      
      let icon = '';
      switch (signal.type) {
        case 'golden_cross':
          icon = '↗';
          break;
        case 'death_cross':
          icon = '↘';
          break;
        case 'zero_line_cross_up':
          icon = '↑';
          break;
        case 'zero_line_cross_down':
          icon = '↓';
          break;
        default:
          icon = '●';
      }
      
      ctx.fillText(icon, x, y + 4);
    });
  }, [currentTimeframeData, klineData, visibleRange, indexToX, priceToY]);
  
  // 处理信号点击
  const handleSignalClick = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!currentTimeframeData?.signals) return;
    
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    
    // 检查是否点击了信号点
    currentTimeframeData.signals.forEach(signal => {
      const signalIndex = klineData.findIndex(item => 
        new Date(item.date).getTime() >= new Date(signal.timestamp).getTime()
      );
      
      if (signalIndex === -1 || signalIndex < visibleRange.startIndex || signalIndex >= visibleRange.endIndex) {
        return;
      }
      
      const signalX = indexToX(signalIndex);
      const signalY = priceToY(klineData[signalIndex].close);
      
      const distance = Math.sqrt((x - signalX) ** 2 + (y - signalY) ** 2);
      
      if (distance <= 10) {
        setSelectedSignal(signal);
        setShowSignalDetails(true);
        onSignalClick?.(signal);
      }
    });
  }, [currentTimeframeData, klineData, visibleRange, indexToX, priceToY, onSignalClick]);
  
  // 处理信号悬停
  const handleSignalHover = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!currentTimeframeData?.signals) return;
    
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    
    let foundSignal: AISignal | null = null;
    
    currentTimeframeData.signals.forEach(signal => {
      const signalIndex = klineData.findIndex(item => 
        new Date(item.date).getTime() >= new Date(signal.timestamp).getTime()
      );
      
      if (signalIndex === -1 || signalIndex < visibleRange.startIndex || signalIndex >= visibleRange.endIndex) {
        return;
      }
      
      const signalX = indexToX(signalIndex);
      const signalY = priceToY(klineData[signalIndex].close);
      
      const distance = Math.sqrt((x - signalX) ** 2 + (y - signalY) ** 2);
      
      if (distance <= 10) {
        foundSignal = signal;
      }
    });
    
    setHoveredSignal(foundSignal);
  }, [currentTimeframeData, klineData, visibleRange, indexToX, priceToY]);
  
  // 绘制图表
  const drawChart = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    // 设置画布尺寸
    canvas.width = dimensions.width;
    canvas.height = dimensions.height;
    
    // 绘制图表
    drawKlineChart(ctx);
    drawMACDLines(ctx);
    drawAISignalAnnotations(ctx);
  }, [dimensions, drawKlineChart, drawMACDLines, drawAISignalAnnotations]);
  
  // 更新尺寸
  useEffect(() => {
    const updateDimensions = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        setDimensions(prev => ({
          ...prev,
          width: rect.width
        }));
      }
    };
    
    updateDimensions();
    window.addEventListener('resize', updateDimensions);
    
    return () => {
      window.removeEventListener('resize', updateDimensions);
    };
  }, []);
  
  // 绘制图表
  useEffect(() => {
    drawChart();
  }, [drawChart]);
  
  // 更新可见范围
  useEffect(() => {
    if (klineData.length > 0) {
      setVisibleRange({
        startIndex: Math.max(0, klineData.length - 100),
        endIndex: klineData.length
      });
    }
  }, [klineData.length]);
  
  return (
    <div className={`ai-enhanced-macd-chart ${className}`} ref={containerRef}>
      {/* 图表头部 */}
      <div className="chart-header">
        <div className="stock-info">
          <h3 className="stock-name">{stockName}</h3>
          <span className="stock-code">{stockCode}</span>
        </div>
        
        <div className="timeframe-selector">
          {timeframes.map(timeframe => (
            <button
              key={timeframe}
              className={`timeframe-btn ${selectedTimeframe === timeframe ? 'active' : ''}`}
              onClick={() => setSelectedTimeframe(timeframe)}
            >
              {timeframe}
            </button>
          ))}
        </div>
        
        {aiAnalysis && (
          <div className="ai-summary">
            <div className="recommendation">
              <span className="label">AI推荐:</span>
              <span className={`value ${aiAnalysis.overall_recommendation}`}>
                {aiAnalysis.overall_recommendation}
              </span>
            </div>
            <div className="confidence">
              <span className="label">置信度:</span>
              <span className="value">{(aiAnalysis.overall_confidence * 100).toFixed(1)}%</span>
            </div>
          </div>
        )}
      </div>
      
      {/* 主图表 */}
      <div className="chart-container">
        <canvas
          ref={canvasRef}
          className="chart-canvas"
          onClick={handleSignalClick}
          onMouseMove={handleSignalHover}
          style={{ width: dimensions.width, height: dimensions.height }}
        />
        
        {/* 悬停信号提示 */}
        <AnimatePresence>
          {hoveredSignal && (
            <motion.div
              className="signal-tooltip"
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.8 }}
              style={{
                left: '50%',
                top: '20px',
                transform: 'translateX(-50%)'
              }}
            >
              <div className="tooltip-header">
                <span className="signal-type">{hoveredSignal.type}</span>
                <span className="signal-position">{hoveredSignal.position}</span>
              </div>
              <div className="tooltip-content">
                <div className="strength">
                  <span>强度: {hoveredSignal.strength.toFixed(1)}</span>
                </div>
                <div className="confidence">
                  <span>置信度: {(hoveredSignal.confidence * 100).toFixed(1)}%</span>
                </div>
                <div className="risk">
                  <span>风险: {hoveredSignal.risk_level}</span>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      
      {/* 信号详情面板 */}
      <AnimatePresence>
        {showSignalDetails && selectedSignal && (
          <motion.div
            className="signal-details-panel"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
          >
            <div className="panel-header">
              <h4>信号详情</h4>
              <button
                className="close-btn"
                onClick={() => setShowSignalDetails(false)}
              >
                ×
              </button>
            </div>
            
            <div className="panel-content">
              <div className="signal-info">
                <div className="info-row">
                  <span className="label">信号类型:</span>
                  <span className="value">{selectedSignal.type}</span>
                </div>
                <div className="info-row">
                  <span className="label">信号方向:</span>
                  <span className={`value ${selectedSignal.position}`}>
                    {selectedSignal.position}
                  </span>
                </div>
                <div className="info-row">
                  <span className="label">信号强度:</span>
                  <span className="value">{selectedSignal.strength.toFixed(1)}</span>
                </div>
                <div className="info-row">
                  <span className="label">置信度:</span>
                  <span className="value">{(selectedSignal.confidence * 100).toFixed(1)}%</span>
                </div>
                <div className="info-row">
                  <span className="label">风险等级:</span>
                  <span className={`value risk-${selectedSignal.risk_level}`}>
                    {selectedSignal.risk_level}
                  </span>
                </div>
              </div>
              
              <div className="technical-factors">
                <h5>技术因子</h5>
                {Object.entries(selectedSignal.technical_factors).map(([factor, value]) => (
                  <div key={factor} className="factor-row">
                    <span className="factor-name">{factor}</span>
                    <div className="factor-bar">
                      <div 
                        className="factor-fill"
                        style={{ width: `${value * 100}%` }}
                      />
                    </div>
                    <span className="factor-value">{(value * 100).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
              
              <div className="ai-advice">
                <h5>AI建议</h5>
                <p>{selectedSignal.ai_advice}</p>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
      
      {/* AI洞察面板 */}
      {showAIInsights && aiAnalysis && (
        <div className="ai-insights-panel">
          <h4>AI洞察</h4>
          <div className="insights-content">
            <p>{aiAnalysis.ai_insights}</p>
          </div>
          
          <div className="insights-metrics">
            <div className="metric">
              <span className="metric-label">整体推荐</span>
              <span className={`metric-value ${aiAnalysis.overall_recommendation}`}>
                {aiAnalysis.overall_recommendation}
              </span>
            </div>
            <div className="metric">
              <span className="metric-label">风险评估</span>
              <span className={`metric-value risk-${aiAnalysis.risk_assessment}`}>
                {aiAnalysis.risk_assessment}
              </span>
            </div>
            <div className="metric">
              <span className="metric-label">融合信号</span>
              <span className="metric-value">{aiAnalysis.fused_signals.length}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AIEnhancedMACDChart;
