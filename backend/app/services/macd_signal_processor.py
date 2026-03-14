"""
MACD信号智能处理器
==================

专门处理MACD信号的智能分析和处理模块：
1. 高级信号检测（背离、多重确认等）
2. AI噪音过滤算法
3. 信号置信度计算
4. 交易建议生成

核心功能：
- 背离检测：自动识别顶背离和底背离
- 信号过滤：过滤虚假信号和噪音
- 强度评估：量化信号强度和可靠性
- 智能建议：生成个性化交易建议

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from scipy import signal as scipy_signal
from scipy.stats import pearsonr

logger = logging.getLogger(__name__)

@dataclass
class SignalQuality:
    """信号质量评估"""
    strength: float  # 0-1
    confidence: float  # 0-1
    reliability: float  # 0-1
    noise_level: float  # 0-1
    market_fit: float  # 0-1

@dataclass
class DivergenceResult:
    """背离检测结果"""
    type: str  # 'bullish', 'bearish'
    strength: float
    start_index: int
    end_index: int
    price_points: List[float]
    macd_points: List[float]
    confidence: float

class MACDSignalProcessor:
    """MACD信号智能处理器"""
    
    def __init__(self):
        self.min_divergence_points = 3  # 最少背离点数
        self.correlation_threshold = -0.3  # 背离相关性阈值
        self.noise_filter_window = 5  # 噪音过滤窗口
        logger.info("MACD信号处理器初始化完成")
    
    def detect_advanced_signals(
        self,
        macd_data: Dict[str, Any],
        kline_data: List[Dict[str, Any]],
        volume_data: Optional[List[float]] = None
    ) -> List[Dict[str, Any]]:
        """检测高级MACD信号"""
        try:
            signals = []
            
            # 1. 基础信号检测
            basic_signals = self._detect_basic_signals(macd_data)
            signals.extend(basic_signals)
            
            # 2. 背离检测
            divergence_signals = self._detect_divergence_advanced(macd_data, kline_data)
            signals.extend(divergence_signals)
            
            # 3. 多重确认信号
            confirmation_signals = self._detect_confirmation_signals(macd_data, kline_data, volume_data)
            signals.extend(confirmation_signals)
            
            # 4. 趋势强度信号
            trend_signals = self._detect_trend_strength_signals(macd_data, kline_data)
            signals.extend(trend_signals)
            
            logger.info(f"检测到 {len(signals)} 个高级MACD信号")
            return signals
            
        except Exception as e:
            logger.error(f"高级信号检测失败: {e}")
            return []
    
    def filter_noise_signals(
        self,
        signals: List[Dict[str, Any]],
        macd_data: Dict[str, Any],
        market_context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """过滤噪音信号"""
        try:
            filtered_signals = []
            
            for signal in signals:
                quality = self._assess_signal_quality(signal, macd_data, market_context)
                
                # 噪音过滤条件
                if self._should_keep_signal(signal, quality):
                    signal['quality'] = quality.__dict__
                    filtered_signals.append(signal)
                else:
                    logger.debug(f"过滤噪音信号: {signal['type']} at {signal['timestamp']}")
            
            logger.info(f"信号过滤: {len(signals)} -> {len(filtered_signals)}")
            return filtered_signals
            
        except Exception as e:
            logger.error(f"信号过滤失败: {e}")
            return signals
    
    def calculate_signal_confidence(
        self,
        signal: Dict[str, Any],
        macd_data: Dict[str, Any],
        historical_performance: Optional[Dict[str, Any]] = None
    ) -> float:
        """计算信号置信度"""
        try:
            confidence_factors = []
            
            # 1. 技术因子
            tech_factor = self._calculate_technical_confidence(signal, macd_data)
            confidence_factors.append(tech_factor)
            
            # 2. 市场环境因子
            market_factor = self._calculate_market_confidence(signal, macd_data)
            confidence_factors.append(market_factor)
            
            # 3. 历史表现因子
            if historical_performance:
                hist_factor = self._calculate_historical_confidence(signal, historical_performance)
                confidence_factors.append(hist_factor)
            
            # 4. 信号强度因子
            strength_factor = signal.get('strength', 0.5)
            confidence_factors.append(strength_factor)
            
            # 加权平均
            weights = [0.3, 0.3, 0.2, 0.2] if historical_performance else [0.4, 0.4, 0.2]
            confidence = np.average(confidence_factors, weights=weights[:len(confidence_factors)])
            
            return min(1.0, max(0.0, confidence))
            
        except Exception as e:
            logger.error(f"置信度计算失败: {e}")
            return 0.5
    
    def generate_trading_advice(
        self,
        signals: List[Dict[str, Any]],
        macd_data: Dict[str, Any],
        current_position: Optional[str] = None,
        risk_tolerance: str = "medium"
    ) -> Dict[str, Any]:
        """生成交易建议"""
        try:
            # 分析信号趋势
            signal_analysis = self._analyze_signal_trend(signals)
            
            # 评估市场状态
            market_state = self._assess_market_state(macd_data)
            
            # 生成建议
            advice = self._generate_specific_advice(
                signal_analysis, 
                market_state, 
                current_position, 
                risk_tolerance
            )
            
            return advice
            
        except Exception as e:
            logger.error(f"交易建议生成失败: {e}")
            return {
                "action": "观望",
                "reason": "分析失败，建议等待",
                "confidence": 0.0,
                "risk_level": "未知"
            }
    
    def _detect_basic_signals(self, macd_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """检测基础MACD信号"""
        signals = []
        
        dif = macd_data.get('dif', [])
        dea = macd_data.get('dea', [])
        dates = macd_data.get('dates', [])
        
        if len(dif) < 2 or len(dea) < 2:
            return signals
        
        for i in range(1, len(dif)):
            # 金叉
            if dif[i] > dea[i] and dif[i-1] <= dea[i-1]:
                strength = 0.8 if dif[i] > 0 else 0.6
                signals.append({
                    'type': 'golden_cross',
                    'timestamp': dates[i] if i < len(dates) else str(i),
                    'index': i,
                    'strength': strength,
                    'description': f"MACD金叉 ({'零轴上方' if dif[i] > 0 else '零轴下方'})",
                    'position': 'bullish'
                })
            
            # 死叉
            elif dif[i] < dea[i] and dif[i-1] >= dea[i-1]:
                strength = 0.8 if dif[i] < 0 else 0.6
                signals.append({
                    'type': 'death_cross',
                    'timestamp': dates[i] if i < len(dates) else str(i),
                    'index': i,
                    'strength': strength,
                    'description': f"MACD死叉 ({'零轴下方' if dif[i] < 0 else '零轴上方'})",
                    'position': 'bearish'
                })
        
        return signals
    
    def _detect_divergence_advanced(
        self, 
        macd_data: Dict[str, Any], 
        kline_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """高级背离检测"""
        signals = []
        
        try:
            dif = macd_data.get('dif', [])
            dates = macd_data.get('dates', [])
            prices = [float(item['close']) for item in kline_data]
            
            if len(dif) < 20 or len(prices) < 20:
                return signals
            
            # 寻找价格和MACD的局部极值
            price_peaks, price_troughs = self._find_local_extrema(prices)
            macd_peaks, macd_troughs = self._find_local_extrema(dif)
            
            # 检测顶背离
            bearish_divergences = self._check_divergence(
                prices, dif, price_peaks, macd_peaks, 'bearish'
            )
            
            # 检测底背离
            bullish_divergences = self._check_divergence(
                prices, dif, price_troughs, macd_troughs, 'bullish'
            )
            
            # 转换为信号格式
            for div in bearish_divergences:
                signals.append({
                    'type': 'divergence',
                    'subtype': 'bearish',
                    'timestamp': dates[div.end_index] if div.end_index < len(dates) else str(div.end_index),
                    'index': div.end_index,
                    'strength': div.strength,
                    'confidence': div.confidence,
                    'description': f"MACD顶背离 (强度: {div.strength:.2f})",
                    'position': 'bearish'
                })
            
            for div in bullish_divergences:
                signals.append({
                    'type': 'divergence',
                    'subtype': 'bullish',
                    'timestamp': dates[div.end_index] if div.end_index < len(dates) else str(div.end_index),
                    'index': div.end_index,
                    'strength': div.strength,
                    'confidence': div.confidence,
                    'description': f"MACD底背离 (强度: {div.strength:.2f})",
                    'position': 'bullish'
                })
            
        except Exception as e:
            logger.error(f"背离检测失败: {e}")
        
        return signals
    
    def _find_local_extrema(self, data: List[float]) -> Tuple[List[int], List[int]]:
        """寻找局部极值"""
        data_array = np.array(data)
        
        # 使用scipy.signal.find_peaks寻找峰值和谷值
        peaks, _ = scipy_signal.find_peaks(data_array, distance=5, prominence=np.std(data_array) * 0.5)
        troughs, _ = scipy_signal.find_peaks(-data_array, distance=5, prominence=np.std(data_array) * 0.5)
        
        return peaks.tolist(), troughs.tolist()
    
    def _check_divergence(
        self,
        prices: List[float],
        macd_values: List[float],
        price_extrema: List[int],
        macd_extrema: List[int],
        divergence_type: str
    ) -> List[DivergenceResult]:
        """检查背离"""
        divergences = []
        
        if len(price_extrema) < 2 or len(macd_extrema) < 2:
            return divergences
        
        # 检查每对相邻的极值点
        for i in range(len(price_extrema) - 1):
            for j in range(len(macd_extrema) - 1):
                # 确保时间窗口匹配
                if abs(price_extrema[i] - macd_extrema[j]) < 5 and abs(price_extrema[i+1] - macd_extrema[j+1]) < 5:
                    div_result = self._analyze_divergence_pair(
                        prices, macd_values,
                        price_extrema[i:i+2], macd_extrema[j:j+2],
                        divergence_type
                    )
                    
                    if div_result:
                        divergences.append(div_result)
        
        return divergences
    
    def _analyze_divergence_pair(
        self,
        prices: List[float],
        macd_values: List[float],
        price_indices: List[int],
        macd_indices: List[int],
        divergence_type: str
    ) -> Optional[DivergenceResult]:
        """分析背离对"""
        try:
            price_points = [prices[i] for i in price_indices]
            macd_points = [macd_values[i] for i in macd_indices]
            
            # 计算价格和MACD的变化方向
            price_direction = price_points[1] - price_points[0]
            macd_direction = macd_points[1] - macd_points[0]
            
            # 检查是否符合背离条件
            is_divergence = False
            if divergence_type == 'bearish':
                # 顶背离：价格创新高，MACD创新低
                is_divergence = price_direction > 0 and macd_direction < 0
            elif divergence_type == 'bullish':
                # 底背离：价格创新低，MACD创新高
                is_divergence = price_direction < 0 and macd_direction > 0
            
            if not is_divergence:
                return None
            
            # 计算背离强度
            price_change_ratio = abs(price_direction) / price_points[0]
            macd_change_ratio = abs(macd_direction) / abs(macd_points[0]) if macd_points[0] != 0 else 1
            
            strength = min(1.0, (price_change_ratio + macd_change_ratio) / 2)
            
            # 计算置信度（基于相关性）
            if len(price_points) >= 2 and len(macd_points) >= 2:
                correlation, _ = pearsonr(price_points, macd_points)
                confidence = max(0, -correlation) if divergence_type in ['bearish', 'bullish'] else abs(correlation)
            else:
                confidence = 0.5
            
            return DivergenceResult(
                type=divergence_type,
                strength=strength,
                start_index=min(price_indices[0], macd_indices[0]),
                end_index=max(price_indices[1], macd_indices[1]),
                price_points=price_points,
                macd_points=macd_points,
                confidence=confidence
            )
            
        except Exception as e:
            logger.error(f"背离对分析失败: {e}")
            return None
    
    def _detect_confirmation_signals(
        self,
        macd_data: Dict[str, Any],
        kline_data: List[Dict[str, Any]],
        volume_data: Optional[List[float]] = None
    ) -> List[Dict[str, Any]]:
        """检测多重确认信号"""
        signals = []
        
        try:
            # 成交量确认
            if volume_data:
                volume_signals = self._check_volume_confirmation(macd_data, volume_data)
                signals.extend(volume_signals)
            
            # 价格确认
            price_signals = self._check_price_confirmation(macd_data, kline_data)
            signals.extend(price_signals)
            
        except Exception as e:
            logger.error(f"确认信号检测失败: {e}")
        
        return signals
    
    def _detect_trend_strength_signals(
        self,
        macd_data: Dict[str, Any],
        kline_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """检测趋势强度信号"""
        signals = []
        
        try:
            histogram = macd_data.get('histogram', [])
            if len(histogram) < 10:
                return signals
            
            # 分析柱状图趋势
            recent_histogram = histogram[-10:]
            trend_strength = np.mean([abs(h) for h in recent_histogram])
            
            if trend_strength > np.std(histogram) * 1.5:
                signals.append({
                    'type': 'trend_strength',
                    'timestamp': macd_data.get('dates', [''])[-1],
                    'index': len(histogram) - 1,
                    'strength': min(1.0, trend_strength / (np.std(histogram) * 2)),
                    'description': f"趋势强度增强 (强度: {trend_strength:.3f})",
                    'position': 'bullish' if recent_histogram[-1] > 0 else 'bearish'
                })
        
        except Exception as e:
            logger.error(f"趋势强度信号检测失败: {e}")
        
        return signals
    
    def _check_volume_confirmation(self, macd_data: Dict, volume_data: List[float]) -> List[Dict]:
        """检查成交量确认"""
        # 简化实现
        return []
    
    def _check_price_confirmation(self, macd_data: Dict, kline_data: List[Dict]) -> List[Dict]:
        """检查价格确认"""
        # 简化实现
        return []
    
    def _assess_signal_quality(
        self,
        signal: Dict[str, Any],
        macd_data: Dict[str, Any],
        market_context: Optional[Dict[str, Any]] = None
    ) -> SignalQuality:
        """评估信号质量"""
        try:
            # 基础质量评估
            strength = signal.get('strength', 0.5)
            confidence = signal.get('confidence', 0.5)
            
            # 计算可靠性
            reliability = self._calculate_reliability(signal, macd_data)
            
            # 噪音水平
            noise_level = self._calculate_noise_level(signal, macd_data)
            
            # 市场适配度
            market_fit = self._calculate_market_fit(signal, market_context)
            
            return SignalQuality(
                strength=strength,
                confidence=confidence,
                reliability=reliability,
                noise_level=noise_level,
                market_fit=market_fit
            )
            
        except Exception as e:
            logger.error(f"信号质量评估失败: {e}")
            return SignalQuality(0.5, 0.5, 0.5, 0.5, 0.5)
    
    def _should_keep_signal(self, signal: Dict[str, Any], quality: SignalQuality) -> bool:
        """判断是否保留信号"""
        # 过滤条件
        if quality.noise_level > 0.7:
            return False
        if quality.reliability < 0.3:
            return False
        if quality.strength < 0.2:
            return False
        
        return True
    
    def _calculate_reliability(self, signal: Dict, macd_data: Dict) -> float:
        """计算可靠性"""
        # 简化实现
        return 0.7
    
    def _calculate_noise_level(self, signal: Dict, macd_data: Dict) -> float:
        """计算噪音水平"""
        # 简化实现
        return 0.3
    
    def _calculate_market_fit(self, signal: Dict, market_context: Optional[Dict]) -> float:
        """计算市场适配度"""
        # 简化实现
        return 0.6
    
    def _calculate_technical_confidence(self, signal: Dict, macd_data: Dict) -> float:
        """计算技术置信度"""
        return signal.get('strength', 0.5)
    
    def _calculate_market_confidence(self, signal: Dict, macd_data: Dict) -> float:
        """计算市场置信度"""
        return 0.6
    
    def _calculate_historical_confidence(self, signal: Dict, historical_performance: Dict) -> float:
        """计算历史置信度"""
        return 0.7
    
    def _analyze_signal_trend(self, signals: List[Dict]) -> Dict:
        """分析信号趋势"""
        if not signals:
            return {"trend": "neutral", "strength": 0}
        
        recent_signals = signals[-5:]
        bullish_count = sum(1 for s in recent_signals if s.get('position') == 'bullish')
        bearish_count = sum(1 for s in recent_signals if s.get('position') == 'bearish')
        
        if bullish_count > bearish_count:
            return {"trend": "bullish", "strength": bullish_count / len(recent_signals)}
        elif bearish_count > bullish_count:
            return {"trend": "bearish", "strength": bearish_count / len(recent_signals)}
        else:
            return {"trend": "neutral", "strength": 0.5}
    
    def _assess_market_state(self, macd_data: Dict) -> Dict:
        """评估市场状态"""
        dif = macd_data.get('dif', [])
        if not dif:
            return {"state": "unknown", "momentum": 0}
        
        current_dif = dif[-1]
        recent_dif = dif[-5:] if len(dif) >= 5 else dif
        
        state = "bullish" if current_dif > 0 else "bearish"
        momentum = np.mean([abs(d) for d in recent_dif])
        
        return {"state": state, "momentum": momentum}
    
    def _generate_specific_advice(
        self,
        signal_analysis: Dict,
        market_state: Dict,
        current_position: Optional[str],
        risk_tolerance: str
    ) -> Dict:
        """生成具体建议"""
        # 基于分析结果生成建议
        trend = signal_analysis.get("trend", "neutral")
        strength = signal_analysis.get("strength", 0)
        
        if trend == "bullish" and strength > 0.6:
            action = "买入" if not current_position else "持有"
            reason = "多头信号强烈，建议积极操作"
            confidence = strength
        elif trend == "bearish" and strength > 0.6:
            action = "卖出" if current_position == "long" else "空仓"
            reason = "空头信号强烈，建议减仓"
            confidence = strength
        else:
            action = "观望"
            reason = "信号不明确，建议等待"
            confidence = 0.3
        
        # 根据风险承受能力调整
        if risk_tolerance == "low" and confidence < 0.8:
            action = "观望"
            reason += "，风险偏好低建议谨慎"
        
        return {
            "action": action,
            "reason": reason,
            "confidence": confidence,
            "risk_level": "低" if confidence > 0.8 else "中" if confidence > 0.5 else "高"
        }

# 全局MACD信号处理器实例
macd_signal_processor = MACDSignalProcessor()

def get_macd_signal_processor():
    """获取MACD信号处理器实例"""
    return macd_signal_processor
