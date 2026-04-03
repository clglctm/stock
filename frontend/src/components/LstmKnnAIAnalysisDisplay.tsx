/**
 * LSTM-KNN AI分析展示组件
 * ========================
 * 
 * 功能：
 * - 显示LSTM-KNN AI分析报告内容
 * - 支持Markdown格式渲染
 * - 自动加载最新报告
 * - 支持复制功能
 * - 支持折叠/展开
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-28
 */

import React, { useState, useEffect, useCallback, forwardRef, useImperativeHandle } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import lstmKnnService from '../services/lstmKnnService';
import { LstmKnnAIReport } from '../types/lstmKnn';
import './LstmKnnAIAnalysisDisplay.css';

interface LstmKnnAIAnalysisDisplayProps {
  /** 内容更新回调 */
  onContentUpdate?: (content: string) => void;
  /** 是否自动加载 */
  autoLoad?: boolean;
  /** 自定义CSS类名 */
  className?: string;
  /** 重新AI 分析回调 */
  onReanalyze?: () => void;
  /** 重新AI 分析 loading 状态 */
  reanalyzeLoading?: boolean;
  /** 重新AI 分析禁用（如无交叉比对数据） */
  reanalyzeDisabled?: boolean;
}

export interface LstmKnnAIAnalysisDisplayRef {
  loadLatestReport: () => Promise<void>;
}

