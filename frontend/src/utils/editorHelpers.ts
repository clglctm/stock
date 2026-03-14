/**
 * 编辑器工具函数
 * ================
 * 
 * 功能特性：
 * - 配置验证和错误处理
 * - 编辑器状态管理
 * - 性能监控和调试
 * - 通用工具函数
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import {
  EditorConfig,
  EditorState,
  EditorMessage,
  EditorResponse,
  ConfigValidationResult,
  PageType,
  EditorPerformanceStats,
} from '../types/editor';

/**
 * 配置验证工具类
 */
export class ConfigValidator {
  /**
   * 验证编辑器配置
   */
  static validateEditorConfig(config: EditorConfig): ConfigValidationResult {
    const errors: string[] = [];
    const warnings: string[] = [];
    const suggestions: string[] = [];

    // 验证必需字段
    if (!config.pageType) {
      errors.push('页面类型不能为空');
    }

    if (!config.features) {
      errors.push('功能配置不能为空');
    } else {
      this.validateFeatures(config.features, errors, warnings, suggestions);
    }

    if (!config.styling) {
      errors.push('样式配置不能为空');
    } else {
      this.validateStyling(config.styling, errors, warnings, suggestions);
    }

    if (!config.communication) {
      errors.push('通信配置不能为空');
    } else {
      this.validateCommunication(config.communication, errors, warnings, suggestions);
    }

    // 验证版本信息
    if (!config.version) {
      warnings.push('建议设置配置版本号');
    }

    return {
      isValid: errors.length === 0,
      errors,
      warnings,
      suggestions,
    };
  }

  /**
   * 验证功能配置
   */
  private static validateFeatures(
    features: any,
    errors: string[],
    warnings: string[],
    suggestions: string[]
  ): void {
    const requiredFeatures = [
      'showHeader', 'showSearchBox', 'showStatusIndicator',
      'enableStreaming', 'enableCopy', 'enableStop',
      'enableHeightAdjustment', 'enableStatusUpdates'
    ];

    for (const feature of requiredFeatures) {
      if (typeof features[feature] !== 'boolean') {
        errors.push(`${feature}必须是布尔值`);
      }
    }

    // 检查功能逻辑一致性
    if (features.showHeader === false && features.showSearchBox === true) {
      warnings.push('隐藏页头时建议也隐藏搜索框');
    }

    if (features.enableStreaming === false && features.enableStop === true) {
      warnings.push('禁用流式输出时建议也禁用停止按钮');
    }
  }

  /**
   * 验证样式配置
   */
  private static validateStyling(
    styling: any,
    errors: string[],
    warnings: string[],
    suggestions: string[]
  ): void {
    // 验证页头高度
    if (typeof styling.headerHeight !== 'number' || styling.headerHeight < 0) {
      errors.push('页头高度必须是非负数');
    } else if (styling.headerHeight > 200) {
      warnings.push('页头高度过大，可能影响用户体验');
    }

    // 验证字体大小
    if (typeof styling.fontSize !== 'number') {
      errors.push('字体大小必须是数字');
    } else if (styling.fontSize < 8 || styling.fontSize > 72) {
      warnings.push('字体大小建议在8-72px之间');
    }

    // 验证颜色格式
    if (styling.backgroundColor && !this.isValidColor(styling.backgroundColor)) {
      errors.push('背景颜色格式无效');
    }

    // 验证字体族
    if (!styling.fontFamily || styling.fontFamily.trim() === '') {
      suggestions.push('建议设置字体族');
    }
  }

  /**
   * 验证通信配置
   */
  private static validateCommunication(
    communication: any,
    errors: string[],
    warnings: string[],
    suggestions: string[]
  ): void {
    // 验证重试次数
    if (typeof communication.retryAttempts !== 'number') {
      errors.push('重试次数必须是数字');
    } else if (communication.retryAttempts < 0 || communication.retryAttempts > 10) {
      warnings.push('重试次数建议在0-10之间');
    }

    // 验证超时时间
    if (typeof communication.timeout !== 'number') {
      errors.push('超时时间必须是数字');
    } else if (communication.timeout < 1000 || communication.timeout > 30000) {
      warnings.push('超时时间建议在1-30秒之间');
    }

    // 验证重试延迟
    if (typeof communication.retryDelay !== 'number') {
      errors.push('重试延迟必须是数字');
    } else if (communication.retryDelay < 100 || communication.retryDelay > 10000) {
      warnings.push('重试延迟建议在100-10000ms之间');
    }

    // 验证消息类型
    if (!Array.isArray(communication.messageTypes)) {
      errors.push('消息类型必须是数组');
    } else if (communication.messageTypes.length === 0) {
      warnings.push('建议配置至少一种消息类型');
    }
  }

