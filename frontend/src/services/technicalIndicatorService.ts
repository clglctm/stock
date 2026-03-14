/**
 * 技术指标服务
 * 负责前端技术指标的计算、处理和可视化
 */

import { CandlestickData, IndicatorValue, ChartData, TechnicalAnalysisState } from '../types/technicalAnalysis';

// 技术指标计算结果接口
export interface IndicatorResult {
  name: string;
  values: number[];
  signals: string[];
  metadata: Record<string, any>;
}

// 移动平均线计算结果
export interface MovingAverageResult {
  period: number;
  values: number[];
  signals: string[];
}

// MACD计算结果
export interface MACDResult {
  macd: number[];
  signal: number[];
  macdHist: number[];
  signals: string[];
}

// 集成MACD数据格式
export interface IntegratedMACDData {
  dif: number[];
  dea: number[];
  macdHist: number[];
}

// RSI计算结果
export interface RSIResult {
  values: (number | null)[];
  signals: string[];
  overbought: boolean;
  oversold: boolean;
  startIndex: number;
  endIndex: number;
}

// KDJ计算结果
export interface KDJResult {
  k: number[];
  d: number[];
  j: number[];
  signals: string[];
}

// 布林带计算结果
export interface BollingerBandsResult {
  upper: number[];
  middle: number[];
  lower: number[];
  signals: string[];
}

class TechnicalIndicatorService {
  // 添加缓存机制
  private macdCache = new Map<string, MACDResult>();
  private emaCache = new Map<string, number[]>();
  
  /**
   * 日志记录器
   */
  private log(level: 'info' | 'warn' | 'error', message: string, data?: any): void {
    // 生产环境不输出调试日志
    if ('development' === 'development') {
      const timestamp = new Date().toISOString();
      const logMessage = `[${timestamp}] [TechnicalIndicatorService] [${level.toUpperCase()}] ${message}`;
      
      switch (level) {
        case 'info':
          console.info(logMessage, data);
          break;
        case 'warn':
          console.warn(logMessage, data);
          break;
        case 'error':
          console.error(logMessage, data);
          break;
      }
    }
  }
  
  /**
   * 生成缓存键
   */
  private generateCacheKey(data: number[], ...params: number[]): string {
    const dataHash = data.slice(-10).join(','); // 使用最后10个数据点作为标识
    const paramsHash = params.join(',');
    return `${dataHash}_${paramsHash}`;
  }
  /**
   * 计算简单移动平均线 (SMA)
   */
  calculateSMA(data: number[], period: number): number[] {
    if (data.length < period) {
      return new Array(data.length).fill(NaN);
    }

    const result: number[] = [];
    
    for (let i = 0; i < data.length; i++) {
      if (i < period - 1) {
        result.push(NaN);
      } else {
        const sum = data.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
        result.push(sum / period);
      }
    }
    
    return result;
  }