const LstmKnnAIAnalysisDisplay = forwardRef<LstmKnnAIAnalysisDisplayRef, LstmKnnAIAnalysisDisplayProps>(({
  onContentUpdate,
  autoLoad = true,
  className = '',
  onReanalyze,
  reanalyzeLoading = false,
  reanalyzeDisabled = false,
}, ref) => {
  // 状态管理
  const [report, setReport] = useState<LstmKnnAIReport | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [isExpanded, setIsExpanded] = useState<boolean>(true);
  const [copySuccess, setCopySuccess] = useState<boolean>(false);
  const [availableDates, setAvailableDates] = useState<string[]>([]);
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [loadingDates, setLoadingDates] = useState<boolean>(false);

  /**
   * 加载可用日期列表
   */
  const loadAvailableDates = useCallback(async () => {
    try {
      setLoadingDates(true);
      console.log('🔄 [LSTM-KNN AI分析] 开始加载日期列表...');
      const response = await lstmKnnService.getAvailableAIAnalysisDates();
      
      if (response.success && response.data) {
        console.log('✅ [LSTM-KNN AI分析] 成功加载日期列表，数量:', response.data.length);
        setAvailableDates(response.data);
      } else {
        console.warn('⚠️ [LSTM-KNN AI分析] 加载日期列表失败:', response.error);
        setAvailableDates([]);
      }
    } catch (err) {
      console.error('❌ [LSTM-KNN AI分析] 加载日期列表异常:', err);
      setAvailableDates([]);
    } finally {
      setLoadingDates(false);
    }
  }, []);

  /**
   * 加载最新报告
   */
  const loadLatestReport = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      setSelectedDate(null); // 重置选中日期

      console.log('🔄 [LSTM-KNN AI分析] 开始加载最新报告...');
      const response = await lstmKnnService.getLatestAIAnalysis();
      console.log('📥 [LSTM-KNN AI分析] API响应:', JSON.stringify(response, null, 2));

      // response.data 是 LstmKnnAIReportResponse，包含 success, data, error
      // response.data.data 才是实际的报告数据 LstmKnnAIReport
      if (response.success && response.data && response.data.success && response.data.data && response.data.data.id) {
        const reportData = response.data.data;
        console.log('✅ [LSTM-KNN AI分析] 成功加载报告，ID:', reportData.id);
        console.log('📄 [LSTM-KNN AI分析] 报告内容预览:', reportData.ai_report?.substring(0, 100));
        setReport(reportData);
        setLoading(false);

        // 通知父组件内容更新
        if (onContentUpdate) {
          onContentUpdate(reportData.ai_report);
        }
      } else {
        // 没有数据是正常情况，显示空状态而不是错误状态
        const errorMsg = response.data?.error || response.error || '暂无AI分析报告';
        console.log('ℹ️ [LSTM-KNN AI分析] 暂无报告:', errorMsg);
        setReport(null);
        setError(null); // 清空错误状态，显示空状态
        setLoading(false);
      }
    } catch (err) {
      // 真正的错误（网络错误、服务器错误等）才显示错误状态
      console.error('❌ [LSTM-KNN AI分析] 加载报告失败:', err);
      setError('加载AI分析报告失败，请稍后重试');
      setReport(null);
      setLoading(false);
    }
  }, [onContentUpdate]);

  /**
   * 根据日期加载报告
   */
  const loadReportByDate = useCallback(async (date: string) => {
    try {
      setLoading(true);
      setError(null);

      console.log('🔄 [LSTM-KNN AI分析] 开始加载日期报告:', date);
      const response = await lstmKnnService.getAIAnalysisByDate(date);
      console.log('📥 [LSTM-KNN AI分析] API响应:', JSON.stringify(response, null, 2));

      if (response.success && response.data && response.data.success && response.data.data && response.data.data.id) {
        const reportData = response.data.data;
        console.log('✅ [LSTM-KNN AI分析] 成功加载日期报告，ID:', reportData.id);
        setReport(reportData);
        setLoading(false);

        // 通知父组件内容更新
        if (onContentUpdate) {
          onContentUpdate(reportData.ai_report);
        }
      } else {
        const errorMsg = response.data?.error || response.error || `日期 ${date} 没有找到AI分析报告`;
        console.log('ℹ️ [LSTM-KNN AI分析] 日期报告不存在:', errorMsg);
        setError(errorMsg as string);
        setReport(null);
        setLoading(false);
      }
    } catch (err) {
      console.error('❌ [LSTM-KNN AI分析] 加载日期报告失败:', err);
      setError('加载AI分析报告失败，请稍后重试');
      setReport(null);
      setLoading(false);
    }
  }, [onContentUpdate]);

  /**
   * 处理日期选择变化
   */
  const handleDateChange = useCallback((date: string) => {
    if (!date) {
      // 选择"最新报告"
      setSelectedDate(null);
      loadLatestReport();
    } else {
      // 选择具体日期
      setSelectedDate(date);
      loadReportByDate(date);
    }
  }, [loadLatestReport, loadReportByDate]);

  /**
   * 复制报告内容到剪贴板
   */
  const handleCopy = useCallback(async () => {
    if (!report) return;

    try {
      await navigator.clipboard.writeText(report.ai_report);
      setCopySuccess(true);
      console.log('✅ [LSTM-KNN AI分析] 复制成功');
      
      // 2秒后重置复制状态
      setTimeout(() => {
        setCopySuccess(false);
      }, 2000);
    } catch (err) {
      console.error('❌ [LSTM-KNN AI分析] 复制失败:', err);
      alert('复制失败，请手动复制');
    }
  }, [report]);

  /**
   * 暴露方法给父组件
   */
  useImperativeHandle(ref, () => ({
    loadLatestReport
  }), [loadLatestReport]);

  /**
   * 组件挂载时自动加载
   */
  useEffect(() => {
    if (autoLoad) {
      loadAvailableDates(); // 加载日期列表
      loadLatestReport(); // 加载最新报告
    }
  }, [autoLoad, loadLatestReport, loadAvailableDates]);

  /**
   * 渲染加载状态
   */
  const renderLoadingState = () => (
    <div className="analysis-loading">
      <div className="loading-spinner" />
      <p>正在加载AI分析报告...</p>
    </div>
  );

  /**
   * 渲染错误状态
   */
  const renderErrorState = () => (
    <div className="analysis-error">
      <div className="error-icon">⚠️</div>
      <p className="error-message">{error}</p>
      <button className="retry-button" onClick={loadLatestReport}>
        重新加载
      </button>
    </div>
  );

  /**
   * 渲染空状态
   */
  const renderEmptyState = () => (
    <div className="analysis-empty">
      <div className="empty-icon">📊</div>
      <p className="empty-message">暂无AI分析报告</p>
      <p className="empty-hint">请先执行交叉比对，再点击「重新AI 分析」生成报告</p>
    </div>
  );

  /**
   * 渲染报告内容
   */
  const renderReportContent = () => {
    if (!report) return null;

    return (
      <div className="markdown-content">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            table: ({ children, ...props }) => (
              <div className="table-wrapper">
                <table {...props}>{children}</table>
              </div>
            ),
            thead: ({ children, ...props }) => (
              <thead className="table-header" {...props}>{children}</thead>
            ),
            tbody: ({ children, ...props }) => (
              <tbody className="table-body" {...props}>{children}</tbody>
            ),
            tr: ({ children, ...props }) => (
              <tr className="table-row" {...props}>{children}</tr>
            ),
            th: ({ children, ...props }) => (
              <th className="table-cell header-cell" {...props}>{children}</th>
            ),
            td: ({ children, ...props }) => (
              <td className="table-cell data-cell" {...props}>{children}</td>
            ),
            h1: ({ children, ...props }) => (
              <h1 className="markdown-h1" {...props}>{children}</h1>
            ),
            h2: ({ children, ...props }) => (
              <h2 className="markdown-h2" {...props}>{children}</h2>
            ),
            h3: ({ children, ...props }) => (
              <h3 className="markdown-h3" {...props}>{children}</h3>
            ),
            strong: ({ children, ...props }) => (
              <strong className="markdown-strong" {...props}>{children}</strong>
            ),
            em: ({ children, ...props }) => (
              <em className="markdown-em" {...props}>{children}</em>
            ),
            p: ({ children, ...props }) => (
              <p className="markdown-p" {...props}>{children}</p>
            ),
            ul: ({ children, ...props }) => (
              <ul className="markdown-ul" {...props}>{children}</ul>
            ),
            ol: ({ children, ...props }) => (
              <ol className="markdown-ol" {...props}>{children}</ol>
            ),
            li: ({ children, ...props }) => (
              <li className="markdown-li" {...props}>{children}</li>
            )
          }}
        >
          {report.ai_report}
        </ReactMarkdown>
      </div>
    );
  };

  return (
    <div className={`lstm-knn-ai-analysis-display ${className}`}>
      {/* 标题栏 */}
      <div className="analysis-header">
        <div className="header-left">
          <button
            className="collapse-button"
            onClick={() => setIsExpanded(!isExpanded)}
            aria-label={isExpanded ? '折叠' : '展开'}
          >
            {isExpanded ? '▼' : '▶'}
          </button>
          <h3 className="header-title">
            🤖 LSTM-KNN AI 分析报告
          </h3>
          {report && (
            <span className="report-time">
              {new Date(report.created_at).toLocaleString()}
            </span>
          )}
        </div>
        <div className="header-right">
          {onReanalyze && (
            <button
              className="reanalyze-button"
              onClick={onReanalyze}
              disabled={reanalyzeLoading || reanalyzeDisabled}
              title={reanalyzeDisabled ? '请先执行交叉比对' : undefined}
            >
              {reanalyzeLoading ? '分析中...' : '重新AI 分析'}
            </button>
          )}
          {report && (
            <>
              <select
                className="date-selector"
                value={selectedDate || ''}
                onChange={(e) => handleDateChange(e.target.value)}
                disabled={loadingDates || loading}
                title="选择报告日期"
              >
                <option value="">最新报告</option>
                {availableDates.map(date => (
                  <option key={date} value={date}>
                    {date}
                  </option>
                ))}
              </select>
              <button
                className="copy-button"
                onClick={handleCopy}
                title="复制报告内容"
              >
                {copySuccess ? '✅ 已复制' : '📋 复制'}
              </button>
            </>
          )}
        </div>
      </div>

      {/* 内容区域 */}
      {isExpanded && (
        <div className="analysis-content">
          {loading && renderLoadingState()}
          {!loading && error && renderErrorState()}
          {!loading && !error && !report && renderEmptyState()}
          {!loading && !error && report && renderReportContent()}
        </div>
      )}
    </div>
  );
});

LstmKnnAIAnalysisDisplay.displayName = 'LstmKnnAIAnalysisDisplay';

export default LstmKnnAIAnalysisDisplay;

