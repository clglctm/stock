/**
 * 微型浏览器组件
 * ================
 * 
 * 提供嵌入式浏览器功能，支持导航控制和状态管理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { useState, useRef, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  MiniBrowserProps,
  MiniBrowserState,
  BrowserNavigationEvent,
  BrowserError,
  BROWSER_CONSTANTS,
} from '../../types/miniBrowser.types';
import BrowserHeader from './BrowserHeader';
import BrowserContent from './BrowserContent';
import BrowserControls from './BrowserControls';
import '../../styles/miniBrowser.css';

const MiniBrowser: React.FC<MiniBrowserProps> = ({
  url = '',
  title = '微型浏览器',
  showControls = true,
  allowNavigation = true,
  onUrlChange,
  onTitleChange,
  className = '',
  style = {},
  children,
}) => {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [state, setState] = useState<MiniBrowserState>({
    currentUrl: url,
    pageTitle: title,
    isLoading: false,
    canGoBack: false,
    canGoForward: false,
    error: null,
    history: url ? [url] : [],
    historyIndex: 0,
  });

  // 导航到指定URL
  const navigateTo = useCallback((newUrl: string) => {
    if (!allowNavigation) return;

    setState(prev => {
      const newHistory = [...prev.history.slice(0, prev.historyIndex + 1), newUrl];
      const newIndex = newHistory.length - 1;
      
      return {
        ...prev,
        currentUrl: newUrl,
        isLoading: true,
        error: null,
        history: newHistory.slice(-BROWSER_CONSTANTS.MAX_HISTORY_SIZE),
        historyIndex: newIndex,
        canGoBack: newIndex > 0,
        canGoForward: false,
      };
    });

    onUrlChange?.(newUrl);
  }, [allowNavigation, onUrlChange]);

  // 后退
  const goBack = useCallback(() => {
    if (state.historyIndex > 0) {
      const newIndex = state.historyIndex - 1;
      const newUrl = state.history[newIndex];
      
      setState(prev => ({
        ...prev,
        currentUrl: newUrl,
        historyIndex: newIndex,
        canGoBack: newIndex > 0,
        canGoForward: true,
        isLoading: true,
        error: null,
      }));

      onUrlChange?.(newUrl);
    }
  }, [state.historyIndex, state.history, onUrlChange]);

  // 前进
  const goForward = useCallback(() => {
    if (state.historyIndex < state.history.length - 1) {
      const newIndex = state.historyIndex + 1;
      const newUrl = state.history[newIndex];
      
      setState(prev => ({
        ...prev,
        currentUrl: newUrl,
        historyIndex: newIndex,
        canGoBack: true,
        canGoForward: newIndex < prev.history.length - 1,
        isLoading: true,
        error: null,
      }));

      onUrlChange?.(newUrl);
    }
  }, [state.historyIndex, state.history, onUrlChange]);

  // 刷新
  const refresh = useCallback(() => {
    if (iframeRef.current) {
      setState(prev => ({ ...prev, isLoading: true, error: null }));
      iframeRef.current.src = iframeRef.current.src;
    }
  }, []);

  // 回到主页
  const goHome = useCallback(() => {
    if (state.history.length > 0) {
      const homeUrl = state.history[0];
      navigateTo(homeUrl);
    }
  }, [state.history, navigateTo]);

  // 处理页面加载完成
  const handleLoad = useCallback(() => {
    setState(prev => ({ ...prev, isLoading: false }));
  }, []);

  // 处理页面加载错误
  const handleError = useCallback((error: string) => {
    setState(prev => ({ 
      ...prev, 
      isLoading: false, 
      error: `页面加载失败: ${error}` 
    }));
  }, []);

  // 处理标题变化
  const handleTitleChange = useCallback((newTitle: string) => {
    setState(prev => ({ ...prev, pageTitle: newTitle }));
    onTitleChange?.(newTitle);
  }, [onTitleChange]);

  // 处理URL变化
  const handleUrlChange = useCallback((newUrl: string) => {
    navigateTo(newUrl);
  }, [navigateTo]);

  // 初始化时设置URL
  useEffect(() => {
    if (url && url !== state.currentUrl) {
      navigateTo(url);
    }
  }, [url, navigateTo, state.currentUrl]);

  // 键盘快捷键支持
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.metaKey) {
        switch (event.key) {
          case 'ArrowLeft':
            event.preventDefault();
            goBack();
            break;
          case 'ArrowRight':
            event.preventDefault();
            goForward();
            break;
          case 'r':
            event.preventDefault();
            refresh();
            break;
          case 'h':
            event.preventDefault();
            goHome();
            break;
        }
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [goBack, goForward, refresh, goHome]);

  return (
    <div 
      className={`mini-browser ${className}`}
      style={{
        width: '100%',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        backgroundColor: '#f5f5f5',
        borderRadius: '8px',
        overflow: 'hidden',
        boxShadow: '0 4px 12px rgba(0, 0, 0, 0.1)',
        ...style,
      }}
    >
      {/* 浏览器头部 */}
      <BrowserHeader
        title={state.pageTitle}
        url={state.currentUrl}
        isLoading={state.isLoading}
        onUrlChange={allowNavigation ? handleUrlChange : undefined}
      />

      {/* 浏览器控制栏 */}
      {showControls && (
        <BrowserControls
          onBack={goBack}
          onForward={goForward}
          onRefresh={refresh}
          onHome={goHome}
          canGoBack={state.canGoBack}
          canGoForward={state.canGoForward}
          isLoading={state.isLoading}
        />
      )}

      {/* 浏览器内容区域 */}
      <div className="browser-content-wrapper">
        <BrowserContent
          url={state.currentUrl}
          onLoad={handleLoad}
          onError={handleError}
          onTitleChange={handleTitleChange}
        />
        
        {/* 加载状态 */}
        <AnimatePresence>
          {state.isLoading && (
            <motion.div
              className="browser-loading"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              <div className="loading-spinner" />
              <p>正在加载页面...</p>
            </motion.div>
          )}
        </AnimatePresence>

        {/* 错误状态 */}
        <AnimatePresence>
          {state.error && (
            <motion.div
              className="browser-error"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
            >
              <div className="error-icon">⚠️</div>
              <h3>页面加载失败</h3>
              <p>{state.error}</p>
              <button 
                className="retry-button"
                onClick={refresh}
              >
                重试
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        {/* 自定义内容 */}
        {children && (
          <div className="browser-custom-content">
            {children}
          </div>
        )}
      </div>
    </div>
  );
};

export default MiniBrowser;
