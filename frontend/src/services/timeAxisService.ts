/**
 * 时间轴服务
 * ===========
 * 
 * 功能特性：
 * - 统一时间轴状态管理
 * - 支持多组件订阅同步
 * - 提供历史记录和撤销功能
 * - 事件驱动的状态更新
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import {
  TimeAxisState,
  TimeAxisCallback,
  TimeAxisSubscriber,
  TimeAxisUpdateOptions,
  TimeAxisConfig,
  TimeAxisHistory,
  TimeAxisEventType,
  TimeAxisEvent,
  TimeAxisEventListener,
  TimeAxisService,
  DEFAULT_TIME_AXIS_CONFIG,
  DEFAULT_TIME_AXIS_STATE
} from '../types/timeAxis';

class TimeAxisServiceImpl implements TimeAxisService {
  private _state: TimeAxisState;
  private _config: TimeAxisConfig;
  private _subscribers: Map<string, TimeAxisSubscriber>;
  private _eventListeners: Map<TimeAxisEventType, Set<TimeAxisEventListener>>;
  private _history: TimeAxisHistory;
  private _subscriberIdCounter: number;

  constructor(config: Partial<TimeAxisConfig> = {}) {
    this._config = { ...DEFAULT_TIME_AXIS_CONFIG, ...config };
    this._state = { ...DEFAULT_TIME_AXIS_STATE };
    this._subscribers = new Map();
    this._eventListeners = new Map();
    this._subscriberIdCounter = 0;
    
    // 初始化历史记录
    this._history = {
      states: [],
      currentIndex: -1,
      maxSize: this._config.maxHistorySize
    };
    
    // 初始化事件监听器映射
    Object.values(TimeAxisEventType).forEach(eventType => {
      this._eventListeners.set(eventType, new Set());
    });
    
    console.log('TimeAxisService: 服务初始化完成', {
      config: this._config,
      initialState: this._state
    });
  }

  get state(): TimeAxisState {
    return { ...this._state };
  }

  get config(): TimeAxisConfig {
    return { ...this._config };
  }

  // 状态更新方法
  updateVisibleRange(range: { start: number; end: number }, options: TimeAxisUpdateOptions = {}): void {
    const previousState = { ...this._state };
    
    // 验证范围
    if (range.start < 0 || range.end < 0 || range.start >= range.end) {
      console.warn('TimeAxisService: 无效的可见范围', range);
      return;
    }
    
    if (range.end > this._state.totalDataLength) {
      console.warn('TimeAxisService: 可见范围超出数据长度', {
        range,
        totalDataLength: this._state.totalDataLength
      });
      return;
    }
    
    this._state.visibleRange = { ...range };
    this._state.lastUpdated = Date.now();
    
    this._notifySubscribers(options.notify !== false);
    this._emitEvent(TimeAxisEventType.RANGE_CHANGED, previousState);
    
    console.log('TimeAxisService: 可见范围已更新', {
      range,
      previousRange: previousState.visibleRange
    });
  }

  updateZoomLevel(level: number, options: TimeAxisUpdateOptions = {}): void {
    const previousState = { ...this._state };
    
    // 验证缩放级别
    const clampedLevel = Math.max(
      this._config.minZoomLevel,
      Math.min(this._config.maxZoomLevel, level)
    );
    
    if (clampedLevel !== level) {
      console.warn('TimeAxisService: 缩放级别被限制', {
        requested: level,
        clamped: clampedLevel,
        min: this._config.minZoomLevel,
        max: this._config.maxZoomLevel
      });
    }
    
    this._state.zoomLevel = clampedLevel;
    this._state.lastUpdated = Date.now();
    
    // 重新计算可见范围
    this._recalculateVisibleRange();
    
    this._notifySubscribers(options.notify !== false);
    this._emitEvent(TimeAxisEventType.ZOOM_CHANGED, previousState);
    
    console.log('TimeAxisService: 缩放级别已更新', {
      level: clampedLevel,
      previousLevel: previousState.zoomLevel
    });
  }

  updatePanOffset(offset: number, options: TimeAxisUpdateOptions = {}): void {
    const previousState = { ...this._state };
    
    // 验证平移偏移
    const maxPanOffset = this.getMaxPanOffset();
    const clampedOffset = Math.max(0, Math.min(maxPanOffset, offset));
    
    if (clampedOffset !== offset) {
      console.warn('TimeAxisService: 平移偏移被限制', {
        requested: offset,
        clamped: clampedOffset,
        max: maxPanOffset
      });
    }
    
    this._state.panOffset = clampedOffset;
    this._state.lastUpdated = Date.now();
    
    // 重新计算可见范围
    this._recalculateVisibleRange();
    
    this._notifySubscribers(options.notify !== false);
    this._emitEvent(TimeAxisEventType.PAN_CHANGED, previousState);
    
    console.log('TimeAxisService: 平移偏移已更新', {
      offset: clampedOffset,
      previousOffset: previousState.panOffset
    });
  }

  updateCrosshair(index: number | null, options: TimeAxisUpdateOptions = {}): void {
    const previousState = { ...this._state };
    
    // 验证十字线索引
    if (index !== null && (index < 0 || index >= this._state.totalDataLength)) {
      console.warn('TimeAxisService: 无效的十字线索引', {
        index,
        totalDataLength: this._state.totalDataLength
      });
      return;
    }
    
    this._state.crosshairIndex = index;
    this._state.lastUpdated = Date.now();
    
    this._notifySubscribers(options.notify !== false);
    this._emitEvent(TimeAxisEventType.CROSSHAIR_CHANGED, previousState);
    
    console.log('TimeAxisService: 十字线索引已更新', {
      index,
      previousIndex: previousState.crosshairIndex
    });
  }

  updateDragging(isDragging: boolean, options: TimeAxisUpdateOptions = {}): void {
    const previousState = { ...this._state };
    
    this._state.isDragging = isDragging;
    this._state.lastUpdated = Date.now();
    
    this._notifySubscribers(options.notify !== false);
    this._emitEvent(
      isDragging ? TimeAxisEventType.DRAG_STARTED : TimeAxisEventType.DRAG_ENDED,
      previousState
    );
    
    console.log('TimeAxisService: 拖拽状态已更新', {
      isDragging,
      previousIsDragging: previousState.isDragging
    });
  }

  // 数据源管理
  setDataLength(length: number): void {
    if (length < 0) {
      console.warn('TimeAxisService: 无效的数据长度', length);
      return;
    }
    
    const previousState = { ...this._state };
    this._state.totalDataLength = length;
    this._state.lastUpdated = Date.now();
    
    // 重新计算可见范围
    this._recalculateVisibleRange();
    
    this._notifySubscribers();
    
    console.log('TimeAxisService: 数据长度已更新', {
      length,
      previousLength: previousState.totalDataLength
    });
  }

  setBaseVisibleCount(count: number): void {
    if (count < this._config.minVisibleCount || count > this._config.maxVisibleCount) {
      console.warn('TimeAxisService: 无效的基础可见数量', {
        count,
        min: this._config.minVisibleCount,
        max: this._config.maxVisibleCount
      });
      return;
    }
    
    const previousState = { ...this._state };
    this._state.baseVisibleCount = count;
    this._state.lastUpdated = Date.now();
    
    // 重新计算可见范围
    this._recalculateVisibleRange();
    
    this._notifySubscribers();
    
    console.log('TimeAxisService: 基础可见数量已更新', {
      count,
      previousCount: previousState.baseVisibleCount
    });
  }

  // 订阅机制
  subscribe(callback: TimeAxisCallback, priority: number = 0): () => void {
    const subscriberId = `subscriber_${++this._subscriberIdCounter}`;
    
    const subscriber: TimeAxisSubscriber = {
      id: subscriberId,
      callback,
      priority
    };
    
    this._subscribers.set(subscriberId, subscriber);
    
    console.log('TimeAxisService: 订阅者已添加', {
      subscriberId,
      priority,
      totalSubscribers: this._subscribers.size
    });
    
    // 返回取消订阅函数
    return () => this.unsubscribe(subscriberId);
  }

  unsubscribe(subscriberId: string): void {
    const removed = this._subscribers.delete(subscriberId);
    
    if (removed) {
      console.log('TimeAxisService: 订阅者已移除', {
        subscriberId,
        remainingSubscribers: this._subscribers.size
      });
    } else {
      console.warn('TimeAxisService: 未找到要移除的订阅者', subscriberId);
    }
  }

  // 事件监听
  addEventListener(type: TimeAxisEventType, listener: TimeAxisEventListener): () => void {
    const listeners = this._eventListeners.get(type);
    if (listeners) {
      listeners.add(listener);
      
      console.log('TimeAxisService: 事件监听器已添加', {
        type,
        totalListeners: listeners.size
      });
      
      // 返回移除监听器函数
      return () => this.removeEventListener(type, listener);
    }
    
    console.warn('TimeAxisService: 无效的事件类型', type);
    return () => {};
  }

  removeEventListener(type: TimeAxisEventType, listener: TimeAxisEventListener): void {
    const listeners = this._eventListeners.get(type);
    if (listeners) {
      const removed = listeners.delete(listener);
      
      if (removed) {
        console.log('TimeAxisService: 事件监听器已移除', {
          type,
          remainingListeners: listeners.size
        });
      } else {
        console.warn('TimeAxisService: 未找到要移除的事件监听器', type);
      }
    }
  }

  // 历史记录
  canUndo(): boolean {
    return this._config.enableHistory && this._history.currentIndex > 0;
  }

  canRedo(): boolean {
    return this._config.enableHistory && 
           this._history.currentIndex < this._history.states.length - 1;
  }

  undo(): boolean {
    if (!this.canUndo()) {
      return false;
    }
    
    this._history.currentIndex--;
    const previousState = this._history.states[this._history.currentIndex];
    this._state = { ...previousState };
    
    this._notifySubscribers();
    this._emitEvent(TimeAxisEventType.STATE_RESET);
    
    console.log('TimeAxisService: 已撤销到历史状态', {
      currentIndex: this._history.currentIndex,
      totalStates: this._history.states.length
    });
    
    return true;
  }

  redo(): boolean {
    if (!this.canRedo()) {
      return false;
    }
    
    this._history.currentIndex++;
    const nextState = this._history.states[this._history.currentIndex];
    this._state = { ...nextState };
    
    this._notifySubscribers();
    this._emitEvent(TimeAxisEventType.STATE_RESET);
    
    console.log('TimeAxisService: 已重做到历史状态', {
      currentIndex: this._history.currentIndex,
      totalStates: this._history.states.length
    });
    
    return true;
  }

  clearHistory(): void {
    this._history.states = [];
    this._history.currentIndex = -1;
    
    console.log('TimeAxisService: 历史记录已清空');
  }

  // 工具方法
  reset(): void {
    const previousState = { ...this._state };
    this._state = { ...DEFAULT_TIME_AXIS_STATE };
    this._state.totalDataLength = previousState.totalDataLength;
    this._state.baseVisibleCount = this._config.baseVisibleCount;
    this._state.lastUpdated = Date.now();
    
    this._notifySubscribers();
    this._emitEvent(TimeAxisEventType.STATE_RESET, previousState);
    
    console.log('TimeAxisService: 状态已重置');
  }

  getVisibleDataCount(): number {
    return this._state.visibleRange.end - this._state.visibleRange.start;
  }

  getMaxPanOffset(): number {
    const visibleCount = this.getVisibleDataCount();
    return Math.max(0, this._state.totalDataLength - visibleCount);
  }

  isValidState(state: Partial<TimeAxisState>): boolean {
    // 验证可见范围
    if (state.visibleRange) {
      const { start, end } = state.visibleRange;
      if (start < 0 || end < 0 || start >= end) {
        return false;
      }
      if (state.totalDataLength && end > state.totalDataLength) {
        return false;
      }
    }
    
    // 验证缩放级别
    if (state.zoomLevel !== undefined) {
      if (state.zoomLevel < this._config.minZoomLevel || 
          state.zoomLevel > this._config.maxZoomLevel) {
        return false;
      }
    }
    
    // 验证平移偏移
    if (state.panOffset !== undefined) {
      if (state.panOffset < 0) {
        return false;
      }
    }
    
    // 验证十字线索引
    if (state.crosshairIndex !== undefined && state.crosshairIndex !== null) {
      if (state.crosshairIndex < 0 || 
          (state.totalDataLength && state.crosshairIndex >= state.totalDataLength)) {
        return false;
      }
    }
    
    return true;
  }

  // 销毁
  destroy(): void {
    this._subscribers.clear();
    this._eventListeners.clear();
    this.clearHistory();
    
    console.log('TimeAxisService: 服务已销毁');
  }

  // 私有方法
  private _recalculateVisibleRange(): void {
    const totalData = this._state.totalDataLength;
    if (totalData === 0) {
      this._state.visibleRange = { start: 0, end: 0 };
      return;
    }
    
    const baseVisibleCount = this._state.baseVisibleCount;
    const visibleCount = Math.max(
      this._config.minVisibleCount,
      Math.min(this._config.maxVisibleCount, Math.floor(baseVisibleCount / this._state.zoomLevel))
    );
    
    const maxPanOffset = Math.max(0, totalData - visibleCount);
    const clampedPanOffset = Math.min(this._state.panOffset, maxPanOffset);
    
    let startIndex, endIndex;
    if (clampedPanOffset >= maxPanOffset) {
      // 显示最新数据
      startIndex = Math.max(0, totalData - visibleCount);
      endIndex = totalData;
    } else {
      // 使用平移偏移
      startIndex = Math.max(0, Math.min(totalData - visibleCount, clampedPanOffset));
      endIndex = Math.min(totalData, startIndex + visibleCount);
    }
    
    this._state.visibleRange = { start: startIndex, end: endIndex };
    this._state.panOffset = clampedPanOffset;
  }

  private _notifySubscribers(notify: boolean = true): void {
    if (!notify) return;
    
    const state = this.state;
    const subscribers = Array.from(this._subscribers.values())
      .sort((a, b) => (a.priority || 0) - (b.priority || 0));
    
    subscribers.forEach(subscriber => {
      try {
        subscriber.callback(state);
      } catch (error) {
        console.error('TimeAxisService: 订阅者回调执行失败', {
          subscriberId: subscriber.id,
          error
        });
      }
    });
  }

  private _emitEvent(type: TimeAxisEventType, previousState?: TimeAxisState): void {
    const event: TimeAxisEvent = {
      type,
      state: this.state,
      previousState,
      timestamp: Date.now()
    };
    
    const listeners = this._eventListeners.get(type);
    if (listeners) {
      listeners.forEach(listener => {
        try {
          listener(event);
        } catch (error) {
          console.error('TimeAxisService: 事件监听器执行失败', {
            type,
            error
          });
        }
      });
    }
    
    // 记录历史
    if (this._config.enableHistory && type !== TimeAxisEventType.STATE_RESET) {
      this._recordHistory();
    }
  }

  private _recordHistory(): void {
    if (!this._config.enableHistory) return;
    
    const currentState = { ...this._state };
    
    // 移除当前位置之后的历史记录
    this._history.states = this._history.states.slice(0, this._history.currentIndex + 1);
    
    // 添加新状态
    this._history.states.push(currentState);
    this._history.currentIndex = this._history.states.length - 1;
    
    // 限制历史记录大小
    if (this._history.states.length > this._history.maxSize) {
      this._history.states.shift();
      this._history.currentIndex--;
    }
  }
}

// 创建服务实例
export const timeAxisService = new TimeAxisServiceImpl();

// 导出服务类
export { TimeAxisServiceImpl };

// 默认导出
export default timeAxisService;
