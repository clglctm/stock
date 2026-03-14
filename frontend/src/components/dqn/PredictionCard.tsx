/**
 * 预测结果卡片组件
 * ================
 * 展示DQN预测的交易动作和Q值
 */

import React from 'react';
import { PredictionResponse } from '../../types/dqn';

interface PredictionCardProps {
  result: PredictionResponse;
}

const PredictionCard: React.FC<PredictionCardProps> = ({ result }) => {
  const getActionIcon = (action: number): string => {
    switch (action) {
      case 0: return '📉';
      case 1: return '⏸️';
      case 2: return '📈';
      default: return '❓';
    }
  };

  const getActionColor = (action: number): string => {
    switch (action) {
      case 0: return 'sell';
      case 1: return 'hold';
      case 2: return 'buy';
      default: return '';
    }
  };

  // 计算Q值的最大值，用于归一化显示
  const maxQValue = Math.max(
    Math.abs(result.q_values.sell),
    Math.abs(result.q_values.hold),
    Math.abs(result.q_values.buy)
  );

  const normalizeQValue = (value: number): number => {
    if (maxQValue === 0) return 0;
    return Math.abs(value) / maxQValue * 100;
  };

  return (
    <div className="prediction-card">
      <div className="action-display">
        <div className={`action-icon ${getActionColor(result.action)}`}>
          {getActionIcon(result.action)}
        </div>
        <div className="action-info">
          <h3>{result.action_name}</h3>
          <p>股票代码: {result.stock_code}</p>
        </div>
      </div>

      <div className="q-values-section">
        <div className="q-values-title">Q值分析</div>
        <div className="q-values-bar">
          <div className="q-value-item">
            <span className="q-value-label">卖出</span>
            <div className="q-value-bar">
              <div
                className="q-value-fill"
                style={{
                  width: `${normalizeQValue(result.q_values.sell)}%`,
                  background: result.q_values.sell < 0 
                    ? 'linear-gradient(90deg, #ff4d4f 0%, #ff7875 100%)'
                    : 'linear-gradient(90deg, #42a5f5 0%, #64b5f6 100%)'
                }}
              />
            </div>
            <span className="q-value-value">{result.q_values.sell.toFixed(4)}</span>
          </div>
          <div className="q-value-item">
            <span className="q-value-label">持有</span>
            <div className="q-value-bar">
              <div
                className="q-value-fill"
                style={{
                  width: `${normalizeQValue(result.q_values.hold)}%`,
                  background: result.q_values.hold < 0
                    ? 'linear-gradient(90deg, #ffc107 0%, #ffd54f 100%)'
                    : 'linear-gradient(90deg, #42a5f5 0%, #64b5f6 100%)'
                }}
              />
            </div>
            <span className="q-value-value">{result.q_values.hold.toFixed(4)}</span>
          </div>
          <div className="q-value-item">
            <span className="q-value-label">买入</span>
            <div className="q-value-bar">
              <div
                className="q-value-fill"
                style={{
                  width: `${normalizeQValue(result.q_values.buy)}%`,
                  background: result.q_values.buy < 0
                    ? 'linear-gradient(90deg, #52c41a 0%, #73d13d 100%)'
                    : 'linear-gradient(90deg, #42a5f5 0%, #64b5f6 100%)'
                }}
              />
            </div>
            <span className="q-value-value">{result.q_values.buy.toFixed(4)}</span>
          </div>
        </div>
      </div>

      <div className="confidence-section">
        <div className="confidence-label">置信度</div>
        <div className="confidence-bar">
          <div
            className="confidence-fill"
            style={{ width: `${result.confidence * 100}%` }}
          />
        </div>
        <div className="confidence-value">
          {(result.confidence * 100).toFixed(2)}%
        </div>
      </div>
    </div>
  );
};

export default PredictionCard;

