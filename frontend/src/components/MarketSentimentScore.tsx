/**
 * 市场情绪评分组件
 * ================
 * 展示市场情绪量化评分结果
 */

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { marketSentimentService, MarketSentimentResponse } from '../services/marketSentimentService';
import './MarketSentimentScore.css';

interface MarketSentimentScoreProps {
  className?: string;
}

const MarketSentimentScore: React.FC<MarketSentimentScoreProps> = ({ className = '' }) => {
  const [loading, setLoading] = useState<boolean>(true);
  const [data, setData] = useState<MarketSentimentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // 获取数据
  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      const result = await marketSentimentService.getSentimentScore();
      setData(result);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '获取市场情绪评分失败';
      setError(errorMessage);
      console.error('获取市场情绪评分失败:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  // 获取情绪周期颜色
  const getCycleColor = (cycle: string): string => {
    switch (cycle) {
      case '冰点':
        return '#4A90E2'; // 蓝色
      case '复苏':
        return '#52C41A'; // 绿色
      case '高潮':
        return '#FF4D4F'; // 红色
      case '退潮':
        return '#FA8C16'; // 橙色
      default:
        return '#8C8C8C'; // 灰色
    }
  };

  // 格式化数字
  const formatNumber = (num: number | null | undefined, decimals: number = 2): string => {
    if (num === null || num === undefined) return '-';
    return num.toFixed(decimals);
  };

  // 格式化百分比
  const formatPercent = (num: number | null | undefined, decimals: number = 2): string => {
    if (num === null || num === undefined) return '-';
    return `${num >= 0 ? '+' : ''}${num.toFixed(decimals)}%`;
  };

  if (loading) {
    return (
      <div className={`market-sentiment-score ${className}`}>
        <div className="loading-overlay">
          <div className="loading-content">
            <div className="loading-spinner" />
            <span className="loading-text">正在计算市场情绪评分...</span>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={`market-sentiment-score ${className}`}>
        <div className="error-message">
          <div className="error-content">
            <span className="error-icon">⚠️</span>
            <span className="error-text">{error}</span>
            <button className="retry-button" onClick={fetchData}>
              重试
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className={`market-sentiment-score ${className}`}>
        <div className="empty-state">
          <div className="empty-content">
            <div className="empty-icon">📊</div>
            <h3 className="empty-title">暂无数据</h3>
            <p className="empty-description">未能获取到市场情绪评分数据</p>
          </div>
        </div>
      </div>
    );
  }

  const { trade_date, overall_sentiment, sentiment_scores, indicators, divergence } = data;
  
  // 处理可能缺失的 overall_sentiment（兼容旧数据）
  const safeOverallSentiment = overall_sentiment || {
    score: 0,
    percentile: 50,
    cycle: '复苏' as const,
    description: '数据计算中...'
  };

  return (
    <div className={`market-sentiment-score ${className}`}>
      {/* 标题区域 */}
      <div className="sentiment-header">
        <div className="header-left">
          <h2 className="sentiment-title">🌤️ 市场情绪评分</h2>
          <span className="trade-date">交易日期：{trade_date}</span>
        </div>
        <button className="refresh-button" onClick={fetchData} disabled={loading}>
          {loading ? '刷新中...' : '🔄 刷新'}
        </button>
      </div>

      {/* 综合市场情绪评分 - 紧凑横向布局 */}
      <motion.div
        className="overall-sentiment-card"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.3 }}
      >
        <div className="overall-header">
          <h3 className="overall-title">当日市场情绪评分</h3>
          <span
            className="overall-cycle-badge"
            style={{ backgroundColor: getCycleColor(safeOverallSentiment.cycle) }}
          >
            {safeOverallSentiment.cycle}
          </span>
        </div>
        <div className="overall-content">
          <div className="overall-score-container">
            <span className="overall-score-value">{formatNumber(safeOverallSentiment.score)}</span>
            <span className="overall-score-label">分</span>
          </div>
          <div className="overall-details">
            <div className="overall-detail-item">
              <span className="detail-label">历史分位数</span>
              <span className="detail-value">{formatNumber(safeOverallSentiment.percentile)}%</span>
            </div>
          </div>
          <div className="overall-description">
            {safeOverallSentiment.description}
          </div>
        </div>
      </motion.div>

      {/* 背离预警 - 优先显示 */}
      {divergence && divergence.has_divergence && (
        <motion.div
          className={`divergence-warning divergence-${divergence.risk_level}`}
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <div className="warning-icon">
            {divergence.risk_level === 'high' ? '🚨' : '⚠️'}
          </div>
          <div className="warning-content">
            <div className="warning-title">
              {divergence.risk_level === 'high' ? '高风险背离预警' : 
               divergence.risk_level === 'medium' ? '中等风险背离预警' : 
               '轻微背离提示'}
            </div>
            <div className="warning-message">{divergence.warning_message}</div>
            <div className="warning-details">
              指数涨跌幅：{formatPercent(divergence.index_change_percent)}
            </div>
          </div>
        </motion.div>
      )}

      {/* 三种权重组合得分 - 对比展示 */}
      <div className="sentiment-scores-section">
        <h3 className="section-title">三种权重组合得分对比</h3>
        <div className="score-cards">
          {Object.entries(sentiment_scores).map(([key, scoreData], index) => {
            return (
              <motion.div
                key={key}
                className="score-card"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <div className="card-header">
                  <span className="scheme-name">{scoreData.name || ['均衡型', '涨停主导型', '持续性主导型'][index]}</span>
                  <span
                    className="cycle-badge"
                    style={{ backgroundColor: getCycleColor(scoreData.cycle) }}
                  >
                    {scoreData.cycle}
                  </span>
                </div>
                <div className="score-value">{formatNumber(scoreData.score)}</div>
                <div className="score-details">
                  <div className="detail-item">
                    <span className="detail-label">历史分位数</span>
                    <span className="detail-value">{formatNumber(scoreData.percentile)}%</span>
                  </div>
                </div>
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* 核心指标卡片区域 */}
      <div className="indicators-section">
        <h3 className="section-title">核心指标</h3>
        <div className="indicator-cards">
          <div className="indicator-card">
            <div className="indicator-label">涨停数</div>
            <div className="indicator-value">{indicators.limit_up_count}</div>
          </div>
          <div className="indicator-card">
            <div className="indicator-label">跌停数</div>
            <div className="indicator-value">{indicators.limit_down_count}</div>
          </div>
          <div className="indicator-card">
            <div className="indicator-label">涨停跌停比</div>
            <div className="indicator-value">{formatNumber(indicators.limit_up_down_ratio, 4)}</div>
          </div>
          <div className="indicator-card">
            <div className="indicator-label">连板股平均涨幅</div>
            <div className="indicator-value">{formatPercent(indicators.continuous_limit_up_avg_change)}</div>
          </div>
          <div className="indicator-card">
            <div className="indicator-label">炸板率</div>
            <div className="indicator-value">{formatPercent(indicators.explode_rate * 100)}</div>
          </div>
          <div className="indicator-card">
            <div className="indicator-label">高标股开盘溢价</div>
            <div className="indicator-value">{formatPercent(indicators.top_stocks_open_premium)}</div>
          </div>
          <div className="indicator-card">
            <div className="indicator-label">昨日涨停开盘溢价</div>
            <div className="indicator-value">{formatPercent(indicators.yesterday_limit_up_open_premium)}</div>
          </div>
          <div className="indicator-card">
            <div className="indicator-label">昨日涨停收盘溢价</div>
            <div className="indicator-value">{formatPercent(indicators.yesterday_limit_up_close_premium)}</div>
          </div>
        </div>
      </div>

    </div>
  );
};

export default MarketSentimentScore;

