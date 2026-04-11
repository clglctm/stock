"""
核心特征计算器
==============

提供 KNN 预测所需的核心 20 特征：
- 基础价格特征（5 个）
- 成交量特征（3 个）
- 技术指标（8 个）
- 动量特征（4 个）

设计原则：
- 简洁高效
- 避免冗余
- 易于维护

作者：KNN 重构团队
版本：v3.0.0
创建时间：2026-04-02
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class FeatureSet:
    """特征集合"""
    # 基础价格特征
    close: Optional[pd.Series] = None
    open: Optional[pd.Series] = None
    high: Optional[pd.Series] = None
    low: Optional[pd.Series] = None
    return_1d: Optional[pd.Series] = None

    # 成交量特征
    volume: Optional[pd.Series] = None
    volume_ma5: Optional[pd.Series] = None
    volume_ratio: Optional[pd.Series] = None

    # 移动平均
    ma5: Optional[pd.Series] = None
    ma10: Optional[pd.Series] = None
    ma20: Optional[pd.Series] = None
    ma60: Optional[pd.Series] = None

    # 技术指标
    rsi: Optional[pd.Series] = None
    macd: Optional[pd.Series] = None
    macd_hist: Optional[pd.Series] = None
    kdj_k: Optional[pd.Series] = None
    kdj_d: Optional[pd.Series] = None
    boll_upper: Optional[pd.Series] = None
    boll_lower: Optional[pd.Series] = None
    atr: Optional[pd.Series] = None

    # 动量特征
    momentum_5: Optional[pd.Series] = None
    momentum_10: Optional[pd.Series] = None
    roc_5: Optional[pd.Series] = None
    roc_10: Optional[pd.Series] = None

    def to_dataframe(self) -> pd.DataFrame:
        """转换为 DataFrame"""
        data = {}
        for field_name in self.__dataclass_fields__:
            value = getattr(self, field_name)
            if value is not None:
                data[field_name] = value
        return pd.DataFrame(data)

    def get_feature_names(self) -> List[str]:
        """获取特征名称列表"""
        names = []
        for field_name in self.__dataclass_fields__:
            if getattr(self, field_name) is not None:
                names.append(field_name)
        return names


class CoreFeatureCalculator:
    """核心特征计算器"""

    def __init__(self):
        """初始化"""
        logger.debug("CoreFeatureCalculator 初始化完成")

    def calculate_all(
        self,
        df: pd.DataFrame,
        include_all: bool = True,
        fill_nan: bool = True,
        fill_method: str = 'ffill'
    ) -> FeatureSet:
        """
        计算所有核心特征

        Args:
            df: 输入 DataFrame，需包含：
                - trade_date: 交易日期
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - close: 收盘价
                - volume: 成交量
            include_all: 是否包含所有特征
            fill_nan: 是否填充 NaN 值
            fill_method: NaN 填充方法
                - 'ffill': 前向填充 + 后向填充（可能导致前 60 行数据污染）
                - 'interpolate': 线性插值 + 后向填充
                - 'dropna': 直接丢弃包含 NaN 的行（推荐，避免数据污染）

        Returns:
            FeatureSet 对象
        """
        try:
            # 确保数据按日期排序
            df = df.sort_values('trade_date').reset_index(drop=True)

            # 将 Decimal 类型转换为 float，避免运算错误
            for col in ['close', 'open', 'high', 'low', 'volume']:
                if col in df.columns:
                    df[col] = df[col].astype(float)

            feature_set = FeatureSet()

            # 1. 基础价格特征
            feature_set.close = df['close']
            feature_set.open = df['open']
            feature_set.high = df['high']
            feature_set.low = df['low']
            feature_set.return_1d = df['close'].pct_change()

            # 2. 成交量特征
            feature_set.volume = df['volume']
            feature_set.volume_ma5 = df['volume'].rolling(5).mean()
            feature_set.volume_ratio = df['volume'] / feature_set.volume_ma5

            # 3. 移动平均
            feature_set.ma5 = df['close'].rolling(5).mean()
            feature_set.ma10 = df['close'].rolling(10).mean()
            feature_set.ma20 = df['close'].rolling(20).mean()
            feature_set.ma60 = df['close'].rolling(60).mean()

            if include_all:
                # 4. 技术指标
                feature_set.rsi = self._calculate_rsi(df['close'])
                macd_tuple = self._calculate_macd(df['close'])
                feature_set.macd = macd_tuple[0]
                feature_set.macd_hist = macd_tuple[2]
                kdj_tuple = self._calculate_kdj(df['high'], df['low'], df['close'])
                feature_set.kdj_k = kdj_tuple[0]
                feature_set.kdj_d = kdj_tuple[1]
                boll_tuple = self._calculate_boll(df['close'])
                feature_set.boll_upper = boll_tuple[0]
                feature_set.boll_lower = boll_tuple[1]
                feature_set.atr = self._calculate_atr(df['high'], df['low'], df['close'])

                # 5. 动量特征
                feature_set.momentum_5 = self._calculate_momentum(df['close'], 5)
                feature_set.momentum_10 = self._calculate_momentum(df['close'], 10)
                feature_set.roc_5 = self._calculate_roc(df['close'], 5)
                feature_set.roc_10 = self._calculate_roc(df['close'], 10)

            # NaN 处理
            if fill_nan:
                feature_set = self._fill_feature_nans(feature_set, method=fill_method)

            logger.debug(f"核心特征计算完成，共{len(feature_set.get_feature_names())}个特征")
            return feature_set

        except Exception as e:
            logger.error(f"核心特征计算失败：{e}")
            raise

    def _fill_feature_nans(self, feature_set: FeatureSet, method: str = 'ffill') -> FeatureSet:
        """
        填充特征集中的 NaN 值

        Args:
            feature_set: FeatureSet 对象
            method: 填充方法
                - 'ffill': 前向填充 + 后向填充（可能导致前 60 行数据污染）
                - 'interpolate': 线性插值 + 后向填充
                - 'dropna': 直接丢弃包含 NaN 的行（推荐，避免数据污染）

        Returns:
            填充后的 FeatureSet
        """
        # 转换为 DataFrame 方便批量处理
        df = feature_set.to_dataframe()

        if df.empty:
            return feature_set

        # 应用填充方法
        if method == 'ffill':
            df = df.ffill()
            # 对于开头的 NaN（前向填充无法处理的），使用第一个有效值填充
            df = df.bfill()
        elif method == 'interpolate':
            df = df.interpolate(method='linear')
            df = df.bfill()  # 处理开头的 NaN
        elif method == 'dropna':
            # 【修复方案】直接丢弃包含 NaN 的行，避免数据污染
            # 这是最安全的做法，虽然会损失前 60 行数据，但保证了数据真实性
            df = df.dropna()
        else:
            # 默认前向填充
            df = df.ffill().bfill()

        # 将填充后的数据写回 FeatureSet
        for col in df.columns:
            if hasattr(feature_set, col):
                setattr(feature_set, col, df[col])

        return feature_set

    def _calculate_rsi(self, close: pd.Series, period: int = 14) -> pd.Series:
        """计算 RSI"""
        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / (loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_macd(
        self,
        close: pd.Series,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9
    ) -> tuple:
        """计算 MACD"""
        exp1 = close.ewm(span=fast, adjust=False).mean()
        exp2 = close.ewm(span=slow, adjust=False).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=signal, adjust=False).mean()
        hist = macd - signal_line
        return macd, signal_line, hist

    def _calculate_kdj(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        n: int = 9,
        m1: int = 3,
        m2: int = 3
    ) -> tuple:
        """计算 KDJ"""
        low_n = low.rolling(n).min()
        high_n = high.rolling(n).max()
        rsv = (close - low_n) / (high_n - low_n + 1e-10) * 100
        k = rsv.ewm(span=m1, adjust=False).mean()
        d = k.ewm(span=m2, adjust=False).mean()
        j = 3 * k - 2 * d
        return k, d, j

    def _calculate_boll(
        self,
        close: pd.Series,
        period: int = 20,
        num_std: float = 2.0
    ) -> tuple:
        """计算布林带"""
        middle = close.rolling(period).mean()
        std = close.rolling(period).std()
        upper = middle + num_std * std
        lower = middle - num_std * std
        return upper, lower

    def _calculate_atr(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        """计算 ATR"""
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        return atr

    def _calculate_momentum(self, close: pd.Series, period: int) -> pd.Series:
        """计算动量"""
        return close - close.shift(period)

    def _calculate_roc(self, close: pd.Series, period: int) -> pd.Series:
        """计算变化率 (Rate of Change)"""
        return (close - close.shift(period)) / (close.shift(period) + 1e-10) * 100

    def get_min_required_rows(self) -> int:
        """获取计算所需最小行数"""
        return 60  # MA60 需要 60 行

    def validate_input(self, df: pd.DataFrame) -> bool:
        """验证输入数据"""
        required_cols = ['trade_date', 'open', 'high', 'low', 'close', 'volume']
        missing = [col for col in required_cols if col not in df.columns]
        if missing:
            logger.error(f"缺少必要列：{missing}")
            return False

        if len(df) < self.get_min_required_rows():
            logger.error(f"数据行数不足：{len(df)} < {self.get_min_required_rows()}")
            return False

        return True
