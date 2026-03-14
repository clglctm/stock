/**
 * 性能优化工具
 * 提供技术分析相关的性能监控和优化功能
 */

// 性能指标接口
interface PerformanceMetrics {
  renderTime: number;
  dataProcessingTime: number;
  memoryUsage: number;
  cacheHitRate: number;
  errorRate: number;
  timestamp: number;
}

// 性能配置接口
interface PerformanceConfig {
  maxRenderTime: number; // 最大渲染时间(ms)
  maxDataProcessingTime: number; // 最大数据处理时间(ms)
  maxMemoryUsage: number; // 最大内存使用(MB)
  minCacheHitRate: number; // 最小缓存命中率
  maxErrorRate: number; // 最大错误率
  enableMonitoring: boolean; // 是否启用监控
  enableOptimization: boolean; // 是否启用自动优化
}

class PerformanceOptimizer {
  private metrics: PerformanceMetrics[] = [];
  private config: PerformanceConfig;
  private observers: Map<string, PerformanceObserver> = new Map();
  private isMonitoring = false;

  constructor(config: Partial<PerformanceConfig> = {}) {
    this.config = {
      maxRenderTime: 100, // 100ms
      maxDataProcessingTime: 500, // 500ms
      maxMemoryUsage: 100, // 100MB
      minCacheHitRate: 0.8, // 80%
      maxErrorRate: 0.05, // 5%
      enableMonitoring: true,
      enableOptimization: true,
      ...config
    };
  }

  /**
   * 开始性能监控
   */
  startMonitoring(): void {
    if (this.isMonitoring || !this.config.enableMonitoring) {
      return;
    }

    this.isMonitoring = true;
    this.setupPerformanceObservers();
    this.startMemoryMonitoring();
    console.log('性能监控已启动');
  }

  /**
   * 停止性能监控
   */
  stopMonitoring(): void {
    if (!this.isMonitoring) {
      return;
    }

    this.isMonitoring = false;
    this.observers.forEach(observer => observer.disconnect());
    this.observers.clear();
    console.log('性能监控已停止');
  }

  /**
   * 设置性能观察器
   */
  private setupPerformanceObservers(): void {
    // 监控长任务
    if ('PerformanceObserver' in window) {
      try {
        const longTaskObserver = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          entries.forEach(entry => {
            if (entry.duration > this.config.maxRenderTime) {
              console.warn(`检测到长任务: ${entry.duration}ms`);
              this.recordMetric('renderTime', entry.duration);
            }
          });
        });
        
        longTaskObserver.observe({ entryTypes: ['longtask'] });
        this.observers.set('longtask', longTaskObserver);
      } catch (error) {
        console.warn('长任务监控不可用:', error);
      }

