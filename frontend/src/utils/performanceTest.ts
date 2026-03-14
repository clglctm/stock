/**
 * 性能测试工具
 * ============
 * 
 * 功能特性：
 * - 渲染性能测试
 * - 内存使用监控
 * - 交互响应时间测试
 * - 大数据集处理测试
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { unifiedDataService } from '../services/unifiedDataService';
import timeAxisService from '../services/timeAxisService';

// 性能测试结果接口
export interface PerformanceTestResult {
  testName: string;
  duration: number;
  memoryUsage?: number;
  success: boolean;
  error?: string;
  metadata?: Record<string, any>;
}

// 性能测试配置
export interface PerformanceTestConfig {
  iterations: number;
  dataSize: number;
  timeout: number;
  enableMemoryMonitoring: boolean;
}

// 默认配置
const DEFAULT_CONFIG: PerformanceTestConfig = {
  iterations: 10,
  dataSize: 1000,
  timeout: 30000,
  enableMemoryMonitoring: true,
};

/**
 * 性能测试基类
 */
class PerformanceTest {
  protected config: PerformanceTestConfig;

  constructor(config: Partial<PerformanceTestConfig> = {}) {
    this.config = { ...DEFAULT_CONFIG, ...config };
  }

  /**
   * 获取内存使用情况
   */
  protected getMemoryUsage(): number {
    if (typeof performance !== 'undefined' && 'memory' in performance) {
      return (performance as any).memory.usedJSHeapSize;
    }
    return 0;
  }

