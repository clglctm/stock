/**
 * 综合分析页面 - 交叉比对结果
 * ================================
 *
 * 功能：
 * - KNN与LSTM预测交叉比对
 * - 显示比对结果和统计数据
 * - 支持重新执行交叉比对
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useCallback, useEffect, useState } from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import lstmKnnService from '../services/lstmKnnService';
import {
  CrossComparisonItem,
  CrossComparisonStatsResponse,
} from '../types/lstmKnn';
import CrossComparisonTable from '../components/lstmKnn/CrossComparisonTable';
import '../styles/v4-shared.css';

interface ComprehensiveAnalysisPageProps {
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const ComprehensiveAnalysisPage: React.FC<
  ComprehensiveAnalysisPageProps
> = () => {
  const [crossComparisonResults, setCrossComparisonResults] = useState<
    CrossComparisonItem[]
  >([]);
  const [crossComparisonStats, setCrossComparisonStats] =
    useState<CrossComparisonStatsResponse | null>(null);
  const [loadingCrossComparison, setLoadingCrossComparison] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCrossComparisonResults = useCallback(async () => {
    try {
      setError(null);
      const response = await lstmKnnService.getCrossComparisonResults();
      if (response.success && response.data) {
        setCrossComparisonResults(response.data.results);
        setCrossComparisonStats({
          success: response.data.success,
          total: response.data.total,
          comparison_time: response.data.comparison_time,
          lstm_batch_time: response.data.lstm_batch_time,
          knn_batch_date: response.data.knn_batch_date,
        });
      } else {
        setCrossComparisonResults([]);
        setCrossComparisonStats(null);
        setError((response.error as unknown as string) || '获取交叉比对结果失败');
      }
    } catch (err) {
      setCrossComparisonResults([]);
      setCrossComparisonStats(null);
      setError(err instanceof Error ? err.message : '获取交叉比对结果失败');
    }
  }, []);

  useEffect(() => {
    loadCrossComparisonResults();
  }, [loadCrossComparisonResults]);

  const handleCrossComparison = useCallback(async () => {
    try {
      setLoadingCrossComparison(true);
      setError(null);
      const response = await lstmKnnService.crossCompareSignals();
      if (response.success && response.data) {
        setCrossComparisonStats(response.data);
        await loadCrossComparisonResults();
      } else {
        setError((response.error as unknown as string) || '交叉比对执行失败');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '交叉比对执行失败');
    } finally {
      setLoadingCrossComparison(false);
    }
  }, [loadCrossComparisonResults]);

  return (
    <V4PageWrapper
      title='综合交叉比对'
      subtitle='KNN与LSTM-KNN预测结果的交叉验证分析'
      showParticles={true}
      particleCount={35}
      backgroundColor='mesh'
      contentClassName='v4-comprehensive-content'
    >
      {/* 统计卡片 */}
      <div className='v4-stats-row'>
        <HolographicCard
          icon='📊'
          title='比对股票数'
          description={`${crossComparisonResults.length} 只`}
          glowColor='blue'
          variant='default'
        >
          <div className='v4-stat-value'>{crossComparisonResults.length}</div>
        </HolographicCard>
        {crossComparisonStats && crossComparisonStats.comparison_time && (
          <HolographicCard
            icon='⏱️'
            title='上次比对时间'
            description={new Date(
              crossComparisonStats.comparison_time
            ).toLocaleString()}
            glowColor='purple'
            variant='default'
          >
            <div className='v4-stat-value'>
              {crossComparisonStats.comparison_time}
            </div>
          </HolographicCard>
        )}
        <HolographicCard
          icon='🎯'
          title='状态'
          description={
            loadingCrossComparison ? '比对中...' : error ? '失败' : '就绪'
          }
          glowColor={error ? 'orange' : 'cyan'}
          variant='default'
        >
          <div className='v4-stat-value'>
            {loadingCrossComparison ? '比对中...' : error ? '失败' : '就绪'}
          </div>
        </HolographicCard>
        <HolographicCard
          icon='🔄'
          title='重新比对'
          description='点击按钮执行'
          glowColor='blue'
          variant='default'
          className='v4-action-card'
        >
          <button
            className='v4-re-run-btn v4-glow-blue'
            onClick={handleCrossComparison}
            disabled={loadingCrossComparison}
          >
            {loadingCrossComparison ? '⏳ 比对中...' : '🚀 重新交叉比对'}
          </button>
        </HolographicCard>
      </div>

      {/* 错误提示 */}
      {error && (
        <div className='v4-error-banner v4-glass-orange'>
          <span className='v4-error-icon'>❌</span>
          <span className='v4-error-title'>分析失败</span>
          <span className='v4-error-details'>{error}</span>
        </div>
      )}

      {/* 主要内容区域 */}
      <div className='v4-analysis-section'>
        <div className='v4-section-header'>
          <h2 className='v4-section-title v4-gradient-text-purple'>
            📈 交叉比对结果
          </h2>
        </div>
        <CrossComparisonTable
          results={crossComparisonResults}
          isLoading={loadingCrossComparison}
          comparisonTime={crossComparisonStats?.comparison_time || null}
          lstmBatchTime={crossComparisonStats?.lstm_batch_time || null}
          knnBatchDate={crossComparisonStats?.knn_batch_date || null}
        />
      </div>

      <style>{`
        .v4-comprehensive-content {
          padding: 0;
        }

        .v4-stats-row {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 1rem;
          margin-bottom: 1.5rem;
        }

        .v4-action-card {
          display: flex;
          flex-direction: column;
          justify-content: center;
        }

        .v4-re-run-btn {
          padding: 0.75rem 1.25rem;
          background: linear-gradient(135deg, #1890FF, #096DD9);
          border: none;
          border-radius: 20px;
          color: white;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
          width: 100%;
        }

        .v4-re-run-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(24, 144, 255, 0.4);
        }

        .v4-re-run-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .v4-error-banner {
          display: flex;
          align-items: center;
          gap: 1rem;
          padding: 1rem 1.25rem;
          border-radius: 12px;
          margin-bottom: 1.5rem;
        }

        .v4-error-icon {
          font-size: 1.5rem;
        }

        .v4-error-title {
          font-size: 1rem;
          font-weight: 600;
        }

        .v4-error-details {
          font-size: 0.875rem;
          opacity: 0.9;
        }

        .v4-analysis-section {
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: 16px;
          padding: 1.5rem;
        }

        .v4-section-header {
          margin-bottom: 1.5rem;
        }

        .v4-section-title {
          font-size: 1.25rem;
          font-weight: 600;
          margin: 0;
        }

        @media (max-width: 768px) {
          .v4-stats-row {
            grid-template-columns: 1fr;
          }

          .v4-analysis-section {
            padding: 1rem;
          }
        }
      `}</style>
    </V4PageWrapper>
  );
};

export default ComprehensiveAnalysisPage;
