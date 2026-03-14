import React from 'react';
import { motion } from 'framer-motion';
import { useTheme } from '../../contexts/ThemeContext';

interface SummaryData {
  investment_recommendation: 'buy' | 'hold' | 'sell';
  target_price_range: string;
  confidence_level: 'high' | 'medium' | 'low';
  key_reasons: string[];
  main_risks: string[];
}

interface InvestmentStrategy {
  buy_price_range: {
    min?: number;
    max?: number;
  };
  sell_price_target?: number;
  stop_loss_price?: number;
  position_sizing?: string;
  investment_horizon?: string;
}

interface SummarySectionProps {
  summary: SummaryData;
  investmentStrategy: InvestmentStrategy;
}

const SummarySection: React.FC<SummarySectionProps> = ({
  summary,
  investmentStrategy}) => {
  const { currentTheme } = useTheme();

  // 获取投资建议的样式配置
  const getRecommendationConfig = (recommendation: string) => {
    switch (recommendation) {
      case 'buy':
        return {
          icon: '📈',
          label: '买入',
          color: '#10b981',
          bgColor: 'rgba(16, 185, 129, 0.1)',
          borderColor: 'rgba(16, 185, 129, 0.3)'
        };
      case 'sell':
        return {
          icon: '📉',
          label: '卖出',
          color: '#ef4444',
          bgColor: 'rgba(239, 68, 68, 0.1)',
          borderColor: 'rgba(239, 68, 68, 0.3)'
        };
      case 'hold':
      default:
        return {
          icon: '📊',
          label: '持有',
          color: '#f59e0b',
          bgColor: 'rgba(245, 158, 11, 0.1)',
          borderColor: 'rgba(245, 158, 11, 0.3)'
        };
    }
  };

  // 获取置信度的样式配置
  const getConfidenceConfig = (level: string) => {
    switch (level) {
      case 'high':
        return {
          label: '高置信度',
          color: '#10b981',
          percentage: 85,
        };
      case 'low':
        return {
          label: '低置信度',
          color: '#ef4444',
          percentage: 35,
        };
      case 'medium':
      default:
        return {
          label: '中等置信度',
          color: '#f59e0b',
          percentage: 65,
        };
    }
  };

  const recConfig = getRecommendationConfig(summary.investment_recommendation);
  const confConfig = getConfidenceConfig(summary.confidence_level);

  return (
    <div className="summary-section">
      <h3 className="section-title">🎯 投资摘要</h3>
      
      <div className="summary-cards-grid">
        {/* 投资建议卡片 */}
        <motion.div
          className="summary-card recommendation-card"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.1 }}
          style={{
            '--card-color': recConfig.color,
            '--card-bg': recConfig.bgColor,
            '--card-border': recConfig.borderColor,
          } as any}
        >
          <div className="card-header">
            <span className="card-icon">{recConfig.icon}</span>
            <span className="card-title">投资建议</span>
          </div>
          <div className="card-content">
            <div className="recommendation-main">
              <span className="recommendation-label">{recConfig.label}</span>
              <div className="confidence-indicator">
                <span className="confidence-label">{confConfig.label}</span>
                <div className="confidence-bar">
                  <div 
                    className="confidence-fill"
                    style={{
                      width: `${confConfig.percentage}%`,
                      backgroundColor: confConfig.color,
                    }}
                  />
                </div>
              </div>
            </div>
          </div>
        </motion.div>

        {/* 目标价格卡片 */}
        <motion.div
          className="summary-card price-card"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.2 }}
        >
          <div className="card-header">
            <span className="card-icon">💰</span>
            <span className="card-title">目标价格</span>
          </div>
          <div className="card-content">
            <div className="price-info">
              <div className="target-price">
                <span className="price-range">{summary.target_price_range}</span>
              </div>
              {investmentStrategy.buy_price_range && (
                <div className="buy-range">
                  <span className="label">建议买入区间:</span>
                  <span className="value">
                    {investmentStrategy.buy_price_range.min} - {investmentStrategy.buy_price_range.max}元
                  </span>
                </div>
              )}
              {investmentStrategy.sell_price_target && (
                <div className="sell-target">
                  <span className="label">止盈目标:</span>
                  <span className="value">{investmentStrategy.sell_price_target}元</span>
                </div>
              )}
              {investmentStrategy.stop_loss_price && (
                <div className="stop-loss">
                  <span className="label">止损价格:</span>
                  <span className="value">{investmentStrategy.stop_loss_price}元</span>
                </div>
              )}
            </div>
          </div>
        </motion.div>

        {/* 投资理由卡片 */}
        <motion.div
          className="summary-card reasons-card"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.3 }}
        >
          <div className="card-header">
            <span className="card-icon">✅</span>
            <span className="card-title">关键理由</span>
          </div>
          <div className="card-content">
            <ul className="reasons-list">
              {summary.key_reasons.map((reason, index) => (
                <motion.li
                  key={index}
                  className="reason-item"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.4 + index * 0.1 }}
                >
                  <span className="reason-bullet">•</span>
                  <span className="reason-text">{reason}</span>
                </motion.li>
              ))}
            </ul>
          </div>
        </motion.div>

        {/* 风险提示卡片 */}
        <motion.div
          className="summary-card risks-card"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.4 }}
        >
          <div className="card-header">
            <span className="card-icon">⚠️</span>
            <span className="card-title">主要风险</span>
          </div>
          <div className="card-content">
            <ul className="risks-list">
              {summary.main_risks.map((risk, index) => (
                <motion.li
                  key={index}
                  className="risk-item"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.5 + index * 0.1 }}
                >
                  <span className="risk-bullet">⚠</span>
                  <span className="risk-text">{risk}</span>
                </motion.li>
              ))}
            </ul>
          </div>
        </motion.div>

        {/* 投资策略卡片 */}
        <motion.div
          className="summary-card strategy-card"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.5 }}
        >
          <div className="card-header">
            <span className="card-icon">🎯</span>
            <span className="card-title">投资策略</span>
          </div>
          <div className="card-content">
            <div className="strategy-info">
              {investmentStrategy.position_sizing && (
                <div className="strategy-item">
                  <span className="strategy-label">建议持仓:</span>
                  <span className="strategy-value">{investmentStrategy.position_sizing}</span>
                </div>
              )}
              {investmentStrategy.investment_horizon && (
                <div className="strategy-item">
                  <span className="strategy-label">投资期限:</span>
                  <span className="strategy-value">{investmentStrategy.investment_horizon}</span>
                </div>
              )}
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default SummarySection;
