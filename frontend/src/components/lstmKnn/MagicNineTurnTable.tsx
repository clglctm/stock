import React from 'react';
import { MagicNineTurnItem } from '../../types/lstmKnn';
import './MagicNineTurnTable.css';

interface MagicNineTurnTableProps {
  results: MagicNineTurnItem[];
  isLoading: boolean;
}

const MagicNineTurnTable: React.FC<MagicNineTurnTableProps> = ({
  results,
  isLoading,
}) => {
  if (isLoading && results.length === 0) {
    return (
      <div className="magic-nine-turn-table-loading">
        <div className="loading-spinner" />
        <p>正在加载神奇九转筛选结果...</p>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="magic-nine-turn-table-empty">
        <p>暂无神奇九转筛选结果</p>
        <p className="empty-hint">点击标题栏「重新计算」执行计算</p>
      </div>
    );
  }

  return (
    <div className="magic-nine-turn-table-container">
      <div className="strong-signal-table-container">
        <div className="table-scroll-wrapper">
          <table className="strong-signal-table">
            <thead>
              <tr>
                <th>股票代码</th>
                <th>股票名称</th>
                <th>九转信号</th>
              </tr>
            </thead>
            <tbody>
              {results.map((item, index) => {
                const isDanger = item.nine_turn_signal >= 8;
                const signalValue = item.nine_turn_signal === 0 ? '无' : item.nine_turn_signal;
                return (
                  <tr key={`${item.stock_code}-${index}`}>
                    <td>{item.stock_code}</td>
                    <td>{item.stock_name}</td>
                    <td className={isDanger ? 'danger' : ''}>
                      {signalValue}
                      {isDanger && <span className="danger-label">危险</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default MagicNineTurnTable;
