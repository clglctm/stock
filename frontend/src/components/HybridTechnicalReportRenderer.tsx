/**
 * 混合格式技术分析报告渲染器
 * ===========================
 *
 * 功能：
 * - 自动检测和处理混合格式内容（HTML + Markdown）
 * - 提供智能降级机制
 * - 支持实时内容预处理
 * - 优化的渲染性能
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import {
  contentProcessor,
  ContentAnalysis,
  ProcessedContent,
} from '../utils/contentProcessor';
import DOMPurify from 'dompurify';
import './HybridTechnicalReportRenderer.css';

interface HybridTechnicalReportRendererProps {
  content: string;
  className?: string;
  enableContentProcessing?: boolean;
  enableFallbackRendering?: boolean;
  enablePerformanceOptimization?: boolean;
  onRenderComplete?: (analysis: ContentAnalysis) => void;
  onRenderError?: (error: Error) => void;
  onContentProcessed?: (processed: ProcessedContent) => void;
}

interface RenderState {
  isProcessing: boolean;
  processedContent: ProcessedContent | null;
  analysis: ContentAnalysis | null;
  error: string | null;
  renderMode: 'smart' | 'fallback' | 'raw';
}

const HybridTechnicalReportRenderer: React.FC<
  HybridTechnicalReportRendererProps
> = ({
  content,
  className = '',
  enableContentProcessing = true,
  enableFallbackRendering = true,
  enablePerformanceOptimization = true,
  onRenderComplete,
  onRenderError,
  onContentProcessed,
}) => {
  const [renderState, setRenderState] = useState<RenderState>({
    isProcessing: false,
    processedContent: null,
    analysis: null,
    error: null,
    renderMode: 'smart',
  });

  // 内容处理
  const processContent = useCallback(async () => {
    if (!content) {
      setRenderState(prev => ({
        ...prev,
        isProcessing: false,
        processedContent: null,
        analysis: null,
        error: null,
        renderMode: 'raw',
      }));
      return;
    }

    try {
      setRenderState(prev => ({
        ...prev,
        isProcessing: true,
        error: null,
      }));

      // 分析内容格式
      const analysis = contentProcessor.analyzeContent(content);

      // 处理内容
      let processedContent = contentProcessor.processContent(content);

      console.log('HybridTechnicalReportRenderer - 原始内容:', content);
      console.log(
        'HybridTechnicalReportRenderer - 处理后内容:',
        processedContent.cleaned
      );

      // 将Markdown内容转换为HTML格式，并添加CSS类名
      let htmlContent = processedContent.cleaned;

      // 如果内容是Markdown格式或混合格式，需要转换为HTML
      if (
        processedContent.analysis.format === 'markdown' ||
        processedContent.analysis.format === 'plain' ||
        processedContent.analysis.format === 'mixed'
      ) {
        console.log('检测到Markdown格式内容，开始转换为HTML');

        // 转换Markdown为HTML
        htmlContent = htmlContent
          // 转换标题为HTML，添加CSS类名
          .replace(/^#{1,6}\s+(.+)$/gm, (match, text) => {
            const level = match.match(/^#+/)?.[0].length || 1;
            return `<h${level} class="hybrid-title h${level}">${text}</h${level}>`;
          })
          // 转换粗体为HTML，添加CSS类名
          .replace(
            /\*\*([^*]+)\*\*/g,
            '<strong class="hybrid-emphasis">$1</strong>'
          )
          // 转换斜体为HTML，添加CSS类名
          .replace(/\*([^*]+)\*/g, '<em class="hybrid-emphasis">$1</em>')
          // 转换列表为HTML，添加CSS类名
          .replace(/^-\s+(.+)$/gm, '<li class="hybrid-list-item">$1</li>')
          .replace(/^(\d+)\.\s+(.+)$/gm, '<li class="hybrid-list-item">$2</li>')
          // 转换段落，添加CSS类名（排除空行和已有标签的行）
          .replace(
            /^(?!<[h|l]|$|\s*$)(.+)$/gm,
            '<p class="hybrid-paragraph">$1</p>'
          )
          // 包装列表项，添加CSS类名
          .replace(
            /(<li class="hybrid-list-item">.*<\/li>)/gs,
            '<ul class="hybrid-list">$1</ul>'
          )
          // 清理空段落
          .replace(/<p class="hybrid-paragraph"><\/p>/g, '')
          .replace(/<p class="hybrid-paragraph">\s*<\/p>/g, '');
      } else {
        // 如果已经是HTML格式，只需要添加CSS类名
        console.log('检测到HTML格式内容，添加CSS类名');
        htmlContent = htmlContent
          // 为现有的HTML标签添加CSS类名
          .replace(/<h([1-6])([^>]*)>/g, '<h$1 class="hybrid-title h$1"$2>')
          .replace(/<p([^>]*)>/g, '<p class="hybrid-paragraph"$1>')
          .replace(/<strong([^>]*)>/g, '<strong class="hybrid-emphasis"$1>')
          .replace(/<em([^>]*)>/g, '<em class="hybrid-emphasis"$1>')
          .replace(/<ul([^>]*)>/g, '<ul class="hybrid-list"$1>')
          .replace(/<li([^>]*)>/g, '<li class="hybrid-list-item"$1>')
          .replace(
            /<table([^>]*)>/g,
            '<div class="table-container"><table class="hybrid-table"$1>'
          )
          .replace(/<\/table>/g, '</table></div>')
          .replace(/<thead([^>]*)>/g, '<thead class="hybrid-table-header"$1>')
          .replace(/<tbody([^>]*)>/g, '<tbody class="hybrid-table-body"$1>')
          .replace(/<tr([^>]*)>/g, '<tr class="hybrid-table-row"$1>')
          .replace(/<th([^>]*)>/g, '<th class="hybrid-table-cell header"$1>')
          .replace(/<td([^>]*)>/g, '<td class="hybrid-table-cell"$1>');
      }

      // 更新processedContent.cleaned
      processedContent.cleaned = htmlContent;

      // 如果内容已经从 Markdown 转换为 HTML，更新格式分析
      if (
        processedContent.analysis.format === 'markdown' ||
        processedContent.analysis.format === 'plain' ||
        processedContent.analysis.format === 'mixed'
      ) {
        processedContent.analysis.format = 'html';
        processedContent.analysis.hasHtmlTags = true;
      }

      console.log(
        'HybridTechnicalReportRenderer - 最终HTML内容:',
        processedContent.cleaned
      );
      console.log(
        'HybridTechnicalReportRenderer - 更新后的格式:',
        processedContent.analysis.format
      );

      // 添加测试元素来验证CSS样式是否正确应用
      if (processedContent.cleaned.trim() === '') {
        processedContent.cleaned = `
          <h1 class="hybrid-title h1">测试标题</h1>
          <p class="hybrid-paragraph">这是一个测试段落，应该显示为20px字体大小。</p>
          <ul class="hybrid-list">
            <li class="hybrid-list-item">测试列表项1</li>
            <li class="hybrid-list-item">测试列表项2</li>
          </ul>
          <strong class="hybrid-emphasis">这是测试强调文本</strong>
        `;
        console.log('添加了测试内容来验证CSS样式');
      }

      // 验证处理结果
      const isValid =
        contentProcessor.validateProcessedContent(processedContent);

      // 确定渲染模式
      let renderMode: 'smart' | 'fallback' | 'raw' = 'smart';
      if (!isValid && enableFallbackRendering) {
        renderMode = 'fallback';
      } else if (!isValid) {
        renderMode = 'raw';
      }

      setRenderState(prev => ({
        ...prev,
        isProcessing: false,
        processedContent,
        analysis,
        renderMode,
        error: null,
      }));

      // 通知回调
      if (onContentProcessed) {
        onContentProcessed(processedContent);
      }

      if (onRenderComplete) {
        onRenderComplete(analysis);
      }
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : '内容处理失败';

      setRenderState(prev => ({
        ...prev,
        isProcessing: false,
        error: errorMessage,
        renderMode: enableFallbackRendering ? 'fallback' : 'raw',
      }));

      if (onRenderError) {
        onRenderError(error instanceof Error ? error : new Error(errorMessage));
      }
    }
  }, [
    content,
    enableContentProcessing,
    enableFallbackRendering,
    onContentProcessed,
    onRenderComplete,
    onRenderError,
  ]);

  // 内容变化时触发处理
  useEffect(() => {
    processContent();
  }, [processContent]);

  // 渲染模式组件
  const renderModeIndicator = useMemo(() => {
    if (!renderState.analysis) return null;

    const { format, complexity, confidence } = renderState.analysis;

    return (
      <div className='render-mode-indicator'>
        <div className='mode-badge'>
          <span className='mode-icon'>
            {format === 'markdown'
              ? '📝'
              : format === 'html'
                ? '🌐'
                : format === 'mixed'
                  ? '🔄'
                  : '📄'}
          </span>
          <span className='mode-text'>
            格式: {format} | 复杂度: {complexity} | 置信度:{' '}
            {Math.round(confidence * 100)}%
          </span>
        </div>
      </div>
    );
  }, [renderState.analysis]);

  // 智能渲染组件
  const SmartRenderComponents = {
    h1: ({ children, ...props }: any) => (
      <h1 className='hybrid-title h1' {...props}>
        {children}
      </h1>
    ),
    h2: ({ children, ...props }: any) => (
      <h2 className='hybrid-title h2' {...props}>
        {children}
      </h2>
    ),
    h3: ({ children, ...props }: any) => (
      <h3 className='hybrid-title h3' {...props}>
        {children}
      </h3>
    ),
    h4: ({ children, ...props }: any) => (
      <h4 className='hybrid-title h4' {...props}>
        {children}
      </h4>
    ),
    h5: ({ children, ...props }: any) => (
      <h5 className='hybrid-title h5' {...props}>
        {children}
      </h5>
    ),
    h6: ({ children, ...props }: any) => (
      <h6 className='hybrid-title h6' {...props}>
        {children}
      </h6>
    ),
    p: ({ children, ...props }: any) => (
      <p className='hybrid-paragraph' {...props}>
        {children}
      </p>
    ),
    ul: ({ children, ...props }: any) => (
      <ul className='hybrid-list' {...props}>
        {children}
      </ul>
    ),
    ol: ({ children, ...props }: any) => (
      <ol className='hybrid-list' {...props}>
        {children}
      </ol>
    ),
    li: ({ children, ...props }: any) => (
      <li className='hybrid-list-item' {...props}>
        {children}
      </li>
    ),
    strong: ({ children, ...props }: any) => (
      <strong className='hybrid-emphasis' {...props}>
        {children}
      </strong>
    ),
    em: ({ children, ...props }: any) => (
      <em className='hybrid-emphasis' {...props}>
        {children}
      </em>
    ),
    blockquote: ({ children, ...props }: any) => (
      <blockquote className='hybrid-blockquote' {...props}>
        {children}
      </blockquote>
    ),
    table: ({ children, ...props }: any) => (
      <div className='table-container'>
        <table className='hybrid-table' {...props}>
          {children}
        </table>
      </div>
    ),
    thead: ({ children, ...props }: any) => (
      <thead className='hybrid-table-header' {...props}>
        {children}
      </thead>
    ),
    tbody: ({ children, ...props }: any) => (
      <tbody className='hybrid-table-body' {...props}>
        {children}
      </tbody>
    ),
    tr: ({ children, ...props }: any) => (
      <tr className='hybrid-table-row' {...props}>
        {children}
      </tr>
    ),
    th: ({ children, ...props }: any) => (
      <th className='hybrid-table-cell header' {...props}>
        {children}
      </th>
    ),
    td: ({ children, ...props }: any) => (
      <td className='hybrid-table-cell' {...props}>
        {children}
      </td>
    ),
    code: ({ node, inline, className, children, ...props }: any) => {
      if (inline) {
        return (
          <code className='hybrid-inline-code' {...props}>
            {children}
          </code>
        );
      }
      return (
        <pre className='hybrid-code-block'>
          <code className={className} {...props}>
            {children}
          </code>
        </pre>
      );
    },
    a: ({ children, ...props }: any) => (
      <a className='hybrid-link' {...props}>
        {children}
      </a>
    ),
  };

  // 降级渲染组件
  const FallbackRenderComponents = {
    ...SmartRenderComponents,
    // 降级模式下使用更简单的样式
    h1: ({ children, ...props }: any) => (
      <h1 className='fallback-title h1' {...props}>
        {children}
      </h1>
    ),
    h2: ({ children, ...props }: any) => (
      <h2 className='fallback-title h2' {...props}>
        {children}
      </h2>
    ),
    h3: ({ children, ...props }: any) => (
      <h3 className='fallback-title h3' {...props}>
        {children}
      </h3>
    ),
    p: ({ children, ...props }: any) => (
      <p className='fallback-paragraph' {...props}>
        {children}
      </p>
    ),
  };

  // 渲染主要内容
  const renderMainContent = () => {
    const { processedContent, renderMode, error } = renderState;

    if (error) {
      return (
        <div className='error-content'>
          <div className='error-icon'>⚠️</div>
          <div className='error-message'>
            <h3>渲染失败</h3>
            <p>{error}</p>
            <button className='retry-button' onClick={processContent}>
              重试
            </button>
          </div>
        </div>
      );
    }

    if (!processedContent) {
      return (
        <div className='loading-content'>
          <div className='loading-spinner' />
          <p>正在处理内容...</p>
        </div>
      );
    }

    const { cleaned } = processedContent;
    const components =
      renderMode === 'smart' ? SmartRenderComponents : FallbackRenderComponents;

    // 净化HTML内容以防止XSS攻击
    const sanitizedContent = DOMPurify.sanitize(cleaned, {
      ALLOWED_TAGS: [
        'div',
        'p',
        'h1',
        'h2',
        'h3',
        'h4',
        'h5',
        'h6',
        'ul',
        'ol',
        'li',
        'strong',
        'em',
        'blockquote',
        'table',
        'thead',
        'tbody',
        'tr',
        'th',
        'td',
        'pre',
        'code',
        'a',
      ],
      ALLOWED_ATTR: ['class', 'className', 'href', 'target'],
      ALLOW_DATA_ATTR: false,
    });

    return (
      <motion.div
        className={`hybrid-renderer-content ${renderMode}`}
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        dangerouslySetInnerHTML={{ __html: sanitizedContent }}
      />
    );
  };

  // 渲染警告信息
  const renderWarnings = () => {
    if (!renderState.processedContent?.warnings.length) return null;

    return (
      <div className='warnings-panel'>
        <h4>处理警告</h4>
        <ul>
          {renderState.processedContent.warnings.map((warning, index) => (
            <li key={index} className='warning-item'>
              {warning}
            </li>
          ))}
        </ul>
      </div>
    );
  };

  return (
    <div className={`hybrid-technical-report-renderer ${className}`}>
      {/* 渲染模式指示器 */}
      {renderModeIndicator}

      {/* 主要内容区域 */}
      <div className='renderer-main'>
        {renderState.isProcessing ? (
          <div className='loading-content'>
            <div className='loading-spinner' />
            <p>正在处理内容...</p>
          </div>
        ) : (
          renderMainContent()
        )}
      </div>

      {/* 警告信息 */}
      {renderWarnings()}
    </div>
  );
};

export default HybridTechnicalReportRenderer;
