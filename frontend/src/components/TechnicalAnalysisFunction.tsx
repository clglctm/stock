/**
 * 技术分析功能组件
 * ================
 *
 * 功能特性：
 * - 根据选择的功能ID显示不同的分析内容
 * - 支持K线图、趋势指标、动量指标、波动性指标
 * - 右侧全屏展示图形
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { TechnicalAnalysisContainer } from './charts/TechnicalAnalysisContainer';
import ReportDisplaySection, {
  ReportDisplaySectionRef,
} from './ReportDisplaySection';
import PredictionResultSummary from './prediction/PredictionResultSummary';
import MarketSentimentScore from './MarketSentimentScore';
import { indicatorDataConverter } from '../services/indicatorDataConverter';
import './TechnicalAnalysisFunction.css';

// 导入AI MACD相关类型
import { MACDSignal, AIAnalysis } from '../services/aiMacdService';
import { UnifiedChartData } from '../services/unifiedDataService';

// 功能配置接口
interface FunctionConfig {
  id: string;
  name: string;
  category: 'kline' | 'trend' | 'momentum' | 'volatility';
  description: string;
  defaultIndicators: string[];
  chartType: 'kline' | 'line' | 'bar' | 'mixed';
}

// 组件属性接口
interface TechnicalAnalysisFunctionProps {
  functionId: string | null;
  stockCode?: string;
  stockName?: string;
  className?: string;
  // 新增参数
  initialData?: {
    klineData: any[];
    indicators: any[];
    movingAverages: any[];
    unifiedData?: UnifiedChartData;
  };
  skipDataLoading?: boolean; // 是否跳过数据加载
  // 新增功能按钮相关属性
  onKNNPrediction?: (stockCode: string, stockName: string) => void;
  onUpdateReport?: () => void;
  knnLoading?: boolean;
  reportLoading?: boolean;
  // 新增AI报告组件引用
  reportSectionRef?: React.RefObject<ReportDisplaySectionRef>;
  // 新增KNN预测相关属性
  showKNNPrediction?: boolean;
  knnPredictionResult?: any; // MultiplePredictionResult | null
  knnPredictionError?: string | null;
  // 新增指数模式支持
  isIndexMode?: boolean;
}

// 功能配置映射
const FUNCTION_CONFIGS: Record<string, FunctionConfig> = {
  // K线图功能
  kline_basic: {
    id: 'kline_basic',
    name: '基础K线图',
    category: 'kline',
    description: '显示股票的基础K线图，包含价格走势和成交量',
    defaultIndicators: ['MA'],
    chartType: 'kline',
  },
  kline_advanced: {
    id: 'kline_advanced',
    name: '高级K线图',
    category: 'kline',
    description: '包含多种技术指标的K线图分析',
    defaultIndicators: ['MA', 'EMA', 'MACD'],
    chartType: 'kline',
  },

  // 趋势指标
  ma_indicators: {
    id: 'ma_indicators',
    name: '移动平均线',
    category: 'trend',
    description: 'MA、EMA等移动平均线趋势分析',
    defaultIndicators: ['MA', 'EMA'],
    chartType: 'mixed',
  },
  trend_lines: {
    id: 'trend_lines',
    name: '趋势线',
    category: 'trend',
    description: '支撑线、阻力线等趋势分析',
    defaultIndicators: ['MA'],
    chartType: 'kline',
  },

  // 动量指标
  macd: {
    id: 'macd',
    name: 'MACD指标',
    category: 'momentum',
    description: '平滑异同移动平均线动量分析',
    defaultIndicators: ['MACD'],
    chartType: 'mixed',
  },
  rsi: {
    id: 'rsi',
    name: 'RSI指标',
    category: 'momentum',
    description: '相对强弱指数动量分析',
    defaultIndicators: ['RSI'],
    chartType: 'line',
  },
  kdj: {
    id: 'kdj',
    name: 'KDJ指标',
    category: 'momentum',
    description: '随机指标动量分析',
    defaultIndicators: ['KDJ'],
    chartType: 'line',
  },

  // 波动性指标
  bollinger: {
    id: 'bollinger',
    name: '布林带',
    category: 'volatility',
    description: '布林带波动性分析',
    defaultIndicators: ['BOLL'],
    chartType: 'mixed',
  },
  atr: {
    id: 'atr',
    name: 'ATR指标',
    category: 'volatility',
    description: '平均真实波幅波动性分析',
    defaultIndicators: ['ATR'],
    chartType: 'line',
  },

  // 市场情绪评分
  market_barometer: {
    id: 'market_barometer',
    name: '市场情绪评分',
    category: 'trend',
    description: '市场整体趋势和情绪分析',
    defaultIndicators: [],
    chartType: 'line',
  },
};

const TechnicalAnalysisFunction: React.FC<TechnicalAnalysisFunctionProps> = ({
  functionId,
  stockCode = '',
  stockName = '',
  className = '',
  initialData,
  skipDataLoading = false,
  // 新增功能按钮相关属性
  onKNNPrediction,
  onUpdateReport,
  knnLoading = false,
  reportLoading = false,
  // 新增AI报告组件引用
  reportSectionRef,
  // 新增KNN预测相关属性
  showKNNPrediction = false,
  knnPredictionResult = null,
  knnPredictionError = null,
  // 新增指数模式支持
  isIndexMode = false,
}) => {
  console.log('TechnicalAnalysisFunction: 组件初始化', {
    functionId,
    stockCode,
    stockName,
    className,
    hasInitialData: !!initialData,
    initialDataKlineLength: initialData?.klineData?.length,
    skipDataLoading,
  });

  const [analysisData, setAnalysisData] = useState<{
    klineData: any[];
    indicators: any[];
    movingAverages: any[];
    unifiedData?: UnifiedChartData;
  } | null>(initialData || null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [inputStockCode, setInputStockCode] = useState(stockCode);
  const [inputStockName, setInputStockName] = useState(stockName);
  const [selectedPeriod, setSelectedPeriod] = useState<string>('daily');

  // AI MACD状态管理
  const [macdSignals, setMacdSignals] = useState<MACDSignal[]>([]);
  const [aiAnalysis, setAiAnalysis] = useState<AIAnalysis | null>(null);
  const [macdParams, setMacdParams] = useState({
    fast: 12,
    slow: 26,
    signal: 9,
  });

  // 容器尺寸监听
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });
  const containerRef = useRef<HTMLDivElement>(null);

  // 获取当前功能配置
  const currentConfig = functionId ? FUNCTION_CONFIGS[functionId] : null;

  console.log('TechnicalAnalysisFunction: 当前配置', {
    functionId,
    currentConfig: currentConfig?.name,
    hasConfig: !!currentConfig,
  });

  // 生成模拟K线数据
  const generateMockKlineData = useCallback((): any[] => {
    const data: any[] = [];
    const days = 100;

    let basePrice = 15.0;
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - days);

    for (let i = 0; i < days; i++) {
      const date = new Date(startDate);
      date.setDate(date.getDate() + i);

      const change = (Math.random() - 0.5) * 0.1;
      basePrice *= 1 + change;

      const high = basePrice * (1 + Math.random() * 0.05);
      const low = basePrice * (1 - Math.random() * 0.05);
      const open = basePrice * (1 + (Math.random() - 0.5) * 0.02);
      const close = basePrice;
      const volume = Math.floor(Math.random() * 10000000);

      data.push({
        date: date.toISOString().split('T')[0],
        open: Number(open.toFixed(2)),
        high: Number(high.toFixed(2)),
        low: Number(low.toFixed(2)),
        close: Number(close.toFixed(2)),
        volume,
        turnover: volume * close,
      });
    }

    return data;
  }, []);

  // 生成模拟技术指标数据
  const generateMockIndicatorData = useCallback(
    (klineData: any[], indicators: string[]): any[] => {
      const indicatorData: any[] = [];

      indicators.forEach(indicator => {
        const values: number[] = [];
        const colors = ['#FF9800', '#2196F3', '#4CAF50', '#F44336', '#9C27B0'];
        const color = colors[Math.floor(Math.random() * colors.length)];

        // 生成模拟指标值
        for (let i = 0; i < klineData.length; i++) {
          const baseValue = klineData[i].close;
          const variation = (Math.random() - 0.5) * 0.1;
          values.push(Number((baseValue * (1 + variation)).toFixed(2)));
        }

        indicatorData.push({
          name: indicator,
          values,
          color,
          enabled: true,
          type: 'line' as const,
        });
      });

      return indicatorData;
    },
    []
  );

  // 生成模拟移动平均线数据
  const generateMockMovingAverages = useCallback((klineData: any[]): any[] => {
    const periods = [5, 10, 20, 30, 60];
    const colors = ['#FF9800', '#2196F3', '#4CAF50', '#F44336', '#9C27B0'];

    return periods.map((period, index) => {
      const values: (number | null)[] = [];

      for (let i = 0; i < klineData.length; i++) {
        if (i < period - 1) {
          values.push(null);
        } else {
          const sum = klineData
            .slice(i - period + 1, i + 1)
            .reduce((acc, item) => acc + item.close, 0);
          values.push(Number((sum / period).toFixed(2)));
        }
      }

      return {
        period,
        values,
        color: colors[index],
        enabled: true,
      };
    });
  }, []);

  // 处理周期切换
  const handlePeriodChange = useCallback(
    (period: string) => {
      console.log('TechnicalAnalysisFunction: 周期切换请求', {
        oldPeriod: selectedPeriod,
        newPeriod: period,
        hasCurrentConfig: !!currentConfig,
        inputStockCode,
      });
      setSelectedPeriod(period);
    },
    [selectedPeriod, currentConfig, inputStockCode]
  );

  // AI MACD回调函数
  const handleMACDSignalClick = useCallback((signal: MACDSignal) => {
    setMacdSignals(prev => [
      ...prev.filter(s => s.timestamp !== signal.timestamp),
      signal,
    ]);
  }, []);

  const handleAIAnalysisUpdate = useCallback((analysis: AIAnalysis) => {
    setAiAnalysis(analysis);
  }, []);

  // 加载分析数据
  const loadAnalysisData = useCallback(async () => {
    if (!currentConfig || !inputStockCode || inputStockCode.trim() === '')
      return;

    setLoading(true);
    setError(null);

    try {
      console.log(
        `开始加载${currentConfig.name}数据: ${inputStockCode}, 周期: ${selectedPeriod}`
      );

      // 使用统一数据服务获取包含技术指标的数据
      const unifiedDataServiceModule =
        await import('../services/unifiedDataService');
      const unifiedDataService = unifiedDataServiceModule.unifiedDataService;

      const unifiedData = await unifiedDataService.getUnifiedData({
        stockCode: inputStockCode,
        stockName: inputStockName || stockName,
        period: selectedPeriod,
        indicators: ['MA', 'MACD', 'RSI', 'KDJ', 'BOLL'], // 获取所有技术指标
        forceRefresh: false,
        limit: 6000,
      });

      // 转换数据格式
      const realKlineData = unifiedData.klineData.map((item: any) => ({
        date: item.trade_date,
        open: item.open_price,
        close: item.close_price,
        high: item.high_price,
        low: item.low_price,
        volume: item.volume,
        turnover: item.turnover || item.volume * item.close_price,
      }));

      // 使用真实的技术指标数据而不是模拟数据
      const realIndicatorData = indicatorDataConverter.convertAllIndicators(
        unifiedData.indicators
      );

      // 验证转换后的数据质量
      const validationResult =
        indicatorDataConverter.validateConvertedData(realIndicatorData);
      if (!validationResult.valid) {
        console.warn('技术指标数据验证失败:', validationResult.errors);
      }

      const movingAverages =
        unifiedData.indicators.movingAverages ||
        generateMockMovingAverages(realKlineData);

      setAnalysisData({
        klineData: realKlineData,
        indicators: realIndicatorData,
        movingAverages,
        unifiedData: unifiedData,
      });

      console.log(
        `${currentConfig.name}统一数据加载完成: ${inputStockCode}, 数据量: ${realKlineData.length}, MACD数据: ${!!unifiedData.indicators.macd}, KDJ数据: ${!!unifiedData.indicators.kdj}`
      );
      console.log('所有指标:', Object.keys(unifiedData.indicators));
      console.log('转换后的技术指标数据:', {
        totalIndicators: realIndicatorData.length,
        indicatorNames: realIndicatorData.map(ind => ind.name),
        enabledCount: realIndicatorData.filter(ind => ind.enabled).length,
        sampleData: realIndicatorData.slice(0, 3).map(ind => ({
          name: ind.name,
          valuesLength: ind.values.length,
          sampleValues: ind.values.slice(-3),
        })),
      });

      if (unifiedData.indicators.kdj) {
        console.log('KDJ数据详情:', {
          kLength: unifiedData.indicators.kdj.k?.length,
          dLength: unifiedData.indicators.kdj.d?.length,
          jLength: unifiedData.indicators.kdj.j?.length,
          lastK: unifiedData.indicators.kdj.k?.slice(-3),
          lastD: unifiedData.indicators.kdj.d?.slice(-3),
          lastJ: unifiedData.indicators.kdj.j?.slice(-3),
          firstK: unifiedData.indicators.kdj.k?.slice(0, 3),
          firstD: unifiedData.indicators.kdj.d?.slice(0, 3),
          firstJ: unifiedData.indicators.kdj.j?.slice(0, 3),
        });
        console.log('✅ KDJ数据存在，准备传递给CandlestickChart');
      } else {
        console.log('❌ KDJ数据不存在！');
        console.log('请求的指标:', ['MA', 'MACD', 'RSI', 'KDJ', 'BOLL']);
        console.log('实际返回的指标:', Object.keys(unifiedData.indicators));
      }
    } catch (err) {
      console.error(`${currentConfig.name}数据加载失败:`, err);
      const errorMessage =
        err instanceof Error ? err.message : '技术分析数据加载失败';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  }, [
    currentConfig,
    inputStockCode,
    inputStockName,
    selectedPeriod,
    stockName,
    generateMockMovingAverages,
  ]);

  // 当功能ID或股票代码变化时加载数据
  useEffect(() => {
    // 如果有初始数据且跳过数据加载，则不执行加载
    if (skipDataLoading && initialData) {
      console.log('TechnicalAnalysisFunction: 跳过数据加载，使用初始数据');
      return;
    }

    if (currentConfig && inputStockCode) {
      loadAnalysisData();
    }
  }, [
    currentConfig,
    inputStockCode,
    loadAnalysisData,
    skipDataLoading,
    initialData,
  ]);

  // 当initialData变化时更新analysisData状态
  useEffect(() => {
    if (initialData) {
      console.log('TechnicalAnalysisFunction: 更新analysisData状态', {
        hasInitialData: !!initialData,
        klineDataLength: initialData.klineData?.length,
        indicatorsLength: initialData.indicators?.length,
        movingAveragesLength: initialData.movingAverages?.length,
      });
      setAnalysisData(initialData);
    }
  }, [initialData]);

  // 处理股票选择
  const handleStockSelect = useCallback(
    (stock: { code: string; name: string }) => {
      console.log('TechnicalAnalysisFunction: 股票选择', stock);
      setInputStockCode(stock.code);
      setInputStockName(stock.name);
    },
    []
  );

  // 当周期变化时重新加载数据
  useEffect(() => {
    console.log('TechnicalAnalysisFunction: 周期变化useEffect触发', {
      selectedPeriod,
      skipDataLoading,
      hasInitialData: !!initialData,
      hasCurrentConfig: !!currentConfig,
      inputStockCode,
    });

    // 如果有初始数据且跳过数据加载，则不执行加载
    if (skipDataLoading && initialData) {
      console.log(
        'TechnicalAnalysisFunction: 周期变化时跳过数据加载，使用初始数据'
      );
      return;
    }

    if (currentConfig && inputStockCode) {
      console.log('TechnicalAnalysisFunction: 周期变化时开始重新加载数据', {
        selectedPeriod,
      });
      loadAnalysisData();
    }
  }, [
    selectedPeriod,
    skipDataLoading,
    initialData,
    currentConfig,
    inputStockCode,
    loadAnalysisData,
  ]);

  // 容器尺寸监听
  useEffect(() => {
    const resizeObserver = new ResizeObserver(entries => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        setContainerSize({ width, height });
        console.log('TechnicalAnalysisFunction: 容器尺寸变化', {
          width,
          height,
        });
      }
    });

    if (containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    return () => {
      resizeObserver.disconnect();
    };
  }, []);

  // 渲染图表内容
  const renderChartContent = () => {
    console.log('TechnicalAnalysisFunction: renderChartContent', {
      hasCurrentConfig: !!currentConfig,
      configId: currentConfig?.id,
      isLoading: loading,
      hasError: !!error,
      hasAnalysisData: !!analysisData,
      inputStockCode,
    });

    if (!currentConfig) {
      console.log('TechnicalAnalysisFunction: 没有currentConfig');
      return (
        <div className='empty-state'>
          <div className='empty-content'>
            <div className='empty-icon'>📊</div>
            <h3 className='empty-title'>选择技术分析功能</h3>
            <p className='empty-description'>
              请从左侧抽屉菜单中选择要使用的技术分析功能
            </p>
          </div>
        </div>
      );
    }

    if (loading) {
      console.log('TechnicalAnalysisFunction: 显示加载状态');
      return (
        <div className='loading-overlay'>
          <div className='loading-content'>
            <div className='loading-spinner' />
            <span className='loading-text'>
              加载{currentConfig.name}数据...
            </span>
          </div>
        </div>
      );
    }

    if (error) {
      console.log('TechnicalAnalysisFunction: 显示错误状态', error);
      return (
        <div className='error-message'>
          <div className='error-content'>
            <span className='error-icon'>⚠️</span>
            <span className='error-text'>{error}</span>
          </div>
        </div>
      );
    }

    if (!analysisData) {
      console.log('TechnicalAnalysisFunction: 显示空状态，没有analysisData');
      return (
        <div className='empty-state'>
          <div className='empty-content'>
            <div className='empty-icon'>📈</div>
            <h3 className='empty-title'>开始{currentConfig.name}分析</h3>
            <p className='empty-description'>
              请输入股票代码以开始{currentConfig.name}分析
            </p>
            <div className='stock-input-section'>
              <input
                type='text'
                value={inputStockCode}
                onChange={e => setInputStockCode(e.target.value)}
                onKeyDown={e => {
                  if (e.key === 'Enter' && inputStockCode.trim() && !loading) {
                    loadAnalysisData();
                  }
                }}
                placeholder='输入股票代码或股票名称（如：600519）'
                className='stock-code-input'
                maxLength={6}
              />
              <button
                onClick={() => {
                  if (inputStockCode.trim()) {
                    loadAnalysisData();
                  }
                }}
                className='load-data-button'
                disabled={!inputStockCode.trim() || loading}
              >
                {loading ? '加载中...' : '读取数据'}
              </button>
            </div>
          </div>
        </div>
      );
    }

    console.log('TechnicalAnalysisFunction: 准备渲染CandlestickChart', {
      hasAnalysisData: !!analysisData,
      klineDataLength: analysisData?.klineData?.length,
      indicatorsLength: analysisData?.indicators?.length,
      movingAveragesLength: analysisData?.movingAverages?.length,
    });

    // 如果是市场情绪评分功能，直接渲染MarketSentimentScore组件
    if (functionId === 'market_barometer') {
      return (
        <motion.div
          className='chart-container'
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5 }}
        >
          <MarketSentimentScore />
        </motion.div>
      );
    }

    return (
      <motion.div
        className='chart-container'
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.5 }}
      >
        <TechnicalAnalysisContainer
          stockCode={inputStockCode}
          stockName={inputStockName || stockName}
          period={selectedPeriod}
          onStockSelect={handleStockSelect}
        />

        {/* KNN预测结果展示区域 */}
        <AnimatePresence>
          {showKNNPrediction && knnPredictionResult && (
            <motion.div
              className='knn-prediction-result'
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.3 }}
            >
              {/* 添加自动触发提示 */}
              <div className='prediction-header'>
                <span className='prediction-title'>KNN集成预测结果</span>
                <button
                  className='update-prediction-button'
                  onClick={() =>
                    onKNNPrediction?.(
                      inputStockCode,
                      inputStockName || stockName
                    )
                  }
                  disabled={knnLoading}
                >
                  {knnLoading ? (
                    <>
                      <span className='button-spinner'>⟳</span>
                      更新中...
                    </>
                  ) : (
                    <>
                      <span className='button-icon'>🔄</span>
                      更新预测
                    </>
                  )}
                </button>
              </div>
              <PredictionResultSummary
                prediction={knnPredictionResult}
                displayType='stock'
              />
            </motion.div>
          )}
        </AnimatePresence>

        {/* KNN预测错误提示 */}
        {knnPredictionError && (
          <div className='knn-prediction-error'>❌ {knnPredictionError}</div>
        )}

        {/* 新增：AI报告展示区域 */}
        <div className='ai-report-section'>
          <ReportDisplaySection
            ref={reportSectionRef}
            stockCode={inputStockCode}
            stockName={inputStockName || stockName}
            reportType='stock' // 统一使用stock类型，指数也当作特殊股票处理
            onReportUpdate={report => {
              console.log('AI报告更新:', report);
            }}
            onUpdateReport={onUpdateReport}
            reportLoading={reportLoading}
            showControls={true}
            compactMode={false}
          />
        </div>
      </motion.div>
    );
  };

  console.log('TechnicalAnalysisFunction: 准备渲染组件');

  return (
    <div
      className={`technical-analysis-function ${className}`}
      ref={containerRef}
    >
      {/* 图表内容区域 */}
      <div className='function-content'>{renderChartContent()}</div>
    </div>
  );
};

export default TechnicalAnalysisFunction;
