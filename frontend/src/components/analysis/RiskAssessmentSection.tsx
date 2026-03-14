import React from 'react';
import { motion } from 'framer-motion';
import { useTheme } from '../../contexts/ThemeContext';
import RiskRadarChart from '../charts/RiskRadarChart';

interface RiskAssessment {
  overall_risk: 'low' | 'medium' | 'high';
  risk_score: number;
  risk_factors: Array<{
    factor: string;
    level: 'low' | 'medium' | 'high';
    score: number;
    description: string;
  }>;
}

interface RiskAssessmentSectionProps {
  assessment: RiskAssessment;
}

const RiskAssessmentSection: React.FC<RiskAssessmentSectionProps> = ({
  assessment,
}) => {
  const { currentTheme } = useTheme();

  // 获取风险等级配置
  const getRiskConfig = (level: string) => {
    switch (level) {
      case 'low':
        return {
          icon: '🟢',
          label: '低风险',
          color: '#10b981',
          bgColor: 'rgba(16, 185, 129, 0.1)',
          borderColor: 'rgba(16, 185, 129, 0.3)',
          description: '风险较低，适合稳健型投资者',
        };
      case 'high':
        return {
          icon: '🔴',
          label: '高风险',
          color: '#ef4444',
          bgColor: 'rgba(239, 68, 68, 0.1)',
          borderColor: 'rgba(239, 68, 68, 0.3)',
          description: '风险较高，需要谨慎投资',
        };
      case 'medium':
      default:
        return {
          icon: '🟡',
          label: '中等风险',
          color: '#f59e0b',
          bgColor: 'rgba(245, 158, 11, 0.1)',
          borderColor: 'rgba(245, 158, 11, 0.3)',
          description: '风险适中，需要关注市场变化',
        };
    }
  };

  // 获取风险评分等级
  const getScoreLevel = (score: number) => {
    if (score <= 1.5) return 'low';
    if (score <= 2.5) return 'medium';
    return 'high';
  };

  const riskConfig = getRiskConfig(assessment.overall_risk);
  const scoreLevel = getScoreLevel(assessment.risk_score);

  // 计算风险分布
  const riskDistribution = assessment.risk_factors.reduce(
    (acc, factor) => {
      acc[factor.level] = (acc[factor.level] || 0) + 1;
      return acc;
    },
    {} as Record<string, number>
  );

  // 获取最高风险因素
  const highestRiskFactors = assessment.risk_factors
    .filter(factor => factor.level === 'high')
    .sort((a, b) => b.score - a.score);

  // 获取最低风险因素
  const lowestRiskFactors = assessment.risk_factors
    .filter(factor => factor.level === 'low')
    .sort((a, b) => a.score - b.score);

  return (
    <div className="risk-assessment-section">
      <h3 className="section-title">⚠️ 风险评估</h3>
      
      <div className="assessment-grid">
        {/* 整体风险评估卡片 */}
        <motion.div
          className="overall-risk-card"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.1 }}
          style={{
            '--card-color': riskConfig.color,
            '--card-bg': riskConfig.bgColor,
            '--card-border': riskConfig.borderColor,
          } as any}
        >
          <div className="risk-header">
            <div className="risk-icon-large">{riskConfig.icon}</div>
            <div className="risk-info">
              <h4 className="risk-label">{riskConfig.label}</h4>,
              <p className="risk-description">{riskConfig.description}</p>
            </div>
          </div>
          
          <div className="risk-score-display">
            <div className="score-circle">
              <div className="score-value">{assessment.risk_score.toFixed(1)}</div>
              <div className="score-range">/ 3.0</div>
            </div>
            <div className="score-label">综合风险评分</div>
          </div>
        </motion.div>

        {/* 风险分布统计 */}
        <motion.div
          className="risk-distribution-card"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.2 }}
        >
          <h4 className="card-title">📊 风险分布</h4>
          <div className="distribution-stats">
            <div className="stat-item">
              <span className="stat-label">高风险因素:</span>
              <span className="stat-value high">{riskDistribution.high || 0}项</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">中等风险因素:</span>
              <span className="stat-value medium">{riskDistribution.medium || 0}项</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">低风险因素:</span>
              <span className="stat-value low">{riskDistribution.low || 0}项</span>
            </div>
          </div>
        </motion.div>

        {/* 关键风险提示 */}
        {highestRiskFactors.length > 0 && (
          <motion.div
            className="key-risks-card"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.3 }}
          >
            <h4 className="card-title">🚨 关键风险</h4>
            <div className="key-risks-list">
              {highestRiskFactors.slice(0, 2).map((factor, index) => (
                <div key={index} className="key-risk-item">
                  <div className="risk-factor-header">
                    <span className="factor-name">{factor.factor}</span>
                    <span className="factor-score">{factor.score.toFixed(1)}分</span>
                  </div>
                  <p className="risk-description">{factor.description}</p>
                </div>
              ))}
            </div>
          </motion.div>
        )}

        {/* 优势因素 */}
        {lowestRiskFactors.length > 0 && (
          <motion.div
            className="strengths-card"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.4 }}
          >
            <h4 className="card-title">✅ 优势因素</h4>
            <div className="strengths-list">
              {lowestRiskFactors.slice(0, 2).map((factor, index) => (
                <div key={index} className="strength-item">
                  <div className="factor-header">
                    <span className="factor-name">{factor.factor}</span>
                    <span className="factor-score">{factor.score.toFixed(1)}分</span>
                  </div>
                  <p className="strength-description">{factor.description}</p>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </div>

      {/* 风险评估雷达图 */}
      <motion.div
        className="radar-chart-container"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
      >
        <RiskRadarChart
          riskFactors={assessment.risk_factors}
          overallRisk={assessment.overall_risk}
          riskScore={assessment.risk_score}
        />
      </motion.div>

      {/* 风险建议 */}
      <motion.div
        className="risk-recommendations"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.6 }}
      >
        <h4>💡 风险管控建议</h4>
        <div className="recommendations-grid">
          {assessment.overall_risk === 'high' && (
            <div className="recommendation-item warning">
              <span className="rec-icon">⚠️</span>
              <div className="rec-content">
                <h5>高风险预警</h5>
                <p>建议降低仓位，设置严格止损，密切关注市场动态</p>
              </div>
            </div>
          )}
          
          {assessment.overall_risk === 'medium' && (
            <div className="recommendation-item caution">
              <span className="rec-icon">⚖️</span>
              <div className="rec-content">
                <h5>适度控制风险</h5>
                <p>建议分批建仓，设置合理止损，定期评估风险变化</p>
              </div>
            </div>
          )}
          
          {assessment.overall_risk === 'low' && (
            <div className="recommendation-item positive">
              <span className="rec-icon">✅</span>
              <div className="rec-content">
                <h5>风险可控</h5>
                <p>风险水平较低，但仍需关注市场变化，保持适度谨慎</p>
              </div>
            </div>
          )}

          <div className="recommendation-item general">
            <span className="rec-icon">📈</span>
            <div className="rec-content">
              <h5>投资策略建议</h5>
              <p>根据风险承受能力调整投资比例，建议单一股票持仓不超过总资产的15%</p>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default RiskAssessmentSection;
