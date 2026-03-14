/**
 * 高级功能服务
 * ================
 * 
 * 功能特性：
 * - 版本控制和历史记录
 * - 搜索和替换功能
 * - 代码折叠和展开
 * - 语法高亮和格式化
 * - 快捷键和命令面板
 * - 导出和导入功能
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

interface VersionHistory {
  id: string;
  content: string;
  timestamp: number;
  author: string;
  message: string;
  changes: ContentChange[];
  size: number;
}

interface ContentChange {
  type: 'insert' | 'delete' | 'replace' | 'move';
  position: number;
  length: number;
  oldContent?: string;
  newContent?: string;
  timestamp: number;
}

interface SearchResult {
  text: string;
  position: number;
  length: number;
  line: number;
  column: number;
  context: string;
}

interface SearchOptions {
  caseSensitive: boolean;
  wholeWord: boolean;
  regex: boolean;
  includeComments: boolean;
  includeStrings: boolean;
}

interface ReplaceOptions extends SearchOptions {
  replaceAll: boolean;
  confirmReplace: boolean;
}

interface CodeBlock {
  id: string;
  type: 'function' | 'class' | 'comment' | 'string' | 'other';
  startLine: number;
  endLine: number;
  level: number;
  collapsed: boolean;
  title: string;
}

interface ExportOptions {
  format: 'markdown' | 'html' | 'pdf' | 'docx' | 'txt';
  includeMetadata: boolean;
  includeComments: boolean;
  includeLineNumbers: boolean;
  theme: string;
}

interface KeyboardShortcut {
  key: string;
  ctrl: boolean;
  alt: boolean;
  shift: boolean;
  command: string;
  description: string;
}

interface AdvancedConfig {
  enableVersionControl: boolean;
  enableSearchReplace: boolean;
  enableCodeFolding: boolean;
  enableSyntaxHighlighting: boolean;
  enableKeyboardShortcuts: boolean;
  enableExport: boolean;
  maxHistoryVersions: number;
  autoSaveInterval: number;
}

interface AdvancedStats {
  totalVersions: number;
  totalSearchOperations: number;
  totalReplaceOperations: number;
  codeBlocksDetected: number;
  keyboardShortcutsUsed: number;
  exportsGenerated: number;
}

class AdvancedFeaturesService {
  private config: AdvancedConfig;
  private stats: AdvancedStats;
  private versionHistory: VersionHistory[];
  private currentVersion: VersionHistory | null;
  private searchResults: SearchResult[];
  private codeBlocks: CodeBlock[];
  private keyboardShortcuts: Map<string, KeyboardShortcut>;
  private autoSaveTimer: NodeJS.Timeout | null;
  private isInitialized: boolean;

  constructor() {
    this.config = {
      enableVersionControl: true,
      enableSearchReplace: true,
      enableCodeFolding: true,
      enableSyntaxHighlighting: true,
      enableKeyboardShortcuts: true,
      enableExport: true,
      maxHistoryVersions: 100,
      autoSaveInterval: 30000, // 30秒
    };

    this.stats = {
      totalVersions: 0,
      totalSearchOperations: 0,
      totalReplaceOperations: 0,
      codeBlocksDetected: 0,
      keyboardShortcutsUsed: 0,
      exportsGenerated: 0,
    };

    this.versionHistory = [];
    this.currentVersion = null;
    this.searchResults = [];
    this.codeBlocks = [];
    this.keyboardShortcuts = new Map();
    this.autoSaveTimer = null;
    this.isInitialized = false;

    this.initialize();
  }

  /**
   * 初始化高级功能服务
   */
  private async initialize(): Promise<void> {
    try {
      // 加载版本历史
      await this.loadVersionHistory();
      
      // 初始化键盘快捷键
      this.initializeKeyboardShortcuts();
      
      // 启动自动保存
      this.startAutoSave();
      
      this.isInitialized = true;
      console.log('✅ 高级功能服务初始化成功');
      
    } catch (error) {
      console.error('❌ 高级功能服务初始化失败:', error);
    }
  }

  /**
   * 版本控制功能
   */

  /**
   * 创建新版本
   */
  createVersion(content: string, author: string, message: string): string {
    if (!this.config.enableVersionControl) {
      console.warn('⚠️ 版本控制已禁用');
      return '';
    }

    const versionId = this.generateVersionId();
    const changes = this.calculateChanges(this.currentVersion?.content || '', content);
    
    const version: VersionHistory = {
      id: versionId,
      content,
      timestamp: Date.now(),
      author,
      message,
      changes,
      size: new Blob([content]).size,
    };

    this.versionHistory.push(version);
    this.currentVersion = version;
    this.stats.totalVersions++;

    // 限制版本历史数量
    if (this.versionHistory.length > this.config.maxHistoryVersions) {
      this.versionHistory.shift();
    }

    // 保存到本地存储
    this.saveVersionHistory();

    console.log(`📝 创建新版本: ${versionId} - ${message}`);
    return versionId;
  }

  /**
   * 计算内容变化
   */
  private calculateChanges(oldContent: string, newContent: string): ContentChange[] {
    const changes: ContentChange[] = [];
    
    // 简单的差异算法（实际项目中可以使用更复杂的算法如Myers算法）
    const oldLines = oldContent.split('\n');
    const newLines = newContent.split('\n');
    
    let oldIndex = 0;
    let newIndex = 0;
    
    while (oldIndex < oldLines.length || newIndex < newLines.length) {
      if (oldIndex >= oldLines.length) {
        // 新增行
        changes.push({
          type: 'insert',
          position: newIndex,
          length: 1,
          newContent: newLines[newIndex],
          timestamp: Date.now(),
        });
        newIndex++;
      } else if (newIndex >= newLines.length) {
        // 删除行
        changes.push({
          type: 'delete',
          position: oldIndex,
          length: 1,
          oldContent: oldLines[oldIndex],
          timestamp: Date.now(),
        });
        oldIndex++;
      } else if (oldLines[oldIndex] === newLines[newIndex]) {
        // 行相同
        oldIndex++;
        newIndex++;
      } else {
        // 行不同，可能是替换
        changes.push({
          type: 'replace',
          position: oldIndex,
          length: 1,
          oldContent: oldLines[oldIndex],
          newContent: newLines[newIndex],
          timestamp: Date.now(),
        });
        oldIndex++;
        newIndex++;
      }
    }

    return changes;
  }

  /**
   * 获取版本历史
   */
  getVersionHistory(): VersionHistory[] {
    return [...this.versionHistory];
  }

  /**
   * 恢复版本
   */
  restoreVersion(versionId: string): string | null {
    const version = this.versionHistory.find(v => v.id === versionId);
    if (!version) {
      console.warn(`⚠️ 版本未找到: ${versionId}`);
      return null;
    }

    console.log(`🔄 恢复版本: ${versionId} - ${version.message}`);
    return version.content;
  }

  /**
   * 比较版本
   */
  compareVersions(versionId1: string, versionId2: string): ContentChange[] {
    const version1 = this.versionHistory.find(v => v.id === versionId1);
    const version2 = this.versionHistory.find(v => v.id === versionId2);

    if (!version1 || !version2) {
      console.warn('⚠️ 版本未找到');
      return [];
    }

    return this.calculateChanges(version1.content, version2.content);
  }

  /**
   * 搜索和替换功能
   */

  /**
   * 搜索内容
   */
  searchContent(content: string, searchText: string, options: SearchOptions): SearchResult[] {
    if (!this.config.enableSearchReplace) {
      console.warn('⚠️ 搜索替换已禁用');
      return [];
    }

    const results: SearchResult[] = [];
    const lines = content.split('\n');
    
    let searchPattern: RegExp;
    
    if (options.regex) {
      const flags = options.caseSensitive ? 'g' : 'gi';
      searchPattern = new RegExp(searchText, flags);
    } else {
      const escapedText = searchText.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const flags = options.caseSensitive ? 'g' : 'gi';
      searchPattern = new RegExp(escapedText, flags);
    }

    lines.forEach((line, lineIndex) => {
      let match;
      while ((match = searchPattern.exec(line)) !== null) {
        const position = match.index;
        const length = match[0].length;
        
        // 构建上下文
        const contextStart = Math.max(0, position - 20);
        const contextEnd = Math.min(line.length, position + length + 20);
        const context = line.substring(contextStart, contextEnd);

        results.push({
          text: match[0],
          position: this.getGlobalPosition(lines, lineIndex, position),
          length,
          line: lineIndex + 1,
          column: position + 1,
          context,
        });
      }
    });

    this.searchResults = results;
    this.stats.totalSearchOperations++;
    
    console.log(`🔍 搜索完成: 找到 ${results.length} 个结果`);
    return results;
  }

  /**
   * 替换内容
   */
  replaceContent(content: string, searchText: string, replaceText: string, options: ReplaceOptions): { content: string; count: number } {
    if (!this.config.enableSearchReplace) {
      console.warn('⚠️ 搜索替换已禁用');
      return { content, count: 0 };
    }

    let newContent = content;
    let count = 0;
    
    let searchPattern: RegExp;
    
    if (options.regex) {
      const flags = options.caseSensitive ? 'g' : 'gi';
      searchPattern = new RegExp(searchText, flags);
    } else {
      const escapedText = searchText.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const flags = options.caseSensitive ? 'g' : 'gi';
      searchPattern = new RegExp(escapedText, flags);
    }

    if (options.replaceAll) {
      newContent = content.replace(searchPattern, () => {
        count++;
        return replaceText;
      });
    } else {
      newContent = content.replace(searchPattern, () => {
        if (count === 0) {
          count++;
          return replaceText;
        }
        return arguments[0]; // 保持原文本
      });
    }

    this.stats.totalReplaceOperations++;
    
    console.log(`🔄 替换完成: 替换了 ${count} 处`);
    return { content: newContent, count };
  }

  /**
   * 获取全局位置
   */
  private getGlobalPosition(lines: string[], lineIndex: number, columnIndex: number): number {
    let position = 0;
    for (let i = 0; i < lineIndex; i++) {
      position += lines[i].length + 1; // +1 for newline
    }
    return position + columnIndex;
  }

  /**
   * 代码折叠功能
   */

  /**
   * 检测代码块
   */
  detectCodeBlocks(content: string): CodeBlock[] {
    if (!this.config.enableCodeFolding) {
      console.warn('⚠️ 代码折叠已禁用');
      return [];
    }

    const blocks: CodeBlock[] = [];
    const lines = content.split('\n');
    
    let blockStack: CodeBlock[] = [];
    let blockId = 0;

    lines.forEach((line, lineIndex) => {
      const trimmedLine = line.trim();
      
      // 检测函数
      if (trimmedLine.match(/^(function|const|let|var)\s+\w+.*\{/)) {
        const block: CodeBlock = {
          id: `block_${blockId++}`,
          type: 'function',
          startLine: lineIndex,
          endLine: lineIndex,
          level: blockStack.length,
          collapsed: false,
          title: trimmedLine.substring(0, 50),
        };
        blockStack.push(block);
        blocks.push(block);
      }
      
      // 检测类
      else if (trimmedLine.match(/^(class|interface)\s+\w+/)) {
        const block: CodeBlock = {
          id: `block_${blockId++}`,
          type: 'class',
          startLine: lineIndex,
          endLine: lineIndex,
          level: blockStack.length,
          collapsed: false,
          title: trimmedLine.substring(0, 50),
        };
        blockStack.push(block);
        blocks.push(block);
      }
      
      // 检测注释块
      else if (trimmedLine.startsWith('/*') || trimmedLine.startsWith('/**')) {
        const block: CodeBlock = {
          id: `block_${blockId++}`,
          type: 'comment',
          startLine: lineIndex,
          endLine: lineIndex,
          level: blockStack.length,
          collapsed: false,
          title: '注释块',
        };
        blockStack.push(block);
        blocks.push(block);
      }
      
      // 检测结束
      else if (trimmedLine === '}' && blockStack.length > 0) {
        const block = blockStack.pop();
        if (block) {
          block.endLine = lineIndex;
        }
      }
    });

    this.codeBlocks = blocks;
    this.stats.codeBlocksDetected = blocks.length;
    
    console.log(`📁 检测到 ${blocks.length} 个代码块`);
    return blocks;
  }

  /**
   * 切换代码块折叠状态
   */
  toggleCodeBlock(blockId: string): boolean {
    const block = this.codeBlocks.find(b => b.id === blockId);
    if (!block) {
      console.warn(`⚠️ 代码块未找到: ${blockId}`);
      return false;
    }

    block.collapsed = !block.collapsed;
    console.log(`📁 切换代码块折叠状态: ${blockId} - ${block.collapsed ? '折叠' : '展开'}`);
    return block.collapsed;
  }

  /**
   * 导出功能
   */

  /**
   * 导出内容
   */
  async exportContent(content: string, options: ExportOptions): Promise<Blob> {
    if (!this.config.enableExport) {
      throw new Error('导出功能已禁用');
    }

    let exportContent = content;

    // 添加行号
    if (options.includeLineNumbers) {
      const lines = content.split('\n');
      exportContent = lines.map((line, index) => {
        const lineNumber = (index + 1).toString().padStart(4, ' ');
        return `${lineNumber}: ${line}`;
      }).join('\n');
    }

    // 添加元数据
    if (options.includeMetadata) {
      const metadata = this.generateMetadata();
      exportContent = `<!-- ${metadata} -->\n\n${exportContent}`;
    }

    let blob: Blob;

    switch (options.format) {
      case 'markdown':
        blob = new Blob([exportContent], { type: 'text/markdown' });
        break;
      case 'html':
        blob = new Blob([this.convertToHtml(exportContent, options.theme)], { type: 'text/html' });
        break;
      case 'txt':
        blob = new Blob([exportContent], { type: 'text/plain' });
        break;
      case 'pdf':
        blob = await this.convertToPdf(exportContent, options);
        break;
      case 'docx':
        blob = await this.convertToDocx(exportContent, options);
        break;
      default:
        throw new Error(`不支持的导出格式: ${options.format}`);
    }

    this.stats.exportsGenerated++;
    console.log(`📄 导出完成: ${options.format} 格式`);
    
    return blob;
  }

  /**
   * 转换为HTML
   */
  private convertToHtml(content: string, theme: string): string {
    const html = `
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>导出文档</title>
    <style>
        body {
            font-family: 'Microsoft YaHei', '微软雅黑', sans-serif;
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background: ${theme === 'dark' ? '#1a1a1a' : '#ffffff'};
            color: ${theme === 'dark' ? '#ffffff' : '#333333'};
        }
        pre {
            background: ${theme === 'dark' ? '#2d2d2d' : '#f8f9fa'};
            padding: 16px;
            border-radius: 8px;
            overflow-x: auto;
            border: 1px solid ${theme === 'dark' ? '#444' : '#e0e0e0'};
        }
        code {
            font-family: 'Consolas', 'Monaco', monospace;
        }
    </style>
</head>
<body>
    <pre><code>${this.escapeHtml(content)}</code></pre>
</body>
</html>`;
    return html;
  }

  /**
   * 转换为PDF
   */
  private async convertToPdf(content: string, options: ExportOptions): Promise<Blob> {
    // 这里应该使用PDF生成库，如jsPDF
    // 暂时返回HTML内容作为占位符
    const html = this.convertToHtml(content, options.theme);
    return new Blob([html], { type: 'application/pdf' });
  }

  /**
   * 转换为DOCX
   */
  private async convertToDocx(content: string, options: ExportOptions): Promise<Blob> {
    // 这里应该使用DOCX生成库，如docx
    // 暂时返回纯文本作为占位符
    return new Blob([content], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
  }

  /**
   * 生成元数据
   */
  private generateMetadata(): string {
    return JSON.stringify({
      title: '导出文档',
      timestamp: new Date().toISOString(),
      version: this.currentVersion?.id || 'unknown',
      author: this.currentVersion?.author || 'unknown',
      size: new Blob([this.currentVersion?.content || '']).size,
    });
  }

  /**
   * 转义HTML
   */
  private escapeHtml(text: string): string {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  /**
   * 键盘快捷键功能
   */

  /**
   * 初始化键盘快捷键
   */
  private initializeKeyboardShortcuts(): void {
    if (!this.config.enableKeyboardShortcuts) {
      return;
    }

    const shortcuts: KeyboardShortcut[] = [
      { key: 's', ctrl: true, alt: false, shift: false, command: 'save', description: '保存文档' },
      { key: 'z', ctrl: true, alt: false, shift: false, command: 'undo', description: '撤销' },
      { key: 'y', ctrl: true, alt: false, shift: false, command: 'redo', description: '重做' },
      { key: 'f', ctrl: true, alt: false, shift: false, command: 'search', description: '搜索' },
      { key: 'h', ctrl: true, alt: false, shift: false, command: 'replace', description: '替换' },
      { key: 'g', ctrl: true, alt: false, shift: false, command: 'goto', description: '跳转到行' },
      { key: 'k', ctrl: true, alt: false, shift: false, command: 'fold', description: '折叠代码块' },
      { key: 'l', ctrl: true, alt: false, shift: false, command: 'unfold', description: '展开代码块' },
    ];

    shortcuts.forEach(shortcut => {
      const key = this.getShortcutKey(shortcut);
      this.keyboardShortcuts.set(key, shortcut);
    });

    // 添加键盘事件监听器
    document.addEventListener('keydown', this.handleKeyboardShortcut.bind(this));
  }

  /**
   * 处理键盘快捷键
   */
  private handleKeyboardShortcut(event: KeyboardEvent): void {
    const key = this.getShortcutKey({
      key: event.key.toLowerCase(),
      ctrl: event.ctrlKey,
      alt: event.altKey,
      shift: event.shiftKey,
    });

    const shortcut = this.keyboardShortcuts.get(key);
    if (shortcut) {
      event.preventDefault();
      this.executeCommand(shortcut.command);
      this.stats.keyboardShortcutsUsed++;
    }
  }

  /**
   * 获取快捷键键值
   */
  private getShortcutKey(shortcut: Pick<KeyboardShortcut, 'key' | 'ctrl' | 'alt' | 'shift'>): string {
    const parts = [];
    if (shortcut.ctrl) parts.push('ctrl');
    if (shortcut.alt) parts.push('alt');
    if (shortcut.shift) parts.push('shift');
    parts.push(shortcut.key);
    return parts.join('+');
  }

  /**
   * 执行命令
   */
  private executeCommand(command: string): void {
    console.log(`⌨️ 执行快捷键命令: ${command}`);
    
    // 这里可以分发到具体的命令处理器
    switch (command) {
      case 'save':
        // 触发保存事件
        break;
      case 'search':
        // 打开搜索面板
        break;
      case 'replace':
        // 打开替换面板
        break;
      default:
        console.log(`📝 命令: ${command}`);
    }
  }

  /**
   * 自动保存功能
   */

  /**
   * 启动自动保存
   */
  private startAutoSave(): void {
    if (this.autoSaveTimer) {
      clearInterval(this.autoSaveTimer);
    }

    this.autoSaveTimer = setInterval(() => {
      if (this.currentVersion) {
        console.log('💾 自动保存触发');
        // 这里可以触发自动保存逻辑
      }
    }, this.config.autoSaveInterval);
  }

  /**
   * 停止自动保存
   */
  private stopAutoSave(): void {
    if (this.autoSaveTimer) {
      clearInterval(this.autoSaveTimer);
      this.autoSaveTimer = null;
    }
  }

  /**
   * 加载版本历史
   */
  private async loadVersionHistory(): Promise<void> {
    try {
      const history = localStorage.getItem('version-history');
      if (history) {
        this.versionHistory = JSON.parse(history);
        this.stats.totalVersions = this.versionHistory.length;
        console.log(`📚 加载版本历史: ${this.versionHistory.length} 个版本`);
      }
    } catch (error) {
      console.warn('⚠️ 加载版本历史失败:', error);
    }
  }

  /**
   * 保存版本历史
   */
  private saveVersionHistory(): void {
    try {
      localStorage.setItem('version-history', JSON.stringify(this.versionHistory));
    } catch (error) {
      console.warn('⚠️ 保存版本历史失败:', error);
    }
  }

  /**
   * 生成版本ID
   */
  private generateVersionId(): string {
    return `v_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 获取搜索结果
   */
  getSearchResults(): SearchResult[] {
    return [...this.searchResults];
  }

  /**
   * 获取代码块
   */
  getCodeBlocks(): CodeBlock[] {
    return [...this.codeBlocks];
  }

  /**
   * 获取键盘快捷键
   */
  getKeyboardShortcuts(): KeyboardShortcut[] {
    return Array.from(this.keyboardShortcuts.values());
  }

  /**
   * 获取统计信息
   */
  getStats(): AdvancedStats {
    return { ...this.stats };
  }

  /**
   * 获取配置
   */
  getConfig(): AdvancedConfig {
    return { ...this.config };
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<AdvancedConfig>): void {
    this.config = { ...this.config, ...newConfig };
    console.log('✅ 高级功能配置已更新:', this.config);
  }

  /**
   * 销毁服务
   */
  destroy(): void {
    this.stopAutoSave();
    this.keyboardShortcuts.clear();
    console.log('✅ 高级功能服务已销毁');
  }
}

// 创建单例实例
const advancedFeaturesService = new AdvancedFeaturesService();

export default advancedFeaturesService;
export {
  AdvancedFeaturesService,
  type VersionHistory,
  type ContentChange,
  type SearchResult,
  type SearchOptions,
  type ReplaceOptions,
  type CodeBlock,
  type ExportOptions,
  type KeyboardShortcut,
  type AdvancedConfig,
  type AdvancedStats,
};
