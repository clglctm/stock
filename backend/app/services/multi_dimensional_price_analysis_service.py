"""
多维价格分析服务
====================

提供多维价格分析的核心功能：
- 动态支撑阻力位识别（Pivot Point改进算法）
- 市场周期检测（小波变换方法）
- 价格形态识别系统

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

import logging
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from sqlalchemy import text
from scipy import signal as scipy_signal
from app.models.stock import StockKlineData
import math

logger = logging.getLogger(__name__)


def clean_nan_values(obj: Any) -> Any:
    """
    递归清理字典、列表中的 NaN 值，替换为 None 或 0
    
    Args:
        obj: 要清理的对象（可以是 dict, list, float, int 等）
        
    Returns:
        清理后的对象
    """
    if isinstance(obj, dict):
        return {k: clean_nan_values(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_nan_values(item) for item in obj]
    elif isinstance(obj, (float, np.floating)):
        if math.isnan(obj) or np.isnan(obj) or not math.isfinite(obj):
            return None
        return float(obj)
    elif isinstance(obj, (int, np.integer)):
        return int(obj)
    elif isinstance(obj, np.ndarray):
        # 处理 numpy 数组
        cleaned = []
        for item in obj:
            if isinstance(item, (float, np.floating)):
                if math.isnan(item) or np.isnan(item) or not math.isfinite(item):
                    cleaned.append(None)
                else:
                    cleaned.append(float(item))
            else:
                cleaned.append(clean_nan_values(item))
        return cleaned
    else:
        return obj


class DynamicPivotPointCalculator:
    """动态支撑阻力位计算器"""
    
    def __init__(self):
        """初始化计算器"""
        self.hp_lambda = 1600  # HP滤波lambda参数（日线数据）
        logger.info("动态支撑阻力位计算器初始化完成")
    
    def calculate(
        self,
        kline_data: List[Dict[str, Any]],
        vwap_window: int = 20,
        alpha_window: int = 20
    ) -> Dict[str, Any]:
        """
        计算动态支撑阻力位
        
        Args:
            kline_data: K线数据列表
            vwap_window: VWAP计算窗口
            alpha_window: Alpha计算窗口
            
        Returns:
            Dict[str, Any]: 支撑阻力位分析结果
        """
        try:
            if len(kline_data) < max(vwap_window, alpha_window, 20):
                raise Exception(f"数据量不足，至少需要{max(vwap_window, alpha_window, 20)}条数据")
            
            # 转换为DataFrame
            df = pd.DataFrame(kline_data)
            
            # 计算VWAP
            vwap = self.calculate_vwap(df, vwap_window)
            df['vwap'] = vwap
            
            # HP滤波
            close_prices = df['close_price'].values
            trend, cycle = self.hp_filter(close_prices)
            df['trend'] = trend
            df['cycle'] = cycle
            
            # 计算Alpha因子
            alpha_values = self.calculate_alpha(df, alpha_window)
            df['alpha'] = alpha_values
            
            # 计算ADXR（用于市场状态判断）
            adxr = self.calculate_adxr(df, period=14)
            df['adxr'] = adxr
            
            # 检测市场状态
            market_regime = self.detect_market_regime(df)
            df['market_regime'] = market_regime
            
            # 计算动态支撑阻力位
            pivot_levels = []
            for i in range(len(df)):
                if i < alpha_window:
                    continue
                
                high = df.iloc[i]['high_price']
                low = df.iloc[i]['low_price']
                close = df.iloc[i]['close_price']
                volume = df.iloc[i]['volume']
                alpha = df.iloc[i]['alpha']
                
                pivot_result = self.dynamic_pivot(high, low, close, volume, alpha)
                pivot_result['trade_date'] = df.iloc[i]['trade_date']
                pivot_result['market_regime'] = df.iloc[i]['market_regime']
                pivot_levels.append(pivot_result)
            
            # 获取当前支撑阻力位
            current_pivot = pivot_levels[-1] if pivot_levels else None
            
            # 获取当前市场状态
            current_regime = market_regime.iloc[-1] if len(market_regime) > 0 else 'ranging'
            
            result = {
                'stock_code': kline_data[0].get('stock_code', '') if kline_data else '',
                'period': 'daily',
                'start_date': kline_data[0]['trade_date'] if kline_data else '',
                'end_date': kline_data[-1]['trade_date'] if kline_data else '',
                'levels': pivot_levels,
                'current_pivot': current_pivot,
                'market_regime': current_regime if isinstance(current_regime, str) else str(current_regime),
                'total_levels': len(pivot_levels)
            }
            return clean_nan_values(result)
            
        except Exception as e:
            logger.error(f"计算动态支撑阻力位失败: {e}", exc_info=True)
            raise
    
    def calculate_vwap(self, df: pd.DataFrame, window: int = 20) -> pd.Series:
        """
        计算成交量加权价格（VWAP）
        
        Args:
            df: K线数据DataFrame
            window: 计算窗口
            
        Returns:
            pd.Series: VWAP值
        """
        try:
            # VWAP = Σ(Price × Volume) / Σ(Volume)
            typical_price = (df['high_price'] + df['low_price'] + df['close_price']) / 3
            vwap = (typical_price * df['volume']).rolling(window=window).sum() / df['volume'].rolling(window=window).sum()
            return vwap.fillna(method='bfill').fillna(method='ffill')
        except Exception as e:
            logger.error(f"计算VWAP失败: {e}")
            raise
    
    def hp_filter(self, data: np.ndarray) -> tuple:
        """
        Hodrick-Prescott滤波分离趋势与波动
        
        Args:
            data: 价格数据数组
            
        Returns:
            tuple: (趋势, 波动)
        """
        try:
            # 使用scipy的HP滤波实现
            # 注意：scipy没有直接的HP滤波，我们需要自己实现或使用statsmodels
            # 这里使用简化的移动平均作为趋势，残差作为波动
            # 实际应用中应该使用statsmodels.tsa.filters.hpfilter
            
            # 临时实现：使用移动平均作为趋势
            from scipy.ndimage import uniform_filter1d
            trend = uniform_filter1d(data.astype(float), size=20, mode='nearest')
            cycle = data.astype(float) - trend
            
            return trend, cycle
            
        except Exception as e:
            logger.error(f"HP滤波失败: {e}")
            # 降级方案：使用简单移动平均
            trend = pd.Series(data).rolling(window=20, center=True).mean().fillna(method='bfill').fillna(method='ffill').values
            cycle = data - trend
            return trend, cycle
    
    def calculate_alpha(self, df: pd.DataFrame, window: int = 20) -> pd.Series:
        """
        计算成交量波动率因子Alpha
        
        Alpha = std(volume[-window:]) / mean(volume[-window:])
        
        Args:
            df: K线数据DataFrame
            window: 计算窗口
            
        Returns:
            pd.Series: Alpha值
        """
        try:
            volume = df['volume'].values
            alpha_values = []
            
            for i in range(len(volume)):
                if i < window:
                    alpha_values.append(0.0)
                else:
                    vol_window = volume[i-window:i]
                    vol_mean = np.mean(vol_window)
                    if vol_mean > 0 and not (np.isnan(vol_mean) or not np.isfinite(vol_mean)):
                        vol_std = np.std(vol_window)
                        if not (np.isnan(vol_std) or not np.isfinite(vol_std)):
                            alpha = vol_std / vol_mean
                            # 确保 alpha 是有效值
                            if np.isnan(alpha) or not np.isfinite(alpha):
                                alpha = 0.0
                        else:
                            alpha = 0.0
                    else:
                        alpha = 0.0
                    alpha_values.append(alpha)
            
            return pd.Series(alpha_values, index=df.index)
            
        except Exception as e:
            logger.error(f"计算Alpha失败: {e}")
            raise
    
    def dynamic_pivot(
        self,
        high: float,
        low: float,
        close: float,
        volume: float,
        alpha: float
    ) -> Dict[str, float]:
        """
        动态权重调整算法计算支撑阻力位
        
        Args:
            high: 最高价
            low: 最低价
            close: 收盘价
            volume: 成交量
            alpha: 成交量波动率因子
            
        Returns:
            Dict[str, float]: 支撑阻力位数据
        """
        try:
            # 基准点计算
            base = (high + low + 2 * close) / 4 * (1 + alpha / 10)
            
            # 价格范围
            price_range = high - low
            
            # 动态通道计算
            res1 = base + price_range * 0.382 * (1 + alpha)
            res2 = base + price_range * 0.618 * (1 + alpha * 0.75)
            sup1 = base - price_range * 0.382 * (1 - alpha)
            sup2 = base - price_range * 0.618 * (1 - alpha * 0.75)
            
            # 确保所有值都是有效的浮点数
            result = {
                'pivot_base': float(base) if not (np.isnan(base) or not np.isfinite(base)) else 0.0,
                'resistance_1': float(res1) if not (np.isnan(res1) or not np.isfinite(res1)) else 0.0,
                'resistance_2': float(res2) if not (np.isnan(res2) or not np.isfinite(res2)) else 0.0,
                'support_1': float(sup1) if not (np.isnan(sup1) or not np.isfinite(sup1)) else 0.0,
                'support_2': float(sup2) if not (np.isnan(sup2) or not np.isfinite(sup2)) else 0.0,
                'alpha_factor': float(alpha) if not (np.isnan(alpha) or not np.isfinite(alpha)) else 0.0
            }
            return clean_nan_values(result)
            
        except Exception as e:
            logger.error(f"计算动态Pivot失败: {e}")
            raise
    
    def calculate_adxr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        计算ADXR指标（用于市场状态判断）
        
        ADXR = (ADX + ADX[period]) / 2
        
        Args:
            df: K线数据DataFrame
            period: 计算周期
            
        Returns:
            pd.Series: ADXR值
        """
        try:
            # 计算ADX
            high = df['high_price']
            low = df['low_price']
            close = df['close_price']
            
            # True Range
            tr1 = high - low
            tr2 = np.abs(high - close.shift(1))
            tr3 = np.abs(low - close.shift(1))
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            
            # Directional Movement
            plus_dm = high - high.shift(1)
            minus_dm = low.shift(1) - low
            
            plus_dm[plus_dm < 0] = 0
            plus_dm[(plus_dm < minus_dm)] = 0
            minus_dm[minus_dm < 0] = 0
            minus_dm[(minus_dm < plus_dm)] = 0
            
            # Smooth
            atr = tr.rolling(window=period, min_periods=1).mean()
            plus_di = 100 * (plus_dm.rolling(window=period, min_periods=1).mean() / atr)
            minus_di = 100 * (minus_dm.rolling(window=period, min_periods=1).mean() / atr)
            
            # DX and ADX
            dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)
            adx = dx.rolling(window=period, min_periods=1).mean()
            
            # ADXR = (ADX + ADX[period]) / 2
            adxr = (adx + adx.shift(period)) / 2
            
            return adxr.fillna(method='bfill').fillna(method='ffill')
            
        except Exception as e:
            logger.error(f"计算ADXR失败: {e}")
            raise
    
    def detect_market_regime(self, df: pd.DataFrame) -> pd.Series:
        """
        检测市场状态（震荡/趋势市）
        
        通过ADXR指标判断：
        - ADXR > 25: 趋势市 (trending)
        - ADXR < 20: 震荡市 (ranging)
        
        Args:
            df: 包含ADXR的DataFrame
            
        Returns:
            pd.Series: 市场状态序列
        """
        try:
            adxr = df['adxr']
            regime = pd.Series(['ranging'] * len(adxr), index=df.index)
            regime[adxr > 25] = 'trending'
            regime[adxr < 20] = 'ranging'
            return regime
            
        except Exception as e:
            logger.error(f"检测市场状态失败: {e}")
            # 降级方案：返回默认值
            return pd.Series(['ranging'] * len(df), index=df.index)


