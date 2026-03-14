/**
 * AI报告服务
 * ===========
 * 
 * 功能：
 * - 获取AI分析报告
 * - 触发报告生成
 * - 保存用户编辑的报告
 * - 轮询报告生成状态
 */

const API_BASE_URL = 'http://127.0.0.1:8000';

export interface AIReport {
  stock_code: string;
  stock_name: string;
  analysis_report: string | null;
  report_status: 'empty' | 'generating' | 'completed' | 'failed';
  generation_started_at: string | null;
  generation_completed_at: string | null;
  generation_error: string | null;
  updated_at: string;
  created_at: string;
}

export interface GenerateReportRequest {
  stock_code: string;
  stock_name: string;
  force_regenerate?: boolean;
}

export interface GenerateReportResponse {
  stock_code: string;
  report_status: string;
  message: string;
  updated_at: string | null;
}

export interface UpdateContentRequest {
  analysis_report: string;
}

class AIReportService {
  private baseURL: string;
  private pollingIntervals: Map<string, NodeJS.Timeout>;

  constructor() {
    this.baseURL = `${API_BASE_URL}/api/v1/ai-reports`;
    this.pollingIntervals = new Map();
  }

  /**
   * 获取AI报告
   */
  async getReport(stockCode: string): Promise<AIReport | null> {
    try {
      const response = await fetch(`${this.baseURL}/${stockCode}`);
      
      if (response.status === 404) {
        return null;
      }
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
      
    } catch (error) {
      console.error('获取AI报告失败:', error);
      throw error;
    }
  }

