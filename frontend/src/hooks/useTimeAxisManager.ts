/**
 * 时间轴管理器Hook - 统一时间轴控制
 * ================================
 * 
 * 功能特性：
 * - 管理时间轴状态（最新五个月范围）
 * - 键盘事件处理（左右箭头、Home/End、Page Up/Down）
 * - 时间轴同步更新
 * - 可见范围计算
 * - 边界检查和限制
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { useEventManager, EventPriority } from './useEventManager';

// 时间轴状态接口
export interface TimeAxisState {
  startIndex: number;
  endIndex: number;
  totalDataLength: number;
  visibleDataLength: number;
  isAtStart: boolean;
  isAtEnd: boolean;
  canMoveLeft: boolean;
  canMoveRight: boolean;
}

// Hook配置接口
interface UseTimeAxisManagerConfig {
  defaultVisibleLength?: number; // 默认可见数据长度
  minVisibleLength?: number; // 最小可见数据长度
  maxVisibleLength?: number; // 最大可见数据长度
  moveStep?: number; // 移动步长
  fastMoveStep?: number; // 快速移动步长
}

// Hook返回值接口
interface UseTimeAxisManagerReturn {
  timeAxisState: TimeAxisState | null;
  moveTimeAxis: (direction: 'left' | 'right', steps?: number) => void;
  jumpToTimeRange: (position: 'start' | 'end' | 'center') => void;
  resetTimeAxis: () => void;
  setVisibleLength: (length: number) => void;
  zoomIn: () => void;
  zoomOut: () => void;
  resetZoom: () => void;
}

export const useTimeAxisManager = (
  totalDataLength: number,
  config: UseTimeAxisManagerConfig = {}
): UseTimeAxisManagerReturn => {
  // 配置默认值
  // 5个月 ≈ 110个交易日，设置为120个数据点以确保覆盖5个月
  const {
    defaultVisibleLength = 120, // 默认显示5个月的数据（约120个交易日）
    minVisibleLength = 50,
    maxVisibleLength = 500,
    moveStep = 1,
    fastMoveStep = 10
  } = config;

  // 状态管理
  const [timeAxisState, setTimeAxisState] = useState<TimeAxisState | null>(null);
  const [visibleLength, setVisibleLength] = useState(defaultVisibleLength);
  
  // 引用
  const animationFrameRef = useRef<number | null>(null);
  const lastUpdateTimeRef = useRef<number>(0);
  const moveTimeAxisRef = useRef<((direction: 'left' | 'right', steps?: number) => void) | null>(null);
  const jumpToTimeRangeRef = useRef<((position: 'start' | 'end' | 'center') => void) | null>(null);
  
  // 使用统一事件管理器
  const eventManager = useEventManager({
    debounceDelay: 16,
    throttleDelay: 100,
    enableFocusManagement: true,
    enableEventLogging: false
  });

  // 计算时间轴状态
  const calculateTimeAxisState = useCallback((
    startIndex: number,
    endIndex: number,
    totalLength: number,
    visibleLength: number
  ): TimeAxisState => {
    const actualEndIndex = Math.min(endIndex, totalLength);
    const actualStartIndex = Math.max(startIndex, 0);
    const actualVisibleLength = actualEndIndex - actualStartIndex;

    return {
      startIndex: actualStartIndex,
      endIndex: actualEndIndex,
      totalDataLength: totalLength,
      visibleDataLength: actualVisibleLength,
      isAtStart: actualStartIndex <= 0,
      isAtEnd: actualEndIndex >= totalLength,
      canMoveLeft: actualStartIndex > 0,
      canMoveRight: actualEndIndex < totalLength
    };
  }, []);

  // 键盘事件处理器
  const handleKeyboardEvent = useCallback((event: KeyboardEvent) => {
    if (!timeAxisState || totalDataLength === 0) return;

    switch (event.key) {
      case 'ArrowLeft':
        moveTimeAxisRef.current?.('left', moveStep);
        break;
      case 'ArrowRight':
        moveTimeAxisRef.current?.('right', moveStep);
        break;
      case 'Home':
        jumpToTimeRangeRef.current?.('start');
        break;
      case 'End':
        jumpToTimeRangeRef.current?.('end');
        break;
      case 'PageUp':
        moveTimeAxisRef.current?.('left', fastMoveStep);
        break;
      case 'PageDown':
        moveTimeAxisRef.current?.('right', fastMoveStep);
        break;
      default:
        return;
    }
  }, [timeAxisState, totalDataLength, moveStep, fastMoveStep]);

  // 注册键盘事件处理器
  useEffect(() => {
    eventManager.registerEventHandler({
      id: 'time-axis-manager',
      handler: handleKeyboardEvent,
      priority: EventPriority.HIGH,
      eventTypes: ['ArrowLeft', 'ArrowRight', 'Home', 'End', 'PageUp', 'PageDown'],
      isActive: true
    });

    return () => {
      eventManager.unregisterEventHandler('time-axis-manager');
    };
  }, [eventManager, handleKeyboardEvent]);

  // 初始化时间轴状态
  const initializeTimeAxis = useCallback(() => {
    if (totalDataLength === 0) {
      setTimeAxisState(null);
      return;
    }

    const effectiveVisibleLength = Math.min(visibleLength, totalDataLength);
    const startIndex = Math.max(0, totalDataLength - effectiveVisibleLength);
    const endIndex = totalDataLength;

    const newState = calculateTimeAxisState(startIndex, endIndex, totalDataLength, effectiveVisibleLength);
    setTimeAxisState(newState);
  }, [totalDataLength, visibleLength, calculateTimeAxisState]);

  // 移动时间轴
  const moveTimeAxis = useCallback((direction: 'left' | 'right', steps: number = moveStep) => {
    if (!timeAxisState || totalDataLength === 0) return;

    const { startIndex, endIndex } = timeAxisState;
    let newStartIndex = startIndex;
    let newEndIndex = endIndex;

    if (direction === 'left') {
      // 向左移动（显示更早的数据）
      newStartIndex = Math.max(0, startIndex - steps);
      newEndIndex = Math.min(totalDataLength, endIndex - steps);
    } else {
      // 向右移动（显示更新的数据）
      newStartIndex = Math.min(totalDataLength - visibleLength, startIndex + steps);
      newEndIndex = Math.min(totalDataLength, startIndex + steps + visibleLength);
    }

    // 确保可见长度不变
    if (newEndIndex - newStartIndex !== visibleLength) {
      if (direction === 'left') {
        newEndIndex = newStartIndex + visibleLength;
      } else {
        newStartIndex = newEndIndex - visibleLength;
      }
    }

    // 边界检查
    newStartIndex = Math.max(0, newStartIndex);
    newEndIndex = Math.min(totalDataLength, newEndIndex);

    const newState = calculateTimeAxisState(newStartIndex, newEndIndex, totalDataLength, visibleLength);
    setTimeAxisState(newState);
  }, [timeAxisState, totalDataLength, visibleLength, moveStep, calculateTimeAxisState]);

  // 设置ref
  moveTimeAxisRef.current = moveTimeAxis;

  // 跳转到指定位置
  const jumpToTimeRange = useCallback((position: 'start' | 'end' | 'center') => {
    if (!timeAxisState || totalDataLength === 0) return;

    let newStartIndex: number;
    let newEndIndex: number;

    switch (position) {
      case 'start':
        // 跳转到开始位置
        newStartIndex = 0;
        newEndIndex = Math.min(visibleLength, totalDataLength);
        break;
      case 'end':
        // 跳转到结束位置（最新五个月）
        newEndIndex = totalDataLength;
        newStartIndex = Math.max(0, totalDataLength - visibleLength);
        break;
      case 'center':
        // 跳转到中心位置
        const centerIndex = Math.floor(totalDataLength / 2);
        newStartIndex = Math.max(0, centerIndex - Math.floor(visibleLength / 2));
        newEndIndex = Math.min(totalDataLength, newStartIndex + visibleLength);
        break;
      default:
        return;
    }

    const newState = calculateTimeAxisState(newStartIndex, newEndIndex, totalDataLength, visibleLength);
    setTimeAxisState(newState);
  }, [timeAxisState, totalDataLength, visibleLength, calculateTimeAxisState]);

  // 设置ref
  jumpToTimeRangeRef.current = jumpToTimeRange;

  // 重置时间轴
  const resetTimeAxis = useCallback(() => {
    initializeTimeAxis();
  }, [initializeTimeAxis]);

  // 设置可见长度
  const setVisibleLengthHandler = useCallback((length: number) => {
    const clampedLength = Math.max(minVisibleLength, Math.min(maxVisibleLength, length));
    setVisibleLength(clampedLength);
  }, [minVisibleLength, maxVisibleLength]);

  // 缩放功能
  const zoomIn = useCallback(() => {
    const newLength = Math.max(minVisibleLength, Math.floor(visibleLength * 0.8));
    setVisibleLengthHandler(newLength);
  }, [visibleLength, minVisibleLength, setVisibleLengthHandler]);

  const zoomOut = useCallback(() => {
    const newLength = Math.min(maxVisibleLength, Math.floor(visibleLength * 1.25));
    setVisibleLengthHandler(newLength);
  }, [visibleLength, maxVisibleLength, setVisibleLengthHandler]);

  const resetZoom = useCallback(() => {
    setVisibleLengthHandler(defaultVisibleLength);
  }, [defaultVisibleLength, setVisibleLengthHandler]);

  // 防抖更新
  const debouncedUpdate = useCallback(() => {
    const now = Date.now();
    if (now - lastUpdateTimeRef.current < 16) { // 约60fps
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
      animationFrameRef.current = requestAnimationFrame(() => {
        lastUpdateTimeRef.current = now;
        initializeTimeAxis();
      });
    } else {
      lastUpdateTimeRef.current = now;
      initializeTimeAxis();
    }
  }, [initializeTimeAxis]);

  // 监听数据长度变化
  useEffect(() => {
    debouncedUpdate();
  }, [totalDataLength]); // 移除debouncedUpdate依赖，避免无限循环

  // 监听可见长度变化
  useEffect(() => {
    if (timeAxisState) {
      debouncedUpdate();
    }
  }, [visibleLength]); // 移除debouncedUpdate依赖，避免无限循环

  // 清理函数
  useEffect(() => {
    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, []);

  return {
    timeAxisState,
    moveTimeAxis,
    jumpToTimeRange,
    resetTimeAxis,
    setVisibleLength: setVisibleLengthHandler,
    zoomIn,
    zoomOut,
    resetZoom
  };
};
