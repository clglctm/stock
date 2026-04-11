/**
 * 算法预测结果表格组件（纯 LSTM 模型 v3.0）
 * =========================================
 *
 * 展示 LSTM 深度学习模型的 1、2、3 天预测结果
 * 注意：v3.0 已移除 KNN 预测，只保留纯 LSTM 预测
 */

import React from 'react';
import {
  PredictionsDict,
  PredictionProgress,
} from '../../services/stockExpertAnalysisService';
import './PredictionTable.css';

interface AlgorithmPredictionTableProps {
  stockCode: string;
  stockName?: string;
  currentPrice?: number | null;
  knnPredictions?: PredictionsDict | null;  // 已废弃，保留用于向后兼容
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
    if (change === null || change === undefined || isNaN(change))
      return 'var(--color-text-secondary, #BFDBFE)';
    return change >= 0 ? '#f44336' : '#00c853'; // 上涨=红色，下跌=绿色（符合中国股市习惯）
  };

  const getDefaultPredictions = (): PredictionsDict => ({
    '1d': { price: null, change_percent: null },
    '2d': { price: null, change_percent: null },
    '3d': { price: null, change_percent: null, confidence: null },
  });

  const lstm = lstmPredictions || getDefaultPredictions();

  // 检查 LSTM 预测是否失败
  const isLstmFailed = (pred: any) => {
    if (!pred) {
      console.log('🔍 LSTM 预测失败检测：pred 为空');
      return true;
    }
    // 如果有 error 字段且不为空，则失败
    if (pred.error) {
      console.log('🔍 LSTM 预测失败检测：有 error 字段', pred.error);
      return true;
    }
    // 如果 price 和 change_percent 都为 null/undefined，则失败
    const priceIsEmpty =
      pred.price === null ||
      pred.price === undefined ||
      (typeof pred.price === 'number' && isNaN(pred.price));
    const changeIsEmpty =
      pred.change_percent === null ||
      pred.change_percent === undefined ||
      (typeof pred.change_percent === 'number' && isNaN(pred.change_percent));
    const result = priceIsEmpty && changeIsEmpty;
    if (result) {
      console.log('🔍 LSTM 预测失败检测:', {
        price: pred.price,
        change_percent: pred.change_percent,
        priceIsEmpty,
        changeIsEmpty,
        result,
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

  return (
    <div className='algorithm-prediction-table-container'>
      {/* 标题栏 */}
      <div className='prediction-header'>
        <div className='header-left'>
          <span className='section-title'>
            LSTM 预测
            {currentPrice && Number(currentPrice) > 0 ? (
              <span style={{ marginLeft: '0.5rem', display: 'inline' }}>
                <span style={{ color: '#BFDBFE', marginRight: '0.25rem' }}>
                  当前价格：
                </span>
                <span
                  style={{
                    color: '#F0F9FF',
                    fontWeight: 600,
                    fontSize: '1.1rem',
                  }}
                >
                  {formatPrice(Number(currentPrice))}
                </span>
              </span>
            ) : null}
          </span>
        </div>
        <div className='header-right'>
          {onShowTodayResults && (
            <button
              className='repredict-button'
              onClick={onShowTodayResults}
              disabled={loading}
              title='当天预测结果'
              style={{ marginRight: '0.5rem' }}
            >
              <>
                <span className='button-icon'>📊</span>
                当天预测结果
              </>
            </button>
          )}
          {onRepredict && (
            <button
              className='repredict-button'
              onClick={onRepredict}
              disabled={loading}
              title='重新预测'
            >
              {loading ? (
                <>
                  <span className='loading-spinner' />
                  预测中...
                </>
              ) : (
                <>
                  <span className='button-icon'>🔄</span>
                  重新预测
                </>
              )}
            </button>
          )}
        </div>
      </div>

      {/* 错误信息 */}
      {error && (
        <div className='prediction-error'>
          <span className='error-icon'>⚠️</span>
          <span className='error-message'>{error}</span>
        </div>
      )}

      {/* 进度显示 */}
      {progress &&
        (progress.knn.status === 'running' ||
          progress.lstm.status === 'running') && (
          <div className='prediction-progress'>
            {progress.lstm.status === 'running' && (
              <div className='progress-item'>
                <span className='progress-label'>LSTM 预测:</span>
                <div className='progress-bar'>
                  <div
                    className='progress-fill'
                    style={{ width: `${progress.lstm.progress}%` }}
                  />
                </div>
                <span className='progress-text'>{progress.lstm.progress}%</span>
                {progress.lstm.message && (
                  <span className='progress-message'>
                    {progress.lstm.message}
                  </span>
                )}
              </div>
            )}
          </div>
        )}

      {/* 加载状态 */}
      {loading && !progress && <div className='loading-message'>预测中...</div>}

      {/* 预测结果表格（纯 LSTM 模型） */}
      {!loading && (
        <table className='algorithm-prediction-table'>
          <thead>
            <tr>
              <th rowSpan={2} className='days-column'>预测天数</th>
              <th colSpan={3} className='lstm-column'>
                🧠 LSTM 深度学习预测
              </th>
            </tr>
            <tr>
              <th>预测价格</th>
              <th>涨跌幅</th>
              <th>置信度</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>1 天后</td>
              <td>
                {isLstmFailed(lstm['1d']) ? (
                  <span
                    style={{ color: '#ff9800', fontSize: '0.85rem' }}
                    title={lstm['1d']?.error || 'LSTM 模型未训练或预测失败'}
                  >
                    暂不可用
                  </span>
                ) : (
                  formatPrice(lstm['1d'].price)
                )}
              </td>
              <td style={{ color: getChangeColor(lstm['1d'].change_percent) }}>
                {isLstmFailed(lstm['1d']) ? (
                  <span
                    style={{ color: '#ff9800', fontSize: '0.85rem' }}
                    title={lstm['1d']?.error || 'LSTM 模型未训练或预测失败'}
                  >
                    --
                  </span>
                ) : (
                  formatChangePercent(lstm['1d'].change_percent)
                )}
              </td>
              <td>--</td>
            </tr>
            <tr>
              <td>2 天后</td>
              <td>
                {isLstmFailed(lstm['2d']) ? (
                  <span
                    style={{ color: '#ff9800', fontSize: '0.85rem' }}
                    title={lstm['2d']?.error || 'LSTM 模型未训练或预测失败'}
                  >
                    暂不可用
                  </span>
                ) : (
                  formatPrice(lstm['2d'].price)
                )}
              </td>
              <td style={{ color: getChangeColor(lstm['2d'].change_percent) }}>
                {isLstmFailed(lstm['2d']) ? (
                  <span
                    style={{ color: '#ff9800', fontSize: '0.85rem' }}
                    title={lstm['2d']?.error || 'LSTM 模型未训练或预测失败'}
                  >
                    --
                  </span>
                ) : (
                  formatChangePercent(lstm['2d'].change_percent)
                )}
              </td>
              <td>--</td>
            </tr>
            <tr>
              <td>3 天后</td>
              <td>
                {isLstmFailed(lstm['3d']) ? (
                  <span
                    style={{ color: '#ff9800', fontSize: '0.85rem' }}
                    title={lstm['3d']?.error || 'LSTM 模型未训练或预测失败'}
                  >
                    暂不可用
                  </span>
                ) : (
                  formatPrice(lstm['3d'].price)
                )}
              </td>
              <td style={{ color: getChangeColor(lstm['3d'].change_percent) }}>
                {isLstmFailed(lstm['3d']) ? (
                  <span
                    style={{ color: '#ff9800', fontSize: '0.85rem' }}
                    title={lstm['3d']?.error || 'LSTM 模型未训练或预测失败'}
                  >
                    --
                  </span>
                ) : (
                  formatChangePercent(lstm['3d'].change_percent)
                )}
              </td>
              <td>
                {isLstmFailed(lstm['3d']) ? (
                  <span
                    style={{ color: '#ff9800', fontSize: '0.85rem' }}
                    title={lstm['3d']?.error || 'LSTM 模型未训练或预测失败'}
                  >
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

      {/* 说明信息 */}
      <div className='prediction-note' style={{ marginTop: '1rem', fontSize: '0.85rem', color: '#9CA3AF' }}>
        <p style={{ marginBottom: '0.5rem' }}>
          <strong>说明：</strong>本系统采用纯 LSTM（长短期记忆网络）深度学习模型进行股票价格预测。
        </p>
        <p>
          <strong>LSTM 优势：</strong>能够捕捉时间序列中的长期依赖关系，适合股票价格预测。
          模型使用 Attention-GRU 架构，结合注意力机制，自动关注关键时间步的信息。
        </p>
      </div>
    </div>
  );
};

export default AlgorithmPredictionTable;
