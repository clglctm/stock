/**
 * 编辑器通信服务
 * ==================
 * 
 * 功能特性：
 * - 统一的消息通信机制
 * - 请求-响应匹配
 * - 消息队列和重试机制
 * - 连接状态监控
 * - 性能统计和错误处理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import {
  EditorMessage,
  EditorResponse,
  MessageType,
  MessageAction,
  PageType,
  EditorEvent,
  EditorEventListener,
} from '../types/editor';
import editorConfigService from './editorConfigService';

interface PendingRequest {
  requestId: string;
  timestamp: number;
  timeout: number;
  resolve: (response: EditorResponse) => void;
  reject: (error: Error) => void;
}

interface MessageQueue {
  messages: EditorMessage[];
  isProcessing: boolean;
  maxRetries: number;
  retryDelay: number;
}

class EditorCommunicationService {
  private pendingRequests: Map<string, PendingRequest>;
  private messageQueue: MessageQueue;
  private eventListeners: Map<string, EditorEventListener[]>;
  private isInitialized: boolean;
  private targetWindow: Window | null;
  private connectionStatus: 'connected' | 'disconnected' | 'connecting';
  private stats: {
    messagesSent: number;
    messagesReceived: number;
    errors: number;
    averageResponseTime: number;
    connectionAttempts: number;
  };

  constructor() {
    this.pendingRequests = new Map();
    this.messageQueue = {
      messages: [],
      isProcessing: false,
      maxRetries: 3,
      retryDelay: 1000,
    };
    this.eventListeners = new Map();
    this.isInitialized = false;
    this.targetWindow = null;
    this.connectionStatus = 'disconnected';
    this.stats = {
      messagesSent: 0,
      messagesReceived: 0,
      errors: 0,
      averageResponseTime: 0,
      connectionAttempts: 0,
    };

    // 延迟初始化：不在构造函数中初始化，避免首页加载时不必要的初始化
    // this.initialize();
  }

  /**
   * 初始化通信服务（延迟加载）
   */
  private async initialize(): Promise<void> {
    if (this.isInitialized) {
      return; // 避免重复初始化
    }
    try {
      // 设置消息监听器
      this.setupMessageListener();
      
      // 启动消息队列处理器
      this.startMessageQueueProcessor();
      
      // 启动连接状态监控
      this.startConnectionMonitoring();
      
      this.isInitialized = true;
      this.connectionStatus = 'connected';
      
      console.log('✅ 编辑器通信服务初始化成功');
      
    } catch (error) {
      console.error('❌ 编辑器通信服务初始化失败:', error);
      throw error;
    }
  }

  /**
   * 设置目标窗口（自动初始化）
   */
  async setTargetWindow(window: Window): Promise<void> {
    // 首次设置目标窗口时自动初始化
    if (!this.isInitialized) {
      await this.initialize();
    }
    
    this.targetWindow = window;
    this.connectionStatus = 'connected';
    console.log('✅ 目标窗口已设置');
  }

  /**
   * 发送消息
   */
  async sendMessage(
    type: MessageType,
    action?: MessageAction,
    data?: any,
    pageType?: PageType
  ): Promise<EditorResponse> {
    const startTime = performance.now();
    
    try {
      const config = editorConfigService.getConfig();
      const requestId = this.generateRequestId();
      
      const message: EditorMessage = {
        type,
        action,
        data,
        timestamp: Date.now(),
        requestId,
        pageType: pageType || config.pageType,
        source: 'parent',
      };

      // 检查连接状态
      if (this.connectionStatus !== 'connected') {
        throw new Error('编辑器连接未建立');
      }

      // 发送消息
      await this.sendMessageToTarget(message);
      
      this.stats.messagesSent++;
      
      // 等待响应
      const response = await this.waitForResponse(requestId, config.communication.timeout);
      
      const responseTime = performance.now() - startTime;
      this.updateAverageResponseTime(responseTime);
      
      console.log('✅ 消息发送成功:', {
        type,
        action,
        requestId,
        responseTime
      });
      
      return response;
      
    } catch (error) {
      this.stats.errors++;
      console.error('❌ 消息发送失败:', error);
      throw error;
    }
  }

  /**
   * 发送消息到目标窗口
   */
  private async sendMessageToTarget(message: EditorMessage): Promise<void> {
    if (!this.targetWindow) {
      throw new Error('目标窗口未设置');
    }

    try {
      this.targetWindow.postMessage(message, '*');
    } catch (error) {
      throw new Error(`发送消息失败: ${error}`);
    }
  }

  /**
   * 等待响应
   */
  private async waitForResponse(requestId: string, timeout: number): Promise<EditorResponse> {
    return new Promise((resolve, reject) => {
      const timeoutId = setTimeout(() => {
        this.pendingRequests.delete(requestId);
        reject(new Error(`请求超时: ${requestId}`));
      }, timeout);

      this.pendingRequests.set(requestId, {
        requestId,
        timestamp: Date.now(),
        timeout: timeoutId as any,
        resolve: (response) => {
          clearTimeout(timeoutId);
          resolve(response);
        },
        reject: (error) => {
          clearTimeout(timeoutId);
          reject(error);
        },
      });
    });
  }

  /**
   * 处理接收到的消息
   */
  private handleReceivedMessage(event: MessageEvent): void {
    try {
      const message = event.data as EditorMessage;
      
      if (!this.isValidMessage(message)) {
        return;
      }

      this.stats.messagesReceived++;

      // 处理响应消息
      if (message.type === 'response') {
        this.handleResponseMessage(message);
        return;
      }

      // 处理其他类型的消息
      this.handleIncomingMessage(message);

    } catch (error) {
      this.stats.errors++;
      console.error('❌ 处理接收消息失败:', error);
    }
  }

  /**
   * 处理响应消息
   */
  private handleResponseMessage(message: EditorMessage): void {
    const requestId = message.requestId;
    if (!requestId) {
      console.warn('⚠️ 响应消息缺少请求ID');
      return;
    }

    const pendingRequest = this.pendingRequests.get(requestId);
    if (!pendingRequest) {
      console.warn('⚠️ 未找到对应的待处理请求:', requestId);
      return;
    }

    const response: EditorResponse = {
      success: true,
      data: message.data,
      requestId,
      timestamp: Date.now(),
      type: message.type,
    };

    this.pendingRequests.delete(requestId);
    pendingRequest.resolve(response);
  }

  /**
   * 处理传入消息
   */
  private handleIncomingMessage(message: EditorMessage): void {
    // 发出事件通知
    this.emitEvent({
      type: 'message-received',
      timestamp: Date.now(),
      pageType: message.pageType || 'default',
      data: { message }
    });

    // 根据消息类型处理
    switch (message.type) {
      case 'config':
        this.handleConfigMessage(message);
        break;
      case 'content':
        this.handleContentMessage(message);
        break;
      case 'status':
        this.handleStatusMessage(message);
        break;
      case 'error':
        this.handleErrorMessage(message);
        break;
      default:
        console.warn('⚠️ 未知消息类型:', message.type);
    }
  }

  /**
   * 处理配置消息
   */
  private handleConfigMessage(message: EditorMessage): void {
    console.log('📋 收到配置消息:', message.data);
    // 这里可以更新编辑器配置
  }

  /**
   * 处理内容消息
   */
  private handleContentMessage(message: EditorMessage): void {
    console.log('📄 收到内容消息:', message.action);
    // 这里可以处理内容更新
  }

  /**
   * 处理状态消息
   */
  private handleStatusMessage(message: EditorMessage): void {
    console.log('📊 收到状态消息:', message.data);
    // 这里可以更新编辑器状态
  }

  /**
   * 处理错误消息
   */
  private handleErrorMessage(message: EditorMessage): void {
    console.error('❌ 收到错误消息:', message.data);
    this.stats.errors++;
  }

  /**
   * 验证消息格式
   */
  private isValidMessage(message: any): message is EditorMessage {
    return (
      message &&
      typeof message === 'object' &&
      typeof message.type === 'string' &&
      typeof message.timestamp === 'number'
    );
  }

  /**
   * 生成请求ID
   */
  private generateRequestId(): string {
    return `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 更新平均响应时间
   */
  private updateAverageResponseTime(responseTime: number): void {
    const totalMessages = this.stats.messagesSent;
    this.stats.averageResponseTime = 
      (this.stats.averageResponseTime * (totalMessages - 1) + responseTime) / totalMessages;
  }

  /**
   * 设置消息监听器
   */
  private setupMessageListener(): void {
    window.addEventListener('message', this.handleReceivedMessage.bind(this));
  }

  /**
   * 启动消息队列处理器
   */
  private startMessageQueueProcessor(): void {
    setInterval(() => {
      this.processMessageQueue();
    }, 100);
  }

  /**
   * 处理消息队列
   */
  private processMessageQueue(): void {
    if (this.messageQueue.isProcessing || this.messageQueue.messages.length === 0) {
      return;
    }

    this.messageQueue.isProcessing = true;

    const message = this.messageQueue.messages.shift();
    if (message) {
      this.sendMessageToTarget(message)
        .then(() => {
          console.log('✅ 队列消息发送成功');
        })
        .catch((error) => {
          console.error('❌ 队列消息发送失败:', error);
          this.retryMessage(message);
        })
        .finally(() => {
          this.messageQueue.isProcessing = false;
        });
    }
  }

  /**
   * 重试消息
   */
  private retryMessage(message: EditorMessage): void {
    if (!message.retryCount) {
      message.retryCount = 0;
    }

    if (message.retryCount < this.messageQueue.maxRetries) {
      message.retryCount++;
      setTimeout(() => {
        this.messageQueue.messages.unshift(message);
      }, this.messageQueue.retryDelay * message.retryCount);
    } else {
      console.error('❌ 消息重试次数超限:', message);
    }
  }

  /**
   * 启动连接状态监控
   */
  private startConnectionMonitoring(): void {
    setInterval(() => {
      this.checkConnectionStatus();
    }, 5000);
  }

  /**
   * 检查连接状态
   */
  private checkConnectionStatus(): void {
    if (this.targetWindow) {
      try {
        // 尝试发送ping消息
        this.targetWindow.postMessage({
          type: 'ping',
          timestamp: Date.now(),
        }, '*');
        
        if (this.connectionStatus !== 'connected') {
          this.connectionStatus = 'connected';
          this.emitEvent({
            type: 'connection-restored',
            timestamp: Date.now(),
            pageType: 'default',
          });
        }
      } catch (error) {
        if (this.connectionStatus === 'connected') {
          this.connectionStatus = 'disconnected';
          this.emitEvent({
            type: 'connection-lost',
            timestamp: Date.now(),
            pageType: 'default',
          });
        }
      }
    }
  }

  /**
   * 添加事件监听器
   */
  addEventListener(eventType: string, listener: EditorEventListener): void {
    if (!this.eventListeners.has(eventType)) {
      this.eventListeners.set(eventType, []);
    }
    this.eventListeners.get(eventType)!.push(listener);
  }

  /**
   * 移除事件监听器
   */
  removeEventListener(eventType: string, listener: EditorEventListener): void {
    const listeners = this.eventListeners.get(eventType);
    if (listeners) {
      const index = listeners.indexOf(listener);
      if (index > -1) {
        listeners.splice(index, 1);
      }
    }
  }

  /**
   * 发出事件
   */
  private emitEvent(event: EditorEvent): void {
    const listeners = this.eventListeners.get(event.type);
    if (listeners) {
      listeners.forEach(listener => {
        try {
          listener(event);
        } catch (error) {
          console.error('事件监听器执行失败:', error);
        }
      });
    }
  }

  /**
   * 获取连接状态
   */
  getConnectionStatus(): string {
    return this.connectionStatus;
  }

  /**
   * 获取统计信息
   */
  getStats() {
    return { ...this.stats };
  }

  /**
   * 清除待处理请求
   */
  clearPendingRequests(): void {
    this.pendingRequests.forEach(request => {
      clearTimeout(request.timeout);
      request.reject(new Error('请求被取消'));
    });
    this.pendingRequests.clear();
    console.log('✅ 待处理请求已清除');
  }

  /**
   * 重置统计信息
   */
  resetStats(): void {
    this.stats = {
      messagesSent: 0,
      messagesReceived: 0,
      errors: 0,
      averageResponseTime: 0,
      connectionAttempts: 0,
    };
    console.log('✅ 统计信息已重置');
  }

  /**
   * 销毁服务
   */
  destroy(): void {
    this.clearPendingRequests();
    this.messageQueue.messages = [];
    this.eventListeners.clear();
    this.targetWindow = null;
    this.isInitialized = false;
    this.connectionStatus = 'disconnected';
    console.log('✅ 编辑器通信服务已销毁');
  }
}

// 创建单例实例
const editorCommunicationService = new EditorCommunicationService();

export default editorCommunicationService;
export { EditorCommunicationService };
