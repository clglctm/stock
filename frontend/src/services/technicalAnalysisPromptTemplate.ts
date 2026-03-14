/**
 * 技术分析专业提示词模板服务
 * ============================
 * 
 * 功能特性：
 * - 15年经验证券分析师角色模板
 * - 专业的技术指标状态描述生成
 * - 结构化的报告输出格式
 * - 完整的股票基本信息和技术指标数据格式
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

// 股票基本信息接口
export interface StockInfo {
  name: string;
  code: string;
  currentPrice: number;
  analysisDate: string;
}

// MACD指标数据接口
export interface MACDIndicatorData {
  dif: number;
  dea: number;
  macd: number;
  statusDescription: string;
}

// RSI指标数据接口
export interface RSIIndicatorData {
  rsi6: number;
  rsi12: number;
  rsi24: number;
  statusDescription: string;
}

// KDJ指标数据接口
export interface KDJIndicatorData {
  k: number;
  d: number;
  j: number;
  statusDescription: string;
}

// BOLL指标数据接口
export interface BOLLIndicatorData {
  upper: number;
  middle: number;
  lower: number;
  currentPrice: number;
  statusDescription: string;
}

// 增强的技术指标数据接口
export interface EnhancedIndicatorData {
  macd: MACDIndicatorData;
  rsi: RSIIndicatorData;
  kdj: KDJIndicatorData;
  boll: BOLLIndicatorData;
}

// 专业提示词模板接口
export interface ProfessionalPromptTemplate {
  role: string;
  task: string;
  stockInfo: StockInfo;
  indicators: EnhancedIndicatorData;
  outputRequirements: string[];
}

class TechnicalAnalysisPromptTemplate {
  private baseURL: string;

  constructor(baseURL: string = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000') {
    this.baseURL = baseURL;
  }

  /**
   * 构建专业的技术分析提示词
   * 严格按照用户提供的15年经验证券分析师角色模板
   */
  buildProfessionalPrompt(stockInfo: StockInfo, indicatorData: EnhancedIndicatorData): string {
    const { name, code, currentPrice, analysisDate } = stockInfo;
    const { macd, rsi, kdj, boll } = indicatorData;

    return `**角色：** 你是一名拥有15年经验的首席证券分析师，精通技术分析、量化交易和行为金融学。你的风格严谨、客观，善于用数据说话，同时能给出清晰的操作建议。

**任务：** 请根据我提供的【股票基本信息】和【技术指标数据】，生成一份专业的技术分析报告。

**【股票基本信息】**
- 股票名称/代码：${name} ${code}
- 当前价格：${currentPrice.toFixed(2)}
- 分析基准日：${analysisDate}

**【技术指标数据】**
请严格按照以下格式提供数据，确保AI准确理解：

*   **MACD (Moving Average Convergence Divergence)**
    *   DIF (快线)： ${macd.dif.toFixed(4)}
    *   DEA (慢线)： ${macd.dea.toFixed(4)}
    *   MACD (柱状线)： ${macd.macd.toFixed(4)}
    *   **状态描述：** ${macd.statusDescription}

*   **RSI (Relative Strength Index)**
    *   6日RSI： ${rsi.rsi6.toFixed(2)}
    *   12日RSI： ${rsi.rsi12.toFixed(2)}
    *   24日RSI： ${rsi.rsi24.toFixed(2)}
    *   **状态描述：** ${rsi.statusDescription}

*   **KDJ (随机指标)**
    *   K值： ${kdj.k.toFixed(2)}
    *   D值： ${kdj.d.toFixed(2)}
    *   J值： ${kdj.j.toFixed(2)}
    *   **状态描述：** ${kdj.statusDescription}

*   **BOLL (布林带)**
    *   上轨： ${boll.upper.toFixed(2)}
    *   中轨： ${boll.middle.toFixed(2)}
    *   下轨： ${boll.lower.toFixed(2)}
    *   股价相对位置： ${boll.currentPrice.toFixed(2)}
    *   **状态描述：** ${boll.statusDescription}

---

**报告输出要求：**

请基于以上数据，用 Markdown 格式撰写一份结构完整的技术分析报告，内容必须包括以下四个部分：

**1. 技术指标深度分析**
   - 以专业分析师的视角，逐一解读MACD、RSI、KDJ、BOLL四个指标的当前含义。
   - 不仅要说明"是什么"，更要解释"为什么"，即这些信号背后的市场心理和多空力量对比。
   - **要求：** 分析需要结合我提供的具体数值和状态描述。

**2. 综合趋势判断**
   - 综合以上所有指标，给出对股票短期、中期趋势的明确判断（例如：短期强势震荡，中期上升趋势面临考验）。
   - 指出当前的主要趋势和可能存在的次级趋势。

**3. 关键买卖信号**
   - 明确指出当前技术面上出现的买入、卖出或观望信号。
   - 说明这些信号的强度和质量（是强烈信号，还是需要确认的初步信号）。

**4. 专业操作建议与风险提示**
   - **操作建议：** 给出具体的策略，例如："现价可轻仓试多，突破X元加仓"、"建议持有者逢高减仓，将止损位设于X元"、"建议场外投资者保持观望，等待回调至X元附近再考虑介入"。
   - **结论概率：** 以百分比形式给出你对上述判断的信心程度（例如：基于当前技术面，上涨概率约65%，下跌概率约35%）。
   - **关键位置：** 指出后续需要关注的关键支撑位和阻力位。
   - **风险提示：** 提醒技术分析的局限性，并说明若股价跌破/涨破某个关键位置，当前结论将失效。`;
  }

  /**
   * 生成MACD状态描述
   */
  generateMACDStatusDescription(macdData: MACDIndicatorData): string {
    const { dif, dea, macd } = macdData;
    
    // 判断MACD状态
    if (dif > dea && macd > 0) {
      return "DIF在零轴上方上穿DEA形成金叉，MACD柱状线翻红，显示多头力量增强";
    } else if (dif < dea && macd < 0) {
      return "DIF在零轴下方下穿DEA形成死叉，MACD柱状线翻绿，显示空头力量增强";
    } else if (dif > dea && macd < 0) {
      return "DIF与DEA在零轴下方金叉且柱状线翻红，显示空头力量减弱，多头开始反击";
    } else if (dif < dea && macd > 0) {
      return "DIF与DEA在零轴上方死叉且柱状线翻绿，显示多头力量减弱，空头开始反击";
    } else if (dif > 0 && dea > 0) {
      return "DIF与DEA均在零轴上方运行，显示多头趋势持续";
    } else if (dif < 0 && dea < 0) {
      return "DIF与DEA均在零轴下方运行，显示空头趋势持续";
    } else {
      return "DIF与DEA在零轴附近震荡，显示多空力量相对平衡";
    }
  }

  /**
   * 生成RSI状态描述
   */
  generateRSIStatusDescription(rsiData: RSIIndicatorData): string {
    const { rsi6, rsi12, rsi24 } = rsiData;
    
    // 判断RSI状态
    if (rsi6 > 70 && rsi12 > 70) {
      return "6日RSI和12日RSI均位于70超买区上方，显示短期超买严重，存在回调风险";
    } else if (rsi6 < 30 && rsi12 < 30) {
      return "6日RSI和12日RSI均位于30超卖区下方，显示短期超卖严重，存在反弹机会";
    } else if (rsi6 > rsi12 && rsi12 > rsi24) {
      return "三线呈多头排列，6日RSI位于70超买区上方并开始拐头，显示短期强势但需警惕回调";
    } else if (rsi6 < rsi12 && rsi12 < rsi24) {
      return "三线呈空头排列，6日RSI位于30超卖区下方并开始拐头，显示短期弱势但存在反弹机会";
    } else if (rsi6 >= 40 && rsi6 <= 60 && rsi12 >= 40 && rsi12 <= 60) {
      return "三线均处于40-60的平衡区域，显示多空力量相对均衡";
    } else {
      return "RSI指标显示多空力量在转换过程中，需要进一步观察确认";
    }
  }

  /**
   * 生成KDJ状态描述
   */
  generateKDJStatusDescription(kdjData: KDJIndicatorData): string {
    const { k, d, j } = kdjData;
    
    // 判断KDJ状态
    if (k > 80 && d > 80 && j > 80) {
      return "K、D、J三线均高于80，进入超买区域，显示短期上涨动能过强，存在回调风险";
    } else if (k < 20 && d < 20 && j < 20) {
      return "K、D、J三线均低于20，进入超卖区域，显示短期下跌动能过强，存在反弹机会";
    } else if (j > k && k > d) {
      return "J线从下方快速上穿K、D线形成金叉，显示短期上涨动能增强";
    } else if (j < k && k < d) {
      return "J线从上方快速下穿K、D线形成死叉，显示短期下跌动能增强";
    } else if (k > d && j > k) {
      return "K线上穿D线形成金叉，J线位于K线上方，显示短期趋势转强";
    } else if (k < d && j < k) {
      return "K线下穿D线形成死叉，J线位于K线下方，显示短期趋势转弱";
    } else {
      return "K、D、J三线在50附近震荡，显示短期趋势不明朗，需要进一步观察";
    }
  }

  /**
   * 生成BOLL状态描述
   */
  generateBOLLStatusDescription(bollData: BOLLIndicatorData): string {
    const { upper, middle, lower, currentPrice } = bollData;
    
    // 计算布林带宽度
    const bandWidth = upper - lower;
    const bandPosition = (currentPrice - lower) / (upper - lower);
    
    // 判断BOLL状态
    if (currentPrice > upper) {
      return "股价突破上轨运行，布林带开口扩张，显示强势上涨但需警惕回调";
    } else if (currentPrice < lower) {
      return "股价跌破下轨运行，布林带开口扩张，显示弱势下跌但存在反弹机会";
    } else if (currentPrice > middle && bandPosition > 0.7) {
      return "股价紧贴上轨运行，布林带开口极度扩张，显示强势但超买风险增加";
    } else if (currentPrice < middle && bandPosition < 0.3) {
      return "股价紧贴下轨运行，布林带开口极度扩张，显示弱势但超卖机会增加";
    } else if (currentPrice > middle) {
      return "股价在中轨上方运行，显示多头趋势持续";
    } else if (currentPrice < middle) {
      return "股价在中轨下方运行，显示空头趋势持续";
    } else {
      return "股价在中轨附近震荡，显示多空力量相对平衡";
    }
  }

  /**
   * 格式化股票信息
   */
  formatStockInfo(stockCode: string, stockName: string, currentPrice: number): StockInfo {
    const now = new Date();
    const analysisDate = now.toLocaleDateString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit'
    });

    return {
      name: stockName,
      code: stockCode,
      currentPrice: currentPrice,
      analysisDate: analysisDate
    };
  }

  /**
   * 生成完整的增强技术指标数据
   */
  generateEnhancedIndicatorData(
    macdValues: { dif: number; dea: number; macd: number },
    rsiValues: { rsi6: number; rsi12: number; rsi24: number },
    kdjValues: { k: number; d: number; j: number },
    bollValues: { upper: number; middle: number; lower: number; currentPrice: number }
  ): EnhancedIndicatorData {
    const macdData: MACDIndicatorData = {
      ...macdValues,
      statusDescription: this.generateMACDStatusDescription(macdValues as MACDIndicatorData)
    };

    const rsiData: RSIIndicatorData = {
      ...rsiValues,
      statusDescription: this.generateRSIStatusDescription(rsiValues as RSIIndicatorData)
    };

    const kdjData: KDJIndicatorData = {
      ...kdjValues,
      statusDescription: this.generateKDJStatusDescription(kdjValues as KDJIndicatorData)
    };

    const bollData: BOLLIndicatorData = {
      ...bollValues,
      statusDescription: this.generateBOLLStatusDescription(bollValues as BOLLIndicatorData)
    };

    return {
      macd: macdData,
      rsi: rsiData,
      kdj: kdjData,
      boll: bollData
    };
  }
}

// 创建单例实例
export const technicalAnalysisPromptTemplate = new TechnicalAnalysisPromptTemplate();

export default technicalAnalysisPromptTemplate;
