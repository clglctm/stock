/**
 * 通用工具函数
 * ==============
 * 
 * 提供数据格式化和常用工具函数
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-09
 */

/**
 * 格式化价格
 * 
 * @param price - 价格数值
 * @param decimals - 小数位数，默认2位
 * @returns 格式化后的价格字符串
 * 
 * @example
 * formatPrice(123.456) // "123.46"
 * formatPrice(123.456, 3) // "123.456"
 */
export function formatPrice(price: number, decimals: number = 2): string {
  if (isNaN(price) || !isFinite(price)) {
    return '--';
  }
  return price.toFixed(decimals);
}

/**
 * 格式化百分比
 * 
 * @param percent - 百分比数值（如 5.2 表示 5.2%）
 * @param decimals - 小数位数，默认2位
 * @param showSign - 是否显示正负号，默认true
 * @returns 格式化后的百分比字符串
 * 
 * @example
 * formatPercent(5.23) // "+5.23%"
 * formatPercent(-2.5) // "-2.50%"
 * formatPercent(5.23, 1) // "+5.2%"
 * formatPercent(5.23, 2, false) // "5.23%"
 */
export function formatPercent(
  percent: number, 
  decimals: number = 2, 
  showSign: boolean = true
): string {
  if (isNaN(percent) || !isFinite(percent)) {
    return '--';
  }
  
  const sign = showSign && percent > 0 ? '+' : '';
  return `${sign}${percent.toFixed(decimals)}%`;
}

/**
 * 格式化置信度
 * 
 * @param confidence - 置信度（0-1之间）
 * @param decimals - 小数位数，默认1位
 * @returns 格式化后的置信度字符串
 * 
 * @example
 * formatConfidence(0.752) // "75.2%"
 * formatConfidence(0.752, 0) // "75%"
 */
export function formatConfidence(confidence: number, decimals: number = 1): string {
  if (isNaN(confidence) || !isFinite(confidence)) {
    return '--';
  }
  
  const percent = confidence * 100;
  return `${percent.toFixed(decimals)}%`;
}

/**
 * 格式化大数字（添加千位分隔符）
 * 
 * @param num - 数字
 * @returns 格式化后的字符串
 * 
 * @example
 * formatNumber(1234567.89) // "1,234,567.89"
 */
export function formatNumber(num: number): string {
  if (isNaN(num) || !isFinite(num)) {
    return '--';
  }
  
  return num.toLocaleString('zh-CN');
}

/**
 * 格式化时间戳为日期时间
 * 
 * @param timestamp - 时间戳或日期字符串
 * @param format - 格式类型：'date', 'datetime', 'time'
 * @returns 格式化后的日期时间字符串
 */
export function formatDateTime(
  timestamp: string | number | Date,
  format: 'date' | 'datetime' | 'time' = 'datetime'
): string {
  const date = new Date(timestamp);
  
  if (isNaN(date.getTime())) {
    return '--';
  }
  
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  const hours = String(date.getHours()).padStart(2, '0');
  const minutes = String(date.getMinutes()).padStart(2, '0');
  const seconds = String(date.getSeconds()).padStart(2, '0');
  
  switch (format) {
    case 'date':
      return `${year}-${month}-${day}`;
    case 'time':
      return `${hours}:${minutes}:${seconds}`;
    case 'datetime':
    default:
      return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
  }
}

/**
 * 延迟执行
 * 
 * @param ms - 延迟毫秒数
 * @returns Promise
 */
export function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * 防抖函数
 * 
 * @param func - 要执行的函数
 * @param wait - 等待时间（毫秒）
 * @returns 防抖后的函数
 */
export function debounce<T extends (...args: any[]) => any>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: NodeJS.Timeout | null = null;
  
  return function executedFunction(...args: Parameters<T>) {
    const later = () => {
      timeout = null;
      func(...args);
    };
    
    if (timeout) {
      clearTimeout(timeout);
    }
    timeout = setTimeout(later, wait);
  };
}

/**
 * 节流函数
 * 
 * @param func - 要执行的函数
 * @param limit - 时间限制（毫秒）
 * @returns 节流后的函数
 */
export function throttle<T extends (...args: any[]) => any>(
  func: T,
  limit: number
): (...args: Parameters<T>) => void {
  let inThrottle: boolean;
  
  return function executedFunction(...args: Parameters<T>) {
    if (!inThrottle) {
      func(...args);
      inThrottle = true;
      setTimeout(() => (inThrottle = false), limit);
    }
  };
}

