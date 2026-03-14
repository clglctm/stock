/**
 * 增强技术指标数据提取服务
 * ========================
 * 
 * 功能特性：
 * - 多周期RSI计算（6日、12日、24日）
 * - 技术指标状态描述生成
 * - 数据验证和异常处理
 * - 与统一数据服务的集成
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { UnifiedChartData } from './unifiedDataService';
import { 
  EnhancedIndicatorData, 
  MACDIndicatorData, 
  RSIIndicatorData, 
  KDJIndicatorData, 
  BOLLIndicatorData 
} from './technicalAnalysisPromptTemplate';

// 多周期RSI数据接口
export interface MultiPeriodRSI {
  rsi6: number;
  rsi12: number;
  rsi24: number;
}

// 技术指标原始数据接口
export interface RawIndicatorData {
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

class EnhancedTechnicalIndicatorService {
  private baseURL: string;

  constructor(baseURL: string = 'http://127.0.0.1:8000' || 'http://127.0.0.1:8000') {
    this.baseURL = baseURL;
  }

  /**
   * 从统一数据中提取增强的技术指标数据
   */
  extractEnhancedIndicatorData(unifiedData: UnifiedChartData, currentPrice: number): EnhancedIndicatorData {
    try {
      // 提取MACD数据
      const macdData = this.extractMACDData(unifiedData.indicators.macd);
      
      // 提取多周期RSI数据
      const rsiData = this.extractMultiPeriodRSIData(unifiedData.indicators.rsi);
      
      // 提取KDJ数据
      const kdjData = this.extractKDJData(unifiedData.indicators.kdj);
      
      // 提取BOLL数据
      const bollData = this.extractBOLLData(unifiedData.indicators.bollinger, currentPrice);

      return {
        macd: macdData,
        rsi: rsiData,
        kdj: kdjData,
        boll: bollData
      };
    } catch (error) {
      console.error('提取增强技术指标数据失败:', error);
      throw new Error(`技术指标数据提取失败: ${error instanceof Error ? error.message : '未知错误'}`);
    }
  }

  /**
   * 提取MACD数据
   */
  private extractMACDData(macdIndicator: any): MACDIndicatorData {
    if (!macdIndicator || !macdIndicator.metadata) {
      return {
        dif: 0,
        dea: 0,
        macd: 0,
        statusDescription: "MACD数据不足，无法分析"
      };
    }

    const { macd_line, signal_line, histogram } = macdIndicator.metadata;
    
    const dif = Array.isArray(macd_line) && macd_line.length > 0 ? macd_line[macd_line.length - 1] : 0;
    const dea = Array.isArray(signal_line) && signal_line.length > 0 ? signal_line[signal_line.length - 1] : 0;
    const macd = Array.isArray(histogram) && histogram.length > 0 ? histogram[histogram.length - 1] : 0;

    return {
      dif: Number(dif) || 0,
      dea: Number(dea) || 0,
      macd: Number(macd) || 0,
      statusDescription: this.generateMACDStatusDescription(dif, dea, macd)
    };
  }

  /**
   * 提取多周期RSI数据
   */
  private extractMultiPeriodRSIData(rsiIndicator: any): RSIIndicatorData {
    if (!rsiIndicator || !rsiIndicator.metadata) {
      return {
        rsi6: 50,
        rsi12: 50,
        rsi24: 50,
        statusDescription: "RSI数据不足，无法分析"
      };
    }

    // 从统一数据中获取收盘价数据来计算多周期RSI
    const closePrices = rsiIndicator.metadata.close_prices || [];
    
    if (closePrices.length < 24) {
      return {
        rsi6: 50,
        rsi12: 50,
        rsi24: 50,
        statusDescription: "数据不足，无法计算多周期RSI"
      };
    }

    // 计算多周期RSI
    const rsi6 = this.calculateRSI(closePrices, 6);
    const rsi12 = this.calculateRSI(closePrices, 12);
    const rsi24 = this.calculateRSI(closePrices, 24);

    return {
      rsi6: Number(rsi6) || 50,
      rsi12: Number(rsi12) || 50,
      rsi24: Number(rsi24) || 50,
      statusDescription: this.generateRSIStatusDescription(rsi6, rsi12, rsi24)
    };
  }

  /**
   * 提取KDJ数据
   */
  private extractKDJData(kdjIndicator: any): KDJIndicatorData {
    if (!kdjIndicator || !kdjIndicator.metadata) {
      return {
        k: 50,
        d: 50,
        j: 50,
        statusDescription: "KDJ数据不足，无法分析"
      };
    }

    const { k_values, d_values, j_values } = kdjIndicator.metadata;
    
    const k = Array.isArray(k_values) && k_values.length > 0 ? k_values[k_values.length - 1] : 50;
    const d = Array.isArray(d_values) && d_values.length > 0 ? d_values[d_values.length - 1] : 50;
    const j = Array.isArray(j_values) && j_values.length > 0 ? j_values[j_values.length - 1] : 50;

    return {
      k: Number(k) || 50,
      d: Number(d) || 50,
      j: Number(j) || 50,
      statusDescription: this.generateKDJStatusDescription(k, d, j)
    };
  }

  /**
   * 提取BOLL数据
   */
  private extractBOLLData(bollIndicator: any, currentPrice: number): BOLLIndicatorData {
    if (!bollIndicator || !bollIndicator.metadata) {
      return {
        upper: currentPrice * 1.02,
        middle: currentPrice,
        lower: currentPrice * 0.98,
        currentPrice: currentPrice,
        statusDescription: "BOLL数据不足，无法分析"
      };
    }

    const { upper_band, middle_band, lower_band } = bollIndicator.metadata;
    
    const upper = Array.isArray(upper_band) && upper_band.length > 0 ? upper_band[upper_band.length - 1] : currentPrice * 1.02;
    const middle = Array.isArray(middle_band) && middle_band.length > 0 ? middle_band[middle_band.length - 1] : currentPrice;
    const lower = Array.isArray(lower_band) && lower_band.length > 0 ? lower_band[lower_band.length - 1] : currentPrice * 0.98;

    return {
      upper: Number(upper) || currentPrice * 1.02,
      middle: Number(middle) || currentPrice,
      lower: Number(lower) || currentPrice * 0.98,
      currentPrice: currentPrice,
      statusDescription: this.generateBOLLStatusDescription(upper, middle, lower, currentPrice)
    };
  }

  /**
   * 计算RSI指标
   */
  private calculateRSI(prices: number[], period: number): number {
    if (prices.length < period + 1) {
      return 50;
    }

    let gains = 0;
    let losses = 0;

    for (let i = 1; i <= period; i++) {
      const change = prices[i] - prices[i - 1];
      if (change > 0) {
        gains += change;
      } else {
        losses += Math.abs(change);
      }
    }

    if (losses === 0) return 100;
    if (gains === 0) return 0;

    const rs = gains / losses;
    return 100 - (100 / (1 + rs));
  }

  /**
   * 生成MACD状态描述
   */
  private generateMACDStatusDescription(dif: number, dea: number, macd: number): string {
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
  private generateRSIStatusDescription(rsi6: number, rsi12: number, rsi24: number): string {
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
  private generateKDJStatusDescription(k: number, d: number, j: number): string {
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
  private generateBOLLStatusDescription(upper: number, middle: number, lower: number, currentPrice: number): string {
    const bandPosition = (currentPrice - lower) / (upper - lower);
    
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
   * 验证技术指标数据
   */
  validateIndicatorData(data: EnhancedIndicatorData): boolean {
    try {
      // 检查MACD数据
      if (isNaN(data.macd.dif) || isNaN(data.macd.dea) || isNaN(data.macd.macd)) {
        return false;
      }

      // 检查RSI数据
      if (isNaN(data.rsi.rsi6) || isNaN(data.rsi.rsi12) || isNaN(data.rsi.rsi24)) {
        return false;
      }

      // 检查KDJ数据
      if (isNaN(data.kdj.k) || isNaN(data.kdj.d) || isNaN(data.kdj.j)) {
        return false;
      }

      // 检查BOLL数据
      if (isNaN(data.boll.upper) || isNaN(data.boll.middle) || isNaN(data.boll.lower) || isNaN(data.boll.currentPrice)) {
        return false;
      }

      return true;
    } catch (error) {
      console.error('验证技术指标数据失败:', error);
      return false;
    }
  }

  /**
   * 获取技术指标数据摘要
   */
  getIndicatorDataSummary(data: EnhancedIndicatorData): string {
    return `MACD: DIF=${data.macd.dif.toFixed(4)}, DEA=${data.macd.dea.toFixed(4)}, MACD=${data.macd.macd.toFixed(4)}; ` +
           `RSI: 6日=${data.rsi.rsi6.toFixed(2)}, 12日=${data.rsi.rsi12.toFixed(2)}, 24日=${data.rsi.rsi24.toFixed(2)}; ` +
           `KDJ: K=${data.kdj.k.toFixed(2)}, D=${data.kdj.d.toFixed(2)}, J=${data.kdj.j.toFixed(2)}; ` +
           `BOLL: 上轨=${data.boll.upper.toFixed(2)}, 中轨=${data.boll.middle.toFixed(2)}, 下轨=${data.boll.lower.toFixed(2)}`;
  }
}

// 创建单例实例
export const enhancedTechnicalIndicatorService = new EnhancedTechnicalIndicatorService();

export default enhancedTechnicalIndicatorService;
