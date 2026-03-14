/**
 * MACD绘制服务
 * =============
 * 
 * 功能特性：
 * - 统一的MACD绘制接口
 * - 标准化的数据访问方式
 * - 一致的绘制逻辑
 * - 支持多种图表组件
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import { IntegratedMACDData } from './technicalIndicatorService';

// MACD信号检测接口
export interface MACDSignal {
  type: 'golden_cross' | 'death_cross';
  position: 'above_zero' | 'below_zero';
  strength: 'strong' | 'medium' | 'weak';
  index: number;
  difValue: number;
  deaValue: number;
  timestamp: string;
}

// MACD绘制配置接口
export interface MACDDrawingConfig {
  macdData: IntegratedMACDData;
  visibleRange: {
    startIndex: number;
    endIndex: number;
  };
  dimensions: {
    padding: {
      left: number;
      top: number;
    };
    width: number;
    height: number;
  };
  colors: {
    dif: string;
    dea: string;
    histogramPositive: string;
    histogramNegative: string;
    zeroLine: string;
  };
  lineWidth: number;
  chartWidth: number;
  macdChartHeight: number;
  macdOffsetY?: number; // MACD图表相对于顶部的偏移量
}

// MACD范围接口
export interface MACDRange {
  min: number;
  max: number;
  range: number;
}

// 验证结果接口
export interface ValidationResult {
  isValid: boolean;
  errors: string[];
  warnings: string[];
}

// MACD绘制服务类
class MACDDrawingService {
  /**
   * 日志记录器
   */
  private log(level: 'info' | 'warn' | 'error', message: string, data?: any): void {
    // 生产环境不输出调试日志
    if (true) { // 总是显示日志用于调试
      const timestamp = new Date().toISOString();
      const logMessage = `[${timestamp}] [MACDDrawingService] [${level.toUpperCase()}] ${message}`;
      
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
   * 验证MACD数据完整性
   */
  validateMACDData(macdData: IntegratedMACDData): ValidationResult {
    const errors: string[] = [];
    const warnings: string[] = [];

    // 检查数据是否存在
    if (!macdData) {
      errors.push('MACD数据不存在');
      return { isValid: false, errors, warnings };
    }

    // 检查数组长度一致性
    const difLength = macdData.dif?.length || 0;
    const deaLength = macdData.dea?.length || 0;
    const histogramLength = macdData.macdHist?.length || 0;

    if (difLength !== deaLength || difLength !== histogramLength) {
      errors.push(`MACD数组长度不一致: DIF=${difLength}, DEA=${deaLength}, Histogram=${histogramLength}`);
    }

    // 检查数据有效性
    if (difLength === 0) {
      errors.push('DIF数据为空');
    }

    if (deaLength === 0) {
      errors.push('DEA数据为空');
    }

    if (histogramLength === 0) {
      errors.push('柱状图数据为空');
    }

    // 检查数值有效性
    if (macdData.dif) {
      const validDifValues = macdData.dif.filter(v => !isNaN(v) && v !== null && v !== undefined);
      if (validDifValues.length === 0) {
        warnings.push('DIF数据中没有有效数值');
      }
    }

    if (macdData.dea) {
      const validDeaValues = macdData.dea.filter(v => !isNaN(v) && v !== null && v !== undefined);
      if (validDeaValues.length === 0) {
        warnings.push('DEA数据中没有有效数值');
      }
    }

    return {
      isValid: errors.length === 0,
      errors,
      warnings
    };
  }

  /**
   * 计算MACD数据范围
   */
  calculateMACDRange(macdData: IntegratedMACDData, visibleRange: { startIndex: number; endIndex: number }): MACDRange {
    const { startIndex, endIndex } = visibleRange;
    let min = Infinity;
    let max = -Infinity;

    // 检查DIF和DEA的范围
    for (let i = startIndex; i <= endIndex; i++) {
      if (macdData.dif && !isNaN(macdData.dif[i]) && macdData.dif[i] !== null) {
        min = Math.min(min, macdData.dif[i]);
        max = Math.max(max, macdData.dif[i]);
      }
      if (macdData.dea && !isNaN(macdData.dea[i]) && macdData.dea[i] !== null) {
        min = Math.min(min, macdData.dea[i]);
        max = Math.max(max, macdData.dea[i]);
      }
    }

    // 如果没有有效数据，返回默认范围
    if (min === Infinity || max === -Infinity) {
      return { min: -0.1, max: 0.1, range: 0.2 };
    }

    // 添加一些边距
    const range = max - min;
    const margin = range * 0.1;
    return {
      min: min - margin,
      max: max + margin,
      range: range + 2 * margin
    };
  }

  /**
   * 检测MACD金叉死叉信号
   */
  detectCrossSignals(macdData: IntegratedMACDData, visibleRange: { startIndex: number; endIndex: number }): MACDSignal[] {
    const signals: MACDSignal[] = [];
    const { startIndex, endIndex } = visibleRange;
    
    // 确保数据存在
    if (!macdData.dif || !macdData.dea) {
      return signals;
    }
    
    // 检测交叉点
    for (let i = Math.max(1, startIndex); i <= Math.min(endIndex, macdData.dif.length - 1); i++) {
      const prevDif = macdData.dif[i - 1];
      const currDif = macdData.dif[i];
      const prevDea = macdData.dea[i - 1];
      const currDea = macdData.dea[i];
      
      // 检查数据有效性
      if (isNaN(prevDif) || isNaN(currDif) || isNaN(prevDea) || isNaN(currDea)) {
        continue;
      }
      
      // 检测金叉：DIF从下向上穿越DEA
      if (prevDif <= prevDea && currDif > currDea) {
        const position = currDif >= 0 && currDea >= 0 ? 'above_zero' : 'below_zero';
        const strength = this.calculateSignalStrength(currDif, currDea, position, 'golden_cross');
        
        signals.push({
          type: 'golden_cross',
          position,
          strength,
          index: i,
          difValue: currDif,
          deaValue: currDea,
          timestamp: `Index ${i}`
        });
      }
      
      // 检测死叉：DIF从上向下穿越DEA
      if (prevDif >= prevDea && currDif < currDea) {
        const position = currDif >= 0 && currDea >= 0 ? 'above_zero' : 'below_zero';
        const strength = this.calculateSignalStrength(currDif, currDea, position, 'death_cross');
        
        signals.push({
          type: 'death_cross',
          position,
          strength,
          index: i,
          difValue: currDif,
          deaValue: currDea,
          timestamp: `Index ${i}`
        });
      }
    }
    
    return signals;
  }

  /**
   * 计算信号强度
   */
  private calculateSignalStrength(dif: number, dea: number, position: 'above_zero' | 'below_zero', type: 'golden_cross' | 'death_cross'): 'strong' | 'medium' | 'weak' {
    const distance = Math.abs(dif - dea);
    
    if (type === 'golden_cross') {
      if (position === 'above_zero') {
        // 零轴上方金叉：较强的买入信号
        return distance > 0.02 ? 'strong' : 'medium';
      } else {
        // 零轴下方金叉：信号强度较弱
        return distance > 0.01 ? 'medium' : 'weak';
      }
    } else {
      if (position === 'below_zero') {
        // 零轴下方死叉：较强的卖出信号
        return distance > 0.02 ? 'strong' : 'medium';
      } else {
        // 零轴上方死叉：可能是获利了结
        return distance > 0.01 ? 'medium' : 'weak';
      }
    }
  }

  /**
   * 绘制MACD线（DIF和DEA）
   */
  drawMACDLines(ctx: CanvasRenderingContext2D, config: MACDDrawingConfig): void {
    try {
      this.log('info', '开始绘制MACD线', { visibleRange: config.visibleRange });
      
      const { macdData, visibleRange, dimensions, colors, lineWidth, chartWidth } = config;
      
      // 验证数据
      const validation = this.validateMACDData(macdData);
      if (!validation.isValid) {
        this.log('error', 'MACD数据验证失败', validation.errors);
        return;
      }
      
      if (validation.warnings.length > 0) {
        this.log('warn', 'MACD数据验证警告', validation.warnings);
      }

    // 计算MACD范围
    const macdRange = this.calculateMACDRange(macdData, visibleRange);
    
    // MACD值到Y坐标的转换函数
    const macdValueToY = (value: number) => {
      const range = macdRange.range;
      if (range === 0) return (config.macdOffsetY || dimensions.padding.top) + config.macdChartHeight / 2;
      
      // 使用提供的偏移量或默认偏移量
      const macdStartY = config.macdOffsetY || dimensions.padding.top;
      
      return macdStartY + 
        ((macdRange.max - value) / range) * config.macdChartHeight;
    };

    // 索引到X坐标的转换函数
    const indexToX = (index: number) => {
      const visibleDataCount = visibleRange.endIndex - visibleRange.startIndex + 1;
      const barWidth = chartWidth / Math.max(1, visibleDataCount);
      return dimensions.padding.left + (index - visibleRange.startIndex) * barWidth + barWidth / 2;
    };

    // 绘制零轴
    ctx.strokeStyle = colors.zeroLine;
    ctx.lineWidth = 1;
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    const zeroY = macdValueToY(0);
    ctx.moveTo(dimensions.padding.left, zeroY);
    ctx.lineTo(dimensions.padding.left + chartWidth, zeroY);
    ctx.stroke();
    ctx.setLineDash([]);

      // 绘制DIF线
      this.drawLine(ctx, macdData.dif, visibleRange, indexToX, macdValueToY, colors.dif, lineWidth);

      // 绘制DEA线
      this.log('info', '绘制DEA线', { 
        deaLength: macdData.dea.length, 
        visibleRange: visibleRange,
        deaSample: macdData.dea.slice(visibleRange.startIndex, visibleRange.endIndex + 1).slice(0, 5),
        deaColor: colors.dea,
        lineWidth: lineWidth
      });
      
      // 检查DEA数据是否有效
      const visibleDeaData = macdData.dea.slice(visibleRange.startIndex, visibleRange.endIndex + 1);
      const validDeaCount = visibleDeaData.filter(v => !isNaN(v) && v !== null && v !== undefined).length;
      this.log('info', 'DEA数据有效性检查', {
        visibleDeaDataLength: visibleDeaData.length,
        validDeaCount: validDeaCount,
        firstValidDeaIndex: visibleDeaData.findIndex(v => !isNaN(v) && v !== null && v !== undefined),
        lastValidDeaIndex: visibleDeaData.map((v, i) => !isNaN(v) && v !== null && v !== undefined ? i : -1).filter(i => i !== -1).pop()
      });
      
      this.drawLine(ctx, macdData.dea, visibleRange, indexToX, macdValueToY, colors.dea, lineWidth);
      
      this.log('info', 'MACD线绘制完成');
    } catch (error) {
      this.log('error', 'MACD线绘制失败', error);
    }
  }

  /**
   * 绘制MACD柱状图
   */
  drawMACDHistogram(ctx: CanvasRenderingContext2D, config: MACDDrawingConfig): void {
    const { macdData, visibleRange, dimensions, colors, chartWidth } = config;
    
    // 验证数据
    const validation = this.validateMACDData(macdData);
    if (!validation.isValid) {
      console.warn('MACD数据验证失败:', validation.errors);
      return;
    }

    // 计算MACD范围
    const macdRange = this.calculateMACDRange(macdData, visibleRange);
    
    // MACD值到Y坐标的转换函数
    const macdValueToY = (value: number) => {
      const range = macdRange.range;
      if (range === 0) return (config.macdOffsetY || dimensions.padding.top) + config.macdChartHeight / 2;
      
      // 使用提供的偏移量或默认偏移量
      const macdStartY = config.macdOffsetY || dimensions.padding.top;
      
      return macdStartY + 
        ((macdRange.max - value) / range) * config.macdChartHeight;
    };

    // 索引到X坐标的转换函数
    const indexToX = (index: number) => {
      const visibleDataCount = visibleRange.endIndex - visibleRange.startIndex + 1;
      const barWidth = chartWidth / Math.max(1, visibleDataCount);
      return dimensions.padding.left + (index - visibleRange.startIndex) * barWidth + barWidth / 2;
    };

    const barWidth = chartWidth / Math.max(1, visibleRange.endIndex - visibleRange.startIndex + 1);
    const halfBarWidth = barWidth * 0.4;
    const zeroY = macdValueToY(0);

    // 绘制柱状图
    for (let i = visibleRange.startIndex; i <= visibleRange.endIndex; i++) {
      const histogramValue = macdData.macdHist[i];
      
      if (!isNaN(histogramValue) && histogramValue !== null && histogramValue !== undefined) {
        const x = indexToX(i);
        const y = macdValueToY(histogramValue);
        
        // 设置颜色：正柱状图为红色，负柱状图为绿色
        ctx.fillStyle = histogramValue >= 0 ? colors.histogramPositive : colors.histogramNegative;
        
        // 绘制柱子
        const height = Math.abs(y - zeroY);
        const topY = Math.min(y, zeroY);
        ctx.fillRect(x - halfBarWidth, topY, barWidth * 0.8, height);
      }
    }
  }

  /**
   * 绘制MACD信号标注
   */
  drawMACDSignals(ctx: CanvasRenderingContext2D, config: MACDDrawingConfig): void {
    const { macdData, visibleRange, dimensions, chartWidth } = config;
    
    // 检测信号
    const signals = this.detectCrossSignals(macdData, visibleRange);
    
    if (signals.length === 0) {
      return;
    }
    
    // 计算MACD范围
    const macdRange = this.calculateMACDRange(macdData, visibleRange);
    
    // MACD值到Y坐标的转换函数
    const macdValueToY = (value: number) => {
      const range = macdRange.range;
      if (range === 0) return (config.macdOffsetY || dimensions.padding.top) + config.macdChartHeight / 2;
      
      const macdStartY = config.macdOffsetY || dimensions.padding.top;
      return macdStartY + ((macdRange.max - value) / range) * config.macdChartHeight;
    };
    
    // 索引到X坐标的转换函数
    const indexToX = (index: number) => {
      const visibleDataCount = visibleRange.endIndex - visibleRange.startIndex + 1;
      const barWidth = chartWidth / Math.max(1, visibleDataCount);
      return dimensions.padding.left + (index - visibleRange.startIndex) * barWidth + barWidth / 2;
    };
    
    // 绘制信号标注
    signals.forEach(signal => {
      const x = indexToX(signal.index);
      const y = macdValueToY(Math.max(signal.difValue, signal.deaValue));
      
      // 设置文字样式
      ctx.save();
      ctx.font = '12px Arial';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'bottom';
      
      // 根据信号类型设置颜色
      if (signal.type === 'golden_cross') {
        ctx.fillStyle = signal.strength === 'strong' ? '#ff0000' : 
                       signal.strength === 'medium' ? '#ff6666' : '#ffcccc';
      } else {
        ctx.fillStyle = signal.strength === 'strong' ? '#00ff00' : 
                       signal.strength === 'medium' ? '#66ff66' : '#ccffcc';
      }
      
      // 绘制文字背景
      const text = signal.type === 'golden_cross' ? '金叉' : '死叉';
      const textWidth = ctx.measureText(text).width;
      const padding = 4;
      
      ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
      ctx.fillRect(x - textWidth/2 - padding, y - 20, textWidth + padding * 2, 16);
      
      // 绘制文字
      if (signal.type === 'golden_cross') {
        ctx.fillStyle = signal.strength === 'strong' ? '#ff0000' : 
                       signal.strength === 'medium' ? '#ff6666' : '#ffcccc';
      } else {
        ctx.fillStyle = signal.strength === 'strong' ? '#00ff00' : 
                       signal.strength === 'medium' ? '#66ff66' : '#ccffcc';
      }
      
      ctx.fillText(text, x, y - 4);
      
      // 绘制信号强度指示器
      if (signal.strength === 'strong') {
        ctx.fillStyle = '#ffff00';
        ctx.fillRect(x - 2, y - 18, 4, 4);
      }
      
      ctx.restore();
    });
  }

  /**
   * 绘制单条线
   */
  private drawLine(
    ctx: CanvasRenderingContext2D,
    data: number[],
    visibleRange: { startIndex: number; endIndex: number },
    indexToX: (index: number) => number,
    valueToY: (value: number) => number,
    color: string,
    lineWidth: number
  ): void {
    this.log('info', '开始绘制线条', {
      dataLength: data.length,
      visibleRange: visibleRange,
      color: color,
      lineWidth: lineWidth,
      dataSample: data.slice(visibleRange.startIndex, visibleRange.endIndex + 1).slice(0, 5)
    });
    
    ctx.strokeStyle = color;
    ctx.lineWidth = lineWidth;
    ctx.beginPath();
    
    let firstPoint = true;
    let validPointCount = 0;
    
    for (let i = visibleRange.startIndex; i <= visibleRange.endIndex; i++) {
      const value = data[i];
      
      if (!isNaN(value) && value !== null && value !== undefined) {
        const x = indexToX(i);
        const y = valueToY(value);
        
        if (firstPoint) {
          ctx.moveTo(x, y);
          firstPoint = false;
          validPointCount++;
        } else {
          ctx.lineTo(x, y);
          validPointCount++;
        }
      } else if (!firstPoint) {
        // 如果遇到无效值，结束当前路径并开始新路径
        ctx.stroke();
        ctx.beginPath();
        firstPoint = true;
      }
    }
    
    if (!firstPoint) {
      ctx.stroke();
    }
    
    this.log('info', '线条绘制完成', {
      validPointCount: validPointCount,
      color: color
    });
  }
}

// 导出单例实例
export const macdDrawingService = new MACDDrawingService();
export default macdDrawingService;
