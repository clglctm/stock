/**
 * 特征分析面板组件
 * ==================
 * 
 * 显示预测特征分析：
 * - 特征重要性排序
 * - 相似历史案例
 * - 案例详情对比
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { PredictionResult, SimilarCase } from '../../services/knnPredictionService';

interface FeatureAnalysisPanelProps {
  prediction: PredictionResult;
}

const FeatureAnalysisPanel: React.FC<FeatureAnalysisPanelProps> = ({ prediction }) => {
  const [selectedCase, setSelectedCase] = useState<SimilarCase | null>(null);

  // 获取排序后的特征重要性
  const getFeatureImportanceList = () => {
    const features = Object.entries(prediction.feature_importance)
      .map(([name, value]) => ({ name, value }))
      .sort((a, b) => b.value - a.value);
    return features;
  };

  // 格式化特征名称
  const formatFeatureName = (name: string): string => {
    const nameMap: Record<string, string> = {
      'return_1d': '1日收益率',
      'return_3d': '3日收益率',
      'return_5d': '5日收益率',
      'return_10d': '10日收益率',
      'volatility_5': '5日波动率',
      'volatility_10': '10日波动率',
      'ma_5': '5日均线',
      'ma_10': '10日均线',
      'ma_20': '20日均线',
      'rsi': 'RSI指标',
      'macd': 'MACD',
      'macd_hist': 'MACD柱',
      'volume_ratio': '量比',
      'kdj_k': 'KDJ-K',
      'kdj_d': 'KDJ-D'
    };
    return nameMap[name] || name;
  };

  const features = getFeatureImportanceList();

  return (
    <div className="feature-analysis-panel">
      {/* 特征重要性 */}
      <motion.div
        className="feature-importance-section"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <h3>特征重要性分析</h3>
        <div className="feature-list">
          {features.slice(0, 10).map((feature, index) => (
            <motion.div
              key={feature.name}
              className="feature-item"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.3, delay: index * 0.05 }}
            >
              <div className="feature-rank">{index + 1}</div>
              <div className="feature-name">{formatFeatureName(feature.name)}</div>
              <div className="feature-bar-container">
                <motion.div
                  className="feature-bar"
                  initial={{ width: 0 }}
                  animate={{ width: `${feature.value * 100}%` }}
                  transition={{ duration: 0.8, delay: index * 0.05 + 0.2 }}
                />
              </div>
              <div className="feature-value">{(feature.value * 100).toFixed(1)}%</div>
            </motion.div>
          ))}
        </div>
      </motion.div>

      {/* 相似案例 */}
      <motion.div
        className="similar-cases-section"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.3 }}
      >
        <h3>相似历史案例（Top {prediction.similar_cases.length}）</h3>
        <div className="cases-list">
          {prediction.similar_cases.map((caseItem, index) => (
            <motion.div
              key={index}
              className={`case-item ${selectedCase === caseItem ? 'selected' : ''}`}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3, delay: index * 0.1 }}
              onClick={() => setSelectedCase(caseItem === selectedCase ? null : caseItem)}
            >
              <div className="case-header">
                <div className="case-rank">#{caseItem.rank}</div>
                <div className="case-date">{caseItem.date}</div>
                <div className="case-similarity">
                  相似度: {(caseItem.similarity_score * 100).toFixed(1)}%
                </div>
              </div>
              <div className="case-content">
                <div className={`case-change ${caseItem.change_percent > 0 ? 'positive' : 'negative'}`}>
                  {caseItem.change_percent > 0 ? '↑' : '↓'}
                  {Math.abs(caseItem.change_percent).toFixed(2)}%
                </div>
                <div className="similarity-bar">
                  <motion.div
                    className="similarity-fill"
                    initial={{ width: 0 }}
                    animate={{ width: `${caseItem.similarity_score * 100}%` }}
                    transition={{ duration: 0.8, delay: index * 0.1 + 0.2 }}
                  />
                </div>
              </div>
            </motion.div>
          ))}
        </div>

        {/* 案例详情 */}
        {selectedCase && (
          <motion.div
            className="case-detail"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.3 }}
          >
            <h4>案例详情</h4>
            <div className="detail-grid">
              <div className="detail-item">
                <span className="label">日期</span>
                <span className="value">{selectedCase.date}</span>
              </div>
              <div className="detail-item">
                <span className="label">涨跌幅</span>
                <span className={`value ${selectedCase.change_percent > 0 ? 'positive' : 'negative'}`}>
                  {selectedCase.change_percent > 0 ? '+' : ''}
                  {selectedCase.change_percent.toFixed(2)}%
                </span>
              </div>
              <div className="detail-item">
                <span className="label">相似度</span>
                <span className="value">{(selectedCase.similarity_score * 100).toFixed(2)}%</span>
              </div>
              <div className="detail-item">
                <span className="label">特征距离</span>
                <span className="value">{selectedCase.distance.toFixed(4)}</span>
              </div>
            </div>
            <div className="detail-note">
              该案例与当前市场状况相似度较高，可作为参考
            </div>
          </motion.div>
        )}
      </motion.div>

      {/* 分析说明 */}
      <div className="analysis-notes">
        <div className="note-item">
          <span className="note-icon">💡</span>
          <span className="note-text">
            特征重要性反映了各指标对预测结果的影响程度
          </span>
        </div>
        <div className="note-item">
          <span className="note-icon">📊</span>
          <span className="note-text">
            相似案例基于KNN算法找出的历史相似走势
          </span>
        </div>
        <div className="note-item">
          <span className="note-icon">⚠️</span>
          <span className="note-text">
            历史表现不代表未来走势，仅供参考
          </span>
        </div>
      </div>
    </div>
  );
};

export default FeatureAnalysisPanel;

