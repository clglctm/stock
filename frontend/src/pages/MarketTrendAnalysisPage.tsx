/**
 * 市场趋势分析页面组件
 * ====================
 * 
 * 功能特性：
 * - 指数趋势分析页面
 * - K线图 + 技术指标显示
 * - 独立的数据获取和处理
 * - 模仿技术指标分析页面布局
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { V4PageWrapper } from '../components/ui';
import ErrorBoundary from '../components/ErrorBoundary';
import CandlestickChart from '../components/charts/CandlestickChart';
import { marketTrendService, MarketAnalysisData, INDEX_TYPE_MAP } from '../services/marketTrendService';
import { MovingAverage } from '../components/charts/CandlestickChart';
import { trendAnalysisAIService, TrendAnalysisRequest } from '../services/trendAnalysisAIService';
import PredictionResultSummary from '../components/prediction/PredictionResultSummary';
import BatchPredictionTable from '../components/prediction/BatchPredictionTable';
import { knnPredictionService } from '../services/knnPredictionService';
import knnEnhancedService from '../services/knnEnhancedService';
import { MultiplePredictionResult, BatchPredictionResult } from '../types/knnPrediction';
import indexAIAnalysisService from '../services/indexAIAnalysisService';
import ReportDisplaySection from '../components/ReportDisplaySection';
import '../styles/v4-shared.css';

// 日期范围接口
interface DateRange {
  startDate: string;
  endDate: string;
}

// 指数信息接口
interface IndexInfo {
  id: string;
  code: string;
  name: string;
}

// 分析数据接口
interface AnalysisData {
  klineData: any[];
  indicators: any;
  movingAverages: MovingAverage[];
  indexInfo: IndexInfo;
  summary: any;
}

// 组件属性接口
interface MarketTrendAnalysisPageProps {
  indexType: string;
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const MarketTrendAnalysisPage: React.FC<MarketTrendAnalysisPageProps> = ({ 
  indexType,
  onBackToMain,
  onSettingsClick
}) => {
  console.log('MarketTrendAnalysisPage: 组件初始化', { indexType });

  // 指数类型到代码的映射
  const INDEX_TYPE_TO_CODE: { [key: string]: string } = {
    'shanghai': '1A0001',
    'shenzhen': '399001',
    'csi300': '1B0300',
    'gem': '399006'
  };

  // 状态管理
  const [indexInfo, setIndexInfo] = useState<IndexInfo | null>(null);
  const [dateRange, setDateRange] = useState<DateRange>({
    startDate: new Date(Date.now() - 365 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 最近一年
    endDate: new Date().toISOString().split('T')[0]
  });
  const [analysisData, setAnalysisData] = useState<AnalysisData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dataLoaded, setDataLoaded] = useState(false);

  // AI分析相关状态
  const [showAIAnalysis, setShowAIAnalysis] = useState(false);
  const [isGeneratingAnalysis, setIsGeneratingAnalysis] = useState(false);
  const [aiAnalysisError, setAiAnalysisError] = useState<string | null>(null);
  const [editorHeight, setEditorHeight] = useState(400);
  const iframeRef = useRef<HTMLIFrameElement>(null);

  // KNN预测相关状态
  const [showKNNPrediction, setShowKNNPrediction] = useState(false);
  const [knnPredictionResult, setKnnPredictionResult] = useState<MultiplePredictionResult | null>(null);
  const [isGeneratingPrediction, setIsGeneratingPrediction] = useState(false);
  const [knnPredictionError, setKnnPredictionError] = useState<string | null>(null);
  
  // KNN批量预测相关状态
  const [knnBatchResults, setKnnBatchResults] = useState<BatchPredictionResult[]>([]);
  const [showKnnBatchTable, setShowKnnBatchTable] = useState(false);
  const [isLoadingKnnBatch, setIsLoadingKnnBatch] = useState(false);
  const [knnBatchError, setKnnBatchError] = useState<string | null>(null);

  // 指数AI分析报告相关状态
  const [showIndexAIReport, setShowIndexAIReport] = useState(false);
  const [isGeneratingIndexReport, setIsGeneratingIndexReport] = useState(false);
  const [indexReportError, setIndexReportError] = useState<string | null>(null);
  const [indexReport, setIndexReport] = useState<string | null>(null);
  const reportSectionRef = useRef<any>(null);

  // 初始化指数信息
  useEffect(() => {
    const info = marketTrendService.getIndexInfo(indexType);
    if (info) {
      setIndexInfo(info);
      console.log('设置指数信息:', info);
    } else {
      setError(`不支持的指数类型: ${indexType}`);
    }
    
    // 重置数据加载状态，确保切换指数时重新加载数据
    setDataLoaded(false);
    setAnalysisData(null);
    setError(null);
    
    // 重置KNN预测状态，确保切换指数时清空预测结果
    setShowKNNPrediction(false);
    setKnnPredictionResult(null);
    setKnnPredictionError(null);
    setIsGeneratingPrediction(false);
  }, [indexType]);

  // 获取市场分析数据
  const fetchMarketAnalysisData = useCallback(async () => {
    if (!indexType || !marketTrendService.isValidIndexType(indexType)) {
      setError('无效的指数类型');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      console.log('开始获取市场分析数据:', { indexType });

      // 获取完整分析数据
      const analysisData = await marketTrendService.getMarketAnalysis(
        indexType,
        ['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'],
        1000
      );

      if (!analysisData || !analysisData.market_data) {
        throw new Error('未获取到市场数据');
      }

      // 转换数据格式
      const klineData = marketTrendService.convertToChartData(analysisData.market_data);
      const indicators = marketTrendService.convertIndicatorsToChartFormat(analysisData.indicators);

      // 验证数据完整性
      if (!validateKlineData(klineData)) {
        throw new Error('市场数据存在异常，请检查数据源');
      }

      // 设置分析数据
      const finalAnalysisData = {
        klineData: klineData,
        indicators: indicators,
        movingAverages: indicators.movingAverages || [],
        indexInfo: analysisData.index_info,
        summary: analysisData.summary
      };
      
      console.log('设置分析数据:', {
        klineDataLength: klineData.length,
        indicatorsKeys: Object.keys(indicators),
        movingAveragesLength: finalAnalysisData.movingAverages.length,
        movingAverages: finalAnalysisData.movingAverages
      });
      
      setAnalysisData(finalAnalysisData);

      setDataLoaded(true);
      console.log('市场分析数据加载完成:', { 
        indexType, 
        dataLength: klineData.length,
        indicators: Object.keys(indicators)
      });

    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '市场分析数据加载失败';
      setError(errorMessage);
      console.error('市场分析数据加载失败:', err);
    } finally {
      setLoading(false);
    }
  }, [indexType]);

  // 验证K线数据
  const validateKlineData = (data: any[]): boolean => {
    if (!data || data.length === 0) {
      return false;
    }

    // 检查数据完整性
    for (const item of data) {
      if (!item.date || !item.open || !item.high || !item.low || !item.close) {
        return false;
      }
      
      // 检查价格逻辑
      if (item.high < item.low || item.high < item.open || item.high < item.close || 
          item.low > item.open || item.low > item.close) {
        return false;
      }
    }

    return true;
  };




  // 自动加载数据
  useEffect(() => {
    if (indexType && !dataLoaded) {
      console.log('自动加载市场分析数据:', indexType);
      fetchMarketAnalysisData();
    }
  }, [indexType, dataLoaded, fetchMarketAnalysisData]);

  // AI分析相关函数
  const handleGetAIAnalysis = useCallback(async () => {
    if (!analysisData || !indexInfo) {
      setAiAnalysisError('请先加载趋势分析数据');
      return;
    }

    setIsGeneratingAnalysis(true);
    setAiAnalysisError(null);
    setShowAIAnalysis(true);

    try {
      // 提取趋势数据
      const trendData = trendAnalysisAIService.extractTrendData(analysisData);
      
      // 构建分析请求
      const request: TrendAnalysisRequest = {
        indexCode: indexInfo.code,
        indexName: indexInfo.name,
        model: 'deepseek',
        trendData,
        currentPrice: analysisData.klineData[analysisData.klineData.length - 1]?.close || 0
      };

      // 设置编辑器初始内容
      if (iframeRef.current?.contentWindow) {
        iframeRef.current.contentWindow.postMessage({
          type: 'set-content',
          data: { 
            content: `# ${indexInfo.name} 趋势分析报告\n\n**🤖 AI分析模型：DeepSeek**\n\n正在生成趋势分析报告，请稍候...\n\n`
          }
        }, '*');
        
        // 更新编辑器标题
        iframeRef.current.contentWindow.postMessage({
          type: 'update-analysis-status',
          data: {
            status: 'analyzing',
            stockName: indexInfo.name,
            analysisType: 'trend',
            message: '正在生成趋势分析报告...'
          }
        }, '*');
      }

      // 执行流式分析
      await trendAnalysisAIService.performStreamingTrendAnalysis(
        request,
        (chunk) => {
          // 流式输出到Editor.md
          if (iframeRef.current?.contentWindow) {
            iframeRef.current.contentWindow.postMessage({
              type: 'append-content',
              data: { 
                content: chunk
              }
            }, '*');
            
            // 延迟触发高度重新计算
            setTimeout(() => {
              if (iframeRef.current?.contentWindow) {
                iframeRef.current.contentWindow.postMessage({
                  type: 'adjust-height',
                  data: { height: 'auto' }
                }, '*');
              }
            }, 100);
          }
        },
        (result) => {
          console.log('趋势分析AI报告生成完成');
          // 更新编辑器状态为完成
          if (iframeRef.current?.contentWindow) {
            iframeRef.current.contentWindow.postMessage({
              type: 'update-analysis-status',
              data: {
                status: 'completed',
                stockName: indexInfo.name,
                analysisType: 'trend',
                message: 'AI分析报告生成完成'
              }
            }, '*');
            
            // 最终高度调整
            setTimeout(() => {
              if (iframeRef.current?.contentWindow) {
                iframeRef.current.contentWindow.postMessage({
                  type: 'adjust-height',
                  data: { height: 'auto' }
                }, '*');
              }
            }, 200);
          }
        },
        (error) => {
          console.error('趋势分析AI分析失败:', error);
          setAiAnalysisError(error);
          // 更新编辑器状态为错误
          if (iframeRef.current?.contentWindow) {
            iframeRef.current.contentWindow.postMessage({
              type: 'update-analysis-status',
              data: {
                status: 'error',
                stockName: indexInfo.name,
                analysisType: 'trend',
                message: 'AI分析报告生成失败'
              }
            }, '*');
          }
        }
      );
      
    } catch (error) {
      console.error('获取AI分析报告失败:', error);
      setAiAnalysisError(error instanceof Error ? error.message : '获取AI分析报告失败');
    } finally {
      setIsGeneratingAnalysis(false);
    }
  }, [analysisData, indexInfo]);

  // 指数AI分析报告相关函数
  const handleUpdateIndexAIReport = useCallback(async () => {
    if (!indexInfo) {
      setIndexReportError('请先加载指数信息');
      return;
    }

    setIsGeneratingIndexReport(true);
    setIndexReportError(null);
    setShowIndexAIReport(true);

    try {
      // 首先清除分析报告展示区的内容
      if (reportSectionRef.current) {
        reportSectionRef.current.clearContent();
      }

      console.log('开始生成指数AI分析报告:', indexInfo.name);

      // 注释掉获取已有报告的逻辑，因为用户点击"更新"按钮期望强制重新生成
      // try {
      //   const existingReport = await indexAIAnalysisService.getIndexAIReport(indexInfo.code);
      //   if (existingReport && existingReport.analysis_report) {
      //     console.log('找到已有指数AI分析报告:', indexInfo.name);
      //     setIndexReport(existingReport.analysis_report);
      //     if (reportSectionRef.current) {
      //       await reportSectionRef.current.triggerGeneration(false);
      //     }
      //     return;
      //   }
      // } catch (error) {
      //   console.log('API调用失败，显示示例报告:', error);
      // }

      // 如果没有已有报告，生成新报告
      const result = await indexAIAnalysisService.generateIndexAIReport(
        indexInfo.code,
        {
          index_name: indexInfo.name,
          force_regenerate: true
        }
      );

      if (result.success) {
        console.log('指数AI分析报告任务已启动:', indexInfo.name);
        
        // 如果立即返回了报告内容，直接显示
        if (result.report_content) {
          setIndexReport(result.report_content);
          if (reportSectionRef.current) {
            await reportSectionRef.current.triggerGeneration(false);
          }
        } else {
          // 否则开始轮询查询报告状态
          await pollForReport(indexInfo.code);
        }
      } else {
        throw new Error(result.message || '指数AI分析报告生成失败');
      }

    } catch (error) {
      console.error('生成指数AI分析报告失败:', error);
      setIndexReportError(error instanceof Error ? error.message : '生成指数AI分析报告失败');
    } finally {
      setIsGeneratingIndexReport(false);
    }
  }, [indexInfo]);

  // 轮询查询报告状态
  const pollForReport = useCallback(async (indexCode: string) => {
    const maxAttempts = 30; // 最多轮询30次
    const pollInterval = 2000; // 每2秒轮询一次
    
    for (let attempt = 0; attempt < maxAttempts; attempt++) {
      try {
        const report = await indexAIAnalysisService.getIndexAIReport(indexCode);
        
        if (report && report.analysis_report) {
          console.log('指数AI分析报告生成完成:', indexCode);
          setIndexReport(report.analysis_report);
          if (reportSectionRef.current) {
            await reportSectionRef.current.triggerGeneration(false);
          }
          return;
        }
        
        // 等待下次轮询
        await new Promise(resolve => setTimeout(resolve, pollInterval));
      } catch (error) {
        console.error('轮询报告状态失败:', error);
        break;
      }
    }
    
    // 轮询超时
    setIndexReportError('报告生成超时，请稍后重试');
  }, []);

  const clearIndexReportContent = useCallback(() => {
    setIndexReport(null);
    setIndexReportError(null);
    setShowIndexAIReport(false);
    if (reportSectionRef.current) {
      reportSectionRef.current.clearContent();
    }
  }, []);

  // KNN预测相关函数 - 重构为智能预测结果展示
  const handleGetKNNPrediction = useCallback(async (mode: 'auto' | 'refresh' = 'auto') => {
    if (!analysisData || !indexInfo) {
      setKnnPredictionError('请先加载趋势分析数据');
      return;
    }

    setIsGeneratingPrediction(true);
    setKnnPredictionError(null);
    setShowKNNPrediction(true);

    try {
      const { dataType, dataCode } = detectDataTypeAndCode();
      
      console.log(`🎯 智能预测结果展示 - 模式: ${mode}`, {
        dataType,
        dataCode,
        indexName: indexInfo.name
      });

      if (mode === 'auto') {
        // 自动模式：直接加载相关预测结果
        await loadRelevantKnnPredictions();
        
        // 创建兼容的预测结果摘要
        if (knnBatchResults.length > 0) {
          const summaryResult = {
            stock_code: dataCode,
            stock_name: indexInfo.name,
            current_price: knnBatchResults[0]?.current_price || 0,
            predictions: knnBatchResults.slice(0, 4).map((item, index) => ({
              prediction_id: `batch_${item.stock_code}_${index}`,
              prediction_days: [1, 2, 3, 7][index] || 1,
              predicted_price: item.prediction_1day || item.prediction_2day || item.prediction_3day || 0,
              predicted_change_percent: item.change_percent_1day || item.change_percent_2day || item.change_percent_3day || 0,
              confidence_score: item.confidence_3day || 0.5,
              predicted_direction: item.recommendation || 'neutral',
              direction_probability: item.confidence_3day || 0.5,
              consistency_score: 0.8,
              uncertainty_score: 0.2
            }))
          };
          
          setKnnPredictionResult(summaryResult as any);
        }
        
      } else if (mode === 'refresh') {
        // 刷新模式：重新执行批量预测
        const { default: knnBatchPredictService } = await import('../services/knnBatchPredictService');
        
        console.log('🔄 开始刷新预测结果...');
        const refreshResult = await knnBatchPredictService.refreshPredictions(dataType, dataCode);
        
        if (refreshResult.success && refreshResult.data?.relevantPredictions) {
          console.log(`✅ 刷新成功: ${refreshResult.data.relevantPredictions.length}条预测结果`);
          setKnnBatchResults(refreshResult.data.relevantPredictions);
          setShowKnnBatchTable(true);
          
          // 更新预测结果摘要
          const summaryResult = {
            stock_code: dataCode,
            stock_name: indexInfo.name,
            current_price: refreshResult.data.relevantPredictions[0]?.current_price || 0,
            predictions: refreshResult.data.relevantPredictions.slice(0, 4).map((item: any, index: number) => ({
              prediction_id: `batch_${item.stock_code}_${index}`,
              prediction_days: [1, 2, 3, 7][index] || 1,
              predicted_price: item.prediction_1day || item.prediction_2day || item.prediction_3day || 0,
              predicted_change_percent: item.change_percent_1day || item.change_percent_2day || item.change_percent_3day || 0,
              confidence_score: item.confidence_3day || 0.5,
              predicted_direction: item.recommendation || 'neutral',
              direction_probability: item.confidence_3day || 0.5,
              consistency_score: 0.8,
              uncertainty_score: 0.2
            }))
          };
          
          setKnnPredictionResult(summaryResult as any);
        } else {
          throw new Error(refreshResult.message || '刷新预测失败');
        }
      }
      
    } catch (error) {
      console.error('智能预测结果展示失败:', error);
      const errorMessage = error instanceof Error ? error.message : 'KNN预测失败';
      setKnnPredictionError(errorMessage);
      setShowKnnBatchTable(false);
    } finally {
      setIsGeneratingPrediction(false);
    }
  }, [analysisData, indexInfo, knnBatchResults]);

  // 智能数据类型检测函数
  const detectDataTypeAndCode = useCallback(() => {
    if (!indexInfo) return { dataType: 'unknown', dataCode: '' };
    
    // 检测是否为指数类型
    const indexCode = INDEX_TYPE_TO_CODE[indexType] || indexType;
    if (indexCode && indexInfo.code === indexCode) {
      return { dataType: 'index', dataCode: indexCode };
    }
    
    // 检测是否为股票类型（6位数字代码）
    if (/^\d{6}$/.test(indexInfo.code)) {
      return { dataType: 'stock', dataCode: indexInfo.code };
    }
    
    // 默认返回指数类型
    return { dataType: 'index', dataCode: indexCode };
  }, [indexInfo, indexType, INDEX_TYPE_TO_CODE]);

  // 智能预测结果加载函数
  const loadRelevantKnnPredictions = useCallback(async () => {
    if (!analysisData || !indexInfo) return;
    
    const { dataType, dataCode } = detectDataTypeAndCode();
    if (dataType === 'unknown') return;
    
    setIsLoadingKnnBatch(true);
    setKnnBatchError(null);
    
    try {
      console.log(`🔍 智能加载预测结果: dataType=${dataType}, dataCode=${dataCode}`);
      
      const { default: knnBatchPredictService } = await import('../services/knnBatchPredictService');
      const response = await knnBatchPredictService.getRelevantPredictions(dataType, dataCode);
      
      if (response.success && response.data && response.data.length > 0) {
        console.log(`✅ 智能加载成功: ${response.data.length}条预测结果`);
        setKnnBatchResults(response.data);
        setShowKnnBatchTable(true);
      } else {
        console.warn('⚠️ 智能加载: 暂无相关预测结果');
        setKnnBatchError('暂无相关预测结果，请先执行批量预测');
        setShowKnnBatchTable(false);
        
        // 降级显示：显示提示信息而不是错误
        setKnnBatchResults([]);
      }
    } catch (error) {
      console.error('❌ 智能加载失败:', error);
      const errorMessage = error instanceof Error ? error.message : '加载失败';
      setKnnBatchError(errorMessage);
      setShowKnnBatchTable(false);
      setKnnBatchResults([]);
      
      // 降级显示：提供友好的错误提示和解决方案
      if (errorMessage.includes('网络') || errorMessage.includes('fetch')) {
        setKnnBatchError('网络连接异常，请检查网络后重试');
      } else if (errorMessage.includes('404')) {
        setKnnBatchError('预测数据不存在，请先执行批量预测');
      } else if (errorMessage.includes('500')) {
        setKnnBatchError('服务器异常，请稍后重试');
      }
    } finally {
      setIsLoadingKnnBatch(false);
    }
  }, [analysisData, indexInfo, detectDataTypeAndCode]);

  // 监听iframe高度变化
  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      if (event.data.type === 'height-change') {
        const newHeight = event.data.data.height;
        console.log('收到高度变化消息:', newHeight);
        
        // 确保高度合理，最小400px，最大2000px
        const adjustedHeight = Math.max(400, Math.min(newHeight + 50, 2000));
        console.log('调整后高度:', adjustedHeight);
        setEditorHeight(adjustedHeight);
      }
    };

    window.addEventListener('message', handleMessage);
    return () => {
      window.removeEventListener('message', handleMessage);
    };
  }, []);

  // 渲染图表内容
  const renderChartContent = () => {
    if (!analysisData || !analysisData.klineData || analysisData.klineData.length === 0) {
      return (
        <div className="no-data-message">
          <div className="no-data-icon">📊</div>
          <h3>暂无数据</h3>
          <p>请检查数据源或联系管理员</p>
        </div>
      );
    }

    console.log('渲染图表内容:', {
      klineDataLength: analysisData.klineData.length,
      hasIndicators: !!analysisData.indicators,
      indicatorsKeys: analysisData.indicators ? Object.keys(analysisData.indicators) : [],
      movingAveragesLength: analysisData.movingAverages?.length,
      movingAverages: analysisData.movingAverages
    });

    return (
      <motion.div
        className="chart-container"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.5 }}
      >
        <CandlestickChart
          data={analysisData.klineData}
          period="daily"
          indicators={[]}
          movingAverages={analysisData.movingAverages || []}
          height={720}
          interactive={true}
          showVolume={true}
          showCrosshair={true}
          showMACD={false}
          showRSI={false}
          showKDJ={false}
          showBOLL={false}
          bollData={null}
        />
      </motion.div>
    );
  };

  console.log('MarketTrendAnalysisPage: 准备渲染组件');

  return (
    <V4PageWrapper
      title={indexInfo?.name || '市场趋势分析'}
      subtitle={`${indexInfo?.code || ''} - 技术指标分析`}
      showParticles={true}
      particleCount={45}
      backgroundColor="mesh"
      contentClassName="v4-market-trend-content"
    >
      <style>{`
        .v4-market-trend-content {
          padding: 0;
        }
        .v4-header-actions {
          display: flex;
          gap: 1rem;
          justify-content: center;
          margin-bottom: 1rem;
        }
        .v4-header-btn {
          padding: 0.625rem 1.25rem;
          background: linear-gradient(135deg, rgba(24, 144, 255, 0.2), rgba(114, 46, 209, 0.2));
          border: 1px solid rgba(24, 144, 255, 0.3);
          border-radius: 20px;
          color: #40A9FF;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
        }
        .v4-header-btn:hover {
          background: rgba(24, 144, 255, 0.3);
          border-color: rgba(24, 144, 255, 0.5);
          transform: translateY(-2px);
        }
      `}</style>

      {/* 页面头部按钮区 */}
      <div className="v4-header-actions">
        {onSettingsClick && (
          <button
            className="v4-header-btn"
            onClick={onSettingsClick}
          >
            ⚙️ 系统设置
          </button>
        )}
        {onBackToMain && (
          <button
            className="v4-header-btn"
            onClick={onBackToMain}
          >
            ← 返回首页
          </button>
        )}
      </div>
      <div className="market-trend-analysis-page" style={{padding: 0}}>
      {/* 页面头部 */}
      <div className="page-header">
        <div className="header-content">
          <div className="header-left">
            <h1 className="page-title">
              {indexInfo?.name || '市场趋势分析'}
            </h1>
            <p className="page-subtitle">
              {indexInfo?.code} - 技术指标分析
            </p>
          </div>
          <div className="header-right">
            {onSettingsClick && (
              <button 
                className="back-button"
                onClick={onSettingsClick}
                style={{ marginRight: '10px' }}
              >
                ⚙️ 系统设置
              </button>
            )}
            {onBackToMain && (
              <button 
                className="back-button"
                onClick={onBackToMain}
              >
                ← 返回首页
              </button>
            )}
          </div>
        </div>
      </div>

      {/* 主要内容区域 */}
      <div className="main-content">
        {/* 图表区域 */}
        <div className="chart-area-full">
          {/* 加载状态 */}
          {loading && (
            <div className="loading-overlay">
              <div className="loading-content">
                <div className="loading-spinner" />
                <p>正在加载市场分析数据...</p>
              </div>
            </div>
          )}

          {/* 错误消息 */}
          {error && (
            <div className="error-message">
              <div className="error-icon">⚠️</div>
              <h3>加载失败</h3>
              <p>{error}</p>
              <button className="retry-button" onClick={fetchMarketAnalysisData}>
                重试
              </button>
            </div>
          )}


          {/* 图表内容 */}
          <ErrorBoundary>
            {renderChartContent()}
          </ErrorBoundary>
        </div>
      </div>

      {/* AI分析和KNN预测容器 */}
      <div className="ai-analysis-container">
        {/* 按钮组 */}
        <div className="analysis-buttons-group">
          {/* KNN预测按钮 */}
          <div className="knn-prediction-controls">
            <div className="knn-prediction-buttons">
              <button
                className="knn-prediction-button primary"
                onClick={() => handleGetKNNPrediction('auto')}
                disabled={isGeneratingPrediction || !analysisData}
              >
                {isGeneratingPrediction ? (
                  <>
                    <span className="loading-spinner" />
                    加载中...
                  </>
                ) : (
                  <>
                    <span className="button-icon">🎯</span>
                    智能预测
                  </>
                )}
              </button>
              
              <button
                className="knn-prediction-button secondary"
                onClick={() => handleGetKNNPrediction('refresh')}
                disabled={isGeneratingPrediction || !analysisData}
              >
                {isGeneratingPrediction ? (
                  <>
                    <span className="loading-spinner" />
                    刷新中...
                  </>
                ) : (
                  <>
                    <span className="button-icon">🔄</span>
                    刷新预测
                  </>
                )}
              </button>
            </div>
            
            {!analysisData && (
              <div className="prediction-hint">
                💡 请先加载趋势分析数据
              </div>
            )}
            
            {knnPredictionError && (
              <div className="prediction-error">
                ❌ {knnPredictionError}
              </div>
            )}
            
            {knnBatchError && (
              <div className="prediction-error">
                ❌ {knnBatchError}
              </div>
            )}
          </div>
          
          {/* 指数AI分析报告按钮 */}
          <div className="index-ai-report-controls">
            <button
              className="index-ai-report-button"
              onClick={handleUpdateIndexAIReport}
              disabled={isGeneratingIndexReport || !indexInfo}
            >
              {isGeneratingIndexReport ? (
                <>
                  <span className="loading-spinner" />
                  生成中...
                </>
              ) : (
                <>
                  <span className="button-icon">📊</span>
                  更新分析报告
                </>
              )}
            </button>
            
            {!indexInfo && (
              <div className="report-hint">
                💡 请先加载指数信息
              </div>
            )}
            
            {indexReportError && (
              <div className="report-error">
                ❌ {indexReportError}
              </div>
            )}
          </div>

          {/* AI分析按钮 */}
          <div className="ai-analysis-controls">
            <button
              className="ai-analysis-button"
              onClick={handleGetAIAnalysis}
              disabled={isGeneratingAnalysis || !analysisData}
            >
              {isGeneratingAnalysis ? (
                <>
                  <span className="loading-spinner" />
                  生成中...
                </>
              ) : (
                <>
                  <span className="button-icon">🤖</span>
                  AI 分析
                </>
              )}
            </button>
            
            {!analysisData && (
              <div className="ai-analysis-hint">
                💡 请先加载趋势分析数据
              </div>
            )}
            
            {aiAnalysisError && (
              <div className="ai-analysis-error">
                ❌ {aiAnalysisError}
              </div>
            )}
          </div>
        </div>
        
        {/* KNN预测结果展示 */}
        <AnimatePresence>
          {showKNNPrediction && knnPredictionResult && (
            <motion.div
              className="knn-prediction-result"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.3 }}
            >
             <PredictionResultSummary
               prediction={knnPredictionResult}
             />
            </motion.div>
          )}
        </AnimatePresence>

        {/* KNN批量预测结果表格展示 */}
        <AnimatePresence>
          {showKnnBatchTable && (
            <motion.div
              className="knn-batch-results"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.3 }}
            >
              <div className="batch-results-header">
                <h3>📊 相关股票预测结果</h3>
                <p>基于当前指数的相关股票批量预测结果</p>
              </div>
              
              {knnBatchResults.length > 0 ? (
                <BatchPredictionTable
                  results={knnBatchResults}
                  isLoading={isLoadingKnnBatch}
                />
              ) : (
                <div className="empty-state">
                  <div className="empty-state-icon">📈</div>
                  <h4>暂无预测数据</h4>
                  <p>系统尚未对相关股票进行批量预测</p>
                  <div className="empty-state-actions">
                    <button 
                      className="action-button primary"
                      onClick={() => handleGetKNNPrediction('refresh')}
                      disabled={isGeneratingPrediction}
                    >
                      🔄 执行批量预测
                    </button>
                    <button 
                      className="action-button secondary"
                      onClick={() => setShowKnnBatchTable(false)}
                    >
                      ✕ 关闭
                    </button>
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {/* 指数AI分析报告展示 */}
        <AnimatePresence>
          {showIndexAIReport && (
            <motion.div
              className="index-ai-report-section"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.3 }}
            >
              {indexInfo && (
                <ReportDisplaySection
                  ref={reportSectionRef}
                  stockCode={indexInfo.code}
                  stockName={indexInfo.name}
                  reportType="index"
                  onReportUpdate={() => {}}
                  showControls={true}
                  compactMode={false}
                />
              )}
            </motion.div>
          )}
        </AnimatePresence>
        
        {/* Editor.md实例 - AI分析结果 */}
        <AnimatePresence>
          {showAIAnalysis && (
            <motion.div
              className="ai-analysis-editor"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.3 }}
            >
              <iframe
                ref={iframeRef}
                src="/markdown-editor.html?page_type=market-trend"
                style={{
                  width: '100%',
                  height: `${editorHeight}px`,
                  border: 'none',
                  borderRadius: '8px',
                  overflow: 'hidden'
                }}
                title={`${indexInfo?.name || '趋势分析'} AI报告`}
                allow="fullscreen"
              />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      </div>
    </V4PageWrapper>
  );
};

export default MarketTrendAnalysisPage;
