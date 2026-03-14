/**
 * AI报告展示区组件
 * ==================
 * 
 * 功能：
 * - 显示AI分析报告
 * - 支持预览/编辑模式切换
 * - 支持复制、保存功能
 * - 可折叠区域
 */

import React, { useState, useEffect, useCallback, forwardRef, useImperativeHandle } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import aiReportService, { AIReport } from '../services/aiReportService';
import './ReportDisplaySection.css';

interface ReportDisplaySectionProps {
  stockCode: string;
  stockName: string;
  reportType?: 'stock' | 'industry' | 'index';  // 修改：支持指数类型
  onReportUpdate?: (report: AIReport) => void;
  onUpdateReport?: () => void;
  showControls?: boolean; // 新增：控制按钮显示
  compactMode?: boolean;  // 新增：紧凑模式
  reportLoading?: boolean; // 新增：报告生成加载状态
  enableSmartRendering?: boolean; // 新增：启用智能渲染
  enablePerformanceOptimization?: boolean; // 新增：启用性能优化
}

export interface ReportDisplaySectionRef {
  triggerGeneration: (forceRegenerate?: boolean) => Promise<void>;
  clearContent: () => void; // 新增：清除内容方法
  // 新增方法
  copyToClipboard: () => Promise<void>;
  saveReport: () => Promise<void>;
  toggleViewMode: () => void;
}

