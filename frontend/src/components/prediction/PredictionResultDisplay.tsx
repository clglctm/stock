/**
 * 预测结果展示组件
 * ==================
 * 
 * 显示KNN预测结果的核心组件：
 * - 预测价格和涨跌幅
 * - 置信度可视化
 * - 价格区间
 * - 推荐操作
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React from 'react';
import { motion } from 'framer-motion';
import { PredictionResult } from '../../services/knnPredictionService';

interface PredictionResultDisplayProps {
  prediction: PredictionResult;
}

const PredictionResultDisplay: React.FC<PredictionResultDisplayProps> = ({ prediction }) => {
  // 计算推荐操作
  const getRecommendation = () => {
    const changePercent = prediction.predicted_change_percent;
    const confidence = prediction.confidence_score;

    if (changePercent > 3 && confidence > 0.6) {
      return { action: '买入', color: '#4caf50', icon: '📈' };
    } else if (changePercent < -3 && confidence > 0.6) {
      return { action: '卖出', color: '#f44336', icon: '📉' };
    } else {
      return { action: '持有', color: '#ff9800', icon: '⏸️' };
    }
  };

  const recommendation = getRecommendation();
  const isPositive = prediction.predicted_change_percent > 0;

  return (
    <div className="prediction-result-display">
      {/* 核心预测结果 */}
      <motion.div
        className="prediction-core"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="prediction-header">
          <h2>预测结果</h2>
          <div className="prediction-days">
            预测 {prediction.prediction_days} 天后
          </div>
        </div>

        {/* 预测价格 */}
        <div className="price-prediction">
          <div className="price-label">预测价格</div>
          <div className={`price-value ${isPositive ? 'positive' : 'negative'}`}>
            ¥{prediction.predicted_price.toFixed(2)}
          </div>
          <div className={`price-change ${isPositive ? 'positive' : 'negative'}`}>
            {isPositive ? '↑' : '↓'} {Math.abs(prediction.predicted_change_percent).toFixed(2)}%
          </div>
        </div>

        {/* 当前价格对比 */}
        <div className="price-comparison">
          <div className="current-price">
            <span className="label">当前价格</span>
            <span className="value">¥{prediction.current_price.toFixed(2)}</span>
          </div>
          <div className="arrow">→</div>
          <div className="predicted-price">
            <span className="label">预测价格</span>
            <span className="value">¥{prediction.predicted_price.toFixed(2)}</span>
          </div>
        </div>

        {/* 价格区间 */}
        <div className="price-range">
          <div className="range-label">预测价格区间</div>
          <div className="range-bar">
            <div className="range-low">
              ¥{prediction.price_range_low.toFixed(2)}
            </div>
            <div className="range-indicator">
              <div className="range-line"></div>
              <div
                className="range-point"
                style={{
                  left: `${((prediction.predicted_price - prediction.price_range_low) /
                    (prediction.price_range_high - prediction.price_range_low)) * 100}%`
                }}
              ></div>
            </div>
            <div className="range-high">
              ¥{prediction.price_range_high.toFixed(2)}
            </div>
          </div>
        </div>
      </motion.div>

      {/* 置信度和推荐 */}
      <motion.div
        className="prediction-meta"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
      >
        {/* 置信度 */}
        <div className="confidence-section">
          <div className="confidence-label">
            <span>预测置信度</span>
            <span className="confidence-value">
              {(prediction.confidence_score * 100).toFixed(1)}%
            </span>
          </div>
          <div className="confidence-bar">
            <motion.div
              className="confidence-fill"
              initial={{ width: 0 }}
              animate={{ width: `${prediction.confidence_score * 100}%` }}
              transition={{ duration: 1, delay: 0.5 }}
              style={{
                backgroundColor: prediction.confidence_score > 0.7 ? '#4caf50' :
                  prediction.confidence_score > 0.5 ? '#ff9800' : '#f44336'
              }}
            ></motion.div>
          </div>
          <div className="confidence-desc">
            {prediction.confidence_score > 0.7 ? '高置信度' :
              prediction.confidence_score > 0.5 ? '中等置信度' : '低置信度'}
          </div>
        </div>

        {/* 推荐操作 */}
        <div className="recommendation-section">
          <div className="recommendation-label">建议操作</div>
          <div
            className="recommendation-action"
            style={{ backgroundColor: recommendation.color }}
          >
            <span className="action-icon">{recommendation.icon}</span>
            <span className="action-text">{recommendation.action}</span>
          </div>
        </div>
      </motion.div>

      {/* 模型信息 */}
      <div className="model-info">
        <div className="info-item">
          <span className="info-label">K值</span>
          <span className="info-value">{prediction.k_value}</span>
        </div>
        <div className="info-item">
          <span className="info-label">验证日期</span>
          {/* validation disabled */}
        </div>
        <div className="info-item">
          <span className="info-label">预测时间</span>
          <span className="info-value">
            {new Date(prediction.created_at).toLocaleString('zh-CN')}
          </span>
        </div>
      </div>

      {/* 验证结果（如果已验证） */}
      {prediction.is_validated && prediction.actual_price && (
        <motion.div
          className="validation-result"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <h3>验证结果</h3>
          <div className="validation-grid">
            <div className="validation-item">
              <span className="label">实际价格</span>
              <span className="value">¥{prediction.actual_price.toFixed(2)}</span>
            </div>
            <div className="validation-item">
              <span className="label">实际涨跌</span>
              <span className={`value ${(prediction.actual_change_percent || 0) > 0 ? 'positive' : 'negative'}`}>
                {(prediction.actual_change_percent || 0) > 0 ? '↑' : '↓'}
                {Math.abs(prediction.actual_change_percent || 0).toFixed(2)}%
              </span>
            </div>
            <div className="validation-item">
              <span className="label">预测误差</span>
              <span className="value error">
                {((prediction.prediction_error || 0) * 100).toFixed(2)}%
              </span>
            </div>
          </div>
        </motion.div>
      )}
    </div>
  );
};

export default PredictionResultDisplay;

