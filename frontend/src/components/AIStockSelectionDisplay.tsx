/**
 * AI智能选股推荐展示组件
 * ======================
 * 
 * 功能：
 * - 显示AI智能选股推荐内容
 * - 支持Markdown格式渲染
 * - 自动刷新最新推荐内容
 * - 独立的样式系统，不与技术分析模块冲突
 * 
 * 作者: 股票分析大师团队
 * 版本: v2.0
 * 创建时间: 2025-01-15
 */

import React, { useState, useEffect, useCallback, forwardRef, useImperativeHandle } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import './AIStockSelectionDisplay.css';

interface AIStockSelectionDisplayProps {
  onContentUpdate?: (content: string) => void;
  autoRefresh?: boolean;
  refreshInterval?: number; // 毫秒
  showRefreshButton?: boolean;
  compactMode?: boolean;
}

export interface AIStockSelectionDisplayRef {
  refreshContent: () => Promise<void>;
  getCurrentContent: () => string | null;
}

interface AIRecommendation {
  id: number;
  created_at: string;
  updated_at: string;
  ai_recommendation_content: string;
  analysis_type: string;
  model_used: string;
  stocks_analyzed: number;
  data_source: string;
  status: string;
  error_message?: string;
  analysis_duration_ms?: number;
  memory_usage_mb?: number;
  progress_percentage?: number;
  processed_stocks?: number;
  total_stocks?: number;
}

interface ProgressData {
  progress_percentage: number;
  processed_stocks: number;
  total_stocks: number;
  status: 'processing' | 'completed' | 'failed';
  content_length?: number;
  content_preview?: string;
}

const AIStockSelectionDisplay: React.FC<AIStockSelectionDisplayProps> = forwardRef<
  AIStockSelectionDisplayRef,
  AIStockSelectionDisplayProps
