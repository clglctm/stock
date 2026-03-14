/**
 * 错误处理服务
 * ================
 * 
 * 提供统一的错误处理和用户友好的错误消息
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

export interface ErrorInfo {
  code: string;
  message: string;
  details?: any;
  timestamp: Date;
  component?: string;
  action?: string;
}

export interface ErrorHandlerConfig {
  enableLogging: boolean;
  enableUserNotification: boolean;
  enableErrorReporting: boolean;
  maxRetries: number;
  retryDelay: number;
}

export class ErrorHandler {
  private static instance: ErrorHandler;
  private config: ErrorHandlerConfig;
  private errorLog: ErrorInfo[] = [];

  private constructor(config: ErrorHandlerConfig = {
    enableLogging: true,
    enableUserNotification: true,
    enableErrorReporting: false,
    maxRetries: 3,
    retryDelay: 1000,
  }) {
    this.config = config;
  }

  public static getInstance(config?: ErrorHandlerConfig): ErrorHandler {
    if (!ErrorHandler.instance) {
      ErrorHandler.instance = new ErrorHandler(config);
    }
    return ErrorHandler.instance;
  }

  /**
   * 处理错误
   */
  public handleError(error: Error | string, context?: {
    component?: string;
    action?: string;
    details?: any;
  }): ErrorInfo {
    const errorInfo: ErrorInfo = {
      code: this.getErrorCode(error),
      message: this.getErrorMessage(error),
      details: context?.details,
      timestamp: new Date(),
      component: context?.component,
      action: context?.action,
    };

    // 记录错误
    if (this.config.enableLogging) {
      this.logError(errorInfo);
    }

    // 添加到错误日志
    this.errorLog.push(errorInfo);
    if (this.errorLog.length > 100) {
      this.errorLog = this.errorLog.slice(-50); // 保留最近50个错误
    }

    // 通知用户
    if (this.config.enableUserNotification) {
      this.notifyUser(errorInfo);
    }

    return errorInfo;
  }

  /**
   * 获取错误代码
   */
  private getErrorCode(error: Error | string): string {
    if (typeof error === 'string') {
      return 'UNKNOWN_ERROR';
    }

    // 根据错误类型返回相应的代码
    if (error.name === 'NetworkError' || error.message.includes('fetch')) {
      return 'NETWORK_ERROR';
    }
    if (error.name === 'TypeError') {
      return 'TYPE_ERROR';
    }
    if (error.name === 'ReferenceError') {
      return 'REFERENCE_ERROR';
    }
    if (error.message.includes('timeout')) {
      return 'TIMEOUT_ERROR';
    }
    if (error.message.includes('permission')) {
      return 'PERMISSION_ERROR';
    }

    return 'UNKNOWN_ERROR';
  }

  /**
   * 获取用户友好的错误消息
   */
  private getErrorMessage(error: Error | string): string {
    if (typeof error === 'string') {
      return error;
    }

    const code = this.getErrorCode(error);

    switch (code) {
      case 'NETWORK_ERROR':
        return '网络连接失败，请检查网络设置后重试';
      case 'TIMEOUT_ERROR':
        return '请求超时，请稍后重试';
      case 'PERMISSION_ERROR':
        return '权限不足，请检查访问权限';
      case 'TYPE_ERROR':
        return '数据类型错误，请检查输入数据';
      case 'REFERENCE_ERROR':
        return '引用错误，请刷新页面重试';
      default:
        return error.message || '未知错误，请稍后重试';
    }
  }

  /**
   * 记录错误
   */
  private logError(errorInfo: ErrorInfo): void {
    console.error('错误详情:', {
      code: errorInfo.code,
      message: errorInfo.message,
      component: errorInfo.component,
      action: errorInfo.action,
      timestamp: errorInfo.timestamp,
      details: errorInfo.details,
    });
  }

  /**
   * 通知用户
   */
  private notifyUser(errorInfo: ErrorInfo): void {
    // 这里可以集成通知系统，比如Toast、Modal等
    // 现在使用简单的alert
    if (errorInfo.code !== 'UNKNOWN_ERROR') {
      console.warn('用户通知:', errorInfo.message);
    }
  }

  /**
   * 重试操作
   */
  public async retry<T>(
    operation: () => Promise<T>,
    context?: {
      component?: string;
      action?: string;
      maxRetries?: number;
      retryDelay?: number;
    }
  ): Promise<T> {
    const maxRetries = context?.maxRetries || this.config.maxRetries;
    const retryDelay = context?.retryDelay || this.config.retryDelay;
    let lastError: Error | null = null;

    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      try {
        return await operation();
      } catch (error) {
        lastError = error as Error;
        
        if (attempt < maxRetries) {
          console.warn(`操作失败，第${attempt}次重试...`, error);
          await this.delay(retryDelay * attempt); // 递增延迟
        } else {
          this.handleError(lastError, context);
          throw lastError;
        }
      }
    }

    throw lastError || new Error('重试失败');
  }

  /**
   * 延迟函数
   */
  private delay(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  /**
   * 获取错误日志
   */
  public getErrorLog(): ErrorInfo[] {
    return [...this.errorLog];
  }

  /**
   * 清空错误日志
   */
  public clearErrorLog(): void {
    this.errorLog = [];
  }

  /**
   * 获取错误统计
   */
  public getErrorStats(): {
    total: number;
    byCode: Record<string, number>;
    byComponent: Record<string, number>;
    recent: ErrorInfo[];
  } {
    const byCode: Record<string, number> = {};
    const byComponent: Record<string, number> = {};
    const recent = this.errorLog.slice(-10);

    this.errorLog.forEach(error => {
      byCode[error.code] = (byCode[error.code] || 0) + 1;
      if (error.component) {
        byComponent[error.component] = (byComponent[error.component] || 0) + 1;
      }
    });

    return {
      total: this.errorLog.length,
      byCode,
      byComponent,
      recent,
    };
  }
}

// 导出单例实例
export const errorHandler = ErrorHandler.getInstance();

// 导出便捷函数
export const handleError = (error: Error | string, context?: {
  component?: string;
  action?: string;
  details?: any;
}) => errorHandler.handleError(error, context);

export const retry = <T>(
  operation: () => Promise<T>,
  context?: {
    component?: string;
    action?: string;
    maxRetries?: number;
    retryDelay?: number;
  }
) => errorHandler.retry(operation, context);