  /**
   * 验证颜色格式
   */
  private static isValidColor(color: string): boolean {
    // 支持的颜色格式：hex, rgb, rgba, hsl, hsla, 颜色名称
    const colorRegex = /^(#[0-9A-Fa-f]{3,8}|rgb\(|rgba\(|hsl\(|hsla\(|[a-zA-Z]+)$/;
    return colorRegex.test(color);
  }
}

/**
 * 错误处理工具类
 */
export class ErrorHandler {
  private static errorCount = 0;
  private static maxErrorCount = 100;

  /**
   * 处理编辑器错误
   */
  static handleError(error: Error, context: string = 'unknown'): void {
    this.errorCount++;
    
    console.error(`[编辑器错误] ${context}:`, error);
    
    // 如果错误过多，可能需要重置
    if (this.errorCount > this.maxErrorCount) {
      console.warn('⚠️ 错误数量过多，建议检查系统状态');
    }
    
    // 记录错误到本地存储（用于调试）
    this.logError(error, context);
  }

  /**
   * 处理配置错误
   */
  static handleConfigError(error: Error, config: Partial<EditorConfig>): void {
    console.error('[配置错误]:', error);
    console.error('问题配置:', config);
    
    // 提供修复建议
    const suggestions = this.getConfigFixSuggestions(error, config);
    if (suggestions.length > 0) {
      console.info('修复建议:', suggestions);
    }
  }

  /**
   * 处理通信错误
   */
  static handleCommunicationError(error: Error, message?: EditorMessage): void {
    console.error('[通信错误]:', error);
    if (message) {
      console.error('失败的消息:', message);
    }
    
    // 尝试恢复连接
    this.attemptRecovery();
  }

  /**
   * 记录错误
   */
  private static logError(error: Error, context: string): void {
    try {
      const errorLog = {
        timestamp: Date.now(),
        context,
        message: error.message,
        stack: error.stack,
        userAgent: navigator.userAgent,
      };
      
      const existingLogs = localStorage.getItem('editor-errors') || '[]';
      const logs = JSON.parse(existingLogs);
      logs.push(errorLog);
      
      // 只保留最近100条错误记录
      if (logs.length > 100) {
        logs.splice(0, logs.length - 100);
      }
      
      localStorage.setItem('editor-errors', JSON.stringify(logs));
    } catch (e) {
      console.warn('无法记录错误到本地存储:', e);
    }
  }

  /**
   * 获取配置修复建议
   */
  private static getConfigFixSuggestions(error: Error, config: Partial<EditorConfig>): string[] {
    const suggestions: string[] = [];
    
    if (error.message.includes('页面类型')) {
      suggestions.push('检查pageType字段是否为有效值');
    }
    
    if (error.message.includes('功能配置')) {
      suggestions.push('检查features对象是否包含所有必需字段');
    }
    
    if (error.message.includes('样式配置')) {
      suggestions.push('检查styling对象是否包含所有必需字段');
    }
    
    if (error.message.includes('通信配置')) {
      suggestions.push('检查communication对象是否包含所有必需字段');
    }
    
    return suggestions;
  }

  /**
   * 尝试恢复连接
   */
  private static attemptRecovery(): void {
    console.info('尝试恢复编辑器连接...');
    
    // 这里可以添加具体的恢复逻辑
    // 例如重新初始化服务、清理缓存等
  }

  /**
   * 获取错误统计
   */
  static getErrorStats(): { count: number; maxCount: number; rate: number } {
    return {
      count: this.errorCount,
      maxCount: this.maxErrorCount,
      rate: this.errorCount / this.maxErrorCount,
    };
  }

  /**
   * 重置错误计数
   */
  static resetErrorCount(): void {
    this.errorCount = 0;
    console.info('错误计数已重置');
  }
}

/**
 * 性能监控工具类
 */
export class PerformanceMonitor {
  private static metrics: EditorPerformanceStats = {
    initializationTime: 0,
    contentUpdateTime: 0,
    messageProcessingTime: 0,
    memoryUsage: 0,
    errorRate: 0,
    messageThroughput: 0,
  };

  /**
   * 记录性能指标
   */
  static recordMetric(metric: keyof EditorPerformanceStats, value: number): void {
    this.metrics[metric] = value;
    console.debug(`[性能指标] ${metric}: ${value}`);
  }

  /**
   * 测量函数执行时间
   */
  static measureExecutionTime<T>(
    fn: () => T | Promise<T>,
    metricName: keyof EditorPerformanceStats
  ): T | Promise<T> {
    const startTime = performance.now();
    
    const result = fn();
    
    if (result instanceof Promise) {
      return result.then((value) => {
        const endTime = performance.now();
        this.recordMetric(metricName, endTime - startTime);
        return value;
      });
    } else {
      const endTime = performance.now();
      this.recordMetric(metricName, endTime - startTime);
      return result;
    }
  }

