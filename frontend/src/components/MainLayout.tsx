/**
 * 股票分析大师系统 - 主布局组件
 * ================================
 *
 * 这是股票分析大师系统的主布局组件，负责：
 * 1. 左侧导航栏的显示和状态管理
 * 2. 主内容区域的页面切换
 * 3. 各种分析页面的状态管理
 *
 * 技术栈：
 * - React 18: 现代化前端框架
 * - TypeScript: 类型安全的JavaScript
 * - Framer Motion: 动画效果
 *
 * 作者: 股票分析大师团队
 * 版本: v3.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import LeftSidebar from './LeftSidebar';
import WelcomePage from './WelcomePage';
import MagicSortResults from './MagicSortResults';
import StockDataDialog from './StockDataDialog';
import IndustrySectorPage from '../pages/IndustrySectorPage';
import KNNPredictionPage from '../pages/KNNPredictionPage';

// IndexStock 类型定义
interface IndexStock {
  code: string;
  name: string;
  type: string;
}
import KNNPredictionAccuracyPage from '../pages/KNNPredictionAccuracyPage';
import DQNStrategyPage from '../pages/DQNStrategyPage';
import LstmKnnHybridPage from '../pages/LstmKnnHybridPage';
import KNNNewPredictionPage from '../pages/KNNNewPredictionPage';
import LSTMNewPredictionPage from '../pages/LSTMNewPredictionPage';
import MagicNineTurnFilterPage from '../pages/MagicNineTurnFilterPage';
import AIAnalysisComparisonPage from '../pages/AIAnalysisComparisonPage';
import ComprehensiveAnalysisPage from '../pages/ComprehensiveAnalysisPage';
import TodayPredictionResultsPage from '../pages/TodayPredictionResultsPage';
import StockExpertAnalysisPage from '../pages/StockExpertAnalysisPage';
import ShortTermTechnicalPage from '../pages/ShortTermTechnicalPage';
import HotStocksAnalysisPage from '../pages/HotStocksAnalysisPage';
import IndustryStockRecommendationPage from '../pages/IndustryStockRecommendationPage';
import IndustryAnalysisReportPage from '../pages/IndustryAnalysisReportPage';
import MarketSentimentScore from './MarketSentimentScore';
import WeeklyTradingDayProbabilityPage from '../pages/WeeklyTradingDayProbabilityPage';
import MonthlyTradingDayProbabilityPage from '../pages/MonthlyTradingDayProbabilityPage';
import MultiDimensionalPriceAnalysisPage from '../pages/MultiDimensionalPriceAnalysisPage';
import KNNBacktestPage from '../pages/KNNBacktestPage';
import NewsSentimentPage from '../pages/NewsSentimentPage';
import SettingsPage from '../pages/SettingsPage';
import './MainLayout.css';

interface MainLayoutProps {
  // 可以在这里添加额外的props
}

const MainLayout: React.FC<MainLayoutProps> = () => {
  // 页面状态管理
  const [showWelcome, setShowWelcome] = useState(true);
  const [showIndustrySector, setShowIndustrySector] = useState(false);
  const [showMagicSortResults, setShowMagicSortResults] = useState(false);
  const [showTechnicalAnalysis, setShowTechnicalAnalysis] = useState(false);
  const [showDataPreparation, setShowDataPreparation] = useState(false);
  const [showMarketTrend, setShowMarketTrend] = useState(false);
  const [showKNNPrediction, setShowKNNPrediction] = useState(false);
  const [showKNNPredictionAccuracy, setShowKNNPredictionAccuracy] =
    useState(false);
  const [showDQNStrategy, setShowDQNStrategy] = useState(false);
  const [showLstmKnnHybrid, setShowLstmKnnHybrid] = useState(false);
  const [showComprehensiveAnalysis, setShowComprehensiveAnalysis] =
    useState(false);
  const [showMagicNineTurnFilter, setShowMagicNineTurnFilter] = useState(false);
  const [showAIAnalysisComparison, setShowAIAnalysisComparison] =
    useState(false);
  const [showWeeklyTradingDayProbability, setShowWeeklyTradingDayProbability] =
    useState(false);
  const [
    showMonthlyTradingDayProbability,
    setShowMonthlyTradingDayProbability,
  ] = useState(false);
  const [
    showMultiDimensionalPriceAnalysis,
    setShowMultiDimensionalPriceAnalysis,
  ] = useState(false);
  const [showStockExpertAnalysis, setShowStockExpertAnalysis] = useState(false);
  const [showTodayPredictionResults, setShowTodayPredictionResults] =
    useState(false);
  const [showHotStocksAnalysis, setShowHotStocksAnalysis] = useState(false);
  const [showIndustryRecommendation, setShowIndustryRecommendation] =
    useState(false);
  const [showIndustryAnalysisReport, setShowIndustryAnalysisReport] =
    useState(false);
  const [showMarketSentimentScore, setShowMarketSentimentScore] =
    useState(false);
  const [showGuliFeitian, setShowGuliFeitian] = useState(false);
  const [showQiangbao, setShowQiangbao] = useState(false);
  const [showYisizhangting, setShowYisizhangting] = useState(false);
  const [showSanyangkaitai, setShowSanyangkaitai] = useState(false);
  const [showKNNBacktest, setShowKNNBacktest] = useState(false);
  const [showNewsSentiment, setShowNewsSentiment] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [showKNNNewPrediction, setShowKNNNewPrediction] = useState(false);
  const [showLSTMNewPrediction, setShowLSTMNewPrediction] = useState(false);
  const [selectedIndustrySector, setSelectedIndustrySector] =
    useState<string>('');
  const [selectedIndustryName, setSelectedIndustryName] = useState<string>('');

  // 技术分析相关状态
  const [selectedTechnicalFunction, setSelectedTechnicalFunction] =
    useState<string>('');
  const [selectedTechnicalAnalysisStock, setSelectedTechnicalAnalysisStock] =
    useState<IndexStock | null>(null);

  // 用户操作状态
  const [isUserOperating, setIsUserOperating] = useState(false);

  // 股票数据对话框状态
  const [showStockDataDialog, setShowStockDataDialog] = useState(false);
  const [selectedStock, setSelectedStock] = useState<IndexStock | null>(null);

  // 魔法排序结果数据状态
  const [magicSortData, setMagicSortData] = useState<any[]>([]);
  const [magicSortAnalysis, setMagicSortAnalysis] = useState('');

  // 重置所有页面状态到欢迎页
  const resetToHome = useCallback(() => {
    setShowWelcome(true);
    setShowIndustrySector(false);
    setShowMagicSortResults(false);
    setShowTechnicalAnalysis(false);
    setShowDataPreparation(false);
    setShowMarketTrend(false);
    setShowKNNPrediction(false);
    setShowKNNPredictionAccuracy(false);
    setShowDQNStrategy(false);
    setShowLstmKnnHybrid(false);
    setShowComprehensiveAnalysis(false);
    setShowMagicNineTurnFilter(false);
    setShowAIAnalysisComparison(false);
    setShowWeeklyTradingDayProbability(false);
    setShowMonthlyTradingDayProbability(false);
    setShowMultiDimensionalPriceAnalysis(false);
    setShowStockExpertAnalysis(false);
    setShowTodayPredictionResults(false);
    setShowHotStocksAnalysis(false);
    setShowIndustryRecommendation(false);
    setShowIndustryAnalysisReport(false);
    setShowMarketSentimentScore(false);
    setShowGuliFeitian(false);
    setShowQiangbao(false);
    setShowYisizhangting(false);
    setShowSanyangkaitai(false);
    setShowKNNBacktest(false);
    setShowNewsSentiment(false);
    setShowSettings(false);
    setShowKNNNewPrediction(false);
    setShowLSTMNewPrediction(false);
    setSelectedIndustrySector('');
    setSelectedIndustryName('');
    setSelectedTechnicalFunction('');
    setSelectedTechnicalAnalysisStock(null);
  }, []);

  // 通用页面切换函数 - 先重置所有页面状态，再设置目标页面
  const switchToPage = useCallback((setter: (value: boolean) => void) => {
    setShowWelcome(false);
    setShowIndustrySector(false);
    setShowMagicSortResults(false);
    setShowTechnicalAnalysis(false);
    setShowDataPreparation(false);
    setShowMarketTrend(false);
    setShowKNNPrediction(false);
    setShowKNNPredictionAccuracy(false);
    setShowDQNStrategy(false);
    setShowLstmKnnHybrid(false);
    setShowComprehensiveAnalysis(false);
    setShowMagicNineTurnFilter(false);
    setShowAIAnalysisComparison(false);
    setShowWeeklyTradingDayProbability(false);
    setShowMonthlyTradingDayProbability(false);
    setShowMultiDimensionalPriceAnalysis(false);
    setShowStockExpertAnalysis(false);
    setShowTodayPredictionResults(false);
    setShowHotStocksAnalysis(false);
    setShowIndustryRecommendation(false);
    setShowIndustryAnalysisReport(false);
    setShowMarketSentimentScore(false);
    setShowGuliFeitian(false);
    setShowQiangbao(false);
    setShowYisizhangting(false);
    setShowSanyangkaitai(false);
    setShowKNNBacktest(false);
    setShowNewsSentiment(false);
    setShowSettings(false);
    setShowKNNNewPrediction(false);
    setShowLSTMNewPrediction(false);
    setSelectedIndustrySector('');
    setSelectedIndustryName('');
    setter(true); // 最后设置目标页面为 true
  }, []);

  // 根据用户点击的功能卡片类型，导航到对应页面
  const handleStartAnalysis = (action?: string) => {
    switch (action) {
      case 'searchStock':
        const inputElement = document.querySelector(
          'input[placeholder="输入股票代码或名称"]'
        ) as HTMLInputElement;
        if (inputElement) {
          inputElement.focus();
        }
        break;

      case 'industryAnalysis':
        switchToPage(setShowIndustrySector);
        break;

      case 'magicSort':
        switchToPage(setShowMagicSortResults);
        break;

      case 'technicalAnalysis':
        setShowTechnicalAnalysis(true);
        setShowDataPreparation(false);
        break;

      case 'trendAnalysis':
        setShowMarketTrend(true);
        break;

      case 'aiReports':
        // AI分析功能已移除，显示市场情绪评分页面
        switchToPage(setShowMarketSentimentScore);
        break;

      case 'batchPrediction':
        switchToPage(setShowKNNPrediction);
        break;

      case 'dataDownload':
        break;

      default:
        const inputElement2 = document.querySelector(
          'input[placeholder="输入股票代码或名称"]'
        ) as HTMLInputElement;
        if (inputElement2) {
          inputElement2.focus();
        }
    }
  };

  // 读取股票数据
  const handleReadData = useCallback(
    (stockCode?: string, stockName?: string) => {
      if (stockCode && stockName) {
        const stock: IndexStock = {
          code: stockCode,
          name: stockName,
          type: 'index',
        };
        setSelectedStock(stock);
        setShowStockDataDialog(true);
      } else {
        // 如果没有传入股票信息，显示对话框让用户选择
        setShowStockDataDialog(true);
      }
    },
    []
  );

  // 魔法排序
  const handleMagicSort = useCallback(() => {
    switchToPage(setShowMagicSortResults);
  }, [switchToPage]);

  // 技术指标分析
  const handleTechnicalAnalysis = useCallback(() => {
    switchToPage(setShowTechnicalAnalysis);
  }, [switchToPage]);

  // 技术分析功能选择
  const handleTechnicalFunctionSelect = useCallback(
    (functionId: string, showDataPreparation: boolean = false) => {
      setSelectedTechnicalFunction(functionId);
      setShowDataPreparation(showDataPreparation);
      setShowTechnicalAnalysis(!showDataPreparation);
    },
    []
  );

  // 技术分析股票选择
  const handleTechnicalAnalysisStockClick = useCallback(
    (code: string, name: string) => {
      const stock: IndexStock = {
        code: code,
        name: name,
        type: 'index',
      };
      setSelectedTechnicalAnalysisStock(stock);
      switchToPage(setShowTechnicalAnalysis);
    },
    [switchToPage]
  );

  // 趋势分析
  const handleTrendAnalysis = useCallback(() => {
    switchToPage(setShowMarketTrend);
  }, [switchToPage]);

  // 大盘趋势
  const handleMarketTrend = useCallback((indexType: string) => {
    // 趋势分析功能暂未实现
    console.log('大盘趋势功能暂未实现:', indexType);
  }, []);

  // 热门股票
  const handleHotStocks = useCallback(() => {
    switchToPage(setShowHotStocksAnalysis);
  }, [switchToPage]);

  // KNN预测
  const handleKNNPrediction = useCallback(() => {
    switchToPage(setShowKNNPrediction);
  }, [switchToPage]);

  // KNN预测准确率
  const handleKNNPredictionAccuracy = useCallback(() => {
    switchToPage(setShowKNNPredictionAccuracy);
  }, [switchToPage]);

  // DQN交易策略
  const handleDQNStrategy = useCallback(() => {
    switchToPage(setShowDQNStrategy);
  }, [switchToPage]);

  // LSTM-KNN混合模型
  const handleLstmKnnHybrid = useCallback(() => {
    switchToPage(setShowLstmKnnHybrid);
  }, [switchToPage]);

  // 交叉比对（综合分析）
  const handleComprehensiveAnalysis = useCallback(() => {
    switchToPage(setShowComprehensiveAnalysis);
  }, [switchToPage]);

  // 神奇九转筛选
  const handleMagicNineTurnFilter = useCallback(() => {
    switchToPage(setShowMagicNineTurnFilter);
  }, [switchToPage]);

  // AI分析比对结果
  const handleAIAnalysisComparison = useCallback(() => {
    switchToPage(setShowAIAnalysisComparison);
  }, [switchToPage]);

  // 每周交易日涨跌概率
  const handleWeeklyTradingDayProbability = useCallback(() => {
    switchToPage(setShowWeeklyTradingDayProbability);
  }, [switchToPage]);

  // 每月涨跌概率
  const handleMonthlyTradingDayProbability = useCallback(() => {
    switchToPage(setShowMonthlyTradingDayProbability);
  }, [switchToPage]);

  // 多维价格分析
  const handleMultiDimensionalPriceAnalysis = useCallback(() => {
    switchToPage(setShowMultiDimensionalPriceAnalysis);
  }, [switchToPage]);

  // 个股分析专家
  const handleStockExpertAnalysis = useCallback(() => {
    switchToPage(setShowStockExpertAnalysis);
  }, [switchToPage]);

  // 当天预测结果
  const handleTodayPredictionResults = useCallback(() => {
    switchToPage(setShowTodayPredictionResults);
  }, [switchToPage]);

  // 市场情绪评分
  const handleMarketSentimentScore = useCallback(() => {
    switchToPage(setShowMarketSentimentScore);
  }, [switchToPage]);

  // 巨力飞天
  const handleGuliFeitian = useCallback(() => {
    switchToPage(setShowGuliFeitian);
  }, [switchToPage]);

  // 强暴技术
  const handleQiangbao = useCallback(() => {
    switchToPage(setShowQiangbao);
  }, [switchToPage]);

  // 一四涨停
  const handleYisizhangting = useCallback(() => {
    switchToPage(setShowYisizhangting);
  }, [switchToPage]);

  // 三阳开泰
  const handleSanyangkaitai = useCallback(() => {
    switchToPage(setShowSanyangkaitai);
  }, [switchToPage]);

  // KNN回测
  const handleKNNBacktest = useCallback(() => {
    switchToPage(setShowKNNBacktest);
  }, [switchToPage]);

  // 新闻情感分析
  const handleNewsSentiment = useCallback(() => {
    switchToPage(setShowNewsSentiment);
  }, [switchToPage]);

  // KNN 新系统预测
  const handleKNNNewPrediction = useCallback(() => {
    switchToPage(setShowKNNNewPrediction);
  }, [switchToPage]);

  // LSTM 新系统预测
  const handleLSTMNewPrediction = useCallback(() => {
    switchToPage(setShowLSTMNewPrediction);
  }, [switchToPage]);

  // 跳转到行业板块卡片网格页面
  const handleIndustrySectorPage = useCallback(() => {
    switchToPage(setShowIndustrySector);
  }, [switchToPage]);

  // 处理行业卡片点击，切换到AI分析报告页面
  const handleSectorCardClick = useCallback(
    (sectorId: string, sectorName: string) => {
      setSelectedIndustrySector(sectorId);
      setSelectedIndustryName(sectorName);
      setShowIndustrySector(false);
      setShowIndustryAnalysisReport(true);
    },
    []
  );

  // 设置
  const handleSettings = useCallback(() => {
    switchToPage(setShowSettings);
  }, [switchToPage]);

  // 获取当前页面的布局类名
  const getLayoutClassName = () => {
    if (showSettings) return 'settings-layout';
    if (showKNNPrediction) return 'knn-prediction-layout';
    if (showMagicSortResults) return 'magic-sort-layout';
    if (showIndustrySector) return 'industry-sector-layout';
    if (showMarketTrend) return 'trend-analysis-layout';
    if (showKNNPredictionAccuracy) return 'knn-optimization-layout';
    if (showDQNStrategy) return 'dqn-strategy-layout';
    if (showStockExpertAnalysis) return 'stock-expert-analysis-layout';
    if (showMultiDimensionalPriceAnalysis)
      return 'multi-dimensional-price-analysis-layout';
    if (showWeeklyTradingDayProbability)
      return 'weekly-trading-day-probability-layout';
    if (showMonthlyTradingDayProbability)
      return 'monthly-trading-day-probability-layout';
    if (showWelcome) return 'welcome-page-layout';
    if (showTechnicalAnalysis) return 'technical-analysis-layout';
    if (showLstmKnnHybrid) return 'lstm-knn-hybrid-layout';
    if (showComprehensiveAnalysis) return 'comprehensive-analysis-layout';
    if (showMagicNineTurnFilter) return 'magic-nine-turn-filter-layout';
    if (showAIAnalysisComparison) return 'ai-analysis-comparison-layout';
    if (showTodayPredictionResults) return 'today-prediction-results-layout';
    if (showHotStocksAnalysis) return 'hot-stocks-layout';
    if (showIndustryRecommendation) return 'industry-recommendation-layout';
    if (showIndustryAnalysisReport) return 'industry-analysis-report-layout';
    if (showMarketSentimentScore) return 'market-sentiment-score-layout';
    if (showKNNBacktest) return 'knn-backtest-layout';
    if (showNewsSentiment) return 'news-sentiment-layout';
    if (showKNNNewPrediction) return 'knn-new-prediction-layout';
    if (showLSTMNewPrediction) return 'lstm-new-prediction-layout';
    if (
      showGuliFeitian ||
      showQiangbao ||
      showYisizhangting ||
      showSanyangkaitai
    )
      return 'short-term-technical-layout';
    return '';
  };

  return (
    <div className={`main-layout ${getLayoutClassName()}`}>
      <LeftSidebar
        onReadData={handleReadData}
        onMagicSort={handleMagicSort}
        onTechnicalAnalysis={handleTechnicalAnalysis}
        onTechnicalFunctionSelect={handleTechnicalFunctionSelect}
        onTechnicalAnalysisStockClick={handleTechnicalAnalysisStockClick}
        onTrendAnalysis={handleTrendAnalysis}
        onMarketTrend={handleMarketTrend}
        onHotStocks={handleHotStocks}
        onKNNPrediction={handleKNNPrediction}
        onKNNPredictionAccuracy={handleKNNPredictionAccuracy}
        onDQNStrategy={handleDQNStrategy}
        onLstmKnnHybrid={handleLstmKnnHybrid}
        onComprehensiveAnalysis={handleComprehensiveAnalysis}
        onMagicNineTurnFilter={handleMagicNineTurnFilter}
        onAIAnalysisComparison={handleAIAnalysisComparison}
        onSettings={handleSettings}
        onWeeklyTradingDayProbability={handleWeeklyTradingDayProbability}
        onMonthlyTradingDayProbability={handleMonthlyTradingDayProbability}
        onMultiDimensionalPriceAnalysis={handleMultiDimensionalPriceAnalysis}
        onResetToHome={resetToHome}
        isUserOperating={isUserOperating}
        onIndustrySectorPage={handleIndustrySectorPage}
        onStockAnalysis={handleKNNPrediction}
        onStockExpertAnalysis={handleStockExpertAnalysis}
        onTodayPredictionResults={handleTodayPredictionResults}
        onMarketSentimentScore={handleMarketSentimentScore}
        onGuliFeitian={handleGuliFeitian}
        onQiangbao={handleQiangbao}
        onYisizhangting={handleYisizhangting}
        onSanyangkaitai={handleSanyangkaitai}
        onKNNBacktest={handleKNNBacktest}
        onNewsSentiment={handleNewsSentiment}
      />

      <div className={`main-content ${getLayoutClassName()}`}>
        <AnimatePresence mode='wait'>
          {showWelcome && (
            <motion.div
              key='welcome'
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <WelcomePage onStartAnalysis={handleStartAnalysis} />
            </motion.div>
          )}

          {showIndustrySector && (
            <motion.div
              key='industry-sector'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <IndustrySectorPage onSectorSelect={handleSectorCardClick} />
            </motion.div>
          )}

          {showMagicSortResults && (
            <motion.div
              key='magic-sort'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <MagicSortResults
                onClose={() => setShowMagicSortResults(false)}
              />
            </motion.div>
          )}

          {showKNNPrediction && (
            <motion.div
              key='knn-prediction'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
              className='knn-prediction-motion-container'
            >
              <KNNPredictionPage />
            </motion.div>
          )}

          {showKNNPredictionAccuracy && (
            <motion.div
              key='knn-accuracy'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <KNNPredictionAccuracyPage />
            </motion.div>
          )}

          {showDQNStrategy && (
            <motion.div
              key='dqn-strategy'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <DQNStrategyPage />
            </motion.div>
          )}

          {showLstmKnnHybrid && (
            <motion.div
              key='lstm-knn'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <LstmKnnHybridPage />
            </motion.div>
          )}

          {showStockExpertAnalysis && (
            <motion.div
              key='stock-expert-analysis'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <StockExpertAnalysisPage />
            </motion.div>
          )}

          {showComprehensiveAnalysis && (
            <motion.div
              key='comprehensive'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <ComprehensiveAnalysisPage />
            </motion.div>
          )}

          {showMagicNineTurnFilter && (
            <motion.div
              key='magic-nine-turn'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <MagicNineTurnFilterPage />
            </motion.div>
          )}

          {showAIAnalysisComparison && (
            <motion.div
              key='ai-comparison'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <AIAnalysisComparisonPage />
            </motion.div>
          )}

          {showTodayPredictionResults && (
            <motion.div
              key='today-prediction-results'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <TodayPredictionResultsPage />
            </motion.div>
          )}

          {showHotStocksAnalysis && (
            <motion.div
              key='hot-stocks-analysis'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <HotStocksAnalysisPage />
            </motion.div>
          )}

          {showIndustryRecommendation && (
            <motion.div
              key='industry-recommendation'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <IndustryStockRecommendationPage
                industryName={selectedIndustryName}
                industryId={selectedIndustrySector}
              />
            </motion.div>
          )}

          {showIndustryAnalysisReport && (
            <motion.div
              key='industry-analysis-report'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <IndustryAnalysisReportPage
                industryId={selectedIndustrySector}
                industryName={selectedIndustryName}
              />
            </motion.div>
          )}

          {showMarketSentimentScore && (
            <motion.div
              key='market-sentiment-score'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <MarketSentimentScore />
            </motion.div>
          )}

          {showGuliFeitian && (
            <motion.div
              key='guli-feitian'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <ShortTermTechnicalPage technique='巨力飞天' />
            </motion.div>
          )}

          {showQiangbao && (
            <motion.div
              key='qiangbao'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <ShortTermTechnicalPage technique='强暴技术' />
            </motion.div>
          )}

          {showYisizhangting && (
            <motion.div
              key='yisizhangting'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <ShortTermTechnicalPage technique='一四涨停' />
            </motion.div>
          )}

          {showSanyangkaitai && (
            <motion.div
              key='sanyangkaitai'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <ShortTermTechnicalPage technique='三阳开泰' />
            </motion.div>
          )}

          {showMultiDimensionalPriceAnalysis && (
            <motion.div
              key='multi-dimensional-price-analysis'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <MultiDimensionalPriceAnalysisPage />
            </motion.div>
          )}

          {showWeeklyTradingDayProbability && (
            <motion.div
              key='weekly-trading-day-probability'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <WeeklyTradingDayProbabilityPage />
            </motion.div>
          )}

          {showMonthlyTradingDayProbability && (
            <motion.div
              key='monthly-trading-day-probability'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <MonthlyTradingDayProbabilityPage />
            </motion.div>
          )}

          {showKNNBacktest && (
            <motion.div
              key='knn-backtest'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <KNNBacktestPage onBackToMain={resetToHome} />
            </motion.div>
          )}

          {showNewsSentiment && (
            <motion.div
              key='news-sentiment'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <NewsSentimentPage onBackToMain={resetToHome} />
            </motion.div>
          )}

          {showKNNNewPrediction && (
            <motion.div
              key='knn-new-prediction'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <KNNNewPredictionPage onBackToMain={resetToHome} />
            </motion.div>
          )}

          {showLSTMNewPrediction && (
            <motion.div
              key='lstm-new-prediction'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <LSTMNewPredictionPage onBackToMain={resetToHome} />
            </motion.div>
          )}

          {showSettings && (
            <motion.div
              key='settings'
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
            >
              <SettingsPage />
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* 股票数据对话框 */}
      <AnimatePresence>
        {showStockDataDialog && selectedStock && (
          <StockDataDialog
            isOpen={showStockDataDialog}
            stockCode={selectedStock.code}
            stockName={selectedStock.name}
            data={null}
            loading={false}
            onClose={() => {
              setShowStockDataDialog(false);
              setSelectedStock(null);
            }}
          />
        )}
      </AnimatePresence>
    </div>
  );
};

export default MainLayout;
