/**
 * 连接管理器
 * ============
 * 
 * 管理WebSocket和SSE连接，实现自动重连机制，提供连接状态监控
 * 防止连接泄漏和内存问题
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { EventEmitter } from 'events';

// 连接类型枚举
export enum ConnectionType {
  SSE = 'sse',
  WEBSOCKET = 'websocket'
}

// 连接状态枚举
export enum ConnectionStatus {
  DISCONNECTED = 'disconnected',
  CONNECTING = 'connecting',
  CONNECTED = 'connected',
  RECONNECTING = 'reconnecting',
  ERROR = 'error'
}

// 连接配置接口
export interface ConnectionConfig {
  url: string;
  type: ConnectionType;
  maxRetries?: number;
  retryDelay?: number;
  timeout?: number;
  heartbeatInterval?: number;
}

// 连接信息接口
export interface ConnectionInfo {
  id: string;
  config: ConnectionConfig;
  status: ConnectionStatus;
  retryCount: number;
  lastActivity: Date;
  createdAt: Date;
  error?: string;
}

// 连接事件接口
export interface ConnectionEvents {
  connected: (connectionId: string) => void;
  disconnected: (connectionId: string) => void;
  data: (connectionId: string, data: any) => void;
  error: (connectionId: string, error: Error) => void;
  retry: (connectionId: string, retryCount: number) => void;
}

/**
 * 连接管理器类
 */
export class ConnectionManager extends EventEmitter {
  private connections: Map<string, ConnectionInfo> = new Map();
  private connectionInstances: Map<string, EventSource | WebSocket> = new Map();
  private retryTimeouts: Map<string, NodeJS.Timeout> = new Map();
  private heartbeatIntervals: Map<string, NodeJS.Timeout> = new Map();
  
  // 默认配置
  private defaultConfig = {
    maxRetries: 5,
    retryDelay: 1000,
    timeout: 30000,
    heartbeatInterval: 30000
  };

  constructor() {
    super();
    this.setupGlobalCleanup();
  }

  /**
   * 创建SSE连接
   */
  createSSEConnection(config: ConnectionConfig): string {
    const connectionId = this.generateConnectionId();
    
    // 合并配置
    const finalConfig = { ...this.defaultConfig, ...config };
    
    // 创建连接信息
    const connectionInfo: ConnectionInfo = {
      id: connectionId,
      config: finalConfig,
      status: ConnectionStatus.DISCONNECTED,
      retryCount: 0,
      lastActivity: new Date(),
      createdAt: new Date()
    };

    this.connections.set(connectionId, connectionInfo);
    
    // 开始连接
    this.connectSSE(connectionId);
    
    return connectionId;
  }

  /**
   * 创建WebSocket连接
   */
  createWebSocketConnection(config: ConnectionConfig): string {
    const connectionId = this.generateConnectionId();
    
    // 合并配置
    const finalConfig = { ...this.defaultConfig, ...config };
    
    // 创建连接信息
    const connectionInfo: ConnectionInfo = {
      id: connectionId,
      config: finalConfig,
      status: ConnectionStatus.DISCONNECTED,
      retryCount: 0,
      lastActivity: new Date(),
      createdAt: new Date()
    };

    this.connections.set(connectionId, connectionInfo);
    
    // 开始连接
    this.connectWebSocket(connectionId);
    
    return connectionId;
  }

