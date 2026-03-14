/**
 * 浏览器内容组件
 * ================
 * 
 * 管理iframe内容显示和事件处理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useRef, useEffect, useState } from 'react';
import { BrowserContentProps, BROWSER_CONSTANTS } from '../../types/miniBrowser.types';

// 定义iframe引用接口
interface BrowserContentRef {
  sendMessage: (message: any) => void;
  reload: () => void;
}

const BrowserContent = React.forwardRef<BrowserContentRef, BrowserContentProps>(({
  url,
  onLoad,
  onError,
  onTitleChange,
  className = '',
  style = {},
}, ref) => {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [isLoaded, setIsLoaded] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  // 处理iframe加载完成
  const handleLoad = () => {
    setIsLoaded(true);
    setLoadError(null);
    onLoad?.();

    // 尝试获取页面标题
    try {
      const iframe = iframeRef.current;
      if (iframe && iframe.contentWindow && iframe.contentDocument) {
        const title = iframe.contentDocument.title || '无标题页面';
        onTitleChange?.(title);
      }
    } catch (error) {
      // 跨域限制，无法获取标题
      console.warn('无法获取iframe页面标题:', error);
    }
  };

  // 处理iframe加载错误
  const handleError = () => {
    setIsLoaded(false);
    const errorMessage = '页面加载失败，请检查URL是否正确';
    setLoadError(errorMessage);
    onError?.(errorMessage);
  };

  // 处理iframe超时
  useEffect(() => {
    if (!url) return;

    const timeoutId = setTimeout(() => {
      if (!isLoaded && !loadError) {
        handleError();
      }
    }, BROWSER_CONSTANTS.DEFAULT_TIMEOUT);

    return () => clearTimeout(timeoutId);
  }, [url, isLoaded, loadError]);

  // URL变化时重置状态
  useEffect(() => {
    setIsLoaded(false);
    setLoadError(null);
  }, [url]);

  // 处理iframe消息
  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      // 只处理来自当前iframe的消息
      if (iframeRef.current && event.source === iframeRef.current.contentWindow) {
        try {
          const data = event.data;
          
          // 处理来自Editor.md的消息
          if (data && typeof data === 'object') {
            switch (data.type) {
              case 'ready':
                console.log('Editor.md 已准备就绪');
                break;
              case 'content-change':
                // 可以在这里处理内容变化
                break;
              case 'title-change':
                onTitleChange?.(data.data?.title || 'Editor.md');
                break;
              default:
                console.log('收到iframe消息:', data);
            }
          }
        } catch (error) {
          console.warn('处理iframe消息失败:', error);
        }
      }
    };

    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [onTitleChange]);

  // 发送消息到iframe
  const sendMessageToIframe = (message: any) => {
    if (iframeRef.current && iframeRef.current.contentWindow) {
      try {
        iframeRef.current.contentWindow.postMessage(message, '*');
      } catch (error) {
        console.warn('发送消息到iframe失败:', error);
      }
    }
  };

  // 暴露给父组件的方法
  React.useImperativeHandle(ref, () => ({
    sendMessage: sendMessageToIframe,
    reload: () => {
      if (iframeRef.current) {
        iframeRef.current.src = iframeRef.current.src;
      }
    },
  }));

  return (
    <div 
      className={`browser-content ${className}`}
      style={{
        flex: 1,
        position: 'relative',
        overflow: 'hidden',
        ...style,
      }}
    >
      {url ? (
        <iframe
          ref={iframeRef}
          src={url}
          style={{
            width: '100%',
            height: '100%',
            border: 'none',
            backgroundColor: 'transparent',
          }}
          title="浏览器内容"
          sandbox={BROWSER_CONSTANTS.DEFAULT_SANDBOX}
          onLoad={handleLoad}
          onError={handleError}
          allow="fullscreen"
        />
      ) : (
        <div className="browser-placeholder">
          <div className="placeholder-icon">🌐</div>
          <h3>微型浏览器</h3>
          <p>请输入URL开始浏览</p>
        </div>
      )}

      {/* 加载状态遮罩 */}
      {!isLoaded && !loadError && url && (
        <div className="loading-overlay">
          <div className="loading-spinner" />
          <p>正在加载页面...</p>
        </div>
      )}

      {/* 错误状态遮罩 */}
      {loadError && (
        <div className="error-overlay">
          <div className="error-icon">⚠️</div>
          <h3>加载失败</h3>
          <p>{loadError}</p>
          <button 
            className="retry-button"
            onClick={() => {
              if (iframeRef.current) {
                iframeRef.current.src = iframeRef.current.src;
              }
            }}
          >
            重试
          </button>
        </div>
      )}
    </div>
  );
});

BrowserContent.displayName = 'BrowserContent';

export default BrowserContent;
