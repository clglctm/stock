/**
 * 技术分析页面组件
 * ================
 *
 * 功能特性：
 * - K线图数据准备页面
 * - 技术指标分析
 * - 支持强制显示数据准备页面
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import ErrorBoundary from '../components/ErrorBoundary';
import TechnicalAnalysisFunction from '../components/TechnicalAnalysisFunction';
import BatchUpdateProgressModal from '../components/BatchUpdateProgressModal';
import { klineService, KlineDataItem } from '../services/klineService';
import '../styles/v4-shared.css';
import { MovingAverage } from '../components/charts/CandlestickChart';
import {
  unifiedDataService,
  UnifiedChartData,
} from '../services/unifiedDataService';
import { magicSortService } from '../services/magicSortService';
import knnEnhancedService, {
  MultiplePredictionResponse,
} from '../services/knnEnhancedService';
import { MultiplePredictionResult } from '../types/knnPrediction';
import PredictionResultSummary from '../components/prediction/PredictionResultSummary';
import ReportDisplaySection, {
  ReportDisplaySectionRef,
} from '../components/ReportDisplaySection';
// 新增：技术分析AI服务导入
import {
  technicalAnalysisAIService,
  TechnicalAnalysisRequest,
  TechnicalAnalysisResponse,
} from '../services/technicalAnalysisAIService';
// 新增：系统配置Hook导入
import { useConfig } from '../hooks/useConfig';
// 新增：AI报告服务导入
import { aiReportService } from '../services/aiReportService';
// 新增：进度管理系统导入
import TechnicalAnalysisProgressManager, {
  ProgressStep,
  ProgressUpdate,
} from '../services/technicalAnalysisProgressManager';
import TechnicalAnalysisProgress from '../components/TechnicalAnalysisProgress';
// 新增：指数数据更新服务导入
import {
  marketDataService,
  MarketDataUpdateRequest,
} from '../services/marketDataService';
// 新增：时间范围验证服务导入
import timeRangeValidationService, {
  TimeRangeValidationResult,
  TimeRangeSuggestion,
} from '../services/timeRangeValidationService';
import './TechnicalAnalysisPage.css';
import '../components/TimeRangeSelector.css';

// 新增动态样式管理Hook
const useDynamicStyleManager = (showDataPreparation: boolean) => {
  useEffect(() => {
    const body = document.body;
    const pageContainer = document.querySelector(
      '.technical-analysis-page'
    ) as HTMLElement;

    if (showDataPreparation) {
      // 添加数据准备页面专用样式类
      body.classList.add('technical-data-preparation-mode');
      if (pageContainer) {
        pageContainer.classList.add('data-preparation-active');
      }

      // 强制重新计算样式
      if (pageContainer) {
        pageContainer.style.display = 'none';
        // 触发重排
        const height = pageContainer.offsetHeight;
        pageContainer.style.display = '';
        // 使用height变量避免ESLint警告
        console.debug('Triggered reflow with height:', height);
      }
    } else {
      // 移除数据准备页面专用样式类
      body.classList.remove('technical-data-preparation-mode');
      if (pageContainer) {
        pageContainer.classList.remove('data-preparation-active');
      }
    }

    // 清理函数
    return () => {
      body.classList.remove('technical-data-preparation-mode');
      if (pageContainer) {
        pageContainer.classList.remove('data-preparation-active');
      }
    };
  }, [showDataPreparation]);
};

// 日期范围接口
interface DateRange {
  startDate: string;
  endDate: string;
}

// 指数类型映射
const INDEX_TYPE_MAP = {
  shanghai: { code: '1A0001', name: '上证指数' },
  shenzhen: { code: '399001', name: '深证成指' },
  csi300: { code: '1B0300', name: '沪深300' },
  gem: { code: '399006', name: '创业板指' },
};

// 指数数据类型定义
interface IndexKlineItem {
  trade_date: string;
  open_price: number;
  close_price: number;
  high_price: number;
  low_price: number;
  volume: number;
  turnover: number;
}

interface IndexKlineResponse {
  success: boolean;
  data: {
    data: IndexKlineItem[];
    total: number;
  };
  message?: string;
}

interface IndexInfo {
  id: string;
  code: string;
  name: string;
}

// 指数数据服务功能
const getIndexInfo = (indexType: string): IndexInfo | null => {
  const indexInfo = INDEX_TYPE_MAP[indexType as keyof typeof INDEX_TYPE_MAP];
  if (!indexInfo) {
    return null;
  }
  return {
    id: indexType,
    code: indexInfo.code,
    name: indexInfo.name,
  };
};

// 获取指数完整代码的辅助函数
const getIndexCodeFromType = (indexType: string): string => {
  const indexInfo = INDEX_TYPE_MAP[indexType as keyof typeof INDEX_TYPE_MAP];
  return indexInfo ? indexInfo.code : indexType;
};

const getIndexKlineData = async (
  indexCode: string,
  period: string = 'daily',
  limit: number = 1000
): Promise<IndexKlineResponse> => {
  try {
    console.log('获取指数K线数据:', { indexCode, period, limit });

    const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

    // 使用K线数据API接口，从数据库获取真实数据
    const requestBody = {
      stock_code: indexCode,
      period: period,
      limit: limit,
      force_refresh: false, // 不使用模拟数据，从数据库获取真实数据
    };

    const response = await fetch(`${API_BASE_URL}/api/v1/kline/kline-data`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(requestBody),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      const errorMessage =
        errorData.detail ||
        errorData.message ||
        `HTTP error! status: ${response.status}`;
      throw new Error(errorMessage);
    }

    const result: IndexKlineResponse = await response.json();

    if (result.success && result.data) {
      console.log('获取指数K线数据成功:', {
        indexCode,
        dataCount: result.data.data.length,
      });
      return result;
    } else {
      throw new Error(result.message || '获取指数数据失败');
    }
  } catch (error) {
    console.error('获取指数K线数据失败:', error);
    throw error;
  }
};

const validateIndexData = (data: IndexKlineItem[]): boolean => {
  if (!data || data.length === 0) {
    return false;
  }

  // 检查必要字段
  for (const item of data) {
    if (
      !item.trade_date ||
      typeof item.open_price !== 'number' ||
      typeof item.close_price !== 'number' ||
      typeof item.high_price !== 'number' ||
      typeof item.low_price !== 'number' ||
      typeof item.volume !== 'number'
    ) {
      return false;
    }

    // 检查价格逻辑性
    if (
      item.high_price < item.low_price ||
      item.high_price < item.open_price ||
      item.high_price < item.close_price ||
      item.low_price > item.open_price ||
      item.low_price > item.close_price
    ) {
      return false;
    }
  }

  return true;
};

// 股票信息接口
interface StockInfo {
  code: string;
  name: string;
  currentPrice: number;
  change: number;
  changePercent: number;
  volume: number;
  marketCap: number;
}

// 指数信息接口
interface IndexInfo {
  id: string;
  code: string;
  name: string;
}

// K线数据接口
interface KlineData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  turnover: number;
}

// 分析数据接口
interface AnalysisData {
  klineData: KlineData[];
  indicators: any[];
  movingAverages: any[];
  analysisReport: string | null;
  unifiedData?: UnifiedChartData; // 统一数据
}

// 组件属性接口
interface TechnicalAnalysisPageProps {
  selectedFunction?: string | null;
  stockCode?: string;
  stockName?: string;
  showDataPreparation?: boolean;
  isIndexMode?: boolean; // 新增：是否为指数模式
  indexType?: string; // 新增：指数类型
  onBackToDataPreparation?: () => void;
  onStockInput?: (code: string, name: string) => void;
  onTechnicalFunctionSelect?: (
    functionId: string,
    showDataPreparation?: boolean
  ) => void;
  onTechnicalAnalysisStockClick?: (code: string, name: string) => void;
  onMagicSort?: () => void;
}

const TechnicalAnalysisPage: React.FC<TechnicalAnalysisPageProps> = ({
  selectedFunction = null,
  stockCode: propStockCode = '',
  stockName: propStockName = '',
  showDataPreparation = false,
  isIndexMode = false, // 新增：是否为指数模式
  indexType = '', // 新增：指数类型
  onBackToDataPreparation,
  onStockInput,
  onTechnicalFunctionSelect,
  onTechnicalAnalysisStockClick,
  onMagicSort,
}) => {
  // 使用动态样式管理Hook
  useDynamicStyleManager(showDataPreparation);

  // 新增：获取系统配置
  const { aiConfig } = useConfig();
  console.log('TechnicalAnalysisPage: 组件初始化', {
    selectedFunction,
    propStockCode,
    propStockName,
    showDataPreparation,
  });

  // 状态管理
  const [stockCode, setStockCode] = useState<string>(propStockCode);
  const [stockInfo, setStockInfo] = useState<StockInfo | null>(null);
  const [isIndexModeState, setIsIndexModeState] =
    useState<boolean>(isIndexMode); // 新增：指数模式状态
  const [currentIndexType, setCurrentIndexType] = useState<string>(indexType); // 新增：当前指数类型
  const [indexInfo, setIndexInfo] = useState<IndexInfo | null>(null); // 新增：指数信息
  const [dateRange, setDateRange] = useState<DateRange>({
    startDate: new Date(Date.now() - 365 * 24 * 60 * 60 * 1000)
      .toISOString()
      .split('T')[0], // 最近一年
    endDate: new Date().toISOString().split('T')[0],
  });
  const [analysisData, setAnalysisData] = useState<AnalysisData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [updatingMagicSort, setUpdatingMagicSort] = useState(false);
  const [updatingSingleStock, setUpdatingSingleStock] = useState(false);
  const [klineDataLoaded, setKlineDataLoaded] = useState(false);
  const [searchTimeout, setSearchTimeout] = useState<NodeJS.Timeout | null>(
    null
  );

  // 新增：指数数据更新相关状态
  const [isUpdatingIndex, setIsUpdatingIndex] = useState<boolean>(false);
  const [indexUpdateStatus, setIndexUpdateStatus] = useState<string>('');
  const [indexTimeRange, setIndexTimeRange] = useState<'4_years' | '1_week'>(
    '4_years'
  );

  // KNN预测相关状态
  const [showKNNPrediction, setShowKNNPrediction] = useState(false);
  const [knnPredictionResult, setKnnPredictionResult] =
    useState<MultiplePredictionResult | null>(null);
  const [isGeneratingPrediction, setIsGeneratingPrediction] = useState(false);
  const [knnPredictionError, setKnnPredictionError] = useState<string | null>(
    null
  );

  // 新增：自动KNN预测触发状态
  const [shouldAutoTriggerKNN, setShouldAutoTriggerKNN] = useState(false);
  const [knnAutoTriggered, setKnnAutoTriggered] = useState(false);

  // 新增：技术分析报告生成状态
  const [technicalAnalysisLoading, setTechnicalAnalysisLoading] =
    useState(false);
  const [technicalAnalysisError, setTechnicalAnalysisError] = useState<
    string | null
  >(null);

  // 新增：进度管理状态
  const [progressManager, setProgressManager] =
    useState<TechnicalAnalysisProgressManager | null>(null);
  const [progressSteps, setProgressSteps] = useState<ProgressStep[]>([]);
  const [currentStepIndex, setCurrentStepIndex] = useState(-1);
  const [totalProgress, setTotalProgress] = useState(0);
  const [estimatedRemainingTime, setEstimatedRemainingTime] = useState(0);
  const [showProgress, setShowProgress] = useState(false);

  // 新增：自动报告生成状态
  const [isAutoGeneratingReport, setIsAutoGeneratingReport] = useState(false);
  const [autoReportGenerationError, setAutoReportGenerationError] = useState<
    string | null
  >(null);

  // AI报告组件引用
  const reportSectionRef = useRef<ReportDisplaySectionRef>(null);

  // MagicSort检查相关状态
  const [checkingMagicSort, setCheckingMagicSort] = useState(false);
  const [showMagicSortDialog, setShowMagicSortDialog] = useState(false);

  // 批量更新进度状态
  const [batchUpdateProgress, setBatchUpdateProgress] = useState({
    visible: false,
    progress: 0,
    currentStock: '',
    currentStockName: '',
    totalStocks: 0,
    processedCount: 0,
    successfulCount: 0,
    failedCount: 0,
    dataRecordsCount: 0,
    newRecordsCount: 0, // 新增数据总量
    totalKlineRecords: 0, // 已获取数据总量（从数据库查询）
    totalExpectedRecords: 0, // 完整数据总量
    completenessScore: 0, // 股票数据完整度（0-1）
    stage: '',
    message: '',
  });
  const [wsClientId] = useState(
    () => `client_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  );

  // 新增：时间范围验证相关状态
  const [timeRangeValidation, setTimeRangeValidation] =
    useState<TimeRangeValidationResult | null>(null);
  const [timeRangeSuggestions, setTimeRangeSuggestions] = useState<
    TimeRangeSuggestion[]
  >([]);
  const [showTimeRangeSuggestions, setShowTimeRangeSuggestions] =
    useState(false);
  const [isValidatingTimeRange, setIsValidatingTimeRange] = useState(false);

  // 进度更新回调函数
  const handleProgressUpdate = useCallback(
    (update: ProgressUpdate) => {
      console.log('进度更新:', update);
      setTotalProgress(update.progress);
      setEstimatedRemainingTime(update.estimatedRemainingTime || 0);

      // 更新当前步骤索引
      const stepIndex = progressSteps.findIndex(
        step => step.id === update.stepId
      );
      if (stepIndex !== -1) {
        setCurrentStepIndex(stepIndex);
      }
    },
    [progressSteps]
  );

  // 步骤完成回调函数
  const handleStepComplete = useCallback((step: ProgressStep) => {
    console.log('步骤完成:', step);
    // 更新步骤状态
    setProgressSteps(prevSteps =>
      prevSteps.map(s => (s.id === step.id ? step : s))
    );
  }, []);

  // 所有步骤完成回调函数
  const handleAllComplete = useCallback((totalTime: number) => {
    console.log('所有步骤完成，总耗时:', totalTime);
    setShowProgress(false);
    setTechnicalAnalysisLoading(false);
  }, []);

  // 处理技术分析功能选择
  const handleTechnicalFunctionSelect = useCallback(
    (functionId: string) => {
      console.log('TechnicalAnalysisPage: 选择技术分析功能', { functionId });
      onTechnicalFunctionSelect?.(functionId);
    },
    [onTechnicalFunctionSelect]
  );

  // 新增：时间范围验证回调函数
  const validateTimeRange = useCallback(async (range: DateRange) => {
    setIsValidatingTimeRange(true);
    try {
      const validation = await timeRangeValidationService.validateTimeRange(
        range,
        {
          maxDays: 365 * 5, // 最大5年
          allowFutureDates: false, // 不允许未来日期
          requireDataSourceCheck: true, // 需要数据源检查
        }
      );

      setTimeRangeValidation(validation);

      if (validation.suggestions) {
        setTimeRangeSuggestions(validation.suggestions);
      }

      // 如果验证失败但有调整建议，自动应用调整
      if (!validation.isValid && validation.adjustedRange) {
        console.log(
          '时间范围验证失败，自动应用调整:',
          validation.adjustedRange
        );
        setDateRange(validation.adjustedRange);
        // 已移除自动调整提示消息
      }

      return validation.isValid;
    } catch (error) {
      console.error('时间范围验证失败:', error);
      setTimeRangeValidation({
        isValid: false,
        message: `验证失败: ${error instanceof Error ? error.message : '未知错误'}`,
        suggestions: [],
      });
      return false;
    } finally {
      setIsValidatingTimeRange(false);
    }
  }, []);

  // 新增：应用时间范围建议
  const applyTimeRangeSuggestion = useCallback(
    (suggestion: TimeRangeSuggestion) => {
      const newRange: DateRange = {
        startDate: suggestion.startDate,
        endDate: suggestion.endDate,
      };
      setDateRange(newRange);
      setShowTimeRangeSuggestions(false);
      validateTimeRange(newRange);
    },
    [validateTimeRange]
  );

  // 新增：处理时间范围变化
  const handleDateRangeChange = useCallback(
    (newRange: DateRange) => {
      setDateRange(newRange);
      validateTimeRange(newRange);
    },
    [validateTimeRange]
  );

  // 搜索股票
  const searchStock = useCallback(async (input: string) => {
    setLoading(true);
    setError(null);

    try {
      // 首先检查股票是否在MagicSort表中
      setCheckingMagicSort(true);
      const { isInMagicSort, stockName } = await checkStockInMagicSort(input);
      setCheckingMagicSort(false);

      if (!isInMagicSort) {
        // 如果股票不在MagicSort表中，显示提示框
        setShowMagicSortDialog(true);
        setLoading(false);
        return;
      }

      // 如果股票在MagicSort表中，直接获取K线数据并打开技术分析页面
      console.log(
        '股票在MagicSort表中，直接获取K线数据并打开技术分析页面:',
        input,
        stockName
      );

      // 使用真实的股票名称，如果没有则使用默认格式
      const displayName = stockName || `股票${input}`;

      // 直接调用handleOpenKlineChart，跳过股票搜索API
      await handleOpenKlineChart(input, displayName, dateRange);

      // 数据加载成功后，自动切换到技术分析页面
      if (onTechnicalAnalysisStockClick) {
        console.log('数据加载完成，自动切换到技术分析页面');
        onTechnicalAnalysisStockClick(input, displayName);
      }

      setLoading(false);
      return;
    } catch (err) {
      console.error('股票搜索失败:', err);
      const errorMessage = err instanceof Error ? err.message : '股票搜索失败';

      // 根据错误类型提供不同的解决建议
      let suggestion = '';
      if (errorMessage.includes('不存在') || errorMessage.includes('未找到')) {
        suggestion = '请点击"单支股票数据更新"按钮将该股票加入系统并获取数据。';
      } else if (errorMessage.includes('后端服务不可用')) {
        suggestion = '请检查后端服务是否正常运行，或稍后重试。';
      } else if (
        errorMessage.includes('网络') ||
        errorMessage.includes('连接')
      ) {
        suggestion = '请检查网络连接是否正常。';
      } else {
        suggestion = '请尝试重新输入或联系管理员。';
      }

      setError(`${errorMessage}${suggestion ? ` ${suggestion}` : ''}`);
      setStockInfo(null); // 清空股票信息
    } finally {
      setLoading(false);
      setCheckingMagicSort(false); // 确保重置MagicSort检查状态
    }
  }, []);

  // 防抖搜索函数
  const debouncedSearchStock = useCallback(
    (input: string) => {
      if (searchTimeout) {
        clearTimeout(searchTimeout);
      }

      const timeout = setTimeout(async () => {
        if (input.trim()) {
          await searchStock(input.trim());
        }
      }, 500); // 500ms防抖

      setSearchTimeout(timeout);
    },
    [searchStock]
  );

  // 清理定时器
  useEffect(() => {
    return () => {
      if (searchTimeout) {
        clearTimeout(searchTimeout);
      }
    };
  }, [searchTimeout]);

  // 验证K线数据完整性
  const validateKlineData = useCallback((data: KlineData[]): boolean => {
    if (!data || data.length === 0) {
      return false;
    }

    // 检查数据量是否足够
    if (data.length < 100) {
      console.warn('K线数据量不足，建议更新数据');
      return false;
    }

    // 检查数据完整性
    for (const item of data) {
      if (
        !item.date ||
        item.open <= 0 ||
        item.close <= 0 ||
        item.high <= 0 ||
        item.low <= 0
      ) {
        console.warn('K线数据存在异常值:', item);
        return false;
      }

      // 检查价格逻辑性
      if (
        item.high < Math.max(item.open, item.close) ||
        item.low > Math.min(item.open, item.close)
      ) {
        console.warn('K线数据价格逻辑异常:', item);
        return false;
      }
    }

    return true;
  }, []);

  // 从数据库获取K线数据
  const fetchKlineDataFromDatabase = useCallback(
    async (stockCode: string): Promise<KlineData[]> => {
      try {
        console.log('开始从数据库获取K线数据:', stockCode);

        // 只从数据库获取K线数据
        const klineResponse = await klineService.getKlineDataByCode(
          stockCode,
          'daily',
          6000,
          false
        );

        if (!klineResponse.success) {
          const errorMessage =
            klineResponse.message ||
            `数据库中未找到股票 ${stockCode} 的K线数据，请更新该股票的数据`;
          throw new Error(errorMessage);
        }

        if (!klineResponse.data || klineResponse.data.data.length === 0) {
          const errorMessage = `数据库中未找到股票 ${stockCode} 的K线数据，请更新该股票的数据`;
          throw new Error(errorMessage);
        }

        // 转换数据格式
        const klineData: KlineData[] = klineResponse.data.data.map(
          (item: any) => ({
            date: item.trade_date,
            open: Number(item.open_price),
            close: Number(item.close_price),
            high: Number(item.high_price),
            low: Number(item.low_price),
            volume: Number(item.volume),
            turnover: Number(item.turnover || item.volume * item.close_price),
          })
        );

        console.log('K线数据获取成功:', {
          stockCode,
          dataLength: klineData.length,
        });
        return klineData;
      } catch (error) {
        console.error('获取K线数据失败:', error);
        throw error;
      }
    },
    []
  );

  // 从数据库获取指数K线数据
  const fetchIndexDataFromDatabase = useCallback(
    async (indexCode: string): Promise<KlineData[]> => {
      try {
        console.log('开始从数据库获取指数K线数据:', indexCode);

        // 获取指数K线数据
        const indexResponse = await getIndexKlineData(indexCode, 'daily', 6000);

        if (!indexResponse.success) {
          const errorMessage =
            indexResponse.message ||
            `数据库中未找到指数 ${indexCode} 的K线数据`;
          throw new Error(errorMessage);
        }

        if (!indexResponse.data || indexResponse.data.data.length === 0) {
          const errorMessage = `数据库中未找到指数 ${indexCode} 的K线数据`;
          throw new Error(errorMessage);
        }

        // 转换为统一格式
        const unifiedData = indexResponse.data.data.map(item => ({
          trade_date: item.trade_date,
          open_price: Number(item.open_price),
          close_price: Number(item.close_price),
          high_price: Number(item.high_price),
          low_price: Number(item.low_price),
          volume: Number(item.volume),
          turnover: Number(item.turnover),
        }));

        // 验证数据完整性
        if (!validateIndexData(indexResponse.data.data)) {
          throw new Error('指数数据存在异常，请检查数据源');
        }

        // 转换为K线数据格式
        const klineData: KlineData[] = unifiedData.map((item: any) => ({
          date: item.trade_date,
          open: Number(item.open_price),
          high: Number(item.high_price),
          low: Number(item.low_price),
          close: Number(item.close_price),
          volume: Number(item.volume),
          turnover: Number(item.turnover),
        }));

        console.log('指数K线数据获取成功:', {
          indexType,
          dataLength: klineData.length,
        });
        return klineData;
      } catch (error) {
        console.error('获取指数K线数据失败:', error);
        throw error;
      }
    },
    []
  );

  // 检查并自动生成报告（如果需要）
  const checkAndGenerateReportIfNeeded = useCallback(
    async (stockCode: string, stockName: string) => {
      try {
        console.log('检查AI报告是否存在:', { stockCode, stockName });

        // 设置自动生成状态
        setIsAutoGeneratingReport(true);
        setAutoReportGenerationError(null);

        // 检查AI_Report表中是否存在该股票的分析报告
        const existingReport = await aiReportService.getReport(stockCode);

        if (!existingReport) {
          console.log('AI报告不存在，开始自动生成报告:', {
            stockCode,
            stockName,
          });

          // 等待一小段时间确保数据完全加载
          await new Promise(resolve => setTimeout(resolve, 1000));

          // 自动生成报告
          await handleUpdateReport();

          console.log('自动生成报告完成:', { stockCode, stockName });
        } else {
          console.log('AI报告已存在，跳过自动生成:', {
            stockCode,
            stockName,
            reportStatus: existingReport.report_status,
          });
        }
      } catch (error) {
        console.error('检查或自动生成AI报告失败:', error);
        const errorMessage =
          error instanceof Error ? error.message : '检查AI报告失败';
        setAutoReportGenerationError(errorMessage);

        // 记录错误但不影响正常功能
        console.warn('自动生成报告失败，但不影响技术分析功能:', errorMessage);
      } finally {
        setIsAutoGeneratingReport(false);
      }
    },
    [aiReportService]
  );

  const handleOpenKlineChart = useCallback(
    async (stockCode: string, stockName: string, dateRange: DateRange) => {
      setStockCode(stockCode);
      setDateRange(dateRange);
      setStockInfo({
        code: stockCode,
        name: stockName,
        currentPrice: 0,
        change: 0,
        changePercent: 0,
        volume: 0,
        marketCap: 0,
      });

      // 加载K线数据
      setLoading(true);
      setError(null);

      try {
        console.log('开始获取统一数据:', { stockCode, stockName });

        // 使用统一数据服务获取数据
        const unifiedData = await unifiedDataService.getUnifiedData({
          stockCode,
          stockName,
          period: 'daily',
          indicators: ['MA', 'MACD', 'RSI', 'KDJ', 'BOLL'],
          forceRefresh: false,
          limit: 6000,
        });

        // 转换数据格式
        const klineData: KlineData[] = unifiedData.klineData.map(item => ({
          date: item.trade_date,
          open: Number(item.open_price),
          high: Number(item.high_price),
          low: Number(item.low_price),
          close: Number(item.close_price),
          volume: Number(item.volume),
          turnover: Number(item.turnover || item.volume * item.close_price),
        }));

        // 验证数据完整性
        if (!validateKlineData(klineData)) {
          throw new Error('K线数据存在异常，请更新该股票的数据');
        }

        // 设置分析数据
        setAnalysisData({
          klineData: klineData,
          indicators: [],
          movingAverages: unifiedData.indicators.movingAverages || [],
          analysisReport: null,
          unifiedData: unifiedData,
        });

        // 标记K线数据已加载
        setKlineDataLoaded(true);

        // 设置自动触发KNN预测标志
        setShouldAutoTriggerKNN(true);
        setKnnAutoTriggered(false); // 重置触发状态

        const successMessage = '真实K线数据加载成功';
        setSuccess(successMessage);
        console.log('K线图数据加载完成:', {
          stockCode,
          stockName,
          dataLength: klineData.length,
        });

        // 检查并自动生成报告（如果需要）
        checkAndGenerateReportIfNeeded(stockCode, stockName);
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : 'K线数据加载失败';
        setError(errorMessage);
        console.error('K线数据加载失败:', err);

        // 提供用户友好的错误提示
        if (errorMessage.includes('未找到')) {
          setError(`${errorMessage}。请点击"更新数据"按钮获取最新数据。`);
        } else if (errorMessage.includes('异常')) {
          setError(`${errorMessage}。请点击"重新获取"按钮刷新数据。`);
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  // 当从技术分析抽屉选择股票时，自动加载K线数据
  useEffect(() => {
    if (
      propStockCode &&
      propStockName &&
      selectedFunction === 'kline_basic' &&
      !klineDataLoaded
    ) {
      console.log(
        'TechnicalAnalysisPage: 从技术分析抽屉选择股票，自动加载K线数据',
        {
          propStockCode,
          propStockName,
          selectedFunction,
        }
      );

      // 自动打开K线图
      handleOpenKlineChart(propStockCode, propStockName, dateRange);
    }
  }, [propStockCode, propStockName, selectedFunction, klineDataLoaded]);

  // 同步props变化到状态
  useEffect(() => {
    console.log('TechnicalAnalysisPage: 同步props变化', {
      isIndexMode,
      indexType,
    });
    setIsIndexModeState(isIndexMode);
    setCurrentIndexType(indexType);
  }, [isIndexMode, indexType]);

  // 指数模式初始化
  useEffect(() => {
    console.log('TechnicalAnalysisPage: 指数模式初始化检查', {
      isIndexModeState,
      currentIndexType,
      showDataPreparation,
      selectedFunction,
    });

    // 只有在非数据准备页面且指数模式激活时才自动加载指数数据
    if (isIndexModeState && currentIndexType && !showDataPreparation) {
      console.log('TechnicalAnalysisPage: 开始指数模式初始化', {
        isIndexModeState,
        currentIndexType,
        showDataPreparation,
      });

      // 获取指数信息并初始化
      const info = getIndexInfo(currentIndexType);
      console.log('TechnicalAnalysisPage: 获取指数信息', {
        currentIndexType,
        info,
      });

      if (info) {
        setIndexInfo(info);
        setStockCode(info.code);
        setStockInfo({
          code: info.code,
          name: info.name,
          currentPrice: 0,
          change: 0,
          changePercent: 0,
          volume: 0,
          marketCap: 0,
        });

        console.log('TechnicalAnalysisPage: 设置指数信息完成', {
          stockCode: info.code,
          stockName: info.name,
        });

        // 自动加载指数数据
        handleOpenIndexChart(currentIndexType, info.name);
      } else {
        console.error('TechnicalAnalysisPage: 无法获取指数信息', {
          currentIndexType,
        });
      }
    } else {
      console.log('TechnicalAnalysisPage: 跳过指数模式初始化', {
        isIndexModeState,
        currentIndexType,
        showDataPreparation,
      });
    }
  }, [isIndexModeState, currentIndexType, showDataPreparation]);

  // 处理指数数据加载
  const handleOpenIndexChart = useCallback(
    async (indexType: string, indexName: string) => {
      console.log('TechnicalAnalysisPage: handleOpenIndexChart 开始执行', {
        indexType,
        indexName,
      });
      setLoading(true);
      setError(null);

      try {
        // 获取完整的指数代码
        const indexCode = getIndexCodeFromType(indexType);
        console.log('TechnicalAnalysisPage: 开始获取指数统一数据:', {
          indexType,
          indexCode,
          indexName,
        });

        // 获取指数K线数据
        console.log('TechnicalAnalysisPage: 开始获取K线数据', { indexCode });
        const klineData = await fetchIndexDataFromDatabase(indexCode);

        // 验证数据完整性
        if (!validateKlineData(klineData)) {
          throw new Error('指数数据存在异常，请检查数据源');
        }

        // 使用统一数据服务获取技术指标
        const unifiedData = await unifiedDataService.getUnifiedData({
          stockCode: indexCode, // 使用完整的指数代码
          stockName: indexName,
          period: 'daily',
          indicators: ['MA', 'MACD', 'RSI', 'KDJ', 'BOLL'],
          forceRefresh: false,
          limit: 6000,
        });

        // 设置分析数据
        setAnalysisData({
          klineData: klineData,
          indicators: [],
          movingAverages: unifiedData.indicators.movingAverages || [],
          analysisReport: null,
          unifiedData: unifiedData,
        });

        // 标记K线数据已加载
        setKlineDataLoaded(true);

        const successMessage = '指数K线数据加载成功';
        setSuccess(successMessage);
        console.log('指数K线图数据加载完成:', {
          indexType,
          indexName,
          dataLength: klineData.length,
        });
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : '指数数据加载失败';
        setError(errorMessage);
        console.error('指数数据加载失败:', err);
      } finally {
        setLoading(false);
      }
    },
    [fetchIndexDataFromDatabase, validateKlineData]
  );

  // KNN预测处理函数
  const handleGetKNNPrediction = useCallback(
    async (
      inputStockCode?: string,
      inputStockName?: string,
      isAutoTriggered = false
    ) => {
      // 使用传入的股票代码和名称，如果没有则使用状态中的值
      const effectiveStockCode = inputStockCode || stockCode;
      const effectiveStockName = inputStockName || stockInfo?.name;

      if (!effectiveStockCode || !effectiveStockName) {
        setKnnPredictionError('请先加载股票数据');
        return;
      }

      // 添加自动触发标识
      const triggerType = isAutoTriggered ? '自动触发' : '手动触发';
      console.log(`🎯 KNN预测${triggerType}:`, {
        stockCode: effectiveStockCode,
        stockName: effectiveStockName,
      });

      setIsGeneratingPrediction(true);
      setKnnPredictionError(null);
      setShowKNNPrediction(true);

      // 设置超时处理
      const predictionTimeout = setTimeout(() => {
        if (isGeneratingPrediction) {
          console.warn('KNN预测超时，停止等待');
          setIsGeneratingPrediction(false);
          setKnnPredictionError('预测超时，请稍后重试');
        }
      }, 30000); // 30秒超时

      try {
        console.log('🎯 集成预测v3.0 - 开始并行预测3个天数:', {
          stockCode: effectiveStockCode,
          stockName: effectiveStockName,
          predictionDays: [1, 2, 3],
          triggerType,
        });

        // 使用 Promise.allSettled 并行调用3次集成预测
        const predictionPromises = [1, 2, 3].map(days =>
          knnEnhancedService.createEnsemblePrediction({
            stock_code: effectiveStockCode,
            stock_name: effectiveStockName,
            prediction_days: days,
            use_feature_selection: true,
            n_features: 40,
          })
        );

        const results = await Promise.allSettled(predictionPromises);

        // 处理结果：提取成功的预测，失败的创建占位数据
        const predictions = results.map((result, index) => {
          const days = [1, 2, 3][index];

          if (result.status === 'fulfilled') {
            return {
              prediction_id: result.value.prediction_id,
              prediction_days: days,
              predicted_price: result.value.predicted_price,
              predicted_change_percent: result.value.predicted_change_percent,
              confidence_score: result.value.confidence_score,
              predicted_direction: result.value.predicted_direction,
              direction_probability: result.value.direction_probability,
              consistency_score: result.value.consistency_score,
              uncertainty_score: result.value.uncertainty_score,
            };
          } else {
            // 失败的预测，创建占位对象
            console.error(`${days}天预测失败:`, result.reason);
            return {
              prediction_id: `failed_${days}day`,
              prediction_days: days,
              predicted_price: 0,
              predicted_change_percent: 0,
              confidence_score: 0,
              predicted_direction: 'neutral',
              direction_probability: 0,
              error: result.reason?.message || '预测失败',
            };
          }
        });

        // 获取当前价格（从第一个成功的预测中）
        const successPred = results.find(r => r.status === 'fulfilled');
        const current_price =
          successPred?.status === 'fulfilled'
            ? successPred.value.current_price
            : 0;

        // 检查是否至少有一个成功
        const successCount = results.filter(
          r => r.status === 'fulfilled'
        ).length;
        const failedCount = results.filter(r => r.status === 'rejected').length;

        console.log('✅ 集成预测v3.0完成:', {
          successCount,
          failedCount,
          totalPredictions: 4,
        });

        // 降级处理：即使部分预测失败也显示结果
        if (successCount === 0) {
          console.warn('所有KNN预测都失败，但不影响其他功能');
          setKnnPredictionError('预测暂时不可用，其他功能正常');
          // 不抛出错误，让其他功能继续工作
        } else {
          // 组装最终结果（兼容 MultiplePredictionResponse 格式）
          const finalResult = {
            stock_code: effectiveStockCode,
            stock_name: effectiveStockName,
            current_price: current_price,
            predictions: predictions,
          };

          setKnnPredictionResult(finalResult as any);
        }
      } catch (error) {
        console.error('集成预测v3.0失败:', error);
        const errorMessage =
          error instanceof Error ? error.message : 'KNN预测失败';
        setKnnPredictionError(errorMessage);
      } finally {
        // 清理超时定时器
        clearTimeout(predictionTimeout);
        setIsGeneratingPrediction(false);
      }
    },
    [stockCode, stockInfo]
  );

  // 自动加载数据的useEffect
  useEffect(() => {
    if (selectedFunction) {
      const effectiveStockCode = propStockCode || stockInfo?.code || '';
      const effectiveStockName = propStockName || stockInfo?.name || '';

      console.log('[TechnicalAnalysisPage] 数据传递调试:', {
        propStockCode,
        propStockName,
        stockInfoCode: stockInfo?.code,
        stockInfoName: stockInfo?.name,
        effectiveStockCode,
        effectiveStockName,
        selectedFunction,
        hasAnalysisData: !!analysisData,
      });

      // 如果有股票代码但没有分析数据，自动加载数据
      if (effectiveStockCode && !analysisData) {
        console.log(
          'TechnicalAnalysisPage: 有股票代码但无分析数据，自动加载数据',
          { effectiveStockCode }
        );
        // 自动加载数据
        const inputName = effectiveStockName || `股票${effectiveStockCode}`;
        handleOpenKlineChart(effectiveStockCode, inputName, dateRange);
      }
    }
  }, [
    selectedFunction,
    propStockCode,
    stockInfo?.code,
    propStockName,
    stockInfo?.name,
    analysisData,
  ]);

  // 自动触发KNN预测的useEffect
  useEffect(() => {
    if (
      shouldAutoTriggerKNN &&
      analysisData &&
      klineDataLoaded &&
      stockCode &&
      stockInfo &&
      !knnAutoTriggered &&
      !isGeneratingPrediction
    ) {
      console.log('🚀 自动触发KNN预测:', {
        stockCode,
        stockName: stockInfo.name,
      });
      setKnnAutoTriggered(true);
      setShouldAutoTriggerKNN(false);

      // 延迟500ms执行，确保UI渲染完成
      setTimeout(() => {
        handleGetKNNPrediction(undefined, undefined, true); // 传入true表示自动触发
      }, 500);
    }
  }, [
    shouldAutoTriggerKNN,
    analysisData,
    klineDataLoaded,
    stockCode,
    stockInfo,
    knnAutoTriggered,
    isGeneratingPrediction,
    handleGetKNNPrediction,
  ]);

  // 新增：初始化时间范围验证
  useEffect(() => {
    // 组件加载时验证初始时间范围
    validateTimeRange(dateRange);
  }, []); // 只在组件挂载时执行一次

  // 进度处理回调函数
  const handleProgress = useCallback((progressData: any) => {
    console.log('收到进度更新:', progressData);
    console.log('进度数据详情:', {
      progress: progressData.progress,
      data: progressData.data,
      processed_count: progressData.data?.processed_count,
      successful_count: progressData.data?.successful_count,
      failed_count: progressData.data?.failed_count,
    });

    setBatchUpdateProgress(prev => ({
      ...prev,
      // 若处于重试阶段，进度条维持100%
      progress:
        progressData.stage === 'retrying' ? 100 : progressData.progress || 0,
      currentStock: progressData.data?.current_stock || '',
      currentStockName: progressData.data?.current_stock_name || '',
      totalStocks:
        progressData.data?.total_count ||
        progressData.data?.total_stocks ||
        prev.totalStocks ||
        0,
      processedCount: progressData.data?.processed_count ?? prev.processedCount,
      successfulCount:
        progressData.data?.successful_count ?? prev.successfulCount,
      failedCount: progressData.data?.failed_count ?? prev.failedCount,
      dataRecordsCount:
        progressData.data?.data_records_count ?? prev.dataRecordsCount,
      newRecordsCount:
        progressData.data?.new_records_count !== undefined
          ? progressData.data.new_records_count
          : prev.newRecordsCount,
      totalKlineRecords:
        progressData.data?.total_kline_records_from_db !== undefined
          ? progressData.data.total_kline_records_from_db
          : prev.totalKlineRecords,
      totalExpectedRecords:
        progressData.data?.total_expected_records !== undefined
          ? progressData.data.total_expected_records
          : prev.totalExpectedRecords,
      completenessScore:
        progressData.data?.completeness_score !== undefined
          ? progressData.data.completeness_score
          : prev.completenessScore,
      stage: progressData.stage || prev.stage,
      message: progressData.message || prev.message,
    }));
  }, []);

  // 技术分析数据准备批量更新 - 固定时间范围为2022-01-01到当前日期
  const updateMagicSortData = useCallback(async () => {
    setUpdatingMagicSort(true);
    setError(null);
    setSuccess(null);

    try {
      // 步骤1：固定时间范围（2022-01-01到当前日期）
      const fixedStartDate = '2022-01-01';
      const today = new Date();
      const fixedEndDate = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;

      console.log('步骤1：固定时间范围:', fixedStartDate, '至', fixedEndDate);

      // 导入技术分析批量更新服务
      const { technicalAnalysisBatchUpdateService } =
        await import('../services/technicalAnalysisBatchUpdateService');

      // 生成任务ID
      const taskId = `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

      console.log('开始技术分析数据准备批量更新:', {
        startDate: fixedStartDate,
        endDate: fixedEndDate,
        clientId: wsClientId,
        taskId,
      });

      // 显示进度对话框
      setBatchUpdateProgress({
        visible: true,
        progress: 0,
        currentStock: '',
        currentStockName: '',
        totalStocks: 0,
        processedCount: 0,
        successfulCount: 0,
        failedCount: 0,
        dataRecordsCount: 0,
        newRecordsCount: 0,
        totalKlineRecords: 0,
        totalExpectedRecords: 0,
        completenessScore: 0,
        stage: 'processing',
        message: '正在连接服务器...',
      });

      try {
        // 建立WebSocket连接
        await technicalAnalysisBatchUpdateService.connectWebSocket(
          wsClientId,
          handleProgress
        );
        console.log('技术分析批量更新WebSocket连接已建立');
      } catch (wsError) {
        console.warn('WebSocket连接失败，继续使用HTTP模式:', wsError);
      }

      // 步骤2-6：调用技术分析批量更新API（后端会执行步骤2-6）
      // 不传递日期参数，后端会使用默认值（2022-01-01到当前日期）
      const result =
        await technicalAnalysisBatchUpdateService.batchUpdateTechnicalAnalysis(
          {
            period: 'daily',
          },
          wsClientId,
          taskId
        );

      if (result.success && result.data) {
        // 步骤7：前端展示：前端显示更新成功的摘要信息
        const summary = technicalAnalysisBatchUpdateService.generateSummary(
          result.data
        );

        // 延迟2秒后隐藏进度对话框
        setTimeout(() => {
          setBatchUpdateProgress(prev => ({ ...prev, visible: false }));
        }, 2000);

        setSuccess(`✅ 技术分析数据准备完成！${summary}`);
        console.log('技术分析批量更新成功:', result.data);
      } else {
        setBatchUpdateProgress(prev => ({ ...prev, visible: false }));
        setError(typeof result.error === 'string' ? (result.error || '技术分析数据准备失败') : (result.error?.message || '技术分析数据准备失败'));
      }
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : '技术分析数据准备失败';
      setBatchUpdateProgress(prev => ({ ...prev, visible: false }));
      setError(errorMessage);
      console.error('技术分析数据准备批量更新失败:', err);
    } finally {
      setUpdatingMagicSort(false);

      // 断开WebSocket连接
      try {
        const { technicalAnalysisBatchUpdateService } =
          await import('../services/technicalAnalysisBatchUpdateService');
        technicalAnalysisBatchUpdateService.disconnectWebSocket();
      } catch (error) {
        console.error('断开WebSocket连接失败:', error);
      }
    }
  }, [wsClientId, handleProgress]);

  // 新增：计算指数数据更新时间范围
  const calculateIndexDateRange = useCallback(
    (rangeType: '4_years' | '1_week'): DateRange => {
      const today = new Date();
      const endDate = today.toISOString().split('T')[0];
      let startDate: string;

      if (rangeType === '4_years') {
        // 最近四年：从今天往前推4年，起始日期为该年的1月1日
        const startYear = today.getFullYear() - 4;
        startDate = `${startYear}-01-01`;
      } else {
        // 最近一周：从今天往前推7天
        const start = new Date(today);
        start.setDate(start.getDate() - 7);
        startDate = start.toISOString().split('T')[0];
      }

      return {
        startDate,
        endDate,
      };
    },
    []
  );

  // 新增：指数数据更新处理函数
  const handleIndexDataUpdate = useCallback(async () => {
    // 根据选择的时间范围计算实际日期
    const calculatedRange = calculateIndexDateRange(indexTimeRange);

    setIsUpdatingIndex(true);
    setIndexUpdateStatus('正在更新指数数据...');

    try {
      // 调用指数数据更新服务
      const request: MarketDataUpdateRequest = {
        start_date: calculatedRange.startDate,
        end_date: calculatedRange.endDate,
      };

      const result = await marketDataService.updateMarketData(request);

      if (result.success) {
        if (result.total_records > 0) {
          setIndexUpdateStatus(
            `✅ 指数数据更新完成！共更新 ${result.total_records} 条记录，涉及指数：${result.updated_indices.join('、')}`
          );
        } else {
          setIndexUpdateStatus(
            `⚠️ 指数数据更新完成，但未获取到新数据。可能是：1) 日期范围内无交易数据 2) 数据源暂时不可用。建议尝试更近的日期范围。`
          );
        }
      } else {
        // 检查是否有具体的错误信息
        if (result.errors && result.errors.length > 0) {
          const errorSummary = result.errors.slice(0, 2).join('；');
          setIndexUpdateStatus(
            `❌ 更新失败：${errorSummary}${result.errors.length > 2 ? '...' : ''}`
          );
        } else {
          setIndexUpdateStatus(`❌ 更新失败：${result.message}`);
        }
      }

      // 根据状态类型设置不同的清除时间
      const clearTimeout = result.success ? 8000 : 10000; // 成功5秒，失败10秒
      setTimeout(() => {
        setIndexUpdateStatus('');
        setIsUpdatingIndex(false);
      }, clearTimeout);
    } catch (error) {
      console.error('更新指数数据失败:', error);
      setIndexUpdateStatus('更新失败，请重试');
      setIsUpdatingIndex(false);
    }
  }, [indexTimeRange, calculateIndexDateRange]);

  // 检查股票是否在MagicSort表中，并返回股票名称
  const checkStockInMagicSort = useCallback(
    async (
      stockCode: string
    ): Promise<{ isInMagicSort: boolean; stockName?: string }> => {
      try {
        console.log('开始检查股票是否在MagicSort表中:', stockCode);
        const result = await magicSortService.getStockMagicSortInfo(stockCode);
        const isInMagicSort = !!(
          result.success &&
          result.data &&
          result.data.magic_sort_info !== null
        );
        const stockName = result.data?.magic_sort_info?.stock_name;
        console.log('MagicSort检查结果:', {
          stockCode,
          isInMagicSort,
          stockName,
          result,
        });
        return { isInMagicSort, stockName };
      } catch (error) {
        console.error('检查股票是否在MagicSort表中失败:', error);
        return { isInMagicSort: false };
      }
    },
    []
  );

  // 单支股票数据更新
  const updateSingleStockData = useCallback(async () => {
    if (!stockCode.trim()) {
      setError('请先输入股票代码');
      return;
    }

    setUpdatingSingleStock(true);
    setError(null);
    setSuccess(null);

    try {
      const currentStockCode = stockCode.trim();

      // 验证日期范围
      const startDate = new Date(dateRange.startDate);
      const endDate = new Date(dateRange.endDate);

      if (startDate > endDate) {
        setError('开始日期不能晚于结束日期');
        return;
      }

      console.log('开始更新单支股票K线数据:', {
        stockCode: currentStockCode,
        startDate: dateRange.startDate,
        endDate: dateRange.endDate,
      });

      // 步骤1: 检查股票是否在MagicSort表中
      const { isInMagicSort } = await checkStockInMagicSort(currentStockCode);

      if (!isInMagicSort) {
        console.log('股票不在MagicSort表中，显示提示对话框');
        setShowMagicSortDialog(true);
        setError('该股票不在神奇排序系统中，请先将该股票加入神奇排序股票池');
        return;
      }

      console.log('股票已在MagicSort表中，开始获取K线数据');
      setSuccess('股票在神奇排序系统中，正在获取K线数据...');

      // 步骤2: 更新K线数据
      const { klineService } = await import('../services/klineService');

      // 调用K线数据更新API，从外部数据源获取并存储到数据库，限制最多6000条数据
      const result = await klineService.updateKlineData(
        {
          stock_code: currentStockCode,
          period: 'daily',
          limit: 6000, // 限制最多6000条数据
          start_date: dateRange.startDate,
          end_date: dateRange.endDate,
        },
        true
      ); // 强制刷新

      if (result.success && result.data) {
        // 使用total_count字段获取实际数据量，如果不存在则使用data.length
        const dataCount =
          result.data.total_count || result.data.data?.length || 0;
        const finalMessage = `✅ 股票 ${currentStockCode} K线数据更新成功！共获取 ${dataCount} 条K线数据`;

        setSuccess(finalMessage);
        console.log('单支股票数据更新成功:', result.data);
      } else {
        setError(result.message || '获取K线数据失败');
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '更新失败';
      setError(errorMessage);
      console.error('单支股票数据更新失败:', err);
    } finally {
      setUpdatingSingleStock(false);
    }
  }, [stockCode, dateRange, checkStockInMagicSort]);

  // KNN预测相关函数 - 升级为集成预测 v3.0
  // 处理更新技术分析报告 - 严格按照6步操作逻辑执行，集成进度管理
  const handleUpdateReport = useCallback(async () => {
    if (!reportSectionRef.current) {
      console.warn('报告组件未加载');
      return;
    }

    // 初始化进度管理器
    const manager = new TechnicalAnalysisProgressManager({
      enableTimeEstimation: true,
      enableHistoryTracking: true,
      maxHistorySize: 10,
      onProgressUpdate: handleProgressUpdate,
      onStepComplete: handleStepComplete,
      onAllComplete: handleAllComplete,
    });

    setProgressManager(manager);
    setProgressSteps(manager.getAllSteps());
    setShowProgress(true);
    setTechnicalAnalysisLoading(true);
    setTechnicalAnalysisError(null);

    try {
      // 获取有效的股票名称
      const effectiveStockName = propStockName || stockInfo?.name || '';
      console.log('开始技术分析报告生成:', {
        stockCode,
        stockName: effectiveStockName,
      });

      // 开始进度管理
      manager.start();

      // 步骤1: 清除分析报告展示区的内容
      await manager.executeStep('clear-content', async () => {
        console.log('步骤1: 清除分析报告展示区的内容');
        try {
          if (reportSectionRef.current) {
            reportSectionRef.current.clearContent();
          }
        } catch (clearError) {
          console.warn('清除报告内容时出现警告:', clearError);
          // 清除失败不影响后续操作，继续执行
        }
      });

      // 检查是否有技术指标数据
      if (!analysisData || !analysisData.unifiedData!) {
        throw new Error('技术指标数据未加载，请先加载技术分析数据');
      }

      // 步骤2: 技术指标数据提取
      await manager.executeStep('extract-data', async () => {
        console.log('步骤2: 技术指标数据提取');
        const currentPrice =
          analysisData.klineData[analysisData.klineData.length - 1]?.close || 0;

        // 使用增强的技术指标数据提取服务
        const indicatorData = technicalAnalysisAIService.extractIndicatorData(
          analysisData.unifiedData!!,
          currentPrice
        );

        // 验证技术指标数据
        if (!technicalAnalysisAIService.validateIndicatorData(indicatorData)) {
          throw new Error('技术指标数据验证失败');
        }

        console.log(
          '技术指标数据提取完成:',
          technicalAnalysisAIService.getIndicatorDataSummary(indicatorData)
        );
      });

      // 步骤3: 生成专业提示词
      await manager.executeStep('build-prompt', async () => {
        console.log('步骤3: 生成专业提示词');
        const selectedModel = aiConfig.selected_model || 'deepseek';

        // 构建技术分析请求
        const technicalRequest: TechnicalAnalysisRequest = {
          stockCode: stockCode,
          stockName: effectiveStockName,
          model: selectedModel as 'deepseek' | 'qwen',
          indicatorData: technicalAnalysisAIService.extractIndicatorData(
            analysisData.unifiedData!!,
            analysisData.klineData[analysisData.klineData.length - 1]?.close ||
              0
          ),
          currentPrice:
            analysisData.klineData[analysisData.klineData.length - 1]?.close ||
            0,
        };

        console.log('专业提示词生成完成');
      });

      // 保存步骤4的AI分析结果，供步骤5使用
      let aiAnalysisResult: TechnicalAnalysisResponse | null = null;

      // 步骤4: AI模型分析
      await manager.executeStep('ai-analysis', async () => {
        console.log('步骤4: 发送提示词给AI模型');
        const currentPrice =
          analysisData.klineData[analysisData.klineData.length - 1]?.close || 0;
        const selectedModel = aiConfig.selected_model || 'deepseek';

        const technicalRequest: TechnicalAnalysisRequest = {
          stockCode: stockCode,
          stockName: effectiveStockName,
          model: selectedModel as 'deepseek' | 'qwen',
          indicatorData: technicalAnalysisAIService.extractIndicatorData(
            analysisData.unifiedData!,
            currentPrice
          ),
          currentPrice: currentPrice,
        };

        // 调用AI分析并保存结果
        aiAnalysisResult =
          await technicalAnalysisAIService.performTechnicalAnalysis(
            technicalRequest
          );

        // 如果AI分析失败，检查错误信息是否提示后台可能还在处理
        if (!aiAnalysisResult.success || !aiAnalysisResult.data) {
          const errorMessage = aiAnalysisResult.error || 'AI模型分析失败';

          // 如果错误信息提示后台可能还在处理，不立即抛出错误，允许后续步骤尝试从数据库读取
          if (
            errorMessage.includes('后台正在处理') ||
            errorMessage.includes('后台可能仍在处理') ||
            errorMessage.includes('后台可能正在处理') ||
            errorMessage.includes('请稍后刷新页面')
          ) {
            console.warn('AI分析请求失败，但后台可能正在处理:', errorMessage);
            // 不抛出错误，允许后续步骤继续执行
            // 将结果标记为失败，但不阻止后续步骤
            return; // 提前返回，不抛出错误
          }

          // 其他类型的错误，正常抛出
          throw new Error(errorMessage);
        }

        console.log('AI模型分析完成，结果已保存');
      });

      // 步骤5: 保存到数据库（增强版，支持重试和验证）
      await manager.executeStep(
        'save-database',
        async () => {
          console.log('步骤5: 存入数据库AI_Report表');

          try {
            // 如果步骤4成功，直接保存结果
            if (
              aiAnalysisResult &&
              aiAnalysisResult.success &&
              aiAnalysisResult.data
            ) {
              const reportContent =
                aiAnalysisResult.data.reasoning ||
                aiAnalysisResult.data.analysis;
              console.log(
                '报告内容长度:',
                reportContent ? reportContent.length : 0
              );

              if (reportContent && reportContent.trim().length > 0) {
                console.log('开始保存到数据库...');
                const savedReport = await aiReportService.updateReportContent(
                  stockCode,
                  reportContent
                );

                // 验证数据库保存结果
                if (savedReport && savedReport.analysis_report) {
                  console.log('数据库保存完成，报告ID:', savedReport.id);
                  return; // 成功保存，退出
                }
              }
            }

            // 如果步骤4失败或结果为空，尝试从数据库读取已有结果（可能后台正在处理）
            console.log('步骤4失败或结果为空，尝试从数据库读取已有结果...');

            // 等待一小段时间，让后台有时间保存结果
            await new Promise(resolve => setTimeout(resolve, 3000)); // 等待3秒

            try {
              const existingReport = await aiReportService.getReport(stockCode);

              if (
                existingReport &&
                existingReport.analysis_report &&
                existingReport.analysis_report.trim().length > 0
              ) {
                console.log('从数据库读取到已有报告，可能后台已处理完成');
                // 如果报告存在且不为空，说明后台已处理完成，直接返回成功
                return;
              } else {
                // 如果报告不存在或为空，说明后台还在处理或处理失败
                throw new Error(
                  '数据库中未找到有效报告，可能后台还在处理中或处理失败'
                );
              }
            } catch (dbError) {
              console.warn('从数据库读取报告失败:', dbError);

              // 如果步骤4失败但错误信息提示可能后台还在处理
              if (
                aiAnalysisResult &&
                !aiAnalysisResult.success &&
                aiAnalysisResult.error &&
                aiAnalysisResult.error.includes('后台正在处理')
              ) {
                console.log('根据错误信息，后台可能正在处理，允许继续');
                // 不抛出错误，允许后续步骤继续执行（步骤6会尝试刷新显示）
                return;
              }

              // 否则抛出错误
              if (!aiAnalysisResult || !aiAnalysisResult.success) {
                throw new Error(
                  `AI分析失败: ${aiAnalysisResult?.error || '未知错误'}。可能后台正在处理，请稍后刷新页面查看结果`
                );
              } else {
                throw new Error('数据库保存和读取都失败');
              }
            }
          } catch (error) {
            console.error('步骤5执行失败:', error);
            throw error; // 重新抛出错误，让进度管理器处理重试
          }
        },
        3
      ); // 最多重试3次

      // 步骤6: 更新报告展示
      await manager.executeStep('update-display', async () => {
        console.log('步骤6: 更新报告展示区内容');
        await reportSectionRef.current!.triggerGeneration(false); // 不强制重新生成，直接刷新显示

        console.log('报告展示更新完成');
      });

      // 完成所有步骤
      manager.completeAll();
      console.log('技术分析报告生成成功');
    } catch (error) {
      console.error('技术分析报告生成失败:', error);
      const errorMessage =
        error instanceof Error ? error.message : '技术分析报告生成失败';
      setTechnicalAnalysisError(errorMessage);

      // 降级处理：使用标准报告生成
      try {
        console.log('降级到标准报告生成');
        await reportSectionRef.current!.triggerGeneration(true);
      } catch (fallbackError) {
        console.error('降级报告生成也失败:', fallbackError);
        setTechnicalAnalysisError('所有报告生成方式都失败');
      }

      // 隐藏进度显示
      setShowProgress(false);
      setTechnicalAnalysisLoading(false);
    }
  }, [
    stockCode,
    propStockName,
    stockInfo,
    analysisData,
    reportSectionRef,
    aiConfig,
    handleProgressUpdate,
    handleStepComplete,
    handleAllComplete,
  ]);

  // 重置KNN预测状态的函数
  const resetKNNStates = useCallback(() => {
    setShowKNNPrediction(false);
    setKnnPredictionResult(null);
    setKnnPredictionError(null);
    setShouldAutoTriggerKNN(false);
    setKnnAutoTriggered(false);
  }, []);

  // 当股票代码或功能变化时，重置KNN预测状态
  useEffect(() => {
    console.log('TechnicalAnalysisPage: 重置KNN预测状态', {
      stockCode,
      selectedFunction,
    });
    resetKNNStates();
  }, [stockCode, selectedFunction, resetKNNStates]);

  // 如果选择了K线图功能，检查是否需要强制显示数据准备页面
  if (selectedFunction === 'kline_basic') {
    // 如果强制显示数据准备页面，直接显示数据准备页面
    if (showDataPreparation) {
      console.log('TechnicalAnalysisPage: 强制显示数据准备页面', {
        showDataPreparation,
      });
    } else {
      // 如果有股票数据，跳过数据准备页面，直接显示K线图
      const effectiveStockCode = propStockCode || stockInfo?.code || '';
      if (
        effectiveStockCode &&
        analysisData &&
        analysisData.klineData.length > 0
      ) {
        console.log('TechnicalAnalysisPage: 有股票数据，直接显示K线图', {
          effectiveStockCode,
          klineDataLength: analysisData.klineData.length,
        });
        // 继续执行后面的逻辑，不要在这里return
      } else {
        console.log('TechnicalAnalysisPage: 没有股票数据，显示数据准备页面', {
          effectiveStockCode,
          hasAnalysisData: !!analysisData,
        });
      }
    }
  }

  // MagicSortNotFoundDialog组件
  const MagicSortNotFoundDialog = () => (
    <div className={`modal-overlay ${showMagicSortDialog ? 'show' : ''}`}>
      <div className='modal-content'>
        <div className='modal-header'>
          <h3>股票未在排序系统中</h3>
        </div>
        <div className='modal-body'>
          <p>
            股票 <strong>{stockCode}</strong> 不在MagicSort排序系统中。
          </p>
          <p>
            请先前往&ldquo;神奇排序&rdquo;功能模块加入这支股票，然后再进行技术分析。
          </p>
        </div>
        <div className='modal-footer'>
          <button
            className='btn btn-secondary'
            onClick={() => setShowMagicSortDialog(false)}
          >
            取消
          </button>
          <button
            className='btn btn-primary'
            onClick={() => {
              setShowMagicSortDialog(false);
              if (onMagicSort) {
                onMagicSort();
              }
            }}
          >
            前往神奇排序
          </button>
        </div>
      </div>
    </div>
  );

  // 如果有选中的功能，直接渲染功能组件
  console.log('TechnicalAnalysisPage: 检查selectedFunction', {
    selectedFunction,
  });

  if (selectedFunction) {
    const effectiveStockCode = propStockCode || stockInfo?.code || '';
    const effectiveStockName = propStockName || stockInfo?.name || '';

    console.log('TechnicalAnalysisPage: 渲染功能组件', {
      selectedFunction,
      propStockCode,
      propStockName,
      stockInfoCode: stockInfo?.code,
      stockInfoName: stockInfo?.name,
      effectiveStockCode,
      effectiveStockName,
      hasStockInfo: !!stockInfo,
      stockInfoObject: stockInfo,
    });

    console.log(
      'TechnicalAnalysisPage: 股票代码有效，渲染TechnicalAnalysisFunction',
      {
        selectedFunction,
        effectiveStockCode,
        effectiveStockName,
        hasAnalysisData: !!analysisData,
        analysisDataKlineLength: analysisData?.klineData?.length,
      }
    );
    return (
      <div className='technical-analysis-page'>
        {/* MagicSort提示框 */}
        <MagicSortNotFoundDialog />

        {/* 主要内容区域 */}
        <div className='main-content'>
          {/* 进度显示组件 */}
          {showProgress && (
            <TechnicalAnalysisProgress
              steps={progressSteps}
              currentStep={currentStepIndex}
              totalProgress={totalProgress}
              estimatedRemainingTime={estimatedRemainingTime}
              showTimeEstimate={true}
              compactMode={false}
              className='progress-display'
            />
          )}

          {/* 技术分析功能组件 */}
          <TechnicalAnalysisFunction
            functionId={selectedFunction}
            stockCode={effectiveStockCode}
            stockName={effectiveStockName}
            initialData={
              analysisData
                ? {
                    klineData: analysisData.klineData,
                    indicators: analysisData.indicators,
                    movingAverages: analysisData.movingAverages,
                  }
                : undefined
            }
            skipDataLoading={false}
            // 新增：传递报告组件引用
            reportSectionRef={reportSectionRef}
            // 新增功能按钮相关属性
            onKNNPrediction={handleGetKNNPrediction}
            onUpdateReport={handleUpdateReport}
            knnLoading={isGeneratingPrediction}
            reportLoading={technicalAnalysisLoading} // 使用技术分析报告生成状态
            // 新增KNN预测相关属性传递
            showKNNPrediction={showKNNPrediction}
            knnPredictionResult={knnPredictionResult}
            knnPredictionError={knnPredictionError}
            // 新增指数模式支持
            isIndexMode={isIndexModeState}
          />
        </div>
      </div>
    );
  }

  return (
    <V4PageWrapper
      title='技术指标分析'
      subtitle='专业的股票技术分析工具，支持多种技术指标分析'
      showParticles={true}
      particleCount={40}
      backgroundColor='subtle'
      contentClassName='v4-technical-content'
    >
      <style>{`
        .v4-technical-content {
          padding: 0;
        }

        .v4-welcome-icon {
          font-size: 4rem;
          margin-bottom: 1rem;
          animation: v4-float 3s ease-in-out infinite;
        }

        .v4-welcome-title {
          font-size: 1.75rem;
          font-weight: 700;
          margin-bottom: 1rem;
          text-align: center;
        }

        .v4-welcome-description {
          font-size: 1rem;
          color: var(--text-secondary, rgba(255, 255, 255, 0.7));
          margin-bottom: 2rem;
          text-align: center;
        }

        .feature-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 1rem;
          margin-bottom: 2rem;
        }

        .v4-feature-card {
          min-height: 180px;
        }

        .v4-empty-selection {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 1rem;
          padding: 3rem 2rem;
          border-radius: 16px;
          text-align: center;
        }

        .v4-empty-icon {
          font-size: 3rem;
        }

        .v4-empty-title {
          font-size: 1.25rem;
          margin: 0;
        }

        .v4-empty-description {
          font-size: 0.875rem;
          color: var(--text-secondary, rgba(255, 255, 255, 0.7));
          margin: 0;
        }

        .v4-function-title {
          color: white;
          margin-bottom: 1rem;
          text-align: center;
        }

        @media (max-width: 768px) {
          .feature-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* MagicSort提示框 */}
      <MagicSortNotFoundDialog />

      {/* 主要内容区域 */}
      <div className='main-content'>
        <div className='welcome-content'>
          <div className='v4-welcome-icon'>📊</div>
          <h2 className='v4-welcome-title v4-gradient-text-cyan'>
            技术指标分析
          </h2>
          <p className='v4-welcome-description'>
            选择左侧菜单中的技术分析功能开始分析
          </p>
          <div className='feature-grid'>
            <HolographicCard
              icon='📈'
              title='K线图分析'
              description='基础K线图和高级K线图分析'
              glowColor='blue'
              variant='default'
              className='v4-feature-card'
            >
              <div className='v4-feature-icon'>📈</div>
            </HolographicCard>
            <HolographicCard
              icon='📉'
              title='趋势指标'
              description='移动平均线、趋势线分析'
              glowColor='cyan'
              variant='default'
              className='v4-feature-card'
            >
              <div className='v4-feature-icon'>📉</div>
            </HolographicCard>
            <HolographicCard
              icon='📊'
              title='动量指标'
              description='MACD、RSI、KDJ指标分析'
              glowColor='purple'
              variant='default'
              className='v4-feature-card'
            >
              <div className='v4-feature-icon'>📊</div>
            </HolographicCard>
            <HolographicCard
              icon='📋'
              title='波动性指标'
              description='布林带、ATR指标分析'
              glowColor='orange'
              variant='default'
              className='v4-feature-card'
            >
              <div className='v4-feature-icon'>📋</div>
            </HolographicCard>
          </div>
          {!selectedFunction && (
            <div className='v4-empty-selection v4-glass'>
              <div className='v4-empty-icon'>⚡</div>
              <h3 className='v4-empty-title v4-gradient-text-v2'>
                请选择分析功能
              </h3>
              <p className='v4-empty-description'>
                请输入股票代码开始技术指标分析
              </p>

              {/* 功能选择按钮 */}
              <div className='function-buttons'>
                <h4 className='v4-function-title'>选择技术指标</h4>
                <div className='button-grid'>
                  <button
                    className='function-button'
                    onClick={() => handleTechnicalFunctionSelect('rsi')}
                    style={{
                      background: 'linear-gradient(135deg, #2196F3, #1976D2)',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '12px 24px',
                      color: 'white',
                      fontSize: '14px',
                      fontWeight: '500',
                      cursor: 'pointer',
                      transition: 'all 0.3s ease',
                      margin: '4px',
                    }}
                    onMouseOver={e => {
                      e.currentTarget.style.transform = 'translateY(-2px)';
                      e.currentTarget.style.boxShadow =
                        '0 4px 12px rgba(33, 150, 243, 0.3)';
                    }}
                    onMouseOut={e => {
                      e.currentTarget.style.transform = 'translateY(0)';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    📊 RSI指标
                  </button>

                  <button
                    className='function-button'
                    onClick={() => handleTechnicalFunctionSelect('macd')}
                    style={{
                      background: 'linear-gradient(135deg, #4CAF50, #388E3C)',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '12px 24px',
                      color: 'white',
                      fontSize: '14px',
                      fontWeight: '500',
                      cursor: 'pointer',
                      transition: 'all 0.3s ease',
                      margin: '4px',
                    }}
                    onMouseOver={e => {
                      e.currentTarget.style.transform = 'translateY(-2px)';
                      e.currentTarget.style.boxShadow =
                        '0 4px 12px rgba(76, 175, 80, 0.3)';
                    }}
                    onMouseOut={e => {
                      e.currentTarget.style.transform = 'translateY(0)';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    📈 MACD指标
                  </button>

                  <button
                    className='function-button'
                    onClick={() =>
                      handleTechnicalFunctionSelect('kline_advanced')
                    }
                    style={{
                      background: 'linear-gradient(135deg, #FF9800, #F57C00)',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '12px 24px',
                      color: 'white',
                      fontSize: '14px',
                      fontWeight: '500',
                      cursor: 'pointer',
                      transition: 'all 0.3s ease',
                      margin: '4px',
                    }}
                    onMouseOver={e => {
                      e.currentTarget.style.transform = 'translateY(-2px)';
                      e.currentTarget.style.boxShadow =
                        '0 4px 12px rgba(255, 152, 0, 0.3)';
                    }}
                    onMouseOut={e => {
                      e.currentTarget.style.transform = 'translateY(0)';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    📉 高级K线图
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </V4PageWrapper>
  );
};

// 包装组件，添加错误边界
const TechnicalAnalysisPageWithErrorBoundary: React.FC<
  TechnicalAnalysisPageProps
> = props => {
  return (
    <ErrorBoundary>
      <TechnicalAnalysisPage {...props} />
    </ErrorBoundary>
  );
};

export default TechnicalAnalysisPageWithErrorBoundary;
