/**
 * 页面类型检测服务
 * ==================
 * 
 * 功能特性：
 * - 智能页面类型识别
 * - URL参数和路径分析
 * - DOM结构特征检测
 * - 父页面信息分析
 * - 配置缓存和持久化
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { PageType, EditorConfig } from '../types/editor';
import editorConfigService from './editorConfigService';

interface PageDetectionResult {
  pageType: PageType;
  confidence: number;
  detectionMethod: string;
  details: {
    urlParams?: Record<string, string>;
    parentUrl?: string;
    domFeatures?: string[];
    pathSegments?: string[];
  };
}

interface DetectionCache {
  [key: string]: {
    result: PageDetectionResult;
    timestamp: number;
    ttl: number;
  };
}

class PageTypeDetectionService {
  private detectionCache: DetectionCache;
  private detectionHistory: PageDetectionResult[];
  private isInitialized: boolean;
  private cacheTTL: number;

  // 页面特征映射
  private pageFeatures: Record<PageType, {
    urlPatterns: RegExp[];
    domSelectors: string[];
    keywords: string[];
    parentUrlPatterns: RegExp[];
  }>;

  constructor() {
    this.detectionCache = {};
    this.detectionHistory = [];
    this.isInitialized = false;
    this.cacheTTL = 5 * 60 * 1000; // 5分钟缓存

    // 初始化页面特征映射
    this.pageFeatures = {
      'technical-analysis': {
        urlPatterns: [
          /technical-analysis/i,
          /technical/i,
          /indicators/i,
          /rsi|macd|kdj|bollinger/i
        ],
        domSelectors: [
          '.technical-analysis-page',
          '[data-page-type="technical-analysis"]',
          '.indicators-section',
          '.chart-area'
        ],
        keywords: [
          'technical',
          'indicators',
          'rsi',
          'macd',
          'kdj',
          'bollinger',
          'analysis'
        ],
        parentUrlPatterns: [
          /technical-analysis/i,
          /TechnicalAnalysis/i
        ]
      },
      'hot-stocks': {
        urlPatterns: [
          /hot-stocks/i,
          /hot/i,
          /popular/i,
          /trending/i
        ],
        domSelectors: [
          '.hot-stocks-page',
          '[data-page-type="hot-stocks"]',
          '.hot-stocks-container',
          '.popular-stocks'
        ],
        keywords: [
          'hot',
          'popular',
          'trending',
          'stocks',
          'market'
        ],
        parentUrlPatterns: [
          /hot-stocks/i,
          /HotStocks/i
        ]
      },
      'industry-analysis': {
        urlPatterns: [
          /industry/i,
          /sector/i,
          /recommendation/i
        ],
        domSelectors: [
          '.industry-analysis-page',
          '[data-page-type="industry-analysis"]',
          '.industry-container',
          '.sector-analysis'
        ],
        keywords: [
          'industry',
          'sector',
          'recommendation',
          'analysis'
        ],
        parentUrlPatterns: [
          /industry/i,
          /sector/i
        ]
      },
      'trend-analysis': {
        urlPatterns: [
          /trend/i,
          /market-trend/i,
          /market/i
        ],
        domSelectors: [
          '.trend-analysis-page',
          '[data-page-type="trend-analysis"]',
          '.market-trend',
          '.trend-container'
        ],
        keywords: [
          'trend',
          'market',
          'analysis',
          'index'
        ],
        parentUrlPatterns: [
          /trend/i,
          /market/i
        ]
      },
      'default': {
        urlPatterns: [],
        domSelectors: [],
        keywords: [],
        parentUrlPatterns: []
      }
    };

    // 延迟初始化：避免首页加载时不必要的初始化
    // this.initialize();
  }

  /**
   * 初始化检测服务（延迟加载）
   */
  private async initialize(): Promise<void> {
    if (this.isInitialized) {
      return; // 避免重复初始化
    }
    
    try {
      // 加载历史检测记录
      await this.loadDetectionHistory();
      
      this.isInitialized = true;
      console.log('✅ 页面类型检测服务初始化成功');
      
    } catch (error) {
      console.error('❌ 页面类型检测服务初始化失败:', error);
      throw error;
    }
  }

  /**
   * 检测页面类型
   */
  async detectPageType(): Promise<PageDetectionResult> {
    // 首次调用时自动初始化
    if (!this.isInitialized) {
      await this.initialize();
    }
    
    const startTime = performance.now();
    
    try {
      // 检查缓存
      const cacheKey = this.generateCacheKey();
      const cachedResult = this.getCachedResult(cacheKey);
      if (cachedResult) {
        console.log('✅ 使用缓存的页面类型检测结果:', cachedResult.pageType);
        return cachedResult;
      }

      // 执行检测
      const result = await this.performDetection();
      
      // 缓存结果
      this.cacheResult(cacheKey, result);
      
      // 记录历史
      this.recordDetection(result);
      
      const detectionTime = performance.now() - startTime;
      console.log('✅ 页面类型检测完成:', {
        pageType: result.pageType,
        confidence: result.confidence,
        method: result.detectionMethod,
        time: detectionTime
      });
      
      return result;
      
    } catch (error) {
      console.error('❌ 页面类型检测失败:', error);
      
      // 返回默认结果
      return {
        pageType: 'default',
        confidence: 0,
        detectionMethod: 'fallback',
        details: {}
      };
    }
  }

  /**
   * 执行页面类型检测
   */
  private async performDetection(): Promise<PageDetectionResult> {
    const detectionMethods = [
      this.detectByUrlParams,
      this.detectByParentUrl,
      this.detectByDOMFeatures,
      this.detectByPathSegments
    ];

    const results: PageDetectionResult[] = [];

    // 执行所有检测方法
    for (const method of detectionMethods) {
      try {
        const result = await method.call(this);
        if (result && result.confidence > 0) {
          results.push(result);
        }
      } catch (error) {
        console.warn('检测方法执行失败:', error);
      }
    }

    // 合并检测结果
    return this.mergeDetectionResults(results);
  }

  /**
   * 通过URL参数检测
   */
  private async detectByUrlParams(): Promise<PageDetectionResult | null> {
    try {
      const urlParams = new URLSearchParams(window.location.search);
      const pageType = urlParams.get('page_type') as PageType;
      
      if (pageType && this.isValidPageType(pageType)) {
        return {
          pageType,
          confidence: 1.0,
          detectionMethod: 'url-params',
          details: {
            urlParams: Object.fromEntries(urlParams.entries())
          }
        };
      }
      
      return null;
    } catch (error) {
      console.warn('URL参数检测失败:', error);
      return null;
    }
  }

  /**
   * 通过父页面URL检测
   */
  private async detectByParentUrl(): Promise<PageDetectionResult | null> {
    try {
      if (!window.parent || window.parent === window) {
        return null;
      }

      const parentUrl = window.parent.location.href;
      
      for (const [pageType, features] of Object.entries(this.pageFeatures)) {
        if (pageType === 'default') continue;
        
        for (const pattern of features.parentUrlPatterns) {
          if (pattern.test(parentUrl)) {
            return {
              pageType: pageType as PageType,
              confidence: 0.8,
              detectionMethod: 'parent-url',
              details: {
                parentUrl: parentUrl
              }
            };
          }
        }
      }
      
      return null;
    } catch (error) {
      console.warn('父页面URL检测失败:', error);
      return null;
    }
  }

  /**
   * 通过DOM特征检测
   */
  private async detectByDOMFeatures(): Promise<PageDetectionResult | null> {
    try {
      const bestMatch = { pageType: 'default' as PageType, score: 0 };
      
      for (const [pageType, features] of Object.entries(this.pageFeatures)) {
        if (pageType === 'default') continue;
        
        let score = 0;
        const matchedSelectors: string[] = [];
        
        // 检查DOM选择器
        for (const selector of features.domSelectors) {
          if (document.querySelector(selector)) {
            score += 0.3;
            matchedSelectors.push(selector);
          }
        }
        
        // 检查关键词
        const bodyText = document.body.textContent?.toLowerCase() || '';
        for (const keyword of features.keywords) {
          if (bodyText.includes(keyword.toLowerCase())) {
            score += 0.1;
          }
        }
        
        if (score > bestMatch.score) {
          bestMatch.pageType = pageType as PageType;
          bestMatch.score = score;
        }
      }
      
      if (bestMatch.score > 0) {
        return {
          pageType: bestMatch.pageType,
          confidence: Math.min(bestMatch.score, 0.7),
          detectionMethod: 'dom-features',
          details: {
            domFeatures: []
          }
        };
      }
      
      return null;
    } catch (error) {
      console.warn('DOM特征检测失败:', error);
      return null;
    }
  }

  /**
   * 通过路径段检测
   */
  private async detectByPathSegments(): Promise<PageDetectionResult | null> {
    try {
      const pathname = window.location.pathname;
      const pathSegments = pathname.split('/').filter(segment => segment);
      
      for (const [pageType, features] of Object.entries(this.pageFeatures)) {
        if (pageType === 'default') continue;
        
        for (const pattern of features.urlPatterns) {
          if (pathSegments.some(segment => pattern.test(segment))) {
            return {
              pageType: pageType as PageType,
              confidence: 0.6,
              detectionMethod: 'path-segments',
              details: {
                pathSegments: pathSegments
              }
            };
          }
        }
      }
      
      return null;
    } catch (error) {
      console.warn('路径段检测失败:', error);
      return null;
    }
  }

  /**
   * 合并检测结果
   */
  private mergeDetectionResults(results: PageDetectionResult[]): PageDetectionResult {
    if (results.length === 0) {
      return {
        pageType: 'default',
        confidence: 0,
        detectionMethod: 'none',
        details: {}
      };
    }

    // 按置信度排序
    results.sort((a, b) => b.confidence - a.confidence);
    
    const bestResult = results[0];
    
    // 如果最高置信度结果置信度很高，直接返回
    if (bestResult.confidence >= 0.8) {
      return bestResult;
    }
    
    // 否则尝试合并多个结果
    const pageTypeScores: Record<PageType, number> = {
      'technical-analysis': 0,
      'hot-stocks': 0,
      'industry-analysis': 0,
      'trend-analysis': 0,
      'default': 0,
    };
    
    results.forEach(result => {
      if (!pageTypeScores[result.pageType]) {
        pageTypeScores[result.pageType] = 0;
      }
      pageTypeScores[result.pageType] += result.confidence;
    });
    
    const bestPageType = Object.entries(pageTypeScores)
      .sort(([, a], [, b]) => b - a)[0][0] as PageType;
    
    const totalConfidence = Math.min(
      pageTypeScores[bestPageType] / results.length,
      0.9
    );
    
    return {
      pageType: bestPageType,
      confidence: totalConfidence,
      detectionMethod: 'merged',
      details: {
        mergedResults: results.length,
        individualResults: results
      } as any
    };
  }

  /**
   * 验证页面类型
   */
  private isValidPageType(pageType: string): pageType is PageType {
    return ['technical-analysis', 'hot-stocks', 'industry-analysis', 'trend-analysis', 'default'].includes(pageType);
  }

  /**
   * 获取页面配置
   */
  async getPageConfig(pageType?: PageType): Promise<EditorConfig> {
    const detectedType = pageType || (await this.detectPageType()).pageType;
    return editorConfigService.getPageConfig(detectedType);
  }

  /**
   * 更新页面配置
   */
  async updatePageConfig(pageType: PageType, config: Partial<EditorConfig>): Promise<void> {
    const currentConfig = editorConfigService.getPageConfig(pageType);
    const updatedConfig = { ...currentConfig, ...config };
    
    await editorConfigService.updateConfig(updatedConfig);
    
    console.log('✅ 页面配置已更新:', pageType);
  }

  /**
   * 生成缓存键
   */
  private generateCacheKey(): string {
    const url = window.location.href;
    const timestamp = Math.floor(Date.now() / this.cacheTTL);
    return `${url}-${timestamp}`;
  }

  /**
   * 获取缓存结果
   */
  private getCachedResult(cacheKey: string): PageDetectionResult | null {
    const cached = this.detectionCache[cacheKey];
    if (cached && Date.now() - cached.timestamp < cached.ttl) {
      return cached.result;
    }
    return null;
  }

  /**
   * 缓存结果
   */
  private cacheResult(cacheKey: string, result: PageDetectionResult): void {
    this.detectionCache[cacheKey] = {
      result,
      timestamp: Date.now(),
      ttl: this.cacheTTL
    };
  }

  /**
   * 记录检测历史
   */
  private recordDetection(result: PageDetectionResult): void {
    this.detectionHistory.push(result);
    
    // 保持历史记录在合理范围内
    if (this.detectionHistory.length > 100) {
      this.detectionHistory = this.detectionHistory.slice(-50);
    }
  }

  /**
   * 加载检测历史
   */
  private async loadDetectionHistory(): Promise<void> {
    try {
      const history = localStorage.getItem('page-detection-history');
      if (history) {
        this.detectionHistory = JSON.parse(history);
        console.log('✅ 已加载页面检测历史');
      }
    } catch (error) {
      console.warn('⚠️ 加载检测历史失败:', error);
    }
  }

  /**
   * 保存检测历史
   */
  private async saveDetectionHistory(): Promise<void> {
    try {
      localStorage.setItem('page-detection-history', JSON.stringify(this.detectionHistory));
    } catch (error) {
      console.warn('⚠️ 保存检测历史失败:', error);
    }
  }

  /**
   * 获取检测历史
   */
  getDetectionHistory(): PageDetectionResult[] {
    return [...this.detectionHistory];
  }

  /**
   * 清除缓存
   */
  clearCache(): void {
    this.detectionCache = {};
    console.log('✅ 检测缓存已清除');
  }

  /**
   * 销毁服务
   */
  async destroy(): Promise<void> {
    await this.saveDetectionHistory();
    this.clearCache();
    this.detectionHistory = [];
    this.isInitialized = false;
    console.log('✅ 页面类型检测服务已销毁');
  }
}

// 创建单例实例
const pageTypeDetectionService = new PageTypeDetectionService();

export default pageTypeDetectionService;
export { PageTypeDetectionService };