  /**
   * 连接SSE
   */
  private connectSSE(connectionId: string): void {
    const connectionInfo = this.connections.get(connectionId);
    if (!connectionInfo) return;

    try {
      connectionInfo.status = ConnectionStatus.CONNECTING;
      this.emit('connecting', connectionId);

      // 创建EventSource
      const eventSource = new EventSource(connectionInfo.config.url);
      this.connectionInstances.set(connectionId, eventSource);

      // 连接成功
      eventSource.onopen = () => {
        connectionInfo.status = ConnectionStatus.CONNECTED;
        connectionInfo.retryCount = 0;
        connectionInfo.lastActivity = new Date();
        this.emit('connected', connectionId);
        this.startHeartbeat(connectionId);
      };

      // 接收数据
      eventSource.onmessage = (event) => {
        connectionInfo.lastActivity = new Date();
        try {
          const data = JSON.parse(event.data);
          this.emit('data', connectionId, data);
        } catch (error) {
          console.warn('SSE数据解析失败:', error);
        }
      };

      // 连接错误
      eventSource.onerror = (error) => {
        connectionInfo.status = ConnectionStatus.ERROR;
        connectionInfo.error = error instanceof Error ? error.message : String(error);
        this.emit('error', connectionId, error);
        this.handleConnectionError(connectionId);
      };

    } catch (error) {
      connectionInfo.status = ConnectionStatus.ERROR;
      connectionInfo.error = error instanceof Error ? error.message : String(error);
      this.emit('error', connectionId, error);
      this.handleConnectionError(connectionId);
    }
  }

  /**
   * 连接WebSocket
   */
  private connectWebSocket(connectionId: string): void {
    const connectionInfo = this.connections.get(connectionId);
    if (!connectionInfo) return;

    try {
      connectionInfo.status = ConnectionStatus.CONNECTING;
      this.emit('connecting', connectionId);

      // 创建WebSocket
      const websocket = new WebSocket(connectionInfo.config.url);
      this.connectionInstances.set(connectionId, websocket);

      // 连接成功
      websocket.onopen = () => {
        connectionInfo.status = ConnectionStatus.CONNECTED;
        connectionInfo.retryCount = 0;
        connectionInfo.lastActivity = new Date();
        this.emit('connected', connectionId);
        this.startHeartbeat(connectionId);
      };

      // 接收数据
      websocket.onmessage = (event) => {
        connectionInfo.lastActivity = new Date();
        try {
          const data = JSON.parse(event.data);
          this.emit('data', connectionId, data);
        } catch (error) {
          console.warn('WebSocket数据解析失败:', error);
        }
      };

      // 连接关闭
      websocket.onclose = (event) => {
        connectionInfo.status = ConnectionStatus.DISCONNECTED;
        this.emit('disconnected', connectionId);
        this.handleConnectionError(connectionId);
      };

      // 连接错误
      websocket.onerror = (error) => {
        connectionInfo.status = ConnectionStatus.ERROR;
        connectionInfo.error = error instanceof Error ? error.message : String(error);
        this.emit('error', connectionId, error);
        this.handleConnectionError(connectionId);
      };

    } catch (error) {
      connectionInfo.status = ConnectionStatus.ERROR;
      connectionInfo.error = error instanceof Error ? error.message : String(error);
      this.emit('error', connectionId, error);
      this.handleConnectionError(connectionId);
    }
  }

  /**
   * 处理连接错误
   */
  private handleConnectionError(connectionId: string): void {
    const connectionInfo = this.connections.get(connectionId);
    if (!connectionInfo) return;

    // 检查是否需要重试
    if (connectionInfo.retryCount < connectionInfo.config.maxRetries!) {
      connectionInfo.retryCount++;
      connectionInfo.status = ConnectionStatus.RECONNECTING;
      
      this.emit('retry', connectionId, connectionInfo.retryCount);
      
      // 延迟重试
      const delay = connectionInfo.config.retryDelay! * Math.pow(2, connectionInfo.retryCount - 1);
      const timeout = setTimeout(() => {
        this.retryTimeouts.delete(connectionId);
        
        // 清理现有连接
        this.cleanupConnection(connectionId);
        
        // 重新连接
        if (connectionInfo.config.type === ConnectionType.SSE) {
          this.connectSSE(connectionId);
        } else {
          this.connectWebSocket(connectionId);
        }
      }, delay);
      
      this.retryTimeouts.set(connectionId, timeout);
    } else {
      // 超过最大重试次数，断开连接
      this.disconnect(connectionId);
    }
  }

