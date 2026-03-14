/**
 * 技术指标数据适配器
 * ==================
 * 
 * 功能特性：
 * - 智能数据格式识别和转换
 * - 支持多种后端数据格式
 * - 自动容错和降级处理
 * - 性能优化缓存机制
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-15
 */

// 标准化的图表数据格式
export interface MACDChartData {
  dif: number[];
  dea: number[];
  macdHist: number[];
}

export interface RSIChartData {
  values: number[];
  period: number;
}

export interface KDJChartData {
  k: number[];
  d: number[];
  j: number[];
}

export interface BOLLChartData {
  upper: number[];
  middle: number[];
  lower: number[];
}

export interface MovingAverageChartData {
  period: number;
  values: (number | null)[];
  color: string;
  enabled: boolean;
}

// 数据格式类型
export type DataFormat = 'array' | 'object' | 'mixed' | 'unknown';

// 指标适配结果
export interface IndicatorAdaptResult<T> {
  success: boolean;
  data: T | null;
  format: DataFormat;
  message?: string;
}

class TechnicalIndicatorAdapter {
  private cache = new Map<string, any>();
  private readonly CACHE_TTL = 5 * 60 * 1000; // 5分钟缓存

  /**
   * 智能识别数据格式
   */
  private detectDataFormat(data: any): DataFormat {
    if (!data) return 'unknown';
    
    if (Array.isArray(data)) {
      return 'array';
    }
    
    if (typeof data === 'object') {
      // 检查是否是对象数组的格式
      const values = Object.values(data);
      if (values.length > 0 && Array.isArray(values[0])) {
        return 'object';
      }
      
      // 检查是否是单个对象格式
      if (values.some(v => typeof v === 'number')) {
        return 'object';
      }
    }
    
    return 'unknown';
  }

  /**
   * 适配MACD数据
   */
  adaptMACDData(rawData: any): IndicatorAdaptResult<MACDChartData> {
    const cacheKey = `macd_${JSON.stringify(rawData)}`;
    const cached = this.getFromCache(cacheKey);
    if (cached) {
      return cached;
    }

    try {
      const format = this.detectDataFormat(rawData);
      
      if (!rawData || format === 'unknown') {
        const result: IndicatorAdaptResult<MACDChartData> = {
          success: false,
          data: null,
          format,
          message: 'MACD数据格式不支持'
        };
        this.setCache(cacheKey, result);
        return result;
      }

      let macdData: MACDChartData;

      if (format === 'array') {
        // 数组格式：期望 [{macd: number, signal: number, histogram: number}, ...]
        macdData = {
          dif: rawData.map((item: any) => item.macd || item.dif || 0),
          dea: rawData.map((item: any) => item.signal || item.dea || 0),
          macdHist: rawData.map((item: any) => item.histogram || item.macdHist || 0)
        };
      } else {
        // 对象格式：期望 {dif: number[], dea: number[], macdHist: number[]}
        macdData = {
          dif: rawData.dif || rawData.macd || [],
          dea: rawData.dea || rawData.signal || [],
          macdHist: rawData.macdHist || rawData.histogram || []
        };
      }

      // 验证数据完整性
      if (macdData.dif.length === 0 || macdData.dea.length === 0) {
        throw new Error('MACD数据不完整');
      }

      const result: IndicatorAdaptResult<MACDChartData> = {
        success: true,
        data: macdData,
        format,
        message: 'MACD数据适配成功'
      };

      this.setCache(cacheKey, result);
      return result;

    } catch (error) {
      console.error('MACD数据适配失败:', error);
      const result: IndicatorAdaptResult<MACDChartData> = {
        success: false,
        data: null,
        format: this.detectDataFormat(rawData),
        message: `MACD数据适配失败: ${error instanceof Error ? error.message : '未知错误'}`
      };
      return result;
    }
  }

