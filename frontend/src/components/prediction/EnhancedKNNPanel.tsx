/**
 * 增强KNN预测面板组件 - 智能股票价格预测核心组件
 * ================================================
 * 
 * 核心功能：
 * 1. 提供增强KNN预测的用户界面
 * 2. 支持多种预测模式和参数配置
 * 3. 展示预测结果和相似案例
 * 4. 提供预测准确度统计和反馈
 * 5. 支持DTW距离和特征选择优化
 * 
 * 技术特性：
 * - 多预测模式：支持分类和回归预测
 * - 参数配置：可调节预测天数和模型参数
 * - DTW支持：支持动态时间规整距离计算
 * - 特征选择：智能特征选择优化
 * - 结果展示：详细的预测结果和置信度
 * 
 * 预测功能：
 * - 价格预测：预测未来股票价格走势
 * - 相似案例：展示历史相似情况
 * - 置信度评估：预测结果的可靠性评估
 * - 准确度统计：历史预测准确度统计
 * - 用户反馈：支持用户反馈优化模型
 * 
 * 作者: KNN增强团队
 * 版本: v2.0
 * 创建时间: 2025-10-12
 * 最后更新: 2025-01-14
 */

import React, { useState } from 'react';
import knnEnhancedService, { EnhancedPredictionResponse } from '../../services/knnEnhancedService';
import '../../styles/EnhancedKNNPanel.css';

interface EnhancedKNNPanelProps {
  stockCode: string;
  stockName: string;
}

