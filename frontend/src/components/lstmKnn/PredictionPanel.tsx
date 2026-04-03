import React, { useCallback, useEffect, useState } from 'react';
import lstmKnnService from '../../services/lstmKnnService';
import {
  ModelVersion,
  PredictionRequest,
  PredictionResponse,
} from '../../types/lstmKnn';
import StockSearchInput from '../StockSearchInput';

const PredictionPanel: React.FC = () => {
  const [stockCode, setStockCode] = useState('');
  const [period, setPeriod] = useState('daily');
  const [models, setModels] = useState<ModelVersion[]>([]);
  const [selectedVersion, setSelectedVersion] = useState<string | undefined>();
  const [lookaheadDays, setLookaheadDays] = useState(3);
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const loadModels = async () => {
      if (!stockCode) return;
      const response = await lstmKnnService.listModels(stockCode, period);
      if (response.success && response.data) {
        setModels(response.data.models);
        setSelectedVersion(response.data.models[0]?.version);
      }
    };
    loadModels();
  }, [stockCode, period]);

  const handlePredict = useCallback(async () => {
    if (!stockCode) {
      setError('请先选择股票代码');
      return;
    }
    setError(null);
    setResult(null);
    setLoading(true);
    const payload: PredictionRequest = {
      stock_code: stockCode,
      period,
      model_version: selectedVersion,
      lookahead_days: lookaheadDays,
    };
    const response = await lstmKnnService.runPrediction(payload);
    setLoading(false);
    if (response.success && response.data) {
      setResult(response.data);
    } else {
      setError((response.error as unknown as string) || '预测失败');
    }
  }, [stockCode, period, selectedVersion, lookaheadDays]);

  return (
    <div className='panel-section'>
      <h2>📈 模型预测</h2>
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
      <div className='form-row-horizontal'>
        <div className='form-item'>
          <label>模型版本</label>
          <select
            value={selectedVersion}
            onChange={e => setSelectedVersion(e.target.value)}
          >
            {models.map(model => (
              <option key={model.id} value={model.version}>
                {model.version} ({model.status})
              </option>
            ))}
            {!models.length && <option value=''>无可用模型</option>}
          </select>
        </div>
        <div className='form-item'>
          <label>&nbsp;</label>
          <button
            className='btn btn-primary'
            onClick={handlePredict}
            disabled={loading}
          >
            {loading ? '预测中...' : '执行预测'}
          </button>
        </div>
      </div>
      {result && (
        <div className='panel-section predictive-result'>
          <h3>预测结果</h3>
          <table className='data-table'>
            <tbody>
              <tr>
                <th>模型版本</th>
                <td>{result.version}</td>
              </tr>
              <tr>
                <th>当前价格</th>
                <td>{result.current_price.toFixed(2)}</td>
              </tr>
              <tr>
                <th>预测价格</th>
                <td>{result.predicted_price.toFixed(2)}</td>
              </tr>
              <tr>
                <th>预计涨跌幅</th>
                <td>{result.predicted_change_percent.toFixed(2)}%</td>
              </tr>
              <tr>
                <th>置信度</th>
                <td>{(result.confidence * 100).toFixed(1)}%</td>
              </tr>
              <tr>
                <th>预测时间</th>
                <td>{new Date(result.prediction_time).toLocaleString()}</td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default PredictionPanel;
