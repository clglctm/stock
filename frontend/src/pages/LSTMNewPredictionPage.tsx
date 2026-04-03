/**
 * LSTM 新系统预测页面
 * ====================
 *
 * 基于 LSTM 专家系统 v2.0 的单股预测功能
 *
 * 作者：股票分析大师团队
 * 版本：v4.0
 * 创建时间：2026-04-03
 */

import React, { useState, useCallback } from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import lstmNewService from '../services/lstmNewService';
import type {
  LSTMPredictionRequest,
  LSTMPredictionResult,
  LSTMTrainingRequest,
  LSTMTrainingResult,
  LSTMEvaluationResponse,
  LSTMBacktestRequest,
  LSTMBacktestResult,
} from '../types/lstmNew';
import type { ApiResponse } from '../types/api.types';
import '../styles/v4-shared.css';

// 内联样式（临时使用，后续迁移到独立 CSS 文件）
const styles: { [key: string]: React.CSSProperties } = {
  formCard: {
    marginBottom: '24px',
  },
  resultMeta: {
    display: 'flex',
    gap: '24px',
    flexWrap: 'wrap',
    marginBottom: '20px',
    padding: '16px',
    background: 'rgba(0, 191, 255, 0.08)',
    borderRadius: '12px',
    border: '1px solid rgba(0, 191, 255, 0.2)',
  },
  metaItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    fontSize: '14px',
    color: '#00bfff',
  },
  predictionGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
    gap: '16px',
    marginTop: '20px',
  },
  predictionItem: {
    padding: '20px',
    borderRadius: '12px',
    background: 'rgba(255, 255, 255, 0.05)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
    transition: 'all 0.3s ease',
  },
  predictionHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '12px',
  },
  predictionDay: {
    fontSize: '14px',
    color: '#93c4fd',
    fontWeight: '500',
  },
  predictionPrice: {
    fontSize: '20px',
    fontWeight: 'bold',
    color: '#fff',
  },
  predictionChange: {
    fontSize: '16px',
    fontWeight: '600',
  },
  changeUp: {
    color: '#ef4444',
  },
  changeDown: {
    color: '#22c55e',
  },
  changeFlat: {
    color: '#9ca3af',
  },
  resultMessage: {
    marginTop: '16px',
    padding: '12px',
    background: 'rgba(255, 255, 255, 0.05)',
    borderRadius: '8px',
    fontSize: '14px',
    color: '#9ca3af',
  },
  statsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
    gap: '12px',
    marginTop: '20px',
  },
  statItem: {
    padding: '16px',
    borderRadius: '10px',
    background: 'rgba(255, 255, 255, 0.03)',
    border: '1px solid rgba(255, 255, 255, 0.08)',
    textAlign: 'center' as const,
  },
  statValue: {
    fontSize: '24px',
    fontWeight: 'bold',
    color: '#fbbf24',
    marginBottom: '4px',
  },
  statLabel: {
    fontSize: '12px',
    color: '#9ca3af',
  },
};

interface LSTMNewPredictionPageProps {
  onBackToMain?: () => void;
}

