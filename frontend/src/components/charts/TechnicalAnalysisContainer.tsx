/**
 * 技术分析容器组件 - 五个独立图表竖向排列
 * ===========================================
 * 
 * 功能特性：
 * - 五个独立技术指标图表竖向排列
 * - 统一的时间轴控制（最新五个月数据范围）
 * - 键盘事件处理和分发
 * - 数据获取和分发给子组件
 * - 响应式布局管理
 * 
 * 图表排列顺序：
 * 1. K线图（包括MA5、MA10、MA20、MA30）
 * 2. MACD图（DIF、DEA、MACD柱状线）
 * 3. RSI图（6日、12日、24日RSI）
 * 4. KDJ图（K值、D值、J值）
 * 5. BOLL图（上轨、中轨、下轨+K线叠加）
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion } from 'framer-motion';
import StockSearchSelect from '../StockSearchSelect';
import './TechnicalAnalysisContainer.css';
import '../../styles/StockSearchSelect.css';

// 导入子图表组件
import KlineChart from './KlineChart';
import MACDChart from './MACDChart';
import RSIChart from './RSIChart';
import KDJChart from './KDJChart';
import BOLLChart from './BOLLChart';

// 导入Hooks
import { useTechnicalDataProvider } from '../../hooks/useTechnicalDataProvider';
import { useTimeAxisManager } from '../../hooks/useTimeAxisManager';
import { useContainerHeightManager } from '../../hooks/useContainerHeightManager';

// 导入性能监控
import { startTiming, endTiming, recordPerformanceEvent } from '../../utils/performanceMonitor';

// 数据类型定义
export interface TechnicalAnalysisData {
  klineData: KlineDataItem[];
  macdData: MACDData;
  rsiData: RSIData;
  kdjData: KDJData;
  bollData: BOLLData;
  movingAverages: MovingAverageData;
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

export interface MACDData {
  dif: number[];
  dea: number[];
  histogram: number[];
  dates: string[];
}

export interface RSIData {
  rsi6: number[];
  rsi12: number[];
  rsi24: number[];
  dates: string[];
}

export interface KDJData {
  k: number[];
  d: number[];
  j: number[];
  dates: string[];
}

export interface BOLLData {
  upper: number[];
  middle: number[];
  lower: number[];
  dates: string[];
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
interface TechnicalAnalysisContainerProps {
  stockCode: string;
  stockName: string;
  period?: string;
  className?: string;
  height?: number;
  onDataLoad?: (data: TechnicalAnalysisData) => void;
  onError?: (error: string) => void;
  onStockSelect?: (stock: { code: string; name: string }) => void;
  defaultVisibleMonths?: number; // 默认显示月数（默认5个月）
}

const TechnicalAnalysisContainer: React.FC<TechnicalAnalysisContainerProps> = ({
  stockCode,
  stockName,
  period = 'daily',
  className = '',
  height = 2000,
  onDataLoad,
  onError,
  onStockSelect,
  defaultVisibleMonths = 5
}) => {
  // 状态管理
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<TechnicalAnalysisData | null>(null);
  
  // 容器引用
  const containerRef = useRef<HTMLDivElement>(null);
  
  // 使用自定义Hooks
  const {
    technicalData,
    loading: dataLoading,
    error: dataError,
    refreshData
  } = useTechnicalDataProvider(stockCode, period);
  
  // 计算默认可见数据长度：每月约22个交易日
  const defaultVisibleLength = defaultVisibleMonths * 22;
  
  const {
    timeAxisState,
    moveTimeAxis,
    jumpToTimeRange,
    resetTimeAxis
  } = useTimeAxisManager(technicalData?.klineData?.length || 0, {
    defaultVisibleLength
  });
  
  // 使用容器高度管理器
  const {
    chartHeights,
    viewportInfo,
    isAnimating,
    updateHeights,
    setCustomHeights,
    resetToDefault
  } = useContainerHeightManager({
    minChartHeight: 300,
    maxChartHeight: 800,
    headerHeight: 80,
    paddingHeight: 40,
    animationDuration: 300
  });

  // 使用ref存储最新的回调函数引用，避免依赖问题
  const onDataLoadRef = useRef(onDataLoad);
  const stockCodeRef = useRef(stockCode);
  const onErrorRef = useRef(onError);
  
  // 更新refs
  useEffect(() => {
    onDataLoadRef.current = onDataLoad;
    stockCodeRef.current = stockCode;
    onErrorRef.current = onError;
  });

  // 处理数据加载
  useEffect(() => {
    if (technicalData) {
      startTiming('data-processing');
      setData(technicalData);
      setLoading(false);
      setError(null);
      onDataLoadRef.current?.(technicalData);
      
      // 记录数据处理性能
      const processingTime = endTiming('data-processing', 'data', {
        dataCount: technicalData.klineData.length,
        indicatorsCount: Object.keys(technicalData).length - 2 // 排除klineData和metadata
      });
      
      recordPerformanceEvent({
        type: 'data',
        name: 'technical-data-loaded',
        startTime: performance.now() - processingTime,
        endTime: performance.now(),
        duration: processingTime,
        metadata: {
          stockCode: stockCodeRef.current,
          dataCount: technicalData.klineData.length
        }
      });
    }
  }, [technicalData]); // 只依赖technicalData，避免无限循环

  // 处理错误
  useEffect(() => {
    if (dataError) {
      setError(dataError);
      setLoading(false);
      onErrorRef.current?.(dataError);
    }
  }, [dataError]); // 只依赖dataError，避免无限循环

  // 处理加载状态
  useEffect(() => {
    setLoading(dataLoading);
  }, [dataLoading]);

  // 设置CSS变量以控制图表高度
  useEffect(() => {
    if (containerRef.current) {
      startTiming('layout-calculation');
      
      const container = containerRef.current;
      container.style.setProperty('--kline-height', `${chartHeights.kline}px`);
      container.style.setProperty('--macd-height', `${chartHeights.macd}px`);
      container.style.setProperty('--rsi-height', `${chartHeights.rsi}px`);
      container.style.setProperty('--kdj-height', `${chartHeights.kdj}px`);
      container.style.setProperty('--boll-height', `${chartHeights.boll}px`);
      container.style.setProperty('--animation-duration', '300ms');
      container.style.setProperty('--min-chart-height', '300px');
      
      // 响应式高度设置
      if (viewportInfo.isMobile) {
        container.style.setProperty('--min-chart-height-mobile', '200px');
      } else if (viewportInfo.isTablet) {
        container.style.setProperty('--min-chart-height-tablet', '250px');
      }
      
      // 记录布局计算性能
      const layoutTime = endTiming('layout-calculation', 'layout', {
        totalHeight: chartHeights.total,
        viewportType: viewportInfo.deviceType
      });
      
      recordPerformanceEvent({
        type: 'layout',
        name: 'chart-layout-updated',
        startTime: performance.now() - layoutTime,
        endTime: performance.now(),
        duration: layoutTime,
        metadata: {
          chartHeights,
          viewportInfo
        }
      });
    }
  }, [chartHeights.kline, chartHeights.macd, chartHeights.rsi, chartHeights.kdj, chartHeights.boll, chartHeights.total, viewportInfo.isMobile, viewportInfo.isTablet, viewportInfo.deviceType]); // 只依赖具体的值，避免对象引用问题

  // 使用ref存储最新的函数引用，避免依赖问题
  const dataRef = useRef(data);
  const timeAxisStateRef = useRef(timeAxisState);
  const moveTimeAxisRef = useRef(moveTimeAxis);
  const jumpToTimeRangeRef = useRef(jumpToTimeRange);
  
  // 更新refs
  useEffect(() => {
    dataRef.current = data;
    timeAxisStateRef.current = timeAxisState;
    moveTimeAxisRef.current = moveTimeAxis;
    jumpToTimeRangeRef.current = jumpToTimeRange;
  });

  // 键盘事件处理 - 使用ref避免依赖问题
  const handleKeyDown = useCallback((event: KeyboardEvent) => {
    if (!dataRef.current || !timeAxisStateRef.current) return;
    
    // 如果用户在输入框中输入，不拦截键盘事件
    const target = event.target as HTMLElement;
    if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) {
      return;
    }
    
    // 防止默认行为
    event.preventDefault();
    
    switch (event.key) {
      case 'ArrowLeft':
        moveTimeAxisRef.current?.('left', 1);
        break;
      case 'ArrowRight':
        moveTimeAxisRef.current?.('right', 1);
        break;
      case 'Home':
        jumpToTimeRangeRef.current?.('start');
        break;
      case 'End':
        jumpToTimeRangeRef.current?.('end');
        break;
      case 'PageUp':
        moveTimeAxisRef.current?.('left', 10);
        break;
      case 'PageDown':
        moveTimeAxisRef.current?.('right', 10);
        break;
      default:
        return;
    }
  }, []); // 空依赖数组，避免无限循环

  // 添加全局键盘事件监听
  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, []); // 移除handleKeyDown依赖，避免无限循环

  // 刷新数据
  const handleRefresh = useCallback(() => {
    refreshData();
  }, [refreshData]);

  // 渲染加载状态
  if (loading) {
    return (
      <div className={`technical-analysis-container ${className}`} ref={containerRef}>
        <div className="loading-overlay">
          <div className="loading-content">
            <div className="loading-spinner" />
            <span className="loading-text">加载技术分析数据...</span>
          </div>
        </div>
      </div>
    );
  }

  // 渲染错误状态
  if (error) {
    return (
      <div className={`technical-analysis-container ${className}`} ref={containerRef}>
        <div className="error-overlay">
          <div className="error-content">
            <div className="error-icon">⚠️</div>
            <span className="error-text">{error}</span>
            <button className="retry-button" onClick={handleRefresh}>
              重试
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 渲染图表内容
  if (!data) {
    return (
      <div className={`technical-analysis-container ${className}`} ref={containerRef}>
        <div className="no-data-overlay">
          <div className="no-data-content">
            <span className="no-data-text">暂无数据</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      className={`technical-analysis-container ${className} ${isAnimating ? 'height-transitioning' : ''}`}
      ref={containerRef}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      style={{ height }}
    >
      {/* 图表标题和控制栏 */}
      <div className="chart-header">
        <div className="chart-title">
          <h3>{stockName} ({stockCode}) - 技术分析</h3>
        </div>
        {/* 股票搜索框 */}
        {onStockSelect && (
          <div className="stock-search-wrapper">
            <StockSearchSelect
              onChange={() => {}}
              onMatch={onStockSelect}
              type="code"
              placeholder="输入股票代码或名称搜索"
            />
          </div>
        )}
        <div className="chart-controls">
          <button 
            className="refresh-button" 
            onClick={handleRefresh}
            title="刷新数据"
          >
            🔄
          </button>
          <div className="time-range-info">
            <span>时间范围: 最新五个月</span>
            <span>数据量: {data.klineData.length} 条</span>
            <span>视口: {viewportInfo.width}×{viewportInfo.height}</span>
            <span>总高度: {chartHeights.total}px</span>
          </div>
        </div>
      </div>

      {/* 五个独立图表竖向排列 */}
      <div className="charts-grid">
        {/* 1. K线图 */}
        <div className="chart-item kline-chart">
          <div className="chart-label">K线图 + 移动平均线</div>
        <KlineChart
          data={data.klineData}
          movingAverages={data.movingAverages}
          timeAxisState={timeAxisState!}
          stockCode={stockCode}
          stockName={stockName}
          period={period}
        />
        </div>

        {/* 2. MACD图 */}
        <div className="chart-item macd-chart">
          <div className="chart-label">MACD指标</div>
          <MACDChart
            data={data.macdData}
            timeAxisState={timeAxisState!}
            stockCode={stockCode}
            stockName={stockName}
            period={period}
          />
        </div>

        {/* 3. RSI图 */}
        <div className="chart-item rsi-chart">
          <div className="chart-label">RSI指标</div>
          <RSIChart
            data={data.rsiData}
            timeAxisState={timeAxisState!}
            stockCode={stockCode}
            stockName={stockName}
            period={period}
          />
        </div>

        {/* 4. KDJ图 */}
        <div className="chart-item kdj-chart">
          <div className="chart-label">KDJ指标</div>
          <KDJChart
            data={data.kdjData}
            timeAxisState={timeAxisState!}
            stockCode={stockCode}
            stockName={stockName}
            period={period}
          />
        </div>

        {/* 5. BOLL图 */}
        <div className="chart-item boll-chart">
          <div className="chart-label">BOLL指标</div>
          <BOLLChart
            data={data.bollData}
            klineData={data.klineData}
            timeAxisState={timeAxisState!}
            stockCode={stockCode}
            stockName={stockName}
            period={period}
          />
        </div>
      </div>

      {/* 键盘操作提示 - 持续显示 */}
      <div className="keyboard-hint">
        <span>← → 移动时间轴 | Home/End 跳转 | Page Up/Down 快速移动</span>
      </div>
    </motion.div>
  );
};

export { TechnicalAnalysisContainer };
export default TechnicalAnalysisContainer;