  /**
   * 开始心跳检测
   */
  private startHeartbeat(connectionId: string): void {
    const connectionInfo = this.connections.get(connectionId);
    if (!connectionInfo) return;

    // 清除现有心跳
    this.stopHeartbeat(connectionId);

    const interval = setInterval(() => {
      const now = new Date();
      const timeSinceLastActivity = now.getTime() - connectionInfo.lastActivity.getTime();
      
      // 如果超过心跳间隔时间没有活动，认为连接断开
      if (timeSinceLastActivity > connectionInfo.config.heartbeatInterval!) {
        console.warn(`连接 ${connectionId} 心跳超时`);
        this.handleConnectionError(connectionId);
      }
    }, connectionInfo.config.heartbeatInterval);

    this.heartbeatIntervals.set(connectionId, interval);
  }

  /**
   * 停止心跳检测
   */
  private stopHeartbeat(connectionId: string): void {
    const interval = this.heartbeatIntervals.get(connectionId);
    if (interval) {
      clearInterval(interval);
      this.heartbeatIntervals.delete(connectionId);
    }
  }

  /**
   * 断开连接
   */
  disconnect(connectionId: string): void {
    const connectionInfo = this.connections.get(connectionId);
    if (!connectionInfo) return;

    // 清理连接
    this.cleanupConnection(connectionId);
    
    // 更新状态
    connectionInfo.status = ConnectionStatus.DISCONNECTED;
    this.emit('disconnected', connectionId);
  }

  /**
   * 清理连接
   */
  private cleanupConnection(connectionId: string): void {
    // 清理连接实例
    const instance = this.connectionInstances.get(connectionId);
    if (instance) {
      if (instance instanceof EventSource) {
        instance.close();
      } else if (instance instanceof WebSocket) {
        instance.close();
      }
      this.connectionInstances.delete(connectionId);
    }

    // 清理重试超时
    const retryTimeout = this.retryTimeouts.get(connectionId);
    if (retryTimeout) {
      clearTimeout(retryTimeout);
      this.retryTimeouts.delete(connectionId);
    }

    // 停止心跳
    this.stopHeartbeat(connectionId);
  }

  /**
   * 断开所有连接
   */
  disconnectAll(): void {
    const connectionIds = Array.from(this.connections.keys());
    connectionIds.forEach(connectionId => {
      this.disconnect(connectionId);
    });
  }

  /**
   * 获取连接信息
   */
  getConnectionInfo(connectionId: string): ConnectionInfo | undefined {
    return this.connections.get(connectionId);
  }

  /**
   * 获取所有连接
   */
  getAllConnections(): ConnectionInfo[] {
    return Array.from(this.connections.values());
  }

  /**
   * 获取连接统计
   */
  getConnectionStats(): {
    total: number;
    connected: number;
    connecting: number;
    reconnecting: number;
    error: number;
    disconnected: number;
  } {
    const connections = Array.from(this.connections.values());
    
    return {
      total: connections.length,
      connected: connections.filter(c => c.status === ConnectionStatus.CONNECTED).length,
      connecting: connections.filter(c => c.status === ConnectionStatus.CONNECTING).length,
      reconnecting: connections.filter(c => c.status === ConnectionStatus.RECONNECTING).length,
      error: connections.filter(c => c.status === ConnectionStatus.ERROR).length,
      disconnected: connections.filter(c => c.status === ConnectionStatus.DISCONNECTED).length
    };
  }

  /**
   * 生成连接ID
   */
  private generateConnectionId(): string {
    return `conn_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 设置全局清理
   */
  private setupGlobalCleanup(): void {
    // 页面卸载时清理所有连接
    window.addEventListener('beforeunload', () => {
      this.disconnectAll();
    });

    // 页面隐藏时暂停连接
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        // 页面隐藏时可以选择暂停连接或降低频率
        console.log('页面隐藏，连接管理策略待实现');
      } else {
        // 页面显示时恢复正常连接
        console.log('页面显示，恢复正常连接');
      }
    });
  }

  /**
   * 销毁连接管理器
   */
  destroy(): void {
    this.disconnectAll();
    this.removeAllListeners();
  }
}

// 全局连接管理器实例
export const connectionManager = new ConnectionManager();

// React Hook for connection management
export const useConnectionManager = () => {
  return connectionManager;
};

export default ConnectionManager;