  /**
   * 生成AI报告
   */
  async generateReport(request: GenerateReportRequest): Promise<GenerateReportResponse> {
    try {
      const response = await fetch(`${this.baseURL}/${request.stock_code}/generate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
      
    } catch (error) {
      console.error('生成AI报告失败:', error);
      throw error;
    }
  }

  /**
   * 更新报告内容（用户编辑）- 增强版，支持重试和验证
   */
  async updateReportContent(
    stockCode: string, 
    content: string,
    retryCount: number = 3
  ): Promise<AIReport> {
    let lastError: Error | null = null;
    
    // 验证输入参数
    if (!stockCode || !stockCode.trim()) {
      throw new Error('股票代码不能为空');
    }
    
    if (!content || !content.trim()) {
      throw new Error('报告内容不能为空');
    }
    
    // 重试循环
    for (let attempt = 0; attempt <= retryCount; attempt++) {
      try {
        console.log(`尝试保存报告内容 (第${attempt + 1}次):`, stockCode);
        
        const response = await fetch(`${this.baseURL}/${stockCode}/content`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ analysis_report: content }),
        });
        
        if (!response.ok) {
          const errorText = await response.text().catch(() => 'Unknown error');
          throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
        }
        
        const data = await response.json();
        
        // 验证返回数据
        if (!data || !data.analysis_report) {
          throw new Error('服务器返回的数据格式无效');
        }
        
        // 验证保存的内容是否一致
        if (data.analysis_report !== content) {
          console.warn('保存的内容与原始内容不完全一致，但保存成功');
        }
        
        console.log('报告内容保存成功:', stockCode);
        return data;
        
      } catch (error) {
        lastError = error instanceof Error ? error : new Error(String(error));
        console.error(`保存报告内容失败 (第${attempt + 1}次):`, lastError.message);
        
        // 如果是最后一次尝试，抛出错误
        if (attempt === retryCount) {
          throw lastError;
        }
        
        // 判断是否应该重试
        const shouldRetry = this.shouldRetryError(lastError);
        if (!shouldRetry) {
          throw lastError;
        }
        
        // 等待后重试
        const delay = Math.min(1000 * Math.pow(2, attempt), 5000); // 指数退避，最大5秒
        console.log(`等待 ${delay}ms 后重试...`);
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }
    
    throw lastError || new Error('未知错误');
  }

  /**
   * 判断错误是否应该重试
   */
  private shouldRetryError(error: Error): boolean {
    const message = error.message.toLowerCase();
    
    // 网络相关错误 - 可重试
    if (message.includes('fetch') || message.includes('network') || 
        message.includes('timeout') || message.includes('connection') ||
        message.includes('failed to fetch')) {
      return true;
    }
    
    // HTTP 5xx 错误 - 可重试
    if (message.includes('status: 5')) {
      return true;
    }
    
    // HTTP 429 (Too Many Requests) - 可重试
    if (message.includes('status: 429')) {
      return true;
    }
    
    // 其他错误 - 不重试
    return false;
  }

  /**
   * 开始轮询报告状态（使用递归setTimeout实现真正的递增间隔）
   */
  startPolling(
    stockCode: string,
    onStatusChange: (report: AIReport) => void,
    onComplete: (report: AIReport) => void,
    onError: (error: string) => void
  ): void {
    // 清除已有的轮询
    this.stopPolling(stockCode);
    
    let pollCount = 0;
    const maxPolls = 60; // 最多轮询60次（约5分钟）
    let currentInterval = 2000; // 初始2秒
    
    const poll = async () => {
      try {
        pollCount++;
        console.log(`[轮询 #${pollCount}] 检查报告状态: ${stockCode}, 间隔: ${currentInterval}ms`);
        
        // 获取报告状态
        const report = await this.getReport(stockCode);
        
        if (!report) {
          console.error('[轮询失败] 报告不存在');
          onError('报告不存在');
          this.stopPolling(stockCode);
          return;
        }
        
        // 状态更新回调
        onStatusChange(report);
        
        // 根据状态决定下一步
        if (report.report_status === 'completed') {
          console.log(`[轮询完成] 报告生成成功: ${stockCode}`);
          onComplete(report);
          this.stopPolling(stockCode);
          return;
        } else if (report.report_status === 'failed') {
          console.error(`[轮询失败] 报告生成失败: ${stockCode}, 错误: ${report.generation_error}`);
          onError(report.generation_error || '生成失败');
          this.stopPolling(stockCode);
          return;
        } else if (pollCount >= maxPolls) {
          console.warn(`[轮询超时] 已轮询${maxPolls}次: ${stockCode}`);
          onError('生成超时，请刷新页面后重试');
          this.stopPolling(stockCode);
          return;
        }
        
        // 继续轮询，使用递增的间隔
        currentInterval = Math.min(currentInterval + 500, 5000); // 每次+500ms，最大5秒
        console.log(`[轮询] 下次轮询间隔: ${currentInterval}ms`);
        
        const timeoutId = setTimeout(poll, currentInterval);
        this.pollingIntervals.set(stockCode, timeoutId as any);
        
      } catch (error) {
        console.error('[轮询异常]', error);
        onError(error instanceof Error ? error.message : '轮询失败');
        this.stopPolling(stockCode);
      }
    };
    
    // 初次立即执行
    poll();
  }

  /**
   * 停止轮询
   */
  stopPolling(stockCode: string): void {
    const intervalId = this.pollingIntervals.get(stockCode);
    if (intervalId) {
      clearInterval(intervalId);
      this.pollingIntervals.delete(stockCode);
    }
  }

  /**
   * 停止所有轮询
   */
  stopAllPolling(): void {
    this.pollingIntervals.forEach((intervalId) => {
      clearInterval(intervalId);
    });
    this.pollingIntervals.clear();
  }

  /**
   * 通过行业名称获取行业报告
   */
  async getIndustryReportByName(industryName: string): Promise<AIReport | null> {
    try {
      const response = await fetch(`${this.baseURL}/industry/${encodeURIComponent(industryName)}`);
      
      if (response.status === 404) {
        return null;
      }
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
      
    } catch (error) {
      console.error('获取行业报告失败:', error);
      throw error;
    }
  }

  /**
   * 生成行业报告（流式输出）
   * 注意：行业报告使用专用的行业报告生成端点
   */
  async generateIndustryReport(
    industryId: string,
    industryName: string,
    onChunk: (chunk: string) => void,
    onComplete: () => void,
    onError: (error: string) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/ai-reports/industry/${encodeURIComponent(industryId)}/generate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: industryId,
          stock_name: industryName
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('无法读取响应流');
      }

      while (true) {
        const { done, value } = await reader.read();
        
        if (done) {
          onComplete();
          break;
        }

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            try {
              const parsed = JSON.parse(data);
              if (parsed.type === 'content' && parsed.chunk) {
                onChunk(parsed.chunk);
              } else if (parsed.type === 'error') {
                onError(parsed.error || '生成失败');
                return;
              }
            } catch (e) {
              // 忽略解析错误
            }
          }
        }
      }
      
    } catch (error) {
      console.error('生成行业报告失败:', error);
      onError(error instanceof Error ? error.message : '生成失败');
      throw error;
    }
  }

  /**
   * 更新行业报告内容（如果不存在则创建）
   */
  async updateIndustryReport(
    industryId: string,
    content: string,
    industryName?: string
  ): Promise<AIReport> {
    try {
      // 构建URL，如果提供了industry_name则添加为查询参数
      let url = `${this.baseURL}/industry/${industryId}`;
      if (industryName) {
        url += `?industry_name=${encodeURIComponent(industryName)}`;
      }
      
      const response = await fetch(url, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ analysis_report: content }),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
      
    } catch (error) {
      console.error('更新行业报告内容失败:', error);
      throw error;
    }
  }
}

// 导出单例
export const aiReportService = new AIReportService();
export default aiReportService;

