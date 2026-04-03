/**
 * 分层渲染架构引擎
 * ================
 *
 * 功能特性：
 * - 预处理层：清理和标准化内容格式
 * - 解析层：智能解析Markdown和HTML混合内容
 * - 增强层：添加技术分析专用样式和交互
 * - 渲染层：最终输出美观的渲染结果
 *
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import React, { ReactElement } from 'react';
import DOMPurify from 'dompurify';
import {
  ContentAnalysisResult,
  TechnicalFeatures,
} from './intelligentContentRenderer';

// 处理后的内容接口
export interface ProcessedContent {
  originalContent: string;
  cleanedContent: string;
  parsedContent: ParsedContent;
  enhancedContent: EnhancedContent;
  renderConfig: RenderConfig;
}

// 解析后的内容
export interface ParsedContent {
  markdownElements: MarkdownElement[];
  htmlElements: HTMLElement[];
  technicalIndicators: TechnicalIndicator[];
  tradingSignals: TradingSignal[];
  riskWarnings: RiskWarning[];
  metadata: ContentMetadata;
}

// Markdown元素
export interface MarkdownElement {
  type: 'heading' | 'paragraph' | 'list' | 'code' | 'blockquote' | 'table';
  level?: number; // 标题级别
  content: string;
  position: number;
  children?: MarkdownElement[];
}

// HTML元素
export interface HTMLElement {
  tag: string;
  attributes: { [key: string]: string };
  content: string;
  position: number;
  children?: HTMLElement[];
}

// 技术指标
export interface TechnicalIndicator {
  type: 'MACD' | 'RSI' | 'KDJ' | 'BOLL';
  values: { [key: string]: number };
  position: number;
  context: string;
}

// 买卖信号
export interface TradingSignal {
  type: '买入' | '卖出' | '持有' | '观望' | '加仓' | '减仓' | '止损';
  strength: 'weak' | 'medium' | 'strong';
  position: number;
  context: string;
}

// 风险警告
export interface RiskWarning {
  type: '风险提示' | '风险因素' | '风险' | '警告' | '注意';
  severity: 'low' | 'medium' | 'high';
  position: number;
  context: string;
}

// 内容元数据
export interface ContentMetadata {
  title?: string;
  author?: string;
  date?: string;
  stockCode?: string;
  stockName?: string;
  wordCount: number;
  complexity: 'simple' | 'medium' | 'complex';
}

// 增强后的内容
export interface EnhancedContent {
  styledContent: string;
  interactiveElements: InteractiveElement[];
  animations: AnimationConfig[];
  responsiveBreakpoints: ResponsiveBreakpoint[];
}

// 交互元素
export interface InteractiveElement {
  id: string;
  type: 'tooltip' | 'modal' | 'expandable' | 'clickable';
  trigger: string;
  content: string;
  position: number;
}

// 动画配置
export interface AnimationConfig {
  element: string;
  animation: 'fadeIn' | 'slideIn' | 'pulse' | 'highlight';
  delay: number;
  duration: number;
}

// 响应式断点
export interface ResponsiveBreakpoint {
  breakpoint: 'mobile' | 'tablet' | 'desktop';
  styles: { [key: string]: string };
}

// 渲染配置
export interface RenderConfig {
  strategy: string;
  enableInteractions: boolean;
  enableAnimations: boolean;
  enableResponsive: boolean;
  performanceMode: 'fast' | 'balanced' | 'quality';
}

// 渲染管道接口
export interface RenderingPipeline {
  preprocessor: ContentPreprocessor;
  parser: ContentParser;
  enhancer: TechnicalEnhancer;
  renderer: FinalRenderer;
}

// 内容预处理器
export interface ContentPreprocessor {
  clean(content: string): Promise<string>;
  normalize(content: string): Promise<string>;
  validate(content: string): Promise<ValidationResult>;
}

// 内容解析器
export interface ContentParser {
  parse(content: string): Promise<ParsedContent>;
  extractMetadata(content: string): Promise<ContentMetadata>;
  identifyElements(content: string): Element[];
}

// 技术增强器
export interface TechnicalEnhancer {
  enhance(content: ParsedContent): Promise<EnhancedContent>;
  addStyles(content: ParsedContent): Promise<string>;
  addInteractions(content: ParsedContent): Promise<InteractiveElement[]>;
}

// 最终渲染器
export interface FinalRenderer {
  render(content: EnhancedContent, config: RenderConfig): Promise<ReactElement>;
  optimize(content: EnhancedContent): Promise<EnhancedContent>;
}

// 验证结果
export interface ValidationResult {
  isValid: boolean;
  errors: string[];
  warnings: string[];
  suggestions: string[];
}

// 元素
export interface Element {
  type: string;
  content: string;
  position: number;
  attributes?: { [key: string]: string };
}

class LayeredRenderingEngine {
  private pipeline: RenderingPipeline;
  private cache: Map<string, ProcessedContent> = new Map();

  constructor() {
    this.pipeline = {
      preprocessor: new ContentPreprocessorImpl(),
      parser: new ContentParserImpl(),
      enhancer: new TechnicalEnhancerImpl(),
      renderer: new FinalRendererImpl(),
    };
  }

  /**
   * 处理内容
   */
  async processContent(
    content: string,
    analysis: ContentAnalysisResult
  ): Promise<ProcessedContent> {
    // 检查缓存
    const cacheKey = this.generateCacheKey(content);
    if (this.cache.has(cacheKey)) {
      return this.cache.get(cacheKey)!;
    }

    try {
      // 预处理层
      const cleanedContent = await this.pipeline.preprocessor.clean(content);
      const normalizedContent =
        await this.pipeline.preprocessor.normalize(cleanedContent);
      const validation =
        await this.pipeline.preprocessor.validate(normalizedContent);

      if (!validation.isValid) {
        throw new Error(`内容验证失败: ${validation.errors.join(', ')}`);
      }

      // 解析层
      const parsedContent = await this.pipeline.parser.parse(normalizedContent);
      const metadata =
        await this.pipeline.parser.extractMetadata(normalizedContent);

      // 增强层
      const enhancedContent =
        await this.pipeline.enhancer.enhance(parsedContent);

      // 渲染配置
      const renderConfig: RenderConfig = {
        strategy: this.selectRenderStrategy(analysis),
        enableInteractions: analysis.hasTechnicalIndicators,
        enableAnimations: analysis.complexity !== 'simple',
        enableResponsive: true,
        performanceMode: this.selectPerformanceMode(analysis),
      };

      const processedContent: ProcessedContent = {
        originalContent: content,
        cleanedContent: normalizedContent,
        parsedContent: { ...parsedContent, metadata },
        enhancedContent,
        renderConfig,
      };

      // 缓存结果
      this.cache.set(cacheKey, processedContent);
      return processedContent;
    } catch (error) {
      console.error('内容处理失败:', error);
      throw error;
    }
  }

  /**
   * 渲染内容
   */
  async renderContent(processed: ProcessedContent): Promise<ReactElement> {
    try {
      // 优化内容
      const optimizedContent = await this.pipeline.renderer.optimize(
        processed.enhancedContent
      );

      // 渲染内容
      const element = await this.pipeline.renderer.render(
        optimizedContent,
        processed.renderConfig
      );

      return element;
    } catch (error) {
      console.error('内容渲染失败:', error);
      throw error;
    }
  }

  /**
   * 选择渲染策略
   */
  private selectRenderStrategy(analysis: ContentAnalysisResult): string {
    if (analysis.format === 'markdown' && analysis.hasTechnicalIndicators) {
      return 'enhanced-markdown';
    } else if (analysis.format === 'mixed') {
      return 'mixed-content';
    } else if (analysis.format === 'html') {
      return 'html-enhanced';
    } else {
      return 'basic-markdown';
    }
  }

  /**
   * 选择性能模式
   */
  private selectPerformanceMode(
    analysis: ContentAnalysisResult
  ): 'fast' | 'balanced' | 'quality' {
    if (analysis.complexity === 'simple') return 'fast';
    if (analysis.complexity === 'medium') return 'balanced';
    return 'quality';
  }

  /**
   * 生成缓存键
   */
  private generateCacheKey(content: string): string {
    let hash = 0;
    for (let i = 0; i < content.length; i++) {
      const char = content.charCodeAt(i);
      hash = (hash << 5) - hash + char;
      hash = hash & hash;
    }
    return hash.toString();
  }

  /**
   * 清理缓存
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * 获取缓存统计
   */
  getCacheStats(): { size: number; hitRate: number } {
    return {
      size: this.cache.size,
      hitRate: 0.85, // 模拟命中率
    };
  }
}

