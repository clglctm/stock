/**
 * 内容预处理器
 * =============
 * 
 * 功能：
 * - 检测和清理混合格式内容
 * - 将HTML标签转换为Markdown格式
 * - 提供内容格式标准化
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

export interface ContentAnalysis {
  format: 'markdown' | 'html' | 'mixed' | 'plain';
  hasHtmlTags: boolean;
  hasMarkdownSyntax: boolean;
  complexity: 'simple' | 'medium' | 'complex';
  confidence: number;
}

export interface ProcessedContent {
  original: string;
  cleaned: string;
  analysis: ContentAnalysis;
  warnings: string[];
}

export class ContentProcessor {
  private htmlTagRegex = /<[^>]+>/g;
  private markdownRegex = /^#{1,6}\s|^\*\*|^\*|^-\s|^\d+\.\s|^```|^`/m;
  private spanClassRegex = /<span[^>]*class="[^"]*"[^>]*>(.*?)<\/span>/g;
  private divClassRegex = /<div[^>]*class="[^"]*"[^>]*>(.*?)<\/div>/g;
  private strongRegex = /<strong[^>]*>(.*?)<\/strong>/g;
  private emRegex = /<em[^>]*>(.*?)<\/em>/g;
  private brRegex = /<br\s*\/?>/g;

  /**
   * 分析内容格式
   */
  analyzeContent(content: string): ContentAnalysis {
    // 预处理：移除Markdown代码块包装
    let processedContent = content;
    if (processedContent.startsWith('```markdown') && processedContent.endsWith('```')) {
      processedContent = processedContent.slice(11, -3).trim();
    } else if (processedContent.startsWith('```') && processedContent.endsWith('```')) {
      processedContent = processedContent.slice(3, -3).trim();
    }
    
    if (!processedContent || processedContent.trim() === '') {
      return {
        format: 'plain',
        hasHtmlTags: false,
        hasMarkdownSyntax: false,
        complexity: 'simple',
        confidence: 1.0
      };
    }

    const hasHtmlTags = this.htmlTagRegex.test(processedContent);
    const hasMarkdownSyntax = this.markdownRegex.test(processedContent);
    
    console.log('ContentProcessor调试信息:', {
      originalContent: content.substring(0, 100) + '...',
      processedContent: processedContent.substring(0, 100) + '...',
      hasHtmlTags,
      hasMarkdownSyntax,
      htmlMatches: processedContent.match(this.htmlTagRegex) || []
    });
    
    let format: 'markdown' | 'html' | 'mixed' | 'plain';
    if (hasHtmlTags && hasMarkdownSyntax) {
      format = 'mixed';
    } else if (hasHtmlTags) {
      format = 'html';
    } else if (hasMarkdownSyntax) {
      format = 'markdown';
    } else {
      format = 'plain';
    }

    // 计算复杂度
    const htmlTagCount = (content.match(this.htmlTagRegex) || []).length;
    const markdownCount = (content.match(/^#{1,6}\s|^\*\*|^\*|^-\s|^\d+\.\s/gm) || []).length;
    const lineCount = content.split('\n').length;
    
    let complexity: 'simple' | 'medium' | 'complex';
    if (lineCount < 20 && htmlTagCount < 5 && markdownCount < 3) {
      complexity = 'simple';
    } else if (lineCount < 50 && htmlTagCount < 20 && markdownCount < 10) {
      complexity = 'medium';
    } else {
      complexity = 'complex';
    }

    // 计算置信度
    let confidence = 1.0;
    if (format === 'mixed') {
      confidence = 0.8; // 混合格式需要特殊处理
    } else if (format === 'html') {
      confidence = 0.9; // HTML格式可以转换
    } else if (format === 'markdown') {
      confidence = 1.0; // 纯Markdown格式最佳
    } else {
      confidence = 0.7; // 纯文本格式
    }

    return {
      format,
      hasHtmlTags,
      hasMarkdownSyntax,
      complexity,
      confidence
    };
  }

  /**
   * 清理和转换内容
   */
  processContent(content: string): ProcessedContent {
    // 预处理：移除Markdown代码块包装
    let processedContent = content;
    if (processedContent.startsWith('```markdown') && processedContent.endsWith('```')) {
      processedContent = processedContent.slice(11, -3).trim();
    } else if (processedContent.startsWith('```') && processedContent.endsWith('```')) {
      processedContent = processedContent.slice(3, -3).trim();
    }
    
    const analysis = this.analyzeContent(processedContent);
    const warnings: string[] = [];
    let cleaned = processedContent;

    try {
      // 根据格式类型进行不同的处理
      switch (analysis.format) {
        case 'mixed':
          cleaned = this.processMixedContent(processedContent, warnings);
          break;
        case 'html':
          cleaned = this.processHtmlContent(processedContent, warnings);
          break;
        case 'markdown':
          cleaned = this.processMarkdownContent(processedContent, warnings);
          break;
        case 'plain':
          cleaned = this.processPlainContent(processedContent, warnings);
          break;
      }

      // 最终清理
      cleaned = this.finalCleanup(cleaned);

    } catch (error) {
      warnings.push(`内容处理失败: ${error instanceof Error ? error.message : '未知错误'}`);
      cleaned = content; // 返回原始内容
    }

    return {
      original: content,
      cleaned,
      analysis,
      warnings
    };
  }

  /**
   * 处理混合格式内容
   */
  private processMixedContent(content: string, warnings: string[]): string {
    warnings.push('检测到混合格式内容，正在转换...');
    
    let processed = content;

    // 1. 转换常见的HTML标签为Markdown
    processed = this.convertHtmlToMarkdown(processed);

    // 2. 清理剩余的HTML标签
    processed = this.cleanHtmlTags(processed);

    // 3. 标准化Markdown格式
    processed = this.normalizeMarkdown(processed);

    return processed;
  }

  /**
   * 处理HTML格式内容
   */
  private processHtmlContent(content: string, warnings: string[]): string {
    warnings.push('检测到HTML格式内容，正在转换为Markdown...');
    
    let processed = content;

    // 转换HTML为Markdown
    processed = this.convertHtmlToMarkdown(processed);

    // 清理剩余的HTML标签
    processed = this.cleanHtmlTags(processed);

    return processed;
  }

  /**
   * 处理Markdown格式内容
   */
  private processMarkdownContent(content: string, warnings: string[]): string {
    // 纯Markdown内容，需要确保格式正确
    let processed = content;
    
    // 确保Markdown语法正确
    processed = this.fixMarkdownSyntax(processed);
    
    // 标准化格式
    processed = this.normalizeMarkdown(processed);
    
    return processed;
  }

  /**
   * 处理纯文本内容
   */
  private processPlainContent(content: string, warnings: string[]): string {
    warnings.push('检测到纯文本内容，正在格式化为Markdown...');
    
    // 将纯文本转换为基本的Markdown格式
    const lines = content.split('\n');
    const processedLines = lines.map(line => {
      const trimmed = line.trim();
      if (trimmed === '') return '';
      
      // 检测可能的标题
      if (trimmed.match(/^[一二三四五六七八九十]+[、.]/)) {
        return `## ${trimmed}`;
      }
      
      // 检测可能的列表项
      if (trimmed.match(/^[•·▪▫]/) || trimmed.match(/^\d+[、.]/)) {
        return `- ${trimmed.replace(/^[•·▪▫\d+[、.]]/, '').trim()}`;
      }
      
      // 检测可能的强调文本
      if (trimmed.match(/^【.*】/) || trimmed.match(/^（.*）$/)) {
        return `**${trimmed}**`;
      }
      
      return trimmed;
    });

    return processedLines.join('\n');
  }

  /**
   * 转换HTML标签为Markdown
   */
  private convertHtmlToMarkdown(content: string): string {
    let processed = content;

    // 转换标题标签
    processed = processed.replace(/<h1[^>]*>(.*?)<\/h1>/gi, '# $1\n');
    processed = processed.replace(/<h2[^>]*>(.*?)<\/h2>/gi, '## $1\n');
    processed = processed.replace(/<h3[^>]*>(.*?)<\/h3>/gi, '### $1\n');
    processed = processed.replace(/<h4[^>]*>(.*?)<\/h4>/gi, '#### $1\n');
    processed = processed.replace(/<h5[^>]*>(.*?)<\/h5>/gi, '##### $1\n');
    processed = processed.replace(/<h6[^>]*>(.*?)<\/h6>/gi, '###### $1\n');

    // 转换强调标签
    processed = processed.replace(/<strong[^>]*>(.*?)<\/strong>/gi, '**$1**');
    processed = processed.replace(/<b[^>]*>(.*?)<\/b>/gi, '**$1**');
    processed = processed.replace(/<em[^>]*>(.*?)<\/em>/gi, '*$1*');
    processed = processed.replace(/<i[^>]*>(.*?)<\/i>/gi, '*$1*');

    // 转换列表标签
    processed = processed.replace(/<ul[^>]*>(.*?)<\/ul>/gis, (match: string, content: string) => {
      const items = content.match(/<li[^>]*>(.*?)<\/li>/gi) || [];
      return items.map((item: string) => {
        const text = item.replace(/<li[^>]*>(.*?)<\/li>/i, '$1');
        return `- ${this.cleanHtmlTags(text)}`;
      }).join('\n') + '\n';
    });

    processed = processed.replace(/<ol[^>]*>(.*?)<\/ol>/gis, (match: string, content: string) => {
      const items = content.match(/<li[^>]*>(.*?)<\/li>/gi) || [];
      return items.map((item: string, index: number) => {
        const text = item.replace(/<li[^>]*>(.*?)<\/li>/i, '$1');
        return `${index + 1}. ${this.cleanHtmlTags(text)}`;
      }).join('\n') + '\n';
    });

    // 转换段落标签
    processed = processed.replace(/<p[^>]*>(.*?)<\/p>/gi, '$1\n\n');

    // 转换换行标签
    processed = processed.replace(/<br\s*\/?>/gi, '\n');

    // 转换span标签（保留内容，移除标签）
    processed = processed.replace(/<span[^>]*>(.*?)<\/span>/gi, '$1');

    // 转换div标签
    processed = processed.replace(/<div[^>]*>(.*?)<\/div>/gis, '$1\n');

    return processed;
  }

  /**
   * 清理HTML标签
   */
  private cleanHtmlTags(content: string): string {
    return content.replace(this.htmlTagRegex, '');
  }

  /**
   * 修复Markdown语法
   */
  private fixMarkdownSyntax(content: string): string {
    let processed = content;

    // 确保标题格式正确 - 修复正则表达式
    processed = processed.replace(/^#{1,6}\s*/gm, (match) => {
      const level = match.trim().length;
      return '#'.repeat(level) + ' ';
    });

    // 确保列表格式正确
    processed = processed.replace(/^(\s*)([-*+])\s+/gm, '$1$2 ');
    processed = processed.replace(/^(\s*)(\d+)\.\s+/gm, '$1$2. ');

    // 确保强调格式正确
    processed = processed.replace(/\*\*([^*]+)\*\*/g, '**$1**');
    processed = processed.replace(/\*([^*]+)\*/g, '*$1*');

    // 确保代码块格式正确
    processed = processed.replace(/```([^`]*)```/g, '```\n$1\n```');

    // 确保链接格式正确
    processed = processed.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '[$1]($2)');

    return processed;
  }

  /**
   * 标准化Markdown格式
   */
  private normalizeMarkdown(content: string): string {
    let processed = content;

    // 清理多余的空行
    processed = processed.replace(/\n{3,}/g, '\n\n');

    // 确保标题前后有空行
    processed = processed.replace(/([^\n])\n(#{1,6}\s)/g, '$1\n\n$2');
    processed = processed.replace(/(#{1,6}\s[^\n]+)\n([^\n#])/g, '$1\n\n$2');

    // 确保列表前后有空行
    processed = processed.replace(/([^\n])\n(-|\*|\+|\d+\.)/g, '$1\n\n$2');
    processed = processed.replace(/(-|\*|\+|\d+\.\s[^\n]+)\n([^\n-*+\d])/g, '$1\n\n$2');

    // 清理行尾空格
    processed = processed.replace(/[ \t]+$/gm, '');

    return processed.trim();
  }

  /**
   * 最终清理
   */
  private finalCleanup(content: string): string {
    let processed = content;

    // 移除多余的空白字符
    processed = processed.replace(/[ \t]+/g, ' ');
    
    // 清理多余的空行
    processed = processed.replace(/\n{3,}/g, '\n\n');
    
    // 移除行尾空格
    processed = processed.replace(/[ \t]+$/gm, '');

    return processed.trim();
  }

  /**
   * 验证处理结果
   */
  validateProcessedContent(processed: ProcessedContent): boolean {
    const { cleaned, analysis, warnings } = processed;

    // 检查内容是否为空
    if (!cleaned || cleaned.trim() === '') {
      warnings.push('错误：处理后内容为空');
      return false;
    }

    // 根据内容格式类型进行不同的验证
    // 如果格式是 HTML 或混合格式，HTML 标签是允许的
    // 如果格式是 Markdown 或纯文本，不应该包含 HTML 标签
    if (analysis.format === 'markdown' || analysis.format === 'plain') {
      // 对于 Markdown 或纯文本格式，检查是否还有 HTML 标签
      if (this.htmlTagRegex.test(cleaned)) {
        warnings.push('警告：处理后仍包含HTML标签');
        return false;
      }

      // 检查Markdown语法是否正确
      const lines = cleaned.split('\n');
      let validMarkdown = true;
      
      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed === '') continue;
        
        // 检查标题格式
        if (trimmed.startsWith('#')) {
          if (!trimmed.match(/^#{1,6}\s/)) {
            warnings.push(`警告：标题格式不正确: ${trimmed}`);
            validMarkdown = false;
          }
        }
        
        // 检查列表格式
        if (trimmed.startsWith('-') || trimmed.startsWith('*') || trimmed.startsWith('+')) {
          if (!trimmed.match(/^[-*+]\s/)) {
            warnings.push(`警告：列表格式不正确: ${trimmed}`);
            validMarkdown = false;
          }
        }
      }

      return validMarkdown;
    } else if (analysis.format === 'html' || analysis.format === 'mixed') {
      // 对于 HTML 或混合格式，HTML 标签是正常的，不需要警告
      // 只检查基本的 HTML 结构是否合理
      const openTags = cleaned.match(/<[^\/][^>]*>/g) || [];
      const closeTags = cleaned.match(/<\/[^>]*>/g) || [];
      
      // 检查是否有未闭合的标签（简单检查，不要求完全匹配）
      if (openTags.length > 0 && closeTags.length === 0) {
        warnings.push('警告：HTML标签可能未正确闭合');
        // 不返回 false，因为可能是自闭合标签或特殊情况
      }
      
      // HTML 格式验证通过
      return true;
    }

    // 默认情况：验证通过
    return true;
  }
}

// 导出单例实例
export const contentProcessor = new ContentProcessor();
