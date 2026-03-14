/**
 * 编辑器配置服务
 * ================
 * 
 * 功能特性：
 * - 编辑器配置管理
 * - 配置验证和错误处理
 * - 配置缓存和持久化
 * - 动态配置更新
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import {
  EditorConfig,
  EditorState,
  PageType,
  ConfigValidationResult,
  EditorEvent,
  EditorEventListener,
  EditorPerformanceStats,
  DEFAULT_EDITOR_CONFIG,
  PAGE_TYPE_CONFIGS,
} from '../types/editor';

class EditorConfigService {
  private config: EditorConfig;
  private state: EditorState;
  private eventListeners: Map<string, EditorEventListener[]>;
  private performanceStats: EditorPerformanceStats;
  private configCache: Map<PageType, EditorConfig>;
  private isInitialized: boolean;

  constructor() {
    this.config = { ...DEFAULT_EDITOR_CONFIG };
    this.state = {
      isInitialized: false,
      isStreaming: false,
      currentContent: '',
      pageType: 'default',
      lastUpdateTime: Date.now(),
      errorCount: 0,
      messageCount: 0,
    };
    this.eventListeners = new Map();
    this.performanceStats = {
      initializationTime: 0,
      contentUpdateTime: 0,
      messageProcessingTime: 0,
      memoryUsage: 0,
      errorRate: 0,
      messageThroughput: 0,
    };
    this.configCache = new Map();
    this.isInitialized = false;
  }

  /**
   * 初始化配置服务
   */
  async initialize(pageType?: PageType): Promise<void> {
    const startTime = performance.now();
    
    try {
      // 加载缓存的配置
      await this.loadCachedConfigs();
      
      // 如果指定了页面类型，应用相应配置
      if (pageType) {
        await this.setPageType(pageType);
      }
      
      // 验证配置
      const validation = this.validateConfig(this.config);
      if (!validation.isValid) {
        throw new Error(`配置验证失败: ${validation.errors.join(', ')}`);
      }
      
      this.state.isInitialized = true;
      this.performanceStats.initializationTime = performance.now() - startTime;
      
      this.emitEvent({
        type: 'initialized',
        timestamp: Date.now(),
        pageType: this.config.pageType,
        data: { config: this.config }
      });
      
      console.log('✅ 编辑器配置服务初始化成功', {
        pageType: this.config.pageType,
        initializationTime: this.performanceStats.initializationTime
      });
      
    } catch (error) {
      this.state.errorCount++;
      console.error('❌ 编辑器配置服务初始化失败:', error);
      throw error;
    }
  }

  /**
   * 设置页面类型
   */
  async setPageType(pageType: PageType): Promise<void> {
    try {
      const newConfig = this.getPageConfig(pageType);
      await this.updateConfig(newConfig);
      
      this.state.pageType = pageType;
      this.state.lastUpdateTime = Date.now();
      
      this.emitEvent({
        type: 'config-updated',
        timestamp: Date.now(),
        pageType: pageType,
        data: { config: newConfig }
      });
      
      console.log('✅ 页面类型已更新:', pageType);
      
    } catch (error) {
      this.state.errorCount++;
      console.error('❌ 设置页面类型失败:', error);
      throw error;
    }
  }

  /**
   * 获取页面配置
   */
  getPageConfig(pageType: PageType): EditorConfig {
    // 首先检查缓存
    if (this.configCache.has(pageType)) {
      return this.configCache.get(pageType)!;
    }
    
    // 获取预定义配置
    const config = PAGE_TYPE_CONFIGS[pageType] || DEFAULT_EDITOR_CONFIG;
    
    // 缓存配置
    this.configCache.set(pageType, { ...config });
    
    return { ...config };
  }

  /**
   * 更新配置
   */
  async updateConfig(newConfig: Partial<EditorConfig>): Promise<void> {
    try {
      const updatedConfig = {
        ...this.config,
        ...newConfig,
        lastUpdated: Date.now(),
      };
      
      // 验证新配置
      const validation = this.validateConfig(updatedConfig);
      if (!validation.isValid) {
        throw new Error(`配置验证失败: ${validation.errors.join(', ')}`);
      }
      
      this.config = updatedConfig;
      this.state.lastUpdateTime = Date.now();
      
      // 缓存配置
      this.configCache.set(this.config.pageType, { ...this.config });
      
      // 持久化配置
      await this.saveCachedConfigs();
      
      console.log('✅ 配置已更新:', this.config.pageType);
      
    } catch (error) {
      this.state.errorCount++;
      console.error('❌ 更新配置失败:', error);
      throw error;
    }
  }

  /**
   * 获取当前配置
   */
  getConfig(): EditorConfig {
    return { ...this.config };
  }

  /**
   * 获取当前状态
   */
  getState(): EditorState {
    return { ...this.state };
  }

  /**
   * 验证配置
   */
  validateConfig(config: EditorConfig): ConfigValidationResult {
    const errors: string[] = [];
    const warnings: string[] = [];
    const suggestions: string[] = [];

    // 验证必需字段
    if (!config.pageType) {
      errors.push('页面类型不能为空');
    }

    if (!config.features) {
      errors.push('功能配置不能为空');
    }

    if (!config.styling) {
      errors.push('样式配置不能为空');
    }

    if (!config.communication) {
      errors.push('通信配置不能为空');
    }

    // 验证功能配置
    if (config.features) {
      const features = config.features;
      
      if (typeof features.showHeader !== 'boolean') {
        errors.push('showHeader必须是布尔值');
      }
      
      if (typeof features.enableStreaming !== 'boolean') {
        errors.push('enableStreaming必须是布尔值');
      }
    }

    // 验证样式配置
    if (config.styling) {
      const styling = config.styling;
      
      if (styling.headerHeight < 0) {
        errors.push('页头高度不能为负数');
      }
      
      if (styling.fontSize < 8 || styling.fontSize > 72) {
        warnings.push('字体大小建议在8-72px之间');
      }
      
      if (!styling.fontFamily) {
        suggestions.push('建议设置字体族');
      }
    }

    // 验证通信配置
    if (config.communication) {
      const communication = config.communication;
      
      if (communication.retryAttempts < 0 || communication.retryAttempts > 10) {
        warnings.push('重试次数建议在0-10之间');
      }
      
      if (communication.timeout < 1000 || communication.timeout > 30000) {
        warnings.push('超时时间建议在1-30秒之间');
      }
    }

    return {
      isValid: errors.length === 0,
      errors,
      warnings,
      suggestions,
    };
  }

  /**
   * 重置配置为默认值
   */
  async resetConfig(): Promise<void> {
    try {
      this.config = { ...DEFAULT_EDITOR_CONFIG };
      this.state.pageType = 'default';
      this.state.lastUpdateTime = Date.now();
      
      await this.saveCachedConfigs();
      
      console.log('✅ 配置已重置为默认值');
      
    } catch (error) {
      this.state.errorCount++;
      console.error('❌ 重置配置失败:', error);
      throw error;
    }
  }

  /**
   * 获取性能统计
   */
  getPerformanceStats(): EditorPerformanceStats {
    return { ...this.performanceStats };
  }

  /**
   * 更新性能统计
   */
  updatePerformanceStats(updates: Partial<EditorPerformanceStats>): void {
    this.performanceStats = {
      ...this.performanceStats,
      ...updates,
    };
  }

  /**
   * 更新状态
   */
  updateState(updates: Partial<EditorState>): void {
    this.state = {
      ...this.state,
      ...updates,
      lastUpdateTime: Date.now(),
    };
  }

  /**
   * 增加消息计数
   */
  incrementMessageCount(): void {
    this.state.messageCount++;
    this.updatePerformanceStats({
      messageThroughput: this.state.messageCount / (Date.now() - this.state.lastUpdateTime) * 1000
    });
  }

  /**
   * 增加错误计数
   */
  incrementErrorCount(): void {
    this.state.errorCount++;
    this.updatePerformanceStats({
      errorRate: this.state.errorCount / this.state.messageCount
    });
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
   * 加载缓存的配置
   */
  private async loadCachedConfigs(): Promise<void> {
    try {
      const cachedConfigs = localStorage.getItem('editor-configs');
      if (cachedConfigs) {
        const configs = JSON.parse(cachedConfigs);
        Object.entries(configs).forEach(([pageType, config]) => {
          this.configCache.set(pageType as PageType, config as EditorConfig);
        });
        console.log('✅ 已加载缓存的配置');
      }
    } catch (error) {
      console.warn('⚠️ 加载缓存配置失败:', error);
    }
  }

  /**
   * 保存配置到缓存
   */
  private async saveCachedConfigs(): Promise<void> {
    try {
      const configs: Record<string, EditorConfig> = {};
      this.configCache.forEach((config, pageType) => {
        configs[pageType] = config;
      });
      
      localStorage.setItem('editor-configs', JSON.stringify(configs));
      console.log('✅ 配置已保存到缓存');
      
    } catch (error) {
      console.warn('⚠️ 保存配置到缓存失败:', error);
    }
  }

  /**
   * 销毁服务
   */
  destroy(): void {
    this.eventListeners.clear();
    this.configCache.clear();
    this.isInitialized = false;
    console.log('✅ 编辑器配置服务已销毁');
  }
}

// 创建单例实例
const editorConfigService = new EditorConfigService();

export default editorConfigService;
export { EditorConfigService };
