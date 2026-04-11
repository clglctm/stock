/**
 * 综合分析页面 - 交叉比对结果
 * ================================
 *
 * 功能：
 * - 显示 lstm_knn_all 表中的交叉比对结果
 * - 显示股票数量统计信息
 *
 * 作者：股票分析大师团队
 * 版本：v4.2
 * 创建时间：2025-01-14
 * 更新时间：2026-04-05 (直接显示 lstm_knn_all 表数据)
 */

import React, { useEffect, useState } from 'react';
import { V4PageWrapper } from '../components/ui';
import lstmKnnService from '../services/lstmKnnService';
import { CrossComparisonItem } from '../types/lstmKnn';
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
  const [totalStocks, setTotalStocks] = useState<number>(0);
  const [isLoading, setIsLoading] = useState(true);
  const [predictionTime, setPredictionTime] = useState<string | null>(null);

  useEffect(() => {
    const fetchResults = async () => {
      try {
        setIsLoading(true);
        const response = await lstmKnnService.getAllPredictions();
        if (response.success && response.data) {
          setCrossComparisonResults(response.data.data || []);
          setTotalStocks(response.data.total || 0);
          // 获取第一条数据的预测时间
          if (response.data.data && response.data.data.length > 0) {
            setPredictionTime(response.data.data[0].prediction_time);
          }
        }
      } catch (err) {
        setCrossComparisonResults([]);
        setTotalStocks(0);
        setPredictionTime(null);
      } finally {
        setIsLoading(false);
      }
    };
    fetchResults();
  }, []);

  return (
    <V4PageWrapper
      title='综合交叉比对'
      subtitle='KNN 与 LSTM 预测结果的交叉验证分析'
      showParticles={true}
      particleCount={35}
      backgroundColor='mesh'
      contentClassName='v4-comprehensive-content'
    >
      {/* 主要内容区域 */}
      <div className='v4-analysis-section'>
        <div className='v4-section-header'>
          <h2 className='v4-section-title v4-gradient-text-purple'>
            📈 交叉比对结果
          </h2>
          <span className='v4-stock-count'>股票数量：{totalStocks} 只</span>
        </div>
        <CrossComparisonTable
          results={crossComparisonResults}
          isLoading={isLoading}
          comparisonTime={null}
          lstmBatchTime={null}
          knnBatchDate={null}
          predictionTime={predictionTime}
        />
      </div>

      <style>{`
        .v4-page-wrapper.v4-page-bg-mesh {
          background: transparent !important;
          background-color: transparent !important;
          background-image: none !important;
        }

        .v4-comprehensive-content {
          padding: 0;
          background: transparent !important;
        }

        .v4-page-content {
          background: transparent !important;
        }

        .v4-page-main {
          background: transparent !important;
        }

        .v4-analysis-section {
          background: transparent !important;
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: 16px;
          padding: 1.5rem;
        }

        .main-content {
          background: transparent !important;
        }

        .comprehensive-analysis-layout {
          background: transparent !important;
        }

        .v4-section-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1.5rem;
        }

        .v4-section-title {
          font-size: 1.25rem;
          font-weight: 600;
          margin: 0;
        }

        .v4-stock-count {
          font-weight: 600;
          color: #722ED1;
          font-size: 1rem;
        }

        @media (max-width: 768px) {
          .v4-analysis-section {
            padding: 1rem;
          }

          .v4-section-header {
            flex-direction: column;
            align-items: flex-start;
            gap: 0.5rem;
          }
        }
      `}</style>
    </V4PageWrapper>
  );
};

export default ComprehensiveAnalysisPage;
