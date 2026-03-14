// WebSocket进度监听Hook
// 功能：管理WebSocket连接，监听任务进度更新
// 创建时间：2025-01-14

import { useState, useEffect, useRef, useCallback } from 'react';

interface ProgressData {
  task_id: string;
  stage: string;
  progress: number;
  message: string;
  data: Record<string, any>;
  timestamp: string;
}

interface UseWebSocketProgressOptions {
  onProgress?: (data: ProgressData) => void;
  onComplete?: (data: ProgressData) => void;
  onError?: (error: string) => void;
  autoReconnect?: boolean;
  reconnectInterval?: number;
}

interface UseWebSocketProgressReturn {
  isConnected: boolean;
  connect: (clientId?: string) => void;
  disconnect: () => void;
  sendMessage: (message: any) => void;
  getProgress: (taskId: string) => void;
  currentProgress: ProgressData | null;
}

export const useWebSocketProgress = (
  options: UseWebSocketProgressOptions = {}
): UseWebSocketProgressReturn => {
  const {
    onProgress,
    onComplete,
    onError,
    autoReconnect = true,
    reconnectInterval = 3000
  } = options;

  const [isConnected, setIsConnected] = useState(false);
  const [currentProgress, setCurrentProgress] = useState<ProgressData | null>(null);
  
  const wsRef = useRef<WebSocket | null>(null);
  const clientIdRef = useRef<string>('');
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const pingIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // 生成客户端ID
  const generateClientId = useCallback(() => {
    return `client_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }, []);

  // 处理WebSocket消息
  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      
      switch (data.type) {
        case 'progress_update':
          setCurrentProgress(data);
          onProgress?.(data);
          break;
          
        case 'progress_response':
          if (data.progress) {
            setCurrentProgress(data.progress);
            onProgress?.(data.progress);
          }
          break;
          
        case 'pong':
          // 心跳响应
          break;
          
        default:
          console.log('收到未知消息类型:', data.type);
      }
    } catch (error) {
      console.error('解析WebSocket消息失败:', error);
    }
  }, [onProgress, onComplete, onError]);

  // 处理WebSocket错误
  const handleError = useCallback((error: Event) => {
    console.error('WebSocket错误:', error);
    setIsConnected(false);
    onError?.('WebSocket连接错误');
  }, [onError]);

  // 处理WebSocket关闭
  const handleClose = useCallback(() => {
    console.log('WebSocket连接关闭');
    setIsConnected(false);
    
    // 清理定时器
    if (pingIntervalRef.current) {
      clearInterval(pingIntervalRef.current);
      pingIntervalRef.current = null;
    }
    
    // 自动重连
    if (autoReconnect && clientIdRef.current) {
      reconnectTimeoutRef.current = setTimeout(() => {
        connect(clientIdRef.current);
      }, reconnectInterval);
    }
  }, [autoReconnect, reconnectInterval]);

  // 连接WebSocket
  const connect = useCallback((clientId?: string) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    const id = clientId || generateClientId();
    clientIdRef.current = id;

    try {
      const wsUrl = `ws://localhost:8000/api/v1/ws/${id}`;
      wsRef.current = new WebSocket(wsUrl);

      wsRef.current.onopen = () => {
        console.log('WebSocket连接成功:', id);
        setIsConnected(true);
        
        // 启动心跳
        pingIntervalRef.current = setInterval(() => {
          if (wsRef.current?.readyState === WebSocket.OPEN) {
            sendMessage({
              type: 'ping',
              timestamp: Date.now()
            });
          }
        }, 30000);
      };

      wsRef.current.onmessage = handleMessage;
      wsRef.current.onerror = handleError;
      wsRef.current.onclose = handleClose;

    } catch (error) {
      console.error('WebSocket连接失败:', error);
      onError?.('WebSocket连接失败');
    }
  }, [generateClientId, handleMessage, handleError, handleClose, onError]);

  // 断开WebSocket连接
  const disconnect = useCallback(() => {
    // 清理重连定时器
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    // 清理心跳定时器
    if (pingIntervalRef.current) {
      clearInterval(pingIntervalRef.current);
      pingIntervalRef.current = null;
    }

    // 关闭WebSocket连接
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    setIsConnected(false);
    clientIdRef.current = '';
  }, []);

  // 发送消息
  const sendMessage = useCallback((message: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket未连接，无法发送消息');
    }
  }, []);

  // 获取任务进度
  const getProgress = useCallback((taskId: string) => {
    sendMessage({
      type: 'get_progress',
      task_id: taskId
    });
  }, [sendMessage]);

  // 组件卸载时清理
  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    isConnected,
    connect,
    disconnect,
    sendMessage,
    getProgress,
    currentProgress
  };
};
