/**
 * 操作建议生成引擎
 * ==================
 * 
 * 基于预测涨跌幅和置信度生成投资操作建议
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-09
 */

/**
 * 操作建议类型
 */
export type RecommendationType = 
  | '强烈买入' 
  | '买入' 
  | '持有' 
  | '卖出' 
  | '强烈卖出'
  | '谨慎强烈买入'
  | '谨慎买入'
  | '谨慎卖出'
  | '谨慎强烈卖出';

/**
 * 操作建议配置
 */
interface RecommendationThresholds {
  strongBuy: number;      // 强烈买入阈值
  buy: number;           // 买入阈值
  hold: number;          // 持有阈值（±范围）
  sell: number;          // 卖出阈值
  strongSell: number;    // 强烈卖出阈值
  cautionThreshold: number; // 谨慎建议的置信度阈值
}

/**
 * 默认建议阈值
 */
const DEFAULT_THRESHOLDS: RecommendationThresholds = {
  strongBuy: 5,          // 涨幅 > 5%
  buy: 2,                // 涨幅 2-5%
  hold: 2,               // 涨跌幅 -2% ~ 2%
  sell: -2,              // 跌幅 -5% ~ -2%
  strongSell: -5,        // 跌幅 < -5%
  cautionThreshold: 60   // 置信度 < 60% 添加"谨慎"前缀
};

/**
 * 生成投资操作建议
 * 
 * @param changePercent - 预测涨跌幅百分比（如 5.2 表示 5.2%）
 * @param confidence - 置信度（0-1之间，如 0.75 表示 75%）
 * @param thresholds - 自定义阈值配置
 * @returns 操作建议文本
 */
export function generateRecommendation(
  changePercent: number,
  confidence: number,
  thresholds: RecommendationThresholds = DEFAULT_THRESHOLDS
): RecommendationType {
  // 将置信度转换为百分比
  const confidencePercent = confidence * 100;
  
  // 判断是否需要谨慎前缀
  const needsCaution = confidencePercent < thresholds.cautionThreshold;
  
  // 根据涨跌幅确定基础建议
  let baseRecommendation: string;
  
  if (changePercent > thresholds.strongBuy) {
    baseRecommendation = '强烈买入';
  } else if (changePercent > thresholds.buy) {
    baseRecommendation = '买入';
  } else if (changePercent >= -thresholds.hold) {
    baseRecommendation = '持有';
  } else if (changePercent >= thresholds.strongSell) {
    baseRecommendation = '卖出';
  } else {
    baseRecommendation = '强烈卖出';
  }
  
  // 如果需要谨慎且不是持有，添加谨慎前缀
  if (needsCaution && baseRecommendation !== '持有') {
    return `谨慎${baseRecommendation}` as RecommendationType;
  }
  
  return baseRecommendation as RecommendationType;
}

/**
 * 获取操作建议对应的颜色
 * 
 * @param recommendation - 操作建议
 * @returns 十六进制颜色代码
 */
export function getRecommendationColor(recommendation: string): string {
  if (recommendation.includes('强烈买入')) {
    return '#4caf50'; // 深绿色
  }
  if (recommendation.includes('买入')) {
    return '#8bc34a'; // 浅绿色
  }
  if (recommendation.includes('持有')) {
    return '#9e9e9e'; // 灰色
  }
  if (recommendation.includes('卖出') && !recommendation.includes('强烈')) {
    return '#ff9800'; // 橙色
  }
  if (recommendation.includes('强烈卖出')) {
    return '#f44336'; // 红色
  }
  return '#000000'; // 默认黑色
}

/**
 * 获取操作建议的优先级（用于排序）
 * 
 * @param recommendation - 操作建议
 * @returns 优先级数字（越大越优先）
 */
export function getRecommendationPriority(recommendation: string): number {
  if (recommendation.includes('强烈买入')) return 5;
  if (recommendation.includes('买入')) return 4;
  if (recommendation.includes('持有')) return 3;
  if (recommendation.includes('卖出') && !recommendation.includes('强烈')) return 2;
  if (recommendation.includes('强烈卖出')) return 1;
  return 0;
}

/**
 * 获取操作建议的详细说明
 * 
 * @param recommendation - 操作建议
 * @param changePercent - 涨跌幅
 * @param confidence - 置信度
 * @returns 详细说明文本
 */
export function getRecommendationDescription(
  recommendation: string,
  changePercent: number,
  confidence: number
): string {
  const confidencePercent = (confidence * 100).toFixed(1);
  const changeText = changePercent > 0 ? `上涨${changePercent.toFixed(2)}%` : `下跌${Math.abs(changePercent).toFixed(2)}%`;
  
  const descriptions: Record<string, string> = {
    '强烈买入': `预测${changeText}，置信度${confidencePercent}%，建议积极买入`,
    '买入': `预测${changeText}，置信度${confidencePercent}%，建议适量买入`,
    '持有': `预测波动较小（${changePercent.toFixed(2)}%），置信度${confidencePercent}%，建议继续持有`,
    '卖出': `预测${changeText}，置信度${confidencePercent}%，建议减仓`,
    '强烈卖出': `预测${changeText}，置信度${confidencePercent}%，建议尽快卖出`,
  };
  
  // 处理谨慎前缀
  for (const [key, value] of Object.entries(descriptions)) {
    if (recommendation.includes(key)) {
      if (recommendation.includes('谨慎')) {
        return `${value}（注意：置信度较低，请谨慎操作）`;
      }
      return value;
    }
  }
  
  return `${changeText}，置信度${confidencePercent}%`;
}

/**
 * 批量生成操作建议
 * 
 * @param predictions - 预测结果数组
 * @returns 带操作建议的结果数组
 */
export function batchGenerateRecommendations<T extends { change_percent_3day: number; confidence_3day: number }>(
  predictions: T[]
): (T & { recommendation: RecommendationType; recommendation_color: string })[] {
  return predictions.map(pred => ({
    ...pred,
    recommendation: generateRecommendation(pred.change_percent_3day, pred.confidence_3day),
    recommendation_color: getRecommendationColor(
      generateRecommendation(pred.change_percent_3day, pred.confidence_3day)
    )
  }));
}

