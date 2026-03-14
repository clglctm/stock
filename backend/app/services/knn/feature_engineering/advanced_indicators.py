"""
高级技术指标计算模块
=====================

实现14个高级技术指标，用于KNN预测的特征工程：
- ADX: Average Directional Index (趋势强度)
- Stochastic Oscillator: 随机震荡指标
- Williams %R: 威廉指标
- ATR: Average True Range (真实波幅)
- OBV: On-Balance Volume (能量潮)
- VPT: Volume Price Trend (量价趋势)
- CCI: Commodity Channel Index (顺势指标)
- MFI: Money Flow Index (资金流量指标)
- TRIX: Triple Exponential Average (三重指数平滑)
- DMA: Different of Moving Average (平行线差)
- DMI: Directional Movement Index (动向指标)
- BRAR: Sentiment Indicator (情绪指标)
- CR: Energy Indicator (能量指标)
- VR: Volume Ratio (成交量变异率)

作者: KNN增强团队
版本: v1.0
创建时间: 2025-10-12
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class AdvancedIndicatorCalculator:
    """高级技术指标计算器"""
    
    def __init__(self):
        """初始化高级指标计算器"""
        self.indicator_config = {
            'adx_period': 14,
            'stoch_k_period': 14,
            'stoch_d_period': 3,
            'williams_period': 14,
            'atr_period': 14,
            'cci_period': 20,
            'mfi_period': 14,
            'trix_period': 12,
            'dma_short': 10,
            'dma_long': 50,
            'brar_period': 26,
            'cr_period': 26,
            'vr_period': 26
        }
        logger.info("高级技术指标计算器初始化完成")
    
    def calculate_adx(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        计算ADX (Average Directional Index) 平均趋向指标
        
        ADX衡量趋势的强度，值在0-100之间
        - ADX > 25: 强趋势
        - ADX < 20: 弱趋势或震荡
        
        Args:
            df: 包含high, low, close的DataFrame
            period: 计算周期，默认14
            
        Returns:
            添加了adx, +di, -di列的DataFrame
        """
        try:
            high = df['high']
            low = df['low']
            close = df['close']
            
            # 计算True Range
            tr1 = high - low
            tr2 = np.abs(high - close.shift(1))
            tr3 = np.abs(low - close.shift(1))
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            
            # 计算方向移动
            plus_dm = high - high.shift(1)
            minus_dm = low.shift(1) - low
            
            # 只保留正方向移动
            plus_dm[plus_dm < 0] = 0
            plus_dm[(plus_dm < minus_dm)] = 0
            
            minus_dm[minus_dm < 0] = 0
            minus_dm[(minus_dm < plus_dm)] = 0
            
            # 平滑处理
            atr = tr.rolling(window=period, min_periods=1).mean()
            plus_di = 100 * (plus_dm.rolling(window=period, min_periods=1).mean() / atr)
            minus_di = 100 * (minus_dm.rolling(window=period, min_periods=1).mean() / atr)
            
            # 计算DX和ADX
            dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)
            adx = dx.rolling(window=period, min_periods=1).mean()
            
            df['adx'] = adx
            df['plus_di'] = plus_di
            df['minus_di'] = minus_di
            
            logger.debug(f"ADX指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算ADX指标失败: {e}")
            raise
    
    def calculate_stochastic(self, df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> pd.DataFrame:
        """
        计算Stochastic Oscillator 随机震荡指标
        
        衡量价格在一定周期内的相对位置
        - K值 > 80: 超买
        - K值 < 20: 超卖
        
        Args:
            df: 包含high, low, close的DataFrame
            k_period: K值计算周期
            d_period: D值(K值的移动平均)周期
            
        Returns:
            添加了stoch_k, stoch_d列的DataFrame
        """
        try:
            low_min = df['low'].rolling(window=k_period, min_periods=1).min()
            high_max = df['high'].rolling(window=k_period, min_periods=1).max()
            
            # 计算%K，避免除0错误
            stoch_k_arr = np.where((high_max - low_min).abs() > 1e-10,
                                   100 * (df['close'] - low_min) / (high_max - low_min + 1e-10),
                                   50)
            # 确保为Series以便后续rolling
            stoch_k = pd.Series(stoch_k_arr, index=df.index, name='stoch_k')
            
            # 计算%D (K的移动平均)
            stoch_d = stoch_k.rolling(window=d_period, min_periods=1).mean()
            
            df['stoch_k'] = stoch_k
            df['stoch_d'] = stoch_d
            df['stoch_diff'] = stoch_k - stoch_d  # K和D的差值
            
            logger.debug(f"Stochastic指标计算完成，K周期={k_period}, D周期={d_period}")
            return df
            
        except Exception as e:
            logger.error(f"计算Stochastic指标失败: {e}")
            raise
    
    def calculate_williams_r(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        计算Williams %R 威廉指标
        
        与Stochastic相似但计算方式相反
        - %R > -20: 超买
        - %R < -80: 超卖
        
        Args:
            df: 包含high, low, close的DataFrame
            period: 计算周期
            
        Returns:
            添加了williams_r列的DataFrame
        """
        try:
            highest_high = df['high'].rolling(window=period, min_periods=1).max()
            lowest_low = df['low'].rolling(window=period, min_periods=1).min()
            
            # 避免除0错误
            williams_r = np.where(highest_high - lowest_low != 0,
                                -100 * (highest_high - df['close']) / (highest_high - lowest_low + 1e-10),
                                -50)
            
            df['williams_r'] = williams_r
            
            logger.debug(f"Williams %R指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算Williams %R指标失败: {e}")
            raise
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        计算ATR (Average True Range) 真实波幅
        
        衡量市场波动性
        - ATR高: 波动大
        - ATR低: 波动小
        
        Args:
            df: 包含high, low, close的DataFrame
            period: 计算周期
            
        Returns:
            添加了atr, atr_percent列的DataFrame
        """
        try:
            high = df['high']
            low = df['low']
            close = df['close']
            
            tr1 = high - low
            tr2 = np.abs(high - close.shift(1))
            tr3 = np.abs(low - close.shift(1))
            
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(window=period, min_periods=1).mean()
            
            # ATR百分比（相对于收盘价）
            atr_percent = 100 * atr / close
            
            df['atr'] = atr
            df['atr_percent'] = atr_percent
            
            logger.debug(f"ATR指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算ATR指标失败: {e}")
            raise
    
    def calculate_obv(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算OBV (On-Balance Volume) 能量潮指标
        
        累积成交量指标，用于确认价格趋势
        - OBV上升 + 价格上升: 趋势强劲
        - OBV下降 + 价格上升: 可能反转
        
        Args:
            df: 包含close, volume的DataFrame
            
        Returns:
            添加了obv, obv_ma列的DataFrame
        """
        try:
            obv = (np.sign(df['close'].diff()) * df['volume']).fillna(0).cumsum()
            obv_ma = obv.rolling(window=20, min_periods=1).mean()
            
            df['obv'] = obv
            df['obv_ma'] = obv_ma
            df['obv_diff'] = obv - obv_ma
            
            logger.debug("OBV指标计算完成")
            return df
            
        except Exception as e:
            logger.error(f"计算OBV指标失败: {e}")
            raise
    
    def calculate_vpt(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算VPT (Volume Price Trend) 量价趋势指标
        
        结合价格变化和成交量
        
        Args:
            df: 包含close, volume的DataFrame
            
        Returns:
            添加了vpt列的DataFrame
        """
        try:
            price_change_percent = df['close'].pct_change()
            vpt = (price_change_percent * df['volume']).cumsum()
            vpt_ma = vpt.rolling(window=20, min_periods=1).mean()
            
            df['vpt'] = vpt
            df['vpt_ma'] = vpt_ma
            
            logger.debug("VPT指标计算完成")
            return df
            
        except Exception as e:
            logger.error(f"计算VPT指标失败: {e}")
            raise
    
    def calculate_cci(self, df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
        """
        计算CCI (Commodity Channel Index) 顺势指标
        
        衡量价格偏离统计平均值的程度
        - CCI > 100: 超买
        - CCI < -100: 超卖
        
        Args:
            df: 包含high, low, close的DataFrame
            period: 计算周期
            
        Returns:
            添加了cci列的DataFrame
        """
        try:
            tp = (df['high'] + df['low'] + df['close']) / 3  # Typical Price
            tp_ma = tp.rolling(window=period, min_periods=1).mean()
            mad = tp.rolling(window=period, min_periods=1).apply(lambda x: np.abs(x - x.mean()).mean())
            
            # 避免除0错误，当mad为0时返回0
            cci = np.where(mad != 0, (tp - tp_ma) / (0.015 * mad + 1e-10), 0)
            
            df['cci'] = cci
            
            logger.debug(f"CCI指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算CCI指标失败: {e}")
            raise
    
    def calculate_mfi(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        计算MFI (Money Flow Index) 资金流量指标
        
        结合价格和成交量的动量指标
        - MFI > 80: 超买
        - MFI < 20: 超卖
        
        Args:
            df: 包含high, low, close, volume的DataFrame
            period: 计算周期
            
        Returns:
            添加了mfi列的DataFrame
        """
        try:
            tp = (df['high'] + df['low'] + df['close']) / 3
            mf = tp * df['volume']
            
            # 区分正负资金流
            mf_sign = np.sign(tp.diff())
            mf_positive = mf.where(mf_sign > 0, 0).rolling(window=period, min_periods=1).sum()
            mf_negative = mf.where(mf_sign < 0, 0).rolling(window=period, min_periods=1).sum()
            
            # 避免除0错误，当mf_negative为0时返回50（中性值）
            mfr = mf_positive / (mf_negative.abs() + 1e-10)
            mfi = np.where(mf_negative.abs() > 1e-10, 100 - (100 / (1 + mfr)), 50)
            
            df['mfi'] = mfi
            
            logger.debug(f"MFI指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算MFI指标失败: {e}")
            raise
    
    def calculate_trix(self, df: pd.DataFrame, period: int = 12) -> pd.DataFrame:
        """
        计算TRIX (Triple Exponential Average) 三重指数平滑指标
        
        过滤短期波动，识别长期趋势
        
        Args:
            df: 包含close的DataFrame
            period: EMA周期
            
        Returns:
            添加了trix, trix_signal列的DataFrame
        """
        try:
            ema1 = df['close'].ewm(span=period, adjust=False).mean()
            ema2 = ema1.ewm(span=period, adjust=False).mean()
            ema3 = ema2.ewm(span=period, adjust=False).mean()
            
            trix = 100 * ema3.pct_change()
            trix_signal = trix.ewm(span=9, adjust=False).mean()
            
            df['trix'] = trix
            df['trix_signal'] = trix_signal
            df['trix_diff'] = trix - trix_signal
            
            logger.debug(f"TRIX指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算TRIX指标失败: {e}")
            raise
    
    def calculate_dma(self, df: pd.DataFrame, short: int = 10, long: int = 50) -> pd.DataFrame:
        """
        计算DMA (Different of Moving Average) 平行线差指标
        
        两条移动平均线的差值
        
        Args:
            df: 包含close的DataFrame
            short: 短期MA周期
            long: 长期MA周期
            
        Returns:
            添加了dma, ama列的DataFrame
        """
        try:
            ma_short = df['close'].rolling(window=short, min_periods=1).mean()
            ma_long = df['close'].rolling(window=long, min_periods=1).mean()
            
            dma = ma_short - ma_long
            ama = dma.rolling(window=10, min_periods=10).mean()  # DMA的移动平均
            
            df['dma'] = dma
            df['ama'] = ama
            df['dma_diff'] = dma - ama
            
            logger.debug(f"DMA指标计算完成，短期={short}, 长期={long}")
            return df
            
        except Exception as e:
            logger.error(f"计算DMA指标失败: {e}")
            raise
    
    def calculate_brar(self, df: pd.DataFrame, period: int = 26) -> pd.DataFrame:
        """
        计算BRAR 情绪指标
        
        BR: 买卖意愿指标
        AR: 人气指标
        
        Args:
            df: 包含open, high, low, close的DataFrame
            period: 计算周期
            
        Returns:
            添加了br, ar列的DataFrame
        """
        try:
            # AR计算
            ar_high = (df['high'] - df['open']).rolling(window=period, min_periods=1).sum()
            ar_low = (df['open'] - df['low']).rolling(window=period, min_periods=1).sum()
            ar = 100 * ar_high / ar_low
            
            # BR计算  
            br_high = (df['high'] - df['close'].shift(1)).rolling(window=period, min_periods=1).sum()
            br_low = (df['close'].shift(1) - df['low']).rolling(window=period, min_periods=1).sum()
            br = 100 * br_high / br_low
            
            df['ar'] = ar
            df['br'] = br
            df['br_ar_ratio'] = br / ar
            
            logger.debug(f"BRAR指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算BRAR指标失败: {e}")
            raise
    
    def calculate_cr(self, df: pd.DataFrame, period: int = 26) -> pd.DataFrame:
        """
        计算CR (Energy Indicator) 能量指标
        
        衡量市场能量和人气
        
        Args:
            df: 包含high, low, close的DataFrame
            period: 计算周期
            
        Returns:
            添加了cr列的DataFrame
        """
        try:
            mid = (df['high'] + df['low'] + df['close']) / 3
            
            cr_high = (df['high'] - mid.shift(1)).rolling(window=period, min_periods=1).sum()
            cr_low = (mid.shift(1) - df['low']).rolling(window=period, min_periods=1).sum()
            
            # 避免除0错误，当cr_low为0时返回0
            cr = np.where(cr_low != 0, 100 * cr_high / (cr_low + 1e-10), 0)
            
            df['cr'] = cr
            
            logger.debug(f"CR指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算CR指标失败: {e}")
            raise
    
    def calculate_vr(self, df: pd.DataFrame, period: int = 26) -> pd.DataFrame:
        """
        计算VR (Volume Ratio) 成交量变异率
        
        分析成交量的变化
        - VR > 350: 过热
        - VR < 70: 低迷
        
        Args:
            df: 包含close, volume的DataFrame
            period: 计算周期
            
        Returns:
            添加了vr列的DataFrame
        """
        try:
            price_change = df['close'].diff()
            
            vol_up = df['volume'].where(price_change > 0, 0).rolling(window=period, min_periods=1).sum()
            vol_down = df['volume'].where(price_change < 0, 0).rolling(window=period, min_periods=1).sum()
            vol_flat = df['volume'].where(price_change == 0, 0).rolling(window=period, min_periods=1).sum()
            
            # 避免除0错误
            denominator = vol_down + 0.5 * vol_flat
            vr = np.where(denominator > 1e-10, 100 * (vol_up + 0.5 * vol_flat) / (denominator + 1e-10), 100)
            
            df['vr'] = vr
            
            logger.debug(f"VR指标计算完成，周期={period}")
            return df
            
        except Exception as e:
            logger.error(f"计算VR指标失败: {e}")
            raise
    
    def calculate_all_advanced_indicators(self, df: pd.DataFrame, config: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        计算所有高级技术指标
        
        Args:
            df: 包含OHLCV数据的DataFrame
            config: 可选的配置字典，覆盖默认参数
            
        Returns:
            添加了所有高级指标的DataFrame
        """
        try:
            if config is None:
                config = self.indicator_config
            
            logger.info("开始计算所有高级技术指标...")
            
            # 计算所有指标
            df = self.calculate_adx(df, config.get('adx_period', 14))
            df = self.calculate_stochastic(df, config.get('stoch_k_period', 14), config.get('stoch_d_period', 3))
            df = self.calculate_williams_r(df, config.get('williams_period', 14))
            df = self.calculate_atr(df, config.get('atr_period', 14))
            df = self.calculate_obv(df)
            df = self.calculate_vpt(df)
            df = self.calculate_cci(df, config.get('cci_period', 20))
            df = self.calculate_mfi(df, config.get('mfi_period', 14))
            df = self.calculate_trix(df, config.get('trix_period', 12))
            df = self.calculate_dma(df, config.get('dma_short', 10), config.get('dma_long', 50))
            df = self.calculate_brar(df, config.get('brar_period', 26))
            df = self.calculate_cr(df, config.get('cr_period', 26))
            df = self.calculate_vr(df, config.get('vr_period', 26))
            
            logger.info("所有高级技术指标计算完成")
            return df
            
        except Exception as e:
            logger.error(f"计算高级技术指标失败: {e}")
            raise


# 全局实例
advanced_indicator_calculator = AdvancedIndicatorCalculator()

