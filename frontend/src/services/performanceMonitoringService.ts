/**
 * 性能监控服务
 * ================
 * 
 * 功能特性：
 * - 实时性能指标收集
 * - 内存使用监控
 * - 渲染性能分析
 * - 网络请求监控
 * - 用户交互性能追踪
 * - 性能报告生成
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

interface PerformanceMetric {
  name: string;
  value: number;
  timestamp: number;
  type: 'counter' | 'gauge' | 'histogram' | 'timing';
  tags?: Record<string, string>;
}

interface PerformanceReport {
  timestamp: number;
  duration: number;
  metrics: {
    memory: {
      used: number;
      total: number;
      percentage: number;
    };
    rendering: {
      fps: number;
      frameTime: number;
      droppedFrames: number;
    };
    network: {
      requests: number;
      totalSize: number;
      averageLatency: number;
    };
    userInteraction: {
      clickLatency: number;
      scrollLatency: number;
      inputLatency: number;
    };
    editor: {
      contentSize: number;
      updateCount: number;
      averageUpdateTime: number;
    };
  };
  alerts: PerformanceAlert[];
}

interface PerformanceAlert {
  type: 'warning' | 'error' | 'critical';
  message: string;
  metric: string;
  value: number;
  threshold: number;
  timestamp: number;
}

interface MonitoringConfig {
  enabled: boolean;
  samplingRate: number;
  reportInterval: number;
  maxMetricsHistory: number;
  alertThresholds: {
    memoryUsage: number;
    frameTime: number;
    networkLatency: number;
    clickLatency: number;
  };
  enableRealUserMonitoring: boolean;
  enableResourceTiming: boolean;
}

class PerformanceMonitoringService {
  private config: MonitoringConfig;
  private metrics: Map<string, PerformanceMetric[]>;
  private observers: Map<string, PerformanceObserver>;
  private reportTimer: NodeJS.Timeout | null;
  private frameCount: number;
  private lastFrameTime: number;
  private droppedFrames: number;
  private networkRequests: number;
  private networkSize: number;
  private networkLatencies: number[];
  private clickLatencies: number[];
  private scrollLatencies: number[];
  private inputLatencies: number[];
  private isMonitoring: boolean;

  constructor() {
    this.config = {
      enabled: true,
      samplingRate: 1.0,
      reportInterval: 30000, // 30秒
      maxMetricsHistory: 1000,
      alertThresholds: {
        memoryUsage: 0.8, // 80%
        frameTime: 16.67, // 60fps
        networkLatency: 1000, // 1秒
        clickLatency: 100, // 100ms
      },
      enableRealUserMonitoring: true,
      enableResourceTiming: true,
    };

    this.metrics = new Map();
    this.observers = new Map();
    this.reportTimer = null;
    this.frameCount = 0;
    this.lastFrameTime = 0;
    this.droppedFrames = 0;
    this.networkRequests = 0;
    this.networkSize = 0;
    this.networkLatencies = [];
    this.clickLatencies = [];
    this.scrollLatencies = [];
    this.inputLatencies = [];
    this.isMonitoring = false;

    this.initialize();
  }

  /**
   * 初始化监控服务
   */
  private initialize(): void {
    if (!this.config.enabled) return;

    try {
      // 初始化性能观察器
      this.initPerformanceObservers();
      
      // 初始化用户交互监控
      if (this.config.enableRealUserMonitoring) {
        this.initUserInteractionMonitoring();
      }

      // 初始化网络监控
      if (this.config.enableResourceTiming) {
        this.initNetworkMonitoring();
      }

      // 启动定期报告
      this.startReporting();

      // 启动帧率监控
      this.startFrameMonitoring();

      this.isMonitoring = true;
      console.log('✅ 性能监控服务初始化成功');
      
    } catch (error) {
      console.error('❌ 性能监控服务初始化失败:', error);
    }
  }

  /**
   * 初始化性能观察器
   */
  private initPerformanceObservers(): void {
    // 内存观察器
    if ('memory' in performance) {
      setInterval(() => {
        this.recordMemoryMetrics();
      }, 5000);
    }

    // 长任务观察器
    if ('PerformanceObserver' in window) {
      try {
        const longTaskObserver = new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            if (entry.duration > 50) { // 长任务阈值50ms
              this.recordMetric('long-task', entry.duration, 'timing', {
                taskName: entry.name || 'unknown',
              });
            }
          }
        });
        longTaskObserver.observe({ entryTypes: ['longtask'] });
        this.observers.set('longtask', longTaskObserver);
      } catch (error) {
        console.warn('⚠️ 长任务观察器初始化失败:', error);
      }

      // 布局偏移观察器
      try {
        const layoutShiftObserver = new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            if (!(entry as any).hadRecentInput) {
              this.recordMetric('layout-shift', (entry as any).value, 'gauge');
            }
          }
        });
        layoutShiftObserver.observe({ entryTypes: ['layout-shift'] });
        this.observers.set('layout-shift', layoutShiftObserver);
      } catch (error) {
        console.warn('⚠️ 布局偏移观察器初始化失败:', error);
      }
    }
  }

  /**
   * 初始化用户交互监控
   */
  private initUserInteractionMonitoring(): void {
    // 点击延迟监控
    document.addEventListener('click', (event) => {
      const startTime = performance.now();
      
      requestAnimationFrame(() => {
        const latency = performance.now() - startTime;
        this.clickLatencies.push(latency);
        this.recordMetric('click-latency', latency, 'timing');
        
        // 检查是否超过阈值
        if (latency > this.config.alertThresholds.clickLatency) {
          this.createAlert('warning', '点击延迟过高', 'click-latency', latency, this.config.alertThresholds.clickLatency);
        }
      });
    });

    // 滚动性能监控
    let scrollTimeout: NodeJS.Timeout;
    document.addEventListener('scroll', () => {
      clearTimeout(scrollTimeout);
      scrollTimeout = setTimeout(() => {
        const startTime = performance.now();
        requestAnimationFrame(() => {
          const latency = performance.now() - startTime;
          this.scrollLatencies.push(latency);
          this.recordMetric('scroll-latency', latency, 'timing');
        });
      }, 100);
    });

    // 输入延迟监控
    document.addEventListener('input', (event) => {
      const startTime = performance.now();
      requestAnimationFrame(() => {
        const latency = performance.now() - startTime;
        this.inputLatencies.push(latency);
        this.recordMetric('input-latency', latency, 'timing');
      });
    });
  }

  /**
   * 初始化网络监控
   */
  private initNetworkMonitoring(): void {
    // 监控fetch请求
    const originalFetch = window.fetch;
    window.fetch = async (...args) => {
      const startTime = performance.now();
      const startSize = this.networkSize;
      
      try {
        const response = await originalFetch(...args);
        const endTime = performance.now();
        
        this.networkRequests++;
        const latency = endTime - startTime;
        this.networkLatencies.push(latency);
        
        // 估算响应大小
        const contentLength = response.headers.get('content-length');
        if (contentLength) {
          this.networkSize += parseInt(contentLength);
        }
        
        this.recordMetric('network-latency', latency, 'timing', {
          url: args[0].toString().substring(0, 100),
          method: 'fetch',
        });
        
        // 检查是否超过阈值
        if (latency > this.config.alertThresholds.networkLatency) {
          this.createAlert('warning', '网络延迟过高', 'network-latency', latency, this.config.alertThresholds.networkLatency);
        }
        
        return response;
      } catch (error) {
        const endTime = performance.now();
        const latency = endTime - startTime;
        
        this.recordMetric('network-error', latency, 'timing', {
          url: args[0].toString().substring(0, 100),
          method: 'fetch',
          error: 'true',
        });
        
        throw error;
      }
    };

    // 监控XMLHttpRequest
    const originalXHROpen = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function(method: string, url: string | URL, ...args: any[]) {
      (this as any)._startTime = performance.now();
      (this as any)._url = url;
      return originalXHROpen.call(this, method, url, args[0], args[1], args[2]);
    };

    const originalXHRSend = XMLHttpRequest.prototype.send;
    const service = this;
    XMLHttpRequest.prototype.send = function(data) {
      const xhr = this;
      
      xhr.addEventListener('loadend', () => {
        const endTime = performance.now();
        const latency = endTime - (xhr as any)._startTime;
        
        service.networkRequests++;
        service.networkLatencies.push(latency);
        
        service.recordMetric('xhr-latency', latency, 'timing', {
          url: (xhr as any)._url.toString().substring(0, 100),
          method: 'xhr',
          status: xhr.status.toString(),
        });
      });
      
      return originalXHRSend.call(this, data);
    };
  }

  /**
   * 启动定期报告
   */
  private startReporting(): void {
    if (this.reportTimer) {
      clearInterval(this.reportTimer);
    }

    this.reportTimer = setInterval(() => {
      this.generateReport();
    }, this.config.reportInterval);
  }

  /**
   * 启动帧率监控
   */
  private startFrameMonitoring(): void {
    const measureFrame = (timestamp: number) => {
      if (this.lastFrameTime) {
        const frameTime = timestamp - this.lastFrameTime;
        
        if (frameTime > this.config.alertThresholds.frameTime) {
          this.droppedFrames++;
          this.createAlert('warning', '帧率下降', 'frame-time', frameTime, this.config.alertThresholds.frameTime);
        }
        
        this.recordMetric('frame-time', frameTime, 'timing');
      }
      
      this.lastFrameTime = timestamp;
      this.frameCount++;
      
      requestAnimationFrame(measureFrame);
    };
    
    requestAnimationFrame(measureFrame);
  }

  /**
   * 记录内存指标
   */
  private recordMemoryMetrics(): void {
    if ('memory' in performance) {
      const memory = (performance as any).memory;
      
      this.recordMetric('memory-used', memory.usedJSHeapSize, 'gauge');
      this.recordMetric('memory-total', memory.totalJSHeapSize, 'gauge');
      this.recordMetric('memory-limit', memory.jsHeapSizeLimit, 'gauge');
      
      const usagePercentage = memory.usedJSHeapSize / memory.jsHeapSizeLimit;
      this.recordMetric('memory-usage-percentage', usagePercentage, 'gauge');
      
      // 检查内存使用率
      if (usagePercentage > this.config.alertThresholds.memoryUsage) {
        this.createAlert('critical', '内存使用率过高', 'memory-usage-percentage', usagePercentage, this.config.alertThresholds.memoryUsage);
      }
    }
  }

  /**
   * 记录性能指标
   */
  recordMetric(name: string, value: number, type: PerformanceMetric['type'] = 'gauge', tags?: Record<string, string>): void {
    if (!this.isMonitoring || Math.random() > this.config.samplingRate) {
      return;
    }

    const metric: PerformanceMetric = {
      name,
      value,
      timestamp: Date.now(),
      type,
      tags,
    };

    if (!this.metrics.has(name)) {
      this.metrics.set(name, []);
    }

    const metricsList = this.metrics.get(name)!;
    metricsList.push(metric);

    // 限制历史记录数量
    if (metricsList.length > this.config.maxMetricsHistory) {
      metricsList.shift();
    }

    console.debug(`📊 记录指标: ${name} = ${value}`, tags);
  }

  /**
   * 创建性能告警
   */
  private createAlert(type: PerformanceAlert['type'], message: string, metric: string, value: number, threshold: number): void {
    const alert: PerformanceAlert = {
      type,
      message,
      metric,
      value,
      threshold,
      timestamp: Date.now(),
    };

    console.warn(`⚠️ 性能告警 [${type.toUpperCase()}]: ${message}`, {
      metric,
      value,
      threshold,
    });

    // 这里可以发送告警到监控系统
    this.recordMetric('alert', 1, 'counter', {
      type,
      metric,
      severity: type,
    });
  }

  /**
   * 生成性能报告
   */
  private generateReport(): PerformanceReport {
    const now = Date.now();
    const duration = this.config.reportInterval;

    // 计算内存指标
    const memoryMetrics = this.getMemoryMetrics();
    
    // 计算渲染指标
    const renderingMetrics = this.getRenderingMetrics();
    
    // 计算网络指标
    const networkMetrics = this.getNetworkMetrics();
    
    // 计算用户交互指标
    const userInteractionMetrics = this.getUserInteractionMetrics();
    
    // 计算编辑器指标
    const editorMetrics = this.getEditorMetrics();

    const report: PerformanceReport = {
      timestamp: now,
      duration,
      metrics: {
        memory: memoryMetrics,
        rendering: renderingMetrics,
        network: networkMetrics,
        userInteraction: userInteractionMetrics,
        editor: editorMetrics,
      },
      alerts: [],
    };

    console.log('📈 性能报告生成:', report);
    
    // 这里可以发送报告到监控系统
    this.sendReportToMonitoringSystem(report);
    
    // 重置计数器
    this.resetCounters();

    return report;
  }

  /**
   * 获取内存指标
   */
  private getMemoryMetrics() {
    if ('memory' in performance) {
      const memory = (performance as any).memory;
      return {
        used: memory.usedJSHeapSize,
        total: memory.totalJSHeapSize,
        percentage: memory.usedJSHeapSize / memory.jsHeapSizeLimit,
      };
    }
    
    return {
      used: 0,
      total: 0,
      percentage: 0,
    };
  }

  /**
   * 获取渲染指标
   */
  private getRenderingMetrics() {
    const fps = this.frameCount / (this.config.reportInterval / 1000);
    const frameTime = this.getAverageMetric('frame-time') || 0;
    
    return {
      fps: Math.round(fps),
      frameTime,
      droppedFrames: this.droppedFrames,
    };
  }

  /**
   * 获取网络指标
   */
  private getNetworkMetrics() {
    const averageLatency = this.networkLatencies.length > 0 
      ? this.networkLatencies.reduce((a, b) => a + b, 0) / this.networkLatencies.length 
      : 0;

    return {
      requests: this.networkRequests,
      totalSize: this.networkSize,
      averageLatency,
    };
  }

  /**
   * 获取用户交互指标
   */
  private getUserInteractionMetrics() {
    const clickLatency = this.clickLatencies.length > 0
      ? this.clickLatencies.reduce((a, b) => a + b, 0) / this.clickLatencies.length
      : 0;
    
    const scrollLatency = this.scrollLatencies.length > 0
      ? this.scrollLatencies.reduce((a, b) => a + b, 0) / this.scrollLatencies.length
      : 0;
    
    const inputLatency = this.inputLatencies.length > 0
      ? this.inputLatencies.reduce((a, b) => a + b, 0) / this.inputLatencies.length
      : 0;

    return {
      clickLatency,
      scrollLatency,
      inputLatency,
    };
  }

  /**
   * 获取编辑器指标
   */
  private getEditorMetrics() {
    // 这里可以集成编辑器特定的指标
    return {
      contentSize: 0,
      updateCount: 0,
      averageUpdateTime: 0,
    };
  }

  /**
   * 获取平均指标值
   */
  private getAverageMetric(name: string): number | null {
    const metrics = this.metrics.get(name);
    if (!metrics || metrics.length === 0) {
      return null;
    }

    const sum = metrics.reduce((a, b) => a + b.value, 0);
    return sum / metrics.length;
  }

  /**
   * 发送报告到监控系统
   */
  private sendReportToMonitoringSystem(report: PerformanceReport): void {
    // 这里可以实现发送到监控系统的逻辑
    // 例如发送到后端API或第三方监控服务
    
    try {
      // 模拟发送到监控系统
      console.log('📤 发送性能报告到监控系统:', report.timestamp);
      
      // 实际实现中，这里会发送HTTP请求
      // fetch('/api/performance/report', {
      //   method: 'POST',
      //   headers: { 'Content-Type': 'application/json' },
      //   body: JSON.stringify(report)
      // });
      
    } catch (error) {
      console.error('❌ 发送性能报告失败:', error);
    }
  }

  /**
   * 重置计数器
   */
  private resetCounters(): void {
    this.frameCount = 0;
    this.droppedFrames = 0;
    this.networkRequests = 0;
    this.networkSize = 0;
    this.networkLatencies = [];
    this.clickLatencies = [];
    this.scrollLatencies = [];
    this.inputLatencies = [];
  }

  /**
   * 获取所有指标
   */
  getMetrics(): Map<string, PerformanceMetric[]> {
    return new Map(this.metrics);
  }

  /**
   * 获取特定指标
   */
  getMetric(name: string): PerformanceMetric[] {
    return this.metrics.get(name) || [];
  }

  /**
   * 获取配置
   */
  getConfig(): MonitoringConfig {
    return { ...this.config };
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<MonitoringConfig>): void {
    this.config = { ...this.config, ...newConfig };
    
    if (newConfig.enabled !== undefined) {
      if (newConfig.enabled && !this.isMonitoring) {
        this.initialize();
      } else if (!newConfig.enabled && this.isMonitoring) {
        this.stop();
      }
    }
    
    console.log('✅ 性能监控配置已更新:', this.config);
  }

  /**
   * 停止监控
   */
  stop(): void {
    this.isMonitoring = false;
    
    if (this.reportTimer) {
      clearInterval(this.reportTimer);
      this.reportTimer = null;
    }
    
    // 断开所有观察器
    for (const observer of this.observers.values()) {
      observer.disconnect();
    }
    this.observers.clear();
    
    console.log('⏹️ 性能监控已停止');
  }

  /**
   * 销毁服务
   */
  destroy(): void {
    this.stop();
    this.metrics.clear();
    console.log('✅ 性能监控服务已销毁');
  }
}

// 创建单例实例
const performanceMonitoringService = new PerformanceMonitoringService();

export default performanceMonitoringService;
export { PerformanceMonitoringService, type PerformanceMetric, type PerformanceReport, type PerformanceAlert, type MonitoringConfig };