  /**
   * 测量执行时间
   */
  protected async measureExecution<T>(
    testFunction: () => Promise<T> | T,
    testName: string
  ): Promise<PerformanceTestResult> {
    const startTime = performance.now();
    const startMemory = this.getMemoryUsage();
    
    try {
      await testFunction();
      const endTime = performance.now();
      const endMemory = this.getMemoryUsage();
      
      return {
        testName,
        duration: endTime - startTime,
        memoryUsage: this.config.enableMemoryMonitoring ? endMemory - startMemory : undefined,
        success: true,
      };
    } catch (error) {
      const endTime = performance.now();
      
      return {
        testName,
        duration: endTime - startTime,
        success: false,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  /**
   * 运行多次测试并计算平均值
   */
  protected async runMultipleTests<T>(
    testFunction: () => Promise<T> | T,
    testName: string
  ): Promise<PerformanceTestResult> {
    const results: number[] = [];
    const memoryResults: number[] = [];
    let lastError: string | undefined;

    for (let i = 0; i < this.config.iterations; i++) {
      const result = await this.measureExecution(testFunction, `${testName} (${i + 1})`);
      
      if (result.success) {
        results.push(result.duration);
        if (result.memoryUsage !== undefined) {
          memoryResults.push(result.memoryUsage);
        }
      } else {
        lastError = result.error;
      }
    }

    if (results.length === 0) {
      return {
        testName,
        duration: 0,
        success: false,
        error: lastError || '所有测试都失败了',
      };
    }

    const avgDuration = results.reduce((sum, duration) => sum + duration, 0) / results.length;
    const avgMemory = memoryResults.length > 0 
      ? memoryResults.reduce((sum, memory) => sum + memory, 0) / memoryResults.length 
      : undefined;

    return {
      testName,
      duration: avgDuration,
      memoryUsage: avgMemory,
      success: true,
      metadata: {
        iterations: results.length,
        minDuration: Math.min(...results),
        maxDuration: Math.max(...results),
        stdDeviation: this.calculateStandardDeviation(results),
      },
    };
  }

  /**
   * 计算标准差
   */
  private calculateStandardDeviation(values: number[]): number {
    const mean = values.reduce((sum, value) => sum + value, 0) / values.length;
    const squaredDiffs = values.map(value => Math.pow(value - mean, 2));
    const avgSquaredDiff = squaredDiffs.reduce((sum, diff) => sum + diff, 0) / values.length;
    return Math.sqrt(avgSquaredDiff);
  }
}

/**
 * 数据服务性能测试
 */
export class DataServicePerformanceTest extends PerformanceTest {
  /**
   * 测试数据获取性能
   */
  async testDataFetching(): Promise<PerformanceTestResult> {
    return this.runMultipleTests(async () => {
      await unifiedDataService.getUnifiedData({
        stockCode: '000001',
        period: 'daily',
        indicators: ['MA', 'MACD', 'RSI'],
        forceRefresh: true,
        limit: this.config.dataSize,
      });
    }, '数据获取性能测试');
  }

  /**
   * 测试缓存性能
   */
  async testCachePerformance(): Promise<PerformanceTestResult> {
    // 先获取数据填充缓存
    await unifiedDataService.getUnifiedData({
      stockCode: '000001',
      period: 'daily',
      indicators: ['MA'],
      forceRefresh: true,
    });

    // 测试缓存读取性能
    return this.runMultipleTests(async () => {
      await unifiedDataService.getUnifiedData({
        stockCode: '000001',
        period: 'daily',
        indicators: ['MA'],
        forceRefresh: false,
      });
    }, '缓存读取性能测试');
  }

  /**
   * 测试批量数据获取性能
   */
  async testBatchDataFetching(): Promise<PerformanceTestResult> {
    const requests = Array.from({ length: 10 }, (_, i) => ({
      stockCode: `00000${i + 1}`,
      period: 'daily' as const,
      indicators: ['MA'] as string[],
      forceRefresh: true,
    }));

    return this.runMultipleTests(async () => {
      await unifiedDataService.getBatchData(requests);
    }, '批量数据获取性能测试');
  }

  /**
   * 测试技术指标计算性能
   */
  async testIndicatorCalculation(): Promise<PerformanceTestResult> {
    return this.runMultipleTests(async () => {
      await unifiedDataService.getUnifiedData({
        stockCode: '000001',
        period: 'daily',
        indicators: ['MA', 'MACD', 'RSI', 'KDJ', 'BOLL'],
        forceRefresh: true,
        limit: this.config.dataSize,
      });
    }, '技术指标计算性能测试');
  }
}

/**
 * 时间轴服务性能测试
 */
export class TimeAxisPerformanceTest extends PerformanceTest {
  /**
   * 测试时间轴状态更新性能
   */
  async testStateUpdates(): Promise<PerformanceTestResult> {
    timeAxisService.setDataLength(this.config.dataSize);

    return this.runMultipleTests(() => {
      // 模拟频繁的状态更新
      for (let i = 0; i < 100; i++) {
        timeAxisService.updatePanOffset(Math.floor(Math.random() * this.config.dataSize));
        timeAxisService.updateZoomLevel(0.5 + Math.random() * 2);
      }
    }, '时间轴状态更新性能测试');
  }

  /**
   * 测试订阅机制性能
   */
  async testSubscriptionPerformance(): Promise<PerformanceTestResult> {
    return this.runMultipleTests(() => {
      const subscribers: Array<() => void> = [];
      
      // 创建多个订阅者
      for (let i = 0; i < 100; i++) {
        const unsubscribe = timeAxisService.subscribe(() => {});
        subscribers.push(unsubscribe);
      }
      
      // 触发状态更新
      timeAxisService.updateZoomLevel(2);
      
      // 清理订阅者
      subscribers.forEach(unsubscribe => unsubscribe());
    }, '订阅机制性能测试');
  }
}

/**
 * 渲染性能测试
 */
export class RenderingPerformanceTest extends PerformanceTest {
  /**
   * 测试Canvas渲染性能
   */
  async testCanvasRendering(): Promise<PerformanceTestResult> {
    return this.runMultipleTests(() => {
      // 创建虚拟Canvas进行渲染测试
      const canvas = document.createElement('canvas');
      canvas.width = 800;
      canvas.height = 600;
      const ctx = canvas.getContext('2d');
      
      if (!ctx) return;

      // 模拟K线图渲染
      for (let i = 0; i < this.config.dataSize; i++) {
        const x = (i / this.config.dataSize) * 800;
        const y = Math.random() * 600;
        
        // 绘制K线
        ctx.fillRect(x, y, 2, 20);
        
        // 绘制移动平均线
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + 2, y + 10);
        ctx.stroke();
      }
    }, 'Canvas渲染性能测试');
  }

  /**
   * 测试大数据集渲染性能
   */
  async testLargeDatasetRendering(): Promise<PerformanceTestResult> {
    const largeConfig = { ...this.config, dataSize: 10000 };
    
    return this.runMultipleTests(() => {
      const canvas = document.createElement('canvas');
      canvas.width = 1200;
      canvas.height = 800;
      const ctx = canvas.getContext('2d');
      
      if (!ctx) return;

      // 渲染大量数据点
      for (let i = 0; i < largeConfig.dataSize; i++) {
        const x = (i / largeConfig.dataSize) * 1200;
        const y = Math.random() * 800;
        
        ctx.fillRect(x, y, 1, 1);
      }
    }, '大数据集渲染性能测试');
  }
}

/**
 * 综合性能测试
 */
export class ComprehensivePerformanceTest {
  private dataServiceTest: DataServicePerformanceTest;
  private timeAxisTest: TimeAxisPerformanceTest;
  private renderingTest: RenderingPerformanceTest;

  constructor(config: Partial<PerformanceTestConfig> = {}) {
    this.dataServiceTest = new DataServicePerformanceTest(config);
    this.timeAxisTest = new TimeAxisPerformanceTest(config);
    this.renderingTest = new RenderingPerformanceTest(config);
  }

  /**
   * 运行所有性能测试
   */
  async runAllTests(): Promise<PerformanceTestResult[]> {
    console.log('开始运行综合性能测试...');
    
    const results: PerformanceTestResult[] = [];

    try {
      // 数据服务测试
      console.log('运行数据服务性能测试...');
      results.push(await this.dataServiceTest.testDataFetching());
      results.push(await this.dataServiceTest.testCachePerformance());
      results.push(await this.dataServiceTest.testBatchDataFetching());
      results.push(await this.dataServiceTest.testIndicatorCalculation());

      // 时间轴服务测试
      console.log('运行时间轴服务性能测试...');
      results.push(await this.timeAxisTest.testStateUpdates());
      results.push(await this.timeAxisTest.testSubscriptionPerformance());

      // 渲染性能测试
      console.log('运行渲染性能测试...');
      results.push(await this.renderingTest.testCanvasRendering());
      results.push(await this.renderingTest.testLargeDatasetRendering());

    } catch (error) {
      console.error('性能测试执行失败:', error);
    }

    return results;
  }

  /**
   * 生成性能测试报告
   */
  generateReport(results: PerformanceTestResult[]): string {
    const report = ['# 性能测试报告', ''];
    
    const successfulTests = results.filter(r => r.success);
    const failedTests = results.filter(r => !r.success);
    
    report.push(`## 测试概览`);
    report.push(`- 总测试数: ${results.length}`);
    report.push(`- 成功: ${successfulTests.length}`);
    report.push(`- 失败: ${failedTests.length}`);
    report.push('');

    if (successfulTests.length > 0) {
      report.push(`## 性能指标`);
      successfulTests.forEach(result => {
        report.push(`### ${result.testName}`);
        report.push(`- 平均耗时: ${result.duration.toFixed(2)}ms`);
        
        if (result.memoryUsage !== undefined) {
          report.push(`- 内存使用: ${(result.memoryUsage / 1024 / 1024).toFixed(2)}MB`);
        }
        
        if (result.metadata) {
          report.push(`- 最小耗时: ${result.metadata.minDuration.toFixed(2)}ms`);
          report.push(`- 最大耗时: ${result.metadata.maxDuration.toFixed(2)}ms`);
          report.push(`- 标准差: ${result.metadata.stdDeviation.toFixed(2)}ms`);
        }
        report.push('');
      });
    }

    if (failedTests.length > 0) {
      report.push(`## 失败测试`);
      failedTests.forEach(result => {
        report.push(`### ${result.testName}`);
        report.push(`- 错误: ${result.error}`);
        report.push('');
      });
    }

    return report.join('\n');
  }
}

/**
 * 快速性能测试
 */
export async function quickPerformanceTest(): Promise<PerformanceTestResult[]> {
  const test = new ComprehensivePerformanceTest({
    iterations: 3,
    dataSize: 100,
    enableMemoryMonitoring: false,
  });
  
  return test.runAllTests();
}

/**
 * 完整性能测试
 */
export async function fullPerformanceTest(): Promise<PerformanceTestResult[]> {
  const test = new ComprehensivePerformanceTest({
    iterations: 10,
    dataSize: 1000,
    enableMemoryMonitoring: true,
  });
  
  return test.runAllTests();
}
