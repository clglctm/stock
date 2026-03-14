/**
 * LSTM-KNN预测结果表格组件
 * ========================
 * 
 * 展示LSTM-KNN预测的1、2、3天预测结果
 */

import React from 'react';
import { PredictionsDict } from '../../services/stockExpertAnalysisService';
import './PredictionTable.css';

interface LSTMPredictionTableProps {
  predictions: PredictionsDict;
  loading?: boolean;
}

const LSTMPredictionTable: React.FC<LSTMPredictionTableProps> = ({
  predictions,
  loading = false,
}) => {
  if (loading) {
    return (
      <div className="prediction-table-container">
        <div className="section-title">LSTM-KNN预测结果</div>
        <div className="loading-message">预测中...</div>
      </div>
    );
  }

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
    return change >= 0 ? '#00c853' : '#f44336';
  };

  return (
    <div className="prediction-table-container">
      <div className="section-title">LSTM-KNN预测结果</div>
      <table className="prediction-table">
        <thead>
          <tr>
            <th>预测天数</th>
            <th>预测价格</th>
            <th>涨跌幅</th>
            <th>置信度</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>1天后</td>
            <td>{formatPrice(predictions['1d'].price)}</td>
            <td style={{ color: getChangeColor(predictions['1d'].change_percent) }}>
              {formatChangePercent(predictions['1d'].change_percent)}
            </td>
            <td>--</td>
          </tr>
          <tr>
            <td>2天后</td>
            <td>{formatPrice(predictions['2d'].price)}</td>
            <td style={{ color: getChangeColor(predictions['2d'].change_percent) }}>
              {formatChangePercent(predictions['2d'].change_percent)}
            </td>
            <td>--</td>
          </tr>
          <tr>
            <td>3天后</td>
            <td>{formatPrice(predictions['3d'].price)}</td>
            <td style={{ color: getChangeColor(predictions['3d'].change_percent) }}>
              {formatChangePercent(predictions['3d'].change_percent)}
            </td>
            <td>{formatConfidence(predictions['3d'].confidence)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
};

export default LSTMPredictionTable;
