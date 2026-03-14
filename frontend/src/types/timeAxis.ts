/**
 * 时间轴相关类型定义
 * ===================
 * 
 * 功能特性：
 * - 统一时间轴状态管理
 * - 支持多组件订阅同步
 * - 提供完整的交互状态
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

// 时间轴状态接口
export interface TimeAxisState {
  // 可见数据范围
  visibleRange: {
    start: number;
    end: number;
  };
  
  // 缩放和平移
  zoomLevel: number;
  panOffset: number;
  
  // 交互状态
  crosshairIndex: number | null;
  isDragging: boolean;
  
  // 数据源信息
  totalDataLength: number;
  baseVisibleCount: number;
  
  // 时间戳
  lastUpdated: number;
}

// 时间轴订阅者回调函数类型
export type TimeAxisCallback = (state: TimeAxisState) => void;

// 时间轴订阅者接口
export interface TimeAxisSubscriber {
  id: string;
  callback: TimeAxisCallback;
  priority?: number; // 优先级，数字越小优先级越高
}

// 时间轴更新选项
export interface TimeAxisUpdateOptions {
  // 是否通知订阅者
  notify?: boolean;
  // 是否触发重绘
  redraw?: boolean;
  // 是否记录历史
  recordHistory?: boolean;
}

// 时间轴配置选项
export interface TimeAxisConfig {
  // 基础可见数据数量
  baseVisibleCount: number;
  // 最小可见数据数量
  minVisibleCount: number;
  // 最大可见数据数量
  maxVisibleCount: number;
  // 最小缩放级别
  minZoomLevel: number;
  // 最大缩放级别
  maxZoomLevel: number;
  // 默认缩放级别
  defaultZoomLevel: number;
  // 是否启用历史记录
  enableHistory: boolean;
  // 历史记录最大数量
  maxHistorySize: number;
}

// 时间轴历史记录
export interface TimeAxisHistory {
  states: TimeAxisState[];
  currentIndex: number;
  maxSize: number;
}

// 时间轴事件类型
export enum TimeAxisEventType {
  RANGE_CHANGED = 'range_changed',
  ZOOM_CHANGED = 'zoom_changed',
  PAN_CHANGED = 'pan_changed',
  CROSSHAIR_CHANGED = 'crosshair_changed',
  DRAG_STARTED = 'drag_started',
  DRAG_ENDED = 'drag_ended',
  STATE_RESET = 'state_reset'
}

// 时间轴事件
export interface TimeAxisEvent {
  type: TimeAxisEventType;
  state: TimeAxisState;
  previousState?: TimeAxisState;
  timestamp: number;
}

// 时间轴事件监听器
export type TimeAxisEventListener = (event: TimeAxisEvent) => void;

// 时间轴服务接口
export interface TimeAxisService {
  // 状态管理
  readonly state: TimeAxisState;
  readonly config: TimeAxisConfig;
  
  // 状态更新方法
  updateVisibleRange(range: { start: number; end: number }, options?: TimeAxisUpdateOptions): void;
  updateZoomLevel(level: number, options?: TimeAxisUpdateOptions): void;
  updatePanOffset(offset: number, options?: TimeAxisUpdateOptions): void;
  updateCrosshair(index: number | null, options?: TimeAxisUpdateOptions): void;
  updateDragging(isDragging: boolean, options?: TimeAxisUpdateOptions): void;
  
  // 数据源管理
  setDataLength(length: number): void;
  setBaseVisibleCount(count: number): void;
  
  // 订阅机制
  subscribe(callback: TimeAxisCallback, priority?: number): () => void;
  unsubscribe(subscriberId: string): void;
  
  // 事件监听
  addEventListener(type: TimeAxisEventType, listener: TimeAxisEventListener): () => void;
  removeEventListener(type: TimeAxisEventType, listener: TimeAxisEventListener): void;
  
  // 历史记录
  canUndo(): boolean;
  canRedo(): boolean;
  undo(): boolean;
  redo(): boolean;
  clearHistory(): void;
  
  // 工具方法
  reset(): void;
  getVisibleDataCount(): number;
  getMaxPanOffset(): number;
  isValidState(state: Partial<TimeAxisState>): boolean;
  
  // 销毁
  destroy(): void;
}

// 默认配置
export const DEFAULT_TIME_AXIS_CONFIG: TimeAxisConfig = {
  baseVisibleCount: 80,
  minVisibleCount: 20,
  maxVisibleCount: 120,
  minZoomLevel: 0.1,
  maxZoomLevel: 10,
  defaultZoomLevel: 1,
  enableHistory: true,
  maxHistorySize: 50
};

// 默认状态
export const DEFAULT_TIME_AXIS_STATE: TimeAxisState = {
  visibleRange: { start: 0, end: 0 },
  zoomLevel: 1,
  panOffset: 0,
  crosshairIndex: null,
  isDragging: false,
  totalDataLength: 0,
  baseVisibleCount: 80,
  lastUpdated: Date.now()
};