class WaveletCycleDetector:
    """小波周期检测器"""
    
    def __init__(self):
        """初始化检测器"""
        logger.info("小波周期检测器初始化完成")
    
    def detect(
        self,
        kline_data: List[Dict[str, Any]],
        min_scale: int = 1,
        max_scale: int = 128,
        significance_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        检测市场周期
        
        Args:
            kline_data: K线数据列表
            min_scale: 最小尺度
            max_scale: 最大尺度
            significance_threshold: 显著性阈值
            
        Returns:
            Dict[str, Any]: 周期检测结果
        """
        try:
            if len(kline_data) < 100:
                raise Exception("数据量不足，至少需要100条数据")
            
            # 提取收盘价数据
            close_prices = np.array([item['close_price'] for item in kline_data])
            dates = [item['trade_date'] for item in kline_data]
            
            # 生成尺度序列
            scales = np.arange(min_scale, max_scale + 1)
            
            # 执行连续小波变换
            coefs = self.continuous_wavelet_transform(close_prices, scales)
            
            # 计算小波功率
            power = self.calculate_wavelet_power(coefs)
            
            # 检测显著周期
            significant_cycles = self.detect_significant_cycles(
                power, scales, significance_threshold
            )
            
            # 分析周期稳定性
            for cycle in significant_cycles:
                cycle['cycle_stability'] = self.analyze_cycle_stability(
                    power, cycle['cycle_scale'], dates
                )
            
            # 找到主导周期（功率最大的周期）
            dominant_cycle = None
            if significant_cycles:
                dominant_cycle = max(significant_cycles, key=lambda x: x['cycle_power'])
            
            result = {
                'stock_code': kline_data[0].get('stock_code', '') if kline_data else '',
                'period': 'daily',
                'start_date': dates[0] if dates else '',
                'end_date': dates[-1] if dates else '',
                'cycles': significant_cycles,
                'dominant_cycle': dominant_cycle,
                'wavelet_power_matrix': power.tolist() if power is not None else None,
                'total_cycles': len(significant_cycles)
            }
            return clean_nan_values(result)
            
        except Exception as e:
            logger.error(f"检测小波周期失败: {e}", exc_info=True)
            raise
    
    def mexican_hat_wavelet(self, t: np.ndarray, scale: float) -> np.ndarray:
        """
        Mexican Hat小波基函数
        
        Args:
            t: 时间数组
            scale: 尺度参数
            
        Returns:
            np.ndarray: 小波函数值
        """
        try:
            # Mexican Hat小波: (1 - t^2) * exp(-t^2/2)
            t_normalized = t / scale
            wavelet = (1 - t_normalized**2) * np.exp(-t_normalized**2 / 2)
            return wavelet
            
        except Exception as e:
            logger.error(f"计算Mexican Hat小波失败: {e}")
            raise
    
    def continuous_wavelet_transform(
        self,
        data: np.ndarray,
        scales: np.ndarray
    ) -> np.ndarray:
        """
        执行连续小波变换（CWT）
        
        Args:
            data: 价格数据数组
            scales: 尺度数组
            
        Returns:
            np.ndarray: 小波系数矩阵
        """
        try:
            # 使用PyWavelets库进行小波变换
            import pywt
            
            # 由于PyWavelets不直接支持Mexican Hat，我们使用Morlet小波作为近似
            # 或者使用自定义实现
            # 这里使用Morlet小波（'cmor'）作为替代
            coefs, frequencies = pywt.cwt(
                data,
                scales,
                'cmor1.5-1.0',  # Complex Morlet小波，近似Mexican Hat
                sampling_period=1.0
            )
            
            return coefs
            
        except ImportError:
            logger.warning("PyWavelets未安装，使用简化的小波变换实现")
            # 降级方案：使用简化的移动平均作为周期检测
            return self._simplified_wavelet_transform(data, scales)
        except Exception as e:
            logger.error(f"连续小波变换失败: {e}")
            raise
    
    def _simplified_wavelet_transform(
        self,
        data: np.ndarray,
        scales: np.ndarray
    ) -> np.ndarray:
        """
        简化的 wavelet 变换实现（降级方案）
        
        Args:
            data: 价格数据
            scales: 尺度数组
            
        Returns:
            np.ndarray: 系数矩阵
        """
        try:
            n = len(data)
            m = len(scales)
            coefs = np.zeros((m, n), dtype=complex)
            
            for i, scale in enumerate(scales):
                # 使用不同周期的移动平均作为简化实现
                window = int(scale)
                if window > 0 and window < n:
                    ma = pd.Series(data).rolling(window=window, center=True).mean().values
                    coefs[i, :] = data - ma
            
            return coefs
            
        except Exception as e:
            logger.error(f"简化小波变换失败: {e}")
            raise
    
    def calculate_wavelet_power(self, coefs: np.ndarray) -> np.ndarray:
        """
        计算小波功率
        
        power = |coefs|^2
        
        Args:
            coefs: 小波系数矩阵
            
        Returns:
            np.ndarray: 功率矩阵
        """
        try:
            power = np.abs(coefs) ** 2
            # 清理 NaN 和无穷大值
            power = np.nan_to_num(power, nan=0.0, posinf=0.0, neginf=0.0)
            return power
            
        except Exception as e:
            logger.error(f"计算小波功率失败: {e}")
            raise
    
    def detect_significant_cycles(
        self,
        power: np.ndarray,
        scales: np.ndarray,
        threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        检测显著周期
        
        Args:
            power: 小波功率矩阵
            scales: 尺度数组
            threshold: 显著性阈值
            
        Returns:
            List[Dict[str, Any]]: 显著周期列表
        """
        try:
            # 计算全局平均功率（处理 NaN）
            power_clean = np.nan_to_num(power, nan=0.0, posinf=0.0, neginf=0.0)
            global_power = np.mean(power_clean, axis=1)
            global_power = np.nan_to_num(global_power, nan=0.0, posinf=0.0, neginf=0.0)
            
            # 归一化功率
            max_power = np.max(global_power) if len(global_power) > 0 else 1.0
            if max_power > 0 and np.isfinite(max_power):
                normalized_power = global_power / max_power
                normalized_power = np.nan_to_num(normalized_power, nan=0.0, posinf=0.0, neginf=0.0)
            else:
                normalized_power = np.zeros_like(global_power)
            
            # 找到超过阈值的周期
            significant_indices = np.where(normalized_power >= threshold)[0]
            
            cycles = []
            for idx in significant_indices:
                scale = scales[idx] if idx < len(scales) else 0
                cycle_power = float(global_power[idx])
                significance = float(normalized_power[idx])
                
                # 估算周期天数（简化：scale * 2）
                cycle_period_days = int(scale * 2)
                
                # 确保所有值都是有效的
                cycle_power_clean = cycle_power if not (np.isnan(cycle_power) or not np.isfinite(cycle_power)) else 0.0
                significance_clean = significance if not (np.isnan(significance) or not np.isfinite(significance)) else 0.0
                scale_clean = float(scale) if not (np.isnan(scale) or not np.isfinite(scale)) else 0.0
                
                cycles.append({
                    'cycle_period_days': max(1, cycle_period_days),  # 确保至少为1
                    'cycle_scale': scale_clean,
                    'cycle_power': cycle_power_clean,
                    'cycle_significance': significance_clean,
                    'cycle_stability': 0.0  # 将在后续计算
                })
            
            # 按功率排序
            cycles.sort(key=lambda x: x['cycle_power'], reverse=True)
            
            return cycles
            
        except Exception as e:
            logger.error(f"检测显著周期失败: {e}")
            raise
    
    def analyze_cycle_stability(
        self,
        power: np.ndarray,
        scale: float,
        dates: List[str]
    ) -> float:
        """
        分析周期稳定性
        
        当波动幅度超过30%时标记为暂态周期
        
        Args:
            power: 小波功率矩阵
            scale: 周期尺度
            dates: 日期列表
            
        Returns:
            float: 稳定性值（0-1）
        """
        try:
            # 找到对应尺度的功率序列
            scale_idx = int(scale) - 1
            if scale_idx < 0 or scale_idx >= power.shape[0]:
                return 0.5
            
            power_series = power[scale_idx, :]
            # 清理 NaN 值
            power_series = np.nan_to_num(power_series, nan=0.0, posinf=0.0, neginf=0.0)
            
            # 计算功率的变异系数
            power_mean = np.mean(power_series)
            if power_mean > 0 and np.isfinite(power_mean):
                power_std = np.std(power_series)
                if np.isfinite(power_std) and power_std > 0:
                    cv = power_std / power_mean
                    if not np.isfinite(cv):
                        cv = 1.0
                else:
                    cv = 1.0
            else:
                cv = 1.0
            
            # 稳定性 = 1 - min(cv / 0.3, 1.0)
            # 当cv > 0.3时，稳定性降低
            stability = max(0.0, 1.0 - min(cv / 0.3, 1.0))
            
            # 确保返回值是有效的
            if np.isnan(stability) or not np.isfinite(stability):
                stability = 0.5
            
            return float(stability)
            
        except Exception as e:
            logger.error(f"分析周期稳定性失败: {e}")
            return 0.5


class PricePatternRecognizer:
    """价格形态识别器"""
    
    def __init__(self):
        """初始化识别器"""
        logger.info("价格形态识别器初始化完成")
    
    def recognize(
        self,
        kline_data: List[Dict[str, Any]],
        pattern_types: Optional[List[str]] = None,
        confidence_threshold: float = 0.85
    ) -> Dict[str, Any]:
        """
        识别价格形态
        
        此方法将在后续阶段实现
        
        Args:
            kline_data: K线数据列表
            pattern_types: 要识别的形态类型列表
            confidence_threshold: 置信度阈值
            
        Returns:
            Dict[str, Any]: 形态识别结果
        """
        # TODO: 阶段4实现
        raise NotImplementedError("价格形态识别功能待实现")


class MultiDimensionalPriceAnalysisService:
    """多维价格分析服务"""
    
    def __init__(self, db: Session):
        """
        初始化服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
        logger.info("多维价格分析服务初始化完成")
    
    def get_kline_data(
        self, 
        stock_code: str, 
        period: str = "daily",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        从stock_kline_data表获取K线数据
        
        Args:
            stock_code: 股票代码
            period: 数据周期（daily, weekly, monthly等）
            start_date: 开始日期（YYYY-MM-DD），默认2年前
            end_date: 结束日期（YYYY-MM-DD），默认今天
            
        Returns:
            List[Dict[str, Any]]: K线数据列表，按日期升序排列
        """
        try:
            # 设置默认日期范围（2年数据）
            if not end_date:
                end_date = datetime.now().date()
            else:
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if not start_date:
                start_date = end_date - timedelta(days=2*365)  # 2年前
            else:
                if isinstance(start_date, str):
                    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            
            logger.info(f"获取K线数据: {stock_code}, 周期: {period}, 日期范围: {start_date} 到 {end_date}")
            
            # 查询K线数据
            klines = self.db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == period,
                StockKlineData.trade_date >= start_date,
                StockKlineData.trade_date <= end_date
            ).order_by(
                StockKlineData.trade_date.asc()
            ).all()
            
            if not klines:
                raise Exception(f"未找到股票{stock_code}在{start_date}到{end_date}期间的{period}周期K线数据")
            
            logger.info(f"查询到{len(klines)}条K线数据")
            
            # 转换为字典列表
            kline_data = []
            for k in klines:
                # 验证数据有效性
                if not k.close_price or k.close_price <= 0:
                    continue
                
                kline_data.append({
                    'trade_date': k.trade_date.strftime('%Y-%m-%d') if isinstance(k.trade_date, date) else k.trade_date,
                    'open_price': float(k.open_price) if k.open_price else float(k.close_price),
                    'close_price': float(k.close_price),
                    'high_price': float(k.high_price) if k.high_price else float(k.close_price),
                    'low_price': float(k.low_price) if k.low_price else float(k.close_price),
                    'volume': int(k.volume) if k.volume else 0,
                    'turnover': float(k.turnover) if k.turnover else 0.0
                })
            
            # 检查数据量是否足够（至少需要500个交易日，约2年）
            if len(kline_data) < 500:
                logger.warning(f"数据量不足: 只有{len(kline_data)}条数据，建议至少500条（2年）")
            
            logger.info(f"成功获取{len(kline_data)}条有效K线数据")
            return kline_data
            
        except Exception as e:
            logger.error(f"获取K线数据失败: {e}", exc_info=True)
            raise
    
    def calculate_dynamic_pivot_points(
        self, 
        kline_data: List[Dict[str, Any]],
        vwap_window: int = 20,
        alpha_window: int = 20
    ) -> Dict[str, Any]:
        """
        计算动态支撑阻力位（Pivot Point改进算法）
        
        Args:
            kline_data: K线数据列表
            vwap_window: VWAP计算窗口
            alpha_window: Alpha计算窗口
            
        Returns:
            Dict[str, Any]: 支撑阻力位分析结果
        """
        try:
            calculator = DynamicPivotPointCalculator()
            return calculator.calculate(kline_data, vwap_window, alpha_window)
        except Exception as e:
            logger.error(f"计算动态支撑阻力位失败: {e}", exc_info=True)
            raise
    
    def calculate_wavelet_cycles(
        self,
        kline_data: List[Dict[str, Any]],
        min_scale: int = 1,
        max_scale: int = 128,
        significance_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        计算市场周期检测（小波变换方法）
        
        Args:
            kline_data: K线数据列表
            min_scale: 最小尺度
            max_scale: 最大尺度
            significance_threshold: 显著性阈值
            
        Returns:
            Dict[str, Any]: 周期检测结果
        """
        try:
            detector = WaveletCycleDetector()
            return detector.detect(kline_data, min_scale, max_scale, significance_threshold)
        except Exception as e:
            logger.error(f"计算小波周期检测失败: {e}", exc_info=True)
            raise
    
    def recognize_price_patterns(
        self,
        kline_data: List[Dict[str, Any]],
        pattern_types: Optional[List[str]] = None,
        confidence_threshold: float = 0.85
    ) -> Dict[str, Any]:
        """
        识别价格形态
        
        Args:
            kline_data: K线数据列表
            pattern_types: 要识别的形态类型列表
            confidence_threshold: 置信度阈值
            
        Returns:
            Dict[str, Any]: 形态识别结果
        """
        try:
            recognizer = PricePatternRecognizer()
            return recognizer.recognize(kline_data, pattern_types, confidence_threshold)
        except Exception as e:
            logger.error(f"识别价格形态失败: {e}", exc_info=True)
            raise
    
    def analyze_all_dimensions(
        self,
        stock_code: str,
        period: str = "daily",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        include_pivot_points: bool = True,
        include_cycles: bool = True,
        include_patterns: bool = True,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        综合分析所有维度
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期
            include_pivot_points: 是否包含支撑阻力位分析
            include_cycles: 是否包含周期检测
            include_patterns: 是否包含形态识别
            use_cache: 是否使用缓存
            
        Returns:
            Dict[str, Any]: 综合分析结果
        """
        import time
        start_time = time.time()
        
        try:
            # 检查缓存
            if use_cache:
                cached_result = self.get_cached_result(stock_code, period)
                if cached_result:
                    logger.info(f"使用缓存结果: {stock_code}")
                    return cached_result
            
            # 获取K线数据
            kline_data = self.get_kline_data(stock_code, period, start_date, end_date)
            
            if not kline_data:
                raise Exception(f"无法获取股票{stock_code}的K线数据")
            
            # 并行计算三个模块
            pivot_result = None
            cycle_result = None
            pattern_result = None
            
            if include_pivot_points:
                try:
                    pivot_result = self.calculate_dynamic_pivot_points(kline_data)
                    logger.info(f"支撑阻力位分析完成: {stock_code}")
                except Exception as e:
                    logger.error(f"支撑阻力位分析失败: {e}")
            
            if include_cycles:
                try:
                    cycle_result = self.calculate_wavelet_cycles(kline_data)
                    logger.info(f"周期检测完成: {stock_code}")
                except Exception as e:
                    logger.error(f"周期检测失败: {e}")
            
            if include_patterns:
                try:
                    pattern_result = self.recognize_price_patterns(kline_data)
                    logger.info(f"形态识别完成: {stock_code}")
                except Exception as e:
                    logger.error(f"形态识别失败: {e}")
            
            # 生成交易决策建议
            trading_decision = None
            try:
                trading_decision = self.generate_trading_recommendation(
                    kline_data=kline_data,
                    pivot_result=pivot_result,
                    cycle_result=cycle_result
                )
            except Exception as e:
                logger.error(f"生成交易决策失败: {e}")

            # 构建综合结果
            analysis_time = time.time() - start_time
            result = {
                'success': True,
                'message': '多维价格分析完成',
                'stock_code': stock_code,
                'period': period,
                'start_date': kline_data[0]['trade_date'] if kline_data else '',
                'end_date': kline_data[-1]['trade_date'] if kline_data else '',
                'pivot_points': pivot_result,
                'wavelet_cycles': cycle_result,
                'patterns': pattern_result,
                'trading_decision': trading_decision,
                'analysis_time': analysis_time,
                'timestamp': datetime.now().isoformat()
            }
            
            # 清理所有 NaN 值
            result = clean_nan_values(result)
            
            # 缓存结果
            if use_cache:
                try:
                    self.cache_analysis_result(stock_code, result, period)
                except Exception as e:
                    logger.warning(f"缓存结果失败: {e}")
            
            return result
            
        except Exception as e:
            logger.error(f"综合分析失败: {e}", exc_info=True)
            raise
    
    def cache_analysis_result(
        self,
        stock_code: str,
        result: Dict[str, Any],
        period: str = "daily",
        ttl: int = 3600
    ) -> None:
        """
        缓存分析结果
        
        Args:
            stock_code: 股票代码
            result: 分析结果
            period: 数据周期
            ttl: 缓存过期时间（秒），默认1小时
        """
        try:
            from app.core.cache_manager import CacheManager
            cache_manager = CacheManager()
            
            # 生成缓存键
            cache_key = f"md_analysis:{stock_code}:{period}"
            
            # 缓存结果（1小时过期）
            cache_manager.set(cache_key, result, ttl=ttl, cache_type='memory')
            logger.info(f"缓存分析结果: {stock_code}, 周期: {period}")
            
        except Exception as e:
            logger.warning(f"缓存分析结果失败: {e}")
            # 不抛出异常，允许继续执行
    
    def get_cached_result(
        self,
        stock_code: str,
        period: str = "daily"
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存的分析结果
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            
        Returns:
            Optional[Dict[str, Any]]: 缓存的结果，如果不存在则返回None
        """
        try:
            from app.core.cache_manager import CacheManager
            cache_manager = CacheManager()
            
            # 生成缓存键
            cache_key = f"md_analysis:{stock_code}:{period}"
            
            # 获取缓存
            cached_result = cache_manager.get(cache_key, cache_type='memory')
            if cached_result:
                logger.info(f"从缓存获取分析结果: {stock_code}, 周期: {period}")
                return cached_result
            
            return None
            
        except Exception as e:
            logger.warning(f"获取缓存结果失败: {e}")
            return None

    def generate_trading_recommendation(
        self,
        kline_data: List[Dict[str, Any]],
        pivot_result: Optional[Dict[str, Any]],
        cycle_result: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        基于上一交易日收盘价、支撑阻力与周期信息生成固定算法的交易建议
        """
        if not kline_data:
            return self._default_trading_decision("缺少K线数据")

        last_bar = kline_data[-1]
        last_close = float(last_bar.get('close_price') or 0.0)
        if last_close <= 0:
            return self._default_trading_decision("缺少有效收盘价")

        current_pivot = (pivot_result or {}).get('current_pivot')

        def _safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
            try:
                if value is None:
                    return default
                val = float(value)
                if math.isnan(val) or not math.isfinite(val):
                    return default
                return val
            except Exception:
                return default

        resistance_1 = _safe_float(current_pivot.get('resistance_1') if current_pivot else None)
        resistance_2 = _safe_float(current_pivot.get('resistance_2') if current_pivot else None)
        support_1 = _safe_float(current_pivot.get('support_1') if current_pivot else None)
        support_2 = _safe_float(current_pivot.get('support_2') if current_pivot else None)
        alpha_factor = _safe_float(current_pivot.get('alpha_factor') if current_pivot else None, 0.0)
        market_regime = (pivot_result or {}).get('market_regime', 'ranging')

        # 止损：优先S2，其次S1，最后 5% 固定
        stop_loss = support_2 or (support_1 * 0.985 if support_1 else last_close * 0.95)
        stop_loss = max(stop_loss, last_close * 0.85)
        stop_loss = round(stop_loss, 2)

        risk_buffer = max(last_close - stop_loss, last_close * 0.02)
        target_primary = last_close + risk_buffer * 1.8
        target_secondary = last_close + risk_buffer * 2.6

        if resistance_1:
            target_primary = max(target_primary, resistance_1)
        if resistance_2:
            target_secondary = max(target_secondary, resistance_2)

        target_primary = round(target_primary, 2)
        target_secondary = round(target_secondary, 2)

        dominant_cycle = (cycle_result or {}).get('dominant_cycle') if cycle_result else None
        cycle_stability = _safe_float((dominant_cycle or {}).get('cycle_stability'), 0.6) or 0.6
        cycle_significance = _safe_float((dominant_cycle or {}).get('cycle_significance'), 0.6) or 0.6

        risk_score = 0.0
        if alpha_factor and alpha_factor > 1.0:
            risk_score += 0.4
        if alpha_factor and alpha_factor > 1.4:
            risk_score += 0.3
        if market_regime != 'trending':
            risk_score += 0.3
        if cycle_stability < 0.5:
            risk_score += 0.4
        if cycle_significance < 0.5:
            risk_score += 0.3

        if risk_score < 0.5:
            risk_level = 'low'
        elif risk_score < 1.1:
            risk_level = 'medium'
        else:
            risk_level = 'high'

        decision_summary = []
        decision_summary.append(f"上一交易日收盘价 {last_close:.2f} 元，市场状态 {('趋势' if market_regime == 'trending' else '震荡')}")
        if support_1 and support_2:
            decision_summary.append(f"短期支撑区 {support_2:.2f} ~ {support_1:.2f} 元")
        if resistance_1 and resistance_2:
            decision_summary.append(f"阻力区 {resistance_1:.2f} ~ {resistance_2:.2f} 元")
        if dominant_cycle:
            decision_summary.append(
                f"主导周期 {int(dominant_cycle.get('cycle_period_days', 0))} 天，稳定性 {cycle_stability*100:.0f}%，显著性 {cycle_significance*100:.0f}%"
            )

        risk_warnings = []
        if risk_level == 'high':
            risk_warnings.append("风险偏高，建议控制仓位并严格执行止损。")
        if alpha_factor and alpha_factor > 1.5:
            risk_warnings.append("成交量波动剧烈，需警惕放量冲高回落。")

        action_script = (
            f"参考 {last_close:.2f} 元为基准，在 {max(last_close*0.99, stop_loss*1.02):.2f}-{(last_close*1.01):.2f} 元范围分批建仓；"
            f"若跌破 {stop_loss:.2f} 元立即止损，目标价第一档 {target_primary:.2f} 元，第二档 {target_secondary:.2f} 元，"
            "分段兑现收益。"
        )

        rationale_lines = [
            f"- 入场价采用上一交易日收盘价 **{last_close:.2f}** 元，当前判断为{'趋势' if market_regime == 'trending' else '震荡'}市。",
            f"- 支撑带围绕 {support_2:.2f}~{support_1:.2f} 元，若跌破则视为止损信号。" if support_1 and support_2 else "- 支撑位暂不可得，采取固定 5% 止损。",
            f"- 阻力位参考 {resistance_1:.2f}/{resistance_2:.2f} 元，目标价与之对齐。" if resistance_1 and resistance_2 else "- 目标价按收益风险比推导。",
            f"- 周期稳定性 {cycle_stability*100:.0f}% ，显著性 {cycle_significance*100:.0f}% ，用于判断延续概率。",
            f"- 固定收益风险比约 **{(target_primary - last_close)/max(risk_buffer,1e-6):.2f}:1**，风险等级 **{risk_level.upper()}**。"
        ]

        visual_context = {
            'latest_close': last_close,
            'support_zone': [support_2, support_1] if support_1 and support_2 else None,
            'resistance_zone': [resistance_1, resistance_2] if resistance_1 and resistance_2 else None,
            'market_regime': market_regime,
            'volatility_factor': alpha_factor
        }

        return clean_nan_values({
            'entry_price': last_close,
            'target_price_primary': target_primary,
            'target_price_secondary': target_secondary,
            'stop_loss_price': stop_loss,
            'risk_level': risk_level,
            'reward_risk_ratio': round((target_primary - last_close) / max(risk_buffer, 1e-6), 2),
            'decision_summary': decision_summary,
            'action_script': action_script,
            'risk_warnings': risk_warnings,
            'rationale_markdown': "\n".join(rationale_lines),
            'visual_context': visual_context
        })

    def _default_trading_decision(self, reason: str) -> Dict[str, Any]:
        return {
            'entry_price': None,
            'target_price_primary': None,
            'target_price_secondary': None,
            'stop_loss_price': None,
            'risk_level': 'high',
            'reward_risk_ratio': None,
            'decision_summary': [reason],
            'action_script': '暂无可执行方案，请稍后重试。',
            'risk_warnings': ['数据不足，建议暂时观望'],
            'rationale_markdown': f"- {reason}",
            'visual_context': None
        }

