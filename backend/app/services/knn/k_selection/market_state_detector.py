"""
市场状态检测模块
================

检测当前市场状态（趋势、震荡、转折），为K值选择提供依据：
- 基于ADX、波动率、趋势强度判断市场状态
- 返回状态类别与置信度
- 支持多种技术指标组合判断

作者: KNN增强团队
版本: v1.0
创建时间: 2025-01-14
"""

import numpy as np
import logging
from typing import Dict, Any, Optional, List, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class MarketState(Enum):
    """市场状态枚举"""
    TRENDING = "trending"  # 趋势市场
    RANGING = "ranging"  # 震荡市场
    TRANSITION = "transition"  # 转折/过渡市场


class MarketStateDetector:
    """市场状态检测器"""
    
    def __init__(self, lookback_window: int = 20):
        """
        初始化市场状态检测器
        
        Args:
            lookback_window: 回溯窗口大小（用于计算指标）
        """
        self.lookback_window = lookback_window
        logger.info(f"市场状态检测器初始化: lookback_window={lookback_window}")
    
    def detect_state(
        self,
        prices: np.ndarray,
        volumes: Optional[np.ndarray] = None,
        indicators: Optional[Dict[str, np.ndarray]] = None
    ) -> Dict[str, Any]:
        """
        检测市场状态
        
        Args:
            prices: 价格序列（收盘价）
            volumes: 成交量序列（可选）
            indicators: 技术指标字典（可选，如包含high, low等）
            
        Returns:
            市场状态字典，包含：
            - state: 市场状态（'trending', 'ranging', 'transition'）
            - confidence: 置信度（0-1）
            - trend_strength: 趋势强度（0-1）
            - volatility: 波动率
            - adx: ADX值
        """
        try:
            if len(prices) < self.lookback_window:
                logger.warning(f"数据不足，使用默认状态: 需要{self.lookback_window}，实际{len(prices)}")
                return self._get_default_state()
            
            # 计算趋势强度
            trend_strength = self._calculate_trend_strength(prices)
            
            # 计算波动率
            volatility = self._calculate_volatility(prices)
            
            # 计算ADX（如果有high/low数据）
            adx = None
            if indicators and 'high' in indicators and 'low' in indicators:
                high = indicators.get('high')
                low = indicators.get('low')
                if high is not None and low is not None:
                    close = prices
                    adx = self._calculate_adx(high, low, close)
            
            # 判断市场状态
            state, confidence = self._classify_market_state(
                trend_strength, volatility, adx
            )
            
            result = {
                'state': state.value if isinstance(state, MarketState) else state,
                'confidence': confidence,
                'trend_strength': float(trend_strength),
                'volatility': float(volatility),
                'adx': float(adx) if adx is not None else None
            }
            
            logger.debug(f"市场状态检测完成: state={result['state']}, confidence={confidence:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"市场状态检测失败: {e}")
            return self._get_default_state()
    
    def _calculate_trend_strength(self, prices: np.ndarray) -> float:
        """
        计算趋势强度
        
        使用线性回归斜率与价格范围的比值来衡量趋势强度
        
        Args:
            prices: 价格序列
            
        Returns:
            趋势强度（0-1之间）
        """
        try:
            # 使用最近N天的数据
            recent_prices = prices[-self.lookback_window:]
            
            # 线性回归计算斜率
            x = np.arange(len(recent_prices))
            slope = np.polyfit(x, recent_prices, 1)[0]
            
            # 价格范围
            price_range = np.max(recent_prices) - np.min(recent_prices)
            mean_price = np.mean(recent_prices)
            
            if mean_price == 0 or price_range == 0:
                return 0.0
            
            # 归一化斜率（相对于价格范围）
            normalized_slope = abs(slope) / (price_range / len(recent_prices))
            
            # 转换为0-1之间的趋势强度
            trend_strength = min(1.0, normalized_slope * 10)
            
            return trend_strength
            
        except Exception as e:
            logger.warning(f"计算趋势强度失败: {e}")
            return 0.5
    
    def _calculate_volatility(self, prices: np.ndarray) -> float:
        """
        计算波动率
        
        使用收益率的标准差
        
        Args:
            prices: 价格序列
            
        Returns:
            波动率
        """
        try:
            # 计算收益率
            returns = np.diff(prices) / prices[:-1]
            
            # 使用最近N天的数据
            recent_returns = returns[-self.lookback_window+1:]
            
            # 计算标准差
            volatility = np.std(recent_returns)
            
            return float(volatility)
            
        except Exception as e:
            logger.warning(f"计算波动率失败: {e}")
            return 0.02  # 默认波动率
    
    def _calculate_adx(
        self,
        high: np.ndarray,
        low: np.ndarray,
        close: np.ndarray,
        period: int = 14
    ) -> Optional[float]:
        """
        计算ADX（平均趋向指标）
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: ADX计算周期
            
        Returns:
            ADX值，如果无法计算则返回None
        """
        try:
            # 检查输入是否有效
            if high is None or low is None or close is None:
                return None
            
            if len(high) < period + 1 or len(low) < period + 1 or len(close) < period + 1:
                return None
            
            # 计算True Range
            tr_list = []
            for i in range(1, len(high)):
                tr = max(
                    high[i] - low[i],
                    abs(high[i] - close[i-1]),
                    abs(low[i] - close[i-1])
                )
                tr_list.append(tr)
            
            # 计算ATR（平均真实波幅）
            atr = np.mean(tr_list[-period:])
            
            # 计算+DM和-DM
            plus_dm_list = []
            minus_dm_list = []
            
            for i in range(1, len(high)):
                move_up = high[i] - high[i-1]
                move_down = low[i-1] - low[i]
                
                if move_up > move_down and move_up > 0:
                    plus_dm_list.append(move_up)
                else:
                    plus_dm_list.append(0)
                
                if move_down > move_up and move_down > 0:
                    minus_dm_list.append(move_down)
                else:
                    minus_dm_list.append(0)
            
            # 计算+DI和-DI
            plus_di = 100 * (np.mean(plus_dm_list[-period:]) / atr) if atr > 0 else 0
            minus_di = 100 * (np.mean(minus_dm_list[-period:]) / atr) if atr > 0 else 0
            
            # 计算DX
            di_sum = plus_di + minus_di
            if di_sum == 0:
                return 0.0
            
            dx = 100 * abs(plus_di - minus_di) / di_sum
            
            return float(dx)
            
        except Exception as e:
            logger.warning(f"计算ADX失败: {e}")
            return None
    
    def _classify_market_state(
        self,
        trend_strength: float,
        volatility: float,
        adx: Optional[float] = None
    ) -> tuple:
        """
        分类市场状态
        
        Args:
            trend_strength: 趋势强度
            volatility: 波动率
            adx: ADX值（可选）
            
        Returns:
            (市场状态, 置信度)
        """
        try:
            # 如果ADX可用，优先使用ADX判断
            if adx is not None:
                if adx > 25:
                    # 强趋势
                    confidence = min(0.9, (adx - 25) / 50)
                    return MarketState.TRENDING, confidence
                elif adx < 20:
                    # 震荡市场
                    confidence = min(0.9, (20 - adx) / 20)
                    return MarketState.RANGING, confidence
                else:
                    # 过渡状态
                    return MarketState.TRANSITION, 0.5
            
            # 如果没有ADX，使用趋势强度和波动率判断
            if trend_strength > 0.6 and volatility < 0.03:
                # 强趋势，低波动
                confidence = trend_strength
                return MarketState.TRENDING, confidence
            elif trend_strength < 0.3 and volatility > 0.02:
                # 弱趋势，高波动（震荡）
                confidence = 1.0 - trend_strength
                return MarketState.RANGING, confidence
            else:
                # 过渡状态
                return MarketState.TRANSITION, 0.5
                
        except Exception as e:
            logger.warning(f"市场状态分类失败: {e}")
            return MarketState.TRANSITION, 0.5
    
    def _get_default_state(self) -> Dict[str, Any]:
        """获取默认市场状态"""
        return {
            'state': MarketState.TRANSITION.value,
            'confidence': 0.5,
            'trend_strength': 0.5,
            'volatility': 0.02,
            'adx': None
        }
    
    def get_state_category(self, state_result: Dict[str, Any]) -> str:
        """
        获取市场状态类别（字符串）
        
        Args:
            state_result: detect_state返回的结果
            
        Returns:
            状态类别字符串
        """
        return state_result.get('state', MarketState.TRANSITION.value)

