/**
 * LSTM-KNN混合模型页面
 * ====================
 *
 * 功能：
 * - LSTM-KNN混合模型批量预测
 * - 强烈买入信号展示
 * - 批量执行结果统计
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import lstmKnnService from '../services/lstmKnnService';
import { BatchRunResponse, StrongSignal } from '../types/lstmKnn';
import StrongSignalTable from '../components/lstmKnn/StrongSignalTable';
import '../styles/v4-shared.css';

interface Props {
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const LstmKnnHybridPage: React.FC<Props> = ({
  onBackToMain,
  onSettingsClick,
}) => {
  const [isRunning, setIsRunning] = useState(false);
  const [runStats, setRunStats] = useState<BatchRunResponse | null>(null);
  const [signals, setSignals] = useState<StrongSignal[]>([]);
  const [signalsBatchTime, setSignalsBatchTime] = useState<string | null>(null);
  const [loadingSignals, setLoadingSignals] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSignals = useCallback(async () => {
    try {
      setLoadingSignals(true);
      setError(null);
      const response = await lstmKnnService.getLatestSignals();
      if (response.success && response.data) {
        setSignals(response.data.signals);
        setSignalsBatchTime(response.data.batch_time);
      } else {
        setSignals([]);
        setSignalsBatchTime(null);
        setError(
          (response.error as unknown as string) || '获取强烈买入信号失败'
        );
      }
    } catch (err) {
      setSignals([]);
      setSignalsBatchTime(null);
      setError(err instanceof Error ? err.message : '获取强烈买入信号失败');
    } finally {
      setLoadingSignals(false);
    }
  }, []);

  useEffect(() => {
    loadSignals();
  }, [loadSignals]);

  const handleRunBatch = useCallback(async () => {
    try {
      setIsRunning(true);
      setError(null);
      const response = await lstmKnnService.runBatchPrediction();
      if (response.success && response.data) {
        setRunStats(response.data);
      } else {
        setRunStats(null);
        setError((response.error as unknown as string) || '批量预测执行失败');
      }
    } catch (err) {
      setRunStats(null);
      setError(err instanceof Error ? err.message : '批量预测执行失败');
    } finally {
      setIsRunning(false);
      await loadSignals();
    }
  }, [loadSignals]);

  const statsCards = useMemo(() => {
    if (!runStats) return null;
    return (
      <div className='v4-stats-row'>
        <HolographicCard
          icon='📊'
          title='股票总数'
          description={`${runStats.total_stocks} 只`}
          glowColor='blue'
          variant='default'
        >
          <div className='v4-stat-value'>{runStats.total_stocks}</div>
        </HolographicCard>
        <HolographicCard
          icon='✅'
          title='已完成'
          description={`${runStats.completed} 只`}
          glowColor='purple'
          variant='default'
        >
          <div className='v4-stat-value'>{runStats.completed}</div>
        </HolographicCard>
        <HolographicCard
          icon='❌'
          title='失败'
          description={`${runStats.failures} 只`}
          glowColor='orange'
          variant='default'
        >
          <div className='v4-stat-value'>{runStats.failures}</div>
        </HolographicCard>
        <HolographicCard
          icon='🎯'
          title='强烈买入信号'
          description={`${runStats.strong_signals} 个`}
          glowColor='purple'
          variant='default'
        >
          <div className='v4-stat-value'>{runStats.strong_signals}</div>
        </HolographicCard>
        <HolographicCard
          icon='⏱️'
          title='耗时'
          description={`${runStats.duration_seconds} 秒`}
          glowColor='cyan'
          variant='default'
        >
          <div className='v4-stat-value'>{runStats.duration_seconds}</div>
        </HolographicCard>
      </div>
    );
  }, [runStats]);

  return (
    <V4PageWrapper
      title='LSTM-KNN 混合模型'
      subtitle='深度学习与机器学习的强强联合，发现最具潜力的买入信号'
      showParticles={true}
      particleCount={35}
      backgroundColor='mesh'
      contentClassName='v4-lstm-content'
    >
      <style>{`
        .v4-lstm-content {
          padding: 0;
        }

        .v4-stats-row {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
          gap: 1rem;
          margin-bottom: 1.5rem;
        }

        .v4-header-actions {
          display: flex;
          gap: 1rem;
          justify-content: center;
          margin-bottom: 1.5rem;
        }

        .v4-run-btn {
          padding: 0.75rem 1.5rem;
          background: linear-gradient(135deg, #722ED1, #9254DE);
          border: none;
          border-radius: 20px;
          color: white;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }

        .v4-run-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(114, 46, 209, 0.4);
        }

        .v4-run-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .v4-error-banner {
          display: flex;
          align-items: center;
          gap: 0.75rem;
          padding: 1rem 1.25rem;
          border-radius: 12px;
          margin-bottom: 1.5rem;
        }

        .v4-section-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1rem;
        }

        .v4-section-title {
          font-size: 1.125rem;
          font-weight: 600;
          margin: 0;
        }

        @media (max-width: 768px) {
          .v4-stats-row {
            grid-template-columns: 1fr;
          }

          .v4-header-actions {
            flex-direction: column;
          }
        }
      `}</style>

      {/* 页面头部 */}
      <div className='v4-header-actions'>
        <button
          className='v4-run-btn'
          onClick={handleRunBatch}
          disabled={isRunning}
        >
          {isRunning ? '⏳ 批量训练与预测中...' : '🚀 重新执行预测'}
        </button>
        {onSettingsClick && (
          <button
            className='v4-header-btn v4-glass-blue'
            onClick={onSettingsClick}
          >
            ⚙️ 系统设置
          </button>
        )}
      </div>

      {/* 错误提示 */}
      {error && (
        <div className='v4-error-banner v4-glass-orange'>
          <span className='v4-error-icon'>❌</span>
          <span>{error}</span>
        </div>
      )}

      {/* 统计卡片 */}
      {statsCards}

      {/* 主要内容区域 */}
      <div className='v4-content-flow'>
        {/* 数据流连接线 */}
        <div className='v4-flow-line'>
          <svg width='100%' height='2'>
            <defs>
              <linearGradient
                id='flow-gradient'
                x1='0%'
                y1='0%'
                x2='100%'
                y2='0%'
              >
                <stop offset='0%' stopColor='rgba(114, 46, 209, 0.2)' />
                <stop offset='100%' stopColor='rgba(114, 46, 209, 0.6)' />
              </linearGradient>
            </defs>
            <rect
              x='0'
              y='0.5'
              width='100%'
              height='1'
              fill='url(#flow-gradient)'
            />
          </svg>
        </div>

        {/* 批量执行结果 */}
        {runStats && (
          <div className='v4-section'>
            <div className='v4-section-header'>
              <h2 className='v4-section-title v4-gradient-text-purple'>
                📈 批量执行结果
              </h2>
              <span className='v4-run-info'>
                批次时间：{new Date(runStats.batch_time).toLocaleString()}
              </span>
            </div>
            <HolographicCard
              icon='⏱️'
              title='批次时间'
              description={new Date(runStats.batch_time).toLocaleString()}
              glowColor='cyan'
              variant='default'
              className='v4-run-time-card'
            >
              <div className='v4-stat-value'>{runStats.duration_seconds}秒</div>
            </HolographicCard>
          </div>
        )}

        {/* 强烈买入信号 */}
        <div className='v4-section'>
          <div className='v4-section-header'>
            <h2 className='v4-section-title v4-gradient-text-purple'>
              🎯 强烈买入信号
            </h2>
            {signalsBatchTime && (
              <div className='v4-run-info'>
                <span>股票数量：{signals.length}</span>
                <span>
                  最新批次：{new Date(signalsBatchTime).toLocaleString()}
                </span>
              </div>
            )}
          </div>
          <StrongSignalTable
            signals={signals}
            isLoading={loadingSignals || isRunning}
          />
        </div>
      </div>
    </V4PageWrapper>
  );
};

export default LstmKnnHybridPage;
