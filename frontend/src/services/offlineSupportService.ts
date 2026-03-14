/**
 * 离线支持服务
 * ================
 * 
 * 功能特性：
 * - Service Worker管理
 * - 离线缓存策略
 * - 数据同步机制
 * - 离线状态检测
 * - 后台同步
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

interface CacheStrategy {
  name: string;
  pattern: RegExp;
  handler: (request: Request) => Promise<Response>;
}

interface SyncTask {
  id: string;
  type: 'create' | 'update' | 'delete';
  data: any;
  timestamp: number;
  retries: number;
  maxRetries: number;
}

interface OfflineConfig {
  enableServiceWorker: boolean;
  enableCache: boolean;
  enableBackgroundSync: boolean;
  cacheVersion: string;
  maxCacheSize: number;
  syncInterval: number;
  maxSyncRetries: number;
}

interface OfflineStats {
  isOnline: boolean;
  cacheSize: number;
  pendingSyncTasks: number;
  lastSyncTime: number;
  totalOfflineTime: number;
  syncFailures: number;
}

class OfflineSupportService {
  private config: OfflineConfig;
  private stats: OfflineStats;
  private serviceWorker: ServiceWorker | null;
  private syncQueue: SyncTask[];
  private isInitialized: boolean;
  private onlineStatusListeners: Set<(isOnline: boolean) => void>;
  private syncTimer: NodeJS.Timeout | null;
  private cacheStrategies: CacheStrategy[];

  constructor() {
    this.config = {
      enableServiceWorker: true,
      enableCache: true,
      enableBackgroundSync: true,
      cacheVersion: '1.0.0',
      maxCacheSize: 50 * 1024 * 1024, // 50MB
      syncInterval: 30000, // 30秒
      maxSyncRetries: 3,
    };

    this.stats = {
      isOnline: navigator.onLine,
      cacheSize: 0,
      pendingSyncTasks: 0,
      lastSyncTime: 0,
      totalOfflineTime: 0,
      syncFailures: 0,
    };

    this.serviceWorker = null;
    this.syncQueue = [];
    this.isInitialized = false;
    this.onlineStatusListeners = new Set();
    this.syncTimer = null;
    this.cacheStrategies = [];

    this.initialize();
  }

  /**
   * 初始化离线支持服务
   */
  private async initialize(): Promise<void> {
    try {
      // 注册在线状态监听器
      this.setupOnlineStatusMonitoring();
      
      // 注册缓存策略
      this.setupCacheStrategies();
      
      // 注册Service Worker
      if (this.config.enableServiceWorker) {
        await this.registerServiceWorker();
      }
      
      // 启动后台同步
      if (this.config.enableBackgroundSync) {
        this.startBackgroundSync();
      }
      
      // 加载离线数据
      await this.loadOfflineData();
      
      this.isInitialized = true;
      console.log('✅ 离线支持服务初始化成功');
      
    } catch (error) {
      console.error('❌ 离线支持服务初始化失败:', error);
    }
  }

  /**
   * 注册Service Worker
   */
  private async registerServiceWorker(): Promise<void> {
    if (!('serviceWorker' in navigator)) {
      console.warn('⚠️ 浏览器不支持Service Worker');
      return;
    }

    try {
      const registration = await navigator.serviceWorker.register('/sw.js', {
        scope: '/',
      });

      this.serviceWorker = registration.active || registration.waiting || registration.installing;
      
      // 监听Service Worker更新
      registration.addEventListener('updatefound', () => {
        const newWorker = registration.installing;
        if (newWorker) {
          newWorker.addEventListener('statechange', () => {
            if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
              console.log('🔄 Service Worker已更新，请刷新页面');
              this.notifyServiceWorkerUpdate();
            }
          });
        }
      });

      // 监听消息
      navigator.serviceWorker.addEventListener('message', (event) => {
        this.handleServiceWorkerMessage(event);
      });

      console.log('✅ Service Worker注册成功');
      
    } catch (error) {
      console.error('❌ Service Worker注册失败:', error);
    }
  }

  /**
   * 设置在线状态监控
   */
  private setupOnlineStatusMonitoring(): void {
    const handleOnline = () => {
      this.stats.isOnline = true;
      this.notifyOnlineStatusChange(true);
      this.triggerSync();
      console.log('🌐 网络已连接');
    };

    const handleOffline = () => {
      this.stats.isOnline = false;
      this.notifyOnlineStatusChange(false);
      console.log('📴 网络已断开');
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    // 定期检查网络状态
    setInterval(() => {
      const wasOnline = this.stats.isOnline;
      this.stats.isOnline = navigator.onLine;
      
      if (wasOnline !== this.stats.isOnline) {
        this.notifyOnlineStatusChange(this.stats.isOnline);
        
        if (this.stats.isOnline) {
          this.triggerSync();
        }
      }
    }, 5000);
  }

  /**
   * 设置缓存策略
   */
  private setupCacheStrategies(): void {
    this.cacheStrategies = [
      {
        name: 'static-assets',
        pattern: /\.(css|js|png|jpg|jpeg|gif|svg|woff|woff2|ttf|eot)$/,
        handler: this.cacheFirstStrategy,
      },
      {
        name: 'api-data',
        pattern: /\/api\//,
        handler: this.networkFirstStrategy,
      },
      {
        name: 'editor-content',
        pattern: /\/editor\//,
        handler: this.staleWhileRevalidateStrategy,
      },
    ];
  }

  /**
   * 缓存优先策略
   */
  private async cacheFirstStrategy(request: Request): Promise<Response> {
    try {
      // 先尝试从缓存获取
      const cachedResponse = await caches.match(request);
      if (cachedResponse) {
        return cachedResponse;
      }

      // 缓存未命中，从网络获取
      const networkResponse = await fetch(request);
      
      // 缓存响应
      if (networkResponse.ok) {
        const cache = await caches.open(`offline-cache-${this.config.cacheVersion}`);
        await cache.put(request, networkResponse.clone());
      }

      return networkResponse;
    } catch (error) {
      // 网络错误，返回离线页面
      return new Response('离线模式', { status: 503 });
    }
  }

  /**
   * 网络优先策略
   */
  private async networkFirstStrategy(request: Request): Promise<Response> {
    try {
      // 先尝试从网络获取
      const networkResponse = await fetch(request);
      
      // 缓存响应
      if (networkResponse.ok) {
        const cache = await caches.open(`offline-cache-${this.config.cacheVersion}`);
        await cache.put(request, networkResponse.clone());
      }

      return networkResponse;
    } catch (error) {
      // 网络错误，尝试从缓存获取
      const cachedResponse = await caches.match(request);
      if (cachedResponse) {
        return cachedResponse;
      }

      // 缓存也未命中，返回错误
      throw error;
    }
  }

  /**
   * 过期重新验证策略
   */
  private async staleWhileRevalidateStrategy(request: Request): Promise<Response> {
    try {
      // 先尝试从缓存获取
      const cachedResponse = await caches.match(request);
      
      // 同时从网络获取最新数据
      const networkResponse = fetch(request).then(response => {
        if (response.ok) {
          const cache = caches.open(`offline-cache-${this.config.cacheVersion}`);
          cache.then(c => c.put(request, response.clone()));
        }
        return response;
      }).catch(() => null);

      // 如果有缓存，立即返回
      if (cachedResponse) {
        return cachedResponse;
      }

      // 等待网络响应
      return await networkResponse || new Response('离线模式', { status: 503 });
    } catch (error) {
      throw error;
    }
  }

  /**
   * 启动后台同步
   */
  private startBackgroundSync(): void {
    this.syncTimer = setInterval(() => {
      if (this.stats.isOnline && this.syncQueue.length > 0) {
        this.processSyncQueue();
      }
    }, this.config.syncInterval);
  }

  /**
   * 处理同步队列
   */
  private async processSyncQueue(): Promise<void> {
    if (this.syncQueue.length === 0) {
      return;
    }

    const tasks = [...this.syncQueue];
    this.syncQueue = [];

    for (const task of tasks) {
      try {
        await this.syncTask(task);
        console.log(`✅ 同步任务完成: ${task.id}`);
      } catch (error) {
        console.error(`❌ 同步任务失败: ${task.id}`, error);
        
        // 重试逻辑
        if (task.retries < task.maxRetries) {
          task.retries++;
          this.syncQueue.push(task);
        } else {
          this.stats.syncFailures++;
          console.error(`❌ 同步任务最终失败: ${task.id}`);
        }
      }
    }

    this.stats.lastSyncTime = Date.now();
    this.stats.pendingSyncTasks = this.syncQueue.length;
  }

  /**
   * 同步单个任务
   */
  private async syncTask(task: SyncTask): Promise<void> {
    // 这里实现具体的同步逻辑
    // 例如发送到服务器API
    
    const response = await fetch('/api/sync', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(task),
    });

    if (!response.ok) {
      throw new Error(`同步失败: ${response.status}`);
    }
  }

  /**
   * 添加同步任务
   */
  addSyncTask(type: SyncTask['type'], data: any): string {
    const task: SyncTask = {
      id: this.generateTaskId(),
      type,
      data,
      timestamp: Date.now(),
      retries: 0,
      maxRetries: this.config.maxSyncRetries,
    };

    this.syncQueue.push(task);
    this.stats.pendingSyncTasks = this.syncQueue.length;

    // 如果在线，立即尝试同步
    if (this.stats.isOnline) {
      this.triggerSync();
    }

    console.log(`📝 添加同步任务: ${task.id} (${type})`);
    return task.id;
  }

  /**
   * 触发同步
   */
  private triggerSync(): void {
    if (this.stats.isOnline && this.syncQueue.length > 0) {
      // 延迟执行，避免频繁同步
      setTimeout(() => {
        this.processSyncQueue();
      }, 1000);
    }
  }

  /**
   * 加载离线数据
   */
  private async loadOfflineData(): Promise<void> {
    try {
      // 从IndexedDB加载离线数据
      const offlineData = await this.getOfflineData();
      
      if (offlineData) {
        console.log('✅ 离线数据加载成功');
      }
      
    } catch (error) {
      console.warn('⚠️ 离线数据加载失败:', error);
    }
  }

  /**
   * 获取离线数据
   */
  private async getOfflineData(): Promise<any> {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open('OfflineData', 1);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        const db = request.result;
        const transaction = db.transaction(['data'], 'readonly');
        const store = transaction.objectStore('data');
        const getRequest = store.get('offline-data');
        
        getRequest.onsuccess = () => resolve(getRequest.result);
        getRequest.onerror = () => reject(getRequest.error);
      };
      
      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result;
        if (!db.objectStoreNames.contains('data')) {
          db.createObjectStore('data', { keyPath: 'id' });
        }
      };
    });
  }

  /**
   * 保存离线数据
   */
  async saveOfflineData(data: any): Promise<void> {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open('OfflineData', 1);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        const db = request.result;
        const transaction = db.transaction(['data'], 'readwrite');
        const store = transaction.objectStore('data');
        const putRequest = store.put({ id: 'offline-data', data, timestamp: Date.now() });
        
        putRequest.onsuccess = () => resolve();
        putRequest.onerror = () => reject(putRequest.error);
      };
      
      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result;
        if (!db.objectStoreNames.contains('data')) {
          db.createObjectStore('data', { keyPath: 'id' });
        }
      };
    });
  }

  /**
   * 处理Service Worker消息
   */
  private handleServiceWorkerMessage(event: MessageEvent): void {
    const { type, data } = event.data;

    switch (type) {
      case 'cache-updated':
        this.stats.cacheSize = data.size;
        break;
      case 'sync-completed':
        console.log('✅ 后台同步完成');
        break;
      case 'sync-failed':
        this.stats.syncFailures++;
        console.error('❌ 后台同步失败');
        break;
    }
  }

  /**
   * 通知Service Worker更新
   */
  private notifyServiceWorkerUpdate(): void {
    // 这里可以显示更新通知
    console.log('🔄 Service Worker已更新');
  }

  /**
   * 通知在线状态变化
   */
  private notifyOnlineStatusChange(isOnline: boolean): void {
    this.onlineStatusListeners.forEach(listener => {
      try {
        listener(isOnline);
      } catch (error) {
        console.error('❌ 在线状态监听器执行失败:', error);
      }
    });
  }

  /**
   * 添加在线状态监听器
   */
  addOnlineStatusListener(listener: (isOnline: boolean) => void): void {
    this.onlineStatusListeners.add(listener);
  }

  /**
   * 移除在线状态监听器
   */
  removeOnlineStatusListener(listener: (isOnline: boolean) => void): void {
    this.onlineStatusListeners.delete(listener);
  }

  /**
   * 生成任务ID
   */
  private generateTaskId(): string {
    return `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 检查是否在线
   */
  isOnline(): boolean {
    return this.stats.isOnline;
  }

  /**
   * 获取统计信息
   */
  getStats(): OfflineStats {
    return { ...this.stats };
  }

  /**
   * 获取配置
   */
  getConfig(): OfflineConfig {
    return { ...this.config };
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<OfflineConfig>): void {
    this.config = { ...this.config, ...newConfig };
    console.log('✅ 离线支持配置已更新:', this.config);
  }

  /**
   * 清理缓存
   */
  async clearCache(): Promise<void> {
    try {
      const cacheNames = await caches.keys();
      const promises = cacheNames.map(name => caches.delete(name));
      await Promise.all(promises);
      
      this.stats.cacheSize = 0;
      console.log('✅ 缓存已清理');
      
    } catch (error) {
      console.error('❌ 清理缓存失败:', error);
    }
  }

  /**
   * 获取缓存大小
   */
  async getCacheSize(): Promise<number> {
    try {
      const cacheNames = await caches.keys();
      let totalSize = 0;

      for (const cacheName of cacheNames) {
        const cache = await caches.open(cacheName);
        const keys = await cache.keys();
        
        for (const key of keys) {
          const response = await cache.match(key);
          if (response) {
            const blob = await response.blob();
            totalSize += blob.size;
          }
        }
      }

      this.stats.cacheSize = totalSize;
      return totalSize;
      
    } catch (error) {
      console.error('❌ 获取缓存大小失败:', error);
      return 0;
    }
  }

  /**
   * 销毁服务
   */
  destroy(): void {
    if (this.syncTimer) {
      clearInterval(this.syncTimer);
      this.syncTimer = null;
    }

    this.onlineStatusListeners.clear();
    this.syncQueue = [];
    this.serviceWorker = null;
    this.isInitialized = false;

    console.log('✅ 离线支持服务已销毁');
  }
}

// 创建单例实例
const offlineSupportService = new OfflineSupportService();

export default offlineSupportService;
export {
  OfflineSupportService,
  type OfflineConfig,
  type OfflineStats,
  type SyncTask,
  type CacheStrategy,
};