  /**
   * 适配RSI数据
   */
  adaptRSIData(rawData: any): IndicatorAdaptResult<RSIChartData> {
    const cacheKey = `rsi_${JSON.stringify(rawData)}`;
    const cached = this.getFromCache(cacheKey);
    if (cached) {
      return cached;
    }

    try {
      const format = this.detectDataFormat(rawData);
      
      if (!rawData || format === 'unknown') {
        const result: IndicatorAdaptResult<RSIChartData> = {
          success: false,
          data: null,
          format,
          message: 'RSI数据格式不支持'
        };
        this.setCache(cacheKey, result);
        return result;
      }

      let rsiData: RSIChartData;

      if (format === 'array') {
        // 数组格式：期望 [{rsi: number}, ...]
        rsiData = {
          values: rawData.map((item: any) => item.rsi || item.value || 0),
          period: rawData[0]?.period || 14
        };
      } else {
        // 对象格式：期望 {values: number[], period: number}
        rsiData = {
          values: rawData.values || rawData.rsi || [],
          period: rawData.period || 14
        };
      }

      // 验证数据完整性
      if (rsiData.values.length === 0) {
        throw new Error('RSI数据不完整');
      }

      const result: IndicatorAdaptResult<RSIChartData> = {
        success: true,
        data: rsiData,
        format,
        message: 'RSI数据适配成功'
      };

      this.setCache(cacheKey, result);
      return result;

    } catch (error) {
      console.error('RSI数据适配失败:', error);
      const result: IndicatorAdaptResult<RSIChartData> = {
        success: false,
        data: null,
        format: this.detectDataFormat(rawData),
        message: `RSI数据适配失败: ${error instanceof Error ? error.message : '未知错误'}`
      };
      return result;
    }
  }

  /**
   * 适配KDJ数据
   */
  adaptKDJData(rawData: any): IndicatorAdaptResult<KDJChartData> {
    const cacheKey = `kdj_${JSON.stringify(rawData)}`;
    const cached = this.getFromCache(cacheKey);
    if (cached) {
      return cached;
    }

    try {
      const format = this.detectDataFormat(rawData);
      
      if (!rawData || format === 'unknown') {
        const result: IndicatorAdaptResult<KDJChartData> = {
          success: false,
          data: null,
          format,
          message: 'KDJ数据格式不支持'
        };
        this.setCache(cacheKey, result);
        return result;
      }

      let kdjData: KDJChartData;

      if (format === 'array') {
        // 数组格式：期望 [{k: number, d: number, j: number}, ...]
        kdjData = {
          k: rawData.map((item: any) => item.k || 0),
          d: rawData.map((item: any) => item.d || 0),
          j: rawData.map((item: any) => item.j || 0)
        };
      } else {
        // 对象格式：期望 {k: number[], d: number[], j: number[]}
        kdjData = {
          k: rawData.k || [],
          d: rawData.d || [],
          j: rawData.j || []
        };
      }

      // 验证数据完整性
      if (kdjData.k.length === 0 || kdjData.d.length === 0) {
        throw new Error('KDJ数据不完整');
      }

      const result: IndicatorAdaptResult<KDJChartData> = {
        success: true,
        data: kdjData,
        format,
        message: 'KDJ数据适配成功'
      };

      this.setCache(cacheKey, result);
      return result;

    } catch (error) {
      console.error('KDJ数据适配失败:', error);
      const result: IndicatorAdaptResult<KDJChartData> = {
        success: false,
        data: null,
        format: this.detectDataFormat(rawData),
        message: `KDJ数据适配失败: ${error instanceof Error ? error.message : '未知错误'}`
      };
      return result;
    }
  }

