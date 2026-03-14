/**
 * AI分析卡片组件
 * ===================
 * 在"个股分析专家"页面中展示AI分析报告
 */

import React, { useState, useCallback, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import aiReportService, { AIReport } from '../../services/aiReportService';
import './AIAnalysisCard.css';

interface AIAnalysisCardProps {
  stockCode: string;
  stockName: string;
}

const AIAnalysisCard: React.FC<AIAnalysisCardProps> = ({
  stockCode,
  stockName,
}) => {
  const [report, setReport] = useState<AIReport | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [copySuccess, setCopySuccess] = useState<boolean>(false);

  /**
   * 加载AI报告
   */
  const loadReport = useCallback(async (code: string) => {
    if (!code) {
      setReport(null);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const reportData = await aiReportService.getReport(code);
      
      if (reportData) {
        setReport(reportData);
      } else {
        // 报告不存在，显示空状态（不显示错误）
        setReport(null);
        setError(null);
      }
    } catch (err) {
      console.error('加载AI报告失败:', err);
      // 网络错误等才显示错误
      const errorMessage = err instanceof Error ? err.message : '加载AI报告失败';
      setError(errorMessage);
      // 保留旧数据
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * 处理AI重新分析
   */
  const handleRegenerate = useCallback(async () => {
    if (!stockCode || !stockName) {
      setError('股票代码或名称不能为空');
      return;
    }

    setIsGenerating(true);
    setError(null);

    try {
      // 调用生成报告API
      await aiReportService.generateReport({
        stock_code: stockCode,
        stock_name: stockName,
        force_regenerate: true,
      });

      // 启动轮询
      aiReportService.startPolling(
        stockCode,
        (updatedReport) => {
          // 状态更新回调
          setReport(updatedReport);
        },
        (completedReport) => {
          // 完成回调
          setReport(completedReport);
          setIsGenerating(false);
        },
        (errorMessage) => {
          // 错误回调
          setError(errorMessage);
          setIsGenerating(false);
        }
      );
    } catch (err) {
      console.error('生成AI报告失败:', err);
      const errorMessage = err instanceof Error ? err.message : '生成AI报告失败';
      setError(errorMessage);
      setIsGenerating(false);
    }
  }, [stockCode, stockName]);

  /**
   * 处理复制报告内容
   */
  const handleCopy = useCallback(async () => {
    if (!report || !report.analysis_report) {
      return;
    }

    try {
      // 复制原始 Markdown 内容（不经过预处理）
      await navigator.clipboard.writeText(report.analysis_report);
      setCopySuccess(true);
      console.log('✅ [AI分析] 复制成功');
      
      // 2秒后重置复制状态
      setTimeout(() => {
        setCopySuccess(false);
      }, 2000);
    } catch (err) {
      console.error('❌ [AI分析] 复制失败:', err);
      alert('复制失败，请手动复制');
    }
  }, [report]);

  /**
   * 页面加载时自动获取报告
   */
  useEffect(() => {
    if (stockCode) {
      loadReport(stockCode);
    } else {
      setReport(null);
      setError(null);
    }
  }, [stockCode, loadReport]);

  /**
   * 组件卸载时清理轮询
   */
  useEffect(() => {
    return () => {
      if (stockCode) {
        aiReportService.stopPolling(stockCode);
      }
    };
  }, [stockCode]);

  /**
   * 渲染Markdown内容
   */
  const renderMarkdownContent = () => {
    if (!report || !report.analysis_report) {
      return null;
    }

    // 预处理内容：移除代码块包装（```markdown ... ```）
    let contentToRender = report.analysis_report || '';
    
    // 移除 ```markdown 包装
    const trimmedContent = contentToRender.trim();
    if (trimmedContent.startsWith('```markdown')) {
      // 检查是否以 ```markdown 开始和 ``` 结束
      if (trimmedContent.endsWith('```')) {
        // 移除开头的 ```markdown 和结尾的 ```
        const lines = trimmedContent.split('\n');
        if (lines.length >= 2 && lines[0].trim() === '```markdown' && lines[lines.length - 1].trim() === '```') {
          contentToRender = lines.slice(1, -1).join('\n').trim();
        }
      }
    }
    // 移除普通的 ``` 包装
    else if (trimmedContent.startsWith('```')) {
      const lines = trimmedContent.split('\n');
      if (lines.length >= 2 && lines[0].trim() === '```' && lines[lines.length - 1].trim() === '```') {
        contentToRender = lines.slice(1, -1).join('\n').trim();
      }
    }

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
            code: ({ node, inline, className, children, ...props }: any) => {
              if (inline) {
                return <code className="markdown-code" {...props}>{children}</code>;
              }
              return (
                <pre className="markdown-pre">
                  <code className={className} {...props}>{children}</code>
                </pre>
              );
            },
            blockquote: ({ children, ...props }) => (
              <blockquote className="markdown-blockquote" {...props}>{children}</blockquote>
            ),
            hr: ({ ...props }) => (
              <hr className="markdown-hr" {...props} />
            ),
          }}
        >
          {contentToRender}
        </ReactMarkdown>
      </div>
    );
  };

  return (
    <div className="ai-analysis-card-container">
      {/* 标题栏 */}
      <div className="ai-analysis-header">
        <div className="header-left">
          <span className="section-title">AI 分析</span>
          {stockCode && (
            <span className="stock-name-display">{stockName || stockCode}</span>
          )}
        </div>
        <div className="header-actions">
          <button
            className="ai-copy-button"
            onClick={handleCopy}
            disabled={!report || !report.analysis_report || loading}
            title="复制AI分析报告"
          >
            {copySuccess ? (
              <>
                <span className="copy-icon">✓</span>
                已复制
              </>
            ) : (
              <>
                <span className="copy-icon">📋</span>
                复制
              </>
            )}
          </button>
          <button
            className="ai-regenerate-button"
            onClick={handleRegenerate}
            disabled={isGenerating || !stockCode}
            title="重新生成AI分析报告"
          >
            {isGenerating ? (
              <>
                <span className="loading-spinner" />
                生成中...
              </>
            ) : (
              'AI 重新分析'
            )}
          </button>
        </div>
      </div>

      {/* 错误信息 */}
      {error && (
        <div className="ai-analysis-error">
          <span className="error-icon">⚠️</span>
          <span className="error-message">{error}</span>
        </div>
      )}

      {/* 加载状态 */}
      {loading && (
        <div className="ai-analysis-loading">
          <span className="loading-spinner" />
          <span>加载AI分析报告...</span>
        </div>
      )}

      {/* 报告内容 */}
      {!loading && report && report.analysis_report && (
        <div className="ai-analysis-content">
          {renderMarkdownContent()}
        </div>
      )}

      {/* 空状态 */}
      {!loading && !report && !error && stockCode && (
        <div className="ai-analysis-empty">
          <p>暂无AI分析报告</p>
          <p className="empty-hint">点击"AI 重新分析"按钮生成报告</p>
        </div>
      )}
    </div>
  );
};

export default AIAnalysisCard;