export const EnhancedKNNPanel: React.FC<EnhancedKNNPanelProps> = ({ stockCode, stockName }) => {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<EnhancedPredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  // 配置选项
  const [predictionDays, setPredictionDays] = useState(3);
  const [predictionType, setPredictionType] = useState<'classification' | 'regression'>('classification');
  const [useDTW, setUseDTW] = useState(false);
  const [useFeatureSelection, setUseFeatureSelection] = useState(true);
  const [nFeatures, setNFeatures] = useState(40);

  const handlePredict = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await knnEnhancedService.createEnhancedPrediction({
        stock_code: stockCode,
        stock_name: stockName,
        prediction_days: predictionDays,
        prediction_type: predictionType,
        use_dtw: useDTW,
        use_feature_selection: useFeatureSelection,
        n_features: nFeatures
      });
      
      setResult(response);
    } catch (err: any) {
      setError(err.response?.data?.detail || '预测失败');
      console.error('预测失败:', err);
    } finally {
      setLoading(false);
    }
  };

  const getDirectionDisplay = (direction?: string) => {
    const directionMap: Record<string, { text: string; color: string; icon: string }> = {
      'strong_up': { text: '强势上涨', color: '#ff4444', icon: '↑↑' },
      'up': { text: '上涨', color: '#ff6666', icon: '↑' },
      'neutral': { text: '震荡', color: '#888888', icon: '→' },
      'down': { text: '下跌', color: '#00cc66', icon: '↓' },
      'strong_down': { text: '强势下跌', color: '#00aa44', icon: '↓↓' }
    };
    
    return direction ? directionMap[direction] || directionMap['neutral'] : directionMap['neutral'];
  };

  return (
    <div className="enhanced-knn-panel">
      <div className="panel-header">
        <h2>🚀 增强KNN预测 v2.0</h2>
        <p className="subtitle">60+特征 | 分类预测 | DTW距离 | 智能优化</p>
      </div>

      {/* 配置区 */}
      <div className="config-section">
        <div className="config-row">
          <label>预测天数：</label>
          <input
            type="number"
            min="1"
            max="10"
            value={predictionDays}
            onChange={(e) => setPredictionDays(parseInt(e.target.value))}
          />
        </div>

        <div className="config-row">
          <label>预测类型：</label>
          <select
            value={predictionType}
            onChange={(e) => setPredictionType(e.target.value as 'classification' | 'regression')}
          >
            <option value="classification">分类预测（推荐）</option>
            <option value="regression">回归预测</option>
          </select>
        </div>

        <div className="config-row">
          <label>
            <input
              type="checkbox"
              checked={useDTW}
              onChange={(e) => setUseDTW(e.target.checked)}
            />
            使用DTW距离（时间序列形态匹配）
          </label>
        </div>

        <div className="config-row">
          <label>
            <input
              type="checkbox"
              checked={useFeatureSelection}
              onChange={(e) => setUseFeatureSelection(e.target.checked)}
            />
            启用特征选择
          </label>
        </div>

        {useFeatureSelection && (
          <div className="config-row">
            <label>选择特征数：</label>
            <input
              type="number"
              min="10"
              max="100"
              value={nFeatures}
              onChange={(e) => setNFeatures(parseInt(e.target.value))}
            />
          </div>
        )}

        <button
          className="predict-button"
          onClick={handlePredict}
          disabled={loading}
        >
          {loading ? '预测中...' : '开始预测'}
        </button>
      </div>

      {/* 结果展示 */}
      {error && (
        <div className="error-message">
          ❌ {error}
        </div>
      )}

      {result && (
        <div className="result-section">
          {/* 预测结果卡片 */}
          <div className="result-card main-result">
            <h3>预测结果</h3>
            
            {result.prediction_type === 'classification' && result.predicted_direction && (
              <div className="direction-display">
                <div 
                  className="direction-badge"
                  style={{ 
                    color: getDirectionDisplay(result.predicted_direction).color,
                    fontSize: '2em',
                    fontWeight: 'bold'
                  }}
                >
                  {getDirectionDisplay(result.predicted_direction).icon} {getDirectionDisplay(result.predicted_direction).text}
                </div>
                <div className="probability">
                  概率: {((result.direction_probability || 0) * 100).toFixed(1)}%
                </div>
              </div>
            )}

            <div className="price-info">
              <div className="info-item">
                <span className="label">当前价格：</span>
                <span className="value">¥{result.current_price.toFixed(2)}</span>
              </div>
              <div className="info-item">
                <span className="label">预测价格：</span>
                <span className="value">¥{result.predicted_price.toFixed(2)}</span>
              </div>
              <div className="info-item">
                <span className="label">预测涨跌：</span>
                <span 
                  className="value"
                  style={{ color: result.predicted_change_percent > 0 ? '#ff4444' : '#00cc66' }}
                >
                  {result.predicted_change_percent > 0 ? '+' : ''}
                  {result.predicted_change_percent.toFixed(2)}%
                </span>
              </div>
              <div className="info-item">
                <span className="label">置信度：</span>
                <span className="value">{(result.confidence_score * 100).toFixed(1)}%</span>
              </div>
            </div>
          </div>

          {/* 概率分布（分类） */}
          {result.direction_probabilities && (
            <div className="result-card">
              <h3>概率分布</h3>
              <div className="probability-bars">
                {Object.entries(result.direction_probabilities).map(([direction, prob]) => (
                  <div key={direction} className="prob-bar-item">
                    <span className="prob-label">
                      {getDirectionDisplay(direction).text}
                    </span>
                    <div className="prob-bar-container">
                      <div 
                        className="prob-bar-fill"
                        style={{ 
                          width: `${prob * 100}%`,
                          backgroundColor: getDirectionDisplay(direction).color
                        }}
                      />
                    </div>
                    <span className="prob-value">{(prob * 100).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 模型信息 */}
          <div className="result-card">
            <h3>模型信息</h3>
            <div className="model-info">
              <div className="info-row">
                <span className="label">模型类型：</span>
                <span className="value">{result.model_type}</span>
              </div>
              <div className="info-row">
                <span className="label">K值：</span>
                <span className="value">{result.k_value}</span>
              </div>
              <div className="info-row">
                <span className="label">特征数量：</span>
                <span className="value">{result.feature_count}个</span>
              </div>
              <div className="info-row">
                <span className="label">执行时间：</span>
                <span className="value">{result.execution_time.toFixed(2)}秒</span>
              </div>
              <div className="info-row">
                <span className="label">验证日期：</span>
                {/* validation disabled */}
              </div>
            </div>
          </div>

          {/* 特征列表 */}
          {result.selected_features && result.selected_features.length > 0 && (
            <div className="result-card">
              <h3>重要特征（Top 20）</h3>
              <div className="feature-tags">
                {result.selected_features.map((feature, idx) => (
                  <span key={idx} className="feature-tag">
                    {feature}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default EnhancedKNNPanel;

