import React from 'react';
import { CrossComparisonItem } from '../../types/lstmKnn';
import { formatPrice, formatPercent } from '../../utils/helpers';
import './CrossComparisonTable.css';

interface CrossComparisonTableProps {
  results: CrossComparisonItem[];
  isLoading: boolean;
  comparisonTime: string | null;
  lstmBatchTime: string | null;
  knnBatchDate: string | null;
}

const CrossComparisonTable: React.FC<CrossComparisonTableProps> = ({
  results,
  isLoading,
  comparisonTime,
  lstmBatchTime,
  knnBatchDate,
}) => {
  if (isLoading && results.length === 0) {
    return (
      <div className="signal-table-loading">
        <div className="loading-spinner" />
        <p>正在加载交叉比对结果...</p>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="signal-table-empty">
        <p>暂无交叉比对结果</p>
        <p className="empty-hint">点击上方"交叉比对"按钮执行比对</p>
      </div>
    );
  }

  return (
    <div className="cross-comparison-table-container">
      {(comparisonTime || lstmBatchTime || knnBatchDate) && (
        <div className="comparison-info">
          {comparisonTime && (
            <span>比对时间：{new Date(comparisonTime).toLocaleString()}</span>
          )}
          {lstmBatchTime && (
            <span>LSTM批次：{new Date(lstmBatchTime).toLocaleString()}</span>
          )}
          {knnBatchDate && (
            <span>KNN批次：{new Date(knnBatchDate).toLocaleDateString()}</span>
          )}
        </div>
      )}
      <div className="strong-signal-table-container">
        <div className="table-scroll-wrapper">
          <table className="strong-signal-table">
            <thead>
            <tr>
              <th rowSpan={2}>股票代码</th>
              <th rowSpan={2}>股票名称</th>
              <th rowSpan={2}>当前价格</th>
              <th colSpan={4}>1天后</th>
              <th colSpan={4}>2天后</th>
              <th colSpan={4}>3天后</th>
              <th rowSpan={2}>置信度</th>
            </tr>
            <tr>
              <th>KNN价格</th>
              <th>KNN涨幅</th>
              <th>LSTM价格</th>
              <th>LSTM涨幅</th>
              <th>KNN价格</th>
              <th>KNN涨幅</th>
              <th>LSTM价格</th>
              <th>LSTM涨幅</th>
              <th>KNN价格</th>
              <th>KNN涨幅</th>
              <th>LSTM价格</th>
              <th>LSTM涨幅</th>
            </tr>
          </thead>
          <tbody>
            {results.map((item) => (
              <tr key={`${item.stock_code}-${item.created_at}`}>
                <td>{item.stock_code}</td>
                <td>{item.stock_name}</td>
                <td>{formatPrice(item.current_price)}</td>
                {/* 1天后 */}
                <td>
                  {item.knn_prediction_1d_price !== null
                    ? formatPrice(item.knn_prediction_1d_price)
                    : '--'}
                </td>
                <td
                  className={
                    item.knn_change_percent_1d !== null && item.knn_change_percent_1d > 0
                      ? 'up'
                      : 'down'
                  }
                >
                  {item.knn_change_percent_1d !== null
                    ? formatPercent(item.knn_change_percent_1d * 100)
                    : '--'}
                </td>
                <td>
                  {item.lstm_prediction_1d_price !== null
                    ? formatPrice(item.lstm_prediction_1d_price)
                    : '--'}
                </td>
                <td
                  className={
                    item.lstm_change_percent_1d !== null && item.lstm_change_percent_1d > 0
                      ? 'up'
                      : 'down'
                  }
                >
                  {item.lstm_change_percent_1d !== null
                    ? formatPercent(item.lstm_change_percent_1d * 100)
                    : '--'}
                </td>
                {/* 2天后 */}
                <td>
                  {item.knn_prediction_2d_price !== null
                    ? formatPrice(item.knn_prediction_2d_price)
                    : '--'}
                </td>
                <td
                  className={
                    item.knn_change_percent_2d !== null && item.knn_change_percent_2d > 0
                      ? 'up'
                      : 'down'
                  }
                >
                  {item.knn_change_percent_2d !== null
                    ? formatPercent(item.knn_change_percent_2d * 100)
                    : '--'}
                </td>
                <td>
                  {item.lstm_prediction_2d_price !== null
                    ? formatPrice(item.lstm_prediction_2d_price)
                    : '--'}
                </td>
                <td
                  className={
                    item.lstm_change_percent_2d !== null && item.lstm_change_percent_2d > 0
                      ? 'up'
                      : 'down'
                  }
                >
                  {item.lstm_change_percent_2d !== null
                    ? formatPercent(item.lstm_change_percent_2d * 100)
                    : '--'}
                </td>
                {/* 3天后 */}
                <td>
                  {item.knn_prediction_3d_price !== null
                    ? formatPrice(item.knn_prediction_3d_price)
                    : '--'}
                </td>
                <td
                  className={
                    item.knn_change_percent_3d !== null && item.knn_change_percent_3d > 0
                      ? 'up'
                      : 'down'
                  }
                >
                  {item.knn_change_percent_3d !== null
                    ? formatPercent(item.knn_change_percent_3d * 100)
                    : '--'}
                </td>
                <td>
                  {item.lstm_prediction_3d_price !== null
                    ? formatPrice(item.lstm_prediction_3d_price)
                    : '--'}
                </td>
                <td
                  className={
                    item.lstm_change_percent_3d !== null && item.lstm_change_percent_3d > 0
                      ? 'up'
                      : 'down'
                  }
                >
                  {item.lstm_change_percent_3d !== null
                    ? formatPercent(item.lstm_change_percent_3d * 100)
                    : '--'}
                </td>
                {/* 置信度 */}
                <td>
                  {item.confidence_3day !== null
                    ? formatPercent(item.confidence_3day * 100, 2)
                    : '--'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      </div>
    </div>
  );
};

export default CrossComparisonTable;