  /**
   * 获取内存使用情况
   */
  static getMemoryUsage(): number {
    if ('memory' in performance) {
      const memory = (performance as any).memory;
      return memory.usedJSHeapSize / memory.jsHeapSizeLimit;
    }
    return 0;
  }

  /**
   * 更新内存使用指标
   */
  static updateMemoryUsage(): void {
    this.recordMetric('memoryUsage', this.getMemoryUsage());
  }

  /**
   * 获取性能统计
   */
  static getPerformanceStats(): EditorPerformanceStats {
    return { ...this.metrics };
  }

  /**
   * 重置性能统计
   */
  static resetPerformanceStats(): void {
    this.metrics = {
      initializationTime: 0,
      contentUpdateTime: 0,
      messageProcessingTime: 0,
      memoryUsage: 0,
      errorRate: 0,
      messageThroughput: 0,
    };
    console.info('性能统计已重置');
  }
}

/**
 * 调试工具类
 */
export class DebugUtils {
  private static debugMode = false;

  /**
   * 启用调试模式
   */
  static enableDebugMode(): void {
    this.debugMode = true;
    console.info('🔧 编辑器调试模式已启用');
  }

  /**
   * 禁用调试模式
   */
  static disableDebugMode(): void {
    this.debugMode = false;
    console.info('🔧 编辑器调试模式已禁用');
  }

  /**
   * 调试日志
   */
  static debug(message: string, data?: any): void {
    if (this.debugMode) {
      console.log(`[编辑器调试] ${message}`, data);
    }
  }

  /**
   * 验证消息格式
   */
  static validateMessage(message: any): boolean {
    if (!message || typeof message !== 'object') {
      this.debug('消息验证失败: 不是对象', message);
      return false;
    }

    if (!message.type || typeof message.type !== 'string') {
      this.debug('消息验证失败: 缺少type字段', message);
      return false;
    }

    if (typeof message.timestamp !== 'number') {
      this.debug('消息验证失败: timestamp不是数字', message);
      return false;
    }

    return true;
  }

  /**
   * 打印编辑器状态
   */
  static printEditorState(state: EditorState): void {
    if (this.debugMode) {
      console.group('📊 编辑器状态');
      console.log('初始化状态:', state.isInitialized);
      console.log('流式状态:', state.isStreaming);
      console.log('页面类型:', state.pageType);
      console.log('内容长度:', state.currentContent.length);
      console.log('最后更新时间:', new Date(state.lastUpdateTime));
      console.log('错误计数:', state.errorCount);
      console.log('消息计数:', state.messageCount);
      console.groupEnd();
    }
  }

  /**
   * 打印配置信息
   */
  static printConfig(config: EditorConfig): void {
    if (this.debugMode) {
      console.group('⚙️ 编辑器配置');
      console.log('页面类型:', config.pageType);
      console.log('版本:', config.version);
      console.log('功能配置:', config.features);
      console.log('样式配置:', config.styling);
      console.log('通信配置:', config.communication);
      console.groupEnd();
    }
  }
}

/**
 * 通用工具函数
 */
export class EditorUtils {
  /**
   * 生成唯一ID
   */
  static generateId(prefix: string = 'editor'): string {
    return `${prefix}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 防抖函数
   */
  static debounce<T extends (...args: any[]) => any>(
    func: T,
    wait: number
  ): (...args: Parameters<T>) => void {
    let timeout: NodeJS.Timeout;
    
    return (...args: Parameters<T>) => {
      clearTimeout(timeout);
      timeout = setTimeout(() => func.apply(this, args), wait);
    };
  }

  /**
   * 节流函数
   */
  static throttle<T extends (...args: any[]) => any>(
    func: T,
    limit: number
  ): (...args: Parameters<T>) => void {
    let inThrottle: boolean;
    
    return (...args: Parameters<T>) => {
      if (!inThrottle) {
        func.apply(this, args);
        inThrottle = true;
        setTimeout(() => inThrottle = false, limit);
      }
    };
  }

  /**
   * 深度克隆对象
   */
  static deepClone<T>(obj: T): T {
    if (obj === null || typeof obj !== 'object') {
      return obj;
    }

    if (obj instanceof Date) {
      return new Date(obj.getTime()) as unknown as T;
    }

    if (obj instanceof Array) {
      return obj.map(item => this.deepClone(item)) as unknown as T;
    }

    if (typeof obj === 'object') {
      const cloned = {} as T;
      for (const key in obj) {
        if (obj.hasOwnProperty(key)) {
          cloned[key] = this.deepClone(obj[key]);
        }
      }
      return cloned;
    }

    return obj;
  }

  /**
   * 格式化文件大小
   */
  static formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  /**
   * 格式化时间
   */
  static formatTime(timestamp: number): string {
    return new Date(timestamp).toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  }
}

export default {
  ConfigValidator,
  ErrorHandler,
  PerformanceMonitor,
  DebugUtils,
  EditorUtils,
};
