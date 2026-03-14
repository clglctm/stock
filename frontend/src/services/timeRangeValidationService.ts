/**
 * 时间范围验证服务
 * ==================
 * 
 * 提供智能时间范围验证和建议功能，解决用户选择未来日期导致的数据获取失败问题
 * 
 * 主要功能：
 * 1. 实时验证用户选择的时间范围
 * 2. 提供数据源可用时间范围查询
 * 3. 生成智能时间范围建议
 * 4. 处理时间范围自动调整
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

// API基础URL
const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 类型定义
export interface DateRange {
  startDate: string;
  endDate: string;
}

export interface TimeRangeValidationResult {
  isValid: boolean;
  message: string;
  adjustedRange?: DateRange;
  suggestions?: TimeRangeSuggestion[];
}

export interface TimeRangeSuggestion {
  name: string;
  startDate: string;
  endDate: string;
  description: string;
}

export interface DataSourceTimeRange {
  earliest_date: string;
  latest_date: string;
  status: 'online' | 'offline' | 'limited';
  last_check: string;
}

export interface TimeRangeValidationOptions {
  maxDays?: number;
  allowFutureDates?: boolean;
  requireDataSourceCheck?: boolean;
}

// 时间范围验证服务类
class TimeRangeValidationService {
  private baseURL: string;
  private cache: Map<string, any> = new Map();
  private cacheTimeout = 5 * 60 * 1000; // 5分钟缓存

  constructor() {
    this.baseURL = API_BASE_URL;
  }

  /**
   * 验证时间范围
   */
  async validateTimeRange(
    range: DateRange,
    options: TimeRangeValidationOptions = {}
  ): Promise<TimeRangeValidationResult> {
    try {
      const {
        maxDays = 365 * 5, // 默认最大5年
        allowFutureDates = false,
        requireDataSourceCheck = true
      } = options;

      // 基础验证
      const basicValidation = this.validateBasicTimeRange(range, maxDays, allowFutureDates);
      if (!basicValidation.isValid) {
        return basicValidation;
      }

      // 数据源验证（如果需要）
      if (requireDataSourceCheck) {
        const dataSourceValidation = await this.validateDataSourceTimeRange(range);
        if (!dataSourceValidation.isValid) {
          return dataSourceValidation;
        }
      }

      return {
        isValid: true,
        message: '时间范围验证通过',
        suggestions: this.generateTimeRangeSuggestions()
      };

    } catch (error) {
      console.error('时间范围验证失败:', error);
      return {
        isValid: false,
        message: `验证失败: ${error instanceof Error ? error.message : '未知错误'}`,
        suggestions: this.generateTimeRangeSuggestions()
      };
    }
  }

  /**
   * 基础时间范围验证
   */
  private validateBasicTimeRange(
    range: DateRange,
    maxDays: number,
    allowFutureDates: boolean
  ): TimeRangeValidationResult {
    const { startDate, endDate } = range;

    // 检查日期格式
    if (!this.isValidDate(startDate) || !this.isValidDate(endDate)) {
      return {
        isValid: false,
        message: '日期格式错误，请使用YYYY-MM-DD格式',
        suggestions: this.generateTimeRangeSuggestions()
      };
    }

    const start = new Date(startDate);
    const end = new Date(endDate);
    const today = new Date();
    today.setHours(23, 59, 59, 999); // 设置为今天的最后一刻

    // 检查日期逻辑
    if (start > end) {
      return {
        isValid: false,
        message: '开始日期不能晚于结束日期',
        suggestions: this.generateTimeRangeSuggestions()
      };
    }

    // 检查未来日期（包括今天，因为今天的数据可能还没有更新）
    if (!allowFutureDates && end >= today) {
      const yesterday = new Date(today);
      yesterday.setDate(yesterday.getDate() - 1);
      const adjustedEnd = this.formatDate(yesterday);
      return {
        isValid: false,
        message: '结束日期不能是今天或未来日期，股票数据通常需要等待交易日结束后才能获取',
        adjustedRange: {
          startDate,
          endDate: adjustedEnd
        },
        suggestions: this.generateTimeRangeSuggestions()
      };
    }

    // 检查时间跨度
    const daysDiff = Math.ceil((end.getTime() - start.getTime()) / (1000 * 60 * 60 * 24));
    if (daysDiff > maxDays) {
      return {
        isValid: false,
        message: `时间跨度不能超过${Math.floor(maxDays / 365)}年`,
        suggestions: this.generateTimeRangeSuggestions()
      };
    }

    return {
      isValid: true,
      message: '基础验证通过'
    };
  }

  /**
   * 数据源时间范围验证
   */
  private async validateDataSourceTimeRange(range: DateRange): Promise<TimeRangeValidationResult> {
    try {
      const dataSourceRange = await this.getDataSourceTimeRange();
      
      if (!dataSourceRange) {
        return {
          isValid: true,
          message: '数据源状态未知，跳过数据源验证'
        };
      }

      const { earliest_date, latest_date, status } = dataSourceRange;

      if (status === 'offline') {
        return {
          isValid: false,
          message: '数据源当前不可用，请稍后重试',
          suggestions: this.generateTimeRangeSuggestions()
        };
      }

      const start = new Date(range.startDate);
      const end = new Date(range.endDate);
      const earliest = new Date(earliest_date);
      const latest = new Date(latest_date);

      // 检查是否超出数据源范围
      if (start < earliest || end > latest) {
        const adjustedRange: DateRange = {
          startDate: start < earliest ? earliest_date : range.startDate,
          endDate: end > latest ? latest_date : range.endDate
        };

        return {
          isValid: false,
          message: `时间范围超出数据源可用范围 (${earliest_date} 至 ${latest_date})`,
          adjustedRange,
          suggestions: this.generateTimeRangeSuggestions()
        };
      }

      return {
        isValid: true,
        message: '数据源验证通过'
      };

    } catch (error) {
      console.warn('数据源验证失败:', error);
      return {
        isValid: true,
        message: '数据源验证跳过，使用基础验证结果'
      };
    }
  }

  /**
   * 获取数据源时间范围
   */
  async getDataSourceTimeRange(): Promise<DataSourceTimeRange | null> {
    const cacheKey = 'dataSourceTimeRange';
    const cached = this.cache.get(cacheKey);
    
    if (cached && Date.now() - cached.timestamp < this.cacheTimeout) {
      return cached.data;
    }

    try {
      const response = await fetch(`${this.baseURL}/api/v1/data-source-status/time-range`);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (result.success && result.data) {
        const timeRanges = result.data.time_ranges;
        const akshareInfo = timeRanges.akshare;
        
        if (akshareInfo) {
          const dataSourceRange: DataSourceTimeRange = {
            earliest_date: akshareInfo.earliest_date,
            latest_date: akshareInfo.latest_date,
            status: akshareInfo.status || 'online',
            last_check: new Date().toISOString()
          };

          // 缓存结果
          this.cache.set(cacheKey, {
            data: dataSourceRange,
            timestamp: Date.now()
          });

          return dataSourceRange;
        }
      }

      return null;

    } catch (error) {
      console.warn('获取数据源时间范围失败:', error);
      return null;
    }
  }

  /**
   * 生成时间范围建议
   */
  private generateTimeRangeSuggestions(): TimeRangeSuggestion[] {
    const today = new Date();
    
    // 计算不同时间范围的起始日期
    const threeYearsAgo = new Date(today);
    threeYearsAgo.setFullYear(today.getFullYear() - 3);
    
    const oneYearAgo = new Date(today);
    oneYearAgo.setFullYear(today.getFullYear() - 1);
    
    const oneWeekAgo = new Date(today);
    oneWeekAgo.setDate(today.getDate() - 7);

    return [
      {
        name: '当天',
        startDate: this.formatDate(today),
        endDate: this.formatDate(today),
        description: '适合日内分析'
      },
      {
        name: '最近一周',
        startDate: this.formatDate(oneWeekAgo),
        endDate: this.formatDate(today),
        description: '适合短期分析'
      },
      {
        name: '最近一年',
        startDate: this.formatDate(oneYearAgo),
        endDate: this.formatDate(today),
        description: '适合中期分析'
      },
      {
        name: '最近三年',
        startDate: this.formatDate(threeYearsAgo),
        endDate: this.formatDate(today),
        description: '适合长期分析'
      }
    ];
  }

  /**
   * 自动调整时间范围
   */
  autoAdjustTimeRange(range: DateRange): DateRange {
    const today = new Date();
    const adjustedRange: DateRange = { ...range };

    // 如果结束日期是未来日期，调整为今天
    const endDate = new Date(range.endDate);
    if (endDate > today) {
      adjustedRange.endDate = this.formatDate(today);
    }

    // 如果开始日期晚于结束日期，调整开始日期
    const startDate = new Date(adjustedRange.startDate);
    const adjustedEndDate = new Date(adjustedRange.endDate);
    if (startDate > adjustedEndDate) {
      const newStartDate = new Date(adjustedEndDate);
      newStartDate.setDate(newStartDate.getDate() - 30); // 默认30天范围
      adjustedRange.startDate = this.formatDate(newStartDate);
    }

    return adjustedRange;
  }

  /**
   * 验证日期格式
   */
  private isValidDate(dateString: string): boolean {
    const regex = /^\d{4}-\d{2}-\d{2}$/;
    if (!regex.test(dateString)) {
      return false;
    }

    const date = new Date(dateString);
    return date instanceof Date && !isNaN(date.getTime());
  }

  /**
   * 格式化日期
   */
  private formatDate(date: Date): string {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  /**
   * 清除缓存
   */
  clearCache(): void {
    this.cache.clear();
  }
}

// 创建单例实例
const timeRangeValidationService = new TimeRangeValidationService();

export default timeRangeValidationService;
