/**
 * MACD信号强度量化系统
 * ===================
 * 
 * 功能特性：
 * - 信号强度计算
 * - 置信度评估
 * - 风险评估
 * - 市场环境分析
 * - 信号质量评分
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from enum import Enum

from ..core.database import get_db
from ..models.ai_macd_signals import AIMACDSignal

logger = logging.getLogger(__name__)

class SignalType(Enum):
    """信号类型枚举"""
    GOLDEN_CROSS = "golden_cross"
    DEATH_CROSS = "death_cross"
    ZERO_LINE_CROSS_UP = "zero_line_cross_up"
    ZERO_LINE_CROSS_DOWN = "zero_line_cross_down"
    DIVERGENCE_BULLISH = "divergence_bullish"
    DIVERGENCE_BEARISH = "divergence_bearish"

class RiskLevel(Enum):
    """风险等级枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class SignalStrength:
    """信号强度数据类"""
    strength: float  # 0-100
    confidence: float  # 0-1
    risk_level: RiskLevel
    quality_score: float  # 0-1
    reliability: float  # 0-1
    market_context: str
    ai_advice: str
    technical_factors: Dict[str, float]
    fundamental_factors: Dict[str, float]

@dataclass
class MarketContext:
    """市场环境"""
    volatility_regime: str  # low, medium, high
    trend_regime: str  # bullish, bearish, sideways
    market_stress: float  # 0-1
    liquidity_level: str  # low, medium, high
    sector_performance: str  # outperforming, underperforming, neutral

@dataclass
class SignalQualityMetrics:
    """信号质量指标"""
    clarity: float  # 信号清晰度 0-1
    consistency: float  # 信号一致性 0-1
    timeliness: float  # 信号及时性 0-1
    accuracy: float  # 历史准确性 0-1
    uniqueness: float  # 信号独特性 0-1

class MACDSignalStrengthCalculator:
    """MACD信号强度计算器"""
    
    def __init__(self):
        self.signal_history = {}  # 信号历史记录
        self.market_context_cache = {}  # 市场环境缓存
        logger.info("MACD信号强度计算器初始化完成")
    
    async def calculate_signal_strength(
        self, 
        signal: Dict[str, Any], 
        macd_data: Dict[str, Any], 
        kline_data: List[Dict[str, Any]],
        market_context: Optional[MarketContext] = None
    ) -> SignalStrength:
        """计算信号强度"""
        try:
            logger.info(f"开始计算信号强度: {signal.get('type', 'unknown')}")
            
            # 1. 基础信号强度计算
            base_strength = self._calculate_base_signal_strength(signal, macd_data)
            
            # 2. 技术因子分析
            technical_factors = await self._analyze_technical_factors(signal, macd_data, kline_data)
            
            # 3. 市场环境分析
            if not market_context:
                market_context = await self._analyze_market_context(signal.get('stock_code', ''))
            
            # 4. 信号质量评估
            quality_metrics = self._calculate_signal_quality(signal, macd_data, kline_data)
            
            # 5. 置信度计算
            confidence = self._calculate_confidence(signal, technical_factors, quality_metrics, market_context)
            
            # 6. 风险评估
            risk_level = self._assess_risk_level(signal, technical_factors, market_context)
            
            # 7. 可靠性评估
            reliability = self._calculate_reliability(signal, quality_metrics, market_context)
            
            # 8. 综合强度计算
            final_strength = self._calculate_final_strength(
                base_strength, technical_factors, quality_metrics, confidence, market_context
            )
            
            # 9. AI建议生成
            ai_advice = await self._generate_ai_advice(signal, final_strength, risk_level, market_context)
            
            result = SignalStrength(
                strength=final_strength,
                confidence=confidence,
                risk_level=risk_level,
                quality_score=quality_metrics.accuracy,
                reliability=reliability,
                market_context=self._format_market_context(market_context),
                ai_advice=ai_advice,
                technical_factors=technical_factors,
                fundamental_factors={}  # 暂时为空，后续可扩展
            )
            
            logger.info(f"信号强度计算完成: {signal.get('type', 'unknown')}, 强度: {final_strength:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"计算信号强度失败: {e}")
            return SignalStrength(
                strength=0,
                confidence=0,
                risk_level=RiskLevel.HIGH,
                quality_score=0,
                reliability=0,
                market_context="计算失败",
                ai_advice="信号强度计算失败",
                technical_factors={},
                fundamental_factors={}
            )
    
    def _calculate_base_signal_strength(self, signal: Dict[str, Any], macd_data: Dict[str, Any]) -> float:
        """计算基础信号强度"""
        try:
            signal_type = signal.get('type', '')
            base_strength = signal.get('strength', 0.5)
            
            # 根据信号类型调整基础强度
            type_multipliers = {
                'golden_cross': 1.0,
                'death_cross': 1.0,
                'zero_line_cross_up': 0.8,
                'zero_line_cross_down': 0.8,
                'divergence_bullish': 1.2,
                'divergence_bearish': 1.2
            }
            
            multiplier = type_multipliers.get(signal_type, 1.0)
            
            # 根据MACD数值调整强度
            dif_value = signal.get('dif_value', 0)
            dea_value = signal.get('dea_value', 0)
            histogram_value = signal.get('histogram_value', 0)
            
            # DIF和DEA的分离度
            separation = abs(dif_value - dea_value)
            separation_factor = min(2.0, 1.0 + separation * 10)
            
            # 柱状图强度
            histogram_factor = min(1.5, 1.0 + abs(histogram_value) * 5)
            
            # 零轴位置因子
            zero_line_factor = 1.0
            if dif_value > 0 and dea_value > 0:
                zero_line_factor = 1.2  # 零轴上方信号更强
            elif dif_value < 0 and dea_value < 0:
                zero_line_factor = 1.1  # 零轴下方信号稍弱
            
            final_strength = base_strength * multiplier * separation_factor * histogram_factor * zero_line_factor
            
            return min(100.0, final_strength * 100)  # 转换为0-100
            
        except Exception as e:
            logger.error(f"计算基础信号强度失败: {e}")
            return 50.0
    
    async def _analyze_technical_factors(
        self, 
        signal: Dict[str, Any], 
        macd_data: Dict[str, Any], 
        kline_data: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """分析技术因子"""
        try:
            factors = {}
            
            # 1. MACD趋势一致性
            factors['macd_trend_consistency'] = self._calculate_macd_trend_consistency(macd_data)
            
            # 2. 价格动量确认
            factors['price_momentum_confirmation'] = self._calculate_price_momentum_confirmation(signal, kline_data)
            
            # 3. 成交量确认
            factors['volume_confirmation'] = self._calculate_volume_confirmation(signal, kline_data)
            
            # 4. 支撑阻力位确认
            factors['support_resistance_confirmation'] = self._calculate_support_resistance_confirmation(signal, kline_data)
            
            # 5. 时间因子
            factors['time_factor'] = self._calculate_time_factor(signal, macd_data)
            
            # 6. 背离因子
            factors['divergence_factor'] = self._calculate_divergence_factor(signal, macd_data, kline_data)
            
            logger.info(f"技术因子分析完成: {factors}")
            return factors
            
        except Exception as e:
            logger.error(f"分析技术因子失败: {e}")
            return {
                'macd_trend_consistency': 0.5,
                'price_momentum_confirmation': 0.5,
                'volume_confirmation': 0.5,
                'support_resistance_confirmation': 0.5,
                'time_factor': 0.5,
                'divergence_factor': 0.5
            }
    
    def _calculate_macd_trend_consistency(self, macd_data: Dict[str, Any]) -> float:
        """计算MACD趋势一致性"""
        try:
            dif = macd_data.get('dif', [])
            dea = macd_data.get('dea', [])
            
            if len(dif) < 10:
                return 0.5
            
            # 计算DIF和DEA的趋势方向一致性
            dif_trend = self._calculate_trend_direction(dif[-10:])
            dea_trend = self._calculate_trend_direction(dea[-10:])
            
            # 趋势一致性得分
            if dif_trend == dea_trend:
                consistency = 0.8
            elif abs(dif_trend - dea_trend) == 1:
                consistency = 0.6
            else:
                consistency = 0.3
            
            return consistency
            
        except Exception as e:
            logger.error(f"计算MACD趋势一致性失败: {e}")
            return 0.5
    
    def _calculate_trend_direction(self, values: List[float]) -> int:
        """计算趋势方向"""
        try:
            if len(values) < 2:
                return 0
            
            # 使用线性回归计算趋势
            x = np.arange(len(values))
            y = np.array(values)
            
            slope = np.polyfit(x, y, 1)[0]
            
            if slope > 0.001:
                return 1  # 上升趋势
            elif slope < -0.001:
                return -1  # 下降趋势
            else:
                return 0  # 横盘
            
        except Exception as e:
            logger.error(f"计算趋势方向失败: {e}")
            return 0
    
    def _calculate_price_momentum_confirmation(self, signal: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> float:
        """计算价格动量确认"""
        try:
            if len(kline_data) < 10:
                return 0.5
            
            signal_position = signal.get('position', '')
            signal_index = signal.get('index', len(kline_data) - 1)
            
            # 获取信号前后的价格数据
            start_idx = max(0, signal_index - 5)
            end_idx = min(len(kline_data), signal_index + 5)
            
            prices = [float(item['close_price']) for item in kline_data[start_idx:end_idx]]
            
            if len(prices) < 3:
                return 0.5
            
            # 计算价格动量
            price_change = (prices[-1] - prices[0]) / prices[0]
            
            # 根据信号类型判断动量确认
            if signal_position == 'bullish' and price_change > 0.01:
                return 0.8
            elif signal_position == 'bearish' and price_change < -0.01:
                return 0.8
            elif signal_position == 'bullish' and price_change < -0.01:
                return 0.2
            elif signal_position == 'bearish' and price_change > 0.01:
                return 0.2
            else:
                return 0.5
            
        except Exception as e:
            logger.error(f"计算价格动量确认失败: {e}")
            return 0.5
    
    def _calculate_volume_confirmation(self, signal: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> float:
        """计算成交量确认"""
        try:
            if len(kline_data) < 10:
                return 0.5
            
            signal_index = signal.get('index', len(kline_data) - 1)
            
            # 获取信号前后的成交量数据
            start_idx = max(0, signal_index - 5)
            end_idx = min(len(kline_data), signal_index + 5)
            
            volumes = [float(item['volume']) for item in kline_data[start_idx:end_idx]]
            
            if len(volumes) < 3:
                return 0.5
            
            # 计算平均成交量
            avg_volume = np.mean(volumes[:-1])  # 排除信号当天的成交量
            signal_volume = volumes[-1]
            
            # 成交量放大确认
            volume_ratio = signal_volume / avg_volume if avg_volume > 0 else 1.0
            
            if volume_ratio > 1.5:
                return 0.8  # 成交量明显放大
            elif volume_ratio > 1.2:
                return 0.6  # 成交量适度放大
            elif volume_ratio < 0.8:
                return 0.3  # 成交量萎缩
            else:
                return 0.5  # 成交量正常
            
        except Exception as e:
            logger.error(f"计算成交量确认失败: {e}")
            return 0.5
    
    def _calculate_support_resistance_confirmation(self, signal: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> float:
        """计算支撑阻力位确认"""
        try:
            if len(kline_data) < 20:
                return 0.5
            
            signal_index = signal.get('index', len(kline_data) - 1)
            signal_position = signal.get('position', '')
            
            # 获取历史价格数据
            prices = [float(item['close_price']) for item in kline_data[:signal_index]]
            
            if len(prices) < 10:
                return 0.5
            
            # 计算支撑位和阻力位
            support_level = min(prices[-20:]) if len(prices) >= 20 else min(prices)
            resistance_level = max(prices[-20:]) if len(prices) >= 20 else max(prices)
            current_price = prices[-1]
            
            # 计算价格位置
            price_range = resistance_level - support_level
            if price_range == 0:
                return 0.5
            
            price_position = (current_price - support_level) / price_range
            
            # 根据信号类型和价格位置判断确认度
            if signal_position == 'bullish':
                if price_position < 0.3:  # 接近支撑位
                    return 0.8
                elif price_position > 0.7:  # 接近阻力位
                    return 0.3
                else:
                    return 0.5
            elif signal_position == 'bearish':
                if price_position > 0.7:  # 接近阻力位
                    return 0.8
                elif price_position < 0.3:  # 接近支撑位
                    return 0.3
                else:
                    return 0.5
            else:
                return 0.5
            
        except Exception as e:
            logger.error(f"计算支撑阻力位确认失败: {e}")
            return 0.5
    
    def _calculate_time_factor(self, signal: Dict[str, Any], macd_data: Dict[str, Any]) -> float:
        """计算时间因子"""
        try:
            signal_type = signal.get('type', '')
            
            # 根据信号类型确定时间权重
            time_weights = {
                'golden_cross': 0.8,  # 金叉信号时间权重较高
                'death_cross': 0.8,  # 死叉信号时间权重较高
                'zero_line_cross_up': 0.6,
                'zero_line_cross_down': 0.6,
                'divergence_bullish': 0.9,  # 背离信号时间权重最高
                'divergence_bearish': 0.9
            }
            
            base_weight = time_weights.get(signal_type, 0.5)
            
            # 根据信号发生的时间调整权重
            signal_timestamp = signal.get('timestamp', '')
            if signal_timestamp:
                try:
                    signal_time = datetime.fromisoformat(signal_timestamp.replace('Z', '+00:00'))
                    current_time = datetime.now()
                    
                    # 信号新鲜度
                    time_diff = (current_time - signal_time).total_seconds() / 3600  # 小时
                    
                    if time_diff < 1:  # 1小时内
                        freshness_factor = 1.0
                    elif time_diff < 24:  # 24小时内
                        freshness_factor = 0.8
                    elif time_diff < 72:  # 3天内
                        freshness_factor = 0.6
                    else:  # 超过3天
                        freshness_factor = 0.4
                    
                    return base_weight * freshness_factor
                    
                except Exception as e:
                    logger.warning(f"解析信号时间失败: {e}")
                    return base_weight
            
            return base_weight
            
        except Exception as e:
            logger.error(f"计算时间因子失败: {e}")
            return 0.5
    
    def _calculate_divergence_factor(self, signal: Dict[str, Any], macd_data: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> float:
        """计算背离因子"""
        try:
            signal_type = signal.get('type', '')
            
            # 只有背离信号才计算背离因子
            if 'divergence' not in signal_type:
                return 0.5
            
            # 简化的背离检测
            dif = macd_data.get('dif', [])
            prices = [float(item['close_price']) for item in kline_data]
            
            if len(dif) < 10 or len(prices) < 10:
                return 0.5
            
            # 计算价格和MACD的趋势
            price_trend = self._calculate_trend_direction(prices[-10:])
            macd_trend = self._calculate_trend_direction(dif[-10:])
            
            # 背离检测
            if signal_type == 'divergence_bullish':
                # 看涨背离：价格下跌，MACD上涨
                if price_trend < 0 and macd_trend > 0:
                    return 0.9
                elif price_trend < 0 and macd_trend == 0:
                    return 0.7
                else:
                    return 0.3
            elif signal_type == 'divergence_bearish':
                # 看跌背离：价格上涨，MACD下跌
                if price_trend > 0 and macd_trend < 0:
                    return 0.9
                elif price_trend > 0 and macd_trend == 0:
                    return 0.7
                else:
                    return 0.3
            else:
                return 0.5
            
        except Exception as e:
            logger.error(f"计算背离因子失败: {e}")
            return 0.5
    
    def _calculate_signal_quality(self, signal: Dict[str, Any], macd_data: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> SignalQualityMetrics:
        """计算信号质量指标"""
        try:
            # 1. 信号清晰度
            clarity = self._calculate_signal_clarity(signal, macd_data)
            
            # 2. 信号一致性
            consistency = self._calculate_signal_consistency(signal, macd_data)
            
            # 3. 信号及时性
            timeliness = self._calculate_signal_timeliness(signal, kline_data)
            
            # 4. 历史准确性
            accuracy = self._calculate_historical_accuracy(signal)
            
            # 5. 信号独特性
            uniqueness = self._calculate_signal_uniqueness(signal, macd_data)
            
            return SignalQualityMetrics(
                clarity=clarity,
                consistency=consistency,
                timeliness=timeliness,
                accuracy=accuracy,
                uniqueness=uniqueness
            )
            
        except Exception as e:
            logger.error(f"计算信号质量失败: {e}")
            return SignalQualityMetrics(
                clarity=0.5,
                consistency=0.5,
                timeliness=0.5,
                accuracy=0.5,
                uniqueness=0.5
            )
    
    def _calculate_signal_clarity(self, signal: Dict[str, Any], macd_data: Dict[str, Any]) -> float:
        """计算信号清晰度"""
        try:
            dif_value = signal.get('dif_value', 0)
            dea_value = signal.get('dea_value', 0)
            histogram_value = signal.get('histogram_value', 0)
            
            # DIF和DEA的分离度
            separation = abs(dif_value - dea_value)
            
            # 柱状图强度
            histogram_strength = abs(histogram_value)
            
            # 综合清晰度
            clarity = min(1.0, (separation * 5 + histogram_strength * 2) / 2)
            
            return clarity
            
        except Exception as e:
            logger.error(f"计算信号清晰度失败: {e}")
            return 0.5
    
    def _calculate_signal_consistency(self, signal: Dict[str, Any], macd_data: Dict[str, Any]) -> float:
        """计算信号一致性"""
        try:
            dif = macd_data.get('dif', [])
            dea = macd_data.get('dea', [])
            
            if len(dif) < 5:
                return 0.5
            
            # 计算最近5个数据点的趋势一致性
            recent_dif = dif[-5:]
            recent_dea = dea[-5:]
            
            dif_trend = self._calculate_trend_direction(recent_dif)
            dea_trend = self._calculate_trend_direction(recent_dea)
            
            # 趋势一致性
            if dif_trend == dea_trend:
                consistency = 0.8
            elif abs(dif_trend - dea_trend) == 1:
                consistency = 0.6
            else:
                consistency = 0.3
            
            return consistency
            
        except Exception as e:
            logger.error(f"计算信号一致性失败: {e}")
            return 0.5
    
    def _calculate_signal_timeliness(self, signal: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> float:
        """计算信号及时性"""
        try:
            signal_index = signal.get('index', len(kline_data) - 1)
            signal_position = signal.get('position', '')
            
            if signal_index < 5:
                return 0.5
            
            # 获取信号前后的价格数据
            prices = [float(item['close_price']) for item in kline_data[max(0, signal_index-5):signal_index+1]]
            
            if len(prices) < 3:
                return 0.5
            
            # 计算价格变化
            price_change = (prices[-1] - prices[0]) / prices[0]
            
            # 根据信号类型判断及时性
            if signal_position == 'bullish':
                if price_change > 0.02:  # 价格上涨超过2%
                    return 0.9
                elif price_change > 0:
                    return 0.7
                else:
                    return 0.3
            elif signal_position == 'bearish':
                if price_change < -0.02:  # 价格下跌超过2%
                    return 0.9
                elif price_change < 0:
                    return 0.7
                else:
                    return 0.3
            else:
                return 0.5
            
        except Exception as e:
            logger.error(f"计算信号及时性失败: {e}")
            return 0.5
    
    def _calculate_historical_accuracy(self, signal: Dict[str, Any]) -> float:
        """计算历史准确性"""
        try:
            signal_type = signal.get('type', '')
            stock_code = signal.get('stock_code', '')
            
            # 从历史记录中获取同类型信号的准确性
            if stock_code in self.signal_history:
                history = self.signal_history[stock_code]
                same_type_signals = [s for s in history if s.get('type') == signal_type]
                
                if same_type_signals:
                    # 计算历史准确性
                    accurate_signals = [s for s in same_type_signals if s.get('outcome', 'unknown') == 'accurate']
                    accuracy = len(accurate_signals) / len(same_type_signals)
                    return min(0.95, accuracy)
            
            # 默认准确性（基于信号类型）
            default_accuracy = {
                'golden_cross': 0.6,
                'death_cross': 0.6,
                'zero_line_cross_up': 0.5,
                'zero_line_cross_down': 0.5,
                'divergence_bullish': 0.7,
                'divergence_bearish': 0.7
            }
            
            return default_accuracy.get(signal_type, 0.5)
            
        except Exception as e:
            logger.error(f"计算历史准确性失败: {e}")
            return 0.5
    
    def _calculate_signal_uniqueness(self, signal: Dict[str, Any], macd_data: Dict[str, Any]) -> float:
        """计算信号独特性"""
        try:
            signal_type = signal.get('type', '')
            
            # 根据信号类型确定独特性
            uniqueness_map = {
                'golden_cross': 0.6,  # 常见信号
                'death_cross': 0.6,   # 常见信号
                'zero_line_cross_up': 0.5,  # 较常见
                'zero_line_cross_down': 0.5,  # 较常见
                'divergence_bullish': 0.8,  # 较独特
                'divergence_bearish': 0.8   # 较独特
            }
            
            base_uniqueness = uniqueness_map.get(signal_type, 0.5)
            
            # 根据信号强度调整独特性
            signal_strength = signal.get('strength', 0.5)
            if signal_strength > 0.8:
                base_uniqueness *= 1.2
            elif signal_strength < 0.3:
                base_uniqueness *= 0.8
            
            return min(1.0, base_uniqueness)
            
        except Exception as e:
            logger.error(f"计算信号独特性失败: {e}")
            return 0.5
    
    async def _analyze_market_context(self, stock_code: str) -> MarketContext:
        """分析市场环境"""
        try:
            # 这里可以集成市场数据API
            # 暂时返回默认市场环境
            return MarketContext(
                volatility_regime='medium',
                trend_regime='sideways',
                market_stress=0.5,
                liquidity_level='medium',
                sector_performance='neutral'
            )
            
        except Exception as e:
            logger.error(f"分析市场环境失败: {e}")
            return MarketContext(
                volatility_regime='medium',
                trend_regime='sideways',
                market_stress=0.5,
                liquidity_level='medium',
                sector_performance='neutral'
            )
    
    def _calculate_confidence(
        self, 
        signal: Dict[str, Any], 
        technical_factors: Dict[str, float], 
        quality_metrics: SignalQualityMetrics,
        market_context: MarketContext
    ) -> float:
        """计算置信度"""
        try:
            # 基础置信度
            base_confidence = 0.5
            
            # 技术因子权重
            technical_weight = 0.4
            technical_score = np.mean(list(technical_factors.values()))
            
            # 质量指标权重
            quality_weight = 0.3
            quality_score = (
                quality_metrics.clarity * 0.2 +
                quality_metrics.consistency * 0.2 +
                quality_metrics.timeliness * 0.2 +
                quality_metrics.accuracy * 0.2 +
                quality_metrics.uniqueness * 0.2
            )
            
            # 市场环境权重
            market_weight = 0.3
            market_score = self._calculate_market_score(market_context)
            
            # 综合置信度
            confidence = (
                base_confidence * 0.1 +
                technical_score * technical_weight +
                quality_score * quality_weight +
                market_score * market_weight
            )
            
            return min(0.95, confidence)
            
        except Exception as e:
            logger.error(f"计算置信度失败: {e}")
            return 0.5
    
    def _calculate_market_score(self, market_context: MarketContext) -> float:
        """计算市场环境得分"""
        try:
            score = 0.5
            
            # 波动性环境
            volatility_scores = {
                'low': 0.7,
                'medium': 0.5,
                'high': 0.3
            }
            score += (volatility_scores.get(market_context.volatility_regime, 0.5) - 0.5) * 0.3
            
            # 趋势环境
            trend_scores = {
                'bullish': 0.6,
                'bearish': 0.4,
                'sideways': 0.5
            }
            score += (trend_scores.get(market_context.trend_regime, 0.5) - 0.5) * 0.2
            
            # 市场压力
            score += (1.0 - market_context.market_stress - 0.5) * 0.3
            
            # 流动性
            liquidity_scores = {
                'low': 0.3,
                'medium': 0.5,
                'high': 0.7
            }
            score += (liquidity_scores.get(market_context.liquidity_level, 0.5) - 0.5) * 0.2
            
            return max(0.0, min(1.0, score))
            
        except Exception as e:
            logger.error(f"计算市场环境得分失败: {e}")
            return 0.5
    
    def _assess_risk_level(
        self, 
        signal: Dict[str, Any], 
        technical_factors: Dict[str, float], 
        market_context: MarketContext
    ) -> RiskLevel:
        """评估风险等级"""
        try:
            risk_score = 0.5
            
            # 技术因子风险
            technical_risk = 1.0 - np.mean(list(technical_factors.values()))
            risk_score += technical_risk * 0.4
            
            # 市场环境风险
            market_risk = market_context.market_stress
            risk_score += market_risk * 0.3
            
            # 信号类型风险
            signal_type = signal.get('type', '')
            signal_risks = {
                'golden_cross': 0.3,
                'death_cross': 0.3,
                'zero_line_cross_up': 0.4,
                'zero_line_cross_down': 0.4,
                'divergence_bullish': 0.2,
                'divergence_bearish': 0.2
            }
            signal_risk = signal_risks.get(signal_type, 0.5)
            risk_score += signal_risk * 0.3
            
            # 确定风险等级
            if risk_score < 0.3:
                return RiskLevel.LOW
            elif risk_score < 0.5:
                return RiskLevel.MEDIUM
            elif risk_score < 0.7:
                return RiskLevel.HIGH
            else:
                return RiskLevel.CRITICAL
            
        except Exception as e:
            logger.error(f"评估风险等级失败: {e}")
            return RiskLevel.MEDIUM
    
    def _calculate_reliability(
        self, 
        signal: Dict[str, Any], 
        quality_metrics: SignalQualityMetrics,
        market_context: MarketContext
    ) -> float:
        """计算可靠性"""
        try:
            # 基于质量指标计算可靠性
            reliability = (
                quality_metrics.clarity * 0.25 +
                quality_metrics.consistency * 0.25 +
                quality_metrics.timeliness * 0.25 +
                quality_metrics.accuracy * 0.25
            )
            
            # 根据市场环境调整
            market_factor = 1.0 - market_context.market_stress * 0.3
            reliability *= market_factor
            
            return min(0.95, reliability)
            
        except Exception as e:
            logger.error(f"计算可靠性失败: {e}")
            return 0.5
    
    def _calculate_final_strength(
        self, 
        base_strength: float, 
        technical_factors: Dict[str, float], 
        quality_metrics: SignalQualityMetrics,
        confidence: float,
        market_context: MarketContext
    ) -> float:
        """计算最终强度"""
        try:
            # 技术因子调整
            technical_adjustment = np.mean(list(technical_factors.values()))
            
            # 质量指标调整
            quality_adjustment = (
                quality_metrics.clarity * 0.2 +
                quality_metrics.consistency * 0.2 +
                quality_metrics.timeliness * 0.2 +
                quality_metrics.accuracy * 0.2 +
                quality_metrics.uniqueness * 0.2
            )
            
            # 市场环境调整
            market_adjustment = self._calculate_market_score(market_context)
            
            # 综合调整因子
            adjustment_factor = (
                technical_adjustment * 0.4 +
                quality_adjustment * 0.3 +
                market_adjustment * 0.2 +
                confidence * 0.1
            )
            
            # 计算最终强度
            final_strength = base_strength * adjustment_factor
            
            return min(100.0, max(0.0, final_strength))
            
        except Exception as e:
            logger.error(f"计算最终强度失败: {e}")
            return base_strength
    
    async def _generate_ai_advice(
        self, 
        signal: Dict[str, Any], 
        strength: float, 
        risk_level: RiskLevel,
        market_context: MarketContext
    ) -> str:
        """生成AI建议"""
        try:
            signal_type = signal.get('type', '')
            signal_position = signal.get('position', '')
            
            # 构建AI分析提示
            prompt = f"""
            基于以下MACD信号分析，请提供投资建议：
            
            信号类型: {signal_type}
            信号方向: {signal_position}
            信号强度: {strength:.1f}/100
            风险等级: {risk_level.value}
            市场环境: {market_context.trend_regime}, {market_context.volatility_regime}波动
            
            请提供简洁的投资建议（不超过80字）。
            """
            
            # 调用AI服务
            ai_response = await unified_ai_service.generate_analysis(prompt)
            return ai_response.get('advice', '建议关注MACD信号变化')
            
        except Exception as e:
            logger.error(f"生成AI建议失败: {e}")
            return "AI分析暂时不可用"
    
    def _format_market_context(self, market_context: MarketContext) -> str:
        """格式化市场环境描述"""
        try:
            return f"{market_context.trend_regime}趋势, {market_context.volatility_regime}波动, {market_context.liquidity_level}流动性"
        except Exception as e:
            logger.error(f"格式化市场环境失败: {e}")
            return "市场环境未知"
    
    async def assess_confidence_level(
        self, 
        signal: Dict[str, Any], 
        context: MarketContext
    ) -> float:
        """评估置信度等级"""
        try:
            # 这里可以调用更复杂的置信度评估算法
            # 暂时返回基础实现
            return await self.calculate_signal_strength(signal, {}, [], context).confidence
            
        except Exception as e:
            logger.error(f"评估置信度等级失败: {e}")
            return 0.5
    
    async def evaluate_risk_level(
        self, 
        signal: Dict[str, Any]
    ) -> RiskLevel:
        """评估风险等级"""
        try:
            # 这里可以调用更复杂的风险评估算法
            # 暂时返回基础实现
            return await self.calculate_signal_strength(signal, {}, []).risk_level
            
        except Exception as e:
            logger.error(f"评估风险等级失败: {e}")
            return RiskLevel.MEDIUM

# 创建服务实例
macd_signal_strength_calculator = MACDSignalStrengthCalculator()
