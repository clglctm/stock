/**
 * 编辑器插件系统服务
 * ======================
 * 
 * 功能特性：
 * - 插件生命周期管理
 * - 插件间通信机制
 * - 插件配置和权限管理
 * - 热插拔和动态加载
 * - 插件依赖管理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

interface PluginManifest {
  id: string;
  name: string;
  version: string;
  description: string;
  author: string;
  homepage?: string;
  license?: string;
  main: string;
  dependencies?: Record<string, string>;
  peerDependencies?: Record<string, string>;
  permissions?: PluginPermission[];
  hooks?: PluginHook[];
  commands?: PluginCommand[];
  settings?: PluginSetting[];
}

interface PluginPermission {
  name: string;
  description: string;
  required: boolean;
  scope: 'read' | 'write' | 'execute' | 'admin';
}

interface PluginHook {
  name: string;
  description: string;
  priority: number;
  async: boolean;
}

interface PluginCommand {
  name: string;
  description: string;
  handler: string;
  shortcut?: string;
  category: string;
  enabled: boolean;
}

interface PluginSetting {
  key: string;
  type: 'string' | 'number' | 'boolean' | 'select' | 'color';
  defaultValue: any;
  description: string;
  options?: any[];
  validation?: (value: any) => boolean | string;
}

interface PluginInstance {
  manifest: PluginManifest;
  instance: any;
  state: PluginState;
  dependencies: Set<string>;
  dependents: Set<string>;
}

interface PluginState {
  status: 'loading' | 'loaded' | 'error' | 'disabled';
  enabled: boolean;
  initialized: boolean;
  error?: string;
  loadTime?: number;
  lastUsed?: number;
}

interface PluginContext {
  editor: any;
  config: any;
  events: PluginEventBus;
  storage: PluginStorage;
  ui: PluginUI;
  utils: PluginUtils;
}

interface PluginEvent {
  type: string;
  data: any;
  source: string;
  timestamp: number;
  propagationStopped: boolean;
}

interface PluginEventBus {
  on(event: string, handler: (event: PluginEvent) => void): void;
  off(event: string, handler: (event: PluginEvent) => void): void;
  emit(event: string, data?: any): PluginEvent;
  once(event: string, handler: (event: PluginEvent) => void): void;
}

interface PluginStorage {
  get(key: string): any;
  set(key: string, value: any): void;
  remove(key: string): void;
  clear(): void;
  keys(): string[];
}

interface PluginUI {
  createElement(tag: string, props?: any, children?: any[]): HTMLElement;
  createButton(text: string, onClick: () => void, props?: any): HTMLButtonElement;
  createInput(type: string, props?: any): HTMLInputElement;
  createSelect(options: Array<{value: string, label: string}>, props?: any): HTMLSelectElement;
  showModal(title: string, content: HTMLElement): void;
  hideModal(): void;
  showNotification(message: string, type: 'info' | 'success' | 'warning' | 'error'): void;
  addMenuItem(label: string, onClick: () => void, parent?: string): void;
  removeMenuItem(label: string): void;
}

interface PluginUtils {
  debounce<T extends (...args: any[]) => any>(func: T, wait: number): T;
  throttle<T extends (...args: any[]) => any>(func: T, limit: number): T;
  uuid(): string;
  formatDate(date: Date): string;
  formatFileSize(bytes: number): string;
  deepClone<T>(obj: T): T;
  isValidUrl(url: string): boolean;
  sanitizeHtml(html: string): string;
}

class PluginSystemService {
  private plugins: Map<string, PluginInstance>;
  private pluginRegistry: Map<string, PluginManifest>;
  private eventBus: PluginEventBus;
  private pluginContext: PluginContext;
  private isInitialized: boolean;
  private loadingPromises: Map<string, Promise<void>>;

  constructor() {
    this.plugins = new Map();
    this.pluginRegistry = new Map();
    this.eventBus = this.createEventBus();
    this.pluginContext = this.createPluginContext();
    this.isInitialized = false;
    this.loadingPromises = new Map();

    this.initialize();
  }

  /**
   * 初始化插件系统
   */
  private async initialize(): Promise<void> {
    try {
      // 注册内置插件
      await this.registerBuiltinPlugins();
      
      // 加载已安装的插件
      await this.loadInstalledPlugins();
      
      this.isInitialized = true;
      console.log('✅ 插件系统初始化成功');
      
    } catch (error) {
      console.error('❌ 插件系统初始化失败:', error);
    }
  }

  /**
   * 注册插件
   */
  async registerPlugin(manifest: PluginManifest): Promise<string> {
    try {
      // 验证插件清单
      this.validatePluginManifest(manifest);
      
      // 检查依赖
      await this.checkDependencies(manifest);
      
      // 注册到注册表
      this.pluginRegistry.set(manifest.id, manifest);
      
      console.log(`✅ 插件已注册: ${manifest.name} v${manifest.version}`);
      
      return manifest.id;
      
    } catch (error) {
      console.error(`❌ 插件注册失败: ${manifest.name}`, error);
      throw error;
    }
  }

  /**
   * 加载插件
   */
  async loadPlugin(pluginId: string): Promise<void> {
    if (this.plugins.has(pluginId)) {
      console.warn(`⚠️ 插件已加载: ${pluginId}`);
      return;
    }

    if (this.loadingPromises.has(pluginId)) {
      return this.loadingPromises.get(pluginId);
    }

    const loadingPromise = this.doLoadPlugin(pluginId);
    this.loadingPromises.set(pluginId, loadingPromise);
    
    try {
      await loadingPromise;
    } finally {
      this.loadingPromises.delete(pluginId);
    }
  }

  /**
   * 实际加载插件
   */
  private async doLoadPlugin(pluginId: string): Promise<void> {
    const manifest = this.pluginRegistry.get(pluginId);
    if (!manifest) {
      throw new Error(`插件未注册: ${pluginId}`);
    }

    const startTime = performance.now();
    
    try {
      // 创建插件实例
      const instance = await this.createPluginInstance(manifest);
      
      // 初始化插件状态
      const state: PluginState = {
        status: 'loading',
        enabled: true,
        initialized: false,
        loadTime: performance.now() - startTime,
      };

      // 创建插件实例对象
      const pluginInstance: PluginInstance = {
        manifest,
        instance,
        state,
        dependencies: new Set(manifest.dependencies ? Object.keys(manifest.dependencies) : []),
        dependents: new Set(),
      };

      // 加载插件代码
      await this.loadPluginCode(pluginInstance);
      
      // 初始化插件
      await this.initializePlugin(pluginInstance);
      
      // 注册到插件映射
      this.plugins.set(pluginId, pluginInstance);
      
      // 更新状态
      pluginInstance.state.status = 'loaded';
      pluginInstance.state.initialized = true;
      
      // 触发插件加载事件
      this.eventBus.emit('plugin-loaded', {
        pluginId,
        manifest,
        loadTime: pluginInstance.state.loadTime,
      });
      
      console.log(`✅ 插件加载成功: ${manifest.name} v${manifest.version}`);
      
    } catch (error) {
      console.error(`❌ 插件加载失败: ${manifest.name}`, error);
      
      // 记录错误状态
      const errorState: PluginState = {
        status: 'error',
        enabled: false,
        initialized: false,
        error: error instanceof Error ? error.message : String(error),
      };
      
      // 创建错误插件实例
      const pluginInstance: PluginInstance = {
        manifest,
        instance: null,
        state: errorState,
        dependencies: new Set(),
        dependents: new Set(),
      };
      
      this.plugins.set(pluginId, pluginInstance);
      
      throw error;
    }
  }

  /**
   * 创建插件实例
   */
  private async createPluginInstance(manifest: PluginManifest): Promise<any> {
    // 动态加载插件代码
    if (manifest.main.startsWith('http')) {
      // 远程插件
      const module = await import(/* @vite-ignore */ manifest.main);
      return new module.default();
    } else {
      // 本地插件
      const module = await import(`../plugins/${manifest.main}`);
      return new module.default();
    }
  }

  /**
   * 加载插件代码
   */
  private async loadPluginCode(pluginInstance: PluginInstance): Promise<void> {
    const { instance, manifest } = pluginInstance;
    
    if (!instance || typeof instance.install !== 'function') {
      throw new Error('插件必须实现install方法');
    }
    
    // 调用插件安装方法
    await instance.install(this.pluginContext);
  }

  /**
   * 初始化插件
   */
  private async initializePlugin(pluginInstance: PluginInstance): Promise<void> {
    const { instance } = pluginInstance;
    
    if (instance && typeof instance.initialize === 'function') {
      await instance.initialize();
    }
  }

  /**
   * 卸载插件
   */
  async unloadPlugin(pluginId: string): Promise<void> {
    const pluginInstance = this.plugins.get(pluginId);
    if (!pluginInstance) {
      console.warn(`⚠️ 插件未加载: ${pluginId}`);
      return;
    }

    try {
      // 调用插件卸载方法
      if (pluginInstance.instance && typeof pluginInstance.instance.uninstall === 'function') {
        await pluginInstance.instance.uninstall();
      }
      
      // 清理插件资源
      this.cleanupPlugin(pluginInstance);
      
      // 从插件映射中移除
      this.plugins.delete(pluginId);
      
      // 触发插件卸载事件
      this.eventBus.emit('plugin-unloaded', {
        pluginId,
        manifest: pluginInstance.manifest,
      });
      
      console.log(`✅ 插件已卸载: ${pluginInstance.manifest.name}`);
      
    } catch (error) {
      console.error(`❌ 插件卸载失败: ${pluginInstance.manifest.name}`, error);
      throw error;
    }
  }

  /**
   * 清理插件资源
   */
  private cleanupPlugin(pluginInstance: PluginInstance): void {
    // 清理事件监听器
    this.eventBus.emit('plugin-cleanup', {
      pluginId: pluginInstance.manifest.id,
    });
    
    // 清理UI元素
    // 这里可以添加清理UI元素的逻辑
    
    // 清理存储
    // 这里可以添加清理插件存储的逻辑
  }

  /**
   * 启用/禁用插件
   */
  async setPluginEnabled(pluginId: string, enabled: boolean): Promise<void> {
    const pluginInstance = this.plugins.get(pluginId);
    if (!pluginInstance) {
      throw new Error(`插件未找到: ${pluginId}`);
    }

    if (pluginInstance.state.enabled === enabled) {
      return;
    }

    try {
      if (enabled) {
        await this.loadPlugin(pluginId);
      } else {
        await this.unloadPlugin(pluginId);
      }
      
      pluginInstance.state.enabled = enabled;
      
      console.log(`✅ 插件状态已更新: ${pluginInstance.manifest.name} - ${enabled ? '启用' : '禁用'}`);
      
    } catch (error) {
      console.error(`❌ 插件状态更新失败: ${pluginInstance.manifest.name}`, error);
      throw error;
    }
  }

  /**
   * 验证插件清单
   */
  private validatePluginManifest(manifest: PluginManifest): void {
    const requiredFields = ['id', 'name', 'version', 'description', 'author', 'main'];
    
    for (const field of requiredFields) {
      if (!manifest[field as keyof PluginManifest]) {
        throw new Error(`插件清单缺少必需字段: ${field}`);
      }
    }
    
    // 验证版本格式
    if (!/^\d+\.\d+\.\d+/.test(manifest.version)) {
      throw new Error('插件版本格式无效，应为 x.y.z 格式');
    }
    
    // 验证ID格式
    if (!/^[a-z][a-z0-9-]*$/.test(manifest.id)) {
      throw new Error('插件ID格式无效，应为小写字母开头，只能包含小写字母、数字和连字符');
    }
  }

  /**
   * 检查插件依赖
   */
  private async checkDependencies(manifest: PluginManifest): Promise<void> {
    if (!manifest.dependencies) {
      return;
    }
    
    for (const [depId, depVersion] of Object.entries(manifest.dependencies)) {
      const depPlugin = this.pluginRegistry.get(depId);
      if (!depPlugin) {
        throw new Error(`插件依赖未找到: ${depId}`);
      }
      
      // 这里可以添加版本兼容性检查
      if (!this.isVersionCompatible(depPlugin.version, depVersion)) {
        throw new Error(`插件依赖版本不兼容: ${depId} (需要 ${depVersion}, 当前 ${depPlugin.version})`);
      }
    }
  }

  /**
   * 检查版本兼容性
   */
  private isVersionCompatible(currentVersion: string, requiredVersion: string): boolean {
    // 简单的版本兼容性检查
    // 实际项目中可以使用semver库进行更精确的检查
    return currentVersion >= requiredVersion;
  }

  /**
   * 注册内置插件
   */
  private async registerBuiltinPlugins(): Promise<void> {
    // 注册一些内置插件
    const builtinPlugins: PluginManifest[] = [
      {
        id: 'core-syntax-highlighting',
        name: '语法高亮',
        version: '1.0.0',
        description: '代码语法高亮插件',
        author: '股票分析大师团队',
        main: 'syntax-highlighting/index.js',
        permissions: [
          { name: 'read-content', description: '读取编辑器内容', required: true, scope: 'read' },
          { name: 'modify-content', description: '修改编辑器内容样式', required: true, scope: 'write' },
        ],
      },
      {
        id: 'core-auto-save',
        name: '自动保存',
        version: '1.0.0',
        description: '自动保存编辑器内容',
        author: '股票分析大师团队',
        main: 'auto-save/index.js',
        permissions: [
          { name: 'read-content', description: '读取编辑器内容', required: true, scope: 'read' },
          { name: 'write-storage', description: '写入本地存储', required: true, scope: 'write' },
        ],
      },
    ];

    for (const plugin of builtinPlugins) {
      await this.registerPlugin(plugin);
    }
  }

  /**
   * 加载已安装的插件
   */
  private async loadInstalledPlugins(): Promise<void> {
    try {
      const installedPlugins = localStorage.getItem('installed-plugins');
      if (installedPlugins) {
        const pluginIds = JSON.parse(installedPlugins);
        
        for (const pluginId of pluginIds) {
          try {
            await this.loadPlugin(pluginId);
          } catch (error) {
            console.error(`❌ 加载已安装插件失败: ${pluginId}`, error);
          }
        }
      }
    } catch (error) {
      console.warn('⚠️ 加载已安装插件失败:', error);
    }
  }

  /**
   * 创建事件总线
   */
  private createEventBus(): PluginEventBus {
    const listeners = new Map<string, Set<(event: PluginEvent) => void>>();
    
    return {
      on(event: string, handler: (event: PluginEvent) => void): void {
        if (!listeners.has(event)) {
          listeners.set(event, new Set());
        }
        listeners.get(event)!.add(handler);
      },
      
      off(event: string, handler: (event: PluginEvent) => void): void {
        const eventListeners = listeners.get(event);
        if (eventListeners) {
          eventListeners.delete(handler);
        }
      },
      
      emit(event: string, data?: any): PluginEvent {
        const pluginEvent: PluginEvent = {
          type: event,
          data,
          source: 'plugin-system',
          timestamp: Date.now(),
          propagationStopped: false,
        };
        
        const eventListeners = listeners.get(event);
        if (eventListeners) {
          for (const handler of eventListeners) {
            if (!pluginEvent.propagationStopped) {
              try {
                handler(pluginEvent);
              } catch (error) {
                console.error(`❌ 插件事件处理失败: ${event}`, error);
              }
            }
          }
        }
        
        return pluginEvent;
      },
      
      once(event: string, handler: (event: PluginEvent) => void): void {
        const onceHandler = (pluginEvent: PluginEvent) => {
          handler(pluginEvent);
          listeners.get(event)?.delete(onceHandler);
        };
        listeners.get(event)?.add(onceHandler) || (() => {
          listeners.set(event, new Set([onceHandler]));
        })();
      },
    };
  }

  /**
   * 创建插件上下文
   */
  private createPluginContext(): PluginContext {
    return {
      editor: null, // 将在编辑器初始化时设置
      config: {}, // 将在配置加载时设置
      events: this.eventBus,
      storage: this.createPluginStorage(),
      ui: this.createPluginUI(),
      utils: this.createPluginUtils(),
    };
  }

  /**
   * 创建插件存储
   */
  private createPluginStorage(): PluginStorage {
    return {
      get(key: string): any {
        try {
          const value = localStorage.getItem(`plugin-${key}`);
          return value ? JSON.parse(value) : undefined;
        } catch (error) {
          console.warn(`⚠️ 读取插件存储失败: ${key}`, error);
          return undefined;
        }
      },
      
      set(key: string, value: any): void {
        try {
          localStorage.setItem(`plugin-${key}`, JSON.stringify(value));
        } catch (error) {
          console.warn(`⚠️ 写入插件存储失败: ${key}`, error);
        }
      },
      
      remove(key: string): void {
        localStorage.removeItem(`plugin-${key}`);
      },
      
      clear(): void {
        const keys = Object.keys(localStorage).filter(key => key.startsWith('plugin-'));
        keys.forEach(key => localStorage.removeItem(key));
      },
      
      keys(): string[] {
        return Object.keys(localStorage)
          .filter(key => key.startsWith('plugin-'))
          .map(key => key.substring(7)); // 移除 'plugin-' 前缀
      },
    };
  }

  /**
   * 创建插件UI
   */
  private createPluginUI(): PluginUI {
    return {
      createElement(tag: string, props?: any, children?: any[]): HTMLElement {
        const element = document.createElement(tag);
        
        if (props) {
          Object.assign(element, props);
        }
        
        if (children) {
          children.forEach(child => {
            if (typeof child === 'string') {
              element.appendChild(document.createTextNode(child));
            } else if (child instanceof HTMLElement) {
              element.appendChild(child);
            }
          });
        }
        
        return element;
      },
      
      createButton(text: string, onClick: () => void, props?: any): HTMLButtonElement {
        const button = document.createElement('button');
        button.textContent = text;
        button.addEventListener('click', onClick);
        
        if (props) {
          Object.assign(button, props);
        }
        
        return button;
      },
      
      createInput(type: string, props?: any): HTMLInputElement {
        const input = document.createElement('input');
        input.type = type;
        
        if (props) {
          Object.assign(input, props);
        }
        
        return input;
      },
      
      createSelect(options: Array<{value: string, label: string}>, props?: any): HTMLSelectElement {
        const select = document.createElement('select');
        
        options.forEach(option => {
          const optionElement = document.createElement('option');
          optionElement.value = option.value;
          optionElement.textContent = option.label;
          select.appendChild(optionElement);
        });
        
        if (props) {
          Object.assign(select, props);
        }
        
        return select;
      },
      
      showModal(title: string, content: HTMLElement): void {
        // 这里可以实现模态框显示逻辑
        console.log('显示模态框:', title, content);
      },
      
      hideModal(): void {
        // 这里可以实现模态框隐藏逻辑
        console.log('隐藏模态框');
      },
      
      showNotification(message: string, type: 'info' | 'success' | 'warning' | 'error'): void {
        // 这里可以实现通知显示逻辑
        console.log(`通知 [${type}]:`, message);
      },
      
      addMenuItem(label: string, onClick: () => void, parent?: string): void {
        // 这里可以实现菜单项添加逻辑
        console.log('添加菜单项:', label, parent);
      },
      
      removeMenuItem(label: string): void {
        // 这里可以实现菜单项移除逻辑
        console.log('移除菜单项:', label);
      },
    };
  }

  /**
   * 创建插件工具
   */
  private createPluginUtils(): PluginUtils {
    return {
      debounce<T extends (...args: any[]) => any>(func: T, wait: number): T {
        let timeout: NodeJS.Timeout;
        return ((...args: any[]) => {
          clearTimeout(timeout);
          timeout = setTimeout(() => func.apply(this, args), wait);
        }) as T;
      },
      
      throttle<T extends (...args: any[]) => any>(func: T, limit: number): T {
        let inThrottle: boolean;
        return ((...args: any[]) => {
          if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
          }
        }) as T;
      },
      
      uuid(): string {
        return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
          const r = Math.random() * 16 | 0;
          const v = c === 'x' ? r : (r & 0x3 | 0x8);
          return v.toString(16);
        });
      },
      
      formatDate(date: Date): string {
        return date.toLocaleDateString('zh-CN', {
          year: 'numeric',
          month: '2-digit',
          day: '2-digit',
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
        });
      },
      
      formatFileSize(bytes: number): string {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
      },
      
      deepClone<T>(obj: T): T {
        return JSON.parse(JSON.stringify(obj));
      },
      
      isValidUrl(url: string): boolean {
        try {
          new URL(url);
          return true;
        } catch {
          return false;
        }
      },
      
      sanitizeHtml(html: string): string {
        const div = document.createElement('div');
        div.textContent = html;
        return div.innerHTML;
      },
    };
  }

  /**
   * 获取已加载的插件列表
   */
  getLoadedPlugins(): PluginInstance[] {
    return Array.from(this.plugins.values());
  }

  /**
   * 获取已注册的插件列表
   */
  getRegisteredPlugins(): PluginManifest[] {
    return Array.from(this.pluginRegistry.values());
  }

  /**
   * 获取插件实例
   */
  getPlugin(pluginId: string): PluginInstance | undefined {
    return this.plugins.get(pluginId);
  }

  /**
   * 获取插件上下文
   */
  getPluginContext(): PluginContext {
    return this.pluginContext;
  }

  /**
   * 设置编辑器实例
   */
  setEditorInstance(editor: any): void {
    this.pluginContext.editor = editor;
  }

  /**
   * 设置配置
   */
  setConfig(config: any): void {
    this.pluginContext.config = config;
  }

  /**
   * 销毁插件系统
   */
  destroy(): void {
    // 卸载所有插件
    const pluginIds = Array.from(this.plugins.keys());
    for (const pluginId of pluginIds) {
      try {
        this.unloadPlugin(pluginId);
      } catch (error) {
        console.error(`❌ 卸载插件失败: ${pluginId}`, error);
      }
    }
    
    this.plugins.clear();
    this.pluginRegistry.clear();
    this.loadingPromises.clear();
    
    console.log('✅ 插件系统已销毁');
  }
}

// 创建单例实例
const pluginSystemService = new PluginSystemService();

export default pluginSystemService;
export {
  PluginSystemService,
  type PluginManifest,
  type PluginInstance,
  type PluginState,
  type PluginContext,
  type PluginEvent,
  type PluginEventBus,
  type PluginStorage,
  type PluginUI,
  type PluginUtils,
};
