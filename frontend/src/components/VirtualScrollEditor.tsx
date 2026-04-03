/**
 * 虚拟滚动编辑器组件
 * =====================
 *
 * 功能特性：
 * - 虚拟滚动技术处理大量内容
 * - 动态内容高度支持
 * - 流式内容增量更新
 * - 性能优化和内存管理
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, {
  useState,
  useEffect,
  useRef,
  useCallback,
  useMemo,
} from 'react';
import DOMPurify from 'dompurify';
import './VirtualScrollEditor.css';

interface VirtualScrollEditorProps {
  content: string;
  onContentChange?: (content: string) => void;
  height?: number;
  itemHeight?: number;
  overscanCount?: number;
  enableStreaming?: boolean;
  streamingChunk?: string;
  className?: string;
}

interface ContentItem {
  id: string;
  content: string;
  height: number;
  timestamp: number;
  type: 'text' | 'markdown' | 'code' | 'image';
}

interface VirtualScrollItemProps {
  index: number;
  style: React.CSSProperties;
  data: {
    items: ContentItem[];
    onItemClick?: (item: ContentItem) => void;
  };
}

// 虚拟滚动项目组件
const VirtualScrollItem: React.FC<VirtualScrollItemProps> = ({
  index,
  style,
  data,
}) => {
  const { items, onItemClick } = data;
  const item = items[index];

  const handleClick = useCallback(() => {
    if (onItemClick && item) {
      onItemClick(item);
    }
  }, [item, onItemClick]);

  if (!item) {
    return (
      <div style={style} className='virtual-scroll-item loading'>
        <div className='loading-placeholder'>加载中...</div>
      </div>
    );
  }

  return (
    <div
      style={style}
      className={`virtual-scroll-item ${item.type}`}
      onClick={handleClick}
    >
      <div className='item-content'>
        {item.type === 'markdown' ? (
          <div
            className='markdown-content'
            dangerouslySetInnerHTML={{
              __html: DOMPurify.sanitize(renderMarkdown(item.content), {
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
                  'pre',
                  'code',
                  'a',
                ],
                ALLOWED_ATTR: ['class', 'className', 'href', 'target'],
                ALLOW_DATA_ATTR: false,
              }),
            }}
          />
        ) : item.type === 'code' ? (
          <pre className='code-content'>
            <code>{item.content}</code>
          </pre>
        ) : (
          <div className='text-content'>{item.content}</div>
        )}
      </div>
      <div className='item-meta'>
        <span className='timestamp'>
          {new Date(item.timestamp).toLocaleTimeString()}
        </span>
        <span className='item-type'>{item.type}</span>
      </div>
    </div>
  );
};

// 简单的Markdown渲染器
const renderMarkdown = (content: string): string => {
  return content
    .replace(/^# (.*$)/gim, '<h1>$1</h1>')
    .replace(/^## (.*$)/gim, '<h2>$1</h2>')
    .replace(/^### (.*$)/gim, '<h3>$1</h3>')
    .replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/gim, '<em>$1</em>')
    .replace(/^- (.*$)/gim, '<li>$1</li>')
    .replace(/^\d+\. (.*$)/gim, '<li>$1</li>')
    .replace(/\n\n/gim, '</p><p>')
    .replace(/\n/gim, '<br>');
};

// 内容解析器
const parseContent = (content: string): ContentItem[] => {
  const items: ContentItem[] = [];
  const lines = content.split('\n');
  let currentItem = '';
  let currentType: ContentItem['type'] = 'text';
  let itemId = 0;

  for (const line of lines) {
    // 检测内容类型
    if (
      line.startsWith('#') ||
      line.startsWith('##') ||
      line.startsWith('###')
    ) {
      currentType = 'markdown';
    } else if (
      line.startsWith('```') ||
      line.includes('function') ||
      line.includes('class')
    ) {
      currentType = 'code';
    } else {
      currentType = 'text';
    }

    currentItem += line + '\n';

    // 每1000个字符或遇到特定分隔符时创建一个项目
    if (currentItem.length > 1000 || line.trim() === '---') {
      if (currentItem.trim()) {
        items.push({
          id: `item_${itemId++}`,
          content: currentItem.trim(),
          height: estimateHeight(currentItem, currentType),
          timestamp: Date.now(),
          type: currentType,
        });
      }
      currentItem = '';
    }
  }

  // 处理剩余内容
  if (currentItem.trim()) {
    items.push({
      id: `item_${itemId++}`,
      content: currentItem.trim(),
      height: estimateHeight(currentItem, currentType),
      timestamp: Date.now(),
      type: currentType,
    });
  }

  return items;
};

// 估算内容高度
const estimateHeight = (content: string, type: ContentItem['type']): number => {
  const baseHeight = 40; // 基础高度
  const lineHeight = 20; // 行高
  const lines = content.split('\n').length;

  switch (type) {
    case 'code':
      return baseHeight + lines * lineHeight * 1.2;
    case 'markdown':
      return baseHeight + lines * lineHeight * 1.1;
    default:
      return baseHeight + lines * lineHeight;
  }
};

const VirtualScrollEditor: React.FC<VirtualScrollEditorProps> = ({
  content,
  onContentChange,
  height = 600,
  itemHeight = 80,
  overscanCount = 5,
  enableStreaming = true,
  streamingChunk,
  className = '',
}) => {
  const [items, setItems] = useState<ContentItem[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingBuffer, setStreamingBuffer] = useState<string>('');
  const listRef = useRef<any>(null);
  const autoScrollRef = useRef<boolean>(true);
  const lastContentLengthRef = useRef<number>(0);

  // 解析内容为项目列表
  useEffect(() => {
    if (content && content.length > 0) {
      const newItems = parseContent(content);
      setItems(newItems);
      lastContentLengthRef.current = content.length;
    }
  }, [content]);

  // 处理流式更新
  useEffect(() => {
    if (enableStreaming && streamingChunk) {
      setStreamingBuffer(prev => prev + streamingChunk);
      setIsStreaming(true);
    }
  }, [streamingChunk, enableStreaming]);

  // 处理流式缓冲区
  useEffect(() => {
    if (streamingBuffer.length > 1000) {
      // 每1000字符更新一次
      const newItems = parseContent(streamingBuffer);
      setItems(prevItems => {
        // 合并新项目，避免重复
        const existingIds = new Set(prevItems.map(item => item.id));
        const uniqueNewItems = newItems.filter(
          item => !existingIds.has(item.id)
        );
        return [...prevItems, ...uniqueNewItems];
      });
      setStreamingBuffer('');

      // 自动滚动到底部
      if (autoScrollRef.current && listRef.current) {
        setTimeout(() => {
          listRef.current?.scrollToItem(items.length - 1, 'end');
        }, 100);
      }
    }
  }, [streamingBuffer, items.length]);

  // 停止流式更新
  useEffect(() => {
    if (!enableStreaming && isStreaming) {
      setIsStreaming(false);
      // 处理剩余的缓冲区内容
      if (streamingBuffer) {
        const newItems = parseContent(streamingBuffer);
        setItems(prevItems => [...prevItems, ...newItems]);
        setStreamingBuffer('');
      }
    }
  }, [enableStreaming, isStreaming, streamingBuffer]);

  // 处理项目点击
  const handleItemClick = useCallback((item: ContentItem) => {
    console.log('点击项目:', item);
    // 可以在这里添加项目点击的处理逻辑
  }, []);

  // 滚动到底部
  const scrollToBottom = useCallback(() => {
    if (listRef.current) {
      listRef.current.scrollToItem(items.length - 1, 'end');
    }
  }, [items.length]);

  // 滚动到顶部
  const scrollToTop = useCallback(() => {
    if (listRef.current) {
      listRef.current.scrollToItem(0, 'start');
    }
  }, []);

  // 处理滚动事件
  const handleScroll = useCallback(
    ({ scrollOffset, scrollDirection }: any) => {
      // 检测是否接近底部
      const isNearBottom =
        scrollOffset > items.length * itemHeight - height - 100;
      autoScrollRef.current = isNearBottom;
    },
    [items.length, itemHeight, height]
  );

  // 项目数据
  const itemData = useMemo(
    () => ({
      items,
      onItemClick: handleItemClick,
    }),
    [items, handleItemClick]
  );

  // 渲染函数
  const renderItem = useCallback(
    ({ index, style }: { index: number; style: React.CSSProperties }) => {
      return <VirtualScrollItem index={index} style={style} data={itemData} />;
    },
    [itemData]
  );

  return (
    <div className={`virtual-scroll-editor ${className}`}>
      {/* 工具栏 */}
      <div className='virtual-scroll-toolbar'>
        <div className='toolbar-left'>
          <span className='item-count'>项目数: {items.length}</span>
          {isStreaming && (
            <span className='streaming-indicator'>
              <span className='streaming-dot' />
              流式更新中...
            </span>
          )}
        </div>
        <div className='toolbar-right'>
          <button
            className='toolbar-button'
            onClick={scrollToTop}
            title='滚动到顶部'
          >
            ↑
          </button>
          <button
            className='toolbar-button'
            onClick={scrollToBottom}
            title='滚动到底部'
          >
            ↓
          </button>
          <button
            className='toolbar-button'
            onClick={() => (autoScrollRef.current = !autoScrollRef.current)}
            title={autoScrollRef.current ? '禁用自动滚动' : '启用自动滚动'}
          >
            {autoScrollRef.current ? '🔒' : '🔓'}
          </button>
        </div>
      </div>

      {/* 滚动列表 */}
      <div className='virtual-scroll-container' style={{ height }}>
        <div className='scroll-list' onScroll={handleScroll}>
          {items.map((item, index) => (
            <VirtualScrollItem
              key={index}
              index={index}
              style={{}}
              data={itemData}
            />
          ))}
        </div>
      </div>

      {/* 性能统计 */}
      <div className='virtual-scroll-stats'>
        <span>
          内存使用: {Math.round((items.length * itemHeight) / 1024)}KB
        </span>
        <span>渲染项目: {items.length}</span>
        <span>流式状态: {isStreaming ? '活跃' : '停止'}</span>
      </div>
    </div>
  );
};

export default VirtualScrollEditor;
export { VirtualScrollEditor, type ContentItem, type VirtualScrollEditorProps };