/**
 * 估算剩余时间
 * 
 * @param completed - 已完成数量
 * @param total - 总数量
 * @param elapsedMs - 已耗时（毫秒）
 * @returns 预计剩余时间（毫秒）
 */
export function estimateRemainingTime(
  completed: number,
  total: number,
  elapsedMs: number
): number {
  if (completed === 0) return 0;
  const avgTimePerItem = elapsedMs / completed;
  const remaining = total - completed;
  return Math.round(avgTimePerItem * remaining);
}

/**
 * 格式化持续时间
 * 
 * @param ms - 毫秒数
 * @returns 格式化后的时间字符串
 * 
 * @example
 * formatDuration(65000) // "1分5秒"
 * formatDuration(3665000) // "1小时1分5秒"
 */
export function formatDuration(ms: number): string {
  if (ms < 1000) {
    return '不到1秒';
  }
  
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  
  if (hours > 0) {
    const m = minutes % 60;
    const s = seconds % 60;
    return `${hours}小时${m}分${s}秒`;
  } else if (minutes > 0) {
    const s = seconds % 60;
    return `${minutes}分${s}秒`;
  } else {
    return `${seconds}秒`;
  }
}

/**
 * 生成带序号的文件名
 * 如果目录中有同名文件，自动添加序号
 * 
 * @param baseFilename - 基础文件名（不含扩展名）
 * @param extension - 文件扩展名（默认 'csv'）
 * @returns 生成的文件名
 * 
 * @example
 * generateFilenameWithSequence('2025-01-14', 'csv') // "2025-01-14.csv" 或 "2025-01-14_1.csv"
 */
export function generateFilenameWithSequence(
  baseFilename: string,
  extension: string = 'csv'
): string {
  const today = new Date().toISOString().split('T')[0];
  const storageKey = `csv_export_count_${baseFilename}`;
  
  // 使用 localStorage 跟踪同一天的导出次数
  const stored = localStorage.getItem(storageKey);
  const lastDate = localStorage.getItem(`csv_export_last_date_${baseFilename}`);
  
  // 如果今天是新的一天，重置计数
  let count = 0;
  if (lastDate === today && stored) {
    count = parseInt(stored, 10);
  } else {
    // 新的一天，重置计数
    localStorage.setItem(`csv_export_last_date_${baseFilename}`, today);
  }
  
  // 生成文件名
  // 第一次导出：2025-01-14.csv
  // 第二次导出：2025-01-14_1.csv
  // 第三次导出：2025-01-14_2.csv
  let filename: string;
  if (count === 0) {
    filename = `${baseFilename}.${extension}`;
  } else {
    filename = `${baseFilename}_${count}.${extension}`;
  }
  
  // 增加计数并保存（下次导出时使用）
  count++;
  localStorage.setItem(storageKey, count.toString());
  
  return filename;
}

/**
 * 下载CSV文件
 * 
 * @param data - 数据数组
 * @param filename - 文件名（可以是基础文件名，会自动添加序号）
 * @param headers - 表头数组
 * @param autoSequence - 是否自动添加序号（默认true）
 */
export function downloadCSV(
  data: any[],
  filename: string,
  headers: string[],
  autoSequence: boolean = true
): void {
  // 构建CSV内容
  const csvRows = [];
  
  // 添加表头
  csvRows.push(headers.join(','));
  
  // 添加数据行
  for (const row of data) {
    const values = headers.map(header => {
      const value = row[header];
      // 处理包含逗号、引号或换行的值
      const cellStr = String(value || '');
      if (cellStr.includes(',') || cellStr.includes('"') || cellStr.includes('\n')) {
        return `"${cellStr.replace(/"/g, '""')}"`;
      }
      return cellStr;
    });
    csvRows.push(values.join(','));
  }
  
  // 如果需要自动添加序号，处理文件名
  let finalFilename = filename;
  if (autoSequence) {
    // 提取基础文件名（不含扩展名）
    const nameWithoutExt = filename.replace(/\.csv$/i, '');
    finalFilename = generateFilenameWithSequence(nameWithoutExt, 'csv');
  }
  
  // 创建Blob并下载
  const csvContent = '\uFEFF' + csvRows.join('\n'); // 添加BOM以支持中文
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const link = document.createElement('a');
  const url = URL.createObjectURL(blob);
  
  link.setAttribute('href', url);
  link.setAttribute('download', finalFilename);
  link.style.visibility = 'hidden';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  
  // 清理 URL 对象
  setTimeout(() => URL.revokeObjectURL(url), 100);
}

