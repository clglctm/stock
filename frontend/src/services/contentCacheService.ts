/**
 * 内容缓存服务
 * ==============
 * 
 * 功能特性：
 * - 多级缓存策略（内存、本地存储、IndexedDB）
 * - LRU缓存算法
 * - 内容压缩和序列化
 * - 缓存命中率统计
 * - 自动过期和清理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

interface CacheItem<T = any> {
  key: string;
  value: T;
  timestamp: number;
  expiresAt: number;
  accessCount: number;
  lastAccessed: number;
  size: number;
  compressed?: boolean;
}

interface CacheConfig {
  maxMemoryItems: number;
  maxMemorySize: number; // bytes
  maxLocalStorageSize: number; // bytes
  defaultTTL: number; // milliseconds
  compressionThreshold: number; // bytes
  enableCompression: boolean;
  enableLocalStorage: boolean;
  enableIndexedDB: boolean;
}

interface CacheStats {
  hits: number;
  misses: number;
  hitRate: number;
  totalSize: number;
  itemCount: number;
  memoryUsage: number;
  localStorageUsage: number;
  averageAccessTime: number;
}

class ContentCacheService {
  private config: CacheConfig;
  private memoryCache: Map<string, CacheItem>;
  private stats: CacheStats;
  private indexedDB: IDBDatabase | null;
  private isInitialized: boolean;
  private compressionWorker: Worker | null;

  constructor() {
    this.config = {
      maxMemoryItems: 1000,
      maxMemorySize: 50 * 1024 * 1024, // 50MB
      maxLocalStorageSize: 10 * 1024 * 1024, // 10MB
      defaultTTL: 30 * 60 * 1000, // 30 minutes
      compressionThreshold: 1024, // 1KB
      enableCompression: true,
      enableLocalStorage: true,
      enableIndexedDB: true,
    };

    this.memoryCache = new Map();
    this.stats = {
      hits: 0,
      misses: 0,
      hitRate: 0,
      totalSize: 0,
      itemCount: 0,
      memoryUsage: 0,
      localStorageUsage: 0,
      averageAccessTime: 0,
    };

    this.indexedDB = null;
    this.isInitialized = false;
    this.compressionWorker = null;

    this.initialize();
  }

  /**
   * 初始化缓存服务
   */
  private async initialize(): Promise<void> {
    try {
      // 初始化IndexedDB
      if (this.config.enableIndexedDB) {
        await this.initIndexedDB();
      }

      // 初始化压缩Worker
      if (this.config.enableCompression) {
        await this.initCompressionWorker();
      }

      // 加载本地存储的缓存
      if (this.config.enableLocalStorage) {
        await this.loadFromLocalStorage();
      }

      // 启动清理定时器
      this.startCleanupTimer();

      this.isInitialized = true;
      console.log('✅ 内容缓存服务初始化成功');
      
    } catch (error) {
      console.error('❌ 内容缓存服务初始化失败:', error);
    }
  }

  /**
   * 初始化IndexedDB
   */
  private async initIndexedDB(): Promise<void> {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open('ContentCache', 1);

      request.onerror = () => {
        console.warn('⚠️ IndexedDB初始化失败，将使用内存缓存');
        resolve();
      };

      request.onsuccess = () => {
        this.indexedDB = request.result;
        console.log('✅ IndexedDB初始化成功');
        resolve();
      };

      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result;
        
        if (!db.objectStoreNames.contains('cache')) {
          const store = db.createObjectStore('cache', { keyPath: 'key' });
          store.createIndex('timestamp', 'timestamp', { unique: false });
          store.createIndex('expiresAt', 'expiresAt', { unique: false });
        }
      };
    });
  }

  /**
   * 初始化压缩Worker
   */
  private async initCompressionWorker(): Promise<void> {
    try {
      // 创建压缩Worker的代码
      const workerCode = `
        self.onmessage = function(e) {
          const { type, data } = e.data;
          
          if (type === 'compress') {
            try {
              // 简单的压缩算法（实际项目中可以使用更复杂的算法）
              const compressed = btoa(JSON.stringify(data));
              self.postMessage({ success: true, data: compressed });
            } catch (error) {
              self.postMessage({ success: false, error: error.message });
            }
          } else if (type === 'decompress') {
            try {
              const decompressed = JSON.parse(atob(data));
              self.postMessage({ success: true, data: decompressed });
            } catch (error) {
              self.postMessage({ success: false, error: error.message });
            }
          }
        };
      `;

      const blob = new Blob([workerCode], { type: 'application/javascript' });
      this.compressionWorker = new Worker(URL.createObjectURL(blob));
      
      console.log('✅ 压缩Worker初始化成功');
    } catch (error) {
      console.warn('⚠️ 压缩Worker初始化失败:', error);
      this.compressionWorker = null;
    }
  }

  /**
   * 从本地存储加载缓存
   */
  private async loadFromLocalStorage(): Promise<void> {
    try {
      const cacheData = localStorage.getItem('content-cache');
      if (cacheData) {
        const items: CacheItem[] = JSON.parse(cacheData);
        
        for (const item of items) {
          if (item.expiresAt > Date.now()) {
            this.memoryCache.set(item.key, item);
          }
        }
        
        console.log(`✅ 从本地存储加载了 ${items.length} 个缓存项`);
      }
    } catch (error) {
      console.warn('⚠️ 从本地存储加载缓存失败:', error);
    }
  }

  /**
   * 设置缓存项
   */
  async set<T>(key: string, value: T, ttl?: number): Promise<void> {
    const startTime = performance.now();
    
    try {
      const now = Date.now();
      const expiresAt = now + (ttl || this.config.defaultTTL);
      
      // 计算大小
      const size = this.calculateSize(value);
      
      // 压缩（如果需要）
      let processedValue: any = value;
      let compressed = false;
      
      if (this.config.enableCompression && size > this.config.compressionThreshold && this.compressionWorker) {
        processedValue = await this.compress(value);
        compressed = true;
      }
      
      const cacheItem: CacheItem<T> = {
        key,
        value: processedValue,
        timestamp: now,
        expiresAt,
        accessCount: 0,
        lastAccessed: now,
        size,
        compressed,
      };

      // 添加到内存缓存
      this.addToMemoryCache(key, cacheItem);
      
      // 保存到本地存储（如果启用）
      if (this.config.enableLocalStorage) {
        await this.saveToLocalStorage();
      }
      
      // 保存到IndexedDB（如果启用且数据较大）
      if (this.config.enableIndexedDB && size > 1024) {
        await this.saveToIndexedDB(cacheItem);
      }

      const processingTime = performance.now() - startTime;
      console.log(`✅ 缓存设置成功: ${key}, 大小: ${this.formatSize(size)}, 时间: ${processingTime.toFixed(2)}ms`);
      
    } catch (error) {
      console.error('❌ 设置缓存失败:', error);
      throw error;
    }
  }

  /**
   * 获取缓存项
   */
  async get<T>(key: string): Promise<T | null> {
    const startTime = performance.now();
    
    try {
      // 首先从内存缓存查找
      let cacheItem = this.memoryCache.get(key);
      
      if (!cacheItem && this.config.enableIndexedDB) {
        // 从IndexedDB查找
        cacheItem = await this.getFromIndexedDB(key);
      }
      
      if (!cacheItem) {
        this.stats.misses++;
        this.updateHitRate();
        return null;
      }

      // 检查是否过期
      if (cacheItem.expiresAt <= Date.now()) {
        await this.delete(key);
        this.stats.misses++;
        this.updateHitRate();
        return null;
      }

      // 更新访问统计
      cacheItem.accessCount++;
      cacheItem.lastAccessed = Date.now();
      
      // 解压缩（如果需要）
      let value = cacheItem.value;
      if (cacheItem.compressed && this.compressionWorker) {
        value = await this.decompress(cacheItem.value);
      }

      this.stats.hits++;
      this.updateHitRate();
      this.updateAverageAccessTime(performance.now() - startTime);

      console.log(`✅ 缓存命中: ${key}, 访问次数: ${cacheItem.accessCount}`);
      
      return value as T;
      
    } catch (error) {
      console.error('❌ 获取缓存失败:', error);
      this.stats.misses++;
      this.updateHitRate();
      return null;
    }
  }

  /**
   * 删除缓存项
   */
  async delete(key: string): Promise<void> {
    try {
      // 从内存缓存删除
      const item = this.memoryCache.get(key);
      if (item) {
        this.memoryCache.delete(key);
        this.stats.totalSize -= item.size;
        this.stats.itemCount--;
      }

      // 从本地存储删除
      if (this.config.enableLocalStorage) {
        await this.saveToLocalStorage();
      }

      // 从IndexedDB删除
      if (this.config.enableIndexedDB) {
        await this.deleteFromIndexedDB(key);
      }

      console.log(`✅ 缓存项已删除: ${key}`);
      
    } catch (error) {
      console.error('❌ 删除缓存失败:', error);
    }
  }

  /**
   * 清空所有缓存
   */
  async clear(): Promise<void> {
    try {
      // 清空内存缓存
      this.memoryCache.clear();
      
      // 清空本地存储
      if (this.config.enableLocalStorage) {
        localStorage.removeItem('content-cache');
      }

      // 清空IndexedDB
      if (this.config.enableIndexedDB && this.indexedDB) {
        const transaction = this.indexedDB.transaction(['cache'], 'readwrite');
        const store = transaction.objectStore('cache');
        await store.clear();
      }

      // 重置统计信息
      this.stats = {
        hits: 0,
        misses: 0,
        hitRate: 0,
        totalSize: 0,
        itemCount: 0,
        memoryUsage: 0,
        localStorageUsage: 0,
        averageAccessTime: 0,
      };

      console.log('✅ 所有缓存已清空');
      
    } catch (error) {
      console.error('❌ 清空缓存失败:', error);
    }
  }

  /**
   * 添加到内存缓存
   */
  private addToMemoryCache(key: string, item: CacheItem): void {
    // 检查内存限制
    if (this.memoryCache.size >= this.config.maxMemoryItems) {
      this.evictLRU();
    }

    if (this.stats.totalSize + item.size > this.config.maxMemorySize) {
      this.evictBySize(item.size);
    }

    this.memoryCache.set(key, item);
    this.stats.totalSize += item.size;
    this.stats.itemCount++;
  }

  /**
   * LRU淘汰
   */
  private evictLRU(): void {
    let oldestKey = '';
    let oldestTime = Date.now();

    for (const [key, item] of this.memoryCache) {
      if (item.lastAccessed < oldestTime) {
        oldestTime = item.lastAccessed;
        oldestKey = key;
      }
    }

    if (oldestKey) {
      const item = this.memoryCache.get(oldestKey);
      if (item) {
        this.memoryCache.delete(oldestKey);
        this.stats.totalSize -= item.size;
        this.stats.itemCount--;
        console.log(`🗑️ LRU淘汰: ${oldestKey}`);
      }
    }
  }

  /**
   * 按大小淘汰
   */
  private evictBySize(requiredSize: number): void {
    const itemsToEvict: string[] = [];
    let freedSize = 0;

    // 按访问次数排序，优先淘汰访问次数少的
    const sortedItems = Array.from(this.memoryCache.entries())
      .sort(([, a], [, b]) => a.accessCount - b.accessCount);

    for (const [key, item] of sortedItems) {
      itemsToEvict.push(key);
      freedSize += item.size;
      
      if (freedSize >= requiredSize) {
        break;
      }
    }

    // 删除选中的项目
    for (const key of itemsToEvict) {
      const item = this.memoryCache.get(key);
      if (item) {
        this.memoryCache.delete(key);
        this.stats.totalSize -= item.size;
        this.stats.itemCount--;
        console.log(`🗑️ 按大小淘汰: ${key}`);
      }
    }
  }

  /**
   * 压缩数据
   */
  private async compress<T>(data: T): Promise<string> {
    if (!this.compressionWorker) {
      return JSON.stringify(data);
    }

    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error('压缩超时'));
      }, 5000);

      this.compressionWorker!.onmessage = (e) => {
        clearTimeout(timeout);
        if (e.data.success) {
          resolve(e.data.data);
        } else {
          reject(new Error(e.data.error));
        }
      };

      this.compressionWorker!.postMessage({ type: 'compress', data });
    });
  }

  /**
   * 解压缩数据
   */
  private async decompress<T>(data: string): Promise<T> {
    if (!this.compressionWorker) {
      return JSON.parse(data);
    }

    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error('解压缩超时'));
      }, 5000);

      this.compressionWorker!.onmessage = (e) => {
        clearTimeout(timeout);
        if (e.data.success) {
          resolve(e.data.data);
        } else {
          reject(new Error(e.data.error));
        }
      };

      this.compressionWorker!.postMessage({ type: 'decompress', data });
    });
  }

  /**
   * 计算数据大小
   */
  private calculateSize(data: any): number {
    return new Blob([JSON.stringify(data)]).size;
  }

  /**
   * 格式化大小
   */
  private formatSize(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  /**
   * 保存到本地存储
   */
  private async saveToLocalStorage(): Promise<void> {
    try {
      const items = Array.from(this.memoryCache.values());
      const data = JSON.stringify(items);
      
      if (data.length > this.config.maxLocalStorageSize) {
        // 如果数据太大，只保存最近访问的项目
        const recentItems = items
          .sort((a, b) => b.lastAccessed - a.lastAccessed)
          .slice(0, Math.floor(this.config.maxMemoryItems * 0.5));
        
        localStorage.setItem('content-cache', JSON.stringify(recentItems));
      } else {
        localStorage.setItem('content-cache', data);
      }
      
      this.stats.localStorageUsage = data.length;
      
    } catch (error) {
      console.warn('⚠️ 保存到本地存储失败:', error);
    }
  }

  /**
   * 保存到IndexedDB
   */
  private async saveToIndexedDB(item: CacheItem): Promise<void> {
    if (!this.indexedDB) return;

    return new Promise((resolve, reject) => {
      const transaction = this.indexedDB!.transaction(['cache'], 'readwrite');
      const store = transaction.objectStore('cache');
      const request = store.put(item);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  /**
   * 从IndexedDB获取
   */
  private async getFromIndexedDB(key: string): Promise<CacheItem | undefined> {
    if (!this.indexedDB) return undefined;

    return new Promise((resolve, reject) => {
      const transaction = this.indexedDB!.transaction(['cache'], 'readonly');
      const store = transaction.objectStore('cache');
      const request = store.get(key);

      request.onsuccess = () => {
        resolve(request.result || null);
      };
      request.onerror = () => {
        reject(request.error);
      };
    });
  }

  /**
   * 从IndexedDB删除
   */
  private async deleteFromIndexedDB(key: string): Promise<void> {
    if (!this.indexedDB) return;

    return new Promise((resolve, reject) => {
      const transaction = this.indexedDB!.transaction(['cache'], 'readwrite');
      const store = transaction.objectStore('cache');
      const request = store.delete(key);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  /**
   * 更新命中率
   */
  private updateHitRate(): void {
    const total = this.stats.hits + this.stats.misses;
    this.stats.hitRate = total > 0 ? this.stats.hits / total : 0;
  }

  /**
   * 更新平均访问时间
   */
  private updateAverageAccessTime(time: number): void {
    const total = this.stats.hits;
    this.stats.averageAccessTime = total > 0 ? 
      (this.stats.averageAccessTime * (total - 1) + time) / total : time;
  }

  /**
   * 启动清理定时器
   */
  private startCleanupTimer(): void {
    setInterval(() => {
      this.cleanup();
    }, 5 * 60 * 1000); // 每5分钟清理一次
  }

  /**
   * 清理过期项目
   */
  private async cleanup(): Promise<void> {
    const now = Date.now();
    const expiredKeys: string[] = [];

    for (const [key, item] of this.memoryCache) {
      if (item.expiresAt <= now) {
        expiredKeys.push(key);
      }
    }

    for (const key of expiredKeys) {
      await this.delete(key);
    }

    if (expiredKeys.length > 0) {
      console.log(`🧹 清理了 ${expiredKeys.length} 个过期缓存项`);
    }
  }

  /**
   * 获取统计信息
   */
  getStats(): CacheStats {
    return { ...this.stats };
  }

  /**
   * 获取配置
   */
  getConfig(): CacheConfig {
    return { ...this.config };
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<CacheConfig>): void {
    this.config = { ...this.config, ...newConfig };
    console.log('✅ 缓存配置已更新:', this.config);
  }

  /**
   * 销毁服务
   */
  destroy(): void {
    if (this.compressionWorker) {
      this.compressionWorker.terminate();
      this.compressionWorker = null;
    }
    
    this.memoryCache.clear();
    this.indexedDB = null;
    this.isInitialized = false;
    
    console.log('✅ 内容缓存服务已销毁');
  }
}

// 创建单例实例
const contentCacheService = new ContentCacheService();

export default contentCacheService;
export { ContentCacheService, type CacheItem, type CacheConfig, type CacheStats };
