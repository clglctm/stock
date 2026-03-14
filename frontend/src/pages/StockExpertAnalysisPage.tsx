/**
 * 个股分析专家页面
 * ================
 *
 * 功能：
 * 1. 股票代码输入（支持动态检索）
 * 2. 技术指标图表（K线、MACD、RSI、KDJ、BOLL）
 * 3. KNN预测结果表格（1、2、3天）
 * 4. LSTM-KNN预测结果表格（1、2、3天）
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useState, useCallback } from 'react';
import { V4PageWrapper, DataFlowLine } from '../components/ui';
import StockCodeInput from '../components/stockExpertAnalysis/StockCodeInput';
import TechnicalChartsSection from '../components/stockExpertAnalysis/TechnicalChartsSection';
import AlgorithmPredictionTable from '../components/stockExpertAnalysis/AlgorithmPredictionTable';
import DQNPredictionCard from '../components/stockExpertAnalysis/DQNPredictionCard';
import AIAnalysisCard from '../components/stockExpertAnalysis/AIAnalysisCard';
import stockExpertAnalysisService, {
  StockExpertAnalysisResponse,
  PredictionsDict,
  PredictionProgress,
} from '../services/stockExpertAnalysisService';
import '../styles/v4-shared.css';

interface StockExpertAnalysisPageProps {
  onSettingsClick?: () => void;
}

const StockExpertAnalysisPage: React.FC<StockExpertAnalysisPageProps> = ({
  onSettingsClick,
}) => {
  const [stockCode, setStockCode] = useState<string>('');
  const [stockName, setStockName] = useState<string>('');
  const [knnPredictions, setKnnPredictions] = useState<PredictionsDict | null>(null);
  const [lstmPredictions, setLstmPredictions] = useState<PredictionsDict | null>(null);
  const [currentPrice, setCurrentPrice] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [isCached, setIsCached] = useState<boolean>(false);
  const [progress, setProgress] = useState<PredictionProgress | null>(null);
  const [isRepredicting, setIsRepredicting] = useState<boolean>(false);

  const handleStockCodeChange = useCallback((code: string, name: string) => {
    setStockCode(code);
    setStockName(name);
    setKnnPredictions(null);
    setLstmPredictions(null);
    setCurrentPrice(null);
    setError(null);
    setIsCached(false);

    // 如果有股票代码，自动触发预测
    if (code) {
      loadPredictions(code, name);
    }
  }, []);

  const loadPredictions = useCallback(async (code: string, name: string) => {
    if (!code) return;

    setLoading(true);
    setError(null);
    setProgress(null);

    try {
      // 直接查询数据库，不判断日期
      const result: StockExpertAnalysisResponse | null = await stockExpertAnalysisService.getByStockCode(code);

      if (result) {
        console.log('预测结果:', result);
        console.log('KNN预测:', result.knn_predictions);
        console.log('LSTM预测:', result.lstm_predictions);
        console.log('当前价格:', result.current_price, typeof result.current_price);

        // 更新预测结果
        setKnnPredictions(result.knn_predictions);
        setLstmPredictions(result.lstm_predictions);
        // 确保current_price转换为数字
        const priceValue = typeof result.current_price === 'number' ? result.current_price : parseFloat(String(result.current_price || 0));
        console.log('设置currentPrice:', priceValue, typeof priceValue);
        setCurrentPrice(priceValue);
        setIsCached(result.is_cached);

        // 如果股票名称从API返回，更新它
        if (result.stock_name && result.stock_name !== name) {
          setStockName(result.stock_name);
        }
      } else {
        // 没有预测结果，显示空状态
        setKnnPredictions(null);
        setLstmPredictions(null);
        setCurrentPrice(null);
        setIsCached(false);
      }
    } catch (err: any) {
      console.error('加载预测结果失败:', err);
      setError(err.message || '加载预测结果失败，请稍后重试');
      setKnnPredictions(null);
      setLstmPredictions(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleRepredict = useCallback(async () => {
    if (!stockCode) return;

    setIsRepredicting(true);
    setError(null);
    setProgress({
      knn: { status: 'idle', progress: 0 },
      lstm: { status: 'idle', progress: 0 },
    });

    try {
      const result: StockExpertAnalysisResponse = await stockExpertAnalysisService.repredict(
        stockCode,
        stockName,
        (progressUpdate) => {
          setProgress(progressUpdate);
        }
      );

      console.log('重新预测结果:', result);
      console.log('重新预测-当前价格:', result.current_price, typeof result.current_price);
      console.log('重新预测-KNN预测:', result.knn_predictions);
      console.log('重新预测-LSTM预测:', result.lstm_predictions);

      // 检查LSTM预测结果
      if (result.lstm_predictions) {
        const lstm1d = result.lstm_predictions['1d'];
        const lstm2d = result.lstm_predictions['2d'];
        const lstm3d = result.lstm_predictions['3d'];
        console.log('LSTM 1天预测详情:', JSON.stringify(lstm1d, null, 2));
        console.log('LSTM 2天预测详情:', JSON.stringify(lstm2d, null, 2));
        console.log('LSTM 3天预测详情:', JSON.stringify(lstm3d, null, 2));

        // 检查是否有错误信息
        const errors: any = {};
        if (lstm1d?.error) errors['1d'] = lstm1d.error;
        if (lstm2d?.error) errors['2d'] = lstm2d.error;
        if (lstm3d?.error) errors['3d'] = lstm3d.error;

        // 检查是否所有预测都失败（price和change_percent都为null）
        const allFailed =
          (lstm1d?.price === null && lstm1d?.change_percent === null) &&
          (lstm2d?.price === null && lstm2d?.change_percent === null) &&
          (lstm3d?.price === null && lstm3d?.change_percent === null);

        if (Object.keys(errors).length > 0) {
          console.warn('LSTM预测存在错误:', errors);
        } else if (allFailed) {
          console.warn('LSTM预测全部失败（所有字段为null），可能原因：模型未训练、数据不足或预测失败');
        }
      } else {
        console.warn('LSTM预测结果为空');
      }

      // 更新预测结果
      setKnnPredictions(result.knn_predictions);
      setLstmPredictions(result.lstm_predictions);
      // 确保current_price转换为数字
      const priceValue = typeof result.current_price === 'number' ? result.current_price : parseFloat(String(result.current_price || 0));
      console.log('设置currentPrice (重新预测):', priceValue, typeof priceValue);
      setCurrentPrice(priceValue);
      setIsCached(false);

      // 如果股票名称从API返回，更新它
      if (result.stock_name && result.stock_name !== stockName) {
        setStockName(result.stock_name);
      }

      // 清除进度
      setProgress(null);
    } catch (err: any) {
      console.error('重新预测失败:', err);
      setError(err.message || '重新预测失败，已保留旧数据');
      // 保留旧数据，只显示错误信息
    } finally {
      setIsRepredicting(false);
    }
  }, [stockCode, stockName]);

  const handleShowTodayResults = useCallback(async () => {
    if (!stockCode) return;

    setLoading(true);
    setError(null);

    try {
      const result: StockExpertAnalysisResponse | null = await stockExpertAnalysisService.getByStockCode(stockCode);

      if (result) {
        console.log('当天预测结果:', result);
        console.log('当天预测结果-当前价格:', result.current_price, typeof result.current_price);
        console.log('当天预测结果-KNN预测:', result.knn_predictions);
        console.log('当天预测结果-LSTM预测:', result.lstm_predictions);

        // 更新预测结果
        setKnnPredictions(result.knn_predictions);
        setLstmPredictions(result.lstm_predictions);
        // 确保current_price转换为数字
        const priceValue = typeof result.current_price === 'number' ? result.current_price : parseFloat(String(result.current_price || 0));
        console.log('设置currentPrice (当天预测结果):', priceValue, typeof priceValue);
        setCurrentPrice(priceValue);
        setIsCached(true);

        // 如果股票名称从API返回，更新它
        if (result.stock_name && result.stock_name !== stockName) {
          setStockName(result.stock_name);
        }
      } else {
        setError('未找到当天预测结果');
      }
    } catch (err: any) {
      console.error('获取当天预测结果失败:', err);
      setError(err.message || '获取当天预测结果失败');
    } finally {
      setLoading(false);
    }
  }, [stockCode]);

  return (
    <V4PageWrapper
      title="个股分析专家"
      subtitle="AI驱动的智能股票分析与预测平台"
      showParticles={true}
      particleCount={40}
      backgroundColor="mesh"
      contentClassName="v4-stock-expert-content"
    >
      {/* 标题栏和输入区 */}
      <div className="v4-page-header-actions">
        <div className="v4-stock-code-input-wrapper">
          <StockCodeInput
            value={stockCode}
            onChange={handleStockCodeChange}
            placeholder="输入股票代码或名称"
          />
        </div>
        {onSettingsClick && (
          <button className="v4-settings-button" onClick={onSettingsClick}>
            设置
          </button>
        )}
      </div>

      {/* 错误提示 */}
      {error && (
        <div className="v4-error-message v4-glass-orange">
          <span className="v4-error-icon">⚠️</span>
          <span>{error}</span>
        </div>
      )}

      {/* 缓存提示 */}
      {isCached && stockCode && (
        <div className="v4-cache-message v4-glass-blue">
          <span className="v4-cache-icon">💾</span>
          <span>已使用今天的缓存预测结果</span>
        </div>
      )}

      {/* 内容区域：单列布局 */}
      {stockCode && (
        <div className="v4-content-flow">
          {/* 数据流连接线 - 连接各个模块 */}
          <div className="v4-flow-line-top">
            <DataFlowLine width="100%" height={2} strokeColor="rgba(24, 144, 255, 0.3)" />
          </div>

          {/* 技术指标图表模块 */}
          <div className="v4-section-wrapper" data-scroll-id="technical-section">
            <h2 className="v4-section-title v4-gradient-text-v2">📈 技术分析</h2>
            <TechnicalChartsSection
              stockCode={stockCode}
              stockName={stockName}
            />
          </div>

          {/* 数据流连接线 */}
          <div className="v4-flow-line-middle">
            <DataFlowLine width="100%" height={2} strokeColor="rgba(114, 46, 209, 0.3)" />
          </div>

          {/* 算法预测模块 */}
          <div className="v4-section-wrapper" data-scroll-id="algorithm-section">
            <h2 className="v4-section-title v4-gradient-text-v2">🤖 算法预测</h2>
            <AlgorithmPredictionTable
              stockCode={stockCode}
              stockName={stockName}
              currentPrice={currentPrice}
              knnPredictions={knnPredictions}
              lstmPredictions={lstmPredictions}
              loading={loading || isRepredicting}
              error={error}
              progress={progress}
              onRepredict={handleRepredict}
              onShowTodayResults={handleShowTodayResults}
            />
          </div>

          {/* 数据流连接线 */}
          <div className="v4-flow-line-middle">
            <DataFlowLine width="100%" height={2} strokeColor="rgba(19, 194, 194, 0.3)" />
          </div>

          {/* DQN方向预测模块 */}
          <div className="v4-section-wrapper" data-scroll-id="dqn-section">
            <h2 className="v4-section-title v4-gradient-text-cyan">🧠 DQN策略</h2>
            <DQNPredictionCard
              stockCode={stockCode}
              stockName={stockName}
            />
          </div>

          {/* 数据流连接线 */}
          <div className="v4-flow-line-middle">
            <DataFlowLine width="100%" height={2} strokeColor="rgba(114, 46, 209, 0.3)" />
          </div>

          {/* AI分析模块 */}
          <div className="v4-section-wrapper" data-scroll-id="ai-section">
            <h2 className="v4-section-title v4-gradient-text-purple">📝 AI智能分析</h2>
            <AIAnalysisCard
              stockCode={stockCode}
              stockName={stockName}
            />
          </div>
        </div>
      )}

      {/* 空状态提示 */}
      {!stockCode && (
        <div className="v4-empty-state v4-glass">
          <div className="v4-empty-icon">🔍</div>
          <p className="v4-empty-text">请输入股票代码或名称开始分析</p>
          <p className="v4-empty-hint">支持股票代码（如 000001）或股票名称（如 平安银行）</p>
        </div>
      )}

      <style>{`
        .v4-stock-expert-content {
          padding: 0;
        }

        .v4-page-header-actions {
          display: flex;
          justify-content: center;
          align-items: center;
          gap: 1.5rem;
          margin-bottom: 2rem;
          padding: 1rem;
        }

        .v4-stock-code-input-wrapper {
          min-width: 350px;
          position: relative;
          z-index: 10001;
        }

        .v4-settings-button {
          padding: 0.625rem 1.25rem;
          background: linear-gradient(135deg, rgba(24, 144, 255, 0.2), rgba(114, 46, 209, 0.2));
          color: #1890FF;
          border: 1px solid rgba(24, 144, 255, 0.4);
          border-radius: 20px;
          cursor: pointer;
          font-size: 0.875rem;
          font-weight: 600;
          transition: all 0.3s ease;
        }

        .v4-settings-button:hover {
          background: rgba(24, 144, 255, 0.25);
          border-color: rgba(24, 144, 255, 0.6);
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(24, 144, 255, 0.3);
        }

        .v4-error-message {
          display: flex;
          align-items: center;
          gap: 0.75rem;
          padding: 1rem 1.25rem;
          margin-bottom: 1.5rem;
          border-radius: 12px;
          font-size: 0.9375rem;
        }

        .v4-error-icon {
          font-size: 1.25rem;
        }

        .v4-cache-message {
          display: flex;
          align-items: center;
          gap: 0.75rem;
          padding: 0.75rem 1.25rem;
          margin-bottom: 1rem;
          border-radius: 10px;
          font-size: 0.875rem;
        }

        .v4-cache-icon {
          font-size: 1rem;
        }

        .v4-content-flow {
          display: flex;
          flex-direction: column;
          gap: 1.5rem;
          width: 100%;
        }

        .v4-flow-line-top,
        .v4-flow-line-middle {
          position: relative;
          width: 100%;
          height: 2px;
        }

        .v4-section-wrapper {
          position: relative;
          width: 100%;
        }

        .v4-section-title {
          font-size: 1.25rem;
          font-weight: 600;
          margin: 0 0 1rem 0;
          padding-left: 0;
        }

        .v4-empty-state {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          gap: 1rem;
          padding: 4rem 2rem;
          margin-top: 2rem;
          border-radius: 16px;
          text-align: center;
        }

        .v4-empty-icon {
          font-size: 4rem;
          opacity: 0.7;
        }

        .v4-empty-text {
          font-size: 1.125rem;
          margin: 0;
          color: var(--text-secondary, rgba(255, 255, 255, 0.8));
        }

        .v4-empty-hint {
          font-size: 0.875rem;
          margin: 0;
          color: var(--text-tertiary, rgba(255, 255, 255, 0.6));
        }

        @media (max-width: 768px) {
          .v4-page-header-actions {
            flex-direction: column;
            gap: 1rem;
          }

          .v4-stock-code-input-wrapper {
            min-width: 100%;
            width: 100%;
          }

          .v4-settings-button {
            width: 100%;
          }
        }
      `}</style>
    </V4PageWrapper>
  );
};

export default StockExpertAnalysisPage;
