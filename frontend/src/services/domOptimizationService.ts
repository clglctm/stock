/**
 * DOM操作优化服务
 * ==================
 * 
 * 功能特性：
 * - DOM操作批处理和调度
 * - 虚拟DOM差异算法
 * - 渲染优化和节流
 * - 内存泄漏检测和清理
 * - DOM查询缓存和优化
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

interface DOMOperation {
  id: string;
  type: 'create' | 'update' | 'delete' | 'move' | 'style' | 'attribute';
  element?: Element;
  target?: Element;
  data?: any;
  priority: 'high' | 'medium' | 'low';
  timestamp: number;
  callback?: () => void;
}

interface BatchConfig {
  maxBatchSize: number;
  batchDelay: number;
  enablePriorityQueue: boolean;
  enableVirtualDOM: boolean;
  enableRAF: boolean;
}

interface DOMStats {
  operationsProcessed: number;
  batchesExecuted: number;
  averageBatchSize: number;
  averageProcessingTime: number;
  cacheHits: number;
  cacheMisses: number;
  memoryLeaksDetected: number;
}

class DOMOptimizationService {
  private config: BatchConfig;
  private operationQueue: DOMOperation[];
  private priorityQueues: {
    high: DOMOperation[];
    medium: DOMOperation[];
    low: DOMOperation[];
  };
  private batchTimer: NodeJS.Timeout | null;
  private isProcessing: boolean;
  private stats: DOMStats;
  private queryCache: Map<string, Element[]>;
  private virtualDOMCache: Map<string, any>;
  private memoryLeakDetector: Map<Element, number>;

  constructor() {
    this.config = {
      maxBatchSize: 100,
      batchDelay: 16, // 约60fps
      enablePriorityQueue: true,
      enableVirtualDOM: true,
      enableRAF: true,
    };

    this.operationQueue = [];
    this.priorityQueues = {
      high: [],
      medium: [],
      low: [],
    };

    this.batchTimer = null;
    this.isProcessing = false;
    this.stats = {
      operationsProcessed: 0,
      batchesExecuted: 0,
      averageBatchSize: 0,
      averageProcessingTime: 0,
      cacheHits: 0,
      cacheMisses: 0,
      memoryLeaksDetected: 0,
    };

    this.queryCache = new Map();
    this.virtualDOMCache = new Map();
    this.memoryLeakDetector = new Map();

    this.startBatchProcessor();
    this.startMemoryLeakDetection();
  }

  /**
   * 添加DOM操作到队列
   */
  addOperation(operation: Omit<DOMOperation, 'id' | 'timestamp'>): string {
    const fullOperation: DOMOperation = {
      ...operation,
      id: this.generateOperationId(),
      timestamp: Date.now(),
    };

    if (this.config.enablePriorityQueue) {
      this.priorityQueues[fullOperation.priority].push(fullOperation);
    } else {
      this.operationQueue.push(fullOperation);
    }

    this.scheduleBatch();
    return fullOperation.id;
  }

  /**
   * 创建元素
   */
  createElement(tagName: string, attributes?: Record<string, any>, content?: string, priority: 'high' | 'medium' | 'low' = 'medium'): Promise<Element> {
    return new Promise((resolve) => {
      this.addOperation({
        type: 'create',
        data: { tagName, attributes, content },
        priority,
        callback: () => {
          const element = document.createElement(tagName);
          
          if (attributes) {
            Object.entries(attributes).forEach(([key, value]) => {
              if (key === 'className') {
                element.className = value;
              } else if (key === 'style' && typeof value === 'object') {
                Object.assign(element.style, value);
              } else {
                element.setAttribute(key, value);
              }
            });
          }
          
          if (content) {
            element.textContent = content;
          }
          
          resolve(element);
        },
      });
    });
  }

  /**
   * 更新元素
   */
  updateElement(element: Element, updates: Record<string, any>, priority: 'high' | 'medium' | 'low' = 'medium'): Promise<void> {
    return new Promise((resolve) => {
      this.addOperation({
        type: 'update',
        element,
        data: updates,
        priority,
        callback: () => {
          this.applyElementUpdates(element, updates);
          resolve();
        },
      });
    });
  }

  /**
   * 删除元素
   */
  removeElement(element: Element, priority: 'high' | 'medium' | 'low' = 'medium'): Promise<void> {
    return new Promise((resolve) => {
      this.addOperation({
        type: 'delete',
        element,
        priority,
        callback: () => {
          if (element.parentNode) {
            element.parentNode.removeChild(element);
          }
          this.trackMemoryLeak(element);
          resolve();
        },
      });
    });
  }

  /**
   * 移动元素
   */
  moveElement(element: Element, newParent: Element, priority: 'high' | 'medium' | 'low' = 'medium'): Promise<void> {
    return new Promise((resolve) => {
      this.addOperation({
        type: 'move',
        element,
        target: newParent,
        priority,
        callback: () => {
          newParent.appendChild(element);
          resolve();
        },
      });
    });
  }

  /**
   * 批量更新样式
   */
  batchUpdateStyles(updates: Array<{ element: Element; styles: Record<string, string> }>, priority: 'high' | 'medium' | 'low' = 'medium'): Promise<void> {
    return new Promise((resolve) => {
      this.addOperation({
        type: 'style',
        data: updates,
        priority,
        callback: () => {
          updates.forEach(({ element, styles }) => {
            Object.assign((element as HTMLElement).style, styles);
          });
          resolve();
        },
      });
    });
  }

  /**
   * 优化的查询选择器
   */
  querySelector(selector: string, context: Document | Element = document): Element[] {
    const cacheKey = `${selector}_${context === document ? 'document' : (context as Element).tagName}`;
    
    // 检查缓存
    if (this.queryCache.has(cacheKey)) {
      this.stats.cacheHits++;
      return this.queryCache.get(cacheKey)!;
    }

    this.stats.cacheMisses++;
    
    try {
      const elements = Array.from(context.querySelectorAll(selector));
      
      // 缓存结果（限制缓存大小）
      if (this.queryCache.size < 100) {
        this.queryCache.set(cacheKey, elements);
      }
      
      return elements;
    } catch (error) {
      console.warn('⚠️ 查询选择器失败:', selector, error);
      return [];
    }
  }

  /**
   * 虚拟DOM差异更新
   */
  virtualDOMUpdate(container: Element, newVirtualDOM: any, oldVirtualDOM?: any): Promise<void> {
    if (!this.config.enableVirtualDOM) {
      return Promise.resolve();
    }

    return new Promise((resolve) => {
      this.addOperation({
        type: 'update',
        element: container,
        data: { newVirtualDOM, oldVirtualDOM },
        priority: 'high',
        callback: () => {
          const patches = this.calculateVirtualDOMPatches(oldVirtualDOM, newVirtualDOM);
          this.applyVirtualDOMPatches(container, patches);
          this.virtualDOMCache.set(container.id || 'default', newVirtualDOM);
          resolve();
        },
      });
    });
  }

  /**
   * 应用元素更新
   */
  private applyElementUpdates(element: Element, updates: Record<string, any>): void {
    Object.entries(updates).forEach(([key, value]) => {
      if (key === 'textContent' || key === 'innerHTML') {
        (element as any)[key] = value;
      } else if (key === 'style' && typeof value === 'object') {
        Object.assign((element as HTMLElement).style, value);
      } else if (key === 'className') {
        element.className = value;
      } else if (key === 'attributes') {
        Object.entries(value).forEach(([attr, attrValue]) => {
          element.setAttribute(attr, String(attrValue));
        });
      } else {
        (element as any)[key] = value;
      }
    });
  }

  /**
   * 计算虚拟DOM差异
   */
  private calculateVirtualDOMPatches(oldDOM: any, newDOM: any): any[] {
    const patches: any[] = [];
    
    if (!oldDOM || !newDOM) {
      return [{ type: 'replace', newElement: newDOM }];
    }

    // 简单的差异算法（实际项目中可以使用更复杂的算法）
    if (oldDOM.type !== newDOM.type) {
      patches.push({ type: 'replace', newElement: newDOM });
    } else {
      // 比较属性
      const attributePatches = this.compareAttributes(oldDOM.props || {}, newDOM.props || {});
      if (attributePatches.length > 0) {
        patches.push({ type: 'attributes', patches: attributePatches });
      }

      // 比较子元素
      const childrenPatches = this.compareChildren(oldDOM.children || [], newDOM.children || []);
      if (childrenPatches.length > 0) {
        patches.push({ type: 'children', patches: childrenPatches });
      }
    }

    return patches;
  }

  /**
   * 比较属性
   */
  private compareAttributes(oldProps: Record<string, any>, newProps: Record<string, any>): any[] {
    const patches: any[] = [];
    
    // 检查新增和修改的属性
    Object.entries(newProps).forEach(([key, value]) => {
      if (oldProps[key] !== value) {
        patches.push({ type: 'set', key, value });
      }
    });

    // 检查删除的属性
    Object.keys(oldProps).forEach(key => {
      if (!(key in newProps)) {
        patches.push({ type: 'remove', key });
      }
    });

    return patches;
  }

  /**
   * 比较子元素
   */
  private compareChildren(oldChildren: any[], newChildren: any[]): any[] {
    const patches: any[] = [];
    const maxLength = Math.max(oldChildren.length, newChildren.length);

    for (let i = 0; i < maxLength; i++) {
      if (i >= oldChildren.length) {
        patches.push({ type: 'add', index: i, child: newChildren[i] });
      } else if (i >= newChildren.length) {
        patches.push({ type: 'remove', index: i });
      } else {
        const childPatches = this.calculateVirtualDOMPatches(oldChildren[i], newChildren[i]);
        if (childPatches.length > 0) {
          patches.push({ type: 'update', index: i, patches: childPatches });
        }
      }
    }

    return patches;
  }

  /**
   * 应用虚拟DOM补丁
   */
  private applyVirtualDOMPatches(container: Element, patches: any[]): void {
    patches.forEach(patch => {
      switch (patch.type) {
        case 'replace':
          container.innerHTML = '';
          this.renderVirtualElement(container, patch.newElement);
          break;
        case 'attributes':
          patch.patches.forEach((attrPatch: any) => {
            if (attrPatch.type === 'set') {
              container.setAttribute(attrPatch.key, attrPatch.value);
            } else if (attrPatch.type === 'remove') {
              container.removeAttribute(attrPatch.key);
            }
          });
          break;
        case 'children':
          patch.patches.forEach((childPatch: any) => {
            this.applyChildPatch(container, childPatch);
          });
          break;
      }
    });
  }

  /**
   * 应用子元素补丁
   */
  private applyChildPatch(container: Element, patch: any): void {
    switch (patch.type) {
      case 'add':
        const newElement = this.renderVirtualElement(document.createElement('div'), patch.child);
        if (container.children[patch.index]) {
          container.insertBefore(newElement, container.children[patch.index]);
        } else {
          container.appendChild(newElement);
        }
        break;
      case 'remove':
        if (container.children[patch.index]) {
          container.removeChild(container.children[patch.index]);
        }
        break;
      case 'update':
        if (container.children[patch.index]) {
          this.applyVirtualDOMPatches(container.children[patch.index], patch.patches);
        }
        break;
    }
  }

  /**
   * 渲染虚拟元素
   */
  private renderVirtualElement(container: Element, virtualElement: any): Element {
    if (typeof virtualElement === 'string') {
      container.textContent = virtualElement;
      return container;
    }

    const element = document.createElement(virtualElement.type);
    
    // 设置属性
    if (virtualElement.props) {
      Object.entries(virtualElement.props).forEach(([key, value]) => {
        if (key === 'className') {
          element.className = value as string;
        } else if (key === 'style' && typeof value === 'object') {
          Object.assign(element.style, value);
        } else {
          element.setAttribute(key, value as string);
        }
      });
    }

    // 渲染子元素
    if (virtualElement.children) {
      virtualElement.children.forEach((child: any) => {
        const childElement = this.renderVirtualElement(document.createElement('div'), child);
        element.appendChild(childElement);
      });
    }

    return element;
  }

  /**
   * 启动批处理器
   */
  private startBatchProcessor(): void {
    this.scheduleBatch();
  }

  /**
   * 调度批处理
   */
  private scheduleBatch(): void {
    if (this.batchTimer) {
      return;
    }

    if (this.config.enableRAF) {
      requestAnimationFrame(() => {
        this.processBatch();
      });
    } else {
      this.batchTimer = setTimeout(() => {
        this.processBatch();
      }, this.config.batchDelay);
    }
  }

  /**
   * 处理批处理
   */
  private processBatch(): void {
    if (this.isProcessing) {
      return;
    }

    this.isProcessing = true;
    const startTime = performance.now();

    try {
      let operationsToProcess: DOMOperation[] = [];

      // 收集操作
      if (this.config.enablePriorityQueue) {
        // 按优先级收集操作
        operationsToProcess = [
          ...this.priorityQueues.high.splice(0, this.config.maxBatchSize),
          ...this.priorityQueues.medium.splice(0, this.config.maxBatchSize - operationsToProcess.length),
          ...this.priorityQueues.low.splice(0, this.config.maxBatchSize - operationsToProcess.length),
        ];
      } else {
        operationsToProcess = this.operationQueue.splice(0, this.config.maxBatchSize);
      }

      if (operationsToProcess.length === 0) {
        this.isProcessing = false;
        return;
      }

      // 执行操作
      operationsToProcess.forEach(operation => {
        try {
          this.executeOperation(operation);
          this.stats.operationsProcessed++;
        } catch (error) {
          console.error('❌ DOM操作执行失败:', operation, error);
        }
      });

      // 更新统计信息
      this.updateStats(operationsToProcess.length, performance.now() - startTime);

      console.log(`✅ 批处理完成: ${operationsToProcess.length}个操作, 耗时: ${(performance.now() - startTime).toFixed(2)}ms`);

    } catch (error) {
      console.error('❌ 批处理失败:', error);
    } finally {
      this.isProcessing = false;
      this.batchTimer = null;

      // 如果还有待处理的操作，继续调度
      if (this.hasPendingOperations()) {
        this.scheduleBatch();
      }
    }
  }

  /**
   * 执行DOM操作
   */
  private executeOperation(operation: DOMOperation): void {
    switch (operation.type) {
      case 'create':
        if (operation.callback) {
          operation.callback();
        }
        break;
      case 'update':
        if (operation.element && operation.callback) {
          operation.callback();
        }
        break;
      case 'delete':
        if (operation.element && operation.callback) {
          operation.callback();
        }
        break;
      case 'move':
        if (operation.element && operation.target && operation.callback) {
          operation.callback();
        }
        break;
      case 'style':
        if (operation.callback) {
          operation.callback();
        }
        break;
      case 'attribute':
        if (operation.element && operation.data && operation.callback) {
          operation.callback();
        }
        break;
    }
  }

  /**
   * 检查是否有待处理的操作
   */
  private hasPendingOperations(): boolean {
    if (this.config.enablePriorityQueue) {
      return this.priorityQueues.high.length > 0 ||
             this.priorityQueues.medium.length > 0 ||
             this.priorityQueues.low.length > 0;
    } else {
      return this.operationQueue.length > 0;
    }
  }

  /**
   * 启动内存泄漏检测
   */
  private startMemoryLeakDetection(): void {
    setInterval(() => {
      this.detectMemoryLeaks();
    }, 30000); // 每30秒检测一次
  }

  /**
   * 检测内存泄漏
   */
  private detectMemoryLeaks(): void {
    const now = Date.now();
    const leakThreshold = 300000; // 5分钟

    for (const [element, timestamp] of this.memoryLeakDetector) {
      if (now - timestamp > leakThreshold) {
        console.warn('⚠️ 检测到潜在的内存泄漏:', element);
        this.stats.memoryLeaksDetected++;
        
        // 清理引用
        this.memoryLeakDetector.delete(element);
      }
    }
  }

  /**
   * 跟踪内存泄漏
   */
  private trackMemoryLeak(element: Element): void {
    this.memoryLeakDetector.set(element, Date.now());
  }

  /**
   * 生成操作ID
   */
  private generateOperationId(): string {
    return `op_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 更新统计信息
   */
  private updateStats(batchSize: number, processingTime: number): void {
    this.stats.batchesExecuted++;
    
    const totalBatches = this.stats.batchesExecuted;
    this.stats.averageBatchSize = (this.stats.averageBatchSize * (totalBatches - 1) + batchSize) / totalBatches;
    this.stats.averageProcessingTime = (this.stats.averageProcessingTime * (totalBatches - 1) + processingTime) / totalBatches;
  }

  /**
   * 获取统计信息
   */
  getStats(): DOMStats {
    return { ...this.stats };
  }

  /**
   * 获取配置
   */
  getConfig(): BatchConfig {
    return { ...this.config };
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<BatchConfig>): void {
    this.config = { ...this.config, ...newConfig };
    console.log('✅ DOM优化配置已更新:', this.config);
  }

  /**
   * 清空缓存
   */
  clearCache(): void {
    this.queryCache.clear();
    this.virtualDOMCache.clear();
    console.log('✅ DOM缓存已清空');
  }

  /**
   * 销毁服务
   */
  destroy(): void {
    if (this.batchTimer) {
      clearTimeout(this.batchTimer);
      this.batchTimer = null;
    }

    this.operationQueue = [];
    this.priorityQueues = { high: [], medium: [], low: [] };
    this.queryCache.clear();
    this.virtualDOMCache.clear();
    this.memoryLeakDetector.clear();

    console.log('✅ DOM优化服务已销毁');
  }
}

// 创建单例实例
const domOptimizationService = new DOMOptimizationService();

export default domOptimizationService;
export { DOMOptimizationService, type DOMOperation, type BatchConfig, type DOMStats };
