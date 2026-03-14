/**
 * MACD AI分析面板组件
 * ===================
 * 
 * 功能特性：
 * - AI分析结果展示
 * - 信号强度可视化
 * - 市场环境评估
 * - 个性化建议
 * - 实时更新
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import './MACDAIAnalysisPanel.css';

// 导入服务和类型
import aiMacdService, { 
  MACDSignal, 
  AIAnalysis,
  MACDData 
} from '../services/aiMacdService';

// 组件属性接口
export interface MACDAIAnalysisPanelProps {
  stockCode: string;
  stockName: string;
  aiAnalysis: AIAnalysis | null;
  signals: MACDSignal[];
  macdData: MACDData | null;
  loading?: boolean;
  error?: string | null;
  onRefresh?: () => void;
  onSignalSelect?: (signal: MACDSignal) => void;
  className?: string;
}

// 信号强度指示器组件
const SignalStrengthIndicator: React.FC<{
  strength: number;
  confidence: number;
  type: string;
}> = ({ strength, confidence, type }) => {
  const getStrengthColor = (strength: number) => {
    if (strength >= 0.8) return '#4CAF50';
    if (strength >= 0.6) return '#FF9800';
    if (strength >= 0.4) return '#FF5722';
    return '#9E9E9E';
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return '#2196F3';
    if (confidence >= 0.6) return '#FF9800';
    if (confidence >= 0.4) return '#FF5722';
    return '#9E9E9E';
  };

  return (
    <div className="signal-indicator">
      <div className="indicator-header">
        <span className="signal-type">{type}</span>
        <span className="signal-icon">
          {type === '金叉' ? '↗️' : type === '死叉' ? '↘️' : type === '背离' ? '🔄' : '📊'}
        </span>
      </div>
      
      <div className="indicator-bars">
        <div className="bar-container">
          <span className="bar-label">强度</span>
          <div className="progress-bar">
            <div 
              className="progress-fill"
              style={{ 
                width: `${strength * 100}%`,
                backgroundColor: getStrengthColor(strength)
              }}
            />
          </div>
          <span className="bar-value">{(strength * 100).toFixed(0)}%</span>
        </div>
        
        <div className="bar-container">
          <span className="bar-label">置信度</span>
          <div className="progress-bar">
            <div 
              className="progress-fill"
              style={{ 
                width: `${confidence * 100}%`,
                backgroundColor: getConfidenceColor(confidence)
              }}
            />
          </div>
          <span className="bar-value">{(confidence * 100).toFixed(0)}%</span>
        </div>
      </div>
    </div>
  );
};

// 市场环境卡片组件
const MarketEnvironmentCard: React.FC<{
  environment: string;
  confidence: number;
}> = ({ environment, confidence }) => {
  const getEnvironmentIcon = (env: string) => {
    if (env.includes('上升') || env.includes('上涨')) return '📈';
    if (env.includes('下降') || env.includes('下跌')) return '📉';
    if (env.includes('震荡') || env.includes('横盘')) return '📊';
    return '🌐';
  };

  const getEnvironmentColor = (env: string) => {
    if (env.includes('上升') || env.includes('上涨')) return '#4CAF50';
    if (env.includes('下降') || env.includes('下跌')) return '#F44336';
    if (env.includes('震荡') || env.includes('横盘')) return '#FF9800';
    return '#2196F3';
  };

  return (
    <motion.div 
      className="market-environment-card"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <div className="card-header">
        <span className="card-icon">{getEnvironmentIcon(environment)}</span>
        <h4>市场环境</h4>
        <div className="confidence-badge">
          {(confidence * 100).toFixed(0)}%
        </div>
      </div>
      
      <div className="card-content">
        <p 
          className="environment-text"
          style={{ color: getEnvironmentColor(environment) }}
        >
          {environment}
        </p>
      </div>
    </motion.div>
  );
};

// 风险评估卡片组件
const RiskAssessmentCard: React.FC<{
  riskAssessment: string;
  confidenceScore: number;
}> = ({ riskAssessment, confidenceScore }) => {
  const getRiskLevel = (risk: string) => {
    if (risk.includes('低') || risk.includes('Low')) return 'low';
    if (risk.includes('高') || risk.includes('High')) return 'high';
    return 'medium';
  };

  const getRiskColor = (level: string) => {
    switch (level) {
      case 'low': return '#4CAF50';
      case 'medium': return '#FF9800';
      case 'high': return '#F44336';
      default: return '#9E9E9E';
    }
  };

  const getRiskIcon = (level: string) => {
    switch (level) {
      case 'low': return '🟢';
      case 'medium': return '🟡';
      case 'high': return '🔴';
      default: return '⚪';
    }
  };

  const riskLevel = getRiskLevel(riskAssessment);

  return (
    <motion.div 
      className="risk-assessment-card"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.1 }}
    >
      <div className="card-header">
        <span className="card-icon">{getRiskIcon(riskLevel)}</span>
        <h4>风险评估</h4>
        <div 
          className="risk-badge"
          style={{ backgroundColor: getRiskColor(riskLevel) }}
        >
          {riskLevel.toUpperCase()}
        </div>
      </div>
      
      <div className="card-content">
        <p 
          className="risk-text"
          style={{ color: getRiskColor(riskLevel) }}
        >
          {riskAssessment}
        </p>
        
        <div className="confidence-indicator">
          <span className="confidence-label">分析置信度</span>
          <div className="confidence-bar">
            <div 
              className="confidence-fill"
              style={{ 
                width: `${confidenceScore * 100}%`,
                backgroundColor: getRiskColor(riskLevel)
              }}
            />
          </div>
          <span className="confidence-value">{(confidenceScore * 100).toFixed(0)}%</span>
        </div>
      </div>
    </motion.div>
  );
};

// AI建议卡片组件
const AIRecommendationCard: React.FC<{
  recommendation: string;
  confidence: number;
}> = ({ recommendation, confidence }) => {
  const getRecommendationLevel = (conf: number) => {
    if (conf >= 0.8) return 'high';
    if (conf >= 0.6) return 'medium';
    return 'low';
  };

  const getRecommendationColor = (level: string) => {
    switch (level) {
      case 'high': return '#4CAF50';
      case 'medium': return '#FF9800';
      case 'low': return '#F44336';
      default: return '#9E9E9E';
    }
  };

  const level = getRecommendationLevel(confidence);
  const color = getRecommendationColor(level);

  return (
    <motion.div 
      className="ai-recommendation-card"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.2 }}
    >
      <div className="card-header">
        <span className="card-icon">🤖</span>
        <h4>AI建议</h4>
        <div 
          className="recommendation-badge"
          style={{ backgroundColor: color }}
        >
          {level.toUpperCase()}
        </div>
      </div>
      
      <div className="card-content">
        <p className="recommendation-text">{recommendation}</p>
        
        <div className="recommendation-details">
          <div className="detail-item">
            <span className="detail-label">建议强度</span>
            <div className="strength-indicator">
              <div 
                className="strength-bar"
                style={{ 
                  width: `${confidence * 100}%`,
                  backgroundColor: color
                }}
              />
            </div>
            <span className="detail-value">{(confidence * 100).toFixed(0)}%</span>
          </div>
        </div>
      </div>
    </motion.div>
  );
};

// 主组件
const MACDAIAnalysisPanel: React.FC<MACDAIAnalysisPanelProps> = ({
  stockCode,
  stockName,
  aiAnalysis,
  signals,
  macdData,
  loading = false,
  error = null,
  onRefresh,
  onSignalSelect,
  className = ''
}) => {
  const [selectedSignalType, setSelectedSignalType] = useState<string | null>(null);

  // 按类型分组信号
  const groupedSignals = signals.reduce((acc, signal) => {
    const formatted = aiMacdService.formatSignalForDisplay(signal);
    const type = formatted.type;
    
    if (!acc[type]) {
      acc[type] = [];
    }
    acc[type].push(signal);
    return acc;
  }, {} as Record<string, MACDSignal[]>);

  // 获取最新信号
  const latestSignals = Object.entries(groupedSignals).map(([type, signalList]) => {
    const latest = (signalList as MACDSignal[]).sort((a: MACDSignal, b: MACDSignal) => 
      new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
    )[0];
    
    return {
      type,
      signal: latest,
      count: (signalList as MACDSignal[]).length
    };
  });

  // 计算MACD统计信息
  const macdStats = macdData ? aiMacdService.calculateMACDStatistics(macdData) : null;

  return (
    <div className={`macd-ai-analysis-panel ${className}`}>
      {/* 面板标题 */}
      <div className="panel-header">
        <div className="header-left">
          <h3 className="panel-title">
            AI分析面板 - {stockCode} {stockName}
          </h3>
        </div>
        
        <div className="header-right">
          {onRefresh && (
            <button 
              onClick={onRefresh}
              disabled={loading}
              className="refresh-button"
              title="刷新分析"
            >
              {loading ? '⏳' : '🔄'}
            </button>
          )}
        </div>
      </div>

      {/* 加载状态 */}
      {loading && (
        <div className="loading-state">
          <div className="loading-spinner" />
          <p>AI正在分析MACD指标...</p>
        </div>
      )}

      {/* 错误状态 */}
      {error && (
        <div className="error-state">
          <div className="error-icon">⚠️</div>
          <h4>分析失败</h4>
          <p>{error}</p>
          {onRefresh && (
            <button onClick={onRefresh} className="retry-button">
              重试
            </button>
          )}
        </div>
      )}

      {/* 分析内容 */}
      {!loading && !error && aiAnalysis && (
        <div className="analysis-content">
          {/* AI分析卡片 */}
          <div className="analysis-cards">
            <MarketEnvironmentCard 
              environment={aiAnalysis.market_context}
              confidence={aiAnalysis.overall_confidence}
            />
            
            <RiskAssessmentCard 
              riskAssessment={aiAnalysis.risk_assessment}
              confidenceScore={aiAnalysis.overall_confidence}
            />
            
            <AIRecommendationCard 
              recommendation={aiAnalysis.overall_recommendation}
              confidence={aiAnalysis.overall_confidence}
            />
          </div>


          {/* 信号分析 */}
          {latestSignals.length > 0 && (
            <motion.div 
              className="signals-section"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.3 }}
            >
              <h4 className="section-title">
                <span className="section-icon">📊</span>
                信号分析
              </h4>
              
              <div className="signals-grid">
                {latestSignals.map(({ type, signal, count }) => (
                  <motion.div
                    key={type}
                    className="signal-card"
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ duration: 0.3 }}
                    whileHover={{ scale: 1.02 }}
                    onClick={() => {
                      setSelectedSignalType(selectedSignalType === type ? null : type);
                      if (onSignalSelect) {
                        onSignalSelect(signal);
                      }
                    }}
                  >
                    <SignalStrengthIndicator
                      strength={signal.strength}
                      confidence={signal.confidence}
                      type={type}
                    />
                    
                    <div className="signal-meta">
                      <span className="signal-count">{count} 个信号</span>
                      <span className="signal-time">
                        {new Date(signal.timestamp).toLocaleDateString('zh-CN')}
                      </span>
                    </div>
                    
                    <div className="signal-advice">
                      <p>{signal.ai_advice}</p>
                    </div>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          )}

          {/* MACD统计信息 */}
          {macdStats && (
            <motion.div 
              className="macd-stats-section"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.4 }}
            >
              <h4 className="section-title">
                <span className="section-icon">📈</span>
                MACD统计
              </h4>
              
              <div className="stats-grid">
                <div className="stat-item">
                  <span className="stat-label">当前DIF</span>
                  <span className="stat-value">{macdStats.difStats.current.toFixed(3)}</span>
                </div>
                
                <div className="stat-item">
                  <span className="stat-label">当前DEA</span>
                  <span className="stat-value">{macdStats.deaStats.current.toFixed(3)}</span>
                </div>
                
                <div className="stat-item">
                  <span className="stat-label">零轴穿越</span>
                  <span className="stat-value">{macdStats.zeroLineCrossings} 次</span>
                </div>
                
                <div className="stat-item">
                  <span className="stat-label">趋势方向</span>
                  <span className={`stat-value trend-${macdStats.trendDirection}`}>
                    {macdStats.trendDirection === 'up' ? '↗️ 上升' : 
                     macdStats.trendDirection === 'down' ? '↘️ 下降' : 
                     '↔️ 横盘'}
                  </span>
                </div>
              </div>
            </motion.div>
          )}
        </div>
      )}

      {/* 无数据状态 */}
      {!loading && !error && !aiAnalysis && (
        <div className="no-data-state">
          <div className="no-data-icon">📊</div>
          <h4>暂无分析数据</h4>
          <p>请先进行MACD分析</p>
        </div>
      )}
    </div>
  );
};

export default MACDAIAnalysisPanel;
