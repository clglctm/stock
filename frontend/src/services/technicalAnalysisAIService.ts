/**
 * 技术分析AI分析服务
 * ===================
 * 
 * 功能特性：
 * - 技术指标数据获取和处理
 * - AI分析提示词构建
 * - 流式AI分析服务调用
 * - 技术分析报告生成
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { UnifiedChartData } from './unifiedDataService';
import { 
  technicalAnalysisPromptTemplate, 
  EnhancedIndicatorData, 
  StockInfo 
} from './technicalAnalysisPromptTemplate';
import { 
  enhancedTechnicalIndicatorService 
} from './enhancedTechnicalIndicatorService';

const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 技术指标数据接口
export interface TechnicalIndicatorData {
  macd?: {
    dif: number[];
    dea: number[];
    macdHist: number[];
  };
  rsi?: {
    values: number[];
    period: number;
  };
  kdj?: {
    k: number[];
    d: number[];
    j: number[];
  };
  bollinger?: {
    upper: number[];
    middle: number[];
    lower: number[];
  };
}

// AI分析请求参数（增强版）
export interface TechnicalAnalysisRequest {
  stockCode: string;
  stockName: string;
  model: 'deepseek' | 'qwen';
  indicatorData: EnhancedIndicatorData;
  currentPrice: number;
  customPrompt?: string;
}

// AI分析响应
export interface TechnicalAnalysisResponse {
  success: boolean;
  data?: {
    analysis: string;
    recommendation: '买入' | '卖出' | '持有';
    confidence: number;
    reasoning: string;
  };
  error?: string;
}

// 技术分析AI服务类
class TechnicalAnalysisAIService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 提取增强的技术指标数据
   */
  extractIndicatorData(unifiedData: UnifiedChartData, currentPrice: number): EnhancedIndicatorData {
    return enhancedTechnicalIndicatorService.extractEnhancedIndicatorData(unifiedData, currentPrice);
  }

  /**
   * 构建专业的技术分析提示词
   * 使用15年经验证券分析师角色模板
   */
  buildAnalysisPrompt(request: TechnicalAnalysisRequest): string {
    const { stockCode, stockName, currentPrice, indicatorData } = request;
    
    // 格式化股票信息
    const stockInfo: StockInfo = technicalAnalysisPromptTemplate.formatStockInfo(
      stockCode, 
      stockName, 
      currentPrice
    );
    
    // 构建专业提示词
    return technicalAnalysisPromptTemplate.buildProfessionalPrompt(stockInfo, indicatorData);
  }

  /**
   * 生成专业的技术分析报告
   * 使用增强的数据提取和专业提示词模板
   */
  async generateProfessionalAnalysis(
    stockCode: string,
    stockName: string,
    unifiedData: UnifiedChartData,
    currentPrice: number,
    model: 'deepseek' | 'qwen' = 'deepseek'
  ): Promise<TechnicalAnalysisResponse> {
    try {
      console.log('开始生成专业技术分析报告:', stockCode);

      // 1. 提取增强的技术指标数据
      const indicatorData = this.extractIndicatorData(unifiedData, currentPrice);
      
      // 2. 验证数据
      if (!enhancedTechnicalIndicatorService.validateIndicatorData(indicatorData)) {
        throw new Error('技术指标数据验证失败');
      }

      // 3. 构建分析请求
      const request: TechnicalAnalysisRequest = {
        stockCode,
        stockName,
        model,
        indicatorData,
        currentPrice
      };

      // 4. 执行技术分析
      return await this.performTechnicalAnalysis(request);

    } catch (error) {
      console.error('生成专业技术分析报告失败:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : '专业技术分析报告生成失败'
      };
    }
  }

  /**
   * 验证技术指标数据
   */
  validateIndicatorData(data: EnhancedIndicatorData): boolean {
    return enhancedTechnicalIndicatorService.validateIndicatorData(data);
  }

  /**
   * 获取技术指标数据摘要
   */
  getIndicatorDataSummary(data: EnhancedIndicatorData): string {
    return enhancedTechnicalIndicatorService.getIndicatorDataSummary(data);
  }

  /**
   * 执行技术分析AI分析（增强版，带详细验证和错误处理）
   */
  async performTechnicalAnalysis(request: TechnicalAnalysisRequest): Promise<TechnicalAnalysisResponse> {
    // 创建AbortController用于超时控制
    const controller = new AbortController();
    const TIMEOUT_MS = 300000; // 5分钟超时（AI分析可能需要较长时间）
    const timeoutId = setTimeout(() => {
      console.warn('AI分析请求超时，取消请求');
      controller.abort();
    }, TIMEOUT_MS);

    try {
      console.log('开始技术分析AI分析:', request.stockCode);

      // 验证请求参数
      if (!request.stockCode || !request.stockName) {
        throw new Error('股票代码和名称不能为空');
      }

      // 构建提示词
      const prompt = request.customPrompt || this.buildAnalysisPrompt(request);
      
      if (!prompt || prompt.trim().length === 0) {
        throw new Error('无法生成有效的分析提示词');
      }

      console.log('发送AI分析请求，提示词长度:', prompt.length);

      // 调用AI分析服务，添加超时控制
      const response = await fetch(`${this.baseURL}/api/v1/analysis/ai/enhanced-stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: request.stockCode,
          stock_name: request.stockName,
          model: request.model,
          analysis_type: 'comprehensive',
          custom_prompt: prompt,
          streaming_config: {
            buffer_size: 1024,
            validation_enabled: true,
            error_recovery: true,
            performance_monitoring: true
          }
        }),
        signal: controller.signal,
      });

      // 清除超时定时器（请求已成功发起）
      clearTimeout(timeoutId);

      if (!response.ok) {
        const errorText = await response.text().catch(() => 'Unknown error');
        throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('无法获取响应流');
      }

      let analysisResult = '';
      let buffer = '';
      let chunkCount = 0;
      let lastChunkTime = Date.now();
      const CHUNK_TIMEOUT_MS = 60000; // 单个数据块超时时间：60秒
      let chunkTimeoutId: NodeJS.Timeout | null = null;
      
      try {
        // 重置块超时定时器
        const resetChunkTimeout = () => {
          if (chunkTimeoutId) {
            clearTimeout(chunkTimeoutId);
          }
          chunkTimeoutId = setTimeout(() => {
            console.warn('长时间未收到数据块，可能连接已断开');
            reader.cancel();
          }, CHUNK_TIMEOUT_MS);
        };

        resetChunkTimeout();

        while (true) {
          try {
            const { done, value } = await reader.read();
            
            // 重置块超时定时器（收到数据）
            if (chunkTimeoutId) {
              clearTimeout(chunkTimeoutId);
            }

            if (done) {
              console.log('流式响应读取完成');
              break;
            }

            const chunk = decoder.decode(value, { stream: true });
            buffer += chunk;
            analysisResult += chunk;
            chunkCount++;
            lastChunkTime = Date.now();
            
            // 重置块超时定时器
            resetChunkTimeout();
            
            // 防止无限循环
            if (chunkCount > 10000) {
              console.warn('响应流过长，可能存在问题');
              break;
            }
          } catch (readError) {
            if (readError instanceof Error && readError.name === 'AbortError') {
              console.warn('读取流被中断');
              break;
            }
            throw readError;
          }
        }
      } finally {
        if (chunkTimeoutId) {
          clearTimeout(chunkTimeoutId);
        }
        reader.releaseLock();
      }

      console.log('AI响应接收完成，总长度:', analysisResult.length, '块数:', chunkCount);

      // 验证响应内容
      if (!analysisResult || analysisResult.trim().length === 0) {
        // 如果响应为空，可能是后台还在处理，返回特殊错误
        console.warn('AI服务返回空响应，可能后台还在处理中');
        return {
          success: false,
          error: 'AI分析响应为空，可能后台正在处理，请稍后刷新页面查看结果'
        };
      }

      // 解析SSE格式的数据，提取实际内容
      let actualContent = this.extractContentFromSSE(analysisResult);
      
      console.log('提取的实际内容长度:', actualContent.length);
      
      // 验证提取的内容
      if (!actualContent || actualContent.trim().length === 0) {
        console.warn('从SSE中提取的内容为空，使用原始响应');
        // 如果SSE解析失败，尝试直接使用原始响应
        const fallbackContent = analysisResult.replace(/^data: /gm, '').replace(/\n\n/g, '\n');
        if (fallbackContent.trim().length > 0) {
          actualContent = fallbackContent;
        } else {
          // 如果还是为空，可能是后台还在处理
          return {
            success: false,
            error: '无法从AI响应中提取有效内容，可能后台正在处理，请稍后刷新页面查看结果'
          };
        }
      }
      
      // 解析分析结果
      const parsedResult = this.parseAnalysisResult(actualContent);

      // 验证解析结果
      if (!parsedResult || !parsedResult.analysis || parsedResult.analysis.trim().length === 0) {
        return {
          success: false,
          error: 'AI分析结果解析失败，内容为空。可能后台正在处理，请稍后刷新页面查看结果'
        };
      }

      console.log('技术分析AI分析成功完成:', {
        analysisLength: parsedResult.analysis.length,
        recommendation: parsedResult.recommendation,
        confidence: parsedResult.confidence
      });

      return {
        success: true,
        data: parsedResult
      };

    } catch (error) {
      clearTimeout(timeoutId);
      
      // 检查是否是AbortError（超时）
      if (error instanceof Error && error.name === 'AbortError') {
        console.error('AI分析请求超时或被取消');
        return {
          success: false,
          error: 'AI分析请求超时，但后台可能仍在处理中，请稍后刷新页面查看结果'
        };
      }

      console.error('技术分析AI分析失败:', error);
      const errorMessage = error instanceof Error ? error.message : '技术分析AI分析失败';
      
      // 对于某些网络错误，提示可能后台还在处理
      if (errorMessage.includes('network') || errorMessage.includes('fetch') || 
          errorMessage.includes('Failed to fetch') || errorMessage.includes('网络')) {
        return {
          success: false,
          error: `${errorMessage}。可能后台仍在处理中，请稍后刷新页面查看结果`
        };
      }
      
      return {
        success: false,
        error: errorMessage
      };
    }
  }

  /**
   * 执行流式技术分析AI分析
   */
  async performStreamingTechnicalAnalysis(
    request: TechnicalAnalysisRequest,
    onChunk?: (chunk: string) => void,
    onComplete?: (result: string) => void,
    onError?: (error: string) => void
  ): Promise<void> {
    try {
      console.log('🚀 开始流式技术分析AI分析:', request.stockCode);
      console.log('📊 请求参数:', request);

      // 构建提示词
      const prompt = request.customPrompt || this.buildAnalysisPrompt(request);

      // 调用AI分析服务
      const response = await fetch(`${this.baseURL}/api/v1/analysis/ai/enhanced-stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: request.stockCode,
          stock_name: request.stockName,
          model: request.model,
          analysis_type: 'comprehensive',
          custom_prompt: prompt,
          streaming_config: {
            buffer_size: 1024,
            validation_enabled: true,
            error_recovery: true,
            performance_monitoring: true
          }
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('无法获取响应流');
      }

      let analysisResult = '';
      let buffer = '';
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        buffer += chunk;
        analysisResult += chunk;

        // 解析SSE格式的数据
        const lines = buffer.split('\n');
        buffer = lines.pop() || ''; // 保留最后一个不完整的行

        for (const line of lines) {
          if (line.trim() === '') continue;
          
          if (line.startsWith('data: ')) {
            try {
              const jsonStr = line.substring(6); // 移除 'data: ' 前缀
              const data = JSON.parse(jsonStr);
              
              console.log('🔍 解析到SSE数据:', data);
              
              if (data.type === 'content' && data.chunk) {
                console.log('✅ 发送流式内容块:', data.chunk);
                // 调用流式回调，传递解析后的内容
                if (onChunk) {
                  onChunk(data.chunk);
                }
              } else {
                console.log('⚠️ 忽略非内容数据:', data.type);
              }
            } catch (error) {
              console.warn('❌ 解析SSE数据失败:', error, '原始数据:', line);
            }
          }
        }
      }

      // 调用完成回调
      if (onComplete) {
        onComplete(analysisResult);
      }

    } catch (error) {
      console.error('流式技术分析AI分析失败:', error);
      if (onError) {
        onError(error instanceof Error ? error.message : '流式技术分析AI分析失败');
      }
    }
  }

  /**
   * 从SSE格式数据中提取实际内容
   */
  private extractContentFromSSE(sseData: string): string {
    const lines = sseData.split('\n');
    let content = '';
    
    for (const line of lines) {
      if (line.trim() === '') continue;
      
      if (line.startsWith('data: ')) {
        try {
          const jsonStr = line.substring(6); // 移除 'data: ' 前缀
          const data = JSON.parse(jsonStr);
          
          if (data.type === 'content' && data.chunk) {
            content += data.chunk;
          }
        } catch (error) {
          console.warn('解析SSE数据失败:', error, '原始数据:', line);
        }
      }
    }
    
    return content;
  }

  /**
   * 解析分析结果（增强版，带验证和错误处理）
   */
  private parseAnalysisResult(result: string): TechnicalAnalysisResponse['data'] {
    try {
      // 验证输入
      if (!result || result.trim().length === 0) {
        console.warn('分析结果为空，返回默认值');
        return {
          analysis: '分析结果为空，请重试',
          recommendation: '持有',
          confidence: 50,
          reasoning: '分析结果为空'
        };
      }

      console.log('开始解析分析结果，长度:', result.length);
      
      let analysis = '';
      let recommendation: '买入' | '卖出' | '持有' = '持有';
      let confidence = 50;
      let reasoning = '';

      // 查找操作建议
      const recommendationMatch = result.match(/(买入|卖出|持有)/);
      if (recommendationMatch) {
        recommendation = recommendationMatch[1] as '买入' | '卖出' | '持有';
      }

      // 查找概率
      const confidenceMatch = result.match(/(\d+)%/);
      if (confidenceMatch) {
        confidence = parseInt(confidenceMatch[1]);
      }

      // 提取分析总结 - 改进的匹配逻辑
      const analysisMatch = result.match(/\*\*分析总结\*\*[：:]\s*(.+?)(?=\*\*|$)/s);
      if (analysisMatch) {
        analysis = analysisMatch[1].trim();
      } else {
        // 尝试其他模式
        const altAnalysisMatch = result.match(/## 分析总结[：:]\s*(.+?)(?=##|$)/s);
        if (altAnalysisMatch) {
          analysis = altAnalysisMatch[1].trim();
        } else {
          // 如果都没有找到，取前500字符作为分析
          analysis = result.substring(0, Math.min(500, result.length)).trim();
        }
      }

      // 确保analysis不为空
      if (!analysis || analysis.trim().length === 0) {
        analysis = result.substring(0, Math.min(300, result.length)).trim();
      }

      reasoning = result;

      // 验证解析结果
      if (!analysis || analysis.trim().length === 0) {
        console.error('解析后的分析内容为空');
        throw new Error('分析内容解析失败');
      }

      console.log('分析结果解析成功:', {
        analysisLength: analysis.length,
        recommendation,
        confidence,
        reasoningLength: reasoning.length
      });

      return {
        analysis,
        recommendation,
        confidence,
        reasoning
      };

    } catch (error) {
      console.error('解析分析结果失败:', error);
      // 返回默认值而不是抛出错误
      return {
        analysis: result.substring(0, Math.min(300, result.length)) || '分析结果解析失败',
        recommendation: '持有',
        confidence: 50,
        reasoning: result || '解析失败'
      };
    }
  }
}

// 创建单例实例
export const technicalAnalysisAIService = new TechnicalAnalysisAIService();

export default technicalAnalysisAIService;
