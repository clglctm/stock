/**
 * AI KNN分析展示组件
 * ===================
 * 
 * 功能：
 * - 显示AI KNN分析报告内容
 * - 支持Markdown格式渲染
 * - 自动加载最新报告
 * - 支持复制功能
 * - 支持折叠/展开
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-27
 */

import React, { useState, useEffect, useCallback, forwardRef, useImperativeHandle } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import aiKnnReportService from '../services/aiKnnReportService';
import { AIKNNReport, ReportLoadingState } from '../types/aiKnnReport';
import './AIKNNAnalysisDisplay.css';

interface AIKNNAnalysisDisplayProps {
  /** 内容更新回调 */
  onContentUpdate?: (content: string) => void;
  /** 是否自动加载 */
  autoLoad?: boolean;
  /** 自定义CSS类名 */
  className?: string;
}

export interface AIKNNAnalysisDisplayRef {
  loadLatestReport: () => Promise<void>;
}

const AIKNNAnalysisDisplay = forwardRef<AIKNNAnalysisDisplayRef, AIKNNAnalysisDisplayProps>(({
  onContentUpdate,
  autoLoad = true,
  className = ''
}, ref) => {
  // 状态管理
  const [report, setReport] = useState<AIKNNReport | null>(null);
  const [loadingState, setLoadingState] = useState<ReportLoadingState>('idle');
  const [error, setError] = useState<string | null>(null);
  const [isExpanded, setIsExpanded] = useState<boolean>(true);
  const [copySuccess, setCopySuccess] = useState<boolean>(false);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [generatingProgress, setGeneratingProgress] = useState<string>('');

  /**
   * 加载最新报告
   */
  const loadLatestReport = useCallback(async () => {
    try {
      setLoadingState('loading');
      setError(null);

      console.log('🔄 [AI KNN分析] 开始加载最新报告...');
      const response = await aiKnnReportService.getLatestReport();

      if (response.success && response.data) {
        console.log('✅ [AI KNN分析] 成功加载报告，ID:', response.data.id);
        setReport(response.data);
        setLoadingState('success');

        // 通知父组件内容更新
        if (onContentUpdate) {
          onContentUpdate(response.data.ai_report);
        }
      } else {
        console.warn('⚠️ [AI KNN分析] 暂无报告:', response.message);
        setError(response.message || '暂无AI KNN分析报告');
        setLoadingState('error');
      }
    } catch (err) {
      console.error('❌ [AI KNN分析] 加载报告失败:', err);
      setError('加载AI KNN分析报告失败，请稍后重试');
      setLoadingState('error');
    }
  }, [onContentUpdate]);

  /**
   * 复制报告内容到剪贴板
   */
  const handleCopy = useCallback(async () => {
    if (!report) return;

    try {
      await navigator.clipboard.writeText(report.ai_report);
      setCopySuccess(true);
      console.log('✅ [AI KNN分析] 复制成功');
      
      // 2秒后重置复制状态
      setTimeout(() => {
        setCopySuccess(false);
      }, 2000);
    } catch (err) {
      console.error('❌ [AI KNN分析] 复制失败:', err);
      alert('复制失败，请手动复制');
    }
  }, [report]);

  /**
   * 切换折叠/展开状态
   */
  const toggleExpand = useCallback(() => {
    setIsExpanded(prev => !prev);
  }, []);

  /**
   * 生成报告并启动AI分析
   */
  const handleGenerateReport = useCallback(async () => {
    if (isGenerating) return;

    try {
      console.log('🔄 [AI KNN分析] 开始生成提示词...');
      
      // 清除当前报告内容
      setReport(null);
      setError(null);
      
      // 生成提示词
      setIsGenerating(true);
      setGeneratingProgress('正在生成提示词...');
      
      const promptResult = await aiKnnReportService.generatePrompt();
      
      if (!promptResult.success || !promptResult.prompt) {
        throw new Error(promptResult.message || '生成提示词失败');
      }
      
      console.log('✅ [AI KNN分析] 提示词生成成功，长度:', promptResult.prompt.length);
      
      // 直接启动AI分析任务
      console.log('🔄 [AI KNN分析] 开始执行AI分析...');
      setGeneratingProgress('正在启动AI分析任务...');
      
      // 调用启动AI分析的API
      const startResult = await aiKnnReportService.startAIAnalysis();
      
      if (!startResult.success) {
        throw new Error(startResult.message || '启动AI分析任务失败');
      }
      
      console.log('✅ [AI KNN分析] 任务启动成功，开始轮询状态...');
      setGeneratingProgress('AI分析任务已启动，正在处理中...');
      
      // 设置加载状态
      setLoadingState('loading');
      
      // 开始轮询状态
      let pollCount = 0;
      const maxPolls = 600;
      const pollInterval = 1000;
      
      const pollStatus = async (): Promise<boolean> => {
        if (pollCount >= maxPolls) {
          throw new Error('AI分析超时，请稍后重试');
        }
        
        pollCount++;
        
        try {
          const status = await aiKnnReportService.getAIAnalysisStatus();
          
          if (status.current_step) {
            setGeneratingProgress(status.current_step);
          }
          
          if (!status.is_running && status.report_id) {
            console.log('✅ [AI KNN分析] 任务完成，报告ID:', status.report_id);
            return true;
          }
          
          if (status.error) {
            throw new Error(status.error);
          }
          
          await new Promise(resolve => setTimeout(resolve, pollInterval));
          return await pollStatus();
          
        } catch (err) {
          console.error('❌ [AI KNN分析] 轮询状态失败:', err);
          throw err;
        }
      };
      
      await pollStatus();
      
      // 加载最新报告
      console.log('🔄 [AI KNN分析] 加载最新报告...');
      setGeneratingProgress('正在加载报告...');
      await loadLatestReport();
      
      console.log('✅ [AI KNN分析] 报告生成完成');
      
    } catch (err: any) {
      console.error('❌ [AI KNN分析] 生成报告失败:', err);
      const errorMessage = err.message || '生成报告失败，请稍后重试';
      setError(errorMessage);
      setLoadingState('error');
      
      // 如果是没有批量预测数据，提示用户
      if (errorMessage.includes('没有找到任何股票数据') || errorMessage.includes('数据库中没有找到任何批量预测数据')) {
        setError('请先完成批量预测，再生成AI分析报告');
      }
    } finally {
      setIsGenerating(false);
      setGeneratingProgress('');
    }
  }, [isGenerating, loadLatestReport]);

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
      loadLatestReport();
    }
  }, [autoLoad, loadLatestReport]);

  /**
   * 渲染加载状态
   */
  const renderLoadingState = () => (
    <div className="analysis-loading">
      <div className="loading-spinner" />
      <p>{generatingProgress || '正在加载AI KNN分析报告...'}</p>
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
      <p className="empty-message">暂无AI KNN分析报告</p>
      <p className="empty-hint">完成批量预测后，系统将自动生成AI分析报告</p>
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
            ),
            code: ({ children, ...props }) => (
              <code className="markdown-code" {...props}>{children}</code>
            ),
            pre: ({ children, ...props }) => (
              <pre className="markdown-pre" {...props}>{children}</pre>
            ),
            blockquote: ({ children, ...props }) => (
              <blockquote className="markdown-blockquote" {...props}>{children}</blockquote>
            ),
            hr: ({ ...props }) => (
              <hr className="markdown-hr" {...props} />
            ),
          }}
        >
          {report.ai_report}
        </ReactMarkdown>
      </div>
    );
  };

  return (
    <div className={`ai-knn-analysis-display ${className}`}>
      {/* 标题栏 */}
      <div className="analysis-header">
        <div className="header-left">
          <button 
            className="collapse-button" 
            onClick={toggleExpand}
            aria-label={isExpanded ? '折叠' : '展开'}
          >
            {isExpanded ? '▼' : '▶'}
          </button>
          <h3 className="header-title">
            🤖 AI KNN 分析报告
          </h3>
          {report && (
            <span className="report-time">
              {new Date(report.created_at).toLocaleString('zh-CN')}
            </span>
          )}
        </div>
        <div className="header-right">
          <button
            className="generate-button"
            onClick={handleGenerateReport}
            disabled={isGenerating || loadingState === 'loading'}
          >
            {isGenerating ? (
              <>
                <span className="loading-spinner" />
                生成中...
              </>
            ) : (
              '📝 生成报告'
            )}
          </button>
          {report && (
            <button
              className={`copy-button ${copySuccess ? 'success' : ''}`}
              onClick={handleCopy}
              disabled={copySuccess}
            >
              {copySuccess ? '✓ 已复制' : '📋 复制'}
            </button>
          )}
        </div>
      </div>

      {/* 内容区域 */}
      {isExpanded && (
        <div className="analysis-content">
          {loadingState === 'loading' && renderLoadingState()}
          {loadingState === 'error' && renderErrorState()}
          {loadingState === 'idle' && !report && renderEmptyState()}
          {loadingState === 'success' && !report && renderEmptyState()}
          {loadingState === 'success' && report && renderReportContent()}
        </div>
      )}
    </div>
  );
});

AIKNNAnalysisDisplay.displayName = 'AIKNNAnalysisDisplay';

export default AIKNNAnalysisDisplay;

