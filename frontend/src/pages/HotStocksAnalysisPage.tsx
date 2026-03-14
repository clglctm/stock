/**
 * AI智能选股页面组件
 * ==================
 * 
 * 功能特性：
 * - 展示AI智能选股推荐内容
 * - 自动刷新最新推荐
 * - 简洁的界面设计
 * - 独立的展示组件，不与技术分析模块冲突
 * 
 * 作者: 股票分析大师团队
 * 版本: v2.0
 * 创建时间: 2025-01-15
 */

import React, { useCallback } from 'react';
import { motion } from 'framer-motion';
import AIStockSelectionDisplay from '../components/AIStockSelectionDisplay';
import '../styles/HotStocksAnalysisPage.css';

interface HotStocksAnalysisPageProps {
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const HotStocksAnalysisPage: React.FC<HotStocksAnalysisPageProps> = ({
  onBackToMain,
  onSettingsClick
}) => {

  // 处理内容更新
  const handleContentUpdate = useCallback((content: string) => {
    console.log('AI智能选股推荐内容已更新');
  }, []);

  // 手动刷新内容
  // 该组件不支持 ref 刷新，去除手动刷新逻辑

  return (
    <div className="hot-stocks-analysis-page">
      {/* 页面头部 - 简化版 */}
      <div className="page-header">
        <div className="header-content">
          <div className="header-left">
            <h1 className="page-title">
              🤖 AI 智能选股
            </h1>
            <p className="page-subtitle">
              基于技术指标的AI智能选股推荐系统
            </p>
          </div>
        </div>
      </div>

      {/* 主要内容区域 */}
      <div className="page-content">
        <motion.div
          className="content-container"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          {/* AI智能选股推荐展示组件 */}
          <AIStockSelectionDisplay
            onContentUpdate={handleContentUpdate}
            autoRefresh={true}
            refreshInterval={30000} // 30秒自动刷新
            showRefreshButton={true}
            compactMode={false}
          />
        </motion.div>
      </div>

    </div>
  );
};

export default HotStocksAnalysisPage;