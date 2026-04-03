import React, { useCallback, useState } from 'react';
import lstmKnnService from '../../services/lstmKnnService';
import {
  TrainingConfigRequest,
  TrainingRequest,
  TrainingStatus,
} from '../../types/lstmKnn';
import StockSearchInput from '../StockSearchInput';

interface TrainingPanelProps {
  defaultPeriod?: string;
}

const TrainingPanel: React.FC<TrainingPanelProps> = ({
  defaultPeriod = 'daily',
}) => {
  const [stockCode, setStockCode] = useState('');
  const [configName, setConfigName] = useState('default');
  const [windowSize, setWindowSize] = useState(100);
  const [lookaheadDays, setLookaheadDays] = useState(3);
  const [period, setPeriod] = useState(defaultPeriod);
  const [configId, setConfigId] = useState<number | null>(null);
  const [status, setStatus] = useState<TrainingStatus | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleCreateConfig = useCallback(async () => {
    if (!stockCode) {
      setError('请先选择股票代码');
      return;
    }
    setError(null);
    setMessage(null);
    setLoading(true);
    const payload: TrainingConfigRequest = {
      stock_code: stockCode,
      period,
      config_name: configName,
      window_size: windowSize,
      lookahead_days: lookaheadDays,
    };
    const result = await lstmKnnService.createTrainingConfig(payload);
    setLoading(false);
    if (result.success && result.data) {
      setConfigId(result.data.config_id);
      setMessage(`配置已保存（ID: ${result.data.config_id}）`);
    } else {
      setError((result.error as unknown as string) || '保存配置失败');
    }
  }, [stockCode, period, configName, windowSize, lookaheadDays]);

  const handleStartTraining = useCallback(async () => {
    if (!stockCode) {
      setError('请先选择股票代码');
      return;
    }
    setError(null);
    setMessage(null);
    setLoading(true);
    const payload: TrainingRequest = {
      stock_code: stockCode,
      period,
      config_id: configId || undefined,
    };
    const result = await lstmKnnService.startTraining(payload);
    setLoading(false);
    if (result.success && result.data) {
      setMessage(`训练已完成：版本 ${result.data.version}`);
      const statusResult = await lstmKnnService.getTrainingStatus(
        result.data.model_version_id
      );
      if (statusResult.success && statusResult.data) {
        setStatus(statusResult.data);
      }
    } else {
      setError((result.error as unknown as string) || '训练失败');
    }
  }, [stockCode, period, configId]);

  return (
    <div className='panel-section'>
      <h2>🎓 模型训练</h2>
      {message && <div className='success-message'>{message}</div>}
      {error && <div className='error-message'>{error}</div>}
      <div className='form-row-horizontal'>
        <div className='form-item'>
          <label>股票代码</label>
          <StockSearchInput
            value={stockCode}
            onChange={setStockCode}
            allowTextInput
          />
        </div>
        <div className='form-item'>
          <label>数据周期</label>
          <select value={period} onChange={e => setPeriod(e.target.value)}>
            <option value='daily'>日线</option>
            <option value='weekly'>周线</option>
            <option value='monthly'>月线</option>
          </select>
        </div>
      </div>
      <div className='form-row-horizontal'>
        <div className='form-item'>
          <label>配置名称</label>
          <input
            value={configName}
            onChange={e => setConfigName(e.target.value)}
          />
        </div>
        <div className='form-item'>
          <label>滑窗长度</label>
          <input
            type='number'
            min={10}
            max={500}
            value={windowSize}
            onChange={e => setWindowSize(Number(e.target.value))}
          />
        </div>
        <div className='form-item'>
          <label>预测天数</label>
          <input
            type='number'
            min={1}
            max={30}
            value={lookaheadDays}
            onChange={e => setLookaheadDays(Number(e.target.value))}
          />
        </div>
      </div>
      <div className='form-row'>
        <button
          className='btn btn-secondary'
          onClick={handleCreateConfig}
          disabled={loading}
        >
          保存训练配置
        </button>
        <button
          className='btn btn-primary'
          onClick={handleStartTraining}
          disabled={loading}
        >
          {loading ? '训练中...' : '开始训练'}
        </button>
      </div>
      {status && (
        <div className='panel-section' style={{ marginTop: '24px' }}>
          <h3>最新训练结果</h3>
          <table className='data-table'>
            <tbody>
              <tr>
                <th>版本</th>
                <td>{status.version}</td>
              </tr>
              <tr>
                <th>状态</th>
                <td>{status.status}</td>
              </tr>
              <tr>
                <th>训练耗时</th>
                <td>{status.training_duration ?? '-'} 秒</td>
              </tr>
              <tr>
                <th>RMSE</th>
                <td>{status.rmse?.toFixed(4) ?? '-'}</td>
              </tr>
              <tr>
                <th>MAE</th>
                <td>{status.mae?.toFixed(4) ?? '-'}</td>
              </tr>
              <tr>
                <th>方向准确率</th>
                <td>
                  {status.direction_accuracy !== undefined &&
                  status.direction_accuracy !== null
                    ? `${(status.direction_accuracy * 100).toFixed(2)}%`
                    : '-'}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default TrainingPanel;
