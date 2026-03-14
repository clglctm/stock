"""
市场微观结构特征提取器

提供基于市场微观结构的特征，这些特征对于
高频交易和短期预测特别有效。
"""

import numpy as np
import pandas as pd
from typing import Dict, List


class MarketMicrostructureFeatures:
    """市场微观结构特征提取器"""

    def __init__(self, window: int = 20):
        """
        初始化特征提取器

        Args:
            window: 滚动窗口大小
        """
        self.window = window

    def price_impact(self, df: pd.DataFrame) -> pd.Series:
        """
        计算价格冲击

        价格冲击衡量交易对价格的影响。

        Args:
            df: 包含close和volume列的DataFrame

        Returns:
            价格冲击序列
        """
        close = df['close']
        volume = df['volume']

        # 计算VWAP（简化版）
        vwap = (close * volume).rolling(window=self.window).sum() / volume.rolling(window=self.window).sum()

        # 计算价格冲击
        price_impact = (close - vwap) / vwap

        return price_impact

    def order_flow_imbalance(self, df: pd.DataFrame) -> pd.Series:
        """
        计算订单流不平衡

        简化版本，使用价格变化方向作为代理。

        Args:
            df: 包含close列的DataFrame

        Returns:
            订单流不平衡序列
        """
        close = df['close']
        volume = df['volume']

        # 价格变化方向
        direction = np.sign(close.diff())

        # 订单流不平衡
        ofi = direction * volume / volume.rolling(window=self.window).mean()

        return ofi.fillna(0)

    def spread(self, df: pd.DataFrame) -> pd.Series:
        """
        计算买卖价差（简化版）

        使用高低价差作为价差的代理。

        Args:
            df: 包含high和low列的DataFrame

        Returns:
            价差序列
        """
        high = df['high']
        low = df['low']

        spread = (high - low) / ((high + low) / 2)

        return spread

    def volume_profile(self, df: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
        """
        计算成交量分布特征

        Args:
            df: 包含close和volume列的DataFrame
            bins: 价格区间数量

        Returns:
            包含分布特征的DataFrame
        """
        close = df['close']
        volume = df['volume']

        # 价格区间
        price_bins = pd.qcut(close, q=bins, labels=False, duplicates='drop')

        # 成交量分布
        volume_distribution = df.groupby(price_bins)['volume'].sum()

        # 计算分布特征
        total_volume = volume_distribution.sum()
        volume_weights = volume_distribution / total_volume

        features = {
            'volume_concentration': np.sum(volume_weights ** 2),  # HHI
            'volume_entropy': -np.sum(volume_weights * np.log(volume_weights + 1e-10)),
            'volume_skewness': volume_distribution.skew() if len(volume_distribution) > 2 else 0
        }

        return pd.DataFrame([features])

    def volatility_regime(self, df: pd.DataFrame, short_window: int = 5, long_window: int = 20) -> pd.Series:
        """
        识别波动率状态

        Args:
            df: 包含close列的DataFrame
            short_window: 短期窗口
            long_window: 长期窗口

        Returns:
            波动率状态序列 (1: 高波动, 0: 正常, -1: 低波动)
        """
        close = df['close']
        returns = close.pct_change()

        # 计算波动率
        short_vol = returns.rolling(window=short_window).std() * np.sqrt(252)
        long_vol = returns.rolling(window=long_window).std() * np.sqrt(252)

        # 波动率比率
        vol_ratio = short_vol / long_vol

        # 波动率状态
        regime = pd.Series(0, index=df.index)
        regime[vol_ratio > 1.5] = 1   # 高波动
        regime[vol_ratio < 0.5] = -1  # 低波动

        return regime.fillna(0)

    def liquidity_metrics(self, df: pd.DataFrame) -> Dict[str, pd.Series]:
        """
        计算流动性指标

        Args:
            df: 包含OHLCV数据的DataFrame

        Returns:
            流动性指标字典
        """
        high = df['high']
        low = df['low']
        close = df['close']
        volume = df['volume']

        # Amihud非流动性指标
        abs_return = abs(close.pct_change())
        amihud = abs_return / volume
        amihud_rolling = amihud.rolling(window=self.window).mean()

        # Kyle's lambda (价格冲击)
        price_change = close.diff()
        kyle_lambda = abs(price_change) / volume
        kyle_lambda_rolling = kyle_lambda.rolling(window=self.window).mean()

        # 买卖价差代理
        spread_proxy = (high - low) / close
        spread_rolling = spread_proxy.rolling(window=self.window).mean()

        return {
            'amihud_illiquidity': amihud_rolling.fillna(0),
            'kyle_lambda': kyle_lambda_rolling.fillna(0),
            'spread_proxy': spread_rolling.fillna(0)
        }

    def extract_all(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        提取所有市场微观结构特征

        Args:
            df: 包含OHLCV数据的DataFrame

        Returns:
            包含所有特征的新DataFrame
        """
        result_df = df.copy()

        if len(df) < self.window + 5:
            return result_df

        # 价格冲击
        result_df['price_impact'] = self.price_impact(df)

        # 订单流不平衡
        result_df['order_flow_imbalance'] = self.order_flow_imbalance(df)

        # 价差
        result_df['spread_proxy'] = self.spread(df)

        # 波动率状态
        result_df['volatility_regime'] = self.volatility_regime(df)

        # 流动性指标
        liquidity_metrics = self.liquidity_metrics(df)
        for key, series in liquidity_metrics.items():
            result_df[key] = series

        return result_df


def create_market_microstructure_features(window: int = 20) -> MarketMicrostructureFeatures:
    """
    工厂函数：创建市场微观结构特征提取器

    Args:
        window: 滚动窗口大小

    Returns:
        MarketMicrostructureFeatures实例
    """
    return MarketMicrostructureFeatures(window=window)
