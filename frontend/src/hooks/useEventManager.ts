/**
 * 统一事件管理器Hook - 解决键盘事件冲突和焦点管理
 * ================================================
 * 
 * 功能特性：
 * - 全局键盘事件监听和管理
 * - 事件优先级和冲突解决机制
 * - 状态同步和事件分发
 * - 防抖和节流优化
 * - 焦点管理和状态追踪
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import { useState, useEffect, useCallback, useRef } from 'react';

// 事件处理器类型
export type EventHandler = (event: KeyboardEvent) => void;

// 事件优先级枚举
export enum EventPriority {
  LOW = 1,
  NORMAL = 2,
  HIGH = 3,
  CRITICAL = 4
}

// 事件管理器配置
export interface EventManagerConfig {
  debounceDelay: number;        // 防抖延迟
  throttleDelay: number;        // 节流延迟
  enableFocusManagement: boolean; // 启用焦点管理
  enableEventLogging: boolean;   // 启用事件日志
}

// 事件注册信息
export interface EventRegistration {
  id: string;
  handler: EventHandler;
  priority: EventPriority;
  eventTypes: string[];
  isActive: boolean;
}

// Hook返回值接口
export interface UseEventManagerReturn {
  registerEventHandler: (config: EventRegistration) => void;
  unregisterEventHandler: (id: string) => void;
  updateEventHandler: (id: string, handler: EventHandler) => void;
  setEventHandlerActive: (id: string, isActive: boolean) => void;
  emitEvent: (eventType: string, event: KeyboardEvent) => void;
  isKeyboardMode: boolean;
  currentFocus: string | null;
  setFocus: (focusId: string) => void;
  clearFocus: () => void;
}

// 默认配置
const DEFAULT_CONFIG: EventManagerConfig = {
  debounceDelay: 16,           // 16ms (60fps)
  throttleDelay: 100,          // 100ms
  enableFocusManagement: true,
  enableEventLogging: false
};

// 支持的事件类型
const SUPPORTED_EVENT_TYPES = [
  'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown',
  'Home', 'End', 'PageUp', 'PageDown',
  'Escape', 'Enter', 'Space'
];

export const useEventManager = (
  config: Partial<EventManagerConfig> = {}
): UseEventManagerReturn => {
  // 合并配置
  const finalConfig = { ...DEFAULT_CONFIG, ...config };
  
  // 状态管理
  const [isKeyboardMode, setIsKeyboardMode] = useState(false);
  const [currentFocus, setCurrentFocus] = useState<string | null>(null);
  
  // 引用
  const eventHandlersRef = useRef<Map<string, EventRegistration>>(new Map());
  const debounceTimersRef = useRef<Map<string, NodeJS.Timeout>>(new Map());
  const throttleTimersRef = useRef<Map<string, NodeJS.Timeout>>(new Map());
  const lastEventTimeRef = useRef<number>(0);
  
  // 事件日志
  const logEvent = useCallback((eventType: string, handlerId: string, action: string) => {
    if (finalConfig.enableEventLogging) {
      console.log(`[EventManager] ${action}: ${eventType} -> ${handlerId}`);
    }
  }, [finalConfig.enableEventLogging]);
  
  // 防抖处理
  const debounce = useCallback((key: string, callback: () => void) => {
    if (debounceTimersRef.current.has(key)) {
      clearTimeout(debounceTimersRef.current.get(key)!);
    }
    
    const timer = setTimeout(() => {
      callback();
      debounceTimersRef.current.delete(key);
    }, finalConfig.debounceDelay);
    
    debounceTimersRef.current.set(key, timer);
  }, [finalConfig.debounceDelay]);
  
  // 节流处理
  const throttle = useCallback((key: string, callback: () => void) => {
    const now = Date.now();
    const lastTime = lastEventTimeRef.current;
    
    if (now - lastTime >= finalConfig.throttleDelay) {
      callback();
      lastEventTimeRef.current = now;
    } else {
      if (throttleTimersRef.current.has(key)) {
        clearTimeout(throttleTimersRef.current.get(key)!);
      }
      
      const timer = setTimeout(() => {
        callback();
        lastEventTimeRef.current = Date.now();
        throttleTimersRef.current.delete(key);
      }, finalConfig.throttleDelay - (now - lastTime));
      
      throttleTimersRef.current.set(key, timer);
    }
  }, [finalConfig.throttleDelay]);
  
  // 获取活跃的事件处理器（按优先级排序）
  const getActiveHandlers = useCallback((eventType: string): EventRegistration[] => {
    const handlers: EventRegistration[] = [];
    
    eventHandlersRef.current.forEach((registration) => {
      if (registration.isActive && registration.eventTypes.includes(eventType)) {
        handlers.push(registration);
      }
    });
    
    // 按优先级排序（高优先级在前）
    return handlers.sort((a, b) => b.priority - a.priority);
  }, []);
  
  // 处理键盘事件
  const handleKeyboardEvent = useCallback((event: KeyboardEvent) => {
    const eventType = event.key;
    
    if (!SUPPORTED_EVENT_TYPES.includes(eventType)) {
      return;
    }
    
    // 获取活跃的处理器
    const activeHandlers = getActiveHandlers(eventType);
    
    if (activeHandlers.length === 0) {
      return;
    }
    
    // 防止默认行为
    event.preventDefault();
    event.stopPropagation();
    
    // 设置键盘模式
    setIsKeyboardMode(true);
    
    // 执行最高优先级的处理器
    const topHandler = activeHandlers[0];
    logEvent(eventType, topHandler.id, 'EXECUTE');
    
    try {
      topHandler.handler(event);
    } catch (error) {
      console.error(`[EventManager] Error in handler ${topHandler.id}:`, error);
    }
    
    // 延迟重置键盘模式
    debounce('keyboard-mode-reset', () => {
      setIsKeyboardMode(false);
    });
    
  }, [getActiveHandlers, logEvent, debounce]);
  
  // 注册事件处理器
  const registerEventHandler = useCallback((registration: EventRegistration) => {
    eventHandlersRef.current.set(registration.id, registration);
    logEvent('ALL', registration.id, 'REGISTER');
  }, [logEvent]);
  
  // 注销事件处理器
  const unregisterEventHandler = useCallback((id: string) => {
    const registration = eventHandlersRef.current.get(id);
    if (registration) {
      eventHandlersRef.current.delete(id);
      logEvent('ALL', id, 'UNREGISTER');
    }
  }, [logEvent]);
  
  // 更新事件处理器
  const updateEventHandler = useCallback((id: string, handler: EventHandler) => {
    const registration = eventHandlersRef.current.get(id);
    if (registration) {
      registration.handler = handler;
      logEvent('ALL', id, 'UPDATE');
    }
  }, [logEvent]);
  
  // 设置事件处理器活跃状态
  const setEventHandlerActive = useCallback((id: string, isActive: boolean) => {
    const registration = eventHandlersRef.current.get(id);
    if (registration) {
      registration.isActive = isActive;
      logEvent('ALL', id, isActive ? 'ACTIVATE' : 'DEACTIVATE');
    }
  }, [logEvent]);
  
  // 发送事件
  const emitEvent = useCallback((eventType: string, event: KeyboardEvent) => {
    handleKeyboardEvent(event);
  }, [handleKeyboardEvent]);
  
  // 设置焦点
  const setFocus = useCallback((focusId: string) => {
    setCurrentFocus(focusId);
    logEvent('FOCUS', focusId, 'SET');
  }, [logEvent]);
  
  // 清除焦点
  const clearFocus = useCallback(() => {
    setCurrentFocus(null);
    logEvent('FOCUS', 'NONE', 'CLEAR');
  }, [logEvent]);
  
  // 添加全局键盘事件监听
  useEffect(() => {
    document.addEventListener('keydown', handleKeyboardEvent, { capture: true });
    
    return () => {
      document.removeEventListener('keydown', handleKeyboardEvent, { capture: true });
      
      // 清理定时器
      debounceTimersRef.current.forEach(timer => clearTimeout(timer));
      throttleTimersRef.current.forEach(timer => clearTimeout(timer));
      debounceTimersRef.current.clear();
      throttleTimersRef.current.clear();
    };
  }, [handleKeyboardEvent]);
  
  // 焦点管理
  useEffect(() => {
    if (!finalConfig.enableFocusManagement) return;
    
    const handleFocusIn = (event: FocusEvent) => {
      const target = event.target as HTMLElement;
      if (target && target.dataset.focusId) {
        setFocus(target.dataset.focusId);
      }
    };
    
    const handleFocusOut = () => {
      clearFocus();
    };
    
    document.addEventListener('focusin', handleFocusIn);
    document.addEventListener('focusout', handleFocusOut);
    
    return () => {
      document.removeEventListener('focusin', handleFocusIn);
      document.removeEventListener('focusout', handleFocusOut);
    };
  }, [finalConfig.enableFocusManagement, setFocus, clearFocus]);
  
  return {
    registerEventHandler,
    unregisterEventHandler,
    updateEventHandler,
    setEventHandlerActive,
    emitEvent,
    isKeyboardMode,
    currentFocus,
    setFocus,
    clearFocus
  };
};

export default useEventManager;