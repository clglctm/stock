/**
 * 智能预加载管理器
 * ================
 * 
 * 基于用户行为和系统状态进行智能预加载
 * 优化页面加载性能，减少用户等待时间
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { EventEmitter } from 'events';
import { useRef, useEffect } from 'react';

// 预加载策略枚举
export enum PreloadStrategy {
  IMMEDIATE = 'immediate',     // 立即预加载
  DELAYED = 'delayed',         // 延迟预加载
  ON_DEMAND = 'on_demand',     // 按需预加载
  SMART = 'smart',             // 智能预加载
  DISABLED = 'disabled'        // 禁用预加载
}

// 预加载优先级枚举
export enum PreloadPriority {
  HIGH = 'high',               // 高优先级
  MEDIUM = 'medium',           // 中等优先级
  LOW = 'low',                 // 低优先级
  CRITICAL = 'critical'        // 关键优先级
}

// 预加载项目接口
export interface PreloadItem {
  id: string;
  type: 'component' | 'data' | 'resource' | 'route';
  url: string;
  priority: PreloadPriority;
  strategy: PreloadStrategy;
  estimatedSize: number;       // 预估大小（字节）
  loadTime: number;            // 加载时间（毫秒）
  successRate: number;         // 成功率（0-1）
  lastUsed: number;            // 最后使用时间
  accessCount: number;         // 访问次数
  dependencies: string[];      // 依赖项
  metadata: Record<string, any>;
}

// 预加载配置接口
export interface PreloadConfig {
  maxConcurrent: number;       // 最大并发预加载数
  memoryThreshold: number;     // 内存使用阈值
  networkThreshold: number;    // 网络速度阈值（KB/s）
  enableSmartPreload: boolean; // 是否启用智能预加载
  enableUserBehavior: boolean; // 是否启用用户行为分析
  maxCacheSize: number;        // 最大缓存大小
  cacheTimeout: number;        // 缓存超时时间
}

// 预加载统计接口
export interface PreloadStats {
  totalItems: number;
  loadedItems: number;
  failedItems: number;
  cacheHitRate: number;
  averageLoadTime: number;
  memoryUsage: number;
  networkSpeed: number;
  userBehaviorScore: number;
}

// 预加载事件接口
export interface PreloadEvents {
  itemLoaded: (item: PreloadItem) => void;
  itemFailed: (item: PreloadItem, error: Error) => void;
  cacheHit: (item: PreloadItem) => void;
  strategyChanged: (oldStrategy: PreloadStrategy, newStrategy: PreloadStrategy) => void;
  stats: (stats: PreloadStats) => void;
  memoryWarning: (usage: number) => void;
}

/**
 * 智能预加载管理器类
 */
export class PreloadManager extends EventEmitter {
  private config: PreloadConfig;
  private items: Map<string, PreloadItem> = new Map();
  private cache: Map<string, any> = new Map();
  private loadingQueue: string[] = [];
  private activeLoads: Set<string> = new Set();
  private userBehavior: Map<string, number> = new Map();
  private currentStrategy: PreloadStrategy = PreloadStrategy.SMART;
  private stats = {
    totalLoads: 0,
    successfulLoads: 0,
    failedLoads: 0,
    cacheHits: 0,
    totalLoadTime: 0,
    lastNetworkSpeed: 0,
    userBehaviorScore: 0
  };
  
  // 默认配置
  private defaultConfig: PreloadConfig = {
    maxConcurrent: 3,
    memoryThreshold: 0.7,
    networkThreshold: 1000,    // 1MB/s
    enableSmartPreload: true,
    enableUserBehavior: true,
    maxCacheSize: 50 * 1024 * 1024,  // 50MB
    cacheTimeout: 5 * 60 * 1000,     // 5分钟
  };

  constructor(config: Partial<PreloadConfig> = {}) {
    super();
    this.config = { ...this.defaultConfig, ...config };
    this.initializeUserBehavior();
  }

  /**
   * 初始化用户行为分析
   */
  private initializeUserBehavior(): void {
    // 从localStorage加载用户行为数据
    try {
      const saved = localStorage.getItem('preload_user_behavior');
      if (saved) {
        this.userBehavior = new Map(JSON.parse(saved));
      }
    } catch (error) {
      console.warn('加载用户行为数据失败:', error);
    }
  }

