/**
 * 预测面板组件
 * ============
 * DQN交易动作预测功能面板
 */

import React, { useState, useEffect, useCallback } from 'react';
import dqnService from '../../services/dqnService';
import StockSearchInput from '../StockSearchInput';
import PredictionCard from './PredictionCard';
import { PredictionResponse, PredictionHistoryItem, ModelVersion } from '../../types/dqn';

interface PredictionPanelProps {
  stockCode: string;
  onStockCodeChange: (code: string) => void;
}

const PredictionPanel: React.FC<PredictionPanelProps> = ({ stockCode, onStockCodeChange }) => {
  const [selectedModelVersion, setSelectedModelVersion] = useState<string>('latest');
  const [predictionResult, setPredictionResult] = useState<PredictionResponse | null>(null);
  const [predictionHistory, setPredictionHistory] = useState<PredictionHistoryItem[]>([]);
  const [availableModels, setAvailableModels] = useState<ModelVersion[]>([]);
  const [isPredicting, setIsPredicting] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 加载可用模型列表
  useEffect(() => {
    if (stockCode && stockCode.length === 6) {
      loadAvailableModels();
      loadPredictionHistory();
    }
  }, [stockCode]);

  const loadAvailableModels = useCallback(async () => {
    try {
      const response = await dqnService.listModels(stockCode);
      if (response.success && response.data) {
        setAvailableModels(response.data.models);
        if (response.data.models.length > 0 && selectedModelVersion === 'latest') {
          const latestModel = response.data.models.find(m => m.status === 'completed');
          if (latestModel) {
            setSelectedModelVersion(latestModel.version);
          }
        }
      }
    } catch (err) {
      console.error('加载模型列表失败:', err);
    }
  }, [stockCode, selectedModelVersion]);

  const loadPredictionHistory = useCallback(async () => {
    if (!stockCode || stockCode.length !== 6) return;

    setIsLoadingHistory(true);
    try {
      const response = await dqnService.getPredictionHistory(stockCode, undefined, undefined, 50);
      if (response.success && response.data) {
        setPredictionHistory(response.data.signals);
      }
    } catch (err) {
      console.error('加载预测历史失败:', err);
    } finally {
      setIsLoadingHistory(false);
    }
  }, [stockCode]);

  // 执行预测
  const handlePredict = useCallback(async () => {
    if (!stockCode || stockCode.length !== 6) {
      setError('请输入有效的股票代码（6位数字）');
      return;
    }

    setIsPredicting(true);
    setError(null);
    setPredictionResult(null);

    try {
      const response = await dqnService.predictAction({
        stock_code: stockCode,
        model_version: selectedModelVersion === 'latest' ? undefined : selectedModelVersion,
      });

      if (response.success && response.data) {
        setPredictionResult(response.data);
        // 刷新历史记录
        setTimeout(() => {
          loadPredictionHistory();
        }, 1000);
      } else {
        setError(typeof response.error === 'string' ? (response.error || '预测失败') : (response.error?.message || '预测失败'));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '预测失败');
    } finally {
      setIsPredicting(false);
    }
  }, [stockCode, selectedModelVersion, loadPredictionHistory]);

  return (
    <div className="prediction-panel">
      <div className="panel-section">
        <h2>📊 交易预测</h2>

        {error && (
          <div className="error-message">{error}</div>
        )}

        {/* 预测输入区域 */}
        <div className="form-group">
          <label>股票代码</label>
          <StockSearchInput
            value={stockCode}
            onChange={onStockCodeChange}
            placeholder="输入6位股票代码"
            maxLength={6}
            allowTextInput={true}
          />
        </div>

        <div className="form-group">
          <label>模型版本</label>
          <select
            value={selectedModelVersion}
            onChange={(e) => setSelectedModelVersion(e.target.value)}
          >
            <option value="latest">最新版本</option>
            {availableModels
              .filter(m => m.status === 'completed')
              .map((model) => (
                <option key={model.id} value={model.version}>
                  {model.version} {model.total_return ? `(${(model.total_return * 100).toFixed(2)}%)` : ''}
                </option>
              ))}
          </select>
        </div>

        <div className="form-row">
          <button
            className="btn btn-primary"
            onClick={handlePredict}
            disabled={isPredicting || !stockCode || stockCode.length !== 6}
          >
            {isPredicting ? (
              <>
                <span className="loading-spinner" style={{ marginRight: '8px' }} />
                预测中...
              </>
            ) : (
              '执行预测'
            )}
          </button>
        </div>

        {/* 预测结果展示 */}
        {predictionResult && (
          <div style={{ marginTop: '24px' }}>
            <PredictionCard result={predictionResult} />
          </div>
        )}

        {/* 预测历史 */}
        {stockCode && stockCode.length === 6 && (
          <div className="panel-section" style={{ marginTop: '32px' }}>
            <h2>历史信号</h2>
            {isLoadingHistory ? (
              <div style={{ padding: '20px', textAlign: 'center' }}>
                <span className="loading-spinner" style={{ marginRight: '8px' }} />
                加载中...
              </div>
            ) : predictionHistory.length > 0 ? (
              <table className="data-table" style={{ tableLayout: 'fixed', width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr>
                    <th style={{ width: '15%', textAlign: 'left', padding: '12px 16px' }}>日期</th>
                    <th style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>动作</th>
                    <th style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>置信度</th>
                    <th style={{ width: '20%', textAlign: 'left', padding: '12px 16px' }}>Q值（卖出）</th>
                    <th style={{ width: '20%', textAlign: 'left', padding: '12px 16px' }}>Q值（持有）</th>
                    <th style={{ width: '21%', textAlign: 'left', padding: '12px 16px' }}>Q值（买入）</th>
                  </tr>
                </thead>
                <tbody>
                  {predictionHistory.map((signal) => (
                    <tr key={signal.id}>
                      <td style={{ width: '15%', textAlign: 'left', padding: '12px 16px' }}>{new Date(signal.trade_date).toLocaleDateString('zh-CN')}</td>
                      <td style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>
                        <span style={{
                          color: signal.action === 0 ? '#ff4d4f' : signal.action === 1 ? '#ffc107' : '#52c41a',
                          fontWeight: 600
                        }}>
                          {signal.action_name}
                        </span>
                      </td>
                      <td style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>{(signal.confidence * 100).toFixed(2)}%</td>
                      <td style={{ width: '20%', textAlign: 'left', padding: '12px 16px' }}>{signal.q_values.sell.toFixed(4)}</td>
                      <td style={{ width: '20%', textAlign: 'left', padding: '12px 16px' }}>{signal.q_values.hold.toFixed(4)}</td>
                      <td style={{ width: '21%', textAlign: 'left', padding: '12px 16px' }}>{signal.q_values.buy.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div style={{ padding: '20px', textAlign: 'center', color: '#b0bec5' }}>
                暂无历史信号
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default PredictionPanel;

