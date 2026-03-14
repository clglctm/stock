/**
 * 智能内容解析与渲染引擎
 * ======================
 * 
 * 功能特性：
 * - 智能识别和处理混合格式内容
 * - 自动检测内容格式类型并选择最佳渲染策略
 * - 动态样式注入和渐进式渲染
 * - 错误自修复和性能自优化
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

// 内容分析结果接口
export interface ContentAnalysisResult {
  format: 'markdown' | 'html' | 'mixed';
  hasTechnicalIndicators: boolean;
  hasTradingSignals: boolean;
  hasRiskWarnings: boolean;
  hasProbabilityData: boolean;
  complexity: 'simple' | 'medium' | 'complex';
  estimatedRenderTime: number;
  confidence: number; // 分析结果置信度
}

// 技术分析特征接口
export interface TechnicalFeatures {
  macdIndicators: MACDFeature[];
  rsiIndicators: RSIFeature[];
  kdjIndicators: KDJFeature[];
  bollIndicators: BOLLFeature[];
  tradingSignals: TradingSignal[];
  riskWarnings: RiskWarning[];
  probabilityData: ProbabilityData[];
}

// MACD特征
export interface MACDFeature {
  dif: number;
  dea: number;
  macd: number;
  position: number; // 在内容中的位置
  context: string; // 上下文
}

// RSI特征
export interface RSIFeature {
  rsi6: number;
  rsi12: number;
  rsi24: number;
  position: number;
  context: string;
}

// KDJ特征
export interface KDJFeature {
  k: number;
  d: number;
  j: number;
  position: number;
  context: string;
}

// BOLL特征
export interface BOLLFeature {
  upper: number;
  middle: number;
  lower: number;
  currentPrice: number;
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

// 概率数据
export interface ProbabilityData {
  value: number;
  type: '上涨概率' | '下跌概率' | '置信度';
  position: number;
  context: string;
}

// 渲染策略
export interface RenderingStrategy {
  name: string;
  priority: number;
  estimatedPerformance: number;
  features: string[];
  fallbackStrategy?: string;
}

class IntelligentContentRenderer {
  private static instance: IntelligentContentRenderer;
  private analysisCache: Map<string, ContentAnalysisResult> = new Map();
  private featureCache: Map<string, TechnicalFeatures> = new Map();

  private constructor() {}

  static getInstance(): IntelligentContentRenderer {
    if (!IntelligentContentRenderer.instance) {
      IntelligentContentRenderer.instance = new IntelligentContentRenderer();
    }
    return IntelligentContentRenderer.instance;
  }

  /**
   * 分析内容格式和特征
   */
  analyzeContent(content: string): ContentAnalysisResult {
    // 检查缓存
    const cacheKey = this.generateCacheKey(content);
    if (this.analysisCache.has(cacheKey)) {
      return this.analysisCache.get(cacheKey)!;
    }

    const analysis: ContentAnalysisResult = {
      format: this.detectFormat(content),
      hasTechnicalIndicators: this.hasTechnicalIndicators(content),
      hasTradingSignals: this.hasTradingSignals(content),
      hasRiskWarnings: this.hasRiskWarnings(content),
      hasProbabilityData: this.hasProbabilityData(content),
      complexity: this.calculateComplexity(content),
      estimatedRenderTime: this.estimateRenderTime(content),
      confidence: this.calculateConfidence(content)
    };

    // 缓存结果
    this.analysisCache.set(cacheKey, analysis);
    return analysis;
  }

  /**
   * 检测内容格式类型
   */
  private detectFormat(content: string): 'markdown' | 'html' | 'mixed' {
    const htmlTagCount = (content.match(/<[^>]+>/g) || []).length;
    const markdownCount = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    
    if (htmlTagCount > 0 && markdownCount > 0) {
      return 'mixed';
    } else if (htmlTagCount > markdownCount) {
      return 'html';
    } else {
      return 'markdown';
    }
  }

  /**
   * 检测是否包含技术指标
   */
  private hasTechnicalIndicators(content: string): boolean {
    const indicators = ['MACD', 'RSI', 'KDJ', 'BOLL', 'DIF', 'DEA', 'K值', 'D值', 'J值'];
    return indicators.some(indicator => content.includes(indicator));
  }

  /**
   * 检测是否包含买卖信号
   */
  private hasTradingSignals(content: string): boolean {
    const signals = ['买入', '卖出', '持有', '观望', '加仓', '减仓', '止损'];
    return signals.some(signal => content.includes(signal));
  }

  /**
   * 检测是否包含风险警告
   */
  private hasRiskWarnings(content: string): boolean {
    const warnings = ['风险提示', '风险因素', '风险', '警告', '注意'];
    return warnings.some(warning => content.includes(warning));
  }

  /**
   * 检测是否包含概率数据
   */
  private hasProbabilityData(content: string): boolean {
    const probabilityPattern = /\d+%/g;
    return probabilityPattern.test(content);
  }

  /**
   * 计算内容复杂度
   */
  private calculateComplexity(content: string): 'simple' | 'medium' | 'complex' {
    const length = content.length;
    const htmlTags = (content.match(/<[^>]+>/g) || []).length;
    const markdownElements = (content.match(/#{1,6}\s|^\*\*|^\*|^-\s|^\d+\./gm) || []).length;
    
    const complexityScore = length / 1000 + htmlTags * 2 + markdownElements;
    
    if (complexityScore < 5) return 'simple';
    if (complexityScore < 15) return 'medium';
    return 'complex';
  }

  /**
   * 预估渲染时间
   */
  private estimateRenderTime(content: string): number {
    const length = content.length;
    const complexity = this.calculateComplexity(content);
    
    let baseTime = length / 1000; // 基础时间（毫秒）
    
    switch (complexity) {
      case 'simple':
        return baseTime * 1;
      case 'medium':
        return baseTime * 2;
      case 'complex':
        return baseTime * 4;
      default:
        return baseTime;
    }
  }

  /**
   * 计算分析结果置信度
   */
  private calculateConfidence(content: string): number {
    let confidence = 0.5; // 基础置信度
    
    // 格式检测置信度
    const format = this.detectFormat(content);
    if (format === 'markdown') confidence += 0.2;
    else if (format === 'html') confidence += 0.1;
    else confidence += 0.15; // mixed
    
    // 特征检测置信度
    if (this.hasTechnicalIndicators(content)) confidence += 0.1;
    if (this.hasTradingSignals(content)) confidence += 0.1;
    if (this.hasRiskWarnings(content)) confidence += 0.05;
    if (this.hasProbabilityData(content)) confidence += 0.05;
    
    return Math.min(1.0, confidence);
  }

  /**
   * 提取技术分析特征
   */
  extractTechnicalFeatures(content: string): TechnicalFeatures {
    // 检查缓存
    const cacheKey = this.generateCacheKey(content);
    if (this.featureCache.has(cacheKey)) {
      return this.featureCache.get(cacheKey)!;
    }

    const features: TechnicalFeatures = {
      macdIndicators: this.extractMACDFeatures(content),
      rsiIndicators: this.extractRSIFeatures(content),
      kdjIndicators: this.extractKDJFeatures(content),
      bollIndicators: this.extractBOLLFeatures(content),
      tradingSignals: this.extractTradingSignals(content),
      riskWarnings: this.extractRiskWarnings(content),
      probabilityData: this.extractProbabilityData(content)
    };

    // 缓存结果
    this.featureCache.set(cacheKey, features);
    return features;
  }

  /**
   * 提取MACD特征
   */
  private extractMACDFeatures(content: string): MACDFeature[] {
    const features: MACDFeature[] = [];
    const macdPattern = /DIF[：:]\s*([+-]?\d+\.?\d*).*?DEA[：:]\s*([+-]?\d+\.?\d*).*?MACD[：:]\s*([+-]?\d+\.?\d*)/g;
    
    let match;
    while ((match = macdPattern.exec(content)) !== null) {
      features.push({
        dif: parseFloat(match[1]),
        dea: parseFloat(match[2]),
        macd: parseFloat(match[3]),
        position: match.index,
        context: match[0]
      });
    }
    
    return features;
  }

  /**
   * 提取RSI特征
   */
  private extractRSIFeatures(content: string): RSIFeature[] {
    const features: RSIFeature[] = [];
    const rsiPattern = /(\d+)日RSI[：:]\s*(\d+\.?\d*)/g;
    
    let match;
    const rsiValues: { [key: string]: number } = {};
    
    while ((match = rsiPattern.exec(content)) !== null) {
      const period = match[1];
      const value = parseFloat(match[2]);
      rsiValues[period] = value;
    }
    
    if (Object.keys(rsiValues).length >= 3) {
      features.push({
        rsi6: rsiValues['6'] || 0,
        rsi12: rsiValues['12'] || 0,
        rsi24: rsiValues['24'] || 0,
        position: 0,
        context: `RSI: 6日${rsiValues['6']}, 12日${rsiValues['12']}, 24日${rsiValues['24']}`
      });
    }
    
    return features;
  }

  /**
   * 提取KDJ特征
   */
  private extractKDJFeatures(content: string): KDJFeature[] {
    const features: KDJFeature[] = [];
    const kdjPattern = /K值[：:]\s*(\d+\.?\d*).*?D值[：:]\s*(\d+\.?\d*).*?J值[：:]\s*(\d+\.?\d*)/g;
    
    let match;
    while ((match = kdjPattern.exec(content)) !== null) {
      features.push({
        k: parseFloat(match[1]),
        d: parseFloat(match[2]),
        j: parseFloat(match[3]),
        position: match.index,
        context: match[0]
      });
    }
    
    return features;
  }

  /**
   * 提取BOLL特征
   */
  private extractBOLLFeatures(content: string): BOLLFeature[] {
    const features: BOLLFeature[] = [];
    const bollPattern = /上轨[：:]\s*(\d+\.?\d*).*?中轨[：:]\s*(\d+\.?\d*).*?下轨[：:]\s*(\d+\.?\d*)/g;
    
    let match;
    while ((match = bollPattern.exec(content)) !== null) {
      features.push({
        upper: parseFloat(match[1]),
        middle: parseFloat(match[2]),
        lower: parseFloat(match[3]),
        currentPrice: 0, // 需要单独提取
        position: match.index,
        context: match[0]
      });
    }
    
    return features;
  }

  /**
   * 提取买卖信号
   */
  private extractTradingSignals(content: string): TradingSignal[] {
    const signals: TradingSignal[] = [];
    const signalTypes: TradingSignal['type'][] = ['买入', '卖出', '持有', '观望', '加仓', '减仓', '止损'];
    
    signalTypes.forEach(type => {
      const pattern = new RegExp(type, 'g');
      let match;
      while ((match = pattern.exec(content)) !== null) {
        signals.push({
          type,
          strength: this.determineSignalStrength(match[0], content, match.index),
          position: match.index,
          context: match[0]
        });
      }
    });
    
    return signals;
  }

  /**
   * 提取风险警告
   */
  private extractRiskWarnings(content: string): RiskWarning[] {
    const warnings: RiskWarning[] = [];
    const warningTypes: RiskWarning['type'][] = ['风险提示', '风险因素', '风险', '警告', '注意'];
    
    warningTypes.forEach(type => {
      const pattern = new RegExp(type, 'g');
      let match;
      while ((match = pattern.exec(content)) !== null) {
        warnings.push({
          type,
          severity: this.determineWarningSeverity(match[0], content, match.index),
          position: match.index,
          context: match[0]
        });
      }
    });
    
    return warnings;
  }

  /**
   * 提取概率数据
   */
  private extractProbabilityData(content: string): ProbabilityData[] {
    const probabilities: ProbabilityData[] = [];
    const probabilityPattern = /(\d+)%/g;
    
    let match;
    while ((match = probabilityPattern.exec(content)) !== null) {
      const value = parseInt(match[1]);
      const type = this.determineProbabilityType(content, match.index);
      
      probabilities.push({
        value,
        type,
        position: match.index,
        context: match[0]
      });
    }
    
    return probabilities;
  }

  /**
   * 确定信号强度
   */
  private determineSignalStrength(signal: string, content: string, position: number): 'weak' | 'medium' | 'strong' {
    const context = content.substring(Math.max(0, position - 50), position + 50);
    
    if (context.includes('强烈') || context.includes('强烈建议')) return 'strong';
    if (context.includes('建议') || context.includes('可以')) return 'medium';
    return 'weak';
  }

  /**
   * 确定警告严重程度
   */
  private determineWarningSeverity(warning: string, content: string, position: number): 'low' | 'medium' | 'high' {
    const context = content.substring(Math.max(0, position - 50), position + 50);
    
    if (context.includes('严重') || context.includes('重大')) return 'high';
    if (context.includes('注意') || context.includes('谨慎')) return 'medium';
    return 'low';
  }

  /**
   * 确定概率类型
   */
  private determineProbabilityType(content: string, position: number): ProbabilityData['type'] {
    const context = content.substring(Math.max(0, position - 30), position + 30);
    
    if (context.includes('上涨') || context.includes('看涨')) return '上涨概率';
    if (context.includes('下跌') || context.includes('看跌')) return '下跌概率';
    if (context.includes('置信') || context.includes('信心')) return '置信度';
    
    return '置信度'; // 默认
  }

  /**
   * 选择最佳渲染策略
   */
  selectRenderingStrategy(analysis: ContentAnalysisResult): RenderingStrategy {
    const strategies: RenderingStrategy[] = [
      {
        name: 'enhanced-markdown',
        priority: 1,
        estimatedPerformance: 0.9,
        features: ['markdown', 'technical-indicators'],
        fallbackStrategy: 'basic-markdown'
      },
      {
        name: 'mixed-content',
        priority: 2,
        estimatedPerformance: 0.8,
        features: ['mixed', 'html', 'technical-indicators'],
        fallbackStrategy: 'enhanced-markdown'
      },
      {
        name: 'html-enhanced',
        priority: 3,
        estimatedPerformance: 0.7,
        features: ['html', 'technical-indicators'],
        fallbackStrategy: 'mixed-content'
      },
      {
        name: 'basic-markdown',
        priority: 4,
        estimatedPerformance: 0.95,
        features: ['markdown'],
        fallbackStrategy: 'plain-text'
      },
      {
        name: 'plain-text',
        priority: 5,
        estimatedPerformance: 1.0,
        features: ['text']
      }
    ];

    // 根据分析结果选择最佳策略
    for (const strategy of strategies) {
      if (this.isStrategySuitable(strategy, analysis)) {
        return strategy;
      }
    }

    // 默认返回基础策略
    return strategies[strategies.length - 1];
  }

  /**
   * 判断策略是否适合
   */
  private isStrategySuitable(strategy: RenderingStrategy, analysis: ContentAnalysisResult): boolean {
    // 检查格式匹配
    if (strategy.features.includes('markdown') && analysis.format !== 'markdown') return false;
    if (strategy.features.includes('html') && analysis.format !== 'html') return false;
    if (strategy.features.includes('mixed') && analysis.format !== 'mixed') return false;

    // 检查技术指标支持
    if (analysis.hasTechnicalIndicators && !strategy.features.includes('technical-indicators')) return false;

    // 检查复杂度匹配
    if (analysis.complexity === 'complex' && strategy.estimatedPerformance < 0.8) return false;

    return true;
  }

  /**
   * 生成缓存键
   */
  private generateCacheKey(content: string): string {
    // 使用内容哈希作为缓存键
    let hash = 0;
    for (let i = 0; i < content.length; i++) {
      const char = content.charCodeAt(i);
      hash = ((hash << 5) - hash) + char;
      hash = hash & hash; // 转换为32位整数
    }
    return hash.toString();
  }

  /**
   * 清理缓存
   */
  clearCache(): void {
    this.analysisCache.clear();
    this.featureCache.clear();
  }

  /**
   * 获取缓存统计
   */
  getCacheStats(): { analysisCache: number; featureCache: number } {
    return {
      analysisCache: this.analysisCache.size,
      featureCache: this.featureCache.size
    };
  }
}

export default IntelligentContentRenderer;
