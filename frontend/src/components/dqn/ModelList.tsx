/**
 * 模型列表组件
 * ============
 * 展示股票的模型版本列表
 */

import React from 'react';
import { ModelVersion } from '../../types/dqn';

interface ModelListProps {
  models: ModelVersion[];
  selectedVersion?: string;
  onSelectVersion?: (version: string) => void;
}

const ModelList: React.FC<ModelListProps> = ({ models, selectedVersion, onSelectVersion }) => {
  const getStatusBadge = (status: string) => {
    const statusClass = status.toLowerCase();
    return (
      <span className={`status-badge ${statusClass}`}>
        {status === 'training' ? '训练中' : status === 'completed' ? '已完成' : '失败'}
      </span>
    );
  };

  const formatPercent = (value?: number): string => {
    if (value === undefined || value === null) return '-';
    return `${(value * 100).toFixed(2)}%`;
  };

  if (models.length === 0) {
    return (
      <div style={{ padding: '20px', textAlign: 'center', color: '#b0bec5' }}>
        暂无可用模型
      </div>
    );
  }

  return (
    <div className="model-list">
      <table className="data-table" style={{ tableLayout: 'fixed', width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr>
            <th style={{ width: '18%', textAlign: 'left', padding: '12px 16px' }}>版本</th>
            <th style={{ width: '10%', textAlign: 'left', padding: '12px 16px' }}>状态</th>
            <th style={{ width: '10%', textAlign: 'left', padding: '12px 16px' }}>训练轮数</th>
            <th style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>总收益率</th>
            <th style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>夏普比率</th>
            <th style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>最大回撤</th>
            <th style={{ width: '16%', textAlign: 'left', padding: '12px 16px' }}>创建时间</th>
            <th style={{ width: '10%', textAlign: 'left', padding: '12px 16px' }}>操作</th>
          </tr>
        </thead>
        <tbody>
          {models.map((model) => (
            <tr
              key={model.id}
              style={{
                backgroundColor: selectedVersion === model.version ? 'rgba(79, 195, 247, 0.1)' : 'transparent'
              }}
            >
              <td style={{ width: '18%', textAlign: 'left', padding: '12px 16px' }}>{model.version}</td>
              <td style={{ width: '10%', textAlign: 'left', padding: '12px 16px' }}>{getStatusBadge(model.status)}</td>
              <td style={{ width: '10%', textAlign: 'left', padding: '12px 16px' }}>{model.training_episodes || '-'}</td>
              <td style={{ width: '12%', textAlign: 'left', padding: '12px 16px', color: model.total_return && model.total_return > 0 ? '#52c41a' : '#ff4d4f' }}>
                {formatPercent(model.total_return)}
              </td>
              <td style={{ width: '12%', textAlign: 'left', padding: '12px 16px' }}>{model.sharpe_ratio?.toFixed(4) || '-'}</td>
              <td style={{ width: '12%', textAlign: 'left', padding: '12px 16px', color: '#ff4d4f' }}>
                {formatPercent(model.max_drawdown)}
              </td>
              <td style={{ width: '16%', textAlign: 'left', padding: '12px 16px' }}>
                {model.created_at
                  ? new Date(model.created_at).toLocaleDateString('zh-CN')
                  : '-'}
              </td>
              <td style={{ width: '10%', textAlign: 'left', padding: '12px 16px' }}>
                {onSelectVersion && (
                  <button
                    className="btn btn-secondary"
                    style={{ padding: '4px 12px', fontSize: '12px' }}
                    onClick={() => onSelectVersion(model.version)}
                    disabled={model.status !== 'completed'}
                  >
                    选择
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default ModelList;