  /**
   * 保存用户行为数据
   */
  private saveUserBehavior(): void {
    try {
      localStorage.setItem('preload_user_behavior', JSON.stringify([...this.userBehavior]));
    } catch (error) {
      console.warn('保存用户行为数据失败:', error);
    }
  }

  /**
   * 注册预加载项目
   */
  registerItem(item: Omit<PreloadItem, 'lastUsed' | 'accessCount'>): void {
    const fullItem: PreloadItem = {
      ...item,
      lastUsed: Date.now(),
      accessCount: 0,
    };

    this.items.set(item.id, fullItem);
    
    // 根据策略决定是否立即预加载
    if (this.shouldPreload(fullItem)) {
      this.schedulePreload(fullItem.id);
    }
  }

  /**
   * 判断是否应该预加载
   */
  private shouldPreload(item: PreloadItem): boolean {
    // 检查内存使用情况
    if (this.isMemoryHigh()) {
      return item.priority === PreloadPriority.CRITICAL;
    }

    // 检查网络速度
    if (this.isNetworkSlow()) {
      return item.priority === PreloadPriority.CRITICAL || item.priority === PreloadPriority.HIGH;
    }

    // 根据策略判断
    switch (this.currentStrategy) {
      case PreloadStrategy.IMMEDIATE:
        return true;
      case PreloadStrategy.DISABLED:
        return false;
      case PreloadStrategy.SMART:
        return this.shouldSmartPreload(item);
      case PreloadStrategy.DELAYED:
        return item.priority === PreloadPriority.HIGH || item.priority === PreloadPriority.CRITICAL;
      case PreloadStrategy.ON_DEMAND:
        return false;
      default:
        return false;
    }
  }

  /**
   * 智能预加载判断
   */
  private shouldSmartPreload(item: PreloadItem): boolean {
    // 基于用户行为历史
    const behaviorScore = this.getUserBehaviorScore(item.id);
    if (behaviorScore > 0.8) return true;

    // 基于优先级
    if (item.priority === PreloadPriority.CRITICAL) return true;
    if (item.priority === PreloadPriority.HIGH && behaviorScore > 0.5) return true;

    // 基于系统状态
    if (this.isSystemIdle()) return item.priority !== PreloadPriority.LOW;

    return false;
  }

  /**
   * 获取用户行为评分
   */
  private getUserBehaviorScore(itemId: string): number {
    const count = this.userBehavior.get(itemId) || 0;
    const maxCount = Math.max(...Array.from(this.userBehavior.values()), 1);
    return count / maxCount;
  }

  /**
   * 检查内存使用情况
   */
  private isMemoryHigh(): boolean {
    // 这里应该从内存监控器获取实际数据
    return false; // 简化实现
  }

  /**
   * 检查网络速度
   */
  private isNetworkSlow(): boolean {
    return this.stats.lastNetworkSpeed < this.config.networkThreshold;
  }

  /**
   * 检查系统是否空闲
   */
  private isSystemIdle(): boolean {
    return this.activeLoads.size < this.config.maxConcurrent / 2;
  }

  /**
   * 安排预加载
   */
  private schedulePreload(itemId: string): void {
    if (this.loadingQueue.includes(itemId) || this.activeLoads.has(itemId)) {
      return;
    }

    this.loadingQueue.push(itemId);
    this.processQueue();
  }

  /**
   * 处理加载队列
   */
  private async processQueue(): Promise<void> {
    while (this.loadingQueue.length > 0 && this.activeLoads.size < this.config.maxConcurrent) {
      const itemId = this.loadingQueue.shift();
      if (itemId) {
        this.loadItem(itemId);
      }
    }
  }

  /**
   * 加载项目
   */
  private async loadItem(itemId: string): Promise<void> {
    const item = this.items.get(itemId);
    if (!item) return;

    this.activeLoads.add(itemId);
    const startTime = Date.now();

    try {
      // 检查缓存
      if (this.cache.has(itemId)) {
        this.stats.cacheHits++;
        this.emit('cacheHit', item);
        return;
      }

      // 模拟加载过程
      await this.simulateLoad(item);

      // 加载成功
      const loadTime = Date.now() - startTime;
      this.stats.totalLoads++;
      this.stats.successfulLoads++;
      this.stats.totalLoadTime += loadTime;

      // 更新项目信息
      item.loadTime = loadTime;
      item.successRate = (item.successRate * item.accessCount + 1) / (item.accessCount + 1);
      item.accessCount++;

      // 缓存结果
      this.cache.set(itemId, { loaded: true, timestamp: Date.now() });

      this.emit('itemLoaded', item);
    } catch (error) {
      // 加载失败
      this.stats.totalLoads++;
      this.stats.failedLoads++;

      this.emit('itemFailed', item, error as Error);
    } finally {
      this.activeLoads.delete(itemId);
      this.processQueue(); // 处理队列中的下一个项目
    }
  }

