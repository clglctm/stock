/**
 * 算法预测结果表格组件
 * ===================
 * 
 * 合并展示KNN和LSTM-KNN预测的1、2、3天预测结果
 */

import React from 'react';
import { PredictionsDict, PredictionProgress } from '../../services/stockExpertAnalysisService';
import './PredictionTable.css';

interface AlgorithmPredictionTableProps {
  stockCode: string;
  stockName?: string;
  currentPrice?: number | null;
  knnPredictions: PredictionsDict | null;
  lstmPredictions: PredictionsDict | null;
  loading?: boolean;
  error?: string | null;
  progress?: PredictionProgress | null;
  onRepredict?: () => void;
  onShowTodayResults?: () => void;
}

const AlgorithmPredictionTable: React.FC<AlgorithmPredictionTableProps> = ({
  stockCode,
  stockName,
  currentPrice,
  knnPredictions,
  lstmPredictions,
  loading = false,
  error = null,
  progress = null,
  onRepredict,
  onShowTodayResults,
}) => {
  const formatPrice = (price: number | null | undefined): string => {
    if (price === null || price === undefined || isNaN(price)) return '--';
    return `¥${price.toFixed(2)}`;
  };

  const formatChangePercent = (change: number | null | undefined): string => {
    if (change === null || change === undefined || isNaN(change)) return '--';
    const percent = (change * 100).toFixed(2);
    const sign = change >= 0 ? '+' : '';
    return `${sign}${percent}%`;
  };

  const formatConfidence = (confidence: number | null): string => {
    if (confidence === null) return '--';
    return `${(confidence * 100).toFixed(1)}%`;
  };

  const getChangeColor = (change: number | null | undefined): string => {
    if (change === null || change === undefined || isNaN(change)) return 'var(--color-text-secondary, #BFDBFE)';
    return change >= 0 ? '#f44336' : '#00c853';  // 上涨=红色，下跌=绿色（符合中国股市习惯）
  };

  const getDefaultPredictions = (): PredictionsDict => ({
    '1d': { price: null, change_percent: null },
    '2d': { price: null, change_percent: null },
    '3d': { price: null, change_percent: null, confidence: null },
  });

  const knn = knnPredictions || getDefaultPredictions();
  const lstm = lstmPredictions || getDefaultPredictions();
  
  // 检查LSTM预测是否失败（price和change_percent都为null/undefined，或者有error字段）
  const isLstmFailed = (pred: any) => {
    if (!pred) {
      console.log('🔍 LSTM预测失败检测: pred为空');
      return true;
    }
    // 如果有error字段且不为空，则失败
    if (pred.error) {
      console.log('🔍 LSTM预测失败检测: 有error字段', pred.error);
      return true;
    }
    // 如果price和change_percent都为null/undefined，则失败
    const priceIsEmpty = pred.price === null || pred.price === undefined || (typeof pred.price === 'number' && isNaN(pred.price));
    const changeIsEmpty = pred.change_percent === null || pred.change_percent === undefined || (typeof pred.change_percent === 'number' && isNaN(pred.change_percent));
    const result = priceIsEmpty && changeIsEmpty;
    // 调试日志
    if (result) {
      console.log('🔍 LSTM预测失败检测:', {
        price: pred.price,
        change_percent: pred.change_percent,
        priceIsEmpty,
        changeIsEmpty,
        result
      });
    }
    return result;
  };

  // 计算是否应该显示价格
  const shouldShowPrice = React.useMemo(() => {
    if (currentPrice === null || currentPrice === undefined) {
      return false;
    }
    const price = Number(currentPrice);
    if (isNaN(price) || price <= 0) {
      return false;
    }
    return true;
  }, [currentPrice]);

  // 调试日志
  React.useEffect(() => {
    console.log('[AlgorithmPredictionTable] currentPrice prop:', currentPrice, typeof currentPrice);
    console.log('[AlgorithmPredictionTable] shouldShowPrice:', shouldShowPrice);
    if (shouldShowPrice && currentPrice) {
      console.log('[AlgorithmPredictionTable] ✅ 应该显示价格:', formatPrice(Number(currentPrice)));
    }
  }, [currentPrice, shouldShowPrice]);

  return (
    <div className="algorithm-prediction-table-container">
      {/* 标题栏 */}
      <div className="prediction-header">
        <div className="header-left">
          <span className="section-title">
            算法预测
            {currentPrice && Number(currentPrice) > 0 ? (
              <span style={{ marginLeft: '0.5rem', display: 'inline' }}>
                <span style={{ color: '#BFDBFE', marginRight: '0.25rem' }}>当前价格：</span>
                <span style={{ color: '#F0F9FF', fontWeight: 600, fontSize: '1.1rem' }}>
                  {formatPrice(Number(currentPrice))}
                </span>
              </span>
            ) : null}
          </span>
        </div>
        <div className="header-right">
          {onShowTodayResults && (
            <button
              className="repredict-button"
              onClick={onShowTodayResults}
              disabled={loading}
              title="当天预测结果"
              style={{ marginRight: '0.5rem' }}
            >
              <>
                <span className="button-icon">📊</span>
                当天预测结果
              </>
            </button>
          )}
          {onRepredict && (
            <button
              className="repredict-button"
              onClick={onRepredict}
              disabled={loading}
              title="重新预测"
            >
              {loading ? (
                <>
                  <span className="loading-spinner" />
                  预测中...
                </>
              ) : (
                <>
                  <span className="button-icon">🔄</span>
                  重新预测
                </>
              )}
            </button>
          )}
        </div>
      </div>

      {/* 错误信息 */}
      {error && (
        <div className="prediction-error">
          <span className="error-icon">⚠️</span>
          <span className="error-message">{error}</span>
        </div>
      )}

      {/* 进度显示 */}
      {progress && (progress.knn.status === 'running' || progress.lstm.status === 'running') && (
        <div className="prediction-progress">
          {progress.knn.status === 'running' && (
            <div className="progress-item">
              <span className="progress-label">KNN预测:</span>
              <div className="progress-bar">
                <div 
                  className="progress-fill" 
                  style={{ width: `${progress.knn.progress}%` }}
                />
              </div>
              <span className="progress-text">{progress.knn.progress}%</span>
              {progress.knn.message && (
                <span className="progress-message">{progress.knn.message}</span>
              )}
            </div>
          )}
          {progress.lstm.status === 'running' && (
            <div className="progress-item">
              <span className="progress-label">LSTM-KNN预测:</span>
              <div className="progress-bar">
                <div 
                  className="progress-fill" 
                  style={{ width: `${progress.lstm.progress}%` }}
                />
              </div>
              <span className="progress-text">{progress.lstm.progress}%</span>
              {progress.lstm.message && (
                <span className="progress-message">{progress.lstm.message}</span>
              )}
            </div>
          )}
        </div>
      )}

      {/* 加载状态 */}
      {loading && !progress && (
        <div className="loading-message">预测中...</div>
      )}

      {/* 预测结果表格 */}
      {!loading && (
        <table className="algorithm-prediction-table">
          <thead>
            <tr>
              <th rowSpan={2}>预测天数</th>
              <th colSpan={3} className="algorithm-column">KNN预测</th>
              <th colSpan={3} className="algorithm-column">LSTM-KNN预测</th>
            </tr>
            <tr>
              <th>预测价格</th>
              <th>涨跌幅</th>
              <th>置信度</th>
              <th>预测价格</th>
              <th>涨跌幅</th>
              <th>置信度</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>1天后</td>
              <td>{formatPrice(knn['1d'].price)}</td>
              <td style={{ color: getChangeColor(knn['1d'].change_percent) }}>
                {formatChangePercent(knn['1d'].change_percent)}
              </td>
              <td>--</td>
              <td>
                {isLstmFailed(lstm['1d']) ? (
                  <span style={{ color: '#ff9800', fontSize: '0.85rem' }} title={lstm['1d']?.error || 'LSTM-KNN模型未训练或预测失败'}>
                    暂不可用
                  </span>
                ) : (
                  formatPrice(lstm['1d'].price)
                )}
              </td>
              <td style={{ color: getChangeColor(lstm['1d'].change_percent) }}>
                {isLstmFailed(lstm['1d']) ? (
                  <span style={{ color: '#ff9800', fontSize: '0.85rem' }} title={lstm['1d']?.error || 'LSTM-KNN模型未训练或预测失败'}>
                    --
                  </span>
                ) : (
                  formatChangePercent(lstm['1d'].change_percent)
                )}
              </td>
              <td>--</td>
            </tr>
            <tr>
              <td>2天后</td>
              <td>{formatPrice(knn['2d'].price)}</td>
              <td style={{ color: getChangeColor(knn['2d'].change_percent) }}>
                {formatChangePercent(knn['2d'].change_percent)}
              </td>
              <td>--</td>
              <td>
                {isLstmFailed(lstm['2d']) ? (
                  <span style={{ color: '#ff9800', fontSize: '0.85rem' }} title={lstm['2d']?.error || 'LSTM-KNN模型未训练或预测失败'}>
                    暂不可用
                  </span>
                ) : (
                  formatPrice(lstm['2d'].price)
                )}
              </td>
              <td style={{ color: getChangeColor(lstm['2d'].change_percent) }}>
                {isLstmFailed(lstm['2d']) ? (
                  <span style={{ color: '#ff9800', fontSize: '0.85rem' }} title={lstm['2d']?.error || 'LSTM-KNN模型未训练或预测失败'}>
                    --
                  </span>
                ) : (
                  formatChangePercent(lstm['2d'].change_percent)
                )}
              </td>
              <td>--</td>
            </tr>
            <tr>
              <td>3天后</td>
              <td>{formatPrice(knn['3d'].price)}</td>
              <td style={{ color: getChangeColor(knn['3d'].change_percent) }}>
                {formatChangePercent(knn['3d'].change_percent)}
              </td>
              <td>{formatConfidence(knn['3d'].confidence)}</td>
              <td>
                {isLstmFailed(lstm['3d']) ? (
                  <span style={{ color: '#ff9800', fontSize: '0.85rem' }} title={lstm['3d']?.error || 'LSTM-KNN模型未训练或预测失败'}>
                    暂不可用
                  </span>
                ) : (
                  formatPrice(lstm['3d'].price)
                )}
              </td>
              <td style={{ color: getChangeColor(lstm['3d'].change_percent) }}>
                {isLstmFailed(lstm['3d']) ? (
                  <span style={{ color: '#ff9800', fontSize: '0.85rem' }} title={lstm['3d']?.error || 'LSTM-KNN模型未训练或预测失败'}>
                    --
                  </span>
                ) : (
                  formatChangePercent(lstm['3d'].change_percent)
                )}
              </td>
              <td>
                {isLstmFailed(lstm['3d']) ? (
                  <span style={{ color: '#ff9800', fontSize: '0.85rem' }} title={lstm['3d']?.error || 'LSTM-KNN模型未训练或预测失败'}>
                    --
                  </span>
                ) : (
                  formatConfidence(lstm['3d'].confidence)
                )}
              </td>
            </tr>
          </tbody>
        </table>
      )}
    </div>
  );
};

export default AlgorithmPredictionTable;