  /**
   * 计算指数移动平均线 (EMA)
   */
  calculateEMA(data: number[], period: number): number[] {
    if (data.length === 0) return [];
    
    // 检查缓存
    const cacheKey = this.generateCacheKey(data, period);
    if (this.emaCache.has(cacheKey)) {
      this.log('info', '从缓存获取EMA结果', { period, dataLength: data.length });
      return this.emaCache.get(cacheKey)!;
    }
    
    this.log('info', '开始计算EMA', { period, dataLength: data.length, dataSample: data.slice(0, 5) });
    
    const multiplier = 2 / (period + 1);
    const result: number[] = new Array(data.length).fill(NaN);
    
    // 数据不足时返回NaN数组
    if (data.length < period) {
      this.log('warn', '数据不足，无法计算EMA', { dataLength: data.length, requiredLength: period });
      this.emaCache.set(cacheKey, result);
      return result;
    }
    
    // 找到第一个有效值的位置
    let firstValidIndex = -1;
    for (let i = 0; i < data.length; i++) {
      if (!isNaN(data[i])) {
        firstValidIndex = i;
        break;
      }
    }
    
    if (firstValidIndex === -1) {
      this.log('warn', '数据中没有有效值', { dataLength: data.length });
      this.emaCache.set(cacheKey, result);
      return result;
    }
    
    // 从第一个有效值开始，寻找足够的数据点来计算初始SMA
    let smaStartIndex = firstValidIndex;
    let validCount = 0;
    
    // 从第一个有效值开始，收集足够的有效数据点
    for (let i = firstValidIndex; i < data.length && validCount < period; i++) {
      if (!isNaN(data[i])) {
        validCount++;
      }
    }
    
    if (validCount < period) {
      this.log('warn', '有效数据点不足，无法计算EMA', { 
        validCount: validCount, 
        requiredCount: period,
        firstValidIndex: firstValidIndex
      });
      this.emaCache.set(cacheKey, result);
      return result;
    }
    
    // 计算初始SMA值
    let sum = 0;
    let count = 0;
    for (let i = firstValidIndex; i < data.length && count < period; i++) {
      if (!isNaN(data[i])) {
        sum += data[i];
        count++;
      }
    }
    
    const smaIndex = firstValidIndex + count - 1;
    result[smaIndex] = sum / period;
    
    this.log('info', 'EMA初始值计算', { 
      initialValue: result[smaIndex], 
      sum: sum, 
      period: period,
      smaIndex: smaIndex,
      firstValidIndex: firstValidIndex,
      firstDataPoint: data[firstValidIndex],
      lastDataPoint: data[smaIndex]
    });
    
    // 计算后续EMA值
    for (let i = smaIndex + 1; i < data.length; i++) {
      if (!isNaN(result[i - 1]) && !isNaN(data[i])) {
        result[i] = (data[i] - result[i - 1]) * multiplier + result[i - 1];
      }
    }
    
    // 调试日志：检查EMA计算结果
    const validValues = result.filter(v => !isNaN(v));
    this.log('info', 'EMA计算完成', {
      period: period,
      totalLength: result.length,
      validValuesCount: validValues.length,
      firstValidIndex: result.findIndex(v => !isNaN(v)),
      firstValidValue: validValues[0],
      lastValidValue: validValues[validValues.length - 1],
      resultSample: result.slice(0, 10),
      dataSample: data.slice(0, 10),
      initialValue: result[smaIndex],
      multiplier: multiplier,
      smaIndex: smaIndex
    });
    
    // 缓存结果
    this.emaCache.set(cacheKey, result);
    return result;
  }

