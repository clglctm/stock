"""
技术分析服务（增强版）
=====================

核心功能：
- 计算完整技术指标（MA、EMA、MACD、RSI、KDJ、BOLL等）
- 生成技术分析报告
- 支持多周期技术指标计算
- 提供技术指标数据存储和缓存

作者: 股票分析大师团队
版本: v3.0 (增强版)
创建时间: 2025-01-14
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from app.utils.helpers import safe_float, format_price

logger = logging.getLogger(__name__)


@dataclass
class IndicatorConfig:
    """技术指标配置"""
    name: str
    period: int
    parameters: Dict[str, Any]
    enabled: bool = True


@dataclass
class IndicatorResult:
    """技术指标结果"""
    name: str
    values: List[float]
    signals: List[str]
    metadata: Dict[str, Any]
    calculated_at: datetime


class TechnicalIndicatorService:
    """技术指标计算服务（增强版）"""
    
    def __init__(self):
        self.supported_indicators = {
            'MA': self._calculate_moving_average,
            'EMA': self._calculate_exponential_moving_average,
            'MACD': self._calculate_macd,
            'RSI': self._calculate_rsi,
            'KDJ': self._calculate_kdj,
            'BOLL': self._calculate_bollinger_bands,
            'CCI': self._calculate_cci,
            'ROC': self._calculate_roc,
            'WILLR': self._calculate_williams_r,
            'OBV': self._calculate_obv,
            'VRSI': self._calculate_volume_rsi,
            'EMV': self._calculate_emv
        }
        
        self.default_configs = {
            'MA': {'periods': [5, 10, 20, 30, 60]},
            'EMA': {'periods': [12, 26]},
            'MACD': {'fast': 12, 'slow': 26, 'signal': 9},
            'RSI': {'period': 6},
            'KDJ': {'period': 9, 'k_period': 3, 'd_period': 3},
            'BOLL': {'period': 20, 'std_dev': 2},
            'CCI': {'period': 14},
            'ROC': {'period': 10},
            'WILLR': {'period': 14},
            'OBV': {'period': 20},
            'VRSI': {'period': 14},
            'EMV': {'period': 14}
        }
        
        logger.info("技术指标服务初始化完成")
    
    def calculate_indicators(self, 
                           data: pd.DataFrame, 
                           indicators: List[str] = None,
                           configs: Dict[str, Dict[str, Any]] = None) -> Dict[str, IndicatorResult]:
        """计算技术指标（增强版）"""
        try:
            if data.empty:
                return {}
            
            # 验证数据格式
            if not self._validate_data(data):
                return {}
            
            # 默认计算所有指标
            if indicators is None:
                indicators = list(self.supported_indicators.keys())
            
            # 使用默认配置
            if configs is None:
                configs = self.default_configs
            
            results = {}
            
            for indicator_name in indicators:
                if indicator_name not in self.supported_indicators:
                    logger.warning(f"不支持的技术指标: {indicator_name}")
                    continue
                
                try:
                    config = configs.get(indicator_name, {})
                    result = self.supported_indicators[indicator_name](data, config)
                    
                    if result:
                        results[indicator_name] = result
                        logger.info(f"成功计算{indicator_name}指标")
                    
                except Exception as e:
                    logger.error(f"计算{indicator_name}指标失败: {e}")
                    continue
            
            logger.info(f"技术指标计算完成: {len(results)} 个指标")
            return results
            
        except Exception as e:
            logger.error(f"计算技术指标失败: {e}")
            return {}
    
    def _validate_data(self, data: pd.DataFrame) -> bool:
        """验证数据格式"""
        try:
            required_columns = ['close', 'high', 'low', 'volume']
            for col in required_columns:
                if col not in data.columns:
                    logger.warning(f"缺少必要列: {col}")
                    return False
            
            # 检查数据量
            if len(data) < 20:
                logger.warning("数据量不足，至少需要20条数据")
                return False
            
            # 检查数据类型
            for col in required_columns:
                if not pd.api.types.is_numeric_dtype(data[col]):
                    logger.warning(f"列{col}不是数值类型")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"数据验证失败: {e}")
            return False
    
    def _calculate_moving_average(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算移动平均线（MA）"""
        try:
            periods = config.get('periods', [5, 10, 20, 30, 60])
            close_prices = data['close']
            
            results = {}
            signals = []
            
            for period in periods:
                ma_values = close_prices.rolling(window=period).mean()
                results[f'MA{period}'] = ma_values.dropna().tolist()
            
            # 生成交易信号
            if len(results) >= 3:
                ma5 = results.get('MA5', [])
                ma10 = results.get('MA10', [])
                ma20 = results.get('MA20', [])
                
                if ma5 and ma10 and ma20:
                    current_ma5 = ma5[-1]
                    current_ma10 = ma10[-1]
                    current_ma20 = ma20[-1]
                    
                    if current_ma5 > current_ma10 > current_ma20:
                        signals.append('bullish')
                    elif current_ma5 < current_ma10 < current_ma20:
                        signals.append('bearish')
                    else:
                        signals.append('neutral')
            
            return IndicatorResult(
                name='MA',
                values=list(results.values()),
                signals=signals,
                metadata={'periods': periods, 'results': results},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算MA失败: {e}")
            return None
    
    def _calculate_exponential_moving_average(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算指数移动平均线（EMA）"""
        try:
            periods = config.get('periods', [12, 26])
            close_prices = data['close']
            
            results = {}
            signals = []
            
            for period in periods:
                ema_values = close_prices.ewm(span=period).mean()
                results[f'EMA{period}'] = ema_values.dropna().tolist()
            
            # 生成交易信号
            if len(results) >= 2:
                ema12 = results.get('EMA12', [])
                ema26 = results.get('EMA26', [])
                
                if ema12 and ema26:
                    current_ema12 = ema12[-1]
                    current_ema26 = ema26[-1]
                    
                    if current_ema12 > current_ema26:
                        signals.append('bullish')
                    elif current_ema12 < current_ema26:
                        signals.append('bearish')
                    else:
                        signals.append('neutral')
            
            return IndicatorResult(
                name='EMA',
                values=list(results.values()),
                signals=signals,
                metadata={'periods': periods, 'results': results},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算EMA失败: {e}")
            return None
    
    def _calculate_rsi(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算相对强弱指数（RSI）- 标准化版本"""
        try:
            period = config.get('period', 14)
            close_prices = data['close'].values
            data_length = len(close_prices)
            
            # 创建与原始数据长度一致的数组
            rsi_values = [None] * data_length
            signals = ['neutral'] * data_length
            
            if data_length < period + 1:
                return IndicatorResult(
                    name='RSI',
                    values=[rsi_values],
                    signals=signals,
                    metadata={
                        'period': period, 
                        'start_index': period, 
                        'end_index': data_length - 1,
                        'data_length': data_length,
                        'standardized': True
                    },
                    calculated_at=datetime.now()
                )
            
            # 计算价格变化
            delta = np.diff(close_prices)
            gains = np.where(delta > 0, delta, 0)
            losses = np.where(delta < 0, -delta, 0)
            
            # 计算初始平均收益和损失
            avg_gain = np.mean(gains[:period])
            avg_loss = np.mean(losses[:period])
            
            # 计算RSI值
            for i in range(period, len(gains)):
                avg_gain = (avg_gain * (period - 1) + gains[i]) / period
                avg_loss = (avg_loss * (period - 1) + losses[i]) / period
                
                if avg_loss == 0:
                    rsi = 100
                else:
                    rs = avg_gain / avg_loss
                    rsi = 100 - (100 / (1 + rs))
                
                # 索引对齐：RSI值对应第i+1个价格点
                target_index = i + 1
                if target_index < data_length:
                    rsi_values[target_index] = rsi
                    
                    # 生成信号
                    if rsi > 70:
                        signals[target_index] = 'overbought'
                    elif rsi < 30:
                        signals[target_index] = 'oversold'
            
            # 计算当前RSI状态
            valid_rsi_values = [v for v in rsi_values if v is not None]
            current_rsi = valid_rsi_values[-1] if valid_rsi_values else 0
            
            return IndicatorResult(
                name='RSI',
                values=[rsi_values],
                signals=signals,
                metadata={
                    'period': period, 
                    'current_value': current_rsi,
                    'start_index': period + 1,
                    'end_index': data_length - 1,
                    'data_length': data_length,
                    'standardized': True,
                    'valid_count': len(valid_rsi_values)
                },
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算RSI失败: {e}")
            return None
    
    def _calculate_macd(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算MACD指标"""
        try:
            fast = config.get('fast', 12)
            slow = config.get('slow', 26)
            signal = config.get('signal', 9)
            close_prices = data['close']
            
            exp1 = close_prices.ewm(span=fast).mean()
            exp2 = close_prices.ewm(span=slow).mean()
            
            macd_line = exp1 - exp2
            signal_line = macd_line.ewm(span=signal).mean()
            histogram = macd_line - signal_line
            
            macd_values = macd_line.dropna().tolist()
            signal_values = signal_line.dropna().tolist()
            histogram_values = histogram.dropna().tolist()
            
            signals = []
            
            # 生成交易信号
            if macd_values and signal_values:
                current_macd = macd_values[-1]
                current_signal = signal_values[-1]
                
                if current_macd > current_signal:
                    signals.append('bullish')
                elif current_macd < current_signal:
                    signals.append('bearish')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='MACD',
                values=[macd_values, signal_values, histogram_values],
                signals=signals,
                metadata={
                    'fast': fast,
                    'slow': slow,
                    'signal': signal,
                    'macd_line': macd_values,
                    'signal_line': signal_values,
                    'histogram': histogram_values
                },
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算MACD失败: {e}")
            return None
    
    def _calculate_bollinger_bands(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算布林带（BOLL）"""
        try:
            period = config.get('period', 20)
            std_dev = config.get('std_dev', 2)
            close_prices = data['close']
            
            # 计算移动平均线
            ma = close_prices.rolling(window=period).mean()
            # 计算标准差
            std = close_prices.rolling(window=period).std()
            
            # 计算上下轨
            upper_band = ma + (std * std_dev)
            lower_band = ma - (std * std_dev)
            
            # 转换为列表，保持与原始数据相同的长度
            upper_values = upper_band.fillna(float('nan')).tolist()
            middle_values = ma.fillna(float('nan')).tolist()
            lower_values = lower_band.fillna(float('nan')).tolist()
            
            signals = []
            
            # 生成交易信号
            if len(upper_values) > 0 and len(middle_values) > 0 and len(lower_values) > 0:
                current_price = close_prices.iloc[-1]
                current_upper = upper_values[-1]
                current_lower = lower_values[-1]
                
                if not pd.isna(current_upper) and not pd.isna(current_lower):
                    if current_price > current_upper:
                        signals.append('overbought')
                    elif current_price < current_lower:
                        signals.append('oversold')
                    else:
                        signals.append('neutral')
            
            return IndicatorResult(
                name='BOLL',
                values=[upper_values, middle_values, lower_values],
                signals=signals,
                metadata={
                    'period': period,
                    'std_dev': std_dev,
                    'upper_band': upper_values,
                    'middle_band': middle_values,
                    'lower_band': lower_values
                },
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算布林带失败: {e}")
            return None
    
    def _calculate_kdj(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算KDJ随机指标"""
        try:
            period = config.get('period', 9)
            k_period = config.get('k_period', 3)
            d_period = config.get('d_period', 3)
            
            high_prices = data['high']
            low_prices = data['low']
            close_prices = data['close']
            
            # 计算RSV
            lowest_low = low_prices.rolling(window=period).min()
            highest_high = high_prices.rolling(window=period).max()
            rsv = (close_prices - lowest_low) / (highest_high - lowest_low) * 100
            
            # 计算K值
            k_values = rsv.ewm(alpha=1/k_period).mean()
            
            # 计算D值
            d_values = k_values.ewm(alpha=1/d_period).mean()
            
            # 计算J值
            j_values = 3 * k_values - 2 * d_values
            
            k_values = k_values.dropna().tolist()
            d_values = d_values.dropna().tolist()
            j_values = j_values.dropna().tolist()
            
            signals = []
            
            # 生成交易信号
            if k_values and d_values:
                current_k = k_values[-1]
                current_d = d_values[-1]
                
                if current_k > 80 and current_d > 80:
                    signals.append('overbought')
                elif current_k < 20 and current_d < 20:
                    signals.append('oversold')
                elif current_k > current_d:
                    signals.append('bullish')
                elif current_k < current_d:
                    signals.append('bearish')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='KDJ',
                values=[k_values, d_values, j_values],
                signals=signals,
                metadata={
                    'period': period,
                    'k_period': k_period,
                    'd_period': d_period,
                    'k_values': k_values,
                    'd_values': d_values,
                    'j_values': j_values
                },
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算KDJ失败: {e}")
            return None
    
    def _calculate_cci(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算顺势指标（CCI）"""
        try:
            period = config.get('period', 14)
            high_prices = data['high']
            low_prices = data['low']
            close_prices = data['close']
            
            # 计算典型价格
            typical_price = (high_prices + low_prices + close_prices) / 3
            
            # 计算移动平均
            ma = typical_price.rolling(window=period).mean()
            
            # 计算平均偏差
            mad = typical_price.rolling(window=period).apply(lambda x: np.mean(np.abs(x - x.mean())))
            
            # 计算CCI
            cci = (typical_price - ma) / (0.015 * mad)
            
            cci_values = cci.dropna().tolist()
            signals = []
            
            # 生成交易信号
            if cci_values:
                current_cci = cci_values[-1]
                if current_cci > 100:
                    signals.append('overbought')
                elif current_cci < -100:
                    signals.append('oversold')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='CCI',
                values=cci_values,
                signals=signals,
                metadata={'period': period, 'current_value': cci_values[-1] if cci_values else 0},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算CCI失败: {e}")
            return None
    
    def _calculate_roc(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算变动率指标（ROC）"""
        try:
            period = config.get('period', 10)
            close_prices = data['close']
            
            # 计算ROC
            roc = ((close_prices - close_prices.shift(period)) / close_prices.shift(period)) * 100
            
            roc_values = roc.dropna().tolist()
            signals = []
            
            # 生成交易信号
            if roc_values:
                current_roc = roc_values[-1]
                if current_roc > 0:
                    signals.append('bullish')
                elif current_roc < 0:
                    signals.append('bearish')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='ROC',
                values=roc_values,
                signals=signals,
                metadata={'period': period, 'current_value': roc_values[-1] if roc_values else 0},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算ROC失败: {e}")
            return None
    
    def _calculate_williams_r(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算威廉指标（WILLR）"""
        try:
            period = config.get('period', 14)
            high_prices = data['high']
            low_prices = data['low']
            close_prices = data['close']
            
            # 计算威廉指标
            highest_high = high_prices.rolling(window=period).max()
            lowest_low = low_prices.rolling(window=period).min()
            willr = ((highest_high - close_prices) / (highest_high - lowest_low)) * -100
            
            willr_values = willr.dropna().tolist()
            signals = []
            
            # 生成交易信号
            if willr_values:
                current_willr = willr_values[-1]
                if current_willr > -20:
                    signals.append('overbought')
                elif current_willr < -80:
                    signals.append('oversold')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='WILLR',
                values=willr_values,
                signals=signals,
                metadata={'period': period, 'current_value': willr_values[-1] if willr_values else 0},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算WILLR失败: {e}")
            return None
    
    def _calculate_obv(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算能量潮指标（OBV）"""
        try:
            period = config.get('period', 20)
            close_prices = data['close']
            volume = data['volume']
            
            # 计算价格变化
            price_change = close_prices.diff()
            
            # 计算OBV
            obv = np.where(price_change > 0, volume, 
                          np.where(price_change < 0, -volume, 0)).cumsum()
            
            obv_values = obv.tolist()
            signals = []
            
            # 生成交易信号
            if len(obv_values) > period:
                current_obv = obv_values[-1]
                obv_ma = np.mean(obv_values[-period:])
                
                if current_obv > obv_ma:
                    signals.append('bullish')
                elif current_obv < obv_ma:
                    signals.append('bearish')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='OBV',
                values=obv_values,
                signals=signals,
                metadata={'period': period, 'current_value': obv_values[-1] if obv_values else 0},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算OBV失败: {e}")
            return None
    
    def _calculate_volume_rsi(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算成交量RSI（VRSI）"""
        try:
            period = config.get('period', 14)
            volume = data['volume']
            
            # 计算成交量变化
            volume_change = volume.diff()
            gain = (volume_change.where(volume_change > 0, 0)).rolling(window=period).mean()
            loss = (-volume_change.where(volume_change < 0, 0)).rolling(window=period).mean()
            
            rs = gain / loss
            vrsi = 100 - (100 / (1 + rs))
            
            vrsi_values = vrsi.dropna().tolist()
            signals = []
            
            # 生成交易信号
            if vrsi_values:
                current_vrsi = vrsi_values[-1]
                if current_vrsi > 70:
                    signals.append('overbought')
                elif current_vrsi < 30:
                    signals.append('oversold')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='VRSI',
                values=vrsi_values,
                signals=signals,
                metadata={'period': period, 'current_value': vrsi_values[-1] if vrsi_values else 0},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算VRSI失败: {e}")
            return None
    
    def _calculate_emv(self, data: pd.DataFrame, config: Dict[str, Any]) -> IndicatorResult:
        """计算简易波动指标（EMV）"""
        try:
            period = config.get('period', 14)
            high_prices = data['high']
            low_prices = data['low']
            volume = data['volume']
            
            # 计算价格中点
            midpoint = (high_prices + low_prices) / 2
            
            # 计算价格变化
            price_change = midpoint.diff()
            
            # 计算价格范围
            price_range = high_prices - low_prices
            
            # 计算EMV
            emv = (price_change / price_range) * volume
            
            # 计算EMV移动平均
            emv_ma = emv.rolling(window=period).mean()
            
            emv_values = emv_ma.dropna().tolist()
            signals = []
            
            # 生成交易信号
            if emv_values:
                current_emv = emv_values[-1]
                if current_emv > 0:
                    signals.append('bullish')
                elif current_emv < 0:
                    signals.append('bearish')
                else:
                    signals.append('neutral')
            
            return IndicatorResult(
                name='EMV',
                values=emv_values,
                signals=signals,
                metadata={'period': period, 'current_value': emv_values[-1] if emv_values else 0},
                calculated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"计算EMV失败: {e}")
            return None
    
    def generate_analysis_report(self, indicators: Dict[str, IndicatorResult]) -> Dict[str, Any]:
        """生成技术分析报告（增强版）"""
        try:
            report = {
                'trend_analysis': self._analyze_trend_enhanced(indicators),
                'momentum_analysis': self._analyze_momentum_enhanced(indicators),
                'volatility_analysis': self._analyze_volatility_enhanced(indicators),
                'volume_analysis': self._analyze_volume_enhanced(indicators),
                'overall_signal': 'neutral',
                'confidence_score': 0.0,
                'recommendations': [],
                'risk_level': 'medium'
            }
            
            # 综合信号判断
            report['overall_signal'] = self._determine_overall_signal_enhanced(report)
            report['confidence_score'] = self._calculate_confidence_score(indicators)
            report['recommendations'] = self._generate_recommendations(indicators)
            report['risk_level'] = self._assess_risk_level(indicators)
            
            return report
            
        except Exception as e:
            logger.error(f"生成技术分析报告失败: {e}")
            return {'error': str(e)}
    
    def _analyze_trend_enhanced(self, indicators: Dict[str, IndicatorResult]) -> Dict[str, Any]:
        """增强趋势分析"""
        try:
            ma_result = indicators.get('MA')
            ema_result = indicators.get('EMA')
            
            if not ma_result:
                return {'signal': 'neutral', 'strength': 'weak', 'details': 'MA数据不可用'}
            
            ma_metadata = ma_result.metadata.get('results', {})
            ma5 = ma_metadata.get('MA5', [])
            ma10 = ma_metadata.get('MA10', [])
            ma20 = ma_metadata.get('MA20', [])
            ma30 = ma_metadata.get('MA30', [])
            
            if not all([ma5, ma10, ma20]):
                return {'signal': 'neutral', 'strength': 'weak', 'details': 'MA数据不完整'}
            
            current_ma5 = ma5[-1]
            current_ma10 = ma10[-1]
            current_ma20 = ma20[-1]
            current_ma30 = ma30[-1] if ma30 else current_ma20
            
            # 多级别趋势判断
            short_term_trend = 'bullish' if current_ma5 > current_ma10 else 'bearish'
            medium_term_trend = 'bullish' if current_ma10 > current_ma20 else 'bearish'
            long_term_trend = 'bullish' if current_ma20 > current_ma30 else 'bearish'
            
            # 综合趋势强度
            bullish_count = sum([short_term_trend == 'bullish', medium_term_trend == 'bullish', long_term_trend == 'bullish'])
            
            if bullish_count >= 2:
                signal = 'bullish'
                strength = 'strong' if bullish_count == 3 else 'medium'
            elif bullish_count <= 1:
                signal = 'bearish'
                strength = 'strong' if bullish_count == 0 else 'medium'
            else:
                signal = 'neutral'
                strength = 'weak'
            
            return {
                'signal': signal,
                'strength': strength,
                'short_term': short_term_trend,
                'medium_term': medium_term_trend,
                'long_term': long_term_trend,
                'ma5': current_ma5,
                'ma10': current_ma10,
                'ma20': current_ma20,
                'ma30': current_ma30,
                'details': f'短期{short_term_trend}，中期{medium_term_trend}，长期{long_term_trend}'
            }
            
        except Exception as e:
            logger.error(f"增强趋势分析失败: {e}")
            return {'signal': 'neutral', 'strength': 'weak', 'details': f'分析失败: {str(e)}'}
    
    def _analyze_momentum_enhanced(self, indicators: Dict[str, IndicatorResult]) -> Dict[str, Any]:
        """增强动量分析"""
        try:
            rsi_result = indicators.get('RSI')
            macd_result = indicators.get('MACD')
            kdj_result = indicators.get('KDJ')
            
            momentum_signals = []
            momentum_strength = []
            
            # RSI分析
            if rsi_result:
                rsi_signals = rsi_result.signals
                if rsi_signals:
                    momentum_signals.extend(rsi_signals)
                    momentum_strength.append('medium')
            
            # MACD分析
            if macd_result:
                macd_signals = macd_result.signals
                if macd_signals:
                    momentum_signals.extend(macd_signals)
                    momentum_strength.append('strong')
            
            # KDJ分析
            if kdj_result:
                kdj_signals = kdj_result.signals
                if kdj_signals:
                    momentum_signals.extend(kdj_signals)
                    momentum_strength.append('medium')
            
            # 综合动量信号
            if not momentum_signals:
                return {'signal': 'neutral', 'strength': 'weak', 'details': '动量指标数据不可用'}
            
            # 统计信号
            bullish_count = momentum_signals.count('bullish')
            bearish_count = momentum_signals.count('bearish')
            overbought_count = momentum_signals.count('overbought')
            oversold_count = momentum_signals.count('oversold')
            
            if overbought_count > 0:
                signal = 'overbought'
                strength = 'strong'
            elif oversold_count > 0:
                signal = 'oversold'
                strength = 'strong'
            elif bullish_count > bearish_count:
                signal = 'bullish'
                strength = 'medium'
            elif bearish_count > bullish_count:
                signal = 'bearish'
                strength = 'medium'
            else:
                signal = 'neutral'
                strength = 'weak'
            
            return {
                'signal': signal,
                'strength': strength,
                'bullish_count': bullish_count,
                'bearish_count': bearish_count,
                'overbought_count': overbought_count,
                'oversold_count': oversold_count,
                'details': f'看涨{bullish_count}，看跌{bearish_count}，超买{overbought_count}，超卖{oversold_count}'
            }
            
        except Exception as e:
            logger.error(f"增强动量分析失败: {e}")
            return {'signal': 'neutral', 'strength': 'weak', 'details': f'分析失败: {str(e)}'}
    
    def _analyze_volatility_enhanced(self, indicators: Dict[str, IndicatorResult]) -> Dict[str, Any]:
        """增强波动性分析"""
        try:
            boll_result = indicators.get('BOLL')
            cci_result = indicators.get('CCI')
            
            volatility_signals = []
            
            # 布林带分析
            if boll_result:
                boll_signals = boll_result.signals
                if boll_signals:
                    volatility_signals.extend(boll_signals)
            
            # CCI分析
            if cci_result:
                cci_signals = cci_result.signals
                if cci_signals:
                    volatility_signals.extend(cci_signals)
            
            if not volatility_signals:
                return {'signal': 'neutral', 'strength': 'weak', 'details': '波动性指标数据不可用'}
            
            # 统计波动性信号
            high_volatility_count = volatility_signals.count('overbought') + volatility_signals.count('oversold')
            normal_volatility_count = volatility_signals.count('neutral')
            
            if high_volatility_count > normal_volatility_count:
                signal = 'high'
                strength = 'strong'
            elif normal_volatility_count > high_volatility_count:
                signal = 'low'
                strength = 'medium'
            else:
                signal = 'medium'
                strength = 'medium'
            
            return {
                'signal': signal,
                'strength': strength,
                'high_volatility_count': high_volatility_count,
                'normal_volatility_count': normal_volatility_count,
                'details': f'高波动{high_volatility_count}，正常波动{normal_volatility_count}'
            }
            
        except Exception as e:
            logger.error(f"增强波动性分析失败: {e}")
            return {'signal': 'neutral', 'strength': 'weak', 'details': f'分析失败: {str(e)}'}
    
    def _analyze_volume_enhanced(self, indicators: Dict[str, IndicatorResult]) -> Dict[str, Any]:
        """增强成交量分析"""
        try:
            obv_result = indicators.get('OBV')
            vrsi_result = indicators.get('VRSI')
            emv_result = indicators.get('EMV')
            
            volume_signals = []
            
            # OBV分析
            if obv_result:
                obv_signals = obv_result.signals
                if obv_signals:
                    volume_signals.extend(obv_signals)
            
            # VRSI分析
            if vrsi_result:
                vrsi_signals = vrsi_result.signals
                if vrsi_signals:
                    volume_signals.extend(vrsi_signals)
            
            # EMV分析
            if emv_result:
                emv_signals = emv_result.signals
                if emv_signals:
                    volume_signals.extend(emv_signals)
            
            if not volume_signals:
                return {'signal': 'neutral', 'strength': 'weak', 'details': '成交量指标数据不可用'}
            
            # 统计成交量信号
            bullish_count = volume_signals.count('bullish')
            bearish_count = volume_signals.count('bearish')
            overbought_count = volume_signals.count('overbought')
            oversold_count = volume_signals.count('oversold')
            
            if bullish_count > bearish_count:
                signal = 'bullish'
                strength = 'medium'
            elif bearish_count > bullish_count:
                signal = 'bearish'
                strength = 'medium'
            elif overbought_count > 0:
                signal = 'overbought'
                strength = 'strong'
            elif oversold_count > 0:
                signal = 'oversold'
                strength = 'strong'
            else:
                signal = 'neutral'
                strength = 'weak'
            
            return {
                'signal': signal,
                'strength': strength,
                'bullish_count': bullish_count,
                'bearish_count': bearish_count,
                'overbought_count': overbought_count,
                'oversold_count': oversold_count,
                'details': f'看涨{bullish_count}，看跌{bearish_count}，超买{overbought_count}，超卖{oversold_count}'
            }
            
        except Exception as e:
            logger.error(f"增强成交量分析失败: {e}")
            return {'signal': 'neutral', 'strength': 'weak', 'details': f'分析失败: {str(e)}'}
    
    def _determine_overall_signal_enhanced(self, report: Dict[str, Any]) -> str:
        """确定总体信号（增强版）"""
        try:
            trend = report.get('trend_analysis', {}).get('signal', 'neutral')
            momentum = report.get('momentum_analysis', {}).get('signal', 'neutral')
            volatility = report.get('volatility_analysis', {}).get('signal', 'neutral')
            volume = report.get('volume_analysis', {}).get('signal', 'neutral')
            
            # 权重评分
            trend_weight = 0.4
            momentum_weight = 0.3
            volatility_weight = 0.2
            volume_weight = 0.1
            
            score = 0
            
            # 趋势评分
            if trend == 'bullish':
                score += trend_weight
            elif trend == 'bearish':
                score -= trend_weight
            
            # 动量评分
            if momentum == 'bullish':
                score += momentum_weight
            elif momentum == 'bearish':
                score -= momentum_weight
            elif momentum == 'oversold':
                score += momentum_weight * 0.5
            elif momentum == 'overbought':
                score -= momentum_weight * 0.5
            
            # 波动性评分
            if volatility == 'low':
                score += volatility_weight * 0.5
            elif volatility == 'high':
                score -= volatility_weight * 0.5
            
            # 成交量评分
            if volume == 'bullish':
                score += volume_weight
            elif volume == 'bearish':
                score -= volume_weight
            
            # 确定最终信号
            if score > 0.3:
                return 'buy'
            elif score < -0.3:
                return 'sell'
            else:
                return 'hold'
                
        except Exception as e:
            logger.error(f"确定总体信号失败: {e}")
            return 'neutral'
    
    def _calculate_confidence_score(self, indicators: Dict[str, IndicatorResult]) -> float:
        """计算置信度评分"""
        try:
            if not indicators:
                return 0.0
            
            total_indicators = len(indicators)
            valid_indicators = 0
            
            for indicator in indicators.values():
                if indicator and indicator.values:
                    valid_indicators += 1
            
            confidence = valid_indicators / total_indicators if total_indicators > 0 else 0.0
            return min(1.0, max(0.0, confidence))
            
        except Exception as e:
            logger.error(f"计算置信度评分失败: {e}")
            return 0.0
    
    def _generate_recommendations(self, indicators: Dict[str, IndicatorResult]) -> List[str]:
        """生成投资建议"""
        try:
            recommendations = []
            
            # 基于RSI的建议
            rsi_result = indicators.get('RSI')
            if rsi_result and rsi_result.signals:
                if 'overbought' in rsi_result.signals:
                    recommendations.append("RSI显示超买，建议谨慎操作")
                elif 'oversold' in rsi_result.signals:
                    recommendations.append("RSI显示超卖，可考虑逢低买入")
            
            # 基于MACD的建议
            macd_result = indicators.get('MACD')
            if macd_result and macd_result.signals:
                if 'bullish' in macd_result.signals:
                    recommendations.append("MACD显示看涨信号，可考虑买入")
                elif 'bearish' in macd_result.signals:
                    recommendations.append("MACD显示看跌信号，建议减仓")
            
            # 基于布林带的建议
            boll_result = indicators.get('BOLL')
            if boll_result and boll_result.signals:
                if 'overbought' in boll_result.signals:
                    recommendations.append("价格触及布林带上轨，注意回调风险")
                elif 'oversold' in boll_result.signals:
                    recommendations.append("价格触及布林带下轨，可能存在反弹机会")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"生成投资建议失败: {e}")
            return []
    
    def _assess_risk_level(self, indicators: Dict[str, IndicatorResult]) -> str:
        """评估风险等级"""
        try:
            risk_factors = 0
            
            # 检查超买超卖情况
            for indicator in indicators.values():
                if indicator and indicator.signals:
                    if 'overbought' in indicator.signals:
                        risk_factors += 1
                    if 'oversold' in indicator.signals:
                        risk_factors += 1
            
            # 检查波动性
            boll_result = indicators.get('BOLL')
            if boll_result and boll_result.signals:
                if 'overbought' in boll_result.signals or 'oversold' in boll_result.signals:
                    risk_factors += 1
            
            # 确定风险等级
            if risk_factors >= 3:
                return 'high'
            elif risk_factors >= 1:
                return 'medium'
            else:
                return 'low'
                
        except Exception as e:
            logger.error(f"评估风险等级失败: {e}")
            return 'medium'


# 创建全局实例
technical_service = TechnicalIndicatorService()