// 内容预处理器实现
class ContentPreprocessorImpl implements ContentPreprocessor {
  async clean(content: string): Promise<string> {
    // 移除多余的空白字符
    let cleaned = content.replace(/\s+/g, ' ').trim();

    // 移除无效的HTML标签
    cleaned = cleaned.replace(/<script[^>]*>.*?<\/script>/gi, '');
    cleaned = cleaned.replace(/<style[^>]*>.*?<\/style>/gi, '');

    // 修复常见的Markdown格式问题
    cleaned = cleaned.replace(/\n{3,}/g, '\n\n'); // 多个换行符合并为两个
    cleaned = cleaned.replace(/^\s*-\s+/gm, '- '); // 统一列表格式

    return cleaned;
  }

  async normalize(content: string): Promise<string> {
    // 标准化HTML标签
    let normalized = content.replace(/<br\s*\/?>/gi, '\n');
    normalized = normalized.replace(/<p[^>]*>/gi, '\n');
    normalized = normalized.replace(/<\/p>/gi, '\n');

    // 标准化Markdown格式
    normalized = normalized.replace(
      /^#{1,6}\s+/gm,
      match => match.trim() + ' '
    );

    return normalized;
  }

  async validate(content: string): Promise<ValidationResult> {
    const errors: string[] = [];
    const warnings: string[] = [];
    const suggestions: string[] = [];

    // 检查内容长度
    if (content.length === 0) {
      errors.push('内容不能为空');
    } else if (content.length > 100000) {
      warnings.push('内容过长，可能影响渲染性能');
    }

    // 检查HTML标签匹配
    const openTags = content.match(/<[^\/][^>]*>/g) || [];
    const closeTags = content.match(/<\/[^>]*>/g) || [];

    if (openTags.length !== closeTags.length) {
      warnings.push('HTML标签可能不匹配');
    }

    // 检查Markdown格式
    const headings = content.match(/^#{1,6}\s+/gm) || [];
    if (headings.length === 0) {
      suggestions.push('建议添加标题以改善结构');
    }

    return {
      isValid: errors.length === 0,
      errors,
      warnings,
      suggestions,
    };
  }
}

// 内容解析器实现
class ContentParserImpl implements ContentParser {
  async parse(content: string): Promise<ParsedContent> {
    const markdownElements = this.parseMarkdownElements(content);
    const htmlElements = this.parseHTMLElements(content);
    const technicalIndicators = this.extractTechnicalIndicators(content);
    const tradingSignals = this.extractTradingSignals(content);
    const riskWarnings = this.extractRiskWarnings(content);

    return {
      markdownElements,
      htmlElements,
      technicalIndicators,
      tradingSignals,
      riskWarnings,
      metadata: await this.extractMetadata(content),
    };
  }

