/**
 * 信号检测服务 - 统一信号检测和标注
 * ================================
 * 
 * 功能特性：
 * - MACD金叉死叉检测
 * - RSI超买超卖检测
 * - KDJ金叉死叉检测
 * - BOLL突破信号检测
 * - 统一信号格式和标注
 * - 信号强度评估
 * - 信号过滤和优化
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import { SIGNAL_COLORS, ColorUtils } from '../utils/chartColors';

// 信号类型定义
export type SignalType = 
  | 'golden_cross'      // 金叉
  | 'death_cross'       // 死叉
  | 'overbought'        // 超买
  | 'oversold'          // 超卖
  | 'upper_breakout'    // 上轨突破
  | 'lower_breakout'    // 下轨突破
  | 'middle_support'    // 中轨支撑
  | 'middle_resistance'  // 中轨阻力
  | 'j_extreme_overbought'  // J值极度超买
  | 'j_extreme_oversold';   // J值极度超卖

// 信号强度定义
export type SignalStrength = 'strong' | 'medium' | 'weak';

// 信号方向定义
export type SignalDirection = 'buy' | 'sell' | 'neutral';

// 基础信号接口
export interface BaseSignal {
  type: SignalType;
  index: number;
  timestamp: string;
  strength: SignalStrength;
  direction: SignalDirection;
  color: string;
  description: string;
  confidence: number; // 0-1之间的置信度
}

// MACD信号接口
export interface MACDSignal extends BaseSignal {
  difValue: number;
  deaValue: number;
  histogramValue: number;
  position: 'above_zero' | 'below_zero';
}

// RSI信号接口
export interface RSISignal extends BaseSignal {
  rsi6Value: number;
  rsi12Value: number;
  rsi24Value: number;
}

// KDJ信号接口
export interface KDJSignal extends BaseSignal {
  kValue: number;
  dValue: number;
  jValue: number;
}

// BOLL信号接口
export interface BOLLSignal extends BaseSignal {
  upperValue: number;
  middleValue: number;
  lowerValue: number;
  priceValue: number;
}

// 信号检测配置
export interface SignalDetectionConfig {
  // MACD配置
  macd: {
    goldenCrossThreshold: number;    // 金叉阈值
    deathCrossThreshold: number;    // 死叉阈值
    zeroAxisThreshold: number;      // 零轴阈值
  };
  
  // RSI配置
  rsi: {
    overboughtThreshold: number;    // 超买阈值
    oversoldThreshold: number;      // 超卖阈值
    extremeOverboughtThreshold: number; // 极度超买阈值
    extremeOversoldThreshold: number;   // 极度超卖阈值
  };
  
  // KDJ配置
  kdj: {
    overboughtThreshold: number;    // 超买阈值
    oversoldThreshold: number;      // 超卖阈值
    jExtremeOverboughtThreshold: number; // J值极度超买阈值
    jExtremeOversoldThreshold: number;   // J值极度超卖阈值
  };
  
  // BOLL配置
  boll: {
    breakoutThreshold: number;      // 突破阈值
    supportResistanceThreshold: number; // 支撑阻力阈值
  };
}

// 默认配置
const DEFAULT_CONFIG: SignalDetectionConfig = {
  macd: {
    goldenCrossThreshold: 0.1,
    deathCrossThreshold: 0.1,
    zeroAxisThreshold: 0.05
  },
  rsi: {
    overboughtThreshold: 80,
    oversoldThreshold: 20,
    extremeOverboughtThreshold: 90,
    extremeOversoldThreshold: 10
  },
  kdj: {
    overboughtThreshold: 80,
    oversoldThreshold: 20,
    jExtremeOverboughtThreshold: 100,
    jExtremeOversoldThreshold: 0
  },
  boll: {
    breakoutThreshold: 0.02,
    supportResistanceThreshold: 0.01
  }
};

class SignalDetectionService {
  private config: SignalDetectionConfig;

  constructor(config: Partial<SignalDetectionConfig> = {}) {
    this.config = { ...DEFAULT_CONFIG, ...config };
  }

  /**
   * 检测MACD信号
   */
  detectMACDSignals(
    dif: number[],
    dea: number[],
    histogram: number[],
    dates: string[],
    startIndex: number = 0,
    endIndex: number = dif.length
  ): MACDSignal[] {
    const signals: MACDSignal[] = [];

    for (let i = Math.max(1, startIndex); i < Math.min(endIndex, dif.length - 1); i++) {
      const prevDif = dif[i - 1];
      const currDif = dif[i];
      const prevDea = dea[i - 1];
      const currDea = dea[i];

      if (prevDif === null || currDif === null || prevDea === null || currDea === null) {
        continue;
      }

      // 金叉检测
      if (prevDif <= prevDea && currDif > currDea) {
        const position = currDif >= 0 && currDea >= 0 ? 'above_zero' : 'below_zero';
        const strength = this.calculateMACDStrength(currDif, currDea, position, 'golden_cross');
        const confidence = this.calculateMACDConfidence(currDif, currDea, histogram[i]);

        signals.push({
          type: 'golden_cross',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'buy',
          color: ColorUtils.getSignalColor('golden_cross'),
          description: `MACD金叉 (${position === 'above_zero' ? '零轴上方' : '零轴下方'})`,
          confidence,
          difValue: currDif,
          deaValue: currDea,
          histogramValue: histogram[i] || 0,
          position
        });
      }

      // 死叉检测
      if (prevDif >= prevDea && currDif < currDea) {
        const position = currDif >= 0 && currDea >= 0 ? 'above_zero' : 'below_zero';
        const strength = this.calculateMACDStrength(currDif, currDea, position, 'death_cross');
        const confidence = this.calculateMACDConfidence(currDif, currDea, histogram[i]);

        signals.push({
          type: 'death_cross',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'sell',
          color: ColorUtils.getSignalColor('death_cross'),
          description: `MACD死叉 (${position === 'above_zero' ? '零轴上方' : '零轴下方'})`,
          confidence,
          difValue: currDif,
          deaValue: currDea,
          histogramValue: histogram[i] || 0,
          position
        });
      }
    }

    return signals;
  }

  /**
   * 检测RSI信号
   */
  detectRSISignals(
    rsi6: number[],
    rsi12: number[],
    rsi24: number[],
    dates: string[],
    startIndex: number = 0,
    endIndex: number = rsi6.length
  ): RSISignal[] {
    const signals: RSISignal[] = [];

    for (let i = Math.max(1, startIndex); i < Math.min(endIndex, rsi6.length - 1); i++) {
      const rsi6Value = rsi6[i];
      const rsi12Value = rsi12[i];
      const rsi24Value = rsi24[i];

      if (rsi6Value === null || rsi12Value === null || rsi24Value === null) {
        continue;
      }

      // 超买信号
      if (rsi6Value >= this.config.rsi.overboughtThreshold && 
          rsi12Value >= this.config.rsi.overboughtThreshold) {
        const strength = rsi6Value >= this.config.rsi.extremeOverboughtThreshold ? 'strong' : 'medium';
        const confidence = this.calculateRSIConfidence(rsi6Value, rsi12Value, rsi24Value);

        signals.push({
          type: 'overbought',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'sell',
          color: ColorUtils.getSignalColor('sell'),
          description: `RSI超买 (RSI6: ${rsi6Value.toFixed(2)})`,
          confidence,
          rsi6Value,
          rsi12Value,
          rsi24Value
        });
      }

      // 超卖信号
      if (rsi6Value <= this.config.rsi.oversoldThreshold && 
          rsi12Value <= this.config.rsi.oversoldThreshold) {
        const strength = rsi6Value <= this.config.rsi.extremeOversoldThreshold ? 'strong' : 'medium';
        const confidence = this.calculateRSIConfidence(rsi6Value, rsi12Value, rsi24Value);

        signals.push({
          type: 'oversold',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'buy',
          color: ColorUtils.getSignalColor('buy'),
          description: `RSI超卖 (RSI6: ${rsi6Value.toFixed(2)})`,
          confidence,
          rsi6Value,
          rsi12Value,
          rsi24Value
        });
      }

      // 金叉信号（RSI6上穿RSI12）
      const prevRSI6 = rsi6[i - 1];
      const prevRSI12 = rsi12[i - 1];
      
      if (prevRSI6 !== null && prevRSI12 !== null) {
        if (prevRSI6 <= prevRSI12 && rsi6Value > rsi12Value) {
          const strength = rsi6Value <= 30 ? 'strong' : 'medium';
          const confidence = this.calculateRSIConfidence(rsi6Value, rsi12Value, rsi24Value);

          signals.push({
            type: 'golden_cross',
            index: i,
            timestamp: dates[i] || `Index ${i}`,
            strength,
            direction: 'buy',
            color: ColorUtils.getSignalColor('golden_cross'),
            description: `RSI金叉 (RSI6上穿RSI12)`,
            confidence,
            rsi6Value,
            rsi12Value,
            rsi24Value
          });
        }

        // 死叉信号（RSI6下穿RSI12）
        if (prevRSI6 >= prevRSI12 && rsi6Value < rsi12Value) {
          const strength = rsi6Value >= 70 ? 'strong' : 'medium';
          const confidence = this.calculateRSIConfidence(rsi6Value, rsi12Value, rsi24Value);

          signals.push({
            type: 'death_cross',
            index: i,
            timestamp: dates[i] || `Index ${i}`,
            strength,
            direction: 'sell',
            color: ColorUtils.getSignalColor('death_cross'),
            description: `RSI死叉 (RSI6下穿RSI12)`,
            confidence,
            rsi6Value,
            rsi12Value,
            rsi24Value
          });
        }
      }
    }

    return signals;
  }

  /**
   * 检测KDJ信号
   */
  detectKDJSignals(
    k: number[],
    d: number[],
    j: number[],
    dates: string[],
    startIndex: number = 0,
    endIndex: number = k.length
  ): KDJSignal[] {
    const signals: KDJSignal[] = [];

    for (let i = Math.max(1, startIndex); i < Math.min(endIndex, k.length - 1); i++) {
      const kValue = k[i];
      const dValue = d[i];
      const jValue = j[i];

      if (kValue === null || dValue === null || jValue === null) {
        continue;
      }

      // 金叉检测
      const prevK = k[i - 1];
      const prevD = d[i - 1];
      
      if (prevK !== null && prevD !== null) {
        if (prevK <= prevD && kValue > dValue) {
          const strength = kValue <= 20 && dValue <= 20 ? 'strong' : 'medium';
          const confidence = this.calculateKDJConfidence(kValue, dValue, jValue);

          signals.push({
            type: 'golden_cross',
            index: i,
            timestamp: dates[i] || `Index ${i}`,
            strength,
            direction: 'buy',
            color: ColorUtils.getSignalColor('golden_cross'),
            description: `KDJ金叉 (K: ${kValue.toFixed(2)}, D: ${dValue.toFixed(2)})`,
            confidence,
            kValue,
            dValue,
            jValue
          });
        }

        // 死叉检测
        if (prevK >= prevD && kValue < dValue) {
          const strength = kValue >= 80 && dValue >= 80 ? 'strong' : 'medium';
          const confidence = this.calculateKDJConfidence(kValue, dValue, jValue);

          signals.push({
            type: 'death_cross',
            index: i,
            timestamp: dates[i] || `Index ${i}`,
            strength,
            direction: 'sell',
            color: ColorUtils.getSignalColor('death_cross'),
            description: `KDJ死叉 (K: ${kValue.toFixed(2)}, D: ${dValue.toFixed(2)})`,
            confidence,
            kValue,
            dValue,
            jValue
          });
        }
      }

      // 超买信号
      if (kValue >= this.config.kdj.overboughtThreshold && 
          dValue >= this.config.kdj.overboughtThreshold) {
        const strength = kValue >= 90 ? 'strong' : 'medium';
        const confidence = this.calculateKDJConfidence(kValue, dValue, jValue);

        signals.push({
          type: 'overbought',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'sell',
          color: ColorUtils.getSignalColor('sell'),
          description: `KDJ超买 (K: ${kValue.toFixed(2)}, D: ${dValue.toFixed(2)})`,
          confidence,
          kValue,
          dValue,
          jValue
        });
      }

      // 超卖信号
      if (kValue <= this.config.kdj.oversoldThreshold && 
          dValue <= this.config.kdj.oversoldThreshold) {
        const strength = kValue <= 10 ? 'strong' : 'medium';
        const confidence = this.calculateKDJConfidence(kValue, dValue, jValue);

        signals.push({
          type: 'oversold',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'buy',
          color: ColorUtils.getSignalColor('buy'),
          description: `KDJ超卖 (K: ${kValue.toFixed(2)}, D: ${dValue.toFixed(2)})`,
          confidence,
          kValue,
          dValue,
          jValue
        });
      }

      // J值极端值信号
      if (jValue >= this.config.kdj.jExtremeOverboughtThreshold) {
        signals.push({
          type: 'j_extreme_overbought',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength: 'strong',
          direction: 'sell',
          color: '#FF9800',
          description: `J值极度超买 (J: ${jValue.toFixed(2)})`,
          confidence: 0.8,
          kValue,
          dValue,
          jValue
        });
      }

      if (jValue <= this.config.kdj.jExtremeOversoldThreshold) {
        signals.push({
          type: 'j_extreme_oversold',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength: 'strong',
          direction: 'buy',
          color: '#FF9800',
          description: `J值极度超卖 (J: ${jValue.toFixed(2)})`,
          confidence: 0.8,
          kValue,
          dValue,
          jValue
        });
      }
    }

    return signals;
  }

  /**
   * 检测BOLL信号
   */
  detectBOLLSignals(
    upper: number[],
    middle: number[],
    lower: number[],
    prices: { high: number; low: number; close: number; open: number }[],
    dates: string[],
    startIndex: number = 0,
    endIndex: number = upper.length
  ): BOLLSignal[] {
    const signals: BOLLSignal[] = [];

    for (let i = startIndex; i < Math.min(endIndex, upper.length); i++) {
      const upperValue = upper[i];
      const middleValue = middle[i];
      const lowerValue = lower[i];
      const price = prices[i];

      if (upperValue === null || middleValue === null || lowerValue === null || !price) {
        continue;
      }

      // 上轨突破信号
      if (price.high > upperValue) {
        const strength = (price.high - upperValue) / upperValue > this.config.boll.breakoutThreshold ? 'strong' : 'medium';
        const confidence = this.calculateBOLLConfidence(price.high, upperValue, middleValue, lowerValue);

        signals.push({
          type: 'upper_breakout',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'sell',
          color: ColorUtils.getSignalColor('sell'),
          description: `BOLL上轨突破 (价格: ${price.high.toFixed(2)}, 上轨: ${upperValue.toFixed(2)})`,
          confidence,
          upperValue,
          middleValue,
          lowerValue,
          priceValue: price.high
        });
      }

      // 下轨突破信号
      if (price.low < lowerValue) {
        const strength = (lowerValue - price.low) / lowerValue > this.config.boll.breakoutThreshold ? 'strong' : 'medium';
        const confidence = this.calculateBOLLConfidence(price.low, upperValue, middleValue, lowerValue);

        signals.push({
          type: 'lower_breakout',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'buy',
          color: ColorUtils.getSignalColor('buy'),
          description: `BOLL下轨突破 (价格: ${price.low.toFixed(2)}, 下轨: ${lowerValue.toFixed(2)})`,
          confidence,
          upperValue,
          middleValue,
          lowerValue,
          priceValue: price.low
        });
      }

      // 中轨支撑信号
      if (price.close > middleValue && price.open <= middleValue) {
        const strength = Math.abs(price.close - middleValue) / middleValue > this.config.boll.supportResistanceThreshold ? 'strong' : 'medium';
        const confidence = this.calculateBOLLConfidence(price.close, upperValue, middleValue, lowerValue);

        signals.push({
          type: 'middle_support',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'buy',
          color: '#2196F3',
          description: `BOLL中轨支撑 (价格: ${price.close.toFixed(2)}, 中轨: ${middleValue.toFixed(2)})`,
          confidence,
          upperValue,
          middleValue,
          lowerValue,
          priceValue: price.close
        });
      }

      // 中轨阻力信号
      if (price.close < middleValue && price.open >= middleValue) {
        const strength = Math.abs(price.close - middleValue) / middleValue > this.config.boll.supportResistanceThreshold ? 'strong' : 'medium';
        const confidence = this.calculateBOLLConfidence(price.close, upperValue, middleValue, lowerValue);

        signals.push({
          type: 'middle_resistance',
          index: i,
          timestamp: dates[i] || `Index ${i}`,
          strength,
          direction: 'sell',
          color: '#2196F3',
          description: `BOLL中轨阻力 (价格: ${price.close.toFixed(2)}, 中轨: ${middleValue.toFixed(2)})`,
          confidence,
          upperValue,
          middleValue,
          lowerValue,
          priceValue: price.close
        });
      }
    }

    return signals;
  }

  /**
   * 计算MACD信号强度
   */
  private calculateMACDStrength(
    dif: number,
    dea: number,
    position: 'above_zero' | 'below_zero',
    type: 'golden_cross' | 'death_cross'
  ): SignalStrength {
    const diff = Math.abs(dif - dea);
    
    if (position === 'above_zero' && type === 'golden_cross') {
      return diff > 0.5 ? 'strong' : diff > 0.2 ? 'medium' : 'weak';
    } else if (position === 'below_zero' && type === 'death_cross') {
      return diff > 0.5 ? 'strong' : diff > 0.2 ? 'medium' : 'weak';
    } else {
      return diff > 0.3 ? 'medium' : 'weak';
    }
  }

  /**
   * 计算MACD信号置信度
   */
  private calculateMACDConfidence(dif: number, dea: number, histogram: number): number {
    const diff = Math.abs(dif - dea);
    const histogramStrength = Math.abs(histogram);
    
    // 基础置信度
    let confidence = Math.min(diff * 2, 0.8);
    
    // 柱状图强度调整
    confidence += Math.min(histogramStrength * 0.1, 0.2);
    
    return Math.min(confidence, 1.0);
  }

  /**
   * 计算RSI信号置信度
   */
  private calculateRSIConfidence(rsi6: number, rsi12: number, rsi24: number): number {
    // 基于RSI值的一致性
    const consistency = 1 - Math.abs(rsi6 - rsi12) / 100;
    const extremeLevel = Math.max(
      Math.abs(rsi6 - 50) / 50,
      Math.abs(rsi12 - 50) / 50,
      Math.abs(rsi24 - 50) / 50
    );
    
    return Math.min(consistency * extremeLevel, 1.0);
  }

  /**
   * 计算KDJ信号置信度
   */
  private calculateKDJConfidence(k: number, d: number, j: number): number {
    // 基于KDJ值的一致性
    const kdConsistency = 1 - Math.abs(k - d) / 100;
    const extremeLevel = Math.max(
      Math.abs(k - 50) / 50,
      Math.abs(d - 50) / 50,
      Math.abs(j - 50) / 50
    );
    
    return Math.min(kdConsistency * extremeLevel, 1.0);
  }

  /**
   * 计算BOLL信号置信度
   */
  private calculateBOLLConfidence(
    price: number,
    upper: number,
    middle: number,
    lower: number
  ): number {
    const bandWidth = (upper - lower) / middle;
    const pricePosition = (price - lower) / (upper - lower);
    
    // 基于价格在布林带中的位置和带宽
    let confidence = 0.5;
    
    if (pricePosition < 0.1 || pricePosition > 0.9) {
      confidence += 0.3; // 接近边界
    }
    
    if (bandWidth > 0.1) {
      confidence += 0.2; // 带宽较大
    }
    
    return Math.min(confidence, 1.0);
  }

  /**
   * 过滤信号（去除重复和弱信号）
   */
  filterSignals<T extends BaseSignal>(signals: T[], minConfidence: number = 0.3): T[] {
    return signals
      .filter(signal => signal.confidence >= minConfidence)
      .sort((a, b) => a.index - b.index)
      .reduce((filtered: T[], current) => {
        // 去除相邻的重复信号
        const lastSignal = filtered[filtered.length - 1];
        if (!lastSignal || Math.abs(current.index - lastSignal.index) > 2) {
          filtered.push(current);
        }
        return filtered;
      }, []);
  }

  /**
   * 更新配置
   */
  updateConfig(newConfig: Partial<SignalDetectionConfig>): void {
    this.config = { ...this.config, ...newConfig };
  }

  /**
   * 获取当前配置
   */
  getConfig(): SignalDetectionConfig {
    return { ...this.config };
  }
}

// 创建单例实例
export const signalDetectionService = new SignalDetectionService();

// 导出服务类
export default SignalDetectionService;
