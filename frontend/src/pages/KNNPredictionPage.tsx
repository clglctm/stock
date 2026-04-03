/**
 * KNN预测页面 - 批量预测Magic排序股票 + 集成预测
 * 主页面组件，整合批量预测功能和集成预测功能
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, {
  useState,
  useCallback,
  useEffect,
  useRef,
  useMemo,
} from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import BatchPredictionTable from '../components/prediction/BatchPredictionTable';
import PredictionProgress from '../components/prediction/PredictionProgress';
import EnsemblePredictionPanel from '../components/prediction/EnsemblePredictionPanel';
import knnBatchPredictService from '../services/knnBatchPredictService';
import { MagicSortStock, BatchPredictionResult } from '../types/knnPrediction';
import {
  estimateRemainingTime,
  formatPrice,
  formatPercent,
  formatConfidence,
  downloadCSV,
} from '../utils/helpers';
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
  // 标签页状态
  const [activeTab, setActiveTab] = useState<'batch' | 'ensemble'>('batch');

  // State管理
  const [kValue, setKValue] = useState<number | undefined>(undefined);
  const [magicSortStocks, setMagicSortStocks] = useState<MagicSortStock[]>([]);
  const [predictionResults, setPredictionResults] = useState<
    BatchPredictionResult[]
  >([]);
  const [isBatchPredicting, setIsBatchPredicting] = useState(false);
  const [isAutoLoading, setIsAutoLoading] = useState(true);
  const [progress, setProgress] = useState({
    current: 0,
    total: 0,
    currentStock: '',
  });
  const [error, setError] = useState<string | null>(null);
  const [startTime, setStartTime] = useState<number>(0);

  // 分页状态
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [pageSize] = useState(30); // 固定每页30条

  // 股票筛选状态
  const [stockSearchFilter, setStockSearchFilter] = useState<string>('');

  // 整体统计信息状态
  const [overallStats, setOverallStats] = useState<{
    total: number;
    success: number;
    failed: number;
    avgConfidence: number;
  }>({
    total: 0,
    success: 0,
    failed: 0,
    avgConfidence: 0,
  });

  const [dataQualityStatus, setDataQualityStatus] = useState<{
    total: number;
    success: number;
    failed: number;
    dataQualityIssues: string[];
    suggestions: string[];
    failureReasons?: { [key: string]: number };
  }>({
    total: 0,
    success: 0,
    failed: 0,
    dataQualityIssues: [],
    suggestions: [],
  });

  // 最近 7 天统计状态
  const [periodStats, setPeriodStats] = useState<{
    period: string;
    successRate: number;
    lastUpdate?: string;
  }>({
    period: '最近 7 天',
    successRate: 0,
  });

  // 获取整体统计信息
  const loadOverallStats = useCallback(async () => {
    try {
      // 获取所有预测结果（分页获取）来计算整体统计
      let allResults: BatchPredictionResult[] = [];
      let currentPage = 1;
      const pageSize = 100; // 使用后端允许的最大值

      while (true) {
        const pageResponse =
          await knnBatchPredictService.getLatestPredictionsPaginated(
            currentPage,
            pageSize
          );

        if (
          !pageResponse.success ||
          !pageResponse.data ||
          pageResponse.data.length === 0
        ) {
          break; // 没有更多数据了
        }

        allResults = allResults.concat(pageResponse.data);

        // 如果返回的数据少于pageSize，说明已经是最后一页
        if (pageResponse.data.length < pageSize) {
          break;
        }

        currentPage++;
      }

      if (allResults.length > 0) {
        const success = allResults.filter(r => r.status === 'success').length;
        const failed = allResults.filter(r => r.status === 'failed').length;
        const successfulResults = allResults.filter(
          r => r.status === 'success'
        );
        const avgConfidence =
          successfulResults.length > 0
            ? successfulResults.reduce(
                (sum, r) => sum + (r.confidence_3day || 0),
                0
              ) / successfulResults.length
            : 0;

        setOverallStats({
          total: allResults.length,
          success,
          failed,
          avgConfidence,
        });

        // 计算最近 7 天的统计成功率（使用最近的结果估算）
        // 假设我们使用最近 30% 的结果作为"最近 7 天"的数据
        const recentCount = Math.ceil(allResults.length * 0.3);
        const recentResults = allResults.slice(0, recentCount);
        const recentSuccess = recentResults.filter(
          r => r.status === 'success'
        ).length;
        const recentSuccessRate =
          recentCount > 0 ? (recentSuccess / recentCount) * 100 : 0;

        setPeriodStats({
          period: '最近 7 天',
          successRate: recentSuccessRate,
          lastUpdate: allResults[0]?.current_trade_date,
        });

        console.log('📊 [整体统计] 已更新:', {
          total: allResults.length,
          success,
          failed,
          avgConfidence,
        });
        console.log('📊 [周期统计] 已更新:', {
          period: '最近 7 天',
          successRate: recentSuccessRate,
        });
      }
    } catch (error) {
      console.error('❌ [整体统计] 获取失败:', error);
    }
  }, []);

  // 加载最近一次的预测结果（分页）
  const loadLatestPredictions = useCallback(
    async (page: number = 1) => {
      try {
        setIsAutoLoading(true);
        console.log(
          `🔄 [KNN自动加载] 正在加载最近一次的批量预测结果（第${page}页）...`
        );

        // 并行获取数据和总数（表中只存储高潜力股票，无需筛选）
        const [dataResponse, countResponse] = await Promise.all([
          knnBatchPredictService.getLatestPredictionsPaginated(page, pageSize),
          knnBatchPredictService.getLatestPredictionsCount(),
        ]);

        console.log('📡 [KNN自动加载] API响应:', dataResponse);
        console.log('📊 [KNN自动加载] 总数响应:', countResponse);

        if (
          dataResponse.success &&
          dataResponse.data &&
          dataResponse.data.length > 0
        ) {
          console.log(
            `✅ [KNN自动加载] 成功加载${dataResponse.data.length}条预测结果（第${page}页）`
          );

          // 如果是第一页，加载整体统计信息
          if (page === 1) {
            await loadOverallStats();
          }

          // 分析预测结果质量
          const qualityAnalysis = analyzePredictionQuality(dataResponse.data);
          console.log('📊 [数据质量分析]', qualityAnalysis);

          setPredictionResults(dataResponse.data);

          // 从预测结果构建股票列表（用于显示）
          const stocks: MagicSortStock[] = dataResponse.data.map(r => ({
            stock_code: r.stock_code,
            stock_name: r.stock_name,
            magic_score: (r as any).magic_score || 0,
            roc_rank: 0, // 这些字段在批量预测结果中不需要
            roe_rank: 0,
            sequence_number: (r as any).sequence_number || 0,
            updated_at: new Date().toISOString(),
          }));
          setMagicSortStocks(stocks);

          // 设置数据质量状态
          setDataQualityStatus(qualityAnalysis);

          // 设置分页信息
          if (countResponse.success) {
            const total = countResponse.data;
            setTotalCount(total);
            setTotalPages(Math.ceil(total / pageSize));
            setCurrentPage(page);
            console.log(
              `📄 [分页信息] 总数: ${total}, 总页数: ${Math.ceil(total / pageSize)}, 当前页: ${page}`
            );
          }

          console.log(
            `✅ [KNN自动加载] 已设置${dataResponse.data.length}条结果到状态`
          );
        } else {
          console.warn('⚠️ [KNN自动加载] 暂无预测数据，等待用户手动触发');
          setDataQualityStatus({
            total: 0,
            success: 0,
            failed: 0,
            dataQualityIssues: [],
            suggestions: ['点击"重新执行预测"按钮触发预测', '检查数据源连接'],
          });
          setTotalCount(0);
          setTotalPages(1);
          setCurrentPage(1);
        }
      } catch (error) {
        console.error('❌ [KNN自动加载] 加载预测失败:', error);
        setDataQualityStatus({
          total: 0,
          success: 0,
          failed: 0,
          dataQualityIssues: ['数据加载失败'],
          suggestions: ['检查网络连接', '刷新页面重试', '联系技术支持'],
        });
        setTotalCount(0);
        setTotalPages(1);
        setCurrentPage(1);
      } finally {
        setIsAutoLoading(false);
      }
    },
    [pageSize, loadOverallStats]
  );

  // 页面初始加载时自动加载最近一次的预测结果（第1页）
  useEffect(() => {
    loadLatestPredictions(1);
  }, []);

  // 标签页切换时重新加载预测结果（第1页）
  useEffect(() => {
    if (activeTab === 'batch') {
      loadLatestPredictions(1);
    }
  }, [activeTab]);

  // 分析预测结果质量
  const analyzePredictionQuality = (predictions: any[]) => {
    const total = predictions.length;
    const success = predictions.filter(p => p.status === 'success').length;
    const failed = predictions.filter(p => p.status === 'failed').length;

    const dataQualityIssues: string[] = [];
    const suggestions: string[] = [];

    // 分析失败原因
    const failureReasons = predictions
      .filter(p => p.status === 'failed')
      .map(p => p.error_message)
      .reduce((acc: { [key: string]: number }, reason) => {
        acc[reason] = (acc[reason] || 0) + 1;
        return acc;
      }, {});

    // 根据失败原因提供建议
    if (failureReasons['数据不足: 0天']) {
      dataQualityIssues.push('数据不足');
      suggestions.push('更新股票历史数据', '检查数据源连接');
    }

    if (failureReasons['数据不足: 0天'] > total * 0.5) {
      suggestions.push('考虑使用降级预测模式');
    }

    // 分析成功预测的质量
    const successfulPredictions = predictions.filter(
      p => p.status === 'success'
    );
    const lowConfidenceCount = successfulPredictions.filter(
      p => p.confidence_3day < 0.3
    ).length;

    if (lowConfidenceCount > successfulPredictions.length * 0.3) {
      dataQualityIssues.push('预测置信度偏低');
      suggestions.push('更新更多历史数据', '优化预测参数');
    }

    return {
      total,
      success,
      failed,
      dataQualityIssues,
      suggestions,
      failureReasons,
    };
  };

  // 批量预测逻辑（改为调用后端API重新预测）
  const handleBatchPrediction = useCallback(async () => {
    let progressInterval: NodeJS.Timeout | null = null;

    try {
      setError(null);
      setIsBatchPredicting(true);
      const batchStartTime = Date.now();
      setStartTime(batchStartTime);

      console.log('触发后端批量预测（基于stock_kline_data表的所有股票）...');

      // 启动进度轮询
      progressInterval = setInterval(async () => {
        try {
          const progressData =
            await knnBatchPredictService.getPredictionProgress();
          setProgress({
            current: progressData.current,
            total: progressData.total,
            currentStock: progressData.current_stock || '',
          });
        } catch (error) {
          console.error('获取进度失败:', error);
        }
      }, 500); // 每500ms查询一次进度

      // 调用后端批量预测API
      const response =
        await knnBatchPredictService.executeBatchPrediction(true);

      // 停止进度轮询
      if (progressInterval) {
        clearInterval(progressInterval);
        progressInterval = null;
      }

      if (!response.success) {
        const errorMsg = (response.error as any)?.message || '批量预测失败';
        throw new Error(errorMsg);
      }

      const { total, success, failed } = response.data.data;
      console.log(`批量预测完成: 成功${success}/${total}, 失败${failed}`);

      // 重新加载预测结果（重置到第1页）和整体统计信息
      await loadLatestPredictions(1);
      await loadOverallStats(); // 更新整体统计信息

      // 性能监控
      const totalTime = Date.now() - batchStartTime;
      const performanceMetrics = {
        algorithm: 'backend_batch_predict',
        totalStocks: total,
        successCount: success,
        failureCount: failed,
        totalTimeMs: totalTime,
        totalTimeMinutes: (totalTime / 60000).toFixed(2),
        avgTimePerStockSeconds:
          total > 0 ? (totalTime / total / 1000).toFixed(2) : '0',
      };

      console.log('📊 批量预测完成 - 性能指标:', performanceMetrics);
    } catch (err: any) {
      console.error('批量预测失败:', err);
      setError(err?.message || '批量预测失败，请重试');
    } finally {
      // 确保停止所有轮询
      if (progressInterval) {
        clearInterval(progressInterval);
      }
      setIsBatchPredicting(false);
      setProgress({ current: 0, total: 0, currentStock: '' });
    }
  }, [loadLatestPredictions, loadOverallStats]);

  // 处理分页变化
  const handlePageChange = useCallback(
    (page: number) => {
      console.log(`📄 [分页] 切换到第${page}页`);
      loadLatestPredictions(page);
    },
    [loadLatestPredictions]
  );

  // 处理股票筛选
  const handleStockSearch = useCallback(() => {
    console.log('🔍 [股票筛选] 执行筛选，关键词:', stockSearchFilter);
    // 筛选会通过useMemo自动触发，这里只重置到第1页
    setCurrentPage(1);
  }, [stockSearchFilter]);

  // 清空筛选
  const handleClearSearch = useCallback(() => {
    console.log('🗑️ [股票筛选] 清空筛选');
    setStockSearchFilter('');
    setCurrentPage(1);
  }, []);

  // 处理导出CSV
  const handleExportCSV = useCallback(async () => {
    try {
      console.log('📥 [导出CSV] 开始导出全部预测数据...');

      // 获取全部预测数据（不分页）
      const response = await knnBatchPredictService.getLatestPredictions();

      if (!response.success || !response.data || response.data.length === 0) {
        console.warn('⚠️ [导出CSV] 暂无数据可导出');
        setError('暂无数据可导出，请先执行预测');
        return;
      }

      // 格式化数据
      const exportData = response.data.map((r: BatchPredictionResult) => ({
        股票代码: r.stock_code,
        股票名称: r.stock_name,
        当前价格: formatPrice(r.current_price),
        当前日期: r.current_trade_date || '--',
        '1天后': r.status === 'success' ? formatPrice(r.prediction_1day) : '--',
        '1天涨跌幅':
          r.status === 'success' ? formatPercent(r.change_percent_1day) : '--',
        '2天后': r.status === 'success' ? formatPrice(r.prediction_2day) : '--',
        '2天涨跌幅':
          r.status === 'success' ? formatPercent(r.change_percent_2day) : '--',
        '3天后': r.status === 'success' ? formatPrice(r.prediction_3day) : '--',
        '3天涨跌幅':
          r.status === 'success' ? formatPercent(r.change_percent_3day) : '--',
        操作建议: r.recommendation,
        置信度:
          r.status === 'success' ? formatConfidence(r.confidence_3day) : '--',
        状态: r.status === 'success' ? '成功' : '失败',
      }));

      // 生成文件名：使用日期格式
      const dateStr = new Date().toISOString().split('T')[0];
      const baseFilename = dateStr;

      // 下载CSV（自动处理文件名冲突，添加序号）
      downloadCSV(
        exportData,
        baseFilename,
        Object.keys(exportData[0] || {}),
        true // 启用自动序号
      );

      console.log(`✅ [导出CSV] 成功导出 ${exportData.length} 条数据`);
    } catch (error: any) {
      console.error('❌ [导出CSV] 导出失败:', error);
      setError('导出失败：' + (error?.message || '未知错误'));
    }
  }, []);

  // 计算筛选后的结果
  const filteredResults = useMemo(() => {
    if (!stockSearchFilter.trim()) {
      return predictionResults;
    }

    const keyword = stockSearchFilter.toLowerCase().trim();
    const filtered = predictionResults.filter(result => {
      const stockCode = result.stock_code?.toLowerCase() || '';
      const stockName = result.stock_name?.toLowerCase() || '';
      return stockCode.includes(keyword) || stockName.includes(keyword);
    });

    console.log(
      `🔍 [股票筛选] 关键词: "${keyword}", 原始数量: ${predictionResults.length}, 筛选后: ${filtered.length}`
    );
    return filtered;
  }, [predictionResults, stockSearchFilter]);

  // 计算筛选后的分页信息
  const { filteredTotalCount, filteredTotalPages } = useMemo(() => {
    const filteredTotal = filteredResults.length;
    const filteredPages = Math.ceil(filteredTotal / pageSize);
    return {
      filteredTotalCount: filteredTotal,
      filteredTotalPages: filteredPages,
    };
  }, [filteredResults, pageSize]);

  // 计算预计剩余时间
  const estimatedTime = estimateRemainingTime(
    progress.current,
    progress.total,
    Date.now() - startTime
  );

  return (
    <V4PageWrapper
      title='KNN智能预测'
      subtitle='基于K最近邻算法的股票价格预测系统'
      showParticles={true}
      particleCount={35}
      backgroundColor='main'
    >
      {/* 页面头部控制栏 */}
      <div className='v4-page-controls'>
        {/* 左侧：标签页导航 */}
        <div className='v4-tab-navigation'>
          <button
            className={`v4-tab-button ${activeTab === 'batch' ? 'active' : ''}`}
            onClick={() => setActiveTab('batch')}
          >
            📊 批量预测
          </button>
          <button
            className={`v4-tab-button ${activeTab === 'ensemble' ? 'active' : ''}`}
            onClick={() => setActiveTab('ensemble')}
          >
            🎯 集成预测
          </button>
        </div>

        {/* 中间：股票筛选 */}
        <div className='v4-filter-group'>
          <input
            type='text'
            className='v4-filter-input'
            placeholder='输入股票代码或名称'
            value={stockSearchFilter}
            onChange={e => setStockSearchFilter(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter') {
                handleStockSearch();
              }
            }}
          />
          {stockSearchFilter && (
            <button
              className='v4-filter-clear'
              onClick={handleClearSearch}
              type='button'
              title='清空筛选'
            >
              ✕
            </button>
          )}
        </div>

        {/* 右侧：操作按钮 */}
        <div className='v4-action-buttons'>
          <div className='v4-k-value-group'>
            <label>K值</label>
            <input
              type='number'
              placeholder='自动优化'
              value={kValue || ''}
              onChange={e =>
                setKValue(e.target.value ? Number(e.target.value) : undefined)
              }
              min={3}
              max={20}
              className='v4-k-value-input'
            />
          </div>
          <button
            className='v4-predict-btn v4-glow-green'
            onClick={handleBatchPrediction}
            disabled={isBatchPredicting}
          >
            {isBatchPredicting ? '🔄 预测中...' : '🚀 重新执行预测'}
          </button>
          <button
            className='v4-export-btn v4-glow-blue'
            onClick={handleExportCSV}
            disabled={isAutoLoading}
          >
            📥 导出CSV
          </button>
        </div>
      </div>

      {/* 批量预测标签页 */}
      {activeTab === 'batch' && (
        <div className='v4-tab-content active' style={{ display: 'block' }}>
          {/* 自动加载提示 */}
          {isAutoLoading && (
            <div className='v4-loading-banner'>
              <span className='v4-loading-icon'>🔄</span>
              <span>正在自动加载最近一次的批量预测结果...</span>
            </div>
          )}

          {/* 错误提示 */}
          {error && (
            <div className='v4-error-banner v4-glass-orange'>
              <span className='v4-error-icon'>⚠️</span>
              <span>{error}</span>
            </div>
          )}

          {/* 高潜力股票统计 */}
          <div className='v4-high-potential-banner'>
            <span className='v4-high-potential-icon'>🌟</span>
            <span className='v4-high-potential-text'>
              高潜力股票: <strong>{totalCount}</strong> 支
            </span>
            <span className='v4-high-potential-hint'>
              (任意一天预测涨幅 ≥ 5%)
            </span>
          </div>

          {/* 进度显示 */}
          <PredictionProgress
            current={progress.current}
            total={progress.total}
            isActive={isBatchPredicting}
            currentStock={progress.currentStock}
            estimatedTimeRemaining={estimatedTime}
          />

          {/* 批量预测结果表格 */}
          <BatchPredictionTable
            results={filteredResults}
            isLoading={isBatchPredicting || isAutoLoading}
            currentPage={currentPage}
            totalPages={stockSearchFilter ? filteredTotalPages : totalPages}
            totalCount={stockSearchFilter ? filteredTotalCount : totalCount}
            pageSize={pageSize}
            onPageChange={handlePageChange}
          />
        </div>
      )}

      {/* 集成预测标签页 */}
      {activeTab === 'ensemble' && (
        <div className='v4-tab-content active' style={{ display: 'block' }}>
          <EnsemblePredictionPanel />
        </div>
      )}
    </V4PageWrapper>
  );
};

export default KNNPredictionPage;
