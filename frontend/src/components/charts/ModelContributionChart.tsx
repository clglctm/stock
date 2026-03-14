/**
 * 模型贡献可视化图表
 * 展示各模型对最终预测的贡献度
 */

import React from 'react';

interface ModelContributionChartProps {
  contributions: Record<string, number>;
  weights: Record<string, number>;
}

const ModelContributionChart: React.FC<ModelContributionChartProps> = ({
  contributions,
  weights
}) => {
  const modelNames: Record<string, string> = {
    'knn_regressor': 'KNN回归',
    'random_forest': 'RandomForest',
    'xgboost': 'XGBoost'
  };

  // 找出最大绝对值用于归一化
  const maxAbs = Math.max(...Object.values(contributions).map(Math.abs));

  return (
    <div style={{
      background: 'rgba(255, 255, 255, 0.03)',
      padding: '20px',
      borderRadius: '12px',
      border: '1px solid rgba(255, 255, 255, 0.05)'
    }}>
      <h4 style={{ color: '#ffffff', marginBottom: '15px', fontSize: '15px' }}>
        📊 模型贡献分析
      </h4>
      
      {Object.entries(contributions).map(([model, contribution]) => {
        const weight = weights[model] || 0;
        const percentage = maxAbs > 0 ? (Math.abs(contribution) / maxAbs) * 100 : 0;
        const isPositive = contribution >= 0;
        
        return (
          <div key={model} style={{ marginBottom: '15px' }}>
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              marginBottom: '5px'
            }}>
              <span style={{ color: '#aaa', fontSize: '13px' }}>
                {modelNames[model] || model}
              </span>
              <span style={{
                color: isPositive ? '#ff4444' : '#00cc66',
                fontSize: '13px',
                fontWeight: '600'
              }}>
                {isPositive ? '+' : ''}{contribution.toFixed(3)}%
              </span>
            </div>
            
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '10px'
            }}>
              <div style={{
                flex: 1,
                height: '8px',
                background: 'rgba(255, 255, 255, 0.05)',
                borderRadius: '4px',
                overflow: 'hidden'
              }}>
                <div style={{
                  width: `${percentage}%`,
                  height: '100%',
                  background: isPositive 
                    ? 'linear-gradient(90deg, #ff4444, #ff6666)' 
                    : 'linear-gradient(90deg, #00cc66, #00ff88)',
                  borderRadius: '4px',
                  transition: 'width 0.5s ease'
                }} />
              </div>
              <span style={{
                color: '#666',
                fontSize: '11px',
                minWidth: '50px'
              }}>
                权重{(weight * 100).toFixed(0)}%
              </span>
            </div>
          </div>
        );
      })}
      
      <div style={{
        marginTop: '15px',
        paddingTop: '15px',
        borderTop: '1px solid rgba(255, 255, 255, 0.05)',
        color: '#888',
        fontSize: '12px'
      }}>
        💡 贡献度 = 权重 × 该模型预测值
      </div>
    </div>
  );
};

export default ModelContributionChart;