      // 监控内存使用
      try {
        const memoryObserver = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          entries.forEach(entry => {
            if ('memory' in entry) {
              const memoryInfo = (entry as any).memory;
              const usedMemoryMB = memoryInfo.usedJSHeapSize / 1024 / 1024;
              
              if (usedMemoryMB > this.config.maxMemoryUsage) {
                console.warn(`内存使用过高: ${usedMemoryMB.toFixed(2)}MB`);
                this.recordMetric('memoryUsage', usedMemoryMB);
              }
            }
          });
        });
        
        memoryObserver.observe({ entryTypes: ['memory'] });
        this.observers.set('memory', memoryObserver);
      } catch (error) {
        console.warn('内存监控不可用:', error);
      }
    }
  }

  /**
   * 开始内存监控
   */
  private startMemoryMonitoring(): void {
    if (!('memory' in performance)) {
      return;
    }

    const checkMemory = () => {
      if (!this.isMonitoring) {
        return;
      }

      const memoryInfo = (performance as any).memory;
      const usedMemoryMB = memoryInfo.usedJSHeapSize / 1024 / 1024;
      
      if (usedMemoryMB > this.config.maxMemoryUsage) {
        console.warn(`内存使用过高: ${usedMemoryMB.toFixed(2)}MB`);
        this.recordMetric('memoryUsage', usedMemoryMB);
        
        if (this.config.enableOptimization) {
          this.triggerMemoryOptimization();
        }
      }

      setTimeout(checkMemory, 5000); // 每5秒检查一次
    };

    checkMemory();
  }

  /**
   * 记录性能指标
   */
  recordMetric(type: keyof PerformanceMetrics, value: number): void {
    const metric: PerformanceMetrics = {
      renderTime: 0,
      dataProcessingTime: 0,
      memoryUsage: 0,
      cacheHitRate: 0,
      errorRate: 0,
      timestamp: Date.now(),
      [type]: value
    };

    this.metrics.push(metric);
    
    // 只保留最近100条记录
    if (this.metrics.length > 100) {
      this.metrics = this.metrics.slice(-100);
    }

    // 检查是否需要优化
    if (this.config.enableOptimization) {
      this.checkOptimizationNeeded();
    }
  }

  /**
   * 测量函数执行时间
   */
  measureExecutionTime<T>(fn: () => T, label: string): T {
    const start = performance.now();
    const result = fn();
    const end = performance.now();
    const duration = end - start;

    console.log(`${label} 执行时间: ${duration.toFixed(2)}ms`);
    this.recordMetric('dataProcessingTime', duration);

    return result;
  }

  /**
   * 异步测量函数执行时间
   */
  async measureAsyncExecutionTime<T>(fn: () => Promise<T>, label: string): Promise<T> {
    const start = performance.now();
    const result = await fn();
    const end = performance.now();
    const duration = end - start;

    console.log(`${label} 执行时间: ${duration.toFixed(2)}ms`);
    this.recordMetric('dataProcessingTime', duration);

    return result;
  }

  /**
   * 检查是否需要优化
   */
  private checkOptimizationNeeded(): void {
    const recentMetrics = this.metrics.slice(-10); // 最近10条记录
    
    // 检查渲染时间
    const avgRenderTime = recentMetrics.reduce((sum, m) => sum + m.renderTime, 0) / recentMetrics.length;
    if (avgRenderTime > this.config.maxRenderTime) {
      this.triggerRenderOptimization();
    }

    // 检查数据处理时间
    const avgDataProcessingTime = recentMetrics.reduce((sum, m) => sum + m.dataProcessingTime, 0) / recentMetrics.length;
    if (avgDataProcessingTime > this.config.maxDataProcessingTime) {
      this.triggerDataProcessingOptimization();
    }

    // 检查内存使用
    const avgMemoryUsage = recentMetrics.reduce((sum, m) => sum + m.memoryUsage, 0) / recentMetrics.length;
    if (avgMemoryUsage > this.config.maxMemoryUsage) {
      this.triggerMemoryOptimization();
    }
  }

  /**
   * 触发渲染优化
   */
  private triggerRenderOptimization(): void {
    console.log('触发渲染优化');
    
    // 建议减少DOM操作
    this.dispatchOptimizationEvent('render', {
      suggestions: [
        '减少DOM操作频率',
        '使用虚拟滚动',
        '优化图表渲染',
        '减少不必要的重渲染'
      ]
    });
  }

  /**
   * 触发数据处理优化
   */
  private triggerDataProcessingOptimization(): void {
    console.log('触发数据处理优化');
    
    // 建议优化数据处理
    this.dispatchOptimizationEvent('dataProcessing', {
      suggestions: [
        '使用Web Workers处理大量数据',
        '实现数据分页加载',
        '优化算法复杂度',
        '使用缓存减少重复计算'
      ]
    });
  }

  /**
   * 触发内存优化
   */
  private triggerMemoryOptimization(): void {
    console.log('触发内存优化');
    
    // 清理内存
    this.cleanupMemory();
    
    // 建议内存优化
    this.dispatchOptimizationEvent('memory', {
      suggestions: [
        '清理未使用的数据缓存',
        '减少内存泄漏',
        '优化数据结构',
        '使用对象池模式'
      ]
    });
  }

  /**
   * 清理内存
   */
  private cleanupMemory(): void {
    // 清理性能指标历史
    if (this.metrics.length > 50) {
      this.metrics = this.metrics.slice(-25);
    }

    // 触发垃圾回收（如果可用）
    if ('gc' in window && typeof (window as any).gc === 'function') {
      (window as any).gc();
    }

    console.log('内存清理完成');
  }

  /**
   * 分发优化事件
   */
  private dispatchOptimizationEvent(type: string, data: any): void {
    const event = new CustomEvent('performanceOptimization', {
      detail: { type, data }
    });
    window.dispatchEvent(event);
  }

  /**
   * 获取性能报告
   */
  getPerformanceReport(): {
    summary: {
      totalMetrics: number;
      avgRenderTime: number;
      avgDataProcessingTime: number;
      avgMemoryUsage: number;
      issues: string[];
    };
    recommendations: string[];
  } {
    const totalMetrics = this.metrics.length;
    const avgRenderTime = this.metrics.reduce((sum, m) => sum + m.renderTime, 0) / totalMetrics;
    const avgDataProcessingTime = this.metrics.reduce((sum, m) => sum + m.dataProcessingTime, 0) / totalMetrics;
    const avgMemoryUsage = this.metrics.reduce((sum, m) => sum + m.memoryUsage, 0) / totalMetrics;

    const issues: string[] = [];
    if (avgRenderTime > this.config.maxRenderTime) {
      issues.push('渲染时间过长');
    }
    if (avgDataProcessingTime > this.config.maxDataProcessingTime) {
      issues.push('数据处理时间过长');
    }
    if (avgMemoryUsage > this.config.maxMemoryUsage) {
      issues.push('内存使用过高');
    }

    const recommendations: string[] = [];
    if (issues.includes('渲染时间过长')) {
      recommendations.push('考虑使用虚拟滚动或分页加载');
    }
    if (issues.includes('数据处理时间过长')) {
      recommendations.push('考虑使用Web Workers或优化算法');
    }
    if (issues.includes('内存使用过高')) {
      recommendations.push('检查内存泄漏并优化数据结构');
    }

    return {
      summary: {
        totalMetrics,
        avgRenderTime,
        avgDataProcessingTime,
        avgMemoryUsage,
        issues
      },
      recommendations
    };
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<PerformanceConfig>): void {
    this.config = { ...this.config, ...newConfig };
    console.log('性能配置已更新:', this.config);
  }

  /**
   * 重置指标
   */
  resetMetrics(): void {
    this.metrics = [];
    console.log('性能指标已重置');
  }
}

// 创建全局实例
export const performanceOptimizer = new PerformanceOptimizer();

// 导出类型
export type { PerformanceMetrics, PerformanceConfig };

export default performanceOptimizer;