  /**
   * 计算MACD指标
   */
  calculateMACD(data: number[], fastPeriod: number = 12, slowPeriod: number = 26, signalPeriod: number = 9): MACDResult {
    try {
      this.log('info', '开始计算MACD指标', { dataLength: data.length, fastPeriod, slowPeriod, signalPeriod });
      
      // 输入验证
      if (!Array.isArray(data)) {
        throw new Error('输入数据必须是数组');
      }
      
      if (data.length === 0) {
        this.log('warn', '输入数据为空');
        return {
          macd: [],
          signal: [],
          macdHist: [],
          signals: []
        };
      }
      
      if (data.length < slowPeriod) {
        this.log('warn', '数据不足，无法计算MACD', { dataLength: data.length, requiredLength: slowPeriod });
        // 数据不足时返回全NaN数组
        const emptyArray = new Array(data.length).fill(NaN);
        return {
          macd: emptyArray,
          signal: emptyArray,
          macdHist: emptyArray,
          signals: []
        };
      }

      // 检查缓存
      const cacheKey = this.generateCacheKey(data, fastPeriod, slowPeriod, signalPeriod);
      if (this.macdCache.has(cacheKey)) {
        this.log('info', '从缓存获取MACD结果');
        return this.macdCache.get(cacheKey)!;
      }

      const fastEMA = this.calculateEMA(data, fastPeriod);
      const slowEMA = this.calculateEMA(data, slowPeriod);
      
      // 调试日志：检查EMA计算结果
      this.log('info', 'EMA计算结果检查', {
        fastEMALength: fastEMA.length,
        slowEMALength: slowEMA.length,
        fastEMAValidCount: fastEMA.filter(v => !isNaN(v)).length,
        slowEMAValidCount: slowEMA.filter(v => !isNaN(v)).length,
        fastEMASample: fastEMA.slice(0, 10),
        slowEMASample: slowEMA.slice(0, 10)
      });
      
      // 计算MACD线（DIF线）
      const macd: number[] = [];
      const dataLength = data.length;
      
      for (let i = 0; i < dataLength; i++) {
        if (!isNaN(fastEMA[i]) && !isNaN(slowEMA[i])) {
          macd.push(fastEMA[i] - slowEMA[i]);
        } else {
          macd.push(NaN);
        }
      }
      
      // 调试日志：检查DIF计算结果
      const macdValidCount = macd.filter(v => !isNaN(v)).length;
      this.log('info', 'DIF计算结果检查', {
        macdLength: macd.length,
        macdValidCount: macdValidCount,
        macdSample: macd.slice(0, 10),
        firstValidMacdIndex: macd.findIndex(v => !isNaN(v))
      });
      
      // 计算信号线（DEA线）
      const signal = this.calculateEMA(macd, signalPeriod);
      
      // 调试日志：检查DEA线计算
      this.log('info', 'DEA线计算调试', {
        macdLength: macd.length,
        signalLength: signal.length,
        macdSample: macd.slice(0, 10),
        signalSample: signal.slice(0, 10),
        validMacdCount: macd.filter(v => !isNaN(v)).length,
        validSignalCount: signal.filter(v => !isNaN(v)).length
      });
      
      // 计算柱状图（MACD Histogram）
      const histogram: number[] = [];
      for (let i = 0; i < dataLength; i++) {
        if (!isNaN(macd[i]) && !isNaN(signal[i])) {
          histogram.push(macd[i] - signal[i]);
        } else {
          histogram.push(NaN);
        }
      }
      
      // 生成交易信号
      const signals: string[] = [];
      for (let i = 1; i < dataLength; i++) {
        if (!isNaN(macd[i]) && !isNaN(signal[i]) && 
            !isNaN(macd[i-1]) && !isNaN(signal[i-1])) {
          if (macd[i] > signal[i] && macd[i - 1] <= signal[i - 1]) {
            signals.push('bullish');
          } else if (macd[i] < signal[i] && macd[i - 1] >= signal[i - 1]) {
            signals.push('bearish');
          } else {
            signals.push('neutral');
          }
        } else {
          signals.push('neutral');
        }
      }
      
      const result = {
        macd: macd,
        signal: signal,
        macdHist: histogram,
        signals
      };
      
      // 缓存结果
      this.macdCache.set(cacheKey, result);
      this.log('info', 'MACD计算完成', { 
        validMacdValues: macd.filter(v => !isNaN(v)).length,
        validSignalValues: signal.filter(v => !isNaN(v)).length,
        validHistogramValues: histogram.filter(v => !isNaN(v)).length,
        macdSample: macd.slice(0, 5),
        signalSample: signal.slice(0, 5)
      });
      
      return result;
    } catch (error) {
      this.log('error', 'MACD计算失败', error);
      
      // 返回安全的默认值
      const emptyArray = new Array(data.length).fill(NaN);
      return {
        macd: emptyArray,
        signal: emptyArray,
        macdHist: emptyArray,
        signals: new Array(data.length).fill('neutral')
      };
    }
  }

  /**
   * 计算集成MACD指标（用于图表集成）
   */
  calculateIntegratedMACD(data: number[], fastPeriod: number = 12, slowPeriod: number = 26, signalPeriod: number = 9): IntegratedMACDData {
    const macdResult = this.calculateMACD(data, fastPeriod, slowPeriod, signalPeriod);
    
    return {
      dif: macdResult.macd,
      dea: macdResult.signal,
      macdHist: macdResult.macdHist
    };
  }

