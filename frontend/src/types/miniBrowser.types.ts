/**
 * 微型浏览器类型定义
 * ==================
 * 
 * 定义微型浏览器组件相关的类型接口和数据结构
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React from 'react';

// 微型浏览器属性接口
export interface MiniBrowserProps {
  url?: string;
  title?: string;
  showControls?: boolean;
  allowNavigation?: boolean;
  onUrlChange?: (url: string) => void;
  onTitleChange?: (title: string) => void;
  className?: string;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}

// 微型浏览器状态接口
export interface MiniBrowserState {
  currentUrl: string;
  pageTitle: string;
  isLoading: boolean;
  canGoBack: boolean;
  canGoForward: boolean;
  error: string | null;
  history: string[];
  historyIndex: number;
}

// 浏览器控制按钮属性接口
export interface BrowserControlsProps {
  onBack: () => void;
  onForward: () => void;
  onRefresh: () => void;
  onHome: () => void;
  onFullscreen?: () => void;
  canGoBack: boolean;
  canGoForward: boolean;
  isLoading: boolean;
  className?: string;
}

// 浏览器头部属性接口
export interface BrowserHeaderProps {
  title: string;
  url: string;
  isLoading: boolean;
  onUrlChange?: (url: string) => void;
  className?: string;
}

// 浏览器内容属性接口
export interface BrowserContentProps {
  url: string;
  onLoad?: () => void;
  onError?: (error: string) => void;
  onTitleChange?: (title: string) => void;
  className?: string;
  style?: React.CSSProperties;
}

// 浏览器导航事件接口
export interface BrowserNavigationEvent {
  type: 'back' | 'forward' | 'refresh' | 'home' | 'navigate';
  url?: string;
  timestamp: number;
}

// 浏览器错误类型
export type BrowserErrorType = 
  | 'load_failed'      // 加载失败
  | 'timeout'          // 超时
  | 'network_error'    // 网络错误
  | 'security_error'   // 安全错误
  | 'unknown_error';   // 未知错误

// 浏览器错误接口
export interface BrowserError {
  type: BrowserErrorType;
  message: string;
  code?: string;
  details?: any;
}

// 浏览器配置接口
export interface MiniBrowserConfig {
  defaultUrl?: string;
  showControls?: boolean;
  allowNavigation?: boolean;
  enableHistory?: boolean;
  maxHistorySize?: number;
  timeout?: number;
  sandbox?: string;
  allowFullscreen?: boolean;
}

// 浏览器常量
export const BROWSER_CONSTANTS = {
  DEFAULT_TIMEOUT: 10000,
  MAX_HISTORY_SIZE: 50,
  DEFAULT_SANDBOX: 'allow-scripts allow-same-origin allow-forms allow-popups',
  SUPPORTED_PROTOCOLS: ['http:', 'https:', 'data:', 'blob:'],
  DEFAULT_CONFIG: {
    showControls: true,
    allowNavigation: true,
    enableHistory: true,
    maxHistorySize: 50,
    timeout: 10000,
    sandbox: 'allow-scripts allow-same-origin allow-forms allow-popups',
    allowFullscreen: true,
  } as MiniBrowserConfig,
} as const;
