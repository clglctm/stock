"""
高级技术指标特征提取器

提供高级技术指标和形态识别特征：
- ATR（真实波幅）: 衡量波动性
- ADX（平均方向指数）: 衡量趋势强度
- CCI（商品通道指数）: 识别超买超卖
- 威廉指标: 动量震荡指标
- OBV（能量潮）: 成交量动能
"""

import numpy as np
import pandas as pd
from typing import Optional


class AdvancedTechnicalFeatures:
    """高级技术指标特征提取器"""

    def __init__(self, atr_period: int = 14, adx_period: int = 14, cci_period: int = 20):
        """
        初始化特征提取器

        Args:
            atr_period: ATR周期
            adx_period: ADX周期
            cci_period: CCI周期
        """
        self.atr_period = atr_period
        self.adx_period = adx_period
        self.cci_period = cci_period

    def atr(self, df: pd.DataFrame) -> pd.Series:
        """
        计算真实波幅（ATR）

        ATR衡量市场波动性，不受跳空和缺口影响。

        Args:
            df: 包含high, low, close列的DataFrame

        Returns:
            ATR序列
        """
        high = df['high']
        low = df['low']
        close = df['close']

        # 计算真实范围
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # 计算ATR（使用RMA）
        atr = tr.rolling(window=self.atr_period).mean()

        return atr

    def adx(self, df: pd.DataFrame) -> tuple:
        """
        计算平均方向指数（ADX）

        ADX用于衡量趋势强度：
        - ADX > 25: 强趋势
        - ADX < 20: 弱趋势或震荡

        Args:
            df: 包含high, low, close列的DataFrame

        Returns:
            (ADX, +DI, -DI)
        """
        high = df['high']
        low = df['low']
        close = df['close']

        # 计算方向移动
        plus_dm = high.diff()
        minus_dm = -low.diff()

        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0

        # 计算真实范围
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # 平滑处理
        atr = tr.rolling(window=self.adx_period).mean()
        plus_di = 100 * (plus_dm.rolling(window=self.adx_period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(window=self.adx_period).mean() / atr)

        # 计算DX和ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=self.adx_period).mean()

        return adx, plus_di, minus_di

    def cci(self, df: pd.DataFrame) -> pd.Series:
        """
        计算商品通道指数（CCI）

        CCI用于识别超买超卖：
        - CCI > 100: 超买
        - CCI < -100: 超卖

        Args:
            df: 包含high, low, close列的DataFrame

        Returns:
            CCI序列
        """
        high = df['high']
        low = df['low']
        close = df['close']

        # 计算典型价格
        tp = (high + low + close) / 3

        # 计算移动平均
        sma = tp.rolling(window=self.cci_period).mean()

        # 计算平均绝对偏差
        mad = tp.rolling(window=self.cci_period).apply(
            lambda x: np.mean(np.abs(x - np.mean(x)))
        )

        # 计算CCI
        cci = (tp - sma) / (0.015 * mad)

        return cci

    def williams_r(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        计算威廉指标

        威廉指标是动量震荡指标：
        - WR > -20: 超买
        - WR < -80: 超卖

        Args:
            df: 包含high, low, close列的DataFrame
            period: 周期

        Returns:
            威廉指标序列
        """
        high = df['high'].rolling(window=period).max()
        low = df['low'].rolling(window=period).min()

        wr = -100 * (high - df['close']) / (high - low)

        return wr

    def obv(self, df: pd.DataFrame) -> pd.Series:
        """
        计算能量潮（OBV）

        OBV通过累计成交量动能来预测价格趋势。

        Args:
            df: 包含close和volume列的DataFrame

        Returns:
            OBV序列
        """
        close = df['close']
        volume = df['volume']

        # 计算OBV
        obv = (np.sign(close.diff()) * volume).fillna(0).cumsum()

        return obv

    def money_flow_index(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        计算资金流量指数（MFI）

        MFI结合价格和成交量，衡量买卖压力。

        Args:
            df: 包含high, low, close, volume列的DataFrame
            period: 周期

        Returns:
            MFI序列
        """
        high = df['high']
        low = df['low']
        close = df['close']
        volume = df['volume']

        # 计算典型价格
        tp = (high + low + close) / 3

        # 计算资金流量
        mf = tp * volume

        # 判断正负流量
        positive_mf = mf.where(tp > tp.shift(1), 0)
        negative_mf = mf.where(tp < tp.shift(1), 0)

        # 计算资金流量比率
        positive_flow = positive_mf.rolling(window=period).sum()
        negative_flow = negative_mf.rolling(window=period).sum()

        mfi = 100 - (100 / (1 + positive_flow / (negative_flow + 1e-10)))

        return mfi

    def extract_all(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        提取所有高级技术指标特征

        Args:
            df: 包含OHLCV数据的DataFrame

        Returns:
            包含所有特征的新DataFrame
        """
        result_df = df.copy()

        # ATR
        result_df['atr'] = self.atr(df)
        result_df['atr_ratio'] = result_df['atr'] / result_df['close']

        # ADX
        adx, plus_di, minus_di = self.adx(df)
        result_df['adx'] = adx
        result_df['plus_di'] = plus_di
        result_df['minus_di'] = minus_di
        result_df['di_diff'] = plus_di - minus_di

        # CCI
        result_df['cci'] = self.cci(df)
        result_df['cci_normalized'] = result_df['cci'] / 100

        # Williams %R
        result_df['williams_r'] = self.williams_r(df)
        result_df['williams_r_abs'] = abs(result_df['williams_r'])

        # OBV
        result_df['obv'] = self.obv(df)
        result_df['obv_ma'] = result_df['obv'].rolling(window=20).mean()
        result_df['obv_ratio'] = result_df['obv'] / result_df['obv_ma']

        # MFI
        result_df['mfi'] = self.money_flow_index(df)
        result_df['mfi_signal'] = np.where(
            result_df['mfi'] > 80, 1,
            np.where(result_df['mfi'] < 20, -1, 0)
        )

        # 组合信号
        result_df['trend_strength'] = np.where(
            result_df['adx'] > 25, 1,
            np.where(result_df['adx'] < 20, -1, 0)
        )

        return result_df


def create_advanced_technical_features(
    atr_period: int = 14,
    adx_period: int = 14,
    cci_period: int = 20
) -> AdvancedTechnicalFeatures:
    """
    工厂函数：创建高级技术指标特征提取器

    Args:
        atr_period: ATR周期
        adx_period: ADX周期
        cci_period: CCI周期

    Returns:
        AdvancedTechnicalFeatures实例
    """
    return AdvancedTechnicalFeatures(atr_period, adx_period, cci_period)