  /**
   * 计算RSI指标（标准化版本）
   * 返回与输入数据长度一致的数组，前期数据用null填充
   */
  calculateRSI(data: number[], period: number = 14): RSIResult {
    const dataLength = data.length;
    const rsiValues: (number | null)[] = new Array(dataLength).fill(null);
    const signals: string[] = new Array(dataLength).fill('neutral');
    
    if (dataLength < period + 1) {
      return {
        values: rsiValues,
        signals,
        overbought: false,
        oversold: false,
        startIndex: period,
        endIndex: dataLength - 1
      };
    }
    
    const gains: number[] = [];
    const losses: number[] = [];
    
    // 计算价格变化
    for (let i = 1; i < dataLength; i++) {
      const change = data[i] - data[i - 1];
      gains.push(change > 0 ? change : 0);
      losses.push(change < 0 ? -change : 0);
    }
    
    // 计算初始平均收益和损失
    let avgGain = gains.slice(0, period).reduce((a, b) => a + b, 0) / period;
    let avgLoss = losses.slice(0, period).reduce((a, b) => a + b, 0) / period;
    
    // 计算RSI值（从period+1开始）
    for (let i = period; i < gains.length; i++) {
      avgGain = (avgGain * (period - 1) + gains[i]) / period;
      avgLoss = (avgLoss * (period - 1) + losses[i]) / period;
      
      const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
      const rsi = 100 - (100 / (1 + rs));
      
      // 索引对齐：RSI值对应第i+1个价格点（因为gains/losses从第2个价格点开始）
      const targetIndex = i + 1;
      if (targetIndex < dataLength) {
        rsiValues[targetIndex] = rsi;
        
        // 生成信号
        if (rsi > 70) {
          signals[targetIndex] = 'overbought';
        } else if (rsi < 30) {
          signals[targetIndex] = 'oversold';
        }
      }
    }
    
    // 计算当前RSI状态
    const validRSIValues = rsiValues.filter(v => v !== null) as number[];
    const currentRSI = validRSIValues[validRSIValues.length - 1];
    
    return {
      values: rsiValues,
      signals,
      overbought: currentRSI ? currentRSI > 70 : false,
      oversold: currentRSI ? currentRSI < 30 : false,
      startIndex: period + 1,
      endIndex: dataLength - 1
    };
  }

  /**
   * 计算KDJ指标
   */
  calculateKDJ(data: CandlestickData[], kPeriod: number = 9, dPeriod: number = 3, jPeriod: number = 3): KDJResult {
    if (data.length < kPeriod) {
      return {
        k: new Array(data.length).fill(NaN),
        d: new Array(data.length).fill(NaN),
        j: new Array(data.length).fill(NaN),
        signals: []
      };
    }
    
    // 创建与原始数据相同长度的数组，前kPeriod-1个位置填充NaN
    const k: number[] = new Array(data.length).fill(NaN);
    const d: number[] = new Array(data.length).fill(NaN);
    const j: number[] = new Array(data.length).fill(NaN);
    const signals: string[] = [];
    
    // 计算RSV
    const rsv: number[] = [];
    for (let i = kPeriod - 1; i < data.length; i++) {
      const periodData = data.slice(i - kPeriod + 1, i + 1);
      const highest = Math.max(...periodData.map(d => d.high));
      const lowest = Math.min(...periodData.map(d => d.low));
      const current = data[i].close;
      
      const rsvValue = ((current - lowest) / (highest - lowest)) * 100;
      rsv.push(rsvValue);
    }
    
    // 计算K值（从第kPeriod-1个位置开始）
    for (let i = 0; i < rsv.length; i++) {
      const dataIndex = i + kPeriod - 1; // 对应原始数据的索引
      if (i === 0) {
        k[dataIndex] = rsv[i];
      } else {
        k[dataIndex] = (2 * k[dataIndex - 1] + rsv[i]) / 3;
      }
    }
    
    // 计算D值（从第kPeriod-1个位置开始）
    for (let i = 0; i < rsv.length; i++) {
      const dataIndex = i + kPeriod - 1; // 对应原始数据的索引
      if (i === 0) {
        d[dataIndex] = k[dataIndex];
      } else {
        d[dataIndex] = (2 * d[dataIndex - 1] + k[dataIndex]) / 3;
      }
    }
    
    // 计算J值（从第kPeriod-1个位置开始）
    for (let i = 0; i < rsv.length; i++) {
      const dataIndex = i + kPeriod - 1; // 对应原始数据的索引
      j[dataIndex] = 3 * k[dataIndex] - 2 * d[dataIndex];
    }
    
    // 生成交易信号（从第kPeriod个位置开始）
    for (let i = kPeriod; i < data.length; i++) {
      if (k[i] > d[i] && k[i - 1] <= d[i - 1]) {
        signals.push('bullish');
      } else if (k[i] < d[i] && k[i - 1] >= d[i - 1]) {
        signals.push('bearish');
      } else {
        signals.push('neutral');
      }
    }
    
    return { k, d, j, signals };
  }