  /**
   * 适配BOLL数据
   */
  adaptBOLLData(rawData: any): IndicatorAdaptResult<BOLLChartData> {
    const cacheKey = `boll_${JSON.stringify(rawData)}`;
    const cached = this.getFromCache(cacheKey);
    if (cached) {
      return cached;
    }

    try {
      const format = this.detectDataFormat(rawData);
      
      if (!rawData || format === 'unknown') {
        const result: IndicatorAdaptResult<BOLLChartData> = {
          success: false,
          data: null,
          format,
          message: 'BOLL数据格式不支持'
        };
        this.setCache(cacheKey, result);
        return result;
      }

      let bollData: BOLLChartData;

      if (format === 'array') {
        // 数组格式：期望 [{upper: number, middle: number, lower: number}, ...]
        bollData = {
          upper: rawData.map((item: any) => item.upper || 0),
          middle: rawData.map((item: any) => item.middle || 0),
          lower: rawData.map((item: any) => item.lower || 0)
        };
      } else {
        // 对象格式：期望 {upper: number[], middle: number[], lower: number[]}
        bollData = {
          upper: rawData.upper || [],
          middle: rawData.middle || [],
          lower: rawData.lower || []
        };
      }

      // 验证数据完整性
      if (bollData.upper.length === 0 || bollData.middle.length === 0) {
        throw new Error('BOLL数据不完整');
      }

      const result: IndicatorAdaptResult<BOLLChartData> = {
        success: true,
        data: bollData,
        format,
        message: 'BOLL数据适配成功'
      };

      this.setCache(cacheKey, result);
      return result;

    } catch (error) {
      console.error('BOLL数据适配失败:', error);
      const result: IndicatorAdaptResult<BOLLChartData> = {
        success: false,
        data: null,
        format: this.detectDataFormat(rawData),
        message: `BOLL数据适配失败: ${error instanceof Error ? error.message : '未知错误'}`
      };
      return result;
    }
  }

  /**
   * 适配移动平均线数据
   */
  adaptMovingAverageData(rawData: any): IndicatorAdaptResult<MovingAverageChartData[]> {
    const cacheKey = `ma_${JSON.stringify(rawData)}`;
    const cached = this.getFromCache(cacheKey);
    if (cached) {
      return cached;
    }

    try {
      if (!rawData || !Array.isArray(rawData)) {
        const result: IndicatorAdaptResult<MovingAverageChartData[]> = {
          success: false,
          data: null,
          format: 'unknown',
          message: '移动平均线数据格式不支持'
        };
        this.setCache(cacheKey, result);
        return result;
      }

      // 处理移动平均线数据
      const maData: MovingAverageChartData[] = [];
      
      // 检查是否有MA5, MA10, MA20, MA30等数据
      const maPeriods = [5, 10, 20, 30];
      const colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4'];
      
      maPeriods.forEach((period, index) => {
        const periodKey = `ma${period}`;
        const values: number[] = [];
        
        // 从原始数据中提取对应周期的移动平均线数据
        rawData.forEach((item: any) => {
          if (item[periodKey] !== undefined && item[periodKey] !== null) {
            values.push(item[periodKey]);
          }
        });
        
        // 只有当有数据时才添加
        if (values.length > 0) {
          maData.push({
            period: period,
            values: values,
            color: colors[index % colors.length],
            enabled: true
          });
        }
      });

      const result: IndicatorAdaptResult<MovingAverageChartData[]> = {
        success: true,
        data: maData,
        format: 'array',
        message: '移动平均线数据适配成功'
      };

      this.setCache(cacheKey, result);
      return result;

    } catch (error) {
      console.error('移动平均线数据适配失败:', error);
      const result: IndicatorAdaptResult<MovingAverageChartData[]> = {
        success: false,
        data: null,
        format: 'unknown',
        message: `移动平均线数据适配失败: ${error instanceof Error ? error.message : '未知错误'}`
      };
      return result;
    }
  }

  /**
   * 缓存管理
   */
  private getFromCache(key: string): any {
    const cached = this.cache.get(key);
    if (cached && Date.now() - cached.timestamp < this.CACHE_TTL) {
      return cached.data;
    }
    this.cache.delete(key);
    return null;
  }

  private setCache(key: string, data: any): void {
    // 限制缓存大小
    if (this.cache.size >= 100) {
      const firstKey = this.cache.keys().next().value;
      this.cache.delete(firstKey);
    }
    
    this.cache.set(key, {
      data,
      timestamp: Date.now()
    });
  }

  /**
   * 清理缓存
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * 获取缓存统计信息
   */
  getCacheStats(): { size: number; keys: string[] } {
    return {
      size: this.cache.size,
      keys: Array.from(this.cache.keys())
    };
  }
}

// 导出单例实例
export const technicalIndicatorAdapter = new TechnicalIndicatorAdapter();
export default technicalIndicatorAdapter;