const ReportDisplaySection = forwardRef<ReportDisplaySectionRef, ReportDisplaySectionProps>(({
  stockCode,
  stockName,
  reportType = 'stock',  // 默认为股票类型
  onReportUpdate,
  onUpdateReport,
  showControls = true,   // 默认显示控制按钮
  compactMode = false,    // 默认非紧凑模式
  reportLoading = false,  // 默认非加载状态
  enableSmartRendering = true, // 默认启用智能渲染
  enablePerformanceOptimization = true // 默认启用性能优化
}, ref) => {
  const [report, setReport] = useState<AIReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'preview' | 'edit'>('preview');
  const [editContent, setEditContent] = useState('');
  const [saving, setSaving] = useState(false);
  const [expanded, setExpanded] = useState(true); // 默认展开
  const [regenerating, setRegenerating] = useState(false); // 重新生成标记
  const [copySuccess, setCopySuccess] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // 加载报告（增强版，带错误分类处理）
  const loadReport = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      // 验证代码格式（支持股票和指数）
      if (reportType === 'stock') {
        // 支持股票代码（6位数字）和指数代码（如1A0001）
        if (!stockCode || stockCode.trim() === '') {
          throw new Error('代码不能为空');
        }
        // 检查是否为6位纯数字（股票）或包含字母的代码（指数）
        if (!(/^\d{6}$/.test(stockCode) || /^[A-Z0-9]{6}$/.test(stockCode))) {
          throw new Error(`代码格式不正确: ${stockCode}，应为6位数字（股票）或6位字母数字组合（指数）`);
        }
        if (!stockName || stockName.trim() === '') {
          throw new Error('名称不能为空');
        }
      } else if (reportType === 'index') {
        if (!stockCode || stockCode.trim() === '') {
          throw new Error('指数代码不能为空');
        }
        if (!stockName || stockName.trim() === '') {
          throw new Error('指数名称不能为空');
        }
      }
      
      let reportData: AIReport | null = null;
      
      // 根据报告类型选择不同的API
      if (reportType === 'industry') {
        if (!stockName || stockName.trim() === '') {
          throw new Error('行业名称不能为空');
        }
        reportData = await aiReportService.getIndustryReportByName(stockName);
      } else {
        reportData = await aiReportService.getReport(stockCode);
      }
      
      if (reportData) {
        console.log(`[ReportDisplaySection] 加载到报告:`, {
          stockCode,
          stockName,
          reportType,
          status: reportData.report_status
        });
        setReport(reportData);
        setEditContent(reportData.analysis_report || '');
        
        // 如果状态是generating，开始轮询（仅股票和指数报告支持轮询）
        if (reportData.report_status === 'generating' && (reportType === 'stock' || reportType === 'index')) {
          startPolling();
        }
      } else {
        console.log(`[ReportDisplaySection] 报告不存在:`, { stockCode, stockName, reportType });
        // 报告不存在，设置为空状态，不自动生成
        setReport(null);
      }
      
    } catch (err) {
      console.error('加载报告失败:', err);
      const errorMessage = err instanceof Error ? err.message : '加载报告失败';
      
      // 根据错误类型进行分类处理
      if (errorMessage.includes('网络') || errorMessage.includes('fetch')) {
        setError('网络连接异常，请检查网络后重试');
      } else if (errorMessage.includes('格式') || errorMessage.includes('代码')) {
        setError(errorMessage);
      } else if (errorMessage.includes('404') || errorMessage.includes('不存在')) {
        setError('报告不存在，请先生成报告');
      } else {
        setError(errorMessage);
      }
    } finally {
      setLoading(false);
    }
  }, [stockCode, stockName, reportType]);

  // 触发生成（增强版，带进度提示）
  const triggerGeneration = useCallback(async (forceRegenerate: boolean = false) => {
    try {
      // 行业报告不支持通过此方法生成，应该使用IndustryReportPage的handleUpdateReport
      if (reportType === 'industry') {
        console.log('行业报告请使用页面的"更新分析报告"按钮');
        setError('行业报告请使用页面的"更新分析报告"按钮');
        return;
      }
      
      // 如果是强制重新生成，清空当前报告并设置重新生成标记
      if (forceRegenerate) {
        console.log('开始重新生成报告:', stockCode);
        setRegenerating(true);
        setReport(null); // 清空旧报告
        setEditContent(''); // 清空编辑内容
      }
      
      setLoading(true);
      setError(null);
      
      // 显示生成进度提示
      setSuccessMessage('正在生成AI分析报告，请稍候...');
      
      await aiReportService.generateReport({
        stock_code: stockCode,
        stock_name: stockName,
        force_regenerate: forceRegenerate
      });
      
      // 开始轮询状态
      startPolling();
      
    } catch (err) {
      console.error('触发生成失败:', err);
      const errorMessage = err instanceof Error ? err.message : '触发生成失败';
      
      // 根据错误类型提供不同的解决建议
      if (errorMessage.includes('网络') || errorMessage.includes('fetch')) {
        setError('网络连接异常，请检查网络后重试');
        setSuccessMessage('网络异常，请检查网络连接');
      } else if (errorMessage.includes('AI服务') || errorMessage.includes('超时')) {
        setError('AI服务暂时不可用，请稍后重试');
        setSuccessMessage('AI服务繁忙，请稍后重试');
      } else if (errorMessage.includes('数据')) {
        setError('数据异常，请刷新页面后重试');
        setSuccessMessage('数据异常，请刷新页面');
      } else {
        setError(errorMessage);
        setSuccessMessage('生成失败，请重试');
      }
      
      setLoading(false);
      setRegenerating(false); // 重置重新生成标记
    }
  }, [stockCode, stockName, reportType]);

  // 清除内容方法
  const clearContent = useCallback(() => {
    console.log('清除报告内容');
    setReport(null);
    setEditContent('');
    setError(null);
    setLoading(false);
    setRegenerating(false);
  }, []);

  // 自动调整textarea高度
  const adjustTextareaHeight = useCallback((textarea: HTMLTextAreaElement) => {
    textarea.style.height = 'auto';
    textarea.style.height = Math.max(400, textarea.scrollHeight) + 'px';
  }, []);

  // 处理编辑内容变化
  const handleEditChange = useCallback((e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setEditContent(e.target.value);
    adjustTextareaHeight(e.target);
  }, [adjustTextareaHeight]);

  // 当编辑内容变化时，自动调整textarea高度
  useEffect(() => {
    if (viewMode === 'edit' && editContent) {
      const textarea = document.querySelector('.markdown-editor') as HTMLTextAreaElement;
      if (textarea) {
        adjustTextareaHeight(textarea);
      }
    }
  }, [editContent, viewMode, adjustTextareaHeight]);

  // 开始轮询（增强版，带进度提示）
  const startPolling = useCallback(() => {
    aiReportService.startPolling(
      stockCode,
      (updatedReport) => {
        // 状态更新回调
        setReport(updatedReport);
        setEditContent(updatedReport.analysis_report || '');
        
        // 更新进度提示
        if (updatedReport.report_status === 'generating') {
          setSuccessMessage('AI正在分析技术指标，请稍候...');
        }
      },
      (completedReport) => {
        // 完成回调
        console.log('报告生成完成:', stockCode);
        setReport(completedReport);
        setEditContent(completedReport.analysis_report || '');
        setLoading(false);
        setRegenerating(false); // 重置重新生成标记
        setSuccessMessage('AI分析报告生成成功！');
        
        // 3秒后清除成功消息
        setTimeout(() => setSuccessMessage(null), 3000);
        
        onReportUpdate?.(completedReport);
      },
      (errorMsg) => {
        // 错误回调
        console.error('报告生成失败:', errorMsg);
        setError(errorMsg);
        setLoading(false);
        setRegenerating(false); // 重置重新生成标记
        
        // 根据错误类型提供不同的解决建议
        if (errorMsg.includes('超时')) {
          setSuccessMessage('生成超时，请重试');
        } else if (errorMsg.includes('网络')) {
          setSuccessMessage('网络异常，请检查网络后重试');
        } else if (errorMsg.includes('AI服务')) {
          setSuccessMessage('AI服务暂时不可用，请稍后重试');
        } else {
          setSuccessMessage('生成失败，请重试');
        }
        
        // 5秒后清除消息
        setTimeout(() => setSuccessMessage(null), 5000);
      }
    );
  }, [stockCode, onReportUpdate]);

  // 初始加载
  useEffect(() => {
    loadReport();

    return () => {
      // 组件卸载时停止轮询
      aiReportService.stopPolling(stockCode);
    };
  }, [stockCode, loadReport]);

  // 切换视图模式
  const toggleViewMode = useCallback(() => {
    if (viewMode === 'preview') {
      setViewMode('edit');
    } else {
      setViewMode('preview');
    }
  }, [viewMode]);

  // 复制内容
  const handleCopy = useCallback(async () => {
    try {
      const content = report?.analysis_report || '';
      await navigator.clipboard.writeText(content);
      setCopySuccess(true);
      setTimeout(() => setCopySuccess(false), 2000);
    } catch (err) {
      console.error('复制失败:', err);
      alert('复制失败');
    }
  }, [report?.analysis_report]);

  // 保存编辑
  const handleSave = useCallback(async () => {
    try {
      setSaving(true);
      
      let updatedReport: AIReport;
      
      // 根据报告类型选择不同的API
      if (reportType === 'industry') {
        updatedReport = await aiReportService.updateIndustryReport(
          stockCode,  // 行业ID
          editContent,
          stockName   // 行业名称（用于创建新记录）
        );
      } else {
        updatedReport = await aiReportService.updateReportContent(
          stockCode,
          editContent
        );
      }
      
      setReport(updatedReport);
      setViewMode('preview');
      onReportUpdate?.(updatedReport);
    } catch (err) {
      console.error('保存失败:', err);
      alert('保存失败: ' + (err instanceof Error ? err.message : '未知错误'));
    } finally {
      setSaving(false);
    }
  }, [reportType, stockCode, editContent, stockName, onReportUpdate]);

  // 暴露方法给父组件
  useImperativeHandle(ref, () => ({
    triggerGeneration,
    clearContent,
    copyToClipboard: handleCopy,
    saveReport: handleSave,
    toggleViewMode
  }), [triggerGeneration, clearContent, handleCopy, handleSave, toggleViewMode]);

  // 渲染重新生成中状态
  if (regenerating && loading && !report) {
    return (
      <div className="report-display-section regenerating">
        <div className="regenerating-content">
          <div className="spinner" />
          <p className="regenerating-title">🔄 正在重新生成AI分析报告</p>
          <p className="regenerating-hint">
            系统正在重新分析技术指标数据，预计需要 30-60 秒
          </p>
          <p className="regenerating-sub-hint">
            请保持页面打开，报告生成完成后将自动显示
          </p>
        </div>
      </div>
    );
  }

  // 渲染首次加载状态
  if (loading && !report) {
    return (
      <div className="report-display-section loading">
        <div className="loading-content">
          <div className="spinner" />
          <p>正在加载AI分析报告...</p>
        </div>
      </div>
    );
  }

  // 渲染错误状态
  if (error && !report) {
    return (
      <div className="report-display-section error">
        <div className="error-content">
          <p className="error-message">❌ {error}</p>
          <button onClick={loadReport} className="retry-button">
            重试
          </button>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      className={`report-display-section ${expanded ? 'expanded' : 'collapsed'}`}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      {/* 成功消息 */}
      {successMessage && (
        <motion.div
          className="success-message"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
        >
          ✅ {successMessage}
        </motion.div>
      )}

      {/* 标题栏 */}
      <div className="report-header">
        <div className="header-left" onClick={() => setExpanded(!expanded)}>
          <h3 className="report-title">
            <span className="icon">📊</span>
            {reportType === 'industry' ? `【${stockName}】行业分析报告` :
             reportType === 'index' ? `【${stockName}】指数分析报告` :
             'AI 技术分析报告'}
            {report?.report_status === 'generating' && (
              <span className="status-badge generating">生成中...</span>
            )}
            {report?.report_status === 'completed' && (
              <span className="status-badge completed">✓</span>
            )}
          </h3>
        </div>

        <div className="header-right">
          {/* 复制按钮 */}
          <button
            className="header-button copy-button"
            onClick={(e) => {
              e.stopPropagation();
              handleCopy();
            }}
            disabled={copySuccess}
            title="复制报告内容"
          >
            {copySuccess ? '✓ 已复制' : '📋 复制'}
          </button>

          {/* 行业报告专用按钮 */}
          {reportType === 'industry' && (
            <>
              {onUpdateReport && report?.report_status === 'completed' && (
                <button className="header-button update-button" onClick={(e) => {
                  e.stopPropagation();
                  onUpdateReport();
                }}>
                  🔄 更新分析报告
                </button>
              )}
            </>
          )}
          
          {/* 技术分析报告专用按钮 */}
          {reportType === 'stock' && (
            <>
              {onUpdateReport && (
                <button 
                  className={`header-button update-technical-report-button ${reportLoading ? 'loading' : ''}`}
                  onClick={(e) => {
                    e.stopPropagation();
                    if (!reportLoading) {
                      onUpdateReport();
                    }
                  }}
                  disabled={reportLoading}
                >
                  {reportLoading ? (
                    <>
                      <span className="loading-spinner">⏳</span>
                      生成中...
                    </>
                  ) : (
                    <>
                      🔄 更新技术分析报告
                    </>
                  )}
                </button>
              )}
            </>
          )}
          
          <motion.div
            className="expand-icon"
            animate={{ rotate: expanded ? 180 : 0 }}
            transition={{ duration: 0.2 }}
            onClick={(e) => {
              e.stopPropagation();
              setExpanded(!expanded);
            }}
          >
            ▼
          </motion.div>
        </div>
      </div>

      {/* 内容区域 */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            className="report-content"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: "easeInOut" }}
            style={{ 
              overflow: 'visible',
              height: 'auto', // 明确设置高度为auto
              maxHeight: 'none' // 确保没有最大高度限制
            }}
          >
            {/* 报告内容 */}
            {report?.report_status === 'generating' && (
              <div className="generating-status">
                <div className="spinner" />
                <p>正在生成AI分析报告，请稍候...</p>
                <p className="hint">预计需要 30-60 秒</p>
              </div>
            )}

            {report?.report_status === 'failed' && (
              <div className="failed-status">
                <p className="error-message">
                  ❌ 报告生成失败: {report.generation_error}
                </p>
                {reportType === 'stock' || reportType === 'index' ? (
                  <button onClick={() => triggerGeneration(false)} className="retry-button">
                    重新生成
                  </button>
                ) : (
                  <p className="hint">
                    请点击页面右上角的&quot;更新分析报告&quot;按钮重新生成
                  </p>
                )}
              </div>
            )}

            {report?.report_status === 'completed' && (
              <div className="report-body">
                {viewMode === 'preview' ? (
                  <div className="markdown-preview">
                    {(() => {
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
                      
                      console.log('ReportDisplaySection: 使用ReactMarkdown渲染报告', { 
                        reportType, 
                        originalLength: (report.analysis_report || '').length,
                        processedLength: contentToRender.length 
                      });
                      
                      return (
                        <ReactMarkdown
                          remarkPlugins={[remarkGfm]}
                          components={{
                        h1: ({ children, ...props }) => (
                          <h1 className="markdown-h1" {...props}>{children}</h1>
                        ),
                        h2: ({ children, ...props }) => (
                          <h2 className="markdown-h2" {...props}>{children}</h2>
                        ),
                        h3: ({ children, ...props }) => (
                          <h3 className="markdown-h3" {...props}>{children}</h3>
                        ),
                        h4: ({ children, ...props }) => (
                          <h4 className="markdown-h4" {...props}>{children}</h4>
                        ),
                        h5: ({ children, ...props }) => (
                          <h5 className="markdown-h5" {...props}>{children}</h5>
                        ),
                        h6: ({ children, ...props }) => (
                          <h6 className="markdown-h6" {...props}>{children}</h6>
                        ),
                        p: ({ children, ...props }) => (
                          <p className="markdown-p" {...props}>{children}</p>
                        ),
                        strong: ({ children, ...props }) => (
                          <strong className="markdown-strong" {...props}>{children}</strong>
                        ),
                        em: ({ children, ...props }) => (
                          <em className="markdown-em" {...props}>{children}</em>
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
                        blockquote: ({ children, ...props }) => (
                          <blockquote className="markdown-blockquote" {...props}>{children}</blockquote>
                        ),
                        code: ({ node, inline, className, children, ...props }: any) => {
                          if (inline) {
                            return <code className="markdown-inline-code" {...props}>{children}</code>;
                          }
                          return (
                            <pre className="markdown-code-block">
                              <code className={className} {...props}>{children}</code>
                            </pre>
                          );
                        },
                        table: ({ children, ...props }) => (
                          <div className="table-wrapper">
                            <table className="markdown-table" {...props}>{children}</table>
                          </div>
                        ),
                        thead: ({ children, ...props }) => (
                          <thead className="markdown-thead" {...props}>{children}</thead>
                        ),
                        tbody: ({ children, ...props }) => (
                          <tbody className="markdown-tbody" {...props}>{children}</tbody>
                        ),
                        tr: ({ children, ...props }) => (
                          <tr className="markdown-tr" {...props}>{children}</tr>
                        ),
                        th: ({ children, ...props }) => (
                          <th className="markdown-th" {...props}>{children}</th>
                        ),
                        td: ({ children, ...props }) => (
                          <td className="markdown-td" {...props}>{children}</td>
                        ),
                        a: ({ children, ...props }) => (
                          <a className="markdown-link" {...props}>{children}</a>
                        ),
                        hr: ({ ...props }) => (
                          <hr className="markdown-hr" {...props} />
                        )
                      }}
                    >
                      {contentToRender}
                        </ReactMarkdown>
                      );
                    })()}
                  </div>
                ) : (
                  <textarea
                    className="markdown-editor"
                    value={editContent}
                    onChange={handleEditChange}
                    placeholder="在此编辑报告内容..."
                  />
                )}
              </div>
            )}

            {/* 报告不存在状态 */}
            {!report && !loading && !error && (
              <div className="empty-status">
                <p className="empty-message">
                  📊 暂无AI分析报告
                </p>
                <p className="hint">
                  {reportType === 'stock' 
                    ? `股票 ${stockName}(${stockCode}) 的分析报告尚未生成`
                    : reportType === 'index'
                    ? `指数 ${stockName}(${stockCode}) 的分析报告尚未生成`
                    : `行业 ${stockName} 的分析报告尚未生成`
                  }
                </p>
                {(reportType === 'stock' || reportType === 'index') && (
                  <button 
                    onClick={() => triggerGeneration(false)} 
                    className="generate-button"
                    disabled={regenerating}
                  >
                    {regenerating ? '生成中...' : '🚀 生成分析报告'}
                  </button>
                )}
              </div>
            )}

            {/* 错误状态 */}
            {error && (
              <div className="error-status">
                <p className="error-message">
                  ❌ {error}
                </p>
                {(reportType === 'stock' || reportType === 'index') && (
                  <button 
                    onClick={() => loadReport()} 
                    className="retry-button"
                  >
                    🔄 重试
                  </button>
                )}
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
});

ReportDisplaySection.displayName = 'ReportDisplaySection';

export default ReportDisplaySection;