>(({
  onContentUpdate,
  autoRefresh = true,
  refreshInterval = 30000, // 30秒
  showRefreshButton = true,
  compactMode = false
}, ref) => {
  const [recommendation, setRecommendation] = useState<AIRecommendation | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastRefreshTime, setLastRefreshTime] = useState<Date | null>(null);
  const [currentRecordId, setCurrentRecordId] = useState<number | null>(null);
  const [progress, setProgress] = useState<{progress: number; processed: number; total: number} | null>(null);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);

  // 暴露给父组件的方法
  useImperativeHandle(ref, () => ({
    refreshContent: fetchLatestRecommendation,
    getCurrentContent: () => recommendation?.ai_recommendation_content || null
  }));

  // 获取最新AI推荐内容
  const fetchLatestRecommendation = useCallback(async () => {
    // 如果正在生成新推荐，不获取旧数据
    if (isGenerating) {
      console.log('正在生成新推荐，跳过获取最新推荐');
      return;
    }
    
    try {
      setLoading(true);
      setError(null);

      const response = await fetch('/api/v1/ai-stock-selection/latest');
      const result = await response.json();

      if (result.success && result.data) {
        // 验证内容不为空
        if (!result.data.ai_recommendation_content || result.data.ai_recommendation_content.trim().length === 0) {
          console.warn('AI推荐内容为空，不显示');
          setError('AI推荐内容为空');
          return;
        }
        
        setRecommendation(result.data);
        setLastRefreshTime(new Date());
        
        // 通知父组件内容更新
        if (onContentUpdate) {
          onContentUpdate(result.data.ai_recommendation_content);
        }
      } else {
        setError(result.message || '没有找到AI推荐内容');
      }
    } catch (err) {
      console.error('获取AI推荐内容失败:', err);
      setError('获取AI推荐内容失败，请检查网络连接');
    } finally {
      setLoading(false);
    }
  }, [onContentUpdate, isGenerating]);

  // 获取进度信息
  const fetchProgress = useCallback(async (recordId: number): Promise<ProgressData | null> => {
    try {
      const response = await fetch(`/api/v1/ai-stock-selection/progress/${recordId}`);
      const result = await response.json();
      
      if (result.success && result.data) {
        const progressData: ProgressData = {
          progress_percentage: result.data.progress_percentage || 0,
          processed_stocks: result.data.processed_stocks || 0,
          total_stocks: result.data.total_stocks || 0,
          status: result.data.status,
          content_length: result.data.content_length || 0,
          content_preview: result.data.content_preview
        };
        
        setProgress({
          progress: progressData.progress_percentage,
          processed: progressData.processed_stocks,
          total: progressData.total_stocks
        });
        
        return progressData;
      }
      return null;
    } catch (err) {
      console.error('获取进度失败:', err);
      return null;
    }
  }, []);

  // 通过recordId获取完整记录信息
  const fetchRecordById = useCallback(async (recordId: number): Promise<AIRecommendation | null> => {
    try {
      const response = await fetch(`/api/v1/ai-stock-selection/latest`);
      const result = await response.json();
      
      if (result.success && result.data && result.data.id === recordId) {
        return result.data;
      }
      
      // 如果latest接口返回的不是当前记录，通过progress接口获取
      const progressData = await fetchProgress(recordId);
      if (progressData && progressData.status === 'completed' && progressData.content_length && progressData.content_length > 0) {
        // 需要获取完整内容，再次调用latest接口
        const latestResponse = await fetch(`/api/v1/ai-stock-selection/latest`);
        const latestResult = await latestResponse.json();
        if (latestResult.success && latestResult.data) {
          return latestResult.data;
        }
      }
      
      return null;
    } catch (err) {
      console.error('获取记录详情失败:', err);
      return null;
    }
  }, [fetchProgress]);

  // 轮询直到内容准备就绪
  const pollUntilContentReady = useCallback(async (
    recordId: number,
    maxPollTime: number = 300000, // 5分钟
    pollInterval: number = 2000   // 2秒
  ): Promise<void> => {
    const startTime = Date.now();
    
    const poll = async (): Promise<void> => {
      // 检查是否超时
      if (Date.now() - startTime > maxPollTime) {
        setLoading(false);
        setIsGenerating(false);
        setError('AI推荐生成超时，请稍后重试');
        return;
      }
      
      const progressData = await fetchProgress(recordId);
      
      if (!progressData) {
        // 如果获取进度失败，继续轮询
        setTimeout(poll, pollInterval);
        return;
      }
      
      // 检查状态
      if (progressData.status === 'failed') {
        setLoading(false);
        setIsGenerating(false);
        setError('AI推荐生成失败');
        return;
      }
      
      // 如果状态是completed且内容长度大于0，则获取完整内容
      if (progressData.status === 'completed' && progressData.content_length && progressData.content_length > 0) {
        const record = await fetchRecordById(recordId);
        if (record && record.ai_recommendation_content && record.ai_recommendation_content.length > 0) {
          setProgress({progress: 100, processed: progressData.total_stocks, total: progressData.total_stocks});
          setRecommendation(record);
          setLastRefreshTime(new Date());
          setLoading(false);
          setIsGenerating(false);
          
          // 通知父组件内容更新
          if (onContentUpdate) {
            onContentUpdate(record.ai_recommendation_content);
          }
          return;
        }
      }
      
      // 如果状态是processing或内容还未准备好，继续轮询并更新进度
      if (progressData.status === 'processing' || !progressData.content_length || progressData.content_length === 0) {
        // 更新进度显示（fetchProgress已经更新了progress状态，这里可以再次确认）
        setTimeout(poll, pollInterval);
        return;
      }
      
      // 其他情况继续轮询
      setTimeout(poll, pollInterval);
    };
    
    // 开始轮询
    await poll();
  }, [fetchProgress, fetchRecordById, onContentUpdate]);

  // 生成新的AI推荐
  const generateNewRecommendation = useCallback(async () => {
    try {
      // 首先清除内容展示区内容
      setRecommendation(null);
      setLastRefreshTime(null);
      setError(null);
      setProgress(null);
      
      // 设置加载状态，确保UI立即显示加载提示
      setLoading(true);
      setIsGenerating(true);

      // 调用生成新推荐的API
      const response = await fetch('/api/v1/ai-stock-selection/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      const result = await response.json();

      if (result.success && result.data) {
        const recordId = result.data.ai_record_id;
        setCurrentRecordId(recordId);
        
        // 显示初始进度
        setProgress({
          progress: 0,
          processed: 0,
          total: result.data.stocks_analyzed || 0
        });
        
        // 无论后端返回什么状态，都使用轮询机制确保内容已准备好
        // 这样可以避免数据库可见性延迟导致的内容为空问题
        await pollUntilContentReady(recordId);
      } else {
        setError(result.message || '生成AI推荐失败');
        setLoading(false);
        setIsGenerating(false);
      }
    } catch (err) {
      console.error('生成AI推荐失败:', err);
      setError('生成AI推荐失败，请检查网络连接');
      setLoading(false);
      setIsGenerating(false);
    }
  }, [pollUntilContentReady]);

  // 自动刷新
  useEffect(() => {
    if (autoRefresh) {
      // 只在非生成状态时立即获取
      if (!isGenerating) {
        fetchLatestRecommendation();
      }

      // 设置定时器，如果正在生成新内容，跳过自动刷新
      const interval = setInterval(() => {
        if (!isGenerating) {
          fetchLatestRecommendation();
        }
      }, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, refreshInterval, fetchLatestRecommendation, isGenerating]);

  // 手动刷新：生成新的AI推荐（完整流程）
  const handleManualRefresh = useCallback(async () => {
    await generateNewRecommendation();
  }, [generateNewRecommendation]);

  // 导出CSV功能
  const handleExportCSV = useCallback(() => {
    if (!recommendation || !recommendation.ai_recommendation_content) {
      alert('没有可导出的推荐内容');
      return;
    }

    try {
      // 解析Markdown表格
      const content = recommendation.ai_recommendation_content;
      
      // 查找表格部分（查找包含"强烈信号股票列表"的表格）
      // 匹配表格的开始（包含表头）到表格结束
      const tableRegex = /\|[\s\S]*?股票代码[\s\S]*?\|[\s\S]*?\n\|[\s\:-\|]*\n([\s\S]*?)(?=\n\n|\n\*\*|$|```)/;
      const tableMatch = content.match(tableRegex);
      
      if (!tableMatch) {
        alert('未找到可导出的表格数据');
        return;
      }

      // 提取完整的表格内容（包括表头行）
      const fullTableMatch = content.match(/\|[\s\S]*?股票代码[\s\S]*?\n\|[\s\:-\|]*\n[\s\S]*?(?=\n\n|\n\*\*|$|```)/);
      if (!fullTableMatch) {
        alert('表格格式不正确');
        return;
      }

      const tableContent = fullTableMatch[0];
      const lines = tableContent.split('\n')
        .filter(line => line.trim().startsWith('|'))
        .filter(line => !line.includes('---')); // 排除分隔行
      
      if (lines.length < 2) {
        alert('表格数据格式不正确');
        return;
      }

      // 解析表头（第一行）
      const headerLine = lines[0];
      const headerCells = headerLine.split('|')
        .map(h => h.trim())
        .filter(h => h && h.length > 0);
      
      // 移除Markdown格式标记
      const headers = headerCells.map(h => {
        return h.replace(/\*\*/g, '')
          .replace(/\*/g, '')
          .replace(/`/g, '')
          .trim();
      });

      // 解析数据行
      const dataRows: string[][] = [];
      for (let i = 1; i < lines.length; i++) {
        const rowLine = lines[i];
        const cells = rowLine.split('|')
          .map(c => c.trim())
          .filter((c, idx) => idx > 0 && idx < rowLine.split('|').length - 1) // 排除首尾空元素
          .map(c => {
            // 清理Markdown格式
            return c.replace(/\*\*/g, '')
              .replace(/\*/g, '')
              .replace(/`/g, '')
              .replace(/^★+$/, (match) => match) // 保留星号（信号强度）
              .trim();
          });
        
        // 只添加非空行
        if (cells.length > 0 && cells[0] && cells[0] !== '') {
          // 确保每行的列数与表头一致
          while (cells.length < headers.length) {
            cells.push('');
          }
          dataRows.push(cells.slice(0, headers.length));
        }
      }

      if (dataRows.length === 0) {
        alert('未找到可导出的数据行');
        return;
      }

      // 构建CSV内容
      const csvRows: string[] = [];
      
      // 添加标题行
      const escapedHeaders = headers.map(h => {
        const headerStr = String(h || '');
        if (headerStr.includes(',') || headerStr.includes('"') || headerStr.includes('\n')) {
          return `"${headerStr.replace(/"/g, '""')}"`;
        }
        return headerStr;
      });
      csvRows.push(escapedHeaders.join(','));
      
      // 添加数据行
      dataRows.forEach(row => {
        // 处理包含逗号的字段，用引号包裹
        const escapedRow = row.map(cell => {
          const cellStr = String(cell || '');
          if (cellStr.includes(',') || cellStr.includes('"') || cellStr.includes('\n')) {
            return `"${cellStr.replace(/"/g, '""')}"`;
          }
          return cellStr;
        });
        csvRows.push(escapedRow.join(','));
      });

      const csvContent = csvRows.join('\n');
      
      // 添加BOM以支持中文Excel
      const BOM = '\uFEFF';
      const blob = new Blob([BOM + csvContent], { type: 'text/csv;charset=utf-8;' });
      
      // 创建下载链接
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      
      // 生成文件名（包含时间戳）
      const timestamp = new Date(recommendation.created_at).toISOString().split('T')[0];
      link.download = `AI智能选股推荐_${timestamp}.csv`;
      
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      
      console.log('CSV导出成功');
    } catch (error) {
      console.error('CSV导出失败:', error);
      alert('导出CSV失败，请检查数据格式');
    }
  }, [recommendation]);

  // 渲染加载状态
  const renderLoadingState = () => (
    <motion.div
      className="ai-selection-loading"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <div className="loading-content">
        <div className="loading-spinner">
          <div className="spinner"></div>
        </div>
        <div className="loading-text">
          {progress && progress.total > 0 
            ? `正在生成AI智能选股推荐... ${progress.progress}% (${progress.processed}/${progress.total})` 
            : '正在生成AI智能选股推荐，请稍候...'}
        </div>
        {progress && (
          <div className="progress-container">
            <div className="progress-bar">
              <div 
                className="progress-fill" 
                style={{ width: `${progress.progress}%` }}
              ></div>
            </div>
            <div className="progress-text">
              {progress.processed} / {progress.total} 只股票已处理
            </div>
          </div>
        )}
      </div>
    </motion.div>
  );

  // 渲染错误状态
  const renderErrorState = () => (
    <motion.div
      className="ai-selection-error"
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
    >
      <div className="error-content">
        <div className="error-icon">⚠️</div>
        <div className="error-message">{error}</div>
        <button 
          className="retry-button"
          onClick={handleManualRefresh}
          disabled={loading}
        >
          🔄 重试
        </button>
      </div>
    </motion.div>
  );

  // 渲染空状态
  const renderEmptyState = () => (
    <motion.div
      className="ai-selection-empty"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <div className="empty-content">
        <div className="empty-icon">📊</div>
        <div className="empty-title">暂无AI推荐内容</div>
        <div className="empty-description">
          系统正在分析股票数据，请稍后刷新查看最新推荐
        </div>
        <button 
          className="refresh-button"
          onClick={handleManualRefresh}
          disabled={loading}
        >
          🔄 刷新智能选股
        </button>
      </div>
    </motion.div>
  );

  // 渲染推荐内容
  const renderRecommendationContent = () => {
    if (!recommendation) return null;

    return (
      <motion.div
        className="ai-selection-content"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20 }}
        transition={{ duration: 0.3 }}
      >
        {/* 推荐内容头部信息 */}
        <div className="recommendation-header">
          <div className="header-info">
            <h3 className="recommendation-title">🤖 AI智能选股推荐</h3>
            <div className="recommendation-meta">
              <span className="meta-item">
                📅 {new Date(recommendation.created_at).toLocaleString()}
              </span>
              <span className="meta-item">
                📊 分析股票: {recommendation.stocks_analyzed} 只
              </span>
              <span className="meta-item">
                ⚡ 耗时: {recommendation.analysis_duration_ms ? (recommendation.analysis_duration_ms / 1000).toFixed(2) : '0'}秒
              </span>
            </div>
          </div>
          <div className="header-actions">
            {recommendation && (
              <button 
                className="export-button"
                onClick={handleExportCSV}
                disabled={loading}
                title="导出CSV"
              >
                📥 导出 CSV
              </button>
            )}
            {showRefreshButton && (
              <button 
                className="refresh-button"
                onClick={handleManualRefresh}
                disabled={loading}
                title="刷新智能选股"
              >
                🔄 刷新智能选股
              </button>
            )}
          </div>
        </div>

        {/* 推荐内容主体 */}
        <div className="recommendation-body">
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
              {recommendation.ai_recommendation_content}
            </ReactMarkdown>
          </div>
        </div>

        {/* 最后更新时间 */}
        {lastRefreshTime && (
          <div className="last-refresh-time">
            最后更新: {lastRefreshTime.toLocaleString()}
          </div>
        )}
      </motion.div>
    );
  };

  return (
    <div className={`ai-stock-selection-display ${compactMode ? 'compact-mode' : ''}`}>
      <AnimatePresence mode="wait">
        {loading && renderLoadingState()}
        {!loading && error && renderErrorState()}
        {!loading && !error && !recommendation && renderEmptyState()}
        {!loading && !error && recommendation && renderRecommendationContent()}
      </AnimatePresence>
    </div>
  );
});

AIStockSelectionDisplay.displayName = 'AIStockSelectionDisplay';

export default AIStockSelectionDisplay;
