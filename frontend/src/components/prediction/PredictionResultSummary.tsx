/**
 * KNN预测结果摘要组件
 * 用于在趋势分析页面展示简洁的预测信息（表格形式）
 */

import React from 'react';
import { MultiplePredictionResult } from '../../types/knnPrediction';
import './PredictionResultSummary.css';

interface PredictionResultSummaryProps {
  prediction: MultiplePredictionResult | any;  // 兼容原始和增强格式
  displayType?: 'index' | 'stock';  // index: 显示"点数", stock: 显示"价格"
}

const PredictionResultSummary: React.FC<PredictionResultSummaryProps> = ({
  prediction,
  displayType = 'index'  // 默认显示"点数"（用于指数）
}) => {
  const isStock = displayType === 'stock';
  const currentLabel = isStock ? '当前价格' : '当前点数';
  const predictedLabel = isStock ? '预测价格' : '预测点数';
  
  // 方向显示辅助函数
  const getDirectionDisplay = (direction?: string): { text: string; icon: string; color: string } => {
    const directionMap: Record<string, { text: string; icon: string; color: string }> = {
      'strong_up': { text: '强势上涨', icon: '↑↑', color: '#ff4444' },
      'up': { text: '上涨', icon: '↑', color: '#ff6666' },
      'neutral': { text: '震荡', icon: '→', color: '#888888' },
      'down': { text: '下跌', icon: '↓', color: '#00cc66' },
      'strong_down': { text: '强势下跌', icon: '↓↓', color: '#00aa44' }
    };
    
    return direction && directionMap[direction] ? directionMap[direction] : { text: '-', icon: '', color: '#888888' };
  };
  
  return (
    <div className="prediction-result-summary">
      <div className="summary-header">
        <h3>📊 KNN预测结果</h3>
        <span className="current-price-badge">
          {currentLabel}: {prediction.current_price.toFixed(2)}
        </span>
      </div>
      
      <div style={{ 
        marginBottom: '20px',
        overflowX: 'auto',
        background: 'var(--glass-bg, rgba(26, 35, 50, 0.6))',
        backdropFilter: 'blur(20px)',
        WebkitBackdropFilter: 'blur(20px)',
        border: '1px solid var(--glass-border, rgba(255, 255, 255, 0.1))',
        borderRadius: '12px',
        boxShadow: 'inset 0 1px 0 rgba(255, 255, 255, 0.1), inset 0 -1px 0 rgba(0, 0, 0, 0.1)',
        padding: '0'
      }}>
        <table style={{ 
          width: '100%', 
          borderCollapse: 'collapse',
          tableLayout: 'fixed',
          background: 'transparent'
        }}>
          <colgroup>
            <col style={{ width: '10%' }} />
            <col style={{ width: '18%' }} />
            <col style={{ width: '12%' }} />
            <col style={{ width: '20%' }} />
            <col style={{ width: '20%' }} />
            <col style={{ width: '20%' }} />
          </colgroup>
          
          <thead>
            <tr style={{ 
              background: 'linear-gradient(135deg, rgba(24, 144, 255, 0.2) 0%, rgba(19, 194, 194, 0.15) 100%)' 
            }}>
              <th style={{ 
                padding: '12px 16px', 
                color: 'var(--color-text, #ffffff)', 
                borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                textAlign: 'center',
                fontSize: '14px',
                fontWeight: '700',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
                boxSizing: 'border-box'
              }}>天数</th>
              <th style={{ 
                padding: '12px 16px', 
                color: 'var(--color-text, #ffffff)', 
                borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                textAlign: 'center',
                fontSize: '14px',
                fontWeight: '700',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
                boxSizing: 'border-box'
              }}>方向</th>
              <th style={{ 
                padding: '12px 16px', 
                color: 'var(--color-text, #ffffff)', 
                borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                textAlign: 'center',
                fontSize: '14px',
                fontWeight: '700',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
                boxSizing: 'border-box'
              }}>概率</th>
              <th style={{ 
                padding: '12px 16px', 
                color: 'var(--color-text, #ffffff)', 
                borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                textAlign: 'center',
                fontSize: '14px',
                fontWeight: '700',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
                boxSizing: 'border-box'
              }}>{predictedLabel}</th>
              <th style={{ 
                padding: '12px 16px', 
                color: 'var(--color-text, #ffffff)', 
                borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                textAlign: 'center',
                fontSize: '14px',
                fontWeight: '700',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
                boxSizing: 'border-box'
              }}>涨跌幅</th>
              <th style={{ 
                padding: '12px 16px', 
                color: 'var(--color-text, #ffffff)', 
                borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
                textAlign: 'center',
                fontSize: '14px',
                fontWeight: '700',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
                boxSizing: 'border-box'
              }}>置信度</th>
            </tr>
          </thead>
          
          <tbody>
            {prediction.predictions.map((pred: any, index: number) => {
              const isPositive = pred.predicted_change_percent > 0;
              const confidenceLevel = pred.confidence_score >= 0.7 ? '高' : 
                                      pred.confidence_score >= 0.5 ? '中' : '低';
              
              // 增强预测的方向信息
              const directionInfo = getDirectionDisplay(pred.predicted_direction);
              const directionProb = pred.direction_probability ? (pred.direction_probability * 100).toFixed(0) + '%' : '-';
              
              return (
                <tr key={`pred-${index}`} style={{ 
                  background: 'transparent',
                  transition: 'all 0.3s ease'
                }}>
                  <td style={{ 
                    padding: '14px 16px', 
                    color: 'var(--color-text, #ffffff)', 
                    textAlign: 'center',
                    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                    fontSize: '15px',
                    fontWeight: '600',
                    boxSizing: 'border-box',
                    verticalAlign: 'middle'
                  }}>{pred.prediction_days}天</td>
                  <td style={{ 
                    padding: '14px 16px', 
                    color: directionInfo.color,
                    textAlign: 'center',
                    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                    fontSize: '15px',
                    fontWeight: '700',
                    boxSizing: 'border-box',
                    verticalAlign: 'middle'
                  }}>
                    <span style={{ marginRight: '6px' }}>{directionInfo.icon}</span>
                    {directionInfo.text}
                  </td>
                  <td style={{ 
                    padding: '14px 16px', 
                    color: 'var(--color-text, #ffffff)', 
                    textAlign: 'center',
                    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                    fontSize: '15px',
                    fontWeight: '600',
                    boxSizing: 'border-box',
                    verticalAlign: 'middle'
                  }}>{directionProb}</td>
                  <td style={{ 
                    padding: '14px 16px', 
                    color: 'var(--color-text, #ffffff)', 
                    textAlign: 'center',
                    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                    fontSize: '16px',
                    fontWeight: '600',
                    boxSizing: 'border-box',
                    verticalAlign: 'middle'
                  }}>{pred.predicted_price.toFixed(2)}</td>
                  <td style={{ 
                    padding: '14px 16px', 
                    color: isPositive ? '#FF4444' : '#00C853', 
                    textAlign: 'center',
                    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                    fontSize: '16px',
                    fontWeight: '700',
                    boxSizing: 'border-box',
                    verticalAlign: 'middle'
                  }}>{isPositive ? '+' : ''}{pred.predicted_change_percent.toFixed(2)}%</td>
                  <td style={{ 
                    padding: '14px 16px', 
                    textAlign: 'center',
                    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                    boxSizing: 'border-box',
                    verticalAlign: 'middle'
                  }}>
                    <span style={{
                      display: 'inline-block',
                      padding: '4px 12px',
                      borderRadius: '12px',
                      fontSize: '13px',
                      fontWeight: '700',
                      textAlign: 'center',
                      minWidth: '60px',
                      background: confidenceLevel === '高' ? 'rgba(24, 144, 255, 0.3)' : 
                                  confidenceLevel === '中' ? 'rgba(255, 193, 7, 0.3)' : 'rgba(255, 77, 79, 0.3)',
                      color: confidenceLevel === '高' ? '#40A9FF' : 
                             confidenceLevel === '中' ? '#FFD666' : '#FF7875',
                      border: confidenceLevel === '高' ? '1px solid rgba(24, 144, 255, 0.5)' : 
                              confidenceLevel === '中' ? '1px solid rgba(255, 193, 7, 0.5)' : '1px solid rgba(255, 77, 79, 0.5)',
                      textShadow: '0 1px 2px rgba(0, 0, 0, 0.3)'
                    }}>
                      {(pred.confidence_score * 100).toFixed(0)}%
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      
    </div>
  );
};

export default PredictionResultSummary;