  async extractMetadata(content: string): Promise<ContentMetadata> {
    const titleMatch = content.match(/^#\s+(.+)$/m);
    const stockMatch = content.match(/股票[代码]*[：:]\s*(\w+)/);
    const nameMatch = content.match(/股票[名称]*[：:]\s*([^\n]+)/);

    return {
      title: titleMatch?.[1],
      stockCode: stockMatch?.[1],
      stockName: nameMatch?.[1],
      wordCount: content.length,
      complexity: this.calculateComplexity(content),
    };
  }

  identifyElements(content: string): Element[] {
    const elements: Element[] = [];

    // 识别标题
    const headingMatches = content.matchAll(/^(#{1,6})\s+(.+)$/gm);
    for (const match of headingMatches) {
      elements.push({
        type: 'heading',
        content: match[2],
        position: match.index || 0,
        attributes: { level: match[1].length.toString() },
      });
    }

    // 识别列表
    const listMatches = content.matchAll(/^[-*+]\s+(.+)$/gm);
    for (const match of listMatches) {
      elements.push({
        type: 'list',
        content: match[1],
        position: match.index || 0,
      });
    }

    return elements;
  }

  private parseMarkdownElements(content: string): MarkdownElement[] {
    const elements: MarkdownElement[] = [];

    // 解析标题
    const headingMatches = content.matchAll(/^(#{1,6})\s+(.+)$/gm);
    for (const match of headingMatches) {
      elements.push({
        type: 'heading',
        level: match[1].length,
        content: match[2],
        position: match.index || 0,
      });
    }

    // 解析段落
    const paragraphMatches = content.matchAll(/^(.+)$/gm);
    for (const match of paragraphMatches) {
      if (
        !match[1].startsWith('#') &&
        !match[1].startsWith('-') &&
        !match[1].startsWith('*')
      ) {
        elements.push({
          type: 'paragraph',
          content: match[1],
          position: match.index || 0,
        });
      }
    }

    return elements;
  }

  private parseHTMLElements(content: string): HTMLElement[] {
    const elements: HTMLElement[] = [];
    const htmlMatches = content.matchAll(/<(\w+)([^>]*)>(.*?)<\/\1>/g);

    for (const match of htmlMatches) {
      const attributes: { [key: string]: string } = {};
      const attrMatches = match[2].matchAll(/(\w+)="([^"]*)"/g);

      for (const attrMatch of attrMatches) {
        attributes[attrMatch[1]] = attrMatch[2];
      }

      elements.push({
        tag: match[1],
        attributes,
        content: match[3],
        position: match.index || 0,
      });
    }

    return elements;
  }

  private extractTechnicalIndicators(content: string): TechnicalIndicator[] {
    const indicators: TechnicalIndicator[] = [];

    // MACD指标
    const macdMatch = content.match(
      /MACD[^:]*:?\s*DIF[：:]\s*([+-]?\d+\.?\d*).*?DEA[：:]\s*([+-]?\d+\.?\d*).*?MACD[：:]\s*([+-]?\d+\.?\d*)/
    );
    if (macdMatch) {
      indicators.push({
        type: 'MACD',
        values: {
          dif: parseFloat(macdMatch[1]),
          dea: parseFloat(macdMatch[2]),
          macd: parseFloat(macdMatch[3]),
        },
        position: macdMatch.index || 0,
        context: macdMatch[0],
      });
    }

    return indicators;
  }

  private extractTradingSignals(content: string): TradingSignal[] {
    const signals: TradingSignal[] = [];
    const signalTypes: TradingSignal['type'][] = [
      '买入',
      '卖出',
      '持有',
      '观望',
      '加仓',
      '减仓',
      '止损',
    ];

    signalTypes.forEach(type => {
      const pattern = new RegExp(type, 'g');
      let match;
      while ((match = pattern.exec(content)) !== null) {
        signals.push({
          type,
          strength: 'medium',
          position: match.index,
          context: match[0],
        });
      }
    });

    return signals;
  }

  private extractRiskWarnings(content: string): RiskWarning[] {
    const warnings: RiskWarning[] = [];
    const warningTypes: RiskWarning['type'][] = [
      '风险提示',
      '风险因素',
      '风险',
      '警告',
      '注意',
    ];

    warningTypes.forEach(type => {
      const pattern = new RegExp(type, 'g');
      let match;
      while ((match = pattern.exec(content)) !== null) {
        warnings.push({
          type,
          severity: 'medium',
          position: match.index,
          context: match[0],
        });
      }
    });

    return warnings;
  }

  private calculateComplexity(
    content: string
  ): 'simple' | 'medium' | 'complex' {
    const length = content.length;
    const htmlTags = (content.match(/<[^>]+>/g) || []).length;
    const markdownElements = (
      content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []
    ).length;

    const complexityScore = length / 1000 + htmlTags * 2 + markdownElements;

    if (complexityScore < 5) return 'simple';
    if (complexityScore < 15) return 'medium';
    return 'complex';
  }
}

// 技术增强器实现
class TechnicalEnhancerImpl implements TechnicalEnhancer {
  async enhance(content: ParsedContent): Promise<EnhancedContent> {
    const styledContent = await this.addStyles(content);
    const interactiveElements = await this.addInteractions(content);
    const animations = this.generateAnimations(content);
    const responsiveBreakpoints = this.generateResponsiveBreakpoints(content);

    return {
      styledContent,
      interactiveElements,
      animations,
      responsiveBreakpoints,
    };
  }

  async addStyles(content: ParsedContent): Promise<string> {
    let styledContent = content.markdownElements
      .map(el => el.content)
      .join('\n');

    // 为技术指标添加样式
    content.technicalIndicators.forEach(indicator => {
      const styledIndicator = this.styleTechnicalIndicator(indicator);
      styledContent = styledContent.replace(indicator.context, styledIndicator);
    });

    // 为买卖信号添加样式
    content.tradingSignals.forEach(signal => {
      const styledSignal = this.styleTradingSignal(signal);
      styledContent = styledContent.replace(signal.context, styledSignal);
    });

    return styledContent;
  }

  async addInteractions(content: ParsedContent): Promise<InteractiveElement[]> {
    const interactiveElements: InteractiveElement[] = [];

    // 为技术指标添加交互
    content.technicalIndicators.forEach((indicator, index) => {
      interactiveElements.push({
        id: `indicator-${index}`,
        type: 'tooltip',
        trigger: indicator.context,
        content: this.generateIndicatorTooltip(indicator),
        position: indicator.position,
      });
    });

    return interactiveElements;
  }

  private styleTechnicalIndicator(indicator: TechnicalIndicator): string {
    const values = Object.entries(indicator.values)
      .map(
        ([key, value]) =>
          `<span class="technical-value ${indicator.type.toLowerCase()}-${key.toLowerCase()}">${value}</span>`
      )
      .join(' ');

    return `<span class="technical-indicator ${indicator.type.toLowerCase()}">${values}</span>`;
  }

  private styleTradingSignal(signal: TradingSignal): string {
    return `<span class="trading-signal ${signal.type} ${signal.strength}">${signal.type}</span>`;
  }

  private generateIndicatorTooltip(indicator: TechnicalIndicator): string {
    return `${indicator.type}指标: ${Object.entries(indicator.values)
      .map(([key, value]) => `${key}: ${value}`)
      .join(', ')}`;
  }

  private generateAnimations(content: ParsedContent): AnimationConfig[] {
    const animations: AnimationConfig[] = [];

    // 为技术指标添加动画
    content.technicalIndicators.forEach((indicator, index) => {
      animations.push({
        element: `.technical-indicator-${index}`,
        animation: 'highlight',
        delay: index * 100,
        duration: 1000,
      });
    });

    return animations;
  }

  private generateResponsiveBreakpoints(
    content: ParsedContent
  ): ResponsiveBreakpoint[] {
    return [
      {
        breakpoint: 'mobile',
        styles: {
          fontSize: '14px',
          padding: '10px',
        },
      },
      {
        breakpoint: 'tablet',
        styles: {
          fontSize: '16px',
          padding: '15px',
        },
      },
      {
        breakpoint: 'desktop',
        styles: {
          fontSize: '18px',
          padding: '20px',
        },
      },
    ];
  }
}

// 最终渲染器实现
class FinalRendererImpl implements FinalRenderer {
  async render(
    content: EnhancedContent,
    config: RenderConfig
  ): Promise<ReactElement> {
    // 这里应该返回实际的React元素
    // 由于这是服务层，我们返回一个模拟的React元素
    return {
      type: 'div',
      props: {
        className: 'rendered-content',
        dangerouslySetInnerHTML: {
          __html: DOMPurify.sanitize(content.styledContent, {
            ALLOWED_TAGS: [
              'div',
              'p',
              'h1',
              'h2',
              'h3',
              'h4',
              'h5',
              'h6',
              'ul',
              'ol',
              'li',
              'strong',
              'em',
              'blockquote',
              'table',
              'thead',
              'tbody',
              'tr',
              'th',
              'td',
              'pre',
              'code',
              'a',
              'span',
              'br',
            ],
            ALLOWED_ATTR: ['class', 'className', 'href', 'target'],
            ALLOW_DATA_ATTR: false,
          }),
        },
      },
    } as any;
  }

  async optimize(content: EnhancedContent): Promise<EnhancedContent> {
    // 优化内容性能
    const optimizedContent = { ...content };

    // 移除不必要的动画
    if (content.animations.length > 10) {
      optimizedContent.animations = content.animations.slice(0, 10);
    }

    return optimizedContent;
  }
}

export default LayeredRenderingEngine;
