/**
 * KNN 智能预测页面 - 展示 knn_batch_predict 表中的股票价格预测信息
 *
 * 作者：股票分析大师团队
 * 版本：v4.2
 * 创建时间：2025-01-14
 * 更新时间：2026-04-05 (v4.2 极简版)
 */

import React, { useState, useCallback, useEffect } from 'react';
import { V4PageWrapper } from '../components/ui';
import BatchPredictionTable from '../components/prediction/BatchPredictionTable';
import OptimizationComparisonPanel, { type OptimizationInfo } from '../components/prediction/OptimizationComparisonPanel';
import knnBatchPredictService from '../services/knnBatchPredictService';
import { BatchPredictionResult } from '../types/knnPrediction';
import './KNNPredictionPage.css';
import '../styles/v4-shared.css';

interface KNNPredictionPageProps {
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const KNNPredictionPage: React.FC<KNNPredictionPageProps> = ({
  onBackToMain,
  onSettingsClick,
}) => {
  const [predictionResults, setPredictionResults] = useState<BatchPredictionResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [pageSize] = useState(30);

  // KNN-UI-001: 优化模式开关状态
  const [optimizationEnabled, setOptimizationEnabled] = useState(false);
  const [optimizationInfo, setOptimizationInfo] = useState<OptimizationInfo | null>(null);
  const [optimizationLoading, setOptimizationLoading] = useState(false);

  const loadPredictions = useCallback(async (page: number = 1, useOptimization = false) => {
    try {
      setLoading(true);
      setError(null);

      // 如果启用优化模式，显示加载状态
      if (useOptimization) {
        setOptimizationLoading(true);
      }

      const [dataResponse, countResponse] = await Promise.all([
        knnBatchPredictService.getLatestPredictionsPaginated(page, pageSize, undefined, undefined, useOptimization),
        knnBatchPredictService.getLatestPredictionsCount(),
      ]);

      if (dataResponse.success && dataResponse.data && dataResponse.data.length > 0) {
        setPredictionResults(dataResponse.data);

        // 从第一条数据中提取优化信息（如果存在）
        const firstResult = dataResponse.data[0];
        if (firstResult && firstResult.optimization_enabled) {
          setOptimizationInfo({
            optimization_enabled: firstResult.optimization_enabled,
            feature_dim: firstResult.feature_dim,
            attention_weights: firstResult.attention_weights,
            selected_k: firstResult.selected_k,
            sample_quality: firstResult.sample_quality,
            time_decay_applied: firstResult.time_decay_applied,
            confidence: firstResult.confidence_3day,
          });
        } else {
          setOptimizationInfo(null);
        }

        if (countResponse.success) {
          const total = countResponse.data;
          setTotalCount(total);
          setTotalPages(Math.ceil(total / pageSize));
          setCurrentPage(page);
        }
      } else {
        setTotalCount(0);
        setTotalPages(1);
        setCurrentPage(1);
        setOptimizationInfo(null);
      }
    } catch (err: any) {
      setError(err?.message || '加载失败，请重试');
      setTotalCount(0);
      setTotalPages(1);
      setCurrentPage(1);
      setOptimizationInfo(null);
    } finally {
      setLoading(false);
      setOptimizationLoading(false);
    }
  }, [pageSize]);

  // 处理优化模式切换
  const handleToggleOptimization = useCallback((enabled: boolean) => {
    setOptimizationEnabled(enabled);
    console.log(enabled ? '🎯 启用优化模式' : '🔒 关闭优化模式');
    // 重新加载数据（优化信息会从 API 响应中提取）
    loadPredictions(1, enabled);
  }, [loadPredictions]);

  useEffect(() => {
    loadPredictions(1);
  }, []);

  const handlePageChange = useCallback((page: number) => {
    loadPredictions(page, optimizationEnabled);
  }, [loadPredictions, optimizationEnabled]);

  return (
    <V4PageWrapper
      title='KNN 智能预测'
      subtitle='基于 KNN 算法的股票价格预测系统，展示数据库中的预测结果'
      showParticles={true}
      particleCount={35}
      backgroundColor='custom'
      customBackground='transparent'
    >
      <style>{`
        .v4-page-wrapper,
        .v4-page-content,
        .v4-page-main {
          background: transparent !important;
          box-shadow: none !important;
        }

        .v4-section {
          margin-top: 1rem;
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

        .v4-gradient-text-purple {
          background: linear-gradient(135deg, #722ED1, #9254DE);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }

        .v4-stock-count {
          font-weight: 600;
          color: #722ED1;
        }

        .v4-error-banner {
          display: flex;
          align-items: center;
          gap: 0.75rem;
          padding: 1rem 1.25rem;
          border-radius: 12px;
          margin-bottom: 1.5rem;
        }

        .v4-glass-orange {
          background: rgba(251, 146, 60, 0.1);
          border: 1px solid rgba(251, 146, 60, 0.3);
          color: #FB923C;
        }

        .v4-error-icon {
          font-size: 1.25rem;
        }

        .v4-loading-banner {
          display: flex;
          align-items: center;
          gap: 0.75rem;
          padding: 1rem 1.25rem;
          border-radius: 12px;
          margin-bottom: 1.5rem;
          background: rgba(22, 163, 235, 0.1);
          border: 1px solid rgba(22, 163, 235, 0.3);
          color: #16A3EB;
        }

        /* 表格容器透明背景 */
        .batch-prediction-table-container {
          background: transparent !important;
          box-shadow: none !important;
        }

      `}</style>

      {/* 股票价格预测数据 */}
      <div className='v4-section'>
        <div className='v4-section-header'>
          <h2 className='v4-section-title v4-gradient-text-purple'>
            📈 股票价格预测数据
          </h2>
          <div className='v4-run-info'>
            <span className='v4-stock-count'>股票数量：{totalCount}</span>
          </div>
        </div>

        {/* KNN Phase 1 + Phase 2: 优化模式集成面板 */}
        <OptimizationComparisonPanel
          optimizationInfo={optimizationInfo}
          optimizationEnabled={optimizationEnabled}
          onToggleOptimization={handleToggleOptimization}
          loading={optimizationLoading}
        />

        {/* 加载提示 */}
        {loading && (
          <div className='v4-loading-banner'>
            <span className='v4-loading-icon'>🔄</span>
            <span>正在加载预测数据...</span>
          </div>
        )}

        {/* 错误提示 */}
        {error && (
          <div className='v4-error-banner v4-glass-orange'>
            <span className='v4-error-icon'>⚠️</span>
            <span>{error}</span>
          </div>
        )}

        {/* 批量预测结果表格 */}
        <BatchPredictionTable
          results={predictionResults}
          isLoading={loading}
          currentPage={currentPage}
          totalPages={totalPages}
          totalCount={totalCount}
          pageSize={pageSize}
          onPageChange={handlePageChange}
          optimizationEnabled={optimizationEnabled}
        />
      </div>
    </V4PageWrapper>
  );
};

export default KNNPredictionPage;
