/**
 * 编辑器类型定义
 * ================
 * 
 * 功能特性：
 * - 编辑器配置接口定义
 * - 页面类型枚举
 * - 通信消息类型
 * - 状态管理接口
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

// 页面类型枚举
export type PageType = 
  | 'technical-analysis' 
  | 'hot-stocks' 
  | 'industry-analysis' 
  | 'trend-analysis'
  | 'default';

// 编辑器功能配置
export interface EditorFeatures {
  showHeader: boolean;
  showSearchBox: boolean;
  showStatusIndicator: boolean;
  enableStreaming: boolean;
  enableCopy: boolean;
  enableStop: boolean;
  enableHeightAdjustment: boolean;
  enableStatusUpdates: boolean;
}

// 编辑器样式配置
export interface EditorStyling {
  headerHeight: number;
  backgroundColor: string;
  fontFamily: string;
  fontSize: number;
  borderRadius: string;
  borderColor: string;
  boxShadow: string;
}

// 编辑器通信配置
export interface EditorCommunication {
  enableHeightAdjustment: boolean;
  enableStatusUpdates: boolean;
  messageTypes: string[];
  retryAttempts: number;
  retryDelay: number;
  timeout: number;
}

// 编辑器完整配置
export interface EditorConfig {
  pageType: PageType;
  features: EditorFeatures;
  styling: EditorStyling;
  communication: EditorCommunication;
  version: string;
  lastUpdated: number;
}

// 编辑器状态
export interface EditorState {
  isInitialized: boolean;
  isStreaming: boolean;
  currentContent: string;
  pageType: PageType;
  lastUpdateTime: number;
  errorCount: number;
  messageCount: number;
}

// 通信消息类型
export type MessageType = 
  | 'config' 
  | 'content' 
  | 'status' 
  | 'action' 
  | 'response' 
  | 'error';

// 消息动作类型
export type MessageAction = 
  | 'set' 
  | 'append' 
  | 'clear' 
  | 'update' 
  | 'get' 
  | 'init' 
  | 'destroy'
  | 'stop';

// 编辑器消息接口
export interface EditorMessage {
  type: MessageType;
  action?: MessageAction;
  data: any;
  timestamp: number;
  requestId?: string;
  pageType?: PageType;
  source?: 'parent' | 'iframe';
  retryCount?: number;
}

// 编辑器响应接口
export interface EditorResponse {
  success: boolean;
  data?: any;
  error?: string;
  requestId?: string;
  timestamp: number;
  type: MessageType;
}

// 页面类型配置映射
export interface PageTypeConfigMap {
  [key: string]: EditorConfig;
}

// 配置验证结果
export interface ConfigValidationResult {
  isValid: boolean;
  errors: string[];
  warnings: string[];
  suggestions: string[];
}

// 编辑器事件类型
export type EditorEventType = 
  | 'initialized'
  | 'content-changed'
  | 'streaming-started'
  | 'streaming-stopped'
  | 'error-occurred'
  | 'config-updated'
  | 'message-received'
  | 'connection-restored'
  | 'connection-lost';

// 编辑器事件接口
export interface EditorEvent {
  type: EditorEventType;
  data?: any;
  timestamp: number;
  pageType: PageType;
}

// 编辑器事件监听器
export type EditorEventListener = (event: EditorEvent) => void;

// 性能统计接口
export interface EditorPerformanceStats {
  initializationTime: number;
  contentUpdateTime: number;
  messageProcessingTime: number;
  memoryUsage: number;
  errorRate: number;
  messageThroughput: number;
}

// 默认配置常量
export const DEFAULT_EDITOR_CONFIG: EditorConfig = {
  pageType: 'default',
  features: {
    showHeader: true,
    showSearchBox: true,
    showStatusIndicator: true,
    enableStreaming: true,
    enableCopy: true,
    enableStop: true,
    enableHeightAdjustment: true,
    enableStatusUpdates: true,
  },
  styling: {
    headerHeight: 60,
    backgroundColor: '#ffffff',
    fontFamily: 'Microsoft YaHei, 微软雅黑, sans-serif',
    fontSize: 14,
    borderRadius: '8px',
    borderColor: '#e0e0e0',
    boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
  },
  communication: {
    enableHeightAdjustment: true,
    enableStatusUpdates: true,
    messageTypes: ['content', 'status', 'config'],
    retryAttempts: 3,
    retryDelay: 1000,
    timeout: 5000,
  },
  version: '1.0.0',
  lastUpdated: Date.now(),
};

// 页面类型特定配置
export const PAGE_TYPE_CONFIGS: PageTypeConfigMap = {
  'technical-analysis': {
    ...DEFAULT_EDITOR_CONFIG,
    pageType: 'technical-analysis',
    features: {
      ...DEFAULT_EDITOR_CONFIG.features,
      showHeader: false,
      showSearchBox: false,
      showStatusIndicator: false,
    },
    styling: {
      ...DEFAULT_EDITOR_CONFIG.styling,
      headerHeight: 0,
      backgroundColor: 'transparent',
    },
  },
  'hot-stocks': {
    ...DEFAULT_EDITOR_CONFIG,
    pageType: 'hot-stocks',
    features: {
      ...DEFAULT_EDITOR_CONFIG.features,
      showHeader: false,
      showSearchBox: false,
      showStatusIndicator: false,
    },
    styling: {
      ...DEFAULT_EDITOR_CONFIG.styling,
      headerHeight: 0,
      backgroundColor: 'transparent',
    },
  },
  'industry-analysis': {
    ...DEFAULT_EDITOR_CONFIG,
    pageType: 'industry-analysis',
    features: {
      ...DEFAULT_EDITOR_CONFIG.features,
      showHeader: true,
      showSearchBox: true,
      showStatusIndicator: true,
    },
  },
  'trend-analysis': {
    ...DEFAULT_EDITOR_CONFIG,
    pageType: 'trend-analysis',
    features: {
      ...DEFAULT_EDITOR_CONFIG.features,
      showHeader: true,
      showSearchBox: false,
      showStatusIndicator: true,
    },
  },
};

