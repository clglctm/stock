/**
 * KNN 新系统预测页面
 * ===================
 *
 * 基于 KNN v3.0 新系统的单股预测功能
 *
 * 作者：股票分析大师团队
 * 版本：v4.0
 * 创建时间：2026-04-03
 */

import React, { useState, useCallback } from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import knnNewService from '../services/knnNewService';
import type {
  KNNPredictionRequest,
  KNNPredictionResult,
  KNNTrainingRequest,
  KNNTrainingResult,
} from '../types/knnNew';
import type { ApiResponse } from '../types/api.types';
import './KNNPredictionPage.css';
import '../styles/v4-shared.css';

interface KNNNewPredictionPageProps {
  onBackToMain?: () => void;
}

const KNNNewPredictionPage: React.FC<KNNNewPredictionPageProps> = ({
  onBackToMain,
}) => {
  // 预测请求状态
  const [predictionRequest, setPredictionRequest] =
    useState<KNNPredictionRequest>({
      stock_code: '',
      stock_name: '',
      prediction_days: 3,
      model_type: 'auto',
      use_gpu: false,
      use_cache: true,
      profile: 'balanced',
    });

  // 训练请求状态
  const [trainingRequest, setTrainingRequest] = useState<KNNTrainingRequest>({
    stock_code: '',
    stock_name: '',
    period: 'daily',
    k_value: 5,
    use_gpu: false,
  });

  // 预测结果状态
  const [predictionResult, setPredictionResult] =
    useState<KNNPredictionResult | null>(null);

  // 训练结果状态
  const [trainingResult, setTrainingResult] =
    useState<KNNTrainingResult | null>(null);

  // 加载状态
  const [isPredicting, setIsPredicting] = useState(false);
  const [isTraining, setIsTraining] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 标签页状态
  const [activeTab, setActiveTab] = useState<'predict' | 'train'>('predict');

  // 模型类型选项
  const modelTypeOptions = [
    { value: 'auto', label: '自动选择' },
    { value: 'base_knn', label: '基础 KNN' },
    { value: 'faiss_knn', label: 'FAISS KNN' },
    { value: 'mahalanobis_knn', label: '马氏距离 KNN' },
    { value: 'lightweight_knn', label: '轻量级 KNN' },
  ];

  // 预测 Profile 选项
  const profileOptions = [
    { value: 'performance', label: '性能优先' },
    { value: 'balanced', label: '平衡模式' },
    { value: 'accuracy', label: '精度优先' },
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
      const response = await knnNewService.getPrediction(predictionRequest);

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
      const response = await knnNewService.startTraining(trainingRequest);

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

  // 格式化价格
  const formatPrice = (price: number): string => {
    return price.toFixed(2);
  };

  // 格式化涨跌幅
  const formatPercent = (percent: number): string => {
    const sign = percent >= 0 ? '+' : '';
    return `${sign}${(percent * 100).toFixed(2)}%`;
  };

  // 获取涨跌幅颜色类
  const getChangeClass = (change: number): string => {
    if (change > 0) return 'v4-change-up';
    if (change < 0) return 'v4-change-down';
    return 'v4-change-flat';
  };

  return (
    <V4PageWrapper
      title='KNN 新系统预测'
      subtitle='基于 KNN v3.0 架构的智能预测系统'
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
            🔮 单股预测
          </button>
          <button
            className={`v4-tab-button ${activeTab === 'train' ? 'active' : ''}`}
            onClick={() => setActiveTab('train')}
          >
            🎓 模型训练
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
            <h3 className='v4-card-title'>📈 单股预测配置</h3>

            {/* 错误提示 */}
            {error && (
              <div className='v4-error-banner v4-glass-orange'>
                <span className='v4-error-icon'>⚠️</span>
                <span>{error}</span>
              </div>
            )}

            {/* 表单 */}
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
                <label className='v4-form-label'>股票名称</label>
                <input
                  type='text'
                  className='v4-form-input'
                  placeholder='例如：平安银行'
                  value={predictionRequest.stock_name || ''}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      stock_name: e.target.value,
                    })
                  }
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>预测天数</label>
                <select
                  className='v4-form-select'
                  value={predictionRequest.prediction_days}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      prediction_days: Number(e.target.value),
                    })
                  }
                >
                  <option value={1}>1 天</option>
                  <option value={3}>3 天</option>
                  <option value={5}>5 天</option>
                </select>
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>模型类型</label>
                <select
                  className='v4-form-select'
                  value={predictionRequest.model_type}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      model_type: e.target.value as any,
                    })
                  }
                >
                  {modelTypeOptions.map(opt => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>性能配置</label>
                <select
                  className='v4-form-select'
                  value={predictionRequest.profile}
                  onChange={e =>
                    setPredictionRequest({
                      ...predictionRequest,
                      profile: e.target.value as any,
                    })
                  }
                >
                  {profileOptions.map(opt => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>GPU 加速</label>
                <div className='v4-checkbox-group'>
                  <label className='v4-checkbox-label'>
                    <input
                      type='checkbox'
                      checked={predictionRequest.use_gpu}
                      onChange={e =>
                        setPredictionRequest({
                          ...predictionRequest,
                          use_gpu: e.target.checked,
                        })
                      }
                    />
                    <span>启用 GPU 加速（如有可用设备）</span>
                  </label>
                </div>
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>缓存优化</label>
                <div className='v4-checkbox-group'>
                  <label className='v4-checkbox-label'>
                    <input
                      type='checkbox'
                      checked={predictionRequest.use_cache}
                      onChange={e =>
                        setPredictionRequest({
                          ...predictionRequest,
                          use_cache: e.target.checked,
                        })
                      }
                    />
                    <span>使用缓存加速（5 分钟内相同请求直接返回）</span>
                  </label>
                </div>
              </div>
            </div>

            {/* 操作按钮 */}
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

          {/* 预测结果展示 */}
          {predictionResult && (
            <HolographicCard className='v4-result-card'>
              <h3 className='v4-card-title'>
                📊 预测结果 - {predictionResult.stock_name} (
                {predictionResult.stock_code})
              </h3>

              <div className='v4-result-meta'>
                <span className='v4-meta-item'>
                  📌 模型类型：{predictionResult.model_type}
                </span>
                <span className='v4-meta-item'>
                  ⚡ 执行时间：
                  {(predictionResult.execution_time_ms / 1000).toFixed(2)}秒
                </span>
                <span className='v4-meta-item'>
                  💾 缓存：{predictionResult.use_cache ? '命中' : '未命中'}
                </span>
              </div>

              <div className='v4-prediction-grid'>
                {predictionResult.predictions.map((pred, index) => (
                  <div
                    key={pred.day}
                    className={`v4-prediction-item ${getChangeClass(pred.change_percent)}`}
                  >
                    <div className='v4-prediction-header'>
                      <span className='v4-prediction-day'>
                        第 {pred.day} 天
                      </span>
                      <span className='v4-prediction-price'>
                        ¥{formatPrice(pred.price)}
                      </span>
                    </div>
                    <div className='v4-prediction-change'>
                      {formatPercent(pred.change_percent)}
                    </div>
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
            <h3 className='v4-card-title'>🎓 模型训练配置</h3>

            {/* 错误提示 */}
            {error && (
              <div className='v4-error-banner v4-glass-orange'>
                <span className='v4-error-icon'>⚠️</span>
                <span>{error}</span>
              </div>
            )}

            {/* 表单 */}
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
                      period: e.target.value,
                    })
                  }
                >
                  <option value='daily'>日线</option>
                  <option value='weekly'>周线</option>
                  <option value='monthly'>月线</option>
                </select>
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>K 值</label>
                <input
                  type='number'
                  className='v4-form-input'
                  placeholder='5'
                  value={trainingRequest.k_value}
                  onChange={e =>
                    setTrainingRequest({
                      ...trainingRequest,
                      k_value: Number(e.target.value),
                    })
                  }
                  min={3}
                  max={20}
                />
              </div>

              <div className='v4-form-group'>
                <label className='v4-form-label'>GPU 加速</label>
                <div className='v4-checkbox-group'>
                  <label className='v4-checkbox-label'>
                    <input
                      type='checkbox'
                      checked={trainingRequest.use_gpu}
                      onChange={e =>
                        setTrainingRequest({
                          ...trainingRequest,
                          use_gpu: e.target.checked,
                        })
                      }
                    />
                    <span>启用 GPU 加速（如有可用设备）</span>
                  </label>
                </div>
              </div>
            </div>

            {/* 操作按钮 */}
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

          {/* 训练结果展示 */}
          {trainingResult && (
            <HolographicCard className='v4-result-card'>
              <h3 className='v4-card-title'>
                ✅ 训练完成 - {trainingResult.stock_name} (
                {trainingResult.stock_code})
              </h3>

              <div className='v4-result-meta'>
                <span className='v4-meta-item'>
                  📌 K 值：{trainingResult.k_value}
                </span>
                <span className='v4-meta-item'>
                  📊 准确率：{(trainingResult.accuracy * 100).toFixed(2)}%
                </span>
                <span className='v4-meta-item'>
                  ⚡ 训练时间：
                  {(trainingResult.training_time_ms / 1000).toFixed(2)}秒
                </span>
              </div>

              {trainingResult.message && (
                <div className='v4-result-message'>
                  {trainingResult.message}
                </div>
              )}
            </HolographicCard>
          )}
        </div>
      )}
    </V4PageWrapper>
  );
};

export default KNNNewPredictionPage;
