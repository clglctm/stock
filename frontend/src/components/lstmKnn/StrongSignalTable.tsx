import React from 'react';
import { StrongSignal } from '../../types/lstmKnn';
import { formatPrice, formatPercent } from '../../utils/helpers';
import './StrongSignalTable.css';

interface StrongSignalTableProps {
  signals: StrongSignal[];
  isLoading: boolean;
}

const StrongSignalTable: React.FC<StrongSignalTableProps> = ({ signals, isLoading }) => {
  if (isLoading && signals.length === 0) {
    return (
      <div className="signal-table-loading">
        <div className="loading-spinner" />
        <p>正在生成预测结果...</p>
      </div>
    );
  }

  if (signals.length === 0) {
    return (
      <div className="signal-table-empty">
        <p>暂无强烈买入信号</p>
        <p className="empty-hint">点击上方“重新执行预测”按钮重新训练模型并生成预测</p>
      </div>
    );
  }

  return (
    <div className="strong-signal-table-container">
      <table className="strong-signal-table">
        <thead>
          <tr>
            <th>股票代码</th>
            <th>股票名称</th>
            <th>当前价格</th>
            <th>1天后价格</th>
            <th>1天涨跌幅</th>
            <th>2天后价格</th>
            <th>2天涨跌幅</th>
            <th>3天后价格</th>
            <th>3天涨跌幅</th>
            <th>记录时间</th>
          </tr>
        </thead>
        <tbody>
          {signals.map((signal) => (
            <tr key={`${signal.stock_code}-${signal.created_at}`}>
              <td>{signal.stock_code}</td>
              <td>{signal.stock_name}</td>
              <td>{formatPrice(signal.current_price)}</td>
              <td>{formatPrice(signal.prediction_1d_price)}</td>
              <td className={signal.change_percent_1d > 0 ? 'up' : 'down'}>
                {formatPercent(signal.change_percent_1d * 100)}
              </td>
              <td>{formatPrice(signal.prediction_2d_price)}</td>
              <td className={signal.change_percent_2d > 0 ? 'up' : 'down'}>
                {formatPercent(signal.change_percent_2d * 100)}
              </td>
              <td>{formatPrice(signal.prediction_3d_price)}</td>
              <td className={signal.change_percent_3d > 0 ? 'up' : 'down'}>
                {formatPercent(signal.change_percent_3d * 100)}
              </td>
              <td>{new Date(signal.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default StrongSignalTable;

