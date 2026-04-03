/**
 * 训练面板组件
 * ============
 * DQN模型训练功能面板
 */

import React, { useState, useEffect, useCallback } from 'react';
import dqnService from '../../services/dqnService';
import StockSearchInput from '../StockSearchInput';
import { TrainingConfigRequest, TrainingRequest, TrainingStatus } from '../../types/dqn';

interface TrainingPanelProps {
  stockCode: string;
  onStockCodeChange: (code: string) => void;
}

const TrainingPanel: React.FC<TrainingPanelProps> = ({ stockCode, onStockCodeChange }) => {
  const [configName, setConfigName] = useState<string>('default');
  const [totalTimesteps, setTotalTimesteps] = useState<number>(100000);
  const [isCreatingConfig, setIsCreatingConfig] = useState(false);
  const [isTraining, setIsTraining] = useState(false);
  const [trainingTasks, setTrainingTasks] = useState<TrainingStatus[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [configId, setConfigId] = useState<number | null>(null);

  // 创建训练配置
  const handleCreateConfig = useCallback(async () => {
    if (!stockCode || stockCode.length !== 6) {
      setError('请输入有效的股票代码（6位数字）');
      return;
    }

    setIsCreatingConfig(true);
    setError(null);

    try {
      const response = await dqnService.createTrainingConfig({
        stock_code: stockCode,
        config_name: configName,
        state_features: {},
        reward_config: {},
        hyperparameters: {},
      });

      if (response.success && response.data) {
        setConfigId(response.data.config_id);
        setSuccess(`训练配置创建成功！配置ID: ${response.data.config_id}`);
      } else {
        setError(typeof response.error === 'string' ? (response.error || '创建训练配置失败') : (response.error?.message || '创建训练配置失败'));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建训练配置失败');
    } finally {
      setIsCreatingConfig(false);
    }
  }, [stockCode, configName]);

  // 启动训练
  const handleStartTraining = useCallback(async () => {
    if (!stockCode || stockCode.length !== 6) {
      setError('请输入有效的股票代码（6位数字）');
      return;
    }

    if (!configId) {
      setError('请先创建训练配置');
      return;
    }

    setIsTraining(true);
    setError(null);
    setSuccess(null);

    try {
      const response = await dqnService.startTraining({
        stock_code: stockCode,
        config_id: configId,
        total_timesteps: totalTimesteps,
      });

      if (response.success && response.data) {
        setSuccess(`训练已启动！模型版本: ${response.data.version}`);
        // 可以在这里添加训练状态轮询
        setTimeout(() => {
          loadTrainingStatus(response.data!.model_version_id);
        }, 2000);
      } else {
        setError(typeof response.error === 'string' ? (response.error || '启动训练失败') : (response.error?.message || '启动训练失败'));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '启动训练失败');
    } finally {
      setIsTraining(false);
    }
  }, [stockCode, configId, totalTimesteps]);

  // 加载训练状态
  const loadTrainingStatus = useCallback(async (trainingId: number) => {
    try {
      const response = await dqnService.getTrainingStatus(trainingId);
      if (response.success && response.data) {
        setTrainingTasks([response.data]);
      }
    } catch (err) {
      console.error('加载训练状态失败:', err);
    }
  }, []);

  return (
    <div className="training-panel">
      <div className="panel-section">
        <h2>🎯 模型训练</h2>

        {error && (
          <div className="error-message">{error}</div>
        )}

        {success && (
          <div className="success-message">{success}</div>
        )}

        {/* 训练配置创建 */}
        <div className="form-row-horizontal">
          <div className="form-item">
            <label>股票代码</label>
            <StockSearchInput
              value={stockCode}
              onChange={onStockCodeChange}
              placeholder="输入6位股票代码"
              maxLength={6}
              allowTextInput={true}
            />
          </div>
          <div className="form-item">
            <label>配置名称</label>
            <input
              type="text"
              placeholder="训练配置名称"
              value={configName}
              onChange={(e) => setConfigName(e.target.value)}
            />
          </div>
        </div>

        <div className="form-row">
          <button
            className="btn btn-primary"
            onClick={handleCreateConfig}
            disabled={isCreatingConfig || !stockCode}
          >
            {isCreatingConfig ? (
              <>
                <span className="loading-spinner" style={{ marginRight: '8px' }} />
                创建中...
              </>
            ) : (
              '创建训练配置'
            )}
          </button>
        </div>

        {/* 训练启动 */}
        {configId && (
          <>
            <div className="form-row-horizontal" style={{ marginTop: '24px' }}>
              <div className="form-item">
                <label>训练步数</label>
                <input
                  type="number"
                  value={totalTimesteps}
                  onChange={(e) => setTotalTimesteps(Number(e.target.value))}
                  min={1000}
                  max={1000000}
                  step={10000}
                />
              </div>
              <div className="form-item">
                <label>&nbsp;</label>
                <button
                  className="btn btn-primary"
                  onClick={handleStartTraining}
                  disabled={isTraining || !stockCode}
                  style={{ width: '100%' }}
                >
                  {isTraining ? (
                    <>
                      <span className="loading-spinner" style={{ marginRight: '8px' }} />
                      训练中...
                    </>
                  ) : (
                    '启动训练'
                  )}
                </button>
              </div>
            </div>
          </>
        )}

        {/* 训练任务列表 */}
        {trainingTasks.length > 0 && (
          <div className="panel-section" style={{ marginTop: '32px' }}>
            <h2>训练任务</h2>
            <div className="training-tasks-container">
              <table className="data-table" style={{ tableLayout: 'fixed', width: '100%' }}>
                <colgroup>
                  <col style={{ width: '13%' }} />
                  <col style={{ width: '22%' }} />
                  <col style={{ width: '13%' }} />
                  <col style={{ width: '12%' }} />
                  <col style={{ width: '15%' }} />
                  <col style={{ width: '25%' }} />
                </colgroup>
                <thead>
                  <tr>
                    <th style={{ width: '13%', textAlign: 'left' }}>股票代码</th>
                    <th style={{ width: '22%', textAlign: 'left' }}>版本</th>
                    <th style={{ width: '13%', textAlign: 'left' }}>状态</th>
                    <th style={{ width: '12%', textAlign: 'left' }}>训练轮数</th>
                    <th style={{ width: '15%', textAlign: 'left' }}>总收益率</th>
                    <th style={{ width: '25%', textAlign: 'left' }}>创建时间</th>
                  </tr>
                </thead>
                <tbody>
                  {trainingTasks.map((task) => (
                    <tr key={task.id}>
                      {/* 第1列：股票代码 */}
                      <td style={{ width: '13%', textAlign: 'left' }}>{task.stock_code}</td>
                      {/* 第2列：版本 */}
                      <td style={{ width: '22%', textAlign: 'left' }}>{task.version}</td>
                      {/* 第3列：状态 */}
                      <td style={{ width: '13%', textAlign: 'left' }}>
                        <span className={`status-badge ${task.status}`}>
                          {task.status === 'training' ? '训练中' : task.status === 'completed' ? '已完成' : '失败'}
                        </span>
                      </td>
                      {/* 第4列：训练轮数 */}
                      <td style={{ width: '12%', textAlign: 'left' }}>{task.training_episodes || '-'}</td>
                      {/* 第5列：总收益率 */}
                      <td style={{ width: '15%', textAlign: 'left' }}>
                        {task.total_return !== undefined && task.total_return !== null
                          ? `${(task.total_return * 100).toFixed(2)}%`
                          : '-'}
                      </td>
                      {/* 第6列：创建时间 */}
                      <td style={{ width: '25%', textAlign: 'left' }}>
                        {task.created_at
                          ? new Date(task.created_at).toLocaleString('zh-CN')
                          : '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TrainingPanel;

