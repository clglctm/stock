/**
 * 集成预测面板组件（v3.0）
 * 展示4个模型的集成预测结果
 */

import React, { useState } from 'react';
import knnEnhancedService, { EnsemblePredictionResponse } from '../../services/knnEnhancedService';
import ModelContributionChart from '../charts/ModelContributionChart';
import ConsistencyIndicator from './ConsistencyIndicator';
import { chartDataService } from '../../services/chartDataService';

/**
 * 根据当前价格和涨跌幅百分比计算预测价格
 */
const calculatePredictedPrice = (currentPrice: number, changePercent: number): number => {
  if (!currentPrice || typeof currentPrice !== 'number' || isNaN(currentPrice)) {
    return 0;
  }
  if (typeof changePercent !== 'number' || isNaN(changePercent)) {
    return currentPrice;
  }
  return currentPrice * (1 + changePercent / 100);
};

const EnsemblePredictionPanel: React.FC = () => {
  const [stockCode, setStockCode] = useState('');
  const [stockName, setStockName] = useState('');
  const [predictionDays, setPredictionDays] = useState(3);
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<EnsemblePredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleStockCodeEnter = async (e: React.KeyboardEvent<HTMLInputElement>) => {
    // 检测是否为 Enter 键
    if (e.key !== 'Enter') {
      return;
    }

    // 验证股票代码
    const trimmedCode = stockCode.trim();
    if (!trimmedCode) {
      setError('请输入股票代码');
      return;
    }

    // 清除错误信息
    setError(null);

    // 根据股票代码查询股票名称（总是查询，无论名称框是否有值）
    let finalStockName = '';
    try {
      const stockInfo = await chartDataService.getStockInfo(trimmedCode);
      if (stockInfo?.stock_info?.stock_name) {
        finalStockName = stockInfo.stock_info.stock_name;
      }
    } catch (err) {
      console.log('获取股票名称失败，使用空名称继续预测:', err);
      // 查询失败不阻塞预测流程，使用空字符串
    }

    // 使用查询到的代码和名称直接执行预测
    executePredictionWithParams(trimmedCode, finalStockName);
  };

  const handleStockNameEnter = async (e: React.KeyboardEvent<HTMLInputElement>) => {
    // 检测是否为 Enter 键
    if (e.key !== 'Enter') {
      return;
    }

    // 验证股票名称
    const trimmedName = stockName.trim();
    if (!trimmedName) {
      setError('请输入股票名称');
      return;
    }

    console.log('[handleStockNameEnter] 开始处理股票名称:', trimmedName);

    // 清除错误信息
    setError(null);

    // 通过股票名称查询股票代码
    try {
      console.log('[handleStockNameEnter] 查询股票代码...');
      const result = await chartDataService.getStockCodeByName(trimmedName);
      console.log('[handleStockNameEnter] 查询结果:', JSON.stringify(result, null, 2));
      
      if (result?.success && result?.stock_code) {
        const finalStockCode = result.stock_code;
        const finalStockName = result.stock_name || trimmedName;
        
        console.log('[handleStockNameEnter] 准备执行预测:', JSON.stringify({
          code: finalStockCode,
          name: finalStockName,
          codeType: typeof finalStockCode,
          nameType: typeof finalStockName
        }, null, 2));
        
        // 使用查询到的代码和标准化名称直接执行预测
        executePredictionWithParams(finalStockCode, finalStockName);
      } else {
        setError('未找到该股票');
      }
    } catch (err: any) {
      console.error('[handleStockNameEnter] 查询股票代码失败:', err);
      setError(err.message || '未找到该股票，请检查股票名称');
    }
  };

  const handlePredict = async () => {
    if (!stockCode.trim()) {
      setError('请输入股票代码');
      return;
    }

    setIsLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await knnEnhancedService.createEnsemblePrediction({
        stock_code: stockCode,
        stock_name: stockName || undefined,
        prediction_days: predictionDays,
        use_feature_selection: true,
        n_features: 40
      });
      
      setResult(response);
    } catch (err: any) {
      setError(err.message || '预测失败');
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * 使用指定的股票代码和名称执行预测
   * 不依赖state，直接使用参数值
   */
  const executePredictionWithParams = async (code: string, name: string) => {
    console.log('[executePredictionWithParams] 开始执行预测:', JSON.stringify({
      code,
      name,
      predictionDays,
      codeType: typeof code,
      nameType: typeof name,
      codeLength: code?.length,
      nameLength: name?.length
    }, null, 2));

    // 验证股票代码
    if (!code || !code.trim()) {
      console.error('[executePredictionWithParams] 股票代码为空');
      setError('股票代码不能为空');
      return;
    }

    // 开始预测：设置loading状态，清除旧数据
    setIsLoading(true);
    setError(null);
    setResult(null);

    // 同步更新UI显示的股票代码和名称
    setStockCode(code);
    setStockName(name);

    try {
      const requestParams = {
        stock_code: code,
        stock_name: name || undefined,
        prediction_days: predictionDays,
        use_feature_selection: true,
        n_features: 40
      };
      
      console.log('[executePredictionWithParams] API请求参数:', JSON.stringify(requestParams, null, 2));
      
      // 使用参数中的代码和名称调用预测API
      const response = await knnEnhancedService.createEnsemblePrediction(requestParams);
      
      console.log('[executePredictionWithParams] API响应成功');
      
      // 成功：更新预测结果
      setResult(response);
    } catch (err: any) {
      console.error('[executePredictionWithParams] API调用失败:', err);
      console.error('[executePredictionWithParams] 错误详情:', JSON.stringify({
        message: err.message,
        response: err.response?.data,
        status: err.response?.status
      }, null, 2));
      // 失败：显示错误信息
      setError(err.message || '预测失败');
    } finally {
      // 完成：重置loading状态
      setIsLoading(false);
    }
  };

  const getDirectionIcon = (direction: string) => {
    const icons: Record<string, string> = {
      'strong_up': '↑↑',
      'up': '↑',
      'neutral': '→',
      'down': '↓',
      'strong_down': '↓↓'
    };
    return icons[direction] || '?';
  };

  const getDirectionColor = (direction: string) => {
    if (direction.includes('up')) return '#ff4444';
    if (direction.includes('down')) return '#00cc66';
    return '#888888';
  };

  const getDirectionText = (direction: string) => {
    const texts: Record<string, string> = {
      'strong_up': '强势上涨',
      'up': '上涨',
      'neutral': '震荡',
      'down': '下跌',
      'strong_down': '强势下跌'
    };
    return texts[direction] || direction;
  };

  return (
    <div style={{ padding: '20px' }}>
      <div style={{
        background: 'rgba(26, 35, 50, 0.6)',
        backdropFilter: 'blur(20px)',
        borderRadius: '16px',
        padding: '30px',
        border: '1px solid rgba(255, 255, 255, 0.1)'
      }}>
        <h3 style={{ 
          color: '#ffffff', 
          marginBottom: '20px',
          display: 'flex',
          alignItems: 'center',
          gap: '10px'
        }}>
          🎯 集成预测 v3.0
          <span style={{
            fontSize: '12px',
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            padding: '4px 12px',
            borderRadius: '12px',
            fontWeight: 'normal'
          }}>
            4模型集成
          </span>
        </h3>

        {/* 输入表单 */}
        <div style={{ marginBottom: '20px' }}>
          <div style={{ display: 'flex', gap: '15px', marginBottom: '15px', flexWrap: 'wrap' }}>
            <input
              type="text"
              placeholder="股票代码（如：600519）"
              value={stockCode}
              onChange={(e) => setStockCode(e.target.value)}
              onKeyDown={handleStockCodeEnter}
              style={{
                flex: '1',
                minWidth: '200px',
                padding: '12px 16px',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '8px',
                color: '#ffffff',
                fontSize: '14px'
              }}
            />
            <input
              type="text"
              placeholder="股票名称（可选）"
              value={stockName}
              onChange={(e) => setStockName(e.target.value)}
              onKeyDown={handleStockNameEnter}
              style={{
                flex: '1',
                minWidth: '200px',
                padding: '12px 16px',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '8px',
                color: '#ffffff',
                fontSize: '14px'
              }}
            />
            <select
              value={predictionDays}
              onChange={(e) => setPredictionDays(Number(e.target.value))}
              style={{
                padding: '12px 16px',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '8px',
                color: '#ffffff',
                fontSize: '14px',
                cursor: 'pointer'
              }}
            >
              <option value={1}>预测1天</option>
              <option value={2}>预测2天</option>
              <option value={3}>预测3天</option>
              <option value={7}>预测7天</option>
            </select>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
            <button
              onClick={handlePredict}
              disabled={isLoading}
              style={{
                padding: '12px 32px',
                background: isLoading 
                  ? 'rgba(102, 126, 234, 0.3)' 
                  : 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                border: 'none',
                borderRadius: '8px',
                color: '#ffffff',
                fontSize: '15px',
                fontWeight: '600',
                cursor: isLoading ? 'not-allowed' : 'pointer',
                transition: 'all 0.3s ease'
              }}
            >
              {isLoading ? '预测中...' : '开始集成预测'}
            </button>
            
            {result && (
              <div style={{
                fontSize: '15px',
                color: '#ffffff',
                fontWeight: '500'
              }}>
                当前价格：<span style={{ 
                  fontSize: '18px', 
                  fontWeight: '600',
                  color: '#00ff88'
                }}>¥{result.current_price.toFixed(2)}</span>
              </div>
            )}
          </div>
        </div>

        {/* 错误信息 */}
        {error && (
          <div style={{
            padding: '15px',
            background: 'rgba(255, 68, 68, 0.1)',
            border: '1px solid rgba(255, 68, 68, 0.3)',
            borderRadius: '8px',
            color: '#ff4444',
            marginBottom: '20px'
          }}>
            {error}
          </div>
        )}

        {/* 预测结果 */}
        {result && (
          <div style={{ marginTop: '30px' }}>
            {/* 核心预测结果 */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
              gap: '15px',
              marginBottom: '25px'
            }}>
              {/* 方向 */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.03)',
                padding: '20px',
                borderRadius: '12px',
                border: '1px solid rgba(255, 255, 255, 0.05)'
              }}>
                <div style={{ color: '#888', fontSize: '13px', marginBottom: '8px' }}>预测方向</div>
                <div style={{
                  fontSize: '28px',
                  fontWeight: '700',
                  color: getDirectionColor(result.predicted_direction),
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px'
                }}>
                  {getDirectionIcon(result.predicted_direction)}
                  <span style={{ fontSize: '18px' }}>
                    {getDirectionText(result.predicted_direction)}
                  </span>
                </div>
                <div style={{ color: '#aaa', fontSize: '13px', marginTop: '8px' }}>
                  概率: {(result.direction_probability * 100).toFixed(1)}%
                </div>
              </div>

              {/* 价格 */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.03)',
                padding: '20px',
                borderRadius: '12px',
                border: '1px solid rgba(255, 255, 255, 0.05)'
              }}>
                <div style={{ color: '#888', fontSize: '13px', marginBottom: '8px' }}>预测价格</div>
                <div style={{ fontSize: '24px', fontWeight: '700', color: '#ffffff' }}>
                  ¥{result.predicted_price.toFixed(2)}
                </div>
                <div style={{
                  color: result.predicted_change_percent >= 0 ? '#ff4444' : '#00cc66',
                  fontSize: '14px',
                  marginTop: '8px'
                }}>
                  {result.predicted_change_percent >= 0 ? '+' : ''}
                  {result.predicted_change_percent.toFixed(2)}%
                </div>
              </div>

              {/* 一致性 */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.03)',
                padding: '20px',
                borderRadius: '12px',
                border: '1px solid rgba(255, 255, 255, 0.05)'
              }}>
                <div style={{ color: '#888', fontSize: '13px', marginBottom: '8px' }}>一致性评分</div>
                <div style={{
                  fontSize: '24px',
                  fontWeight: '700',
                  color: result.consistency_score >= 0.8 ? '#00ff88' : result.consistency_score >= 0.5 ? '#ffaa00' : '#ff4444'
                }}>
                  {(result.consistency_score * 100).toFixed(0)}%
                </div>
                <div style={{ color: '#aaa', fontSize: '13px', marginTop: '8px' }}>
                  {result.consistency_score >= 0.8 ? '高度一致' : result.consistency_score >= 0.5 ? '基本一致' : '有分歧'}
                </div>
              </div>

              {/* 置信度 */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.03)',
                padding: '20px',
                borderRadius: '12px',
                border: '1px solid rgba(255, 255, 255, 0.05)'
              }}>
                <div style={{ color: '#888', fontSize: '13px', marginBottom: '8px' }}>综合置信度</div>
                <div style={{
                  fontSize: '24px',
                  fontWeight: '700',
                  color: result.confidence_score >= 0.8 ? '#00ff88' : result.confidence_score >= 0.6 ? '#ffaa00' : '#ff4444'
                }}>
                  {(result.confidence_score * 100).toFixed(0)}%
                </div>
                <div style={{ color: '#aaa', fontSize: '13px', marginTop: '8px' }}>
                  不确定性: {(result.uncertainty_score * 100).toFixed(2)}%
                </div>
              </div>
            </div>

            {/* 一致性可视化 */}
            <div style={{
              background: 'rgba(255, 255, 255, 0.03)',
              padding: '25px',
              borderRadius: '12px',
              border: '1px solid rgba(255, 255, 255, 0.05)',
              marginBottom: '20px',
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center'
            }}>
              <ConsistencyIndicator score={result.consistency_score} showLabel={true} />
            </div>

            {/* 模型贡献图表 */}
            <ModelContributionChart 
              contributions={result.model_contributions}
              weights={result.ensemble_weights}
            />

            {/* 各模型预测 */}
            <div style={{
              background: 'rgba(255, 255, 255, 0.03)',
              padding: '20px',
              borderRadius: '12px',
              border: '1px solid rgba(255, 255, 255, 0.05)',
              marginBottom: '15px',
              marginTop: '15px'
            }}>
              <h4 style={{ color: '#ffffff', marginBottom: '15px', fontSize: '15px' }}>
                📊 各模型独立预测
              </h4>
              <div style={{ display: 'flex', gap: '15px', flexWrap: 'wrap' }}>
                {Object.entries(result.individual_predictions).map(([model, prediction]) => {
                  const weight = result.ensemble_weights[model] || 0;
                  const modelNames: Record<string, string> = {
                    'knn_regressor': 'KNN回归',
                    'random_forest': 'RandomForest',
                    'xgboost': 'XGBoost'
                  };
                  // 计算该模型的预测价格
                  const predictedPrice = calculatePredictedPrice(result.current_price, prediction);
                  
                  return (
                    <div key={model} style={{
                      flex: '1',
                      minWidth: '150px',
                      background: 'rgba(255, 255, 255, 0.03)',
                      padding: '15px',
                      borderRadius: '8px'
                    }}>
                      <div style={{ color: '#aaa', fontSize: '12px', marginBottom: '8px' }}>
                        {modelNames[model] || model}
                      </div>
                      <div style={{ fontSize: '16px', fontWeight: '600', color: '#ffffff', marginBottom: '5px' }}>
                        ¥{predictedPrice.toFixed(2)}
                      </div>
                      <div style={{
                        fontSize: '14px',
                        fontWeight: '600',
                        color: prediction >= 0 ? '#ff4444' : '#00cc66',
                        marginBottom: '5px'
                      }}>
                        {prediction >= 0 ? '+' : ''}{prediction.toFixed(2)}%
                      </div>
                      <div style={{ color: '#666', fontSize: '11px' }}>
                        权重: {(weight * 100).toFixed(0)}%
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* 预测区间 */}
            <div style={{
              background: 'rgba(255, 255, 255, 0.03)',
              padding: '20px',
              borderRadius: '12px',
              border: '1px solid rgba(255, 255, 255, 0.05)',
              marginBottom: '15px'
            }}>
              <h4 style={{ color: '#ffffff', marginBottom: '10px', fontSize: '15px' }}>
                📈 95%预测区间
              </h4>
              <div style={{ color: '#aaa', fontSize: '14px' }}>
                ¥{result.prediction_interval[0].toFixed(2)} - ¥{result.prediction_interval[1].toFixed(2)}
              </div>
            </div>

            {/* 元数据 */}
            <div style={{
              display: 'flex',
              gap: '20px',
              flexWrap: 'wrap',
              fontSize: '13px',
              color: '#888',
              paddingTop: '15px',
              borderTop: '1px solid rgba(255, 255, 255, 0.05)'
            }}>
              <span>特征数: {result.feature_count}</span>
              <span>K值: {result.k_value}</span>
              <span>执行时间: {result.execution_time.toFixed(2)}秒</span>
              {/* validation disabled */}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default EnsemblePredictionPanel;

