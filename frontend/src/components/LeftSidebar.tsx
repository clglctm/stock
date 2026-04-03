import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './LeftSidebar.css';

interface LeftSidebarProps {
  onReadData?: (stockCode?: string, stockName?: string) => void;
  onMagicSort?: () => void;
  onTechnicalAnalysis?: () => void; // 新增：技术指标分析
  onTechnicalFunctionSelect?: (
    functionId: string,
    showDataPreparation?: boolean
  ) => void; // 新增：技术分析功能选择
  onTechnicalAnalysisStockClick?: (code: string, name: string) => void; // 新增：技术分析股票选择
  onTrendAnalysis?: () => void; // 新增：趋势分析
  onMarketTrend?: (indexType: string) => void; // 新增：大盘趋势
  onHotStocks?: () => void; // 新增：热门股票
  onKNNPrediction?: () => void; // 新增：KNN预测
  onKNNPredictionAccuracy?: () => void; // 新增：KNN预测准确率
  onDQNStrategy?: () => void; // 新增：DQN交易策略
  onLstmKnnHybrid?: () => void; // 新增：LSTM-KNN混合模型
  onComprehensiveAnalysis?: () => void; // 新增：交叉比对（原综合分析）
  onMagicNineTurnFilter?: () => void; // 新增：神奇九转筛选
  onAIAnalysisComparison?: () => void; // 新增：AI 分析比对结果
  onSettings?: () => void;
  onWeeklyTradingDayProbability?: () => void; // 新增：每周交易日涨跌概率
  onMonthlyTradingDayProbability?: () => void; // 新增：每月涨跌概率
  onMultiDimensionalPriceAnalysis?: () => void; // 新增：多维价格分析
  onResetToHome?: () => void;
  isUserOperating?: boolean; // 新增：用户操作状态
  onIndustrySectorPage?: () => void; // 新增：行业板块推荐页面
  onStockAnalysis?: () => void; // 新增：个股分析
  onMarketSentimentScore?: () => void; // 新增：市场情绪评分
  onStockExpertAnalysis?: () => void; // 新增：个股分析专家
  onTodayPredictionResults?: () => void; // 新增：当天预测结果
  onKNNBacktest?: () => void; // 新增：KNN回测
  onNewsSentiment?: () => void; // 新增：新闻情感分析
  onKNNNewPrediction?: () => void; // KNN 新系统预测
  onLSTMNewPrediction?: () => void; // LSTM 新系统预测
  onGuliFeitian?: () => void; // 新增：巨力飞天
  onQiangbao?: () => void; // 新增：强暴技术
  onYisizhangting?: () => void; // 新增：一四涨停
  onSanyangkaitai?: () => void; // 新增：三阳开泰
}