  /**
   * 模拟加载过程
   */
  private async simulateLoad(item: PreloadItem): Promise<void> {
    // 根据预估大小和网络速度计算加载时间
    const estimatedTime = Math.max(100, item.estimatedSize / this.stats.lastNetworkSpeed);
    const actualTime = estimatedTime + Math.random() * estimatedTime * 0.2; // 添加20%的随机性

    await new Promise(resolve => setTimeout(resolve, actualTime));
  }

  /**
   * 获取项目
   */
  async getItem(itemId: string): Promise<any> {
    const item = this.items.get(itemId);
    if (!item) {
      throw new Error(`预加载项目不存在: ${itemId}`);
    }

    // 更新使用统计
    item.lastUsed = Date.now();
    item.accessCount++;
    this.updateUserBehavior(itemId);

    // 检查缓存
    if (this.cache.has(itemId)) {
      this.stats.cacheHits++;
      this.emit('cacheHit', item);
      return this.cache.get(itemId);
    }

    // 如果没有缓存，立即加载
    await this.loadItem(itemId);
    return this.cache.get(itemId);
  }

  /**
   * 更新用户行为
   */
  private updateUserBehavior(itemId: string): void {
    const current = this.userBehavior.get(itemId) || 0;
    this.userBehavior.set(itemId, current + 1);
    this.saveUserBehavior();
  }

  /**
   * 更新预加载策略
   */
  updateStrategy(newStrategy: PreloadStrategy): void {
    const oldStrategy = this.currentStrategy;
    this.currentStrategy = newStrategy;
    this.emit('strategyChanged', oldStrategy, newStrategy);

    // 根据新策略重新评估预加载项目
    this.reEvaluatePreloadItems();
  }

  /**
   * 重新评估预加载项目
   */
  private reEvaluatePreloadItems(): void {
    this.loadingQueue = [];
    this.activeLoads.clear();

    for (const [itemId, item] of this.items) {
      if (this.shouldPreload(item)) {
        this.schedulePreload(itemId);
      }
    }
  }

  /**
   * 获取统计信息
   */
  getStats(): PreloadStats {
    const totalItems = this.items.size;
    const loadedItems = this.cache.size;
    const failedItems = this.stats.failedLoads;
    const cacheHitRate = this.stats.totalLoads > 0 ? 
      this.stats.cacheHits / (this.stats.totalLoads + this.stats.cacheHits) : 0;
    const averageLoadTime = this.stats.successfulLoads > 0 ? 
      this.stats.totalLoadTime / this.stats.successfulLoads : 0;

    return {
      totalItems,
      loadedItems,
      failedItems,
      cacheHitRate,
      averageLoadTime,
      memoryUsage: this.isMemoryHigh() ? 0.8 : 0.3, // 简化实现
      networkSpeed: this.stats.lastNetworkSpeed,
      userBehaviorScore: this.stats.userBehaviorScore,
    };
  }

  /**
   * 清理缓存
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * 清理过期缓存
   */
  private cleanupExpiredCache(): void {
    const now = Date.now();
    for (const [key, value] of this.cache) {
      if (now - value.timestamp > this.config.cacheTimeout) {
        this.cache.delete(key);
      }
    }
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<PreloadConfig>): void {
    this.config = { ...this.config, ...newConfig };
  }

  /**
   * 销毁预加载管理器
   */
  destroy(): void {
    this.loadingQueue = [];
    this.activeLoads.clear();
    this.items.clear();
    this.cache.clear();
    this.userBehavior.clear();
    this.removeAllListeners();
  }
}

// React Hook for preload management
export const usePreloadManager = (config: Partial<PreloadConfig> = {}): PreloadManager | null => {
  const managerRef = useRef<PreloadManager | null>(null);
  
  useEffect(() => {
    managerRef.current = new PreloadManager(config);
    
    return () => {
      if (managerRef.current) {
        managerRef.current.destroy();
        managerRef.current = null;
      }
    };
  }, [config]);
  
  return managerRef.current;
};

// 全局预加载管理器实例
export const preloadManager = new PreloadManager();

export default PreloadManager;
