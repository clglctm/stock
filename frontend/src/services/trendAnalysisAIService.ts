/**
 * 趋势分析AI分析服务
 * ===================
 * 
 * 功能特性：
 * - 趋势分析数据获取和处理
 * - AI分析提示词构建
 * - 流式AI分析服务调用
 * - 趋势分析报告生成
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

const API_BASE_URL = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000';

// 趋势指标数据接口
export interface TrendIndicatorData {
  macd: {
    dif: number;
    dea: number;
    macdHist: number;
  };
  rsi: {
    value: number;
    period: number;
  };
  kdj: {
    k: number;
    d: number;
    j: number;
  };
  bollinger: {
    upper: number;
    middle: number;
    lower: number;
  };
  currentPrice: number;
}

// AI分析请求参数
export interface TrendAnalysisRequest {
  indexCode: string;
  indexName: string;
  model: 'deepseek' | 'qwen';
  trendData: TrendIndicatorData;
  currentPrice: number;
  customPrompt?: string;
}

// AI分析响应
export interface TrendAnalysisResponse {
  success: boolean;
  data?: any;
  error?: string;
}

// 分析数据接口（从MarketTrendAnalysisPage传入）
export interface AnalysisData {
  klineData: any[];
  indicators: any;
  movingAverages: any[];
  indexInfo: {
    id: string;
    code: string;
    name: string;
  };
  summary: any;
}

// 趋势分析AI服务类
class TrendAnalysisAIService {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * 从分析数据中提取趋势指标数据
   */
  extractTrendData(analysisData: AnalysisData): TrendIndicatorData {
    const { indicators, klineData } = analysisData;
    const currentPrice = klineData[klineData.length - 1]?.close || 0;

    // 提取MACD数据
    const macdData = indicators?.macd;
    const macd = {
      dif: macdData?.dif?.[macdData.dif.length - 1] || 0,
      dea: macdData?.dea?.[macdData.dea.length - 1] || 0,
      macdHist: macdData?.macdHist?.[macdData.macdHist.length - 1] || 0
    };

    // 提取RSI数据
    const rsiData = indicators?.rsi;
    const rsi = {
      value: rsiData?.values?.[rsiData.values.length - 1] || 0,
      period: rsiData?.period || 14
    };

    // 提取KDJ数据
    const kdjData = indicators?.kdj;
    const kdj = {
      k: kdjData?.k?.[kdjData.k.length - 1] || 0,
      d: kdjData?.d?.[kdjData.d.length - 1] || 0,
      j: kdjData?.j?.[kdjData.j.length - 1] || 0
    };

    // 提取布林线数据
    const bollData = indicators?.bollinger;
    const bollinger = {
      upper: bollData?.upper?.[bollData.upper.length - 1] || 0,
      middle: bollData?.middle?.[bollData.middle.length - 1] || 0,
      lower: bollData?.lower?.[bollData.lower.length - 1] || 0
    };

    return {
      macd,
      rsi,
      kdj,
      bollinger,
      currentPrice
    };
  }

  /**
   * 构建趋势分析提示词
   */
  buildTrendAnalysisPrompt(request: TrendAnalysisRequest): string {
    const { indexName, trendData } = request;
    const { macd, rsi, kdj, bollinger, currentPrice } = trendData;

    return `你是一个专业的股票分析AI，拥有丰富的技术指标知识。请基于用户提供的MACD、RSI、KDJ和BOLL指标数据，进行综合分析与判断。你的任务是：

请根据以下指标对大盘指数进行综合分析：
- MACD指标（描述当前趋势的强弱和转折点）： MACD线=${macd.dif.toFixed(4)}，信号线=${macd.dea.toFixed(4)}，柱状体=${macd.macdHist.toFixed(4)}
- RSI指标（判断大盘是否处于超买或超卖状态）： 当前RSI=${rsi.value.toFixed(2)}
- KDJ指标（分析短期趋势是否具有持续性或反转信号）： K=${kdj.k.toFixed(2)}，D=${kdj.d.toFixed(2)}，J=${kdj.j.toFixed(2)}
- 布林线指标（评估价格波动范围及可能的突破点）： 上轨=${bollinger.upper.toFixed(2)}，中轨=${bollinger.middle.toFixed(2)}，下轨=${bollinger.lower.toFixed(2)}，当前价格=${currentPrice.toFixed(2)}

基于以上指标，请结合AI模型分析以下内容：
1. **趋势判断**：结合所有指标，评估大盘的整体趋势（看涨、看跌或震荡），并考虑指标间的一致性。
2. **买卖信号**：是否存在明确的买入或卖出信号？如果有，请说明理由。
3. **风险评估**：分析潜在的风险因素，如市场波动、指标冲突等。
4. **操作建议**：给出明确的操作建议（如持有、买入、卖出）。
5. **结论概率**：以百分比形式给出建议的置信度，反映指标信号的强弱和一致性。概率计算规则：
- 如果所有指标一致指向同一方向（如全部看涨），概率为80%-100%。
- 如果多数指标一致但少数冲突，概率为60%-79%。
- 如果指标分歧较大，概率为40%-59%。
- 此外，考虑指标的极端值（如RSI>70或<30）来调整概率。

### 输出格式：

- **当前趋势**：[描述趋势]
- **买卖信号**：[存在/不存在，具体信号及理由]
- **风险评估**：[分析风险]
- **操作建议**：[持有/买入/卖出]
- **结论概率**：[上涨或下跌的百分比概率]`;
  }

  /**
   * 执行流式趋势分析AI分析
   */
  async performStreamingTrendAnalysis(
    request: TrendAnalysisRequest,
    onChunk?: (chunk: string) => void,
    onComplete?: (result: string) => void,
    onError?: (error: string) => void
  ): Promise<void> {
    try {
      console.log('开始流式趋势分析AI分析:', request.indexCode);

      // 构建提示词
      const prompt = request.customPrompt || this.buildTrendAnalysisPrompt(request);

      // 调用AI分析服务
      const response = await fetch(`${this.baseURL}/api/v1/analysis/ai/enhanced-stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          stock_code: request.indexCode,
          stock_name: request.indexName,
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
              
              if (data.type === 'content' && data.chunk) {
                // 调用流式回调，传递解析后的内容
                if (onChunk) {
                  onChunk(data.chunk);
                }
              }
            } catch (error) {
              console.warn('解析SSE数据失败:', error, '原始数据:', line);
            }
          }
        }
      }

      // 调用完成回调
      if (onComplete) {
        onComplete(analysisResult);
      }

    } catch (error) {
      console.error('流式趋势分析AI分析失败:', error);
      if (onError) {
        onError(error instanceof Error ? error.message : '流式趋势分析AI分析失败');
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
      if (line.startsWith('data: ')) {
        try {
          const jsonStr = line.substring(6);
          const data = JSON.parse(jsonStr);
          if (data.type === 'content' && data.chunk) {
            content += data.chunk;
          }
        } catch (error) {
          console.warn('解析SSE数据失败:', error);
        }
      }
    }

    return content;
  }

  /**
   * 解析分析结果
   */
  private parseAnalysisResult(content: string): any {
    try {
      // 尝试解析JSON格式的结果
      return JSON.parse(content);
    } catch (error) {
      // 如果不是JSON格式，返回原始内容
      return { content };
    }
  }
}

// 创建服务实例
export const trendAnalysisAIService = new TrendAnalysisAIService();
