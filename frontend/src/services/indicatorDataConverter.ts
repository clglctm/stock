/**
 * 技术指标数据转换服务
 * ====================
 * 
 * 功能：
 * - 将unifiedDataService返回的技术指标数据转换为CandlestickChart组件期望的格式
 * - 支持MACD、RSI、KDJ、BOLL等技术指标的转换
 * - 提供统一的数据格式转换接口
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-25
 */

import { IndicatorData } from '../components/charts/CandlestickChart';
import { UnifiedChartData } from './unifiedDataService';

// 技术指标转换器接口
interface IndicatorConverter {
  convertMACD(macdData: any): IndicatorData[];
  convertRSI(rsiData: {values: number[], period: number}): IndicatorData;
  convertKDJ(kdjData: {k: number[], d: number[], j: number[]}): IndicatorData[];
  convertBOLL(bollData: {upper: number[], middle: number[], lower: number[]}): IndicatorData[];
  convertAllIndicators(unifiedIndicators: UnifiedChartData['indicators']): IndicatorData[];
}

class IndicatorDataConverter implements IndicatorConverter {
  
  /**
   * 转换MACD指标数据
   */
  convertMACD(macdData: any): IndicatorData[] {
    if (!macdData) return [];
    
    const indicators: IndicatorData[] = [];
    
    // 转换DIF线
    if (macdData.dif && Array.isArray(macdData.dif)) {
      indicators.push({
        name: 'DIF',
        values: macdData.dif.map((value: number) => value || null),
        color: '#2196F3',
        enabled: true,
        type: 'line'
      });
    }
    
    // 转换DEA线
    if (macdData.dea && Array.isArray(macdData.dea)) {
      indicators.push({
        name: 'DEA',
        values: macdData.dea.map((value: number) => value || null),
        color: '#FF9800',
        enabled: true,
        type: 'line'
      });
    }
    
    // 转换MACD柱状图
    if (macdData.histogram && Array.isArray(macdData.histogram)) {
      indicators.push({
        name: 'MACD',
        values: macdData.histogram.map((value: number) => value || null),
        color: '#F44336',
        enabled: true,
        type: 'histogram'
      });
    }
    
    return indicators;
  }
  
  /**
   * 转换RSI指标数据
   */
  convertRSI(rsiData: {values: number[], period: number}): IndicatorData {
    if (!rsiData || !rsiData.values || !Array.isArray(rsiData.values)) {
      return {
        name: 'RSI',
        values: [],
        color: '#2196F3',
        enabled: false,
        type: 'line'
      };
    }
    
    return {
      name: 'RSI',
      values: rsiData.values.map((value: number) => value || null),
      color: '#2196F3',
      enabled: true,
      type: 'line'
    };
  }
  
  /**
   * 转换KDJ指标数据
   */
  convertKDJ(kdjData: {k: number[], d: number[], j: number[]}): IndicatorData[] {
    if (!kdjData) return [];
    
    const indicators: IndicatorData[] = [];
    
    // 转换K线
    if (kdjData.k && Array.isArray(kdjData.k)) {
      indicators.push({
        name: 'K',
        values: kdjData.k.map((value: number) => value || null),
        color: '#2196F3',
        enabled: true,
        type: 'line'
      });
    }
    
    // 转换D线
    if (kdjData.d && Array.isArray(kdjData.d)) {
      indicators.push({
        name: 'D',
        values: kdjData.d.map((value: number) => value || null),
        color: '#FF9800',
        enabled: true,
        type: 'line'
      });
    }
    
    // 转换J线
    if (kdjData.j && Array.isArray(kdjData.j)) {
      indicators.push({
        name: 'J',
        values: kdjData.j.map((value: number) => value || null),
        color: '#9C27B0',
        enabled: true,
        type: 'line'
      });
    }
    
    return indicators;
  }
  
  /**
   * 转换BOLL指标数据
   */
  convertBOLL(bollData: {upper: number[], middle: number[], lower: number[]}): IndicatorData[] {
    if (!bollData) return [];
    
    const indicators: IndicatorData[] = [];
    
    // 转换上轨线
    if (bollData.upper && Array.isArray(bollData.upper)) {
      indicators.push({
        name: 'BOLL_Upper',
        values: bollData.upper.map((value: number) => value || null),
        color: '#F44336',
        enabled: true,
        type: 'line'
      });
    }
    
    // 转换中轨线
    if (bollData.middle && Array.isArray(bollData.middle)) {
      indicators.push({
        name: 'BOLL_Middle',
        values: bollData.middle.map((value: number) => value || null),
        color: '#FF9800',
        enabled: true,
        type: 'line'
      });
    }
    
    // 转换下轨线
    if (bollData.lower && Array.isArray(bollData.lower)) {
      indicators.push({
        name: 'BOLL_Lower',
        values: bollData.lower.map((value: number) => value || null),
        color: '#4CAF50',
        enabled: true,
        type: 'line'
      });
    }
    
    return indicators;
  }
  
  /**
   * 转换所有技术指标数据
   */
  convertAllIndicators(unifiedIndicators: UnifiedChartData['indicators']): IndicatorData[] {
    if (!unifiedIndicators) return [];
    
    const allIndicators: IndicatorData[] = [];
    
    // 转换MACD指标
    if (unifiedIndicators.macd) {
      const macdIndicators = this.convertMACD(unifiedIndicators.macd);
      allIndicators.push(...macdIndicators);
    }
    
    // 转换RSI指标
    if (unifiedIndicators.rsi) {
      const rsiIndicator = this.convertRSI(unifiedIndicators.rsi);
      if (rsiIndicator.enabled) {
        allIndicators.push(rsiIndicator);
      }
    }
    
    // 转换KDJ指标
    if (unifiedIndicators.kdj) {
      const kdjIndicators = this.convertKDJ(unifiedIndicators.kdj);
      allIndicators.push(...kdjIndicators);
    }
    
    // 转换BOLL指标
    if (unifiedIndicators.bollinger) {
      const bollIndicators = this.convertBOLL(unifiedIndicators.bollinger);
      allIndicators.push(...bollIndicators);
    }
    
    console.log('IndicatorDataConverter: 转换完成', {
      totalIndicators: allIndicators.length,
      indicatorNames: allIndicators.map(ind => ind.name),
      enabledCount: allIndicators.filter(ind => ind.enabled).length
    });
    
    return allIndicators;
  }
  
  /**
   * 验证转换后的数据质量
   */
  validateConvertedData(indicators: IndicatorData[]): {valid: boolean, errors: string[]} {
    const errors: string[] = [];
    
    indicators.forEach(indicator => {
      if (!indicator.name) {
        errors.push(`指标缺少名称`);
      }
      
      if (!Array.isArray(indicator.values)) {
        errors.push(`指标 ${indicator.name} 的值不是数组`);
      } else {
        const validValues = indicator.values.filter(v => v !== null && v !== undefined && !isNaN(v));
        if (validValues.length === 0) {
          errors.push(`指标 ${indicator.name} 没有有效值`);
        }
      }
      
      if (!indicator.color) {
        errors.push(`指标 ${indicator.name} 缺少颜色`);
      }
    });
    
    return {
      valid: errors.length === 0,
      errors
    };
  }
}

// 导出转换器实例
export const indicatorDataConverter = new IndicatorDataConverter();

// 导出类型
export type { IndicatorConverter };