  /**
   * 计算布林带
   */
  calculateBollingerBands(data: number[], period: number = 20, stdDev: number = 2): BollingerBandsResult {
    if (data.length < period) {
      return {
        upper: new Array(data.length).fill(NaN),
        middle: new Array(data.length).fill(NaN),
        lower: new Array(data.length).fill(NaN),
        signals: []
      };
    }
    
    const middle = this.calculateSMA(data, period);
    // 创建与middle数组相同长度的upper和lower数组
    const upper: number[] = new Array(data.length).fill(NaN);
    const lower: number[] = new Array(data.length).fill(NaN);
    const signals: string[] = [];
    
    // 计算标准差和上下轨
    for (let i = period - 1; i < data.length; i++) {
      const periodData = data.slice(i - period + 1, i + 1);
      const mean = middle[i];
      
      // 计算标准差
      const variance = periodData.reduce((sum, value) => sum + Math.pow(value - mean, 2), 0) / period;
      const stdDeviation = Math.sqrt(variance);
      
      upper[i] = mean + stdDev * stdDeviation;
      lower[i] = mean - stdDev * stdDeviation;
      
      // 生成信号
      const currentPrice = data[i];
      if (currentPrice > upper[i]) {
        signals.push('overbought');
      } else if (currentPrice < lower[i]) {
        signals.push('oversold');
      } else {
        signals.push('neutral');
      }
    }
    
    return { upper, middle, lower, signals };
  }

  /**
   * 计算CCI指标
   */
  calculateCCI(data: CandlestickData[], period: number = 14): IndicatorResult {
    if (data.length < period) {
      return {
        name: 'CCI',
        values: new Array(data.length).fill(NaN),
        signals: [],
        metadata: { period }
      };
    }
    
    const cciValues: number[] = [];
    const signals: string[] = [];
    
    for (let i = period - 1; i < data.length; i++) {
      const periodData = data.slice(i - period + 1, i + 1);
      
      // 计算典型价格
      const typicalPrices = periodData.map(d => (d.high + d.low + d.close) / 3);
      const sma = typicalPrices.reduce((sum, tp) => sum + tp, 0) / period;
      
      // 计算平均偏差
      const meanDeviation = typicalPrices.reduce((sum, tp) => sum + Math.abs(tp - sma), 0) / period;
      
      // 计算CCI
      const currentTP = typicalPrices[typicalPrices.length - 1];
      const cci = (currentTP - sma) / (0.015 * meanDeviation);
      
      cciValues.push(cci);
      
      // 生成信号
      if (cci > 100) {
        signals.push('overbought');
      } else if (cci < -100) {
        signals.push('oversold');
      } else {
        signals.push('neutral');
      }
    }
    
    return {
      name: 'CCI',
      values: cciValues,
      signals,
      metadata: { period }
    };
  }

  /**
   * 计算OBV指标
   */
  calculateOBV(data: CandlestickData[]): IndicatorResult {
    if (data.length < 2) {
      return {
        name: 'OBV',
        values: new Array(data.length).fill(0),
        signals: [],
        metadata: {}
      };
    }
    
    const obvValues: number[] = [data[0].volume];
    const signals: string[] = [];
    
    for (let i = 1; i < data.length; i++) {
      let obv = obvValues[i - 1];
      
      if (data[i].close > data[i - 1].close) {
        obv += data[i].volume;
      } else if (data[i].close < data[i - 1].close) {
        obv -= data[i].volume;
      }
      // 如果价格相等，OBV不变
      
      obvValues.push(obv);
      
      // 生成信号（简化版）
      if (i >= 2) {
        if (obvValues[i] > obvValues[i - 1] && obvValues[i - 1] > obvValues[i - 2]) {
          signals.push('bullish');
        } else if (obvValues[i] < obvValues[i - 1] && obvValues[i - 1] < obvValues[i - 2]) {
          signals.push('bearish');
        } else {
          signals.push('neutral');
        }
      }
    }
    
    return {
      name: 'OBV',
      values: obvValues,
      signals,
      metadata: {}
    };
  }

