"""
确定性信号计算器
================

核心功能：
1. 将技术指标转化为标准化的信号强度分数（0-100）
2. 实现确定性计算逻辑，消除AI主观判断的随机性
3. 提供精确的信号强度量化评估
4. 支持多维度信号融合和综合评分

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

import logging
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class SignalScore:
    """信号评分结果"""
    indicator: str
    score: float  # 0-100分
    confidence: float  # 0-1置信度
    direction: str  # 'buy', 'sell', 'hold'
    strength: str  # 'weak', 'medium', 'strong', 'very_strong'
    details: Dict[str, Any]

class DeterministicSignalCalculator:
    """确定性信号计算器"""
    
    def __init__(self):
        # 信号强度阈值配置
        self.score_thresholds = {
            'very_strong': 80,
            'strong': 60,
            'medium': 40,
            'weak': 20
        }
        
        # 各指标的权重配置（将在权重优化层中动态调整）
        self.default_weights = {
            'MACD': 0.30,
            'RSI': 0.25,
            'KDJ': 0.25,
            'BOLL': 0.20
        }
        
        logger.info("确定性信号计算器初始化完成")
    
    def calculate_macd_signal_score(self, macd_data: Dict[str, Any]) -> SignalScore:
        """
        计算MACD信号强度分数
        
        Args:
            macd_data: MACD指标数据，包含dif, dea, hist等
            
        Returns:
            SignalScore: MACD信号评分结果
        """
        try:
            if not macd_data or 'values' not in macd_data:
                return SignalScore('MACD', 50.0, 0.0, 'hold', 'weak', {'error': 'MACD数据不可用'})
            
            values = macd_data['values']
            if len(values) < 3:
                return SignalScore('MACD', 50.0, 0.0, 'hold', 'weak', {'error': 'MACD数据不足'})
            
            dif_line = values[0]  # DIF线
            dea_line = values[1]  # DEA线
            hist_line = values[2]  # 柱状线
            
            if not dif_line or not dea_line or not hist_line:
                return SignalScore('MACD', 50.0, 0.0, 'hold', 'weak', {'error': 'MACD数据格式错误'})
            
            current_dif = dif_line[-1]
            current_dea = dea_line[-1]
            current_hist = hist_line[-1]
            
            # 计算MACD信号强度
            score = 50.0  # 中性分数
            direction = 'hold'
            confidence = 0.0
            details = {}
            
            # 1. 金叉死叉判断
            if len(dif_line) >= 2 and len(dea_line) >= 2:
                prev_dif = dif_line[-2]
                prev_dea = dea_line[-2]
                
                # 金叉：DIF上穿DEA
                if prev_dif <= prev_dea and current_dif > current_dea:
                    direction = 'buy'
                    score += 30.0
                    confidence += 0.3
                    details['golden_cross'] = True
                # 死叉：DIF下穿DEA
                elif prev_dif >= prev_dea and current_dif < current_dea:
                    direction = 'sell'
                    score -= 30.0
                    confidence += 0.3
                    details['death_cross'] = True
            
            # 2. 零轴位置判断
            if current_dif > 0 and current_dea > 0:
                # 双线在零轴上方，强势
                score += 15.0
                confidence += 0.2
                details['above_zero'] = True
            elif current_dif < 0 and current_dea < 0:
                # 双线在零轴下方，弱势
                score -= 15.0
                confidence += 0.2
                details['below_zero'] = True
            
            # 3. 柱状线趋势判断
            if len(hist_line) >= 3:
                hist_trend = np.mean(hist_line[-3:]) - np.mean(hist_line[-6:-3]) if len(hist_line) >= 6 else 0
                
                if hist_trend > 0 and current_hist > 0:
                    # 红柱放大
                    score += 20.0
                    confidence += 0.2
                    details['histogram_expanding'] = True
                elif hist_trend < 0 and current_hist < 0:
                    # 绿柱放大
                    score -= 20.0
                    confidence += 0.2
                    details['histogram_contracting'] = True
            
            # 4. 背离检测
            divergence_score = self._detect_macd_divergence(dif_line, details)
            score += divergence_score
            confidence += abs(divergence_score) / 100.0
            
            # 确保分数在0-100范围内
            score = max(0.0, min(100.0, score))
            confidence = max(0.0, min(1.0, confidence))
            
            # 确定信号强度
            strength = self._determine_signal_strength(score)
            
            details.update({
                'current_dif': current_dif,
                'current_dea': current_dea,
                'current_hist': current_hist,
                'calculated_at': datetime.now().isoformat()
            })
            
            return SignalScore('MACD', score, confidence, direction, strength, details)
            
        except Exception as e:
            logger.error(f"计算MACD信号分数失败: {e}")
            return SignalScore('MACD', 50.0, 0.0, 'hold', 'weak', {'error': str(e)})
    
    def calculate_rsi_signal_score(self, rsi_data: Dict[str, Any]) -> SignalScore:
        """
        计算RSI信号强度分数
        
        Args:
            rsi_data: RSI指标数据
            
        Returns:
            SignalScore: RSI信号评分结果
        """
        try:
            if not rsi_data or 'values' not in rsi_data:
                return SignalScore('RSI', 50.0, 0.0, 'hold', 'weak', {'error': 'RSI数据不可用'})
            
            values = rsi_data['values']
            if not values or len(values) == 0:
                return SignalScore('RSI', 50.0, 0.0, 'hold', 'weak', {'error': 'RSI数据为空'})
            
            rsi_values = values[0] if isinstance(values[0], list) else values
            
            if not rsi_values or len(rsi_values) == 0:
                return SignalScore('RSI', 50.0, 0.0, 'hold', 'weak', {'error': 'RSI值列表为空'})
            
            current_rsi = rsi_values[-1]
            
            score = 50.0  # 中性分数
            direction = 'hold'
            confidence = 0.0
            details = {}
            
            # 1. 超买超卖判断
            if current_rsi >= 80:
                # 极度超买
                direction = 'sell'
                score = 20.0
                confidence = 0.9
                details['extremely_overbought'] = True
            elif current_rsi >= 70:
                # 超买
                direction = 'sell'
                score = 30.0
                confidence = 0.7
                details['overbought'] = True
            elif current_rsi <= 20:
                # 极度超卖
                direction = 'buy'
                score = 80.0
                confidence = 0.9
                details['extremely_oversold'] = True
            elif current_rsi <= 30:
                # 超卖
                direction = 'buy'
                score = 70.0
                confidence = 0.7
                details['oversold'] = True
            
            # 2. 趋势判断
            if len(rsi_values) >= 3:
                rsi_trend = current_rsi - rsi_values[-2]
                prev_trend = rsi_values[-2] - rsi_values[-3] if len(rsi_values) >= 3 else 0
                
                if rsi_trend > 0 and prev_trend > 0:
                    # 连续上升趋势
                    score += 15.0
                    confidence += 0.1
                    details['rising_trend'] = True
                elif rsi_trend < 0 and prev_trend < 0:
                    # 连续下降趋势
                    score -= 15.0
                    confidence += 0.1
                    details['falling_trend'] = True
            
            # 3. 背离检测
            divergence_score = self._detect_rsi_divergence(rsi_values, details)
            score += divergence_score
            confidence += abs(divergence_score) / 100.0
            
            # 确保分数在0-100范围内
            score = max(0.0, min(100.0, score))
            confidence = max(0.0, min(1.0, confidence))
            
            # 确定信号强度
            strength = self._determine_signal_strength(score)
            
            details.update({
                'current_rsi': current_rsi,
                'calculated_at': datetime.now().isoformat()
            })
            
            return SignalScore('RSI', score, confidence, direction, strength, details)
            
        except Exception as e:
            logger.error(f"计算RSI信号分数失败: {e}")
            return SignalScore('RSI', 50.0, 0.0, 'hold', 'weak', {'error': str(e)})
    
    def calculate_kdj_signal_score(self, kdj_data: Dict[str, Any]) -> SignalScore:
        """
        计算KDJ信号强度分数
        
        Args:
            kdj_data: KDJ指标数据
            
        Returns:
            SignalScore: KDJ信号评分结果
        """
        try:
            if not kdj_data or 'values' not in kdj_data:
                return SignalScore('KDJ', 50.0, 0.0, 'hold', 'weak', {'error': 'KDJ数据不可用'})
            
            values = kdj_data['values']
            if len(values) < 3:
                return SignalScore('KDJ', 50.0, 0.0, 'hold', 'weak', {'error': 'KDJ数据不足'})
            
            k_values = values[0]  # K值
            d_values = values[1]  # D值
            j_values = values[2]  # J值
            
            if not k_values or not d_values or not j_values:
                return SignalScore('KDJ', 50.0, 0.0, 'hold', 'weak', {'error': 'KDJ数据格式错误'})
            
            current_k = k_values[-1]
            current_d = d_values[-1]
            current_j = j_values[-1]
            
            score = 50.0  # 中性分数
            direction = 'hold'
            confidence = 0.0
            details = {}
            
            # 1. 超买超卖判断
            if current_k >= 80 and current_d >= 80:
                # 超买
                direction = 'sell'
                score = 25.0
                confidence = 0.8
                details['overbought'] = True
            elif current_k <= 20 and current_d <= 20:
                # 超卖
                direction = 'buy'
                score = 75.0
                confidence = 0.8
                details['oversold'] = True
            
            # 2. 金叉死叉判断
            if len(k_values) >= 2 and len(d_values) >= 2:
                prev_k = k_values[-2]
                prev_d = d_values[-2]
                
                # 金叉：K上穿D
                if prev_k <= prev_d and current_k > current_d:
                    direction = 'buy'
                    score += 25.0
                    confidence += 0.4
                    details['golden_cross'] = True
                # 死叉：K下穿D
                elif prev_k >= prev_d and current_k < current_d:
                    direction = 'sell'
                    score -= 25.0
                    confidence += 0.4
                    details['death_cross'] = True
            
            # 3. J值极端值判断
            if current_j >= 100:
                # J值极度超买
                score -= 20.0
                confidence += 0.3
                details['j_extreme_overbought'] = True
            elif current_j <= 0:
                # J值极度超卖
                score += 20.0
                confidence += 0.3
                details['j_extreme_oversold'] = True
            
            # 4. 趋势一致性判断
            if len(k_values) >= 3 and len(d_values) >= 3:
                k_trend = current_k - k_values[-2]
                d_trend = current_d - d_values[-2]
                
                if k_trend > 0 and d_trend > 0:
                    # 双线同时上升
                    score += 15.0
                    confidence += 0.2
                    details['both_rising'] = True
                elif k_trend < 0 and d_trend < 0:
                    # 双线同时下降
                    score -= 15.0
                    confidence += 0.2
                    details['both_falling'] = True
            
            # 确保分数在0-100范围内
            score = max(0.0, min(100.0, score))
            confidence = max(0.0, min(1.0, confidence))
            
            # 确定信号强度
            strength = self._determine_signal_strength(score)
            
            details.update({
                'current_k': current_k,
                'current_d': current_d,
                'current_j': current_j,
                'calculated_at': datetime.now().isoformat()
            })
            
            return SignalScore('KDJ', score, confidence, direction, strength, details)
            
        except Exception as e:
            logger.error(f"计算KDJ信号分数失败: {e}")
            return SignalScore('KDJ', 50.0, 0.0, 'hold', 'weak', {'error': str(e)})
    
    def calculate_boll_signal_score(self, boll_data: Dict[str, Any], current_price: float) -> SignalScore:
        """
        计算布林带信号强度分数
        
        Args:
            boll_data: 布林带指标数据
            current_price: 当前股价
            
        Returns:
            SignalScore: 布林带信号评分结果
        """
        try:
            if not boll_data or 'values' not in boll_data:
                return SignalScore('BOLL', 50.0, 0.0, 'hold', 'weak', {'error': '布林带数据不可用'})
            
            values = boll_data['values']
            if len(values) < 3:
                return SignalScore('BOLL', 50.0, 0.0, 'hold', 'weak', {'error': '布林带数据不足'})
            
            upper_band = values[0]  # 上轨
            middle_band = values[1]  # 中轨
            lower_band = values[2]  # 下轨
            
            if not upper_band or not middle_band or not lower_band:
                return SignalScore('BOLL', 50.0, 0.0, 'hold', 'weak', {'error': '布林带数据格式错误'})
            
            current_upper = upper_band[-1]
            current_middle = middle_band[-1]
            current_lower = lower_band[-1]
            
            score = 50.0  # 中性分数
            direction = 'hold'
            confidence = 0.0
            details = {}
            
            # 1. 价格位置判断
            if current_price > current_upper:
                # 价格突破上轨
                direction = 'sell'
                score = 20.0
                confidence = 0.8
                details['price_above_upper'] = True
            elif current_price < current_lower:
                # 价格跌破下轨
                direction = 'buy'
                score = 80.0
                confidence = 0.8
                details['price_below_lower'] = True
            elif current_price > current_middle:
                # 价格在中轨上方
                score += 10.0
                confidence += 0.1
                details['price_above_middle'] = True
            else:
                # 价格在中轨下方
                score -= 10.0
                confidence += 0.1
                details['price_below_middle'] = True
            
            # 2. 布林带宽度判断
            band_width = current_upper - current_lower
            if len(upper_band) >= 10 and len(lower_band) >= 10:
                avg_width = np.mean([upper_band[i] - lower_band[i] for i in range(-10, 0)])
                
                if band_width > avg_width * 1.5:
                    # 布林带扩张，波动性增加
                    score -= 15.0
                    confidence += 0.2
                    details['band_expanding'] = True
                elif band_width < avg_width * 0.5:
                    # 布林带收缩，可能面临突破
                    score += 10.0
                    confidence += 0.1
                    details['band_contracting'] = True
            
            # 3. 价格趋势与布林带关系
            if len(middle_band) >= 3:
                middle_trend = current_middle - middle_band[-2]
                
                if middle_trend > 0 and current_price > current_middle:
                    # 中轨上升且价格在中轨上方
                    score += 15.0
                    confidence += 0.2
                    details['middle_rising_price_above'] = True
                elif middle_trend < 0 and current_price < current_middle:
                    # 中轨下降且价格在中轨下方
                    score -= 15.0
                    confidence += 0.2
                    details['middle_falling_price_below'] = True
            
            # 确保分数在0-100范围内
            score = max(0.0, min(100.0, score))
            confidence = max(0.0, min(1.0, confidence))
            
            # 确定信号强度
            strength = self._determine_signal_strength(score)
            
            details.update({
                'current_price': current_price,
                'upper_band': current_upper,
                'middle_band': current_middle,
                'lower_band': current_lower,
                'band_width': band_width,
                'calculated_at': datetime.now().isoformat()
            })
            
            return SignalScore('BOLL', score, confidence, direction, strength, details)
            
        except Exception as e:
            logger.error(f"计算布林带信号分数失败: {e}")
            return SignalScore('BOLL', 50.0, 0.0, 'hold', 'weak', {'error': str(e)})
    
    def calculate_composite_signal_score(self, signal_scores: Dict[str, SignalScore], weights: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """
        计算综合信号分数
        
        Args:
            signal_scores: 各指标信号分数
            weights: 各指标权重，如果为None则使用默认权重
            
        Returns:
            Dict[str, Any]: 综合信号评分结果
        """
        try:
            if not signal_scores:
                return {
                    'composite_score': 50.0,
                    'confidence': 0.0,
                    'direction': 'hold',
                    'strength': 'weak',
                    'details': {'error': '没有可用的信号分数'}
                }
            
            # 使用提供的权重或默认权重
            used_weights = weights or self.default_weights
            
            # 计算加权平均分数
            weighted_score = 0.0
            total_weight = 0.0
            confidence_sum = 0.0
            direction_votes = {'buy': 0, 'sell': 0, 'hold': 0}
            strength_scores = []
            
            details = {}
            
            for indicator, signal_score in signal_scores.items():
                if indicator in used_weights:
                    weight = used_weights[indicator]
                    weighted_score += signal_score.score * weight
                    total_weight += weight
                    confidence_sum += signal_score.confidence * weight
                    direction_votes[signal_score.direction] += weight
                    strength_scores.append(signal_score.score)
                    
                    details[indicator] = {
                        'score': signal_score.score,
                        'confidence': signal_score.confidence,
                        'direction': signal_score.direction,
                        'strength': signal_score.strength,
                        'weight': weight
                    }
            
            if total_weight == 0:
                return {
                    'composite_score': 50.0,
                    'confidence': 0.0,
                    'direction': 'hold',
                    'strength': 'weak',
                    'details': {'error': '权重总和为0'}
                }
            
            # 计算最终分数
            final_score = weighted_score / total_weight
            final_confidence = confidence_sum / total_weight
            
            # 确定主要方向
            final_direction = max(direction_votes, key=direction_votes.get)
            
            # 计算信号一致性
            consistency = self._calculate_signal_consistency(signal_scores)
            final_confidence = (final_confidence + consistency) / 2
            
            # 确定最终强度
            final_strength = self._determine_signal_strength(final_score)
            
            # 如果信号不一致，降低置信度
            if consistency < 0.5:
                final_confidence *= 0.7
            
            details.update({
                'consistency': consistency,
                'direction_votes': direction_votes,
                'calculated_at': datetime.now().isoformat()
            })
            
            return {
                'composite_score': final_score,
                'confidence': final_confidence,
                'direction': final_direction,
                'strength': final_strength,
                'details': details
            }
            
        except Exception as e:
            logger.error(f"计算综合信号分数失败: {e}")
            return {
                'composite_score': 50.0,
                'confidence': 0.0,
                'direction': 'hold',
                'strength': 'weak',
                'details': {'error': str(e)}
            }
    
    def _detect_macd_divergence(self, dif_line: List[float], details: Dict[str, Any]) -> float:
        """检测MACD背离"""
        try:
            if len(dif_line) < 10:
                return 0.0
            
            # 简单的背离检测：比较最近的高点和低点
            recent_data = dif_line[-10:]
            max_idx = np.argmax(recent_data)
            min_idx = np.argmin(recent_data)
            
            # 如果最高点在最近，可能是顶背离
            if max_idx > len(recent_data) - 3:
                details['potential_top_divergence'] = True
                return -10.0
            
            # 如果最低点在最近，可能是底背离
            if min_idx > len(recent_data) - 3:
                details['potential_bottom_divergence'] = True
                return 10.0
            
            return 0.0
            
        except Exception as e:
            logger.warning(f"MACD背离检测失败: {e}")
            return 0.0
    
    def _detect_rsi_divergence(self, rsi_values: List[float], details: Dict[str, Any]) -> float:
        """检测RSI背离"""
        try:
            if len(rsi_values) < 10:
                return 0.0
            
            # 简单的背离检测
            recent_data = rsi_values[-10:]
            max_idx = np.argmax(recent_data)
            min_idx = np.argmin(recent_data)
            
            # 如果RSI在超买区域形成高点，可能是顶背离
            if max_idx > len(recent_data) - 3 and recent_data[max_idx] > 70:
                details['potential_rsi_top_divergence'] = True
                return -10.0
            
            # 如果RSI在超卖区域形成低点，可能是底背离
            if min_idx > len(recent_data) - 3 and recent_data[min_idx] < 30:
                details['potential_rsi_bottom_divergence'] = True
                return 10.0
            
            return 0.0
            
        except Exception as e:
            logger.warning(f"RSI背离检测失败: {e}")
            return 0.0
    
    def _determine_signal_strength(self, score: float) -> str:
        """根据分数确定信号强度"""
        if score >= self.score_thresholds['very_strong']:
            return 'very_strong'
        elif score >= self.score_thresholds['strong']:
            return 'strong'
        elif score >= self.score_thresholds['medium']:
            return 'medium'
        elif score >= self.score_thresholds['weak']:
            return 'weak'
        else:
            return 'very_weak'
    
    def _calculate_signal_consistency(self, signal_scores: Dict[str, SignalScore]) -> float:
        """计算信号一致性"""
        try:
            if not signal_scores:
                return 0.0
            
            directions = [score.direction for score in signal_scores.values()]
            scores = [score.score for score in signal_scores.values()]
            
            # 方向一致性
            direction_consistency = len(set(directions)) == 1
            
            # 分数一致性（标准差越小越一致）
            score_std = np.std(scores) if len(scores) > 1 else 0.0
            score_consistency = max(0.0, 1.0 - score_std / 50.0)
            
            # 综合一致性
            consistency = (direction_consistency * 0.6 + score_consistency * 0.4)
            
            return consistency
            
        except Exception as e:
            logger.warning(f"计算信号一致性失败: {e}")
            return 0.0


# 全局实例
deterministic_signal_calculator = DeterministicSignalCalculator()
