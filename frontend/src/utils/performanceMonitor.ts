/**
 * 性能监控和调试工具 - 实时性能追踪和优化建议
 * ================================================
 * 
 * 功能特性：
 * - 实时性能监控和指标收集
 * - 内存使用情况追踪
 * - 渲染性能分析
 * - 网络请求性能监控
 * - 调试信息输出和优化建议
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

// 性能指标接口
export interface PerformanceMetrics {
  renderTime: number;
  memoryUsage: number;
  networkLatency: number;
  cacheHitRate: number;
  eventProcessingTime: number;
  layoutCalculationTime: number;
  dataProcessingTime: number;
}

// 性能监控配置
export interface PerformanceConfig {
  enableMonitoring: boolean;
  enableMemoryTracking: boolean;
  enableNetworkTracking: boolean;
  enableRenderTracking: boolean;
  enableEventTracking: boolean;
  logLevel: 'debug' | 'info' | 'warn' | 'error';
  metricsInterval: number;
  maxMetricsHistory: number;
}

// 性能事件接口
export interface PerformanceEvent {
  type: 'render' | 'memory' | 'network' | 'event' | 'layout' | 'data';
  name: string;
  startTime: number;
  endTime: number;
  duration: number;
  metadata?: Record<string, any>;
}

// 性能报告接口
export interface PerformanceReport {
  timestamp: number;
  metrics: PerformanceMetrics;
  events: PerformanceEvent[];
  recommendations: string[];
  summary: {
    averageRenderTime: number;
    peakMemoryUsage: number;
    totalNetworkRequests: number;
    cacheEfficiency: number;
  };
}

class PerformanceMonitor {
  private config: PerformanceConfig;
  private metrics: PerformanceMetrics;
  private events: PerformanceEvent[];
  private startTimes: Map<string, number>;
  private isMonitoring: boolean;
  private metricsIntervalId: NodeJS.Timeout | null;

  constructor(config: Partial<PerformanceConfig> = {}) {
    this.config = {
      enableMonitoring: true,
      enableMemoryTracking: true,
      enableNetworkTracking: true,
      enableRenderTracking: true,
      enableEventTracking: true,
      logLevel: 'info',
      metricsInterval: 5000,
      maxMetricsHistory: 100,
      ...config
    };

    this.metrics = {
      renderTime: 0,
      memoryUsage: 0,
      networkLatency: 0,
      cacheHitRate: 0,
      eventProcessingTime: 0,
      layoutCalculationTime: 0,
      dataProcessingTime: 0
    };

    this.events = [];
    this.startTimes = new Map();
    this.isMonitoring = false;
    this.metricsIntervalId = null;
  }

  /**
   * 开始性能监控
   */
  start(): void {
    if (!this.config.enableMonitoring || this.isMonitoring) {
      return;
    }

    this.isMonitoring = true;
    this.log('Performance monitoring started', 'info');

    // 开始定期收集指标
    this.metricsIntervalId = setInterval(() => {
      this.collectMetrics();
    }, this.config.metricsInterval);

    // 监听页面可见性变化
    document.addEventListener('visibilitychange', this.handleVisibilityChange.bind(this));
  }

  /**
   * 停止性能监控
   */
  stop(): void {
    if (!this.isMonitoring) {
      return;
    }

    this.isMonitoring = false;
    this.log('Performance monitoring stopped', 'info');

    if (this.metricsIntervalId) {
      clearInterval(this.metricsIntervalId);
      this.metricsIntervalId = null;
    }

    document.removeEventListener('visibilitychange', this.handleVisibilityChange.bind(this));
  }

  /**
   * 开始计时
   */
  startTiming(name: string): void {
    if (!this.config.enableMonitoring) {
      return;
    }

    this.startTimes.set(name, performance.now());
  }

  /**
   * 结束计时
   */
  endTiming(name: string, type: PerformanceEvent['type'] = 'render', metadata?: Record<string, any>): number {
    if (!this.config.enableMonitoring) {
      return 0;
    }

    const startTime = this.startTimes.get(name);
    if (!startTime) {
      this.log(`No start time found for ${name}`, 'warn');
      return 0;
    }

    const endTime = performance.now();
    const duration = endTime - startTime;

    // 记录事件
    this.recordEvent({
      type,
      name,
      startTime,
      endTime,
      duration,
      metadata
    });

    // 更新相关指标
    this.updateMetrics(type, duration);

    this.startTimes.delete(name);
    return duration;
  }

  /**
   * 记录性能事件
   */
  recordEvent(event: PerformanceEvent): void {
    this.events.push(event);

    // 限制事件历史长度
    if (this.events.length > this.config.maxMetricsHistory) {
      this.events = this.events.slice(-this.config.maxMetricsHistory);
    }

    this.log(`Performance event: ${event.name} took ${event.duration.toFixed(2)}ms`, 'debug');
  }

  /**
   * 更新性能指标
   */
  private updateMetrics(type: PerformanceEvent['type'], duration: number): void {
    switch (type) {
      case 'render':
        this.metrics.renderTime = duration;
        break;
      case 'event':
        this.metrics.eventProcessingTime = duration;
        break;
      case 'layout':
        this.metrics.layoutCalculationTime = duration;
        break;
      case 'data':
        this.metrics.dataProcessingTime = duration;
        break;
    }
  }

  /**
   * 收集性能指标
   */
  private collectMetrics(): void {
    if (!this.config.enableMonitoring) {
      return;
    }

    // 内存使用情况
    if (this.config.enableMemoryTracking && 'memory' in performance) {
      const memory = (performance as any).memory;
      if (memory) {
        this.metrics.memoryUsage = memory.usedJSHeapSize / 1024 / 1024; // MB
      }
    }

    // 网络性能（如果有相关API）
    if (this.config.enableNetworkTracking) {
      this.collectNetworkMetrics();
    }
  }

  /**
   * 收集网络性能指标
   */
  private collectNetworkMetrics(): void {
    // 这里可以集成网络性能监控
    // 例如使用 Performance Observer API
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          entries.forEach((entry) => {
            if (entry.entryType === 'navigation' || entry.entryType === 'resource') {
              this.metrics.networkLatency = entry.duration;
            }
          });
        });

        observer.observe({ entryTypes: ['navigation', 'resource'] });
      } catch (error) {
        this.log('Failed to observe performance entries', 'warn');
      }
    }
  }

  /**
   * 处理页面可见性变化
   */
  private handleVisibilityChange(): void {
    if (document.hidden) {
      this.log('Page hidden, pausing performance monitoring', 'debug');
    } else {
      this.log('Page visible, resuming performance monitoring', 'debug');
    }
  }

  /**
   * 生成性能报告
   */
  generateReport(): PerformanceReport {
    const now = Date.now();
    const recentEvents = this.events.filter(event => now - event.startTime < 60000); // 最近1分钟

    const summary = {
      averageRenderTime: this.calculateAverage(recentEvents.filter(e => e.type === 'render'), 'duration'),
      peakMemoryUsage: this.metrics.memoryUsage,
      totalNetworkRequests: recentEvents.filter(e => e.type === 'network').length,
      cacheEfficiency: this.metrics.cacheHitRate
    };

    const recommendations = this.generateRecommendations(summary);

    return {
      timestamp: now,
      metrics: { ...this.metrics },
      events: [...this.events],
      recommendations,
      summary
    };
  }

  /**
   * 生成优化建议
   */
  private generateRecommendations(summary: PerformanceReport['summary']): string[] {
    const recommendations: string[] = [];

    if (summary.averageRenderTime > 16.67) { // 60fps threshold
      recommendations.push('渲染时间过长，建议优化Canvas绘制逻辑');
    }

    if (summary.peakMemoryUsage > 100) { // 100MB threshold
      recommendations.push('内存使用过高，建议检查内存泄漏');
    }

    if (summary.cacheEfficiency < 0.8) { // 80% cache hit rate
      recommendations.push('缓存命中率较低，建议优化缓存策略');
    }

    if (summary.totalNetworkRequests > 10) {
      recommendations.push('网络请求过多，建议合并请求或使用缓存');
    }

    return recommendations;
  }

  /**
   * 计算平均值
   */
  private calculateAverage(events: PerformanceEvent[], property: keyof PerformanceEvent): number {
    if (events.length === 0) return 0;
    const sum = events.reduce((acc, event) => acc + (event[property] as number), 0);
    return sum / events.length;
  }

  /**
   * 日志输出
   */
  private log(message: string, level: PerformanceConfig['logLevel']): void {
    if (this.shouldLog(level)) {
      console[level](`[PerformanceMonitor] ${message}`);
    }
  }

  /**
   * 判断是否应该输出日志
   */
  private shouldLog(level: PerformanceConfig['logLevel']): boolean {
    const levels = ['debug', 'info', 'warn', 'error'];
    const currentLevelIndex = levels.indexOf(this.config.logLevel);
    const messageLevelIndex = levels.indexOf(level);
    return messageLevelIndex >= currentLevelIndex;
  }

  /**
   * 获取当前指标
   */
  getMetrics(): PerformanceMetrics {
    return { ...this.metrics };
  }

  /**
   * 获取事件历史
   */
  getEvents(): PerformanceEvent[] {
    return [...this.events];
  }

  /**
   * 清理历史数据
   */
  clearHistory(): void {
    this.events = [];
    this.startTimes.clear();
    this.log('Performance history cleared', 'info');
  }
}

// 全局性能监控实例
export const performanceMonitor = new PerformanceMonitor({
  enableMonitoring: true,
  enableMemoryTracking: true,
  enableNetworkTracking: true,
  enableRenderTracking: true,
  enableEventTracking: true,
  logLevel: 'info',
  metricsInterval: 5000,
  maxMetricsHistory: 100
});

// 便捷函数
export const startPerformanceMonitoring = () => performanceMonitor.start();
export const stopPerformanceMonitoring = () => performanceMonitor.stop();
export const startTiming = (name: string) => performanceMonitor.startTiming(name);
export const endTiming = (name: string, type?: PerformanceEvent['type'], metadata?: Record<string, any>) => 
  performanceMonitor.endTiming(name, type, metadata);
export const recordPerformanceEvent = (event: PerformanceEvent) => performanceMonitor.recordEvent(event);
export const getPerformanceReport = () => performanceMonitor.generateReport();
export const getPerformanceMetrics = () => performanceMonitor.getMetrics();
export const clearPerformanceHistory = () => performanceMonitor.clearHistory();

export default performanceMonitor;