const LeftSidebar: React.FC<LeftSidebarProps> = ({
  onReadData,
  onMagicSort,
  onTechnicalAnalysis,
  onTechnicalFunctionSelect,
  onTechnicalAnalysisStockClick,
  onTrendAnalysis,
  onMarketTrend,
  onHotStocks,
  onKNNPrediction,
  onKNNPredictionAccuracy,
  onDQNStrategy,
  onLstmKnnHybrid,
  onComprehensiveAnalysis,
  onMagicNineTurnFilter,
  onAIAnalysisComparison,
  onSettings,
  onWeeklyTradingDayProbability,
  onMonthlyTradingDayProbability,
  onMultiDimensionalPriceAnalysis,
  onResetToHome,
  isUserOperating = false,
  onIndustrySectorPage,
  onStockAnalysis,
  onStockExpertAnalysis,
  onTodayPredictionResults,
  onKNNBacktest,
  onNewsSentiment,
  onKNNNewPrediction,
  onLSTMNewPrediction,
  onMarketSentimentScore,
  onGuliFeitian,
  onQiangbao,
  onYisizhangting,
  onSanyangkaitai,
}) => {
  const [expandedMenus, setExpandedMenus] = useState<Set<string>>(new Set());

  // 价值投资子菜单配置
  const longTermInvestmentSubMenus = [
    {
      id: 'magic_sort',
      name: '神奇排序',
      icon: '✨',
      description: '基于财务指标的神奇排序分析',
    },
    {
      id: 'ai_stock_selection',
      name: 'AI 智能选股',
      icon: '🤖',
      description: 'AI智能选股分析',
    },
    {
      id: 'market_barometer',
      name: '市场情绪评分',
      icon: '🌤️',
      description: '市场整体趋势和情绪分析',
    },
    {
      id: 'stock_analysis',
      name: '个股分析',
      icon: '📊',
      description: '个股深度分析',
    },
  ];

  // 切换菜单展开状态
  const toggleMenu = (menuId: string) => {
    setExpandedMenus(prev => {
      const newSet = new Set(prev);
      if (newSet.has(menuId)) {
        newSet.delete(menuId);
      } else {
        newSet.add(menuId);
      }
      return newSet;
    });
  };

  // 处理技术分析功能选择
  const handleTechnicalFunctionSelect = (functionId: string) => {
    onTechnicalFunctionSelect?.(functionId);
  };

  // 处理价值投资功能选择
  const handleLongTermInvestmentSelect = (functionId: string) => {
    if (functionId === 'magic_sort') {
      // 神奇排序功能
      onMagicSort?.();
    } else if (functionId === 'ai_stock_selection') {
      // AI智能选股功能
      onHotStocks?.();
    } else if (functionId === 'market_barometer') {
      // 市场情绪评分
      onMarketSentimentScore?.();
    } else if (functionId === 'stock_analysis') {
      // 个股分析功能
      onStockExpertAnalysis?.();
    } else {
      // 其他价值投资功能
      onTechnicalFunctionSelect?.(functionId);
    }
  };

  // 处理技术分析点击
  const handleTechnicalAnalysisClick = () => {
    onTechnicalAnalysis?.();
  };

  // 处理趋势分析点击
  const handleTrendAnalysisClick = () => {
    onTrendAnalysis?.();
  };

  const handleLogoClick = () => {
    // 检查用户是否正在操作，如果是则不执行重置
    console.log('Logo点击，当前 isUserOperating 状态:', isUserOperating);
    if (isUserOperating) {
      console.log('用户正在操作中，跳过重置功能');
      return;
    }
    onResetToHome?.();
  };

  return (
    <div className='sidebar'>
      <div className='logo' onClick={handleLogoClick}>
        <div className='logo-icon'>📊</div>
        <div className='logo-text'>
          <h1>股票分析大师</h1>
          <p>AI-Powered Analysis</p>
        </div>
      </div>
      {/* 行业板块推荐 - 普通按钮 */}
      <button
        className='action-button'
        onClick={e => {
          e.stopPropagation();
          onIndustrySectorPage?.();
        }}
      >
        <div className='icon'>🏢</div>
        <span>行业板块推荐</span>
      </button>

      {/* 个股分析 - 普通按钮 */}
      <button
        className='action-button'
        onClick={e => {
          e.stopPropagation();
          onStockExpertAnalysis?.();
        }}
      >
        <div className='icon'>📊</div>
        <span>个股分析</span>
      </button>

      {/* 价值投资 - 可展开菜单 */}
      <div className='expandable-menu'>
        <button
          className='action-button expandable-button'
          onClick={e => {
            e.stopPropagation();
            toggleMenu('long_term_investment');
          }}
        >
          <div className='icon'>📈</div>
          <span>价值投资</span>
          <motion.div
            className='expand-icon'
            animate={{
              rotate: expandedMenus.has('long_term_investment') ? 90 : 0,
            }}
            transition={{ duration: 0.2 }}
          >
            ▶
          </motion.div>
        </button>

        <AnimatePresence>
          {expandedMenus.has('long_term_investment') && (
            <motion.div
              className='submenu'
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              {longTermInvestmentSubMenus.map(subMenu => (
                <button
                  key={subMenu.id}
                  className='submenu-button'
                  onClick={e => {
                    e.stopPropagation();
                    handleLongTermInvestmentSelect(subMenu.id);
                  }}
                  title={subMenu.description}
                >
                  <div className='submenu-icon'>{subMenu.icon}</div>
                  <span className='submenu-name'>{subMenu.name}</span>
                </button>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* 短线技术 - 独立抽屉 */}
      <div className='expandable-menu'>
        <button
          className='action-button expandable-button'
          onClick={e => {
            e.stopPropagation();
            toggleMenu('short_term_technical');
          }}
        >
          <div className='icon'>⚡</div>
          <span>短线技术</span>
          <motion.div
            className='expand-icon'
            animate={{
              rotate: expandedMenus.has('short_term_technical') ? 90 : 0,
            }}
            transition={{ duration: 0.2 }}
          >
            ▶
          </motion.div>
        </button>

        <AnimatePresence>
          {expandedMenus.has('short_term_technical') && (
            <motion.div
              className='submenu'
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              {/* 巨力飞天 */}
              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onGuliFeitian?.();
                }}
                title='巨力飞天选股'
              >
                <div className='submenu-icon'>🚀</div>
                <span className='submenu-name'>巨力飞天</span>
              </button>

              {/* 强暴技术 */}
              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onQiangbao?.();
                }}
                title='强暴技术选股'
              >
                <div className='submenu-icon'>⚡</div>
                <span className='submenu-name'>强暴技术</span>
              </button>

              {/* 一四涨停 */}
              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onYisizhangting?.();
                }}
                title='一四涨停选股'
              >
                <div className='submenu-icon'>📈</div>
                <span className='submenu-name'>一四涨停</span>
              </button>

              {/* 三阳开泰 */}
              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onSanyangkaitai?.();
                }}
                title='三阳开泰选股'
              >
                <div className='submenu-icon'>☀️</div>
                <span className='submenu-name'>三阳开泰</span>
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* 趋势分析 - 可展开菜单 */}
      <div className='expandable-menu'>
        <button
          className='action-button expandable-button'
          onClick={e => {
            e.stopPropagation();
            toggleMenu('trend_analysis');
          }}
        >
          <div className='icon'>📈</div>
          <span>算法预测</span>
          <motion.div
            className='expand-icon'
            animate={{ rotate: expandedMenus.has('trend_analysis') ? 90 : 0 }}
            transition={{ duration: 0.2 }}
          >
            ▶
          </motion.div>
        </button>

        <AnimatePresence>
          {expandedMenus.has('trend_analysis') && (
            <motion.div
              className='submenu'
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onKNNPrediction?.();
                }}
                title='KNN价格预测'
              >
                <div className='submenu-icon'>🎯</div>
                <span className='submenu-name'>KNN 预测</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onLstmKnnHybrid?.();
                }}
                title='LSTM-KNN混合模型'
              >
                <div className='submenu-icon'>🧠</div>
                <span className='submenu-name'>LSTM-KNN 混合模型</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onComprehensiveAnalysis?.();
                }}
                title='交叉比对'
              >
                <div className='submenu-icon'>📈</div>
                <span className='submenu-name'>交叉比对</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onAIAnalysisComparison?.();
                }}
                title='AI 分析比对结果'
              >
                <div className='submenu-icon'>📊</div>
                <span className='submenu-name'>AI 分析比对结果</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onMagicNineTurnFilter?.();
                }}
                title='神奇九转'
              >
                <div className='submenu-icon'>🔍</div>
                <span className='submenu-name'>神奇九转</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onTodayPredictionResults?.();
                }}
                title='当天预测结果'
              >
                <div className='submenu-icon'>📋</div>
                <span className='submenu-name'>当天预测结果</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onKNNBacktest?.();
                }}
                title='KNN回测分析'
              >
                <div className='submenu-icon'>📊</div>
                <span className='submenu-name'>KNN 回测</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onKNNNewPrediction?.();
                }}
                title='KNN 新系统预测 (v3.0)'
              >
                <div className='submenu-icon'>🚀</div>
                <span className='submenu-name'>KNN 新系统预测</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onLSTMNewPrediction?.();
                }}
                title='LSTM 新系统预测 (v2.0)'
              >
                <div className='submenu-icon'>🧠</div>
                <span className='submenu-name'>LSTM 新系统预测</span>
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* 新闻情感分析 - 普通按钮 */}
      <button
        className='action-button'
        onClick={e => {
          e.stopPropagation();
          onNewsSentiment?.();
        }}
      >
        <div className='icon'>📰</div>
        <span>新闻情感分析</span>
      </button>

      {/* 数据分析 - 可展开菜单 */}
      <div className='expandable-menu'>
        <button
          className='action-button expandable-button'
          onClick={e => {
            e.stopPropagation();
            toggleMenu('data_maintenance');
          }}
        >
          <div className='icon'>📦</div>
          <span>数据分析</span>
          <motion.div
            className='expand-icon'
            animate={{ rotate: expandedMenus.has('data_maintenance') ? 90 : 0 }}
            transition={{ duration: 0.2 }}
          >
            ▶
          </motion.div>
        </button>

        <AnimatePresence>
          {expandedMenus.has('data_maintenance') && (
            <motion.div
              className='submenu'
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onWeeklyTradingDayProbability?.();
                }}
                title='每周交易日涨跌概率'
              >
                <div className='submenu-icon'>📊</div>
                <span className='submenu-name'>每周交易日涨跌概率</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onMonthlyTradingDayProbability?.();
                }}
                title='每月涨跌概率'
              >
                <div className='submenu-icon'>📊</div>
                <span className='submenu-name'>每月涨跌概率</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onMultiDimensionalPriceAnalysis?.();
                }}
                title='多维价格分析'
              >
                <div className='submenu-icon'>📈</div>
                <span className='submenu-name'>多维价格分析</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onKNNPredictionAccuracy?.();
                }}
                title='KNN预测准确率'
              >
                <div className='submenu-icon'>📈</div>
                <span className='submenu-name'>KNN预测准确率</span>
              </button>

              <button
                className='submenu-button'
                onClick={e => {
                  e.stopPropagation();
                  onDQNStrategy?.();
                }}
                title='DQN 交易策略'
              >
                <div className='submenu-icon'>🤖</div>
                <span className='submenu-name'>DQN 交易策略</span>
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <button
        className='action-button'
        onClick={e => {
          e.stopPropagation();
          onSettings?.();
        }}
      >
        <div className='icon'>⚙️</div>
        系统设置
      </button>

      {/* LOGO图片 - 放在最底部 */}
      <div className='logo-image-container' onClick={e => e.stopPropagation()}>
        <img
          src='/logo.png'
          alt='AI-Powered Stock Analysis'
          className='logo-image'
        />
      </div>
    </div>
  );
};

export default LeftSidebar;
