/**
 * DQN方向预测卡片组件
 * ===================
 * 在"个股分析专家"页面中展示DQN方向预测结果
 */

import React, { useState, useCallback, useEffect, useRef } from 'react';
import { PredictionResponse } from '../../types/dqn';
import dqnService from '../../services/dqnService';
import { useWebSocketProgress } from '../../hooks/useWebSocketProgress';
import './DQNPredictionCard.css';

interface DQNPredictionCardProps {
  stockCode: string;
  stockName: string;
}

const DQNPredictionCard: React.FC<DQNPredictionCardProps> = ({
  stockCode,
  stockName,
}) => {
  const [predictionResult, setPredictionResult] = useState<PredictionResponse | null>(null);
  const [isTraining, setIsTraining] = useState<boolean>(false);
  const [trainingProgress, setTrainingProgress] = useState<number>(0);
  const [trainingStatus, setTrainingStatus] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [trainingId, setTrainingId] = useState<number | null>(null);
  const [clientId, setClientId] = useState<string>('');
  const pollingIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const checkingModelsRef = useRef<boolean>(false);
  const lastCheckedStockCodeRef = useRef<string>('');
  const pollingFailureCountRef = useRef<number>(0);
  const pollingStartTimeRef = useRef<number>(0);
  
  // 轮询配置常量
  const MAX_POLLING_FAILURES = 5; // 最大连续失败次数
  const MAX_POLLING_DURATION = 30 * 60 * 1000; // 最大轮询时长：30分钟

  // WebSocket进度监听
  const { connect, disconnect, currentProgress, isConnected } = useWebSocketProgress({
    onProgress: (data) => {
      if (data.progress !== undefined) {
        setTrainingProgress(data.progress);
      }
      if (data.message) {
        setTrainingStatus(data.message);
      }
      if (data.stage === 'completed') {
        handleTrainingComplete();
      } else if (data.stage === 'failed') {
        setIsTraining(false);
        setError(data.message || '训练失败');
      }
    },
    onComplete: () => {
      handleTrainingComplete();
    },
    onError: (errorMsg) => {
      console.error('WebSocket错误:', errorMsg);
      // WebSocket错误不影响训练，继续轮询
    },
  });

  // 生成客户端ID
  const generateClientId = useCallback(() => {
    return `client_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }, []);

  // 训练完成后自动预测
  const handleTrainingComplete = useCallback(async () => {
    try {
      setIsTraining(false);
      setTrainingProgress(100);
      setTrainingStatus('训练完成，正在预测...');
      
      // 清理轮询
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }

      try {
        // 调用预测API
        const predictResponse = await dqnService.predictAction({
          stock_code: stockCode,
          model_version: undefined, // 使用最新版本
        });

        if (predictResponse.success && predictResponse.data) {
          setPredictionResult(predictResponse.data);
          setTrainingStatus('');
          setError(null);
        } else {
          setError(typeof predictResponse.error === 'string' ? (predictResponse.error || '预测失败') : (predictResponse.error?.message || '预测失败'));
        }
      } catch (err) {
        console.error('预测失败:', err);
        const errorMessage = err instanceof Error ? err.message : '预测失败';
        setError(errorMessage);
      }
    } catch (err) {
      // 捕获所有可能的错误，防止页面刷新
      console.error('训练完成处理异常:', err);
      setIsTraining(false);
      setError('训练完成处理失败，请重试');
    }
  }, [stockCode]);

  // 轮询训练状态（WebSocket备用方案）
  const pollTrainingStatus = useCallback(async (modelVersionId: number) => {
    try {
      const response = await dqnService.getTrainingStatus(modelVersionId);
      
      // 处理 API 调用失败的情况
      if (!response.success) {
        pollingFailureCountRef.current += 1;
        const errorMsg = response.error || '查询训练状态失败';
        console.error(`查询训练状态失败 (${pollingFailureCountRef.current}/${MAX_POLLING_FAILURES}):`, errorMsg);
        
        // 如果连续失败次数超过阈值，停止轮询并显示错误
        if (pollingFailureCountRef.current >= MAX_POLLING_FAILURES) {
          setError(`查询训练状态连续失败 ${MAX_POLLING_FAILURES} 次: ${errorMsg}`);
          setIsTraining(false);
          
          if (pollingIntervalRef.current) {
            clearInterval(pollingIntervalRef.current);
            pollingIntervalRef.current = null;
          }
          return;
        }
        
        // 未超过阈值，继续轮询
        return;
      }
      
      // 处理响应数据为空的情况
      if (!response.data) {
        console.warn('训练状态响应数据为空');
        return; // 继续轮询，不设置错误
      }
      
      // 成功获取状态，重置失败计数
      pollingFailureCountRef.current = 0;
      
      const status = response.data.status;
      const statusMessages: Record<string, string> = {
        'training': '训练中',
        'completed': '已完成',
        'failed': '失败'
      };
      
      setTrainingStatus(`训练状态: ${statusMessages[status] || status}`);
      
      if (status === 'completed') {
        handleTrainingComplete();
      } else if (status === 'failed') {
        setIsTraining(false);
        
        // 尝试获取更详细的错误信息
        const errorMessage = (response.data as any).error_message || 
                            (response.data as any).message || 
                            '训练失败，请查看后端日志获取详细信息';
        
        setError(`训练失败: ${errorMessage}`);
        
        if (pollingIntervalRef.current) {
          clearInterval(pollingIntervalRef.current);
          pollingIntervalRef.current = null;
        }
      }
      // status === 'training' 时继续轮询，不做任何操作
    } catch (err) {
      pollingFailureCountRef.current += 1;
      console.error(`查询训练状态异常 (${pollingFailureCountRef.current}/${MAX_POLLING_FAILURES}):`, err);
      
      if (pollingFailureCountRef.current >= MAX_POLLING_FAILURES) {
        const errorMessage = err instanceof Error ? err.message : '查询训练状态时发生异常';
        setError(`查询训练状态连续失败 ${MAX_POLLING_FAILURES} 次: ${errorMessage}`);
        setIsTraining(false);
        
        if (pollingIntervalRef.current) {
          clearInterval(pollingIntervalRef.current);
          pollingIntervalRef.current = null;
        }
      }
    }
  }, [handleTrainingComplete]);

  // 启动训练和预测
  const handleStartPrediction = useCallback(async (e?: React.MouseEvent<HTMLButtonElement>) => {
    // 阻止默认行为和事件冒泡，防止表单提交或页面刷新
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }

    // 防止重复点击
    if (isTraining) {
      return;
    }

    if (!stockCode || !stockName) {
      setError('股票代码或名称不能为空');
      return;
    }

    setIsTraining(true);
    setError(null);
    setPredictionResult(null);
    setTrainingProgress(0);
    setTrainingStatus('正在清除旧数据...');

    try {
      // 先清除该股票的所有旧数据（模型、信号、配置）
      console.log('开始清除旧数据:', stockCode);
      const cleanupResponse = await dqnService.clearAllData(stockCode);
      
      if (cleanupResponse.success) {
        console.log('清除旧数据成功:', cleanupResponse.data);
      } else {
        // 清除失败不影响训练，只记录警告
        console.warn('清除旧数据失败，继续训练:', cleanupResponse.error);
      }

      setTrainingStatus('正在启动训练...');

      // 生成客户端ID并连接WebSocket
      const newClientId = generateClientId();
      setClientId(newClientId);
      
      try {
        connect(newClientId);
      } catch (wsError) {
        console.warn('WebSocket连接失败，将使用轮询方式:', wsError);
        // WebSocket连接失败不影响训练，继续使用轮询
      }

      console.log('开始调用DQN训练API:', { stockCode, stockName, clientId: newClientId });

      // 调用自动配置训练API
      const response = await dqnService.startTrainingWithAutoConfig({
        stock_code: stockCode,
        stock_name: stockName,
        total_timesteps: 100000,
        max_steps: 252,
        required_days: 200,
      }, newClientId);

      console.log('DQN训练API响应:', response);

      if (response.success && response.data) {
        try {
          const modelVersionId = response.data.model_version_id;
          console.log('设置训练状态: modelVersionId=', modelVersionId);
          
          setTrainingId(modelVersionId);
          setTrainingStatus('训练已启动，等待进度更新...');
          console.log('训练已启动，模型版本ID:', modelVersionId);

          // 如果WebSocket未连接，启动轮询
          if (!isConnected) {
            console.log('WebSocket未连接，启动轮询');
            
            // 重置轮询相关状态
            pollingFailureCountRef.current = 0;
            pollingStartTimeRef.current = Date.now();
            
            pollingIntervalRef.current = setInterval(() => {
              const elapsed = Date.now() - pollingStartTimeRef.current;
              
              // 检查是否超过最大轮询时长
              if (elapsed > MAX_POLLING_DURATION) {
                console.warn('轮询超时，停止轮询');
                setIsTraining(false);
                setError('训练超时，请检查后端服务状态或稍后重试');
                
                if (pollingIntervalRef.current) {
                  clearInterval(pollingIntervalRef.current);
                  pollingIntervalRef.current = null;
                }
                return;
              }
              
              pollTrainingStatus(modelVersionId);
            }, 3000); // 每3秒轮询一次
          } else {
            console.log('WebSocket已连接，使用WebSocket接收进度');
          }
        } catch (stateError) {
          console.error('设置训练状态时出错:', stateError);
          setError('设置训练状态失败，请刷新页面后重试');
          setIsTraining(false);
        }
      } else {
        const errorMsg = typeof response.error === 'string' ? (response.error || '启动训练失败，请稍后重试') : (response.error?.message || '启动训练失败，请稍后重试');
        console.error('启动训练失败:', errorMsg, response);
        setIsTraining(false);
        setError(errorMsg);
        // 断开WebSocket连接
        try {
          disconnect();
        } catch (disconnectError) {
          console.warn('断开WebSocket连接失败:', disconnectError);
        }
      }
    } catch (err) {
      console.error('启动训练异常:', err);
      
      // 确保错误被正确捕获，防止页面刷新
      try {
        const errorMessage = err instanceof Error 
          ? err.message 
          : typeof err === 'string' 
            ? err 
            : '启动训练失败，请检查网络连接或稍后重试';
        setIsTraining(false);
        setError(errorMessage);
        
        // 断开WebSocket连接
        try {
          disconnect();
        } catch (disconnectError) {
          console.warn('断开WebSocket连接失败:', disconnectError);
        }
      } catch (stateError) {
        // 如果设置状态失败，至少记录错误
        console.error('设置错误状态失败:', stateError);
        // 不再使用alert，而是通过控制台记录错误
        const errorMessage = err instanceof Error ? err.message : '启动训练失败';
        console.error('训练启动失败:', errorMessage);
        // 尝试使用更安全的方式设置错误状态
        try {
          // 使用setTimeout确保在下一个事件循环中设置状态
          setTimeout(() => {
            setError(errorMessage);
            setIsTraining(false);
          }, 0);
        } catch (finalError) {
          console.error('最终错误处理失败:', finalError);
        }
      }
    }
  }, [stockCode, stockName, connect, disconnect, isConnected, isTraining, generateClientId, pollTrainingStatus]);

  // 页面加载时直接从数据库读取最新预测结果
  useEffect(() => {
    // 如果股票代码没有变化，不执行
    if (stockCode === lastCheckedStockCodeRef.current) {
      return;
    }

    // 如果股票代码变化，清除之前的预测结果
    if (lastCheckedStockCodeRef.current && stockCode !== lastCheckedStockCodeRef.current) {
      setPredictionResult(null);
      setError(null);
    }

    lastCheckedStockCodeRef.current = stockCode;

    const loadLatestPrediction = async () => {
      // 如果没有股票代码、正在训练、或正在检查，则不执行
      if (!stockCode || isTraining || checkingModelsRef.current) {
        return;
      }

      checkingModelsRef.current = true;

      try {
        // 直接从数据库读取最新预测结果
        const response = await dqnService.getLatestPrediction(stockCode);

        if (response.success && response.data) {
          setPredictionResult(response.data);
          setError(null);
          console.log('加载最新预测结果成功:', response.data);
        } else {
          // 没有预测结果，保持空状态，不显示错误
          console.log('该股票暂无预测结果');
        }
      } catch (err) {
        // 加载失败时不显示错误，静默处理
        console.warn('加载最新预测结果失败:', err);
      } finally {
        checkingModelsRef.current = false;
      }
    };

    // 延迟执行，确保状态已更新
    const timer = setTimeout(() => {
      loadLatestPrediction();
    }, 100);

    return () => {
      clearTimeout(timer);
      checkingModelsRef.current = false;
    };
  }, [stockCode, isTraining]);

  // 组件卸载时清理
  useEffect(() => {
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
      try {
        disconnect();
      } catch (err) {
        console.warn('组件卸载时断开WebSocket失败:', err);
      }
    };
  }, [disconnect]);

  // 全局错误处理，防止未捕获的错误导致页面刷新
  useEffect(() => {
    const handleError = (event: ErrorEvent) => {
      console.error('全局错误捕获:', event.error);
      // 阻止默认的错误处理，防止页面刷新
      event.preventDefault();
      // 设置错误状态
      setError(`发生错误: ${event.message || '未知错误'}`);
      setIsTraining(false);
    };

    const handleUnhandledRejection = (event: PromiseRejectionEvent) => {
      console.error('未处理的Promise拒绝:', event.reason);
      // 阻止默认的错误处理，防止页面刷新
      event.preventDefault();
      // 设置错误状态
      const errorMessage = event.reason instanceof Error 
        ? event.reason.message 
        : String(event.reason || '未知错误');
      setError(`操作失败: ${errorMessage}`);
      setIsTraining(false);
    };

    window.addEventListener('error', handleError);
    window.addEventListener('unhandledrejection', handleUnhandledRejection);

    return () => {
      window.removeEventListener('error', handleError);
      window.removeEventListener('unhandledrejection', handleUnhandledRejection);
    };
  }, []);

  // Q值归一化函数
  const normalizeQValue = (value: number, maxQValue: number): number => {
    if (maxQValue === 0) return 0;
    return Math.abs(value) / maxQValue * 100;
  };

  // 获取动作图标
  const getActionIcon = (action: number): string => {
    switch (action) {
      case 0: return '📉';
      case 1: return '⏸️';
      case 2: return '📈';
      default: return '❓';
    }
  };

  // 获取动作颜色类名
  const getActionColor = (action: number): string => {
    switch (action) {
      case 0: return 'sell';
      case 1: return 'hold';
      case 2: return 'buy';
      default: return '';
    }
  };

  // 计算Q值最大值
  const maxQValue = predictionResult
    ? Math.max(
        Math.abs(predictionResult.q_values.sell),
        Math.abs(predictionResult.q_values.hold),
        Math.abs(predictionResult.q_values.buy)
      )
    : 0;

  return (
    <div className="dqn-prediction-card-container">
      {/* 标题栏 */}
      <div className="dqn-prediction-header">
        <div className="header-left">
          <span className="section-title">DQN 方向预测</span>
          {stockCode && (
            <span className="stock-code-display">股票代码: {stockCode}</span>
          )}
        </div>
        <button
          type="button"
          className="direction-predict-button"
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
            handleStartPrediction(e);
          }}
          onMouseDown={(e) => {
            // 防止按钮获得焦点时触发表单提交
            if (e.button === 0) {
              e.preventDefault();
            }
          }}
          disabled={isTraining || !stockCode}
          title="开始训练并预测方向"
        >
          {isTraining ? (
            <>
              <span className="loading-spinner" />
              训练中...
            </>
          ) : (
            '方向预测'
          )}
        </button>
      </div>

      {/* 错误信息 */}
      {error && (
        <div className="dqn-prediction-error">
          <span className="error-icon">⚠️</span>
          <span className="error-message" style={{ whiteSpace: 'pre-line' }}>{error}</span>
        </div>
      )}

      {/* 训练进度显示 */}
      {isTraining && (
        <div className="dqn-training-progress">
          <div className="progress-info">
            <span className="progress-label">训练进度:</span>
            <span className="progress-text">{trainingProgress}%</span>
          </div>
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${trainingProgress}%` }}
            />
          </div>
          {trainingStatus && (
            <div className="training-status">{trainingStatus}</div>
          )}
        </div>
      )}

      {/* 预测结果展示 */}
      {!isTraining && predictionResult && (
        <div className="dqn-prediction-result">
          {/* 动作显示 */}
          <div className="action-display">
            <div className={`action-icon ${getActionColor(predictionResult.action)}`}>
              {getActionIcon(predictionResult.action)}
            </div>
            <div className="action-info">
              <h3>{predictionResult.action_name}</h3>
              <p>股票代码: {predictionResult.stock_code}</p>
            </div>
          </div>

          {/* Q值分析 */}
          <div className="q-values-section">
            <div className="q-values-title">Q值分析</div>
            <div className="q-values-bar">
              <div className="q-value-item">
                <span className="q-value-label">卖出</span>
                <div className="q-value-bar">
                  <div
                    className="q-value-fill"
                    style={{
                      width: `${normalizeQValue(predictionResult.q_values.sell, maxQValue)}%`,
                      background: predictionResult.q_values.sell < 0
                        ? 'linear-gradient(90deg, #ff4d4f 0%, #ff7875 100%)'
                        : 'linear-gradient(90deg, #42a5f5 0%, #64b5f6 100%)'
                    }}
                  />
                </div>
                <span className="q-value-value">{predictionResult.q_values.sell.toFixed(4)}</span>
              </div>
              <div className="q-value-item">
                <span className="q-value-label">持有</span>
                <div className="q-value-bar">
                  <div
                    className="q-value-fill"
                    style={{
                      width: `${normalizeQValue(predictionResult.q_values.hold, maxQValue)}%`,
                      background: predictionResult.q_values.hold < 0
                        ? 'linear-gradient(90deg, #ffc107 0%, #ffd54f 100%)'
                        : 'linear-gradient(90deg, #42a5f5 0%, #64b5f6 100%)'
                    }}
                  />
                </div>
                <span className="q-value-value">{predictionResult.q_values.hold.toFixed(4)}</span>
              </div>
              <div className="q-value-item">
                <span className="q-value-label">买入</span>
                <div className="q-value-bar">
                  <div
                    className="q-value-fill"
                    style={{
                      width: `${normalizeQValue(predictionResult.q_values.buy, maxQValue)}%`,
                      background: predictionResult.q_values.buy < 0
                        ? 'linear-gradient(90deg, #52c41a 0%, #73d13d 100%)'
                        : 'linear-gradient(90deg, #42a5f5 0%, #64b5f6 100%)'
                    }}
                  />
                </div>
                <span className="q-value-value">{predictionResult.q_values.buy.toFixed(4)}</span>
              </div>
            </div>
          </div>

          {/* 置信度 */}
          <div className="confidence-section">
            <div className="confidence-label">置信度</div>
            <div className="confidence-bar">
              <div
                className="confidence-fill"
                style={{ width: `${predictionResult.confidence * 100}%` }}
              />
            </div>
            <div className="confidence-value">
              {(predictionResult.confidence * 100).toFixed(2)}%
            </div>
          </div>
        </div>
      )}

      {/* 空状态 */}
      {!isTraining && !predictionResult && !error && (
        <div className="dqn-prediction-empty">
          <p>点击"方向预测"按钮开始训练并预测方向</p>
        </div>
      )}
    </div>
  );
};

export default DQNPredictionCard;