const LSTMNewPredictionPage: React.FC<LSTMNewPredictionPageProps> = ({
  onBackToMain,
}) => {
  // 预测请求状态
  const [predictionRequest, setPredictionRequest] =
    useState<LSTMPredictionRequest>({
      stock_code: '',
      period: 'daily',
      horizons: '1,2,3',
      model_version: 'latest',
    });

  // 训练请求状态
  const [trainingRequest, setTrainingRequest] = useState<LSTMTrainingRequest>({
    stock_code: '',
    stock_name: '',
    period: 'daily',
    epochs: 50,
    batch_size: 32,
    sequence_length: 60,
    use_cache: true,
  });

  // 回测请求状态
  const [backtestRequest, setBacktestRequest] = useState<LSTMBacktestRequest>({
    stock_code: '',
    initial_balance: 100000,
  });

  // 预测结果状态
  const [predictionResult, setPredictionResult] =
    useState<LSTMPredictionResult | null>(null);

  // 训练结果状态
  const [trainingResult, setTrainingResult] =
    useState<LSTMTrainingResult | null>(null);

  // 回测结果状态
  const [backtestResult, setBacktestResult] =
    useState<LSTMBacktestResult | null>(null);

  // 评估结果状态
  const [evaluationResult, setEvaluationResult] =
    useState<LSTMEvaluationResponse | null>(null);

  // 加载状态
  const [isPredicting, setIsPredicting] = useState(false);
  const [isTraining, setIsTraining] = useState(false);
  const [isBacktesting, setIsBacktesting] = useState(false);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 标签页状态
  const [activeTab, setActiveTab] = useState<
    'predict' | 'train' | 'evaluate' | 'backtest'
  >('predict');

  // 周期选项
  const periodOptions = [
    { value: 'daily', label: '日线' },
    { value: 'weekly', label: '周线' },
    { value: 'monthly', label: '月线' },
  ];

  // 处理预测
  const handlePredict = useCallback(async () => {
    if (!predictionRequest.stock_code.trim()) {
      setError('请输入股票代码');
      return;
    }

    setIsPredicting(true);
    setError(null);

    try {
      const response = await lstmNewService.getPrediction(predictionRequest);

      if (response.success && response.data) {
        setPredictionResult(response.data);
        console.log('✅ 预测成功:', response.data);
      } else {
        const errorMsg =
          typeof response.error === 'string'
            ? response.error
            : response.error?.message;
        setError(errorMsg || '预测失败');
      }
    } catch (err: any) {
      console.error('❌ 预测失败:', err);
      setError(err.message || '预测失败，请重试');
    } finally {
      setIsPredicting(false);
    }
  }, [predictionRequest]);

  // 处理训练
  const handleTrain = useCallback(async () => {
    if (!trainingRequest.stock_code.trim()) {
      setError('请输入股票代码');
      return;
    }

    setIsTraining(true);
    setError(null);

    try {
      const response = await lstmNewService.startTraining(trainingRequest);

      if (response.success && response.data) {
        setTrainingResult(response.data);
        console.log('✅ 训练成功:', response.data);
      } else {
        const errorMsg =
          typeof response.error === 'string'
            ? response.error
            : response.error?.message;
        setError(errorMsg || '训练失败');
      }
    } catch (err: any) {
      console.error('❌ 训练失败:', err);
      setError(err.message || '训练失败，请重试');
    } finally {
      setIsTraining(false);
    }
  }, [trainingRequest]);

  // 处理回测
  const handleBacktest = useCallback(async () => {
    if (!backtestRequest.stock_code.trim()) {
      setError('请输入股票代码');
      return;
    }

    setIsBacktesting(true);
    setError(null);

    try {
      const response = await lstmNewService.runBacktest(backtestRequest);

      if (response.success && response.data) {
        setBacktestResult(response.data);
        console.log('✅ 回测成功:', response.data);
      } else {
        const errorMsg =
          typeof response.error === 'string'
            ? response.error
            : response.error?.message;
        setError(errorMsg || '回测失败');
      }
    } catch (err: any) {
      console.error('❌ 回测失败:', err);
      setError(err.message || '回测失败，请重试');
    } finally {
      setIsBacktesting(false);
    }
  }, [backtestRequest]);

  // 格式化价格
  const formatPrice = (price: number): string => {
    return price.toFixed(2);
  };

  // 格式化涨跌幅
  const formatPercent = (percent: number): string => {
    const sign = percent >= 0 ? '+' : '';
    return `${sign}${(percent * 100).toFixed(2)}%`;
  };

  // 获取涨跌幅颜色样式
  const getChangeStyle = (change: number): React.CSSProperties => {
    if (change > 0) return { ...styles.predictionChange, ...styles.changeUp };
    if (change < 0) return { ...styles.predictionChange, ...styles.changeDown };
    return { ...styles.predictionChange, ...styles.changeFlat };
  };

  // 格式化数字
  const formatNumber = (num: number, decimals: number = 2): string => {
    return num.toFixed(decimals);
  };

  return (
    <V4PageWrapper
      title='LSTM 新系统预测'
      subtitle='基于 LSTM 专家系统 v2.0 的智能预测平台'
      showParticles={true}
      particleCount={35}
      backgroundColor='main'
    >
      {/* 页面头部控制栏 */}
      <div className='v4-page-controls'>
        {/* 标签页导航 */}
        <div className='v4-tab-navigation'>
          <button
            className={`v4-tab-button ${activeTab === 'predict' ? 'active' : ''}`}
            onClick={() => setActiveTab('predict')}
          >
            🔮 预测
          </button>
          <button
            className={`v4-tab-button ${activeTab === 'train' ? 'active' : ''}`}
            onClick={() => setActiveTab('train')}
          >
            🎓 训练
          </button>
          <button
            className={`v4-tab-button ${activeTab === 'evaluate' ? 'active' : ''}`}
            onClick={() => setActiveTab('evaluate')}
          >
            📊 评估
          </button>
          <button
            className={`v4-tab-button ${activeTab === 'backtest' ? 'active' : ''}`}
            onClick={() => setActiveTab('backtest')}
          >
            📈 回测
          </button>
        </div>

        {/* 返回按钮 */}
        <div className='v4-action-buttons'>
          <button className='v4-back-btn' onClick={onBackToMain} type='button'>
            ← 返回主页
          </button>
        </div>
      </div>

      {/* 预测标签页 */}
      {activeTab === 'predict' && (
        <div className='v4-tab-content active'>
          <HolographicCard className='v4-form-card'>
            <h3 className='v4-card-title'>📈 LSTM 单股预测</h3>

            {error && (
              <div className='v4-error-banner v4-glass-orange'>
                <span className='v4-error-icon'>⚠️</span>
                <span>{error}</span>
              </div>
            )}

            <div className='v4-form-grid'>
              <div className='v4-form-group'>
                <label className='v4-form-label'>股票代码 *</label>
                <input
                  type='text'
                  className='v4-form-input'
                  placeholder='例如：000001'
                  value={predictionRequest.stock_code}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      stock_code: e.target.value,
                    })
                  }
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>数据周期</label>
                <select
                  className='v4-form-select'
                  value={predictionRequest.period}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      period: e.target.value as 'daily' | 'weekly' | 'monthly',
                    })
                  }
                >
                  {periodOptions.map(opt => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>预测 horizon（天）</label>
                <input
                  type='text'
                  className='v4-form-input'
                  placeholder='1,2,3'
                  value={predictionRequest.horizons}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      horizons: e.target.value,
                    })
                  }
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>模型版本</label>
                <input
                  type='text'
                  className='v4-form-input'
                  placeholder='latest'
                  value={predictionRequest.model_version || ''}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      model_version: e.target.value,
                    })
                  }
                />
              </div>
            </div>

            <div className='v4-form-actions'>
              <button
                className='v4-predict-btn v4-glow-green'
                onClick={handlePredict}
                disabled={isPredicting || !predictionRequest.stock_code.trim()}
              >
                {isPredicting ? '🔄 预测中...' : '🚀 开始预测'}
              </button>
            </div>
          </HolographicCard>

          {predictionResult && (
            <HolographicCard>
              <h3 className='v4-card-title'>
                📊 预测结果 - {predictionResult.stock_name} (
                {predictionResult.stock_code})
              </h3>

              <div style={styles.resultMeta}>
                <span style={styles.metaItem}>
                  📌 模型版本：{predictionResult.model_version}
                </span>
                <span style={styles.metaItem}>
                  🕐 预测时间：
                  {new Date(predictionResult.prediction_time).toLocaleString(
                    'zh-CN'
                  )}
                </span>
              </div>

              <div style={styles.predictionGrid}>
                {predictionResult.predictions.map(pred => (
                  <div
                    key={pred.horizon}
                    style={{
                      ...styles.predictionItem,
                      border: '1px solid rgba(0, 191, 255, 0.3)',
                    }}
                  >
                    <div style={styles.predictionHeader}>
                      <span style={styles.predictionDay}>
                        第 {pred.horizon} 天
                      </span>
                      <span style={styles.predictionPrice}>
                        ¥{formatPrice(pred.predicted_price)}
                      </span>
                    </div>
                    {pred.change_percent !== undefined && (
                      <div style={getChangeStyle(pred.change_percent)}>
                        {formatPercent(pred.change_percent)}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </HolographicCard>
          )}
        </div>
      )}

      {/* 训练标签页 */}
      {activeTab === 'train' && (
        <div className='v4-tab-content active'>
          <HolographicCard className='v4-form-card'>
            <h3 className='v4-card-title'>🎓 LSTM 模型训练</h3>

            {error && (
              <div className='v4-error-banner v4-glass-orange'>
                <span className='v4-error-icon'>⚠️</span>
                <span>{error}</span>
              </div>
            )}

            <div className='v4-form-grid'>
              <div className='v4-form-group'>
                <label className='v4-form-label'>股票代码 *</label>
                <input
                  type='text'
                  className='v4-form-input'
                  placeholder='例如：000001'
                  value={trainingRequest.stock_code}
                  onChange={e =>
                    setTrainingRequest({
                      ...trainingRequest,
                      stock_code: e.target.value,
                    })
                  }
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>股票名称</label>
                <input
                  type='text'
                  className='v4-form-input'
                  placeholder='例如：平安银行'
                  value={trainingRequest.stock_name || ''}
                  onChange={e =>
                    setTrainingRequest({
                      ...trainingRequest,
                      stock_name: e.target.value,
                    })
                  }
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>数据周期</label>
                <select
                  className='v4-form-select'
                  value={trainingRequest.period}
                  onChange={e =>
                    setTrainingRequest({
                      ...trainingRequest,
                      period: e.target.value as 'daily' | 'weekly' | 'monthly',
                    })
                  }
                >
                  {periodOptions.map(opt => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>训练轮数 (Epochs)</label>
                <input
                  type='number'
                  className='v4-form-input'
                  placeholder='50'
                  value={trainingRequest.epochs}
                  onChange={e =>
                    setTrainingRequest({
                      ...trainingRequest,
                      epochs: Number(e.target.value),
                    })
                  }
                  min={10}
                  max={200}
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>批次大小 (Batch Size)</label>
                <input
                  type='number'
                  className='v4-form-input'
                  placeholder='32'
                  value={trainingRequest.batch_size}
                  onChange={e =>
                    setTrainingRequest({
                      ...trainingRequest,
                      batch_size: Number(e.target.value),
                    })
                  }
                  min={8}
                  max={128}
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>序列长度</label>
                <input
                  type='number'
                  className='v4-form-input'
                  placeholder='60'
                  value={trainingRequest.sequence_length}
                  onChange={e =>
                    setTrainingRequest({
                      ...trainingRequest,
                      sequence_length: Number(e.target.value),
                    })
                  }
                  min={10}
                  max={250}
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>使用缓存</label>
                <div className='v4-checkbox-group'>
                  <label className='v4-checkbox-label'>
                    <input
                      type='checkbox'
                      checked={trainingRequest.use_cache}
                      onChange={e =>
                        setTrainingRequest({
                          ...trainingRequest,
                          use_cache: e.target.checked,
                        })
                      }
                    />
                    <span>使用缓存数据加速训练</span>
                  </label>
                </div>
              </div>
            </div>

            <div className='v4-form-actions'>
              <button
                className='v4-predict-btn v4-glow-blue'
                onClick={handleTrain}
                disabled={isTraining || !trainingRequest.stock_code.trim()}
              >
                {isTraining ? '🔄 训练中...' : '🎯 开始训练'}
              </button>
            </div>
          </HolographicCard>

          {trainingResult && (
            <HolographicCard>
              <h3 className='v4-card-title'>
                ✅ 训练完成 - {trainingResult.stock_name} (
                {trainingResult.stock_code})
              </h3>

              <div style={styles.resultMeta}>
                <span style={styles.metaItem}>
                  📌 模型版本：{trainingResult.version}
                </span>
                <span style={styles.metaItem}>
                  ⚡ 训练时间：
                  {(trainingResult.training_time / 1000).toFixed(2)}秒
                </span>
                <span style={styles.metaItem}>
                  📊 完成轮数：{trainingResult.epochs_completed}
                </span>
              </div>

              <div style={styles.statsGrid}>
                {trainingResult.rmse && (
                  <div style={styles.statItem}>
                    <div style={styles.statValue}>
                      {formatNumber(trainingResult.rmse, 4)}
                    </div>
                    <div style={styles.statLabel}>RMSE</div>
                  </div>
                )}
                {trainingResult.mae && (
                  <div style={styles.statItem}>
                    <div style={styles.statValue}>
                      {formatNumber(trainingResult.mae, 4)}
                    </div>
                    <div style={styles.statLabel}>MAE</div>
                  </div>
                )}
                {trainingResult.direction_accuracy && (
                  <div style={styles.statItem}>
                    <div style={styles.statValue}>
                      {(trainingResult.direction_accuracy * 100).toFixed(1)}%
                    </div>
                    <div style={styles.statLabel}>方向准确率</div>
                  </div>
                )}
              </div>

              {trainingResult.message && (
                <div style={styles.resultMessage}>{trainingResult.message}</div>
              )}
            </HolographicCard>
          )}
        </div>
      )}

      {/* 评估标签页 */}
      {activeTab === 'evaluate' && (
        <div className='v4-tab-content active'>
          <HolographicCard>
            <h3 className='v4-card-title'>📊 模型评估</h3>
            <p style={{ color: '#9ca3af', marginTop: '8px' }}>
              选择股票和模型版本进行性能评估
            </p>
            <div style={{ marginTop: '24px', textAlign: 'center' }}>
              <button
                className='v4-predict-btn v4-glow-purple'
                disabled={true}
                style={{ opacity: 0.6, cursor: 'not-allowed' }}
              >
                🔧 功能开发中...
              </button>
            </div>
          </HolographicCard>
        </div>
      )}

      {/* 回测标签页 */}
      {activeTab === 'backtest' && (
        <div className='v4-tab-content active'>
          <HolographicCard className='v4-form-card'>
            <h3 className='v4-card-title'>📈 策略回测</h3>

            {error && (
              <div className='v4-error-banner v4-glass-orange'>
                <span className='v4-error-icon'>⚠️</span>
                <span>{error}</span>
              </div>
            )}

            <div className='v4-form-grid'>
              <div className='v4-form-group'>
                <label className='v4-form-label'>股票代码 *</label>
                <input
                  type='text'
                  className='v4-form-input'
                  placeholder='例如：000001'
                  value={backtestRequest.stock_code}
                  onChange={e =>
                    setBacktestRequest({
                      ...backtestRequest,
                      stock_code: e.target.value,
                    })
                  }
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>初始资金</label>
                <input
                  type='number'
                  className='v4-form-input'
                  placeholder='100000'
                  value={backtestRequest.initial_balance}
                  onChange={e =>
                    setBacktestRequest({
                      ...backtestRequest,
                      initial_balance: Number(e.target.value),
                    })
                  }
                />
              </div>
            </div>

            <div className='v4-form-actions'>
              <button
                className='v4-predict-btn v4-glow-yellow'
                onClick={handleBacktest}
                disabled={isBacktesting || !backtestRequest.stock_code.trim()}
              >
                {isBacktesting ? '🔄 回测中...' : '📊 运行回测'}
              </button>
            </div>
          </HolographicCard>

          {backtestResult && (
            <HolographicCard>
              <h3 className='v4-card-title'>
                ✅ 回测完成 - {backtestResult.stock_code}
              </h3>

              <div style={styles.resultMeta}>
                <span style={styles.metaItem}>
                  📌 模型版本：{backtestResult.model_version}
                </span>
              </div>

              <div style={styles.statsGrid}>
                <div style={styles.statItem}>
                  <div style={styles.statValue}>
                    ¥
                    {formatNumber(
                      backtestResult.backtest_result.final_balance,
                      0
                    )}
                  </div>
                  <div style={styles.statLabel}>最终余额</div>
                </div>
                <div style={styles.statItem}>
                  <div
                    style={{
                      ...styles.statValue,
                      color:
                        backtestResult.backtest_result.total_return >= 0
                          ? '#ef4444'
                          : '#22c55e',
                    }}
                  >
                    {(
                      backtestResult.backtest_result.total_return * 100
                    ).toFixed(2)}
                    %
                  </div>
                  <div style={styles.statLabel}>总收益率</div>
                </div>
                <div style={styles.statItem}>
                  <div style={styles.statValue}>
                    {formatNumber(
                      backtestResult.backtest_result.sharpe_ratio,
                      2
                    )}
                  </div>
                  <div style={styles.statLabel}>夏普比率</div>
                </div>
                <div style={styles.statItem}>
                  <div style={styles.statValue}>
                    {(
                      backtestResult.backtest_result.max_drawdown * 100
                    ).toFixed(2)}
                    %
                  </div>
                  <div style={styles.statLabel}>最大回撤</div>
                </div>
                <div style={styles.statItem}>
                  <div style={styles.statValue}>
                    {backtestResult.backtest_result.num_trades}
                  </div>
                  <div style={styles.statLabel}>交易次数</div>
                </div>
                <div style={styles.statItem}>
                  <div style={styles.statValue}>
                    {(backtestResult.backtest_result.win_rate * 100).toFixed(1)}
                    %
                  </div>
                  <div style={styles.statLabel}>胜率</div>
                </div>
              </div>
            </HolographicCard>
          )}
        </div>
      )}
    </V4PageWrapper>
  );
};

export default LSTMNewPredictionPage;
