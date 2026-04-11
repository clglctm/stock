/**
 * AI分析比对页面
 * ================
 *
 * 功能：
 * - AI驱动的交叉比对结果分析
 * - 实时显示AI分析进度
 * - 支持重新分析
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useCallback, useEffect, useState, useRef } from 'react';
import { V4PageWrapper, HolographicCard, DataFlowLine } from '../components/ui';
import lstmKnnService from '../services/lstmKnnService';
import { CrossComparisonItem } from '../types/lstmKnn';
import LstmKnnAIAnalysisDisplay, { LstmKnnAIAnalysisDisplayRef } from '../components/LstmKnnAIAnalysisDisplay';
import '../styles/v4-shared.css';

interface AIAnalysisComparisonPageProps {
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const AIAnalysisComparisonPage: React.FC<AIAnalysisComparisonPageProps> = () => {
  const [loadingAIAnalysis, setLoadingAIAnalysis] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aiAnalysisProgress, setAiAnalysisProgress] = useState<{
    isRunning: boolean;
    currentStep: string;
    progress: number;
  } | null>(null);
  const [crossComparisonResults, setCrossComparisonResults] = useState<CrossComparisonItem[]>([]);
  const aiAnalysisDisplayRef = useRef<LstmKnnAIAnalysisDisplayRef>(null);

  // 安全检查：获取结果数量
  const getResultCount = useCallback(() => {
    return crossComparisonResults ? crossComparisonResults.length : 0;
  }, [crossComparisonResults]);

  const loadCrossComparisonResults = useCallback(async () => {
    try {
      const response = await lstmKnnService.getCrossComparisonResults();
      if (response.success && response.data) {
        setCrossComparisonResults(response.data.results);
      } else {
        setCrossComparisonResults([]);
      }
    } catch {
      setCrossComparisonResults([]);
    }
  }, []);

  useEffect(() => {
    loadCrossComparisonResults();
  }, [loadCrossComparisonResults]);

  const handleReanalyze = useCallback(async () => {
    if (!crossComparisonResults || crossComparisonResults.length === 0) {
      setError('请先执行交叉比对');
      return;
    }

    try {
      setLoadingAIAnalysis(true);
      setError(null);
      setAiAnalysisProgress({
        isRunning: true,
        currentStep: '正在初始化分析任务...',
        progress: 0,
      });

      const response = await lstmKnnService.analyzeCrossComparisonResults();

      if (response.success && response.data && response.data.success) {
        setAiAnalysisProgress({
          isRunning: true,
          currentStep: '报告已生成，正在加载...',
          progress: 90,
        });

        try {
          if (aiAnalysisDisplayRef.current) {
            await aiAnalysisDisplayRef.current.loadLatestReport();
          }
        } catch {
          // 刷新失败不影响整体流程
        }

        setAiAnalysisProgress(null);
        setLoadingAIAnalysis(false);
      } else {
        const errorMsg = response.data?.message || response.error || 'AI分析执行失败';
        let displayError = errorMsg;
        if (typeof errorMsg === 'string' && errorMsg.includes('技术指标计算失败')) {
          displayError =
            '技术指标计算失败。可能原因：\n' +
            '1. K线数据不足（需要至少200天的数据）\n' +
            '2. 数据格式问题\n' +
            '3. 请检查股票数据是否完整\n\n' +
            '建议：请先确保已执行数据更新，确保有足够的K线数据。';
        } else if (typeof errorMsg === 'string' && errorMsg.includes('交叉比对')) {
          displayError = '请先执行交叉比对，再进行分析';
        }
        setError(displayError as string);
        setLoadingAIAnalysis(false);
        setAiAnalysisProgress(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI分析执行失败');
      setLoadingAIAnalysis(false);
      setAiAnalysisProgress(null);
    }
  }, [crossComparisonResults]);

  return (
    <V4PageWrapper
      title="AI 智能分析比对"
      subtitle="基于DeepSeek/Qwen大模型的深度交叉验证分析"
      showParticles={true}
      particleCount={40}
      backgroundColor="custom"
      customBackground="transparent"
      contentClassName="v4-ai-comparison-content"
    >
      {/* AI分析进度 */}
      {aiAnalysisProgress && (
        <HolographicCard
          icon="🤖"
          title="AI分析进行中"
          glowColor="purple"
          variant="default"
          className="v4-progress-card"
        >
          <div className="v4-progress-content">
            <div className="v4-progress-info">
              <span className="v4-progress-step">{aiAnalysisProgress.currentStep}</span>
            </div>
            <div className="v4-progress-bar-container">
              <div
                className="v4-progress-bar-fill v4-glow-purple"
                style={{ width: `${aiAnalysisProgress.progress}%` }}
              />
            </div>
            <div className="v4-progress-hint">
              ⏱️ 分析过程可能需要几分钟，请耐心等待...
            </div>
          </div>
        </HolographicCard>
      )}

      {/* 数据流连接线 */}
      {aiAnalysisProgress && (
        <div className="v4-flow-line">
          <DataFlowLine width="100%" height={2} strokeColor="rgba(114, 46, 209, 0.3)" />
        </div>
      )}

      {/* 错误提示 */}
      {error && (
        <div className="v4-error-banner v4-glass-orange">
          <span className="v4-error-icon">❌</span>
          <span className="v4-error-title">分析失败</span>
          <div className="v4-error-details">{error}</div>
        </div>
      )}

      {/* 主要分析区域 */}
      <div className="v4-analysis-section">
        <LstmKnnAIAnalysisDisplay
          ref={aiAnalysisDisplayRef}
          autoLoad={true}
          onReanalyze={handleReanalyze}
          reanalyzeLoading={loadingAIAnalysis}
          reanalyzeDisabled={!crossComparisonResults || crossComparisonResults.length === 0}
        />
      </div>

      <style>{`
        .v4-ai-comparison-content {
          padding: 0;
        }

        .v4-progress-card {
          margin-bottom: 1.5rem;
        }

        .v4-progress-content {
          display: flex;
          flex-direction: column;
          gap: 1rem;
        }

        .v4-progress-info {
          display: flex;
          align-items: center;
          gap: 0.75rem;
        }

        .v4-progress-step {
          font-size: 1rem;
          color: var(--text-secondary, rgba(255, 255, 255, 0.8));
        }

        .v4-progress-bar-container {
          width: 100%;
          height: 8px;
          background: rgba(255, 255, 255, 0.1);
          border-radius: 4px;
          overflow: hidden;
        }

        .v4-progress-bar-fill {
          height: 100%;
          background: linear-gradient(90deg, #722ED1, #9254DE);
          border-radius: 4px;
          transition: width 0.3s ease;
        }

        .v4-progress-hint {
          font-size: 0.875rem;
          color: var(--text-tertiary, rgba(255, 255, 255, 0.6));
          text-align: center;
        }

        .v4-flow-line {
          margin-bottom: 1.5rem;
        }

        .v4-error-banner {
          display: flex;
          flex-direction: column;
          gap: 0.75rem;
          padding: 1rem 1.25rem;
          border-radius: 12px;
          margin-bottom: 1.5rem;
        }

        .v4-error-icon {
          font-size: 1.25rem;
        }

        .v4-error-title {
          font-size: 1rem;
          font-weight: 600;
        }

        .v4-error-details {
          font-size: 0.875rem;
          white-space: pre-line;
          color: var(--text-secondary, rgba(255, 255, 255, 0.8));
        }

        .v4-analysis-section {
          background: transparent;
          border: none;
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
          .v4-analysis-section {
            padding: 1rem;
          }
        }
      `}</style>
    </V4PageWrapper>
  );
};

export default AIAnalysisComparisonPage;
