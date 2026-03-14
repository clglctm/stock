/**
 * 混合内容解析引擎
 * ================
 * 
 * 功能特性：
 * - 支持Markdown + HTML混合解析
 * - 智能识别内容类型
 * - 提取结构化数据
 * - 验证内容格式
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

// 解析后的内容接口
export interface ParsedContent {
  markdownElements: MarkdownElement[];
  htmlElements: HTMLElement[];
  technicalIndicators: TechnicalIndicator[];
  tradingSignals: TradingSignal[];
  riskWarnings: RiskWarning[];
  metadata: ContentMetadata;
  validation: ValidationResult;
}

// Markdown元素
export interface MarkdownElement {
  type: 'heading' | 'paragraph' | 'list' | 'code' | 'blockquote' | 'table' | 'link' | 'image';
  level?: number; // 标题级别
  content: string;
  position: number;
  attributes?: { [key: string]: string };
  children?: MarkdownElement[];
}

// HTML元素
export interface HTMLElement {
  tag: string;
  attributes: { [key: string]: string };
  content: string;
  position: number;
  children?: HTMLElement[];
  isSelfClosing?: boolean;
}

// 技术指标
export interface TechnicalIndicator {
  type: 'MACD' | 'RSI' | 'KDJ' | 'BOLL' | 'MA' | 'EMA';
  values: { [key: string]: number };
  position: number;
  context: string;
  confidence: number;
}

// 买卖信号
export interface TradingSignal {
  type: '买入' | '卖出' | '持有' | '观望' | '加仓' | '减仓' | '止损';
  strength: 'weak' | 'medium' | 'strong';
  position: number;
  context: string;
  confidence: number;
}

// 风险警告
export interface RiskWarning {
  type: '风险提示' | '风险因素' | '风险' | '警告' | '注意';
  severity: 'low' | 'medium' | 'high';
  position: number;
  context: string;
  confidence: number;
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
  language: 'zh' | 'en' | 'mixed';
  format: 'markdown' | 'html' | 'mixed';
}

// 验证结果
export interface ValidationResult {
  isValid: boolean;
  errors: ValidationError[];
  warnings: ValidationWarning[];
  suggestions: ValidationSuggestion[];
}

// 验证错误
export interface ValidationError {
  type: 'syntax' | 'semantic' | 'format';
  message: string;
  position: number;
  severity: 'low' | 'medium' | 'high';
}

// 验证警告
export interface ValidationWarning {
  type: 'performance' | 'accessibility' | 'seo';
  message: string;
  position: number;
  suggestion?: string;
}

// 验证建议
export interface ValidationSuggestion {
  type: 'improvement' | 'optimization' | 'enhancement';
  message: string;
  position: number;
  priority: 'low' | 'medium' | 'high';
}

// 解析策略接口
export interface ParsingStrategy {
  name: string;
  priority: number;
  canHandle(content: string): boolean;
  parse(content: string): ParsedContent;
  validate(content: string): ValidationResult;
}

// 内容类型
export type ContentType = 'markdown' | 'html' | 'mixed' | 'plain' | 'unknown';

class HybridContentParser {
  private strategies: ParsingStrategy[] = [];
  private cache: Map<string, ParsedContent> = new Map();
  private validationCache: Map<string, ValidationResult> = new Map();

  constructor() {
    this.registerDefaultStrategies();
  }

  /**
   * 注册默认解析策略
   */
  private registerDefaultStrategies(): void {
    this.registerStrategy(new MarkdownParsingStrategy());
    this.registerStrategy(new HTMLParsingStrategy());
    this.registerStrategy(new MixedContentParsingStrategy());
    this.registerStrategy(new PlainTextParsingStrategy());
  }

  /**
   * 注册解析策略
   */
  registerStrategy(strategy: ParsingStrategy): void {
    this.strategies.push(strategy);
    // 按优先级排序
    this.strategies.sort((a, b) => a.priority - b.priority);
  }

  /**
   * 解析混合格式内容
   */
  parseMixedContent(content: string): ParsedContent {
    // 检查缓存
    const cacheKey = this.generateCacheKey(content);
    if (this.cache.has(cacheKey)) {
      return this.cache.get(cacheKey)!;
    }

    // 选择最佳策略
    const strategy = this.selectBestStrategy(content);
    
    try {
      const parsedContent = strategy.parse(content);
      
      // 缓存结果
      this.cache.set(cacheKey, parsedContent);
      return parsedContent;
    } catch (error) {
      console.error('解析失败:', error);
      throw new Error(`内容解析失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 识别内容类型
   */
  identifyContentType(content: string): ContentType {
    const htmlTagCount = (content.match(/<[^>]+>/g) || []).length;
    const markdownCount = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    const plainTextCount = content.length - htmlTagCount - markdownCount;
    
    if (htmlTagCount > 0 && markdownCount > 0) {
      return 'mixed';
    } else if (htmlTagCount > markdownCount && htmlTagCount > plainTextCount) {
      return 'html';
    } else if (markdownCount > htmlTagCount && markdownCount > plainTextCount) {
      return 'markdown';
    } else if (plainTextCount > htmlTagCount && plainTextCount > markdownCount) {
      return 'plain';
    } else {
      return 'unknown';
    }
  }

  /**
   * 提取结构化数据
   */
  extractStructuredData(content: string): StructuredData {
    const contentType = this.identifyContentType(content);
    const parsedContent = this.parseMixedContent(content);
    
    return {
      contentType,
      metadata: parsedContent.metadata,
      technicalIndicators: parsedContent.technicalIndicators,
      tradingSignals: parsedContent.tradingSignals,
      riskWarnings: parsedContent.riskWarnings,
      structure: this.extractStructure(parsedContent),
      statistics: this.calculateStatistics(parsedContent)
    };
  }

  /**
   * 验证内容格式
   */
  validateContent(content: string): ValidationResult {
    // 检查缓存
    const cacheKey = this.generateCacheKey(content);
    if (this.validationCache.has(cacheKey)) {
      return this.validationCache.get(cacheKey)!;
    }

    const strategy = this.selectBestStrategy(content);
    const validation = strategy.validate(content);
    
    // 缓存结果
    this.validationCache.set(cacheKey, validation);
    return validation;
  }

  /**
   * 选择最佳解析策略
   */
  private selectBestStrategy(content: string): ParsingStrategy {
    for (const strategy of this.strategies) {
      if (strategy.canHandle(content)) {
        return strategy;
      }
    }
    
    // 如果没有策略能处理，返回默认策略
    return this.strategies[this.strategies.length - 1];
  }

  /**
   * 提取内容结构
   */
  private extractStructure(parsedContent: ParsedContent): ContentStructure {
    const headings = parsedContent.markdownElements.filter(el => el.type === 'heading');
    const paragraphs = parsedContent.markdownElements.filter(el => el.type === 'paragraph');
    const lists = parsedContent.markdownElements.filter(el => el.type === 'list');
    
    return {
      headings: headings.map(h => ({
        level: h.level || 1,
        content: h.content,
        position: h.position
      })),
      paragraphs: paragraphs.length,
      lists: lists.length,
      tables: parsedContent.markdownElements.filter(el => el.type === 'table').length,
      codeBlocks: parsedContent.markdownElements.filter(el => el.type === 'code').length,
      images: parsedContent.markdownElements.filter(el => el.type === 'image').length,
      links: parsedContent.markdownElements.filter(el => el.type === 'link').length
    };
  }

  /**
   * 计算内容统计
   */
  private calculateStatistics(parsedContent: ParsedContent): ContentStatistics {
    const totalElements = parsedContent.markdownElements.length + parsedContent.htmlElements.length;
    const technicalCount = parsedContent.technicalIndicators.length;
    const signalCount = parsedContent.tradingSignals.length;
    const warningCount = parsedContent.riskWarnings.length;
    
    return {
      totalElements,
      technicalIndicators: technicalCount,
      tradingSignals: signalCount,
      riskWarnings: warningCount,
      complexity: parsedContent.metadata.complexity,
      readability: this.calculateReadability(parsedContent),
      technicalScore: this.calculateTechnicalScore(parsedContent)
    };
  }

  /**
   * 计算可读性
   */
  private calculateReadability(parsedContent: ParsedContent): number {
    const wordCount = parsedContent.metadata.wordCount;
    const sentenceCount = parsedContent.markdownElements.filter(el => el.type === 'paragraph').length;
    const avgWordsPerSentence = wordCount / Math.max(sentenceCount, 1);
    
    // 简化的可读性计算
    if (avgWordsPerSentence < 10) return 0.9;
    if (avgWordsPerSentence < 20) return 0.7;
    if (avgWordsPerSentence < 30) return 0.5;
    return 0.3;
  }

  /**
   * 计算技术分析分数
   */
  private calculateTechnicalScore(parsedContent: ParsedContent): number {
    const technicalCount = parsedContent.technicalIndicators.length;
    const signalCount = parsedContent.tradingSignals.length;
    const warningCount = parsedContent.riskWarnings.length;
    
    const totalScore = technicalCount * 0.4 + signalCount * 0.3 + warningCount * 0.3;
    return Math.min(1.0, totalScore / 10);
  }

  /**
   * 生成缓存键
   */
  private generateCacheKey(content: string): string {
    let hash = 0;
    for (let i = 0; i < content.length; i++) {
      const char = content.charCodeAt(i);
      hash = ((hash << 5) - hash) + char;
      hash = hash & hash;
    }
    return hash.toString();
  }

  /**
   * 清理缓存
   */
  clearCache(): void {
    this.cache.clear();
    this.validationCache.clear();
  }

  /**
   * 获取缓存统计
   */
  getCacheStats(): { parseCache: number; validationCache: number } {
    return {
      parseCache: this.cache.size,
      validationCache: this.validationCache.size
    };
  }
}

// 结构化数据接口
export interface StructuredData {
  contentType: ContentType;
  metadata: ContentMetadata;
  technicalIndicators: TechnicalIndicator[];
  tradingSignals: TradingSignal[];
  riskWarnings: RiskWarning[];
  structure: ContentStructure;
  statistics: ContentStatistics;
}

// 内容结构
export interface ContentStructure {
  headings: HeadingInfo[];
  paragraphs: number;
  lists: number;
  tables: number;
  codeBlocks: number;
  images: number;
  links: number;
}

// 标题信息
export interface HeadingInfo {
  level: number;
  content: string;
  position: number;
}

// 内容统计
export interface ContentStatistics {
  totalElements: number;
  technicalIndicators: number;
  tradingSignals: number;
  riskWarnings: number;
  complexity: 'simple' | 'medium' | 'complex';
  readability: number;
  technicalScore: number;
}

// Markdown解析策略
class MarkdownParsingStrategy implements ParsingStrategy {
  name = 'markdown';
  priority = 1;

  canHandle(content: string): boolean {
    const markdownCount = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    const htmlCount = (content.match(/<[^>]+>/g) || []).length;
    return markdownCount > htmlCount && markdownCount > 0;
  }

  parse(content: string): ParsedContent {
    const markdownElements = this.parseMarkdownElements(content);
    const technicalIndicators = this.extractTechnicalIndicators(content);
    const tradingSignals = this.extractTradingSignals(content);
    const riskWarnings = this.extractRiskWarnings(content);
    const metadata = this.extractMetadata(content);

    return {
      markdownElements,
      htmlElements: [],
      technicalIndicators,
      tradingSignals,
      riskWarnings,
      metadata,
      validation: this.validate(content)
    };
  }

  validate(content: string): ValidationResult {
    const errors: ValidationError[] = [];
    const warnings: ValidationWarning[] = [];
    const suggestions: ValidationSuggestion[] = [];

    // 检查标题层级
    const headings = content.match(/^#{1,6}\s+/gm) || [];
    const levels = headings.map(h => h.trim().length);
    
    for (let i = 1; i < levels.length; i++) {
      if (levels[i] > levels[i - 1] + 1) {
        warnings.push({
          type: 'accessibility',
          message: '标题层级跳跃过大',
          position: content.indexOf(headings[i])
        });
      }
    }

    return { isValid: errors.length === 0, errors, warnings, suggestions };
  }

  private parseMarkdownElements(content: string): MarkdownElement[] {
    const elements: MarkdownElement[] = [];
    const lines = content.split('\n');
    
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const position = content.indexOf(line);
      
      if (line.match(/^#{1,6}\s/)) {
        const level = line.match(/^(#{1,6})/)?.[1].length || 1;
        elements.push({
          type: 'heading',
          level,
          content: line.replace(/^#{1,6}\s/, ''),
          position
        });
      } else if (line.match(/^[-*+]\s/)) {
        elements.push({
          type: 'list',
          content: line.replace(/^[-*+]\s/, ''),
          position
        });
      } else if (line.trim()) {
        elements.push({
          type: 'paragraph',
          content: line,
          position
        });
      }
    }
    
    return elements;
  }

  private extractTechnicalIndicators(content: string): TechnicalIndicator[] {
    const indicators: TechnicalIndicator[] = [];
    
    // MACD指标
    const macdPattern = /MACD[^:]*:?\s*DIF[：:]\s*([+-]?\d+\.?\d*).*?DEA[：:]\s*([+-]?\d+\.?\d*).*?MACD[：:]\s*([+-]?\d+\.?\d*)/g;
    let match;
    while ((match = macdPattern.exec(content)) !== null) {
      indicators.push({
        type: 'MACD',
        values: {
          dif: parseFloat(match[1]),
          dea: parseFloat(match[2]),
          macd: parseFloat(match[3])
        },
        position: match.index,
        context: match[0],
        confidence: 0.9
      });
    }
    
    return indicators;
  }

  private extractTradingSignals(content: string): TradingSignal[] {
    const signals: TradingSignal[] = [];
    const signalTypes: TradingSignal['type'][] = ['买入', '卖出', '持有', '观望', '加仓', '减仓', '止损'];
    
    signalTypes.forEach(type => {
      const pattern = new RegExp(type, 'g');
      let match;
      while ((match = pattern.exec(content)) !== null) {
        signals.push({
          type,
          strength: 'medium',
          position: match.index,
          context: match[0],
          confidence: 0.8
        });
      }
    });
    
    return signals;
  }

  private extractRiskWarnings(content: string): RiskWarning[] {
    const warnings: RiskWarning[] = [];
    const warningTypes: RiskWarning['type'][] = ['风险提示', '风险因素', '风险', '警告', '注意'];
    
    warningTypes.forEach(type => {
      const pattern = new RegExp(type, 'g');
      let match;
      while ((match = pattern.exec(content)) !== null) {
        warnings.push({
          type,
          severity: 'medium',
          position: match.index,
          context: match[0],
          confidence: 0.8
        });
      }
    });
    
    return warnings;
  }

  private extractMetadata(content: string): ContentMetadata {
    const titleMatch = content.match(/^#\s+(.+)$/m);
    const stockMatch = content.match(/股票[代码]*[：:]\s*(\w+)/);
    const nameMatch = content.match(/股票[名称]*[：:]\s*([^\n]+)/);
    
    return {
      title: titleMatch?.[1],
      stockCode: stockMatch?.[1],
      stockName: nameMatch?.[1],
      wordCount: content.length,
      complexity: this.calculateComplexity(content),
      language: 'zh',
      format: 'markdown'
    };
  }

  private calculateComplexity(content: string): 'simple' | 'medium' | 'complex' {
    const length = content.length;
    const markdownElements = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    const complexityScore = length / 1000 + markdownElements;
    
    if (complexityScore < 5) return 'simple';
    if (complexityScore < 15) return 'medium';
    return 'complex';
  }
}

// HTML解析策略
class HTMLParsingStrategy implements ParsingStrategy {
  name = 'html';
  priority = 2;

  canHandle(content: string): boolean {
    const htmlCount = (content.match(/<[^>]+>/g) || []).length;
    const markdownCount = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    return htmlCount > markdownCount && htmlCount > 0;
  }

  parse(content: string): ParsedContent {
    const htmlElements = this.parseHTMLElements(content);
    const technicalIndicators = this.extractTechnicalIndicators(content);
    const tradingSignals = this.extractTradingSignals(content);
    const riskWarnings = this.extractRiskWarnings(content);
    const metadata = this.extractMetadata(content);

    return {
      markdownElements: [],
      htmlElements,
      technicalIndicators,
      tradingSignals,
      riskWarnings,
      metadata,
      validation: this.validate(content)
    };
  }

  validate(content: string): ValidationResult {
    const errors: ValidationError[] = [];
    const warnings: ValidationWarning[] = [];
    const suggestions: ValidationSuggestion[] = [];

    // 检查HTML标签匹配
    const openTags = content.match(/<[^\/][^>]*>/g) || [];
    const closeTags = content.match(/<\/[^>]*>/g) || [];
    
    if (openTags.length !== closeTags.length) {
      errors.push({
        type: 'syntax',
        message: 'HTML标签不匹配',
        position: 0,
        severity: 'high'
      });
    }

    return { isValid: errors.length === 0, errors, warnings, suggestions };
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
        position: match.index || 0
      });
    }
    
    return elements;
  }

  private extractTechnicalIndicators(content: string): TechnicalIndicator[] {
    // HTML内容的技术指标提取逻辑
    return [];
  }

  private extractTradingSignals(content: string): TradingSignal[] {
    // HTML内容的买卖信号提取逻辑
    return [];
  }

  private extractRiskWarnings(content: string): RiskWarning[] {
    // HTML内容的风险警告提取逻辑
    return [];
  }

  private extractMetadata(content: string): ContentMetadata {
    return {
      wordCount: content.length,
      complexity: 'medium',
      language: 'zh',
      format: 'html'
    };
  }
}

// 混合内容解析策略
class MixedContentParsingStrategy implements ParsingStrategy {
  name = 'mixed';
  priority = 3;

  canHandle(content: string): boolean {
    const htmlCount = (content.match(/<[^>]+>/g) || []).length;
    const markdownCount = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    return htmlCount > 0 && markdownCount > 0;
  }

  parse(content: string): ParsedContent {
    // 混合内容解析逻辑
    const markdownStrategy = new MarkdownParsingStrategy();
    const htmlStrategy = new HTMLParsingStrategy();
    
    const markdownResult = markdownStrategy.parse(content);
    const htmlResult = htmlStrategy.parse(content);
    
    return {
      markdownElements: markdownResult.markdownElements,
      htmlElements: htmlResult.htmlElements,
      technicalIndicators: [...markdownResult.technicalIndicators, ...htmlResult.technicalIndicators],
      tradingSignals: [...markdownResult.tradingSignals, ...htmlResult.tradingSignals],
      riskWarnings: [...markdownResult.riskWarnings, ...htmlResult.riskWarnings],
      metadata: {
        ...markdownResult.metadata,
        format: 'mixed'
      },
      validation: this.validate(content)
    };
  }

  validate(content: string): ValidationResult {
    const errors: ValidationError[] = [];
    const warnings: ValidationWarning[] = [];
    const suggestions: ValidationSuggestion[] = [];

    // 混合内容验证逻辑
    warnings.push({
      type: 'performance',
      message: '混合格式内容可能影响渲染性能',
      position: 0
    });

    return { isValid: errors.length === 0, errors, warnings, suggestions };
  }
}

// 纯文本解析策略
class PlainTextParsingStrategy implements ParsingStrategy {
  name = 'plain';
  priority = 4;

  canHandle(content: string): boolean {
    const htmlCount = (content.match(/<[^>]+>/g) || []).length;
    const markdownCount = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    return htmlCount === 0 && markdownCount === 0;
  }

  parse(content: string): ParsedContent {
    return {
      markdownElements: [],
      htmlElements: [],
      technicalIndicators: [],
      tradingSignals: [],
      riskWarnings: [],
      metadata: {
        wordCount: content.length,
        complexity: 'simple',
        language: 'zh',
        format: 'markdown'
      },
      validation: this.validate(content)
    };
  }

  validate(content: string): ValidationResult {
    const errors: ValidationError[] = [];
    const warnings: ValidationWarning[] = [];
    const suggestions: ValidationSuggestion[] = [];

    suggestions.push({
      type: 'enhancement',
      message: '建议使用Markdown格式以改善内容结构',
      position: 0,
      priority: 'medium'
    });

    return { isValid: errors.length === 0, errors, warnings, suggestions };
  }
}

export default HybridContentParser;
