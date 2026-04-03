import React, { useCallback, useState } from 'react';
import lstmKnnService from '../../services/lstmKnnService';
import { EvaluationRequest, EvaluationResponse } from '../../types/lstmKnn';
import StockSearchInput from '../StockSearchInput';

const EvaluationPanel: React.FC = () => {
  const [stockCode, setStockCode] = useState('');
  const [period, setPeriod] = useState('daily');
  const [modelVersion, setModelVersion] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [result, setResult] = useState<EvaluationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleEvaluate = useCallback(async () => {
    if (!stockCode || !modelVersion || !startDate || !endDate) {
      setError('请完善股票、模型版本和时间范围');
      return;
    }
    setError(null);
    setLoading(true);
    const payload: EvaluationRequest = {
      stock_code: stockCode,
      period,
      model_version: modelVersion,
      start_date: startDate,
      end_date: endDate,
    };
    const response = await lstmKnnService.runEvaluation(payload);
    setLoading(false);
    if (response.success && response.data) {
      setResult(response.data);
    } else {
      setError((response.error as unknown as string) || '评估失败');
    }
  }, [stockCode, period, modelVersion, startDate, endDate]);

  return (
    <div className='panel-section'>
      <h2>🧪 模型评估</h2>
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
          <label>模型版本</label>
          <input
            value={modelVersion}
            onChange={e => setModelVersion(e.target.value)}
            placeholder='如 v20250101_120000'
          />
        </div>
        <div className='form-item'>
          <label>开始日期</label>
          <input
            type='date'
            value={startDate}
            onChange={e => setStartDate(e.target.value)}
          />
        </div>
        <div className='form-item'>
          <label>结束日期</label>
          <input
            type='date'
            value={endDate}
            onChange={e => setEndDate(e.target.value)}
          />
        </div>
      </div>
      <div className='form-row'>
        <button
          className='btn btn-primary'
          onClick={handleEvaluate}
          disabled={loading}
        >
          {loading ? '评估中...' : '生成评估报告'}
        </button>
      </div>
      {result && (
        <div className='panel-section' style={{ marginTop: '24px' }}>
          <h3>评估指标</h3>
          <table className='data-table'>
            <tbody>
              <tr>
                <th>RMSE</th>
                <td>{result.metrics.rmse.toFixed(4)}</td>
              </tr>
              <tr>
                <th>MAE</th>
                <td>{result.metrics.mae.toFixed(4)}</td>
              </tr>
              <tr>
                <th>方向准确率</th>
                <td>{(result.metrics.direction_accuracy * 100).toFixed(2)}%</td>
              </tr>
              <tr>
                <th>样本数量</th>
                <td>{result.metrics.sample_size}</td>
              </tr>
              <tr>
                <th>评估时间</th>
                <td>{new Date(result.evaluation_time).toLocaleString()}</td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default EvaluationPanel;
