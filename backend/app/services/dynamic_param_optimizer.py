/**
 * 动态参数优化系统
 * ================
 * 
 * 功能特性：
 * - 市场波动性适配
 * - 股票特性学习
 * - 多参数组合测试
 * - 参数优化算法
 * - 参数稳定性监控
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
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

from ..core.database import get_db
from ..models.ai_macd_signals import AIMACDSignal

logger = logging.getLogger(__name__)

@dataclass
class OptimizedParams:
    """优化后的MACD参数"""
    fast: int
    slow: int
    signal: int
    confidence: float
    expected_performance: float
    volatility_adjustment: float
    stock_characteristics: Dict[str, Any]

@dataclass
class StockProfile:
    """股票特性档案"""
    stock_code: str
    volatility_level: str  # low, medium, high
    trend_strength: float  # 0-1
    noise_level: float  # 0-1
    optimal_timeframe: str
    recommended_params: OptimizedParams
    last_updated: datetime

@dataclass
class MarketCondition:
    """市场环境"""
    volatility_regime: str  # low, medium, high
    trend_regime: str  # bullish, bearish, sideways
    market_stress: float  # 0-1
    liquidity_level: str  # low, medium, high

class DynamicParamOptimizer:
    """动态参数优化器"""
    
    def __init__(self):
        self.stock_profiles = {}  # 股票特性缓存
        self.market_conditions = {}  # 市场环境缓存
        self.param_performance_history = {}  # 参数表现历史
        logger.info("动态参数优化器初始化完成")
    
    async def optimize_macd_params(
        self, 
        stock_code: str, 
        market_condition: Optional[MarketCondition] = None,
        historical_data: Optional[List[Dict[str, Any]]] = None
    ) -> OptimizedParams:
        """优化MACD参数"""
        try:
            logger.info(f"开始优化MACD参数: {stock_code}")
            
            # 1. 获取或分析股票特性
            stock_profile = await self._get_or_analyze_stock_profile(stock_code, historical_data)
            
            # 2. 分析市场环境
            if not market_condition:
                market_condition = await self._analyze_market_condition()
            
            # 3. 生成候选参数组合
            candidate_params = self._generate_candidate_params(stock_profile, market_condition)
            
            # 4. 测试参数组合性能
            best_params = await self._test_param_combinations(stock_code, candidate_params, historical_data)
            
            # 5. 应用市场波动性调整
            adjusted_params = self._apply_volatility_adjustment(best_params, market_condition)
            
            # 6. 更新股票档案
            await self._update_stock_profile(stock_code, adjusted_params, stock_profile)
            
            logger.info(f"MACD参数优化完成: {stock_code}, 最佳参数: {adjusted_params}")
            return adjusted_params
            
        except Exception as e:
            logger.error(f"MACD参数优化失败: {e}")
            # 返回默认参数
            return OptimizedParams(
                fast=12,
                slow=26,
                signal=9,
                confidence=0.5,
                expected_performance=0.6,
                volatility_adjustment=1.0,
                stock_characteristics={}
            )
    
    async def _get_or_analyze_stock_profile(
        self, 
        stock_code: str, 
        historical_data: Optional[List[Dict[str, Any]]] = None
    ) -> StockProfile:
        """获取或分析股票特性档案"""
        try:
            # 检查缓存
            if stock_code in self.stock_profiles:
                profile = self.stock_profiles[stock_code]
                # 检查是否需要更新（超过7天）
                if (datetime.now() - profile.last_updated).days < 7:
                    return profile
            
            # 分析股票特性
            if not historical_data:
                historical_data = await self._get_historical_data(stock_code)
            
            # 计算波动性
            volatility_level = self._calculate_volatility_level(historical_data)
            
            # 计算趋势强度
            trend_strength = self._calculate_trend_strength(historical_data)
            
            # 计算噪音水平
            noise_level = self._calculate_noise_level(historical_data)
            
            # 确定最优时间框架
            optimal_timeframe = self._determine_optimal_timeframe(historical_data)
            
            # 生成推荐参数
            recommended_params = self._generate_recommended_params(
                volatility_level, trend_strength, noise_level
            )
            
            profile = StockProfile(
                stock_code=stock_code,
                volatility_level=volatility_level,
                trend_strength=trend_strength,
                noise_level=noise_level,
                optimal_timeframe=optimal_timeframe,
                recommended_params=recommended_params,
                last_updated=datetime.now()
            )
            
            # 缓存结果
            self.stock_profiles[stock_code] = profile
            
            logger.info(f"股票特性分析完成: {stock_code}")
            return profile
            
        except Exception as e:
            logger.error(f"分析股票特性失败: {e}")
            # 返回默认档案
            return StockProfile(
                stock_code=stock_code,
                volatility_level='medium',
                trend_strength=0.5,
                noise_level=0.5,
                optimal_timeframe='1d',
                recommended_params=OptimizedParams(
                    fast=12, slow=26, signal=9,
                    confidence=0.5, expected_performance=0.6,
                    volatility_adjustment=1.0, stock_characteristics={}
                ),
                last_updated=datetime.now()
            )
    
    async def _get_historical_data(self, stock_code: str, days: int = 250) -> List[Dict[str, Any]]:
        """获取历史数据"""
        try:
            from ..services.kline_service import klineService
            
            response = await klineService.getKlineDataByCode(
                stock_code, 'daily', days, False
            )
            
            if response.success and response.data:
                return response.data.data
            else:
                logger.warning(f"获取历史数据失败: {stock_code}")
                return []
                
        except Exception as e:
            logger.error(f"获取历史数据异常: {e}")
            return []
    
    def _calculate_volatility_level(self, historical_data: List[Dict[str, Any]]) -> str:
        """计算波动性水平"""
        try:
            if len(historical_data) < 20:
                return 'medium'
            
            # 计算日收益率
            returns = []
            for i in range(1, len(historical_data)):
                prev_close = float(historical_data[i-1]['close_price'])
                curr_close = float(historical_data[i]['close_price'])
                daily_return = (curr_close - prev_close) / prev_close
                returns.append(daily_return)
            
            # 计算年化波动率
            volatility = np.std(returns) * np.sqrt(252)
            
            if volatility > 0.3:
                return 'high'
            elif volatility < 0.15:
                return 'low'
            else:
                return 'medium'
                
        except Exception as e:
            logger.error(f"计算波动性失败: {e}")
            return 'medium'
    
    def _calculate_trend_strength(self, historical_data: List[Dict[str, Any]]) -> float:
        """计算趋势强度"""
        try:
            if len(historical_data) < 50:
                return 0.5
            
            # 计算价格趋势
            prices = [float(item['close_price']) for item in historical_data]
            
            # 使用线性回归计算趋势
            x = np.arange(len(prices))
            y = np.array(prices)
            
            # 计算斜率
            slope = np.polyfit(x, y, 1)[0]
            
            # 计算R²
            y_pred = np.polyval(np.polyfit(x, y, 1), x)
            r_squared = r2_score(y, y_pred)
            
            # 趋势强度 = R² * 斜率方向
            trend_strength = abs(r_squared) * (1 if slope > 0 else -1)
            
            # 标准化到0-1
            return max(0, min(1, (trend_strength + 1) / 2))
            
        except Exception as e:
            logger.error(f"计算趋势强度失败: {e}")
            return 0.5
    
    def _calculate_noise_level(self, historical_data: List[Dict[str, Any]]) -> float:
        """计算噪音水平"""
        try:
            if len(historical_data) < 20:
                return 0.5
            
            # 计算价格变化的标准差
            prices = [float(item['close_price']) for item in historical_data]
            price_changes = np.diff(prices)
            
            # 计算噪音水平（价格变化的标准差相对于平均价格）
            noise_level = np.std(price_changes) / np.mean(prices)
            
            # 标准化到0-1
            return min(1.0, noise_level * 10)
            
        except Exception as e:
            logger.error(f"计算噪音水平失败: {e}")
            return 0.5
    
    def _determine_optimal_timeframe(self, historical_data: List[Dict[str, Any]]) -> str:
        """确定最优时间框架"""
        try:
            volatility_level = self._calculate_volatility_level(historical_data)
            trend_strength = self._calculate_trend_strength(historical_data)
            
            # 根据波动性和趋势强度选择时间框架
            if volatility_level == 'high' and trend_strength > 0.7:
                return '1h'  # 高波动强趋势，使用小时线
            elif volatility_level == 'low' and trend_strength < 0.3:
                return '1d'  # 低波动弱趋势，使用日线
            elif volatility_level == 'medium':
                return '4h'  # 中等波动，使用4小时线
            else:
                return '1d'  # 默认日线
                
        except Exception as e:
            logger.error(f"确定最优时间框架失败: {e}")
            return '1d'
    
    def _generate_recommended_params(
        self, 
        volatility_level: str, 
        trend_strength: float, 
        noise_level: float
    ) -> OptimizedParams:
        """生成推荐参数"""
        try:
            # 基础参数
            base_params = {'fast': 12, 'slow': 26, 'signal': 9}
            
            # 根据波动性调整
            if volatility_level == 'high':
                # 高波动性，使用更敏感的参数
                base_params['fast'] = 8
                base_params['slow'] = 17
                base_params['signal'] = 6
            elif volatility_level == 'low':
                # 低波动性，使用更平滑的参数
                base_params['fast'] = 15
                base_params['slow'] = 30
                base_params['signal'] = 12
            
            # 根据趋势强度调整
            if trend_strength > 0.7:
                # 强趋势，可以更敏感
                base_params['signal'] = max(6, base_params['signal'] - 2)
            elif trend_strength < 0.3:
                # 弱趋势，需要更平滑
                base_params['signal'] = min(15, base_params['signal'] + 3)
            
            # 根据噪音水平调整
            if noise_level > 0.7:
                # 高噪音，需要更平滑
                base_params['fast'] = min(20, base_params['fast'] + 3)
                base_params['slow'] = min(40, base_params['slow'] + 5)
            elif noise_level < 0.3:
                # 低噪音，可以更敏感
                base_params['fast'] = max(6, base_params['fast'] - 2)
                base_params['slow'] = max(15, base_params['slow'] - 3)
            
            # 计算置信度
            confidence = self._calculate_param_confidence(base_params, volatility_level, trend_strength, noise_level)
            
            # 计算预期表现
            expected_performance = self._calculate_expected_performance(base_params, volatility_level, trend_strength)
            
            return OptimizedParams(
                fast=base_params['fast'],
                slow=base_params['slow'],
                signal=base_params['signal'],
                confidence=confidence,
                expected_performance=expected_performance,
                volatility_adjustment=1.0,
                stock_characteristics={
                    'volatility_level': volatility_level,
                    'trend_strength': trend_strength,
                    'noise_level': noise_level
                }
            )
            
        except Exception as e:
            logger.error(f"生成推荐参数失败: {e}")
            return OptimizedParams(
                fast=12, slow=26, signal=9,
                confidence=0.5, expected_performance=0.6,
                volatility_adjustment=1.0, stock_characteristics={}
            )
    
    def _calculate_param_confidence(
        self, 
        params: Dict[str, int], 
        volatility_level: str, 
        trend_strength: float, 
        noise_level: float
    ) -> float:
        """计算参数置信度"""
        try:
            confidence = 0.5  # 基础置信度
            
            # 根据参数合理性调整
            if 6 <= params['fast'] <= 20 and 15 <= params['slow'] <= 40 and 5 <= params['signal'] <= 15:
                confidence += 0.2
            
            # 根据市场环境匹配度调整
            if volatility_level == 'high' and params['fast'] <= 10:
                confidence += 0.1
            elif volatility_level == 'low' and params['fast'] >= 12:
                confidence += 0.1
            
            # 根据趋势强度调整
            if trend_strength > 0.7 and params['signal'] <= 9:
                confidence += 0.1
            elif trend_strength < 0.3 and params['signal'] >= 9:
                confidence += 0.1
            
            return min(0.95, confidence)
            
        except Exception as e:
            logger.error(f"计算参数置信度失败: {e}")
            return 0.5
    
    def _calculate_expected_performance(
        self, 
        params: Dict[str, int], 
        volatility_level: str, 
        trend_strength: float
    ) -> float:
        """计算预期表现"""
        try:
            performance = 0.5  # 基础表现
            
            # 根据参数组合调整
            param_ratio = params['slow'] / params['fast']
            if 1.5 <= param_ratio <= 3.0:
                performance += 0.1
            
            # 根据市场环境匹配度调整
            if volatility_level == 'medium':
                performance += 0.1
            elif volatility_level == 'high' and params['fast'] <= 10:
                performance += 0.05
            elif volatility_level == 'low' and params['fast'] >= 12:
                performance += 0.05
            
            # 根据趋势强度调整
            if trend_strength > 0.6:
                performance += 0.1
            
            return min(0.9, performance)
            
        except Exception as e:
            logger.error(f"计算预期表现失败: {e}")
            return 0.6
    
    async def _analyze_market_condition(self) -> MarketCondition:
        """分析市场环境"""
        try:
            # 这里可以集成市场数据API
            # 暂时返回默认市场环境
            return MarketCondition(
                volatility_regime='medium',
                trend_regime='sideways',
                market_stress=0.5,
                liquidity_level='medium'
            )
            
        except Exception as e:
            logger.error(f"分析市场环境失败: {e}")
            return MarketCondition(
                volatility_regime='medium',
                trend_regime='sideways',
                market_stress=0.5,
                liquidity_level='medium'
            )
    
    def _generate_candidate_params(
        self, 
        stock_profile: StockProfile, 
        market_condition: MarketCondition
    ) -> List[Dict[str, int]]:
        """生成候选参数组合"""
        try:
            candidates = []
            
            # 基础参数
            base_params = stock_profile.recommended_params
            
            # 生成变体参数
            fast_variants = [base_params.fast - 2, base_params.fast, base_params.fast + 2]
            slow_variants = [base_params.slow - 3, base_params.slow, base_params.slow + 3]
            signal_variants = [base_params.signal - 1, base_params.signal, base_params.signal + 1]
            
            # 确保参数在合理范围内
            fast_variants = [max(6, min(20, f)) for f in fast_variants]
            slow_variants = [max(15, min(40, s)) for s in slow_variants]
            signal_variants = [max(5, min(15, sig)) for sig in signal_variants]
            
            # 生成所有组合
            for fast in fast_variants:
                for slow in slow_variants:
                    for signal in signal_variants:
                        if slow > fast:  # 确保慢线大于快线
                            candidates.append({
                                'fast': fast,
                                'slow': slow,
                                'signal': signal
                            })
            
            logger.info(f"生成 {len(candidates)} 个候选参数组合")
            return candidates
            
        except Exception as e:
            logger.error(f"生成候选参数失败: {e}")
            return [{'fast': 12, 'slow': 26, 'signal': 9}]
    
    async def _test_param_combinations(
        self, 
        stock_code: str, 
        candidate_params: List[Dict[str, int]], 
        historical_data: Optional[List[Dict[str, Any]]] = None
    ) -> OptimizedParams:
        """测试参数组合性能"""
        try:
            if not historical_data:
                historical_data = await self._get_historical_data(stock_code)
            
            if len(historical_data) < 50:
                logger.warning("历史数据不足，使用默认参数")
                return OptimizedParams(
                    fast=12, slow=26, signal=9,
                    confidence=0.5, expected_performance=0.6,
                    volatility_adjustment=1.0, stock_characteristics={}
                )
            
            best_params = None
            best_score = -1
            
            for params in candidate_params:
                try:
                    # 计算参数性能得分
                    score = await self._calculate_param_score(params, historical_data)
                    
                    if score > best_score:
                        best_score = score
                        best_params = params
                        
                except Exception as e:
                    logger.warning(f"测试参数组合失败: {params}, {e}")
                    continue
            
            if best_params:
                return OptimizedParams(
                    fast=best_params['fast'],
                    slow=best_params['slow'],
                    signal=best_params['signal'],
                    confidence=min(0.95, best_score),
                    expected_performance=best_score,
                    volatility_adjustment=1.0,
                    stock_characteristics={}
                )
            else:
                # 返回默认参数
                return OptimizedParams(
                    fast=12, slow=26, signal=9,
                    confidence=0.5, expected_performance=0.6,
                    volatility_adjustment=1.0, stock_characteristics={}
                )
                
        except Exception as e:
            logger.error(f"测试参数组合失败: {e}")
            return OptimizedParams(
                fast=12, slow=26, signal=9,
                confidence=0.5, expected_performance=0.6,
                volatility_adjustment=1.0, stock_characteristics={}
            )
    
    async def _calculate_param_score(
        self, 
        params: Dict[str, int], 
        historical_data: List[Dict[str, Any]]
    ) -> float:
        """计算参数性能得分"""
        try:
            # 计算MACD指标
            macd_data = await self._calculate_macd_with_params(params, historical_data)
            
            if not macd_data or len(macd_data['dif']) < 20:
                return 0.0
            
            # 计算信号质量得分
            signal_score = self._calculate_signal_quality_score(macd_data, historical_data)
            
            # 计算稳定性得分
            stability_score = self._calculate_stability_score(macd_data)
            
            # 计算适应性得分
            adaptability_score = self._calculate_adaptability_score(macd_data, historical_data)
            
            # 综合得分
            total_score = (signal_score * 0.4 + stability_score * 0.3 + adaptability_score * 0.3)
            
            return min(0.95, total_score)
            
        except Exception as e:
            logger.error(f"计算参数得分失败: {e}")
            return 0.0
    
    async def _calculate_macd_with_params(
        self, 
        params: Dict[str, int], 
        historical_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """使用指定参数计算MACD"""
        try:
            close_prices = [float(item['close_price']) for item in historical_data]
            
            # 计算EMA
            def calculate_ema(prices, period):
                ema = np.zeros_like(prices)
                alpha = 2 / (period + 1)
                
                if len(prices) >= period:
                    ema[period-1] = np.mean(prices[:period])
                    for i in range(period, len(prices)):
                        ema[i] = alpha * prices[i] + (1 - alpha) * ema[i-1]
                
                return ema
            
            # 计算MACD
            ema_fast = calculate_ema(close_prices, params['fast'])
            ema_slow = calculate_ema(close_prices, params['slow'])
            dif = ema_fast - ema_slow
            dea = calculate_ema(dif, params['signal'])
            histogram = (dif - dea) * 2
            
            return {
                'dif': dif.tolist(),
                'dea': dea.tolist(),
                'histogram': histogram.tolist()
            }
            
        except Exception as e:
            logger.error(f"计算MACD失败: {e}")
            return {}
    
    def _calculate_signal_quality_score(self, macd_data: Dict[str, Any], historical_data: List[Dict[str, Any]]) -> float:
        """计算信号质量得分"""
        try:
            dif = macd_data['dif']
            dea = macd_data['dea']
            
            if len(dif) < 10:
                return 0.0
            
            # 计算信号频率（避免过度交易）
            signal_count = 0
            for i in range(1, len(dif)):
                if (dif[i] > dea[i] and dif[i-1] <= dea[i-1]) or (dif[i] < dea[i] and dif[i-1] >= dea[i-1]):
                    signal_count += 1
            
            signal_frequency = signal_count / len(dif)
            
            # 理想信号频率在0.05-0.15之间
            if 0.05 <= signal_frequency <= 0.15:
                frequency_score = 1.0
            elif signal_frequency < 0.05:
                frequency_score = signal_frequency / 0.05
            else:
                frequency_score = max(0.1, 0.15 / signal_frequency)
            
            # 计算信号清晰度
            clarity_score = self._calculate_signal_clarity(dif, dea)
            
            return (frequency_score * 0.6 + clarity_score * 0.4)
            
        except Exception as e:
            logger.error(f"计算信号质量得分失败: {e}")
            return 0.0
    
    def _calculate_signal_clarity(self, dif: List[float], dea: List[float]) -> float:
        """计算信号清晰度"""
        try:
            if len(dif) < 10:
                return 0.0
            
            # 计算DIF和DEA的分离度
            separations = []
            for i in range(len(dif)):
                separation = abs(dif[i] - dea[i])
                separations.append(separation)
            
            # 计算平均分离度
            avg_separation = np.mean(separations)
            
            # 计算分离度的稳定性
            separation_std = np.std(separations)
            
            # 清晰度得分 = 平均分离度 / (1 + 标准差)
            clarity_score = avg_separation / (1 + separation_std)
            
            return min(1.0, clarity_score * 10)  # 标准化到0-1
            
        except Exception as e:
            logger.error(f"计算信号清晰度失败: {e}")
            return 0.0
    
    def _calculate_stability_score(self, macd_data: Dict[str, Any]) -> float:
        """计算稳定性得分"""
        try:
            dif = macd_data['dif']
            dea = macd_data['dea']
            
            if len(dif) < 20:
                return 0.0
            
            # 计算DIF的稳定性
            dif_stability = 1.0 / (1.0 + np.std(dif))
            
            # 计算DEA的稳定性
            dea_stability = 1.0 / (1.0 + np.std(dea))
            
            # 计算两者相关性
            correlation = np.corrcoef(dif, dea)[0, 1]
            correlation_score = abs(correlation)
            
            return (dif_stability * 0.4 + dea_stability * 0.4 + correlation_score * 0.2)
            
        except Exception as e:
            logger.error(f"计算稳定性得分失败: {e}")
            return 0.0
    
    def _calculate_adaptability_score(self, macd_data: Dict[str, Any], historical_data: List[Dict[str, Any]]) -> float:
        """计算适应性得分"""
        try:
            dif = macd_data['dif']
            prices = [float(item['close_price']) for item in historical_data]
            
            if len(dif) < 20 or len(prices) < 20:
                return 0.0
            
            # 计算MACD对价格变化的响应性
            price_changes = np.diff(prices)
            dif_changes = np.diff(dif)
            
            # 计算响应性相关系数
            if len(price_changes) > 0 and len(dif_changes) > 0:
                min_len = min(len(price_changes), len(dif_changes))
                correlation = np.corrcoef(
                    price_changes[:min_len], 
                    dif_changes[:min_len]
                )[0, 1]
                
                adaptability_score = abs(correlation)
            else:
                adaptability_score = 0.0
            
            return min(1.0, adaptability_score)
            
        except Exception as e:
            logger.error(f"计算适应性得分失败: {e}")
            return 0.0
    
    def _apply_volatility_adjustment(
        self, 
        params: OptimizedParams, 
        market_condition: MarketCondition
    ) -> OptimizedParams:
        """应用市场波动性调整"""
        try:
            adjustment_factor = 1.0
            
            # 根据市场波动性调整
            if market_condition.volatility_regime == 'high':
                adjustment_factor = 0.8  # 高波动性时使用更敏感的参数
            elif market_condition.volatility_regime == 'low':
                adjustment_factor = 1.2  # 低波动性时使用更平滑的参数
            
            # 根据市场压力调整
            if market_condition.market_stress > 0.7:
                adjustment_factor *= 0.9  # 高压力时更保守
            
            # 应用调整
            adjusted_fast = max(6, int(params.fast * adjustment_factor))
            adjusted_slow = max(15, int(params.slow * adjustment_factor))
            adjusted_signal = max(5, int(params.signal * adjustment_factor))
            
            # 确保参数关系正确
            if adjusted_slow <= adjusted_fast:
                adjusted_slow = adjusted_fast + 5
            
            return OptimizedParams(
                fast=adjusted_fast,
                slow=adjusted_slow,
                signal=adjusted_signal,
                confidence=params.confidence,
                expected_performance=params.expected_performance,
                volatility_adjustment=adjustment_factor,
                stock_characteristics=params.stock_characteristics
            )
            
        except Exception as e:
            logger.error(f"应用波动性调整失败: {e}")
            return params
    
    async def _update_stock_profile(
        self, 
        stock_code: str, 
        optimized_params: OptimizedParams, 
        stock_profile: StockProfile
    ) -> None:
        """更新股票档案"""
        try:
            # 更新推荐参数
            stock_profile.recommended_params = optimized_params
            stock_profile.last_updated = datetime.now()
            
            # 更新缓存
            self.stock_profiles[stock_code] = stock_profile
            
            # 记录参数表现历史
            if stock_code not in self.param_performance_history:
                self.param_performance_history[stock_code] = []
            
            self.param_performance_history[stock_code].append({
                'timestamp': datetime.now(),
                'params': {
                    'fast': optimized_params.fast,
                    'slow': optimized_params.slow,
                    'signal': optimized_params.signal
                },
                'performance': optimized_params.expected_performance,
                'confidence': optimized_params.confidence
            })
            
            # 保持历史记录不超过100条
            if len(self.param_performance_history[stock_code]) > 100:
                self.param_performance_history[stock_code] = self.param_performance_history[stock_code][-100:]
            
            logger.info(f"股票档案更新完成: {stock_code}")
            
        except Exception as e:
            logger.error(f"更新股票档案失败: {e}")
    
    def learn_stock_characteristics(self, stock_code: str, historical_data: List[Dict[str, Any]]) -> StockProfile:
        """学习股票特性"""
        try:
            # 计算各种特性指标
            volatility_level = self._calculate_volatility_level(historical_data)
            trend_strength = self._calculate_trend_strength(historical_data)
            noise_level = self._calculate_noise_level(historical_data)
            optimal_timeframe = self._determine_optimal_timeframe(historical_data)
            
            # 生成推荐参数
            recommended_params = self._generate_recommended_params(
                volatility_level, trend_strength, noise_level
            )
            
            profile = StockProfile(
                stock_code=stock_code,
                volatility_level=volatility_level,
                trend_strength=trend_strength,
                noise_level=noise_level,
                optimal_timeframe=optimal_timeframe,
                recommended_params=recommended_params,
                last_updated=datetime.now()
            )
            
            # 缓存结果
            self.stock_profiles[stock_code] = profile
            
            logger.info(f"股票特性学习完成: {stock_code}")
            return profile
            
        except Exception as e:
            logger.error(f"学习股票特性失败: {e}")
            return StockProfile(
                stock_code=stock_code,
                volatility_level='medium',
                trend_strength=0.5,
                noise_level=0.5,
                optimal_timeframe='1d',
                recommended_params=OptimizedParams(
                    fast=12, slow=26, signal=9,
                    confidence=0.5, expected_performance=0.6,
                    volatility_adjustment=1.0, stock_characteristics={}
                ),
                last_updated=datetime.now()
            )
    
    def adapt_to_market_volatility(self, volatility: float) -> Dict[str, int]:
        """根据市场波动性调整参数"""
        try:
            # 基础参数
            base_params = {'fast': 12, 'slow': 26, 'signal': 9}
            
            # 根据波动性调整
            if volatility > 0.3:  # 高波动性
                base_params['fast'] = max(6, int(12 * 0.8))
                base_params['slow'] = max(15, int(26 * 0.8))
                base_params['signal'] = max(5, int(9 * 0.8))
            elif volatility < 0.15:  # 低波动性
                base_params['fast'] = min(20, int(12 * 1.2))
                base_params['slow'] = min(40, int(26 * 1.2))
                base_params['signal'] = min(15, int(9 * 1.2))
            
            return base_params
            
        except Exception as e:
            logger.error(f"根据波动性调整参数失败: {e}")
            return {'fast': 12, 'slow': 26, 'signal': 9}

# 创建服务实例
dynamic_param_optimizer = DynamicParamOptimizer()
