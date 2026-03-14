/**
 * DQN交易策略页面
 * ================
 * 整合训练、预测、评估三大功能模块
 */

import React, { useState } from 'react';
import TrainingPanel from '../components/dqn/TrainingPanel';
import PredictionPanel from '../components/dqn/PredictionPanel';
import EvaluationPanel from '../components/dqn/EvaluationPanel';
import '../styles/DQNStrategyPage.css';

interface DQNStrategyPageProps {
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const DQNStrategyPage: React.FC<DQNStrategyPageProps> = ({
  onBackToMain,
  onSettingsClick
}) => {
  // 标签页状态
  const [activeTab, setActiveTab] = useState<'training' | 'prediction' | 'evaluation'>('prediction');
  
  // 股票代码状态（三个面板共享）
  const [stockCode, setStockCode] = useState<string>('');

  // 处理股票代码变化
  const handleStockCodeChange = (code: string) => {
    setStockCode(code);
  };

  return (
    <div className="dqn-strategy-page">
      {/* 页面头部 */}
      <div className="page-header">
        {/* 标题行 */}
        <div className="header-title-row">
          <h1 className="page-title">🤖 DQN 交易策略</h1>
        </div>

        {/* 按钮和标签行 */}
        <div className="header-content">
          {/* 右侧：标签页导航 */}
          <div className="header-controls-group">
            {/* 标签页导航 */}
            <div className="tab-navigation">
              <button
                className={`tab-button ${activeTab === 'training' ? 'active' : ''}`}
                onClick={() => setActiveTab('training')}
              >
                🎯 模型训练
              </button>
              <button
                className={`tab-button ${activeTab === 'prediction' ? 'active' : ''}`}
                onClick={() => setActiveTab('prediction')}
              >
                📊 交易预测
              </button>
              <button
                className={`tab-button ${activeTab === 'evaluation' ? 'active' : ''}`}
                onClick={() => setActiveTab('evaluation')}
              >
                📈 回测评估
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* 标签页内容 */}
      <div className="tab-content-container">
        {activeTab === 'training' && (
          <TrainingPanel
            stockCode={stockCode}
            onStockCodeChange={handleStockCodeChange}
          />
        )}
        {activeTab === 'prediction' && (
          <PredictionPanel
            stockCode={stockCode}
            onStockCodeChange={handleStockCodeChange}
          />
        )}
        {activeTab === 'evaluation' && (
          <EvaluationPanel
            stockCode={stockCode}
            onStockCodeChange={handleStockCodeChange}
          />
        )}
      </div>
    </div>
  );
};

export default DQNStrategyPage;