  /**
   * 处理图表数据，计算所有选中的技术指标
   */
  processChartData(
    data: CandlestickData[],
    selectedIndicators: string[],
    maPeriods: number[] = [5, 10, 20, 30]
  ): ChartData {
    const dates = data.map(d => d.date);
    const prices = data.map(d => [d.open, d.close, d.low, d.high]);
    const volumes = data.map(d => d.volume);
    
    // 计算移动平均线
    const maData: Record<number, number[]> = {};
    const closePrices = data.map(d => d.close);
    
    maPeriods.forEach(period => {
      maData[period] = this.calculateSMA(closePrices, period);
    });
    
    // 计算技术指标
    const indicators: Record<string, any> = {};
    
    selectedIndicators.forEach(indicator => {
      switch (indicator) {
        case 'MA':
          // MA已经在上面计算了
          break;
        case 'EMA':
          maPeriods.forEach(period => {
            indicators[`EMA${period}`] = this.calculateEMA(closePrices, period);
          });
          break;
        case 'MACD':
          const macdResult = this.calculateMACD(closePrices);
          indicators.MACD = macdResult;
          break;
        case 'RSI':
          const rsiResult = this.calculateRSI(closePrices);
          indicators.RSI = rsiResult;
          break;
        case 'KDJ':
          const kdjResult = this.calculateKDJ(data);
          indicators.KDJ = kdjResult;
          break;
        case 'BOLL':
          const bollResult = this.calculateBollingerBands(closePrices);
          indicators.BOLL = bollResult;
          break;
        case 'CCI':
          const cciResult = this.calculateCCI(data);
          indicators.CCI = cciResult;
          break;
        case 'OBV':
          const obvResult = this.calculateOBV(data);
          indicators.OBV = obvResult;
          break;
      }
    });
    
    return {
      dates,
      prices,
      volumes,
      maData,
      indicators
    };
  }

  /**
   * 清理缓存
   */
  clearCache(): void {
    this.macdCache.clear();
    this.emaCache.clear();
  }

  /**
   * 获取缓存统计信息
   */
  getCacheStats(): { macdCacheSize: number; emaCacheSize: number } {
    return {
      macdCacheSize: this.macdCache.size,
      emaCacheSize: this.emaCache.size
    };
  }

  /**
   * 生成技术分析信号摘要
   */
  generateSignalSummary(indicators: Record<string, any>): {
    bullish: number;
    bearish: number;
    neutral: number;
    overall: string;
  } {
    let bullish = 0;
    let bearish = 0;
    let neutral = 0;
    
    Object.values(indicators).forEach((indicator: any) => {
      if (indicator.signals && indicator.signals.length > 0) {
        const lastSignal = indicator.signals[indicator.signals.length - 1];
        switch (lastSignal) {
          case 'bullish':
            bullish++;
            break;
          case 'bearish':
            bearish++;
            break;
          default:
            neutral++;
        }
      }
    });
    
    const total = bullish + bearish + neutral;
    let overall = 'neutral';
    
    if (total > 0) {
      const bullishRatio = bullish / total;
      const bearishRatio = bearish / total;
      
      if (bullishRatio > 0.6) {
        overall = 'strong_bullish';
      } else if (bullishRatio > 0.4) {
        overall = 'bullish';
      } else if (bearishRatio > 0.6) {
        overall = 'strong_bearish';
      } else if (bearishRatio > 0.4) {
        overall = 'bearish';
      }
    }
    
    return { bullish, bearish, neutral, overall };
  }
}

// 创建单例实例
export const technicalIndicatorService = new TechnicalIndicatorService();
export default technicalIndicatorService;
