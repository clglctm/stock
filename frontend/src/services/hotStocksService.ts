/**
 * 热门股票分析服务
 * =================
 * 
 * 前端热门股票分析服务，负责与后端API通信
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-15
 */

import { apiClient } from '../core/apiClient';

export interface AnalysisChunk {
  type: string;
  content?: string;
  message?: string;
  timestamp: string;
  stock_count?: number;
  data_source?: string;
}

export interface HotStocksData {
  stock_code: string;
  stock_name: string;
  current_price: number;
  indicators: {
    MACD: {
      dif: number;
      dea: number;
      hist: number;
    };
    RSI: {
      rsi: number;
    };
    KDJ: {
      k: number;
      d: number;
      j: number;
    };
    BOLL: {
      upper: number;
      middle: number;
      lower: number;
    };
  };
  kline_data: Array<{
    trade_date: string;
    open: number;
    close: number;
    high: number;
    low: number;
    volume: number;
  }>;
  data_quality: number;
}

export interface HotStocksResponse {
  success: boolean;
  message: string;
  data: HotStocksData[];
  total_count: number;
  timestamp: string;
}

export interface HotStocksAnalysisRequest {
  limit?: number;
  use_magic_sort?: boolean;
  analysis_type?: string;
  include_indicators?: string[];
}

class HotStocksService {
  private baseUrl = 'http://127.0.0.1:8000/api/v1/hot-stocks';

  /**
   * 获取热门股票数据
   */
  async getHotStocksData(
    limit?: number, 
    daysBack: number = 30, 
    useMagicSort: boolean = true
  ): Promise<HotStocksResponse> {
    try {
      const params: any = {
        days_back: daysBack,
        use_magic_sort: useMagicSort
      };
      
      // 只有当limit不为undefined时才添加到参数中
      if (limit !== undefined) {
        params.limit = limit;
      }
      
      const response = await apiClient.get(`${this.baseUrl}/data`, {
        params
      });
      return response.data;
    } catch (error) {
      console.error('获取热门股票数据失败:', error);
      throw new Error('获取热门股票数据失败');
    }
  }

  /**
   * 流式分析热门股票
   */
  async analyzeHotStocksStream(
    onChunk: (chunk: AnalysisChunk) => void,
    onError: (error: string) => void,
    request: HotStocksAnalysisRequest = {}
  ): Promise<void> {
    try {
      // 设置默认请求参数，优先使用Magic_sort表，无限制分析
      const defaultRequest: HotStocksAnalysisRequest = {
        limit: undefined, // 无限制
        use_magic_sort: true, // 优先使用Magic_sort表
        analysis_type: 'comprehensive',
        include_indicators: ['MACD', 'RSI', 'KDJ', 'BOLL'],
        ...request // 用户自定义参数会覆盖默认值
      };

      const response = await fetch(`${this.baseUrl}/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(defaultRequest)
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('无法获取响应流');
      }

      const decoder = new TextDecoder();
      let buffer = '';

      try {
        while (true) {
          const { done, value } = await reader.read();
          
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          
          // 处理完整的数据行
          const lines = buffer.split('\n');
          buffer = lines.pop() || ''; // 保留最后一个不完整的行

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = line.slice(6); // 移除 'data: ' 前缀
              
              if (data === '[DONE]') {
                return; // 流结束
              }

              try {
                const chunk: AnalysisChunk = JSON.parse(data);
                onChunk(chunk);
              } catch (parseError) {
                console.warn('解析数据块失败:', parseError, '原始数据:', data);
              }
            }
          }
        }
      } finally {
        reader.releaseLock();
      }

    } catch (error) {
      console.error('流式分析失败:', error);
      onError(error instanceof Error ? error.message : '流式分析失败');
    }
  }

  /**
   * 测试热门股票服务
   */
  async testService(): Promise<{ success: boolean; message: string; service_status: string }> {
    try {
      const response = await apiClient.get(`${this.baseUrl}/test`);
      return response.data;
    } catch (error) {
      console.error('测试热门股票服务失败:', error);
      return {
        success: false,
        message: '服务测试失败',
        service_status: '异常'
      };
    }
  }

  /**
   * 构建分析提示词（前端版本，用于预览）
   */
  buildAnalysisPrompt(stocksData: HotStocksData[]): string {
    const tableData = stocksData.map(stock => ({
      code: stock.stock_code,
      name: stock.stock_name,
      price: stock.current_price,
      macd: `(${stock.indicators.MACD.dif}, ${stock.indicators.MACD.dea}, ${stock.indicators.MACD.hist})`,
      rsi: stock.indicators.RSI.rsi,
      kdj: `(${stock.indicators.KDJ.k}, ${stock.indicators.KDJ.d}, ${stock.indicators.KDJ.j})`,
      boll: `(${stock.indicators.BOLL.upper}, ${stock.indicators.BOLL.middle}, ${stock.indicators.BOLL.lower})`
    }));

    let prompt = `### **AI智能选股与交易决策分析**

#### **股票池数据**

| 股票代码 | 名称 | 收盘价 | MACD (DIF, DEA, Hist) | RSI (6) | KDJ (K, D, J) | BOLL (上轨, 中轨, 下轨) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
`;

    tableData.forEach(data => {
      prompt += `| ${data.code} | ${data.name} | ${data.price} | ${data.macd} | ${data.rsi} | ${data.kdj} | ${data.boll} |\n`;
    });

    prompt += `

#### **分析要求**

请基于以上技术指标数据，按照以下规则进行智能选股分析：

**【强烈买入信号判断标准】**
- **MACD**：DIF线上穿DEA线（金叉），且Hist柱状线由负转正并持续放大
- **RSI**：RSI(6) 从超卖区（低于30）上穿30，或形成底背离后进入强势区（50以上）
- **KDJ**：J线从低位（低于20）上穿K、D线形成金叉，且K、D值均小于30
- **BOLL**：股价从下轨附近向上突破中轨，且布林带由收窄转为开口
- **共振原则**：当至少两个及以上的指标同时发出买入信号时，视为强烈信号

**【强烈卖出信号判断标准】**
- **MACD**：DIF线下穿DEA线（死叉），且Hist柱状线由正转负并持续放大
- **RSI**：RSI(6) 进入超买区（高于70），或形成顶背离后下穿70
- **KDJ**：J线从高位（高于80）下穿K、D线形成死叉，且K、D值均大于70
- **BOLL**：股价触及或突破上轨后回落，或从上轨附近向下跌破中轨
- **共振原则**：当至少两个及以上的指标同时发出卖出信号时，视为强烈信号

#### **输出格式要求**

请将分析结果以表格形式呈现：

**【强烈信号股票列表】**

| 股票代码 | 名称 | 当前价 | 操作建议 | **信号强度** | **成功概率** | **目标价位** | **止损价位** | **主要理由（指标分析）** |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |

#### **风险提示**

*本分析完全基于技术指标数据生成，不构成任何投资建议。*
*市场有风险，投资需谨慎。技术指标具有滞后性，过去的表现不代表未来的结果。*
*请您在决策前务必结合基本面分析、市场情绪和自身风险承受能力进行综合判断。*
*建议严格执行止损纪律，控制单笔交易的风险。*

---

**开始分析...**`;

    return prompt;
  }
}

// 导出服务实例
export const hotStocksService = new HotStocksService();
