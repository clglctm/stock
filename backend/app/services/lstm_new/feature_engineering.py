"""LSTM 预测系统特征工程

功能:
- 技术指标计算
- 特征标准化
- 增量特征更新
- 特征选择
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """特征工程处理器

    支持:
    - 基础技术指标计算
    - 特征标准化/归一化
    - 增量特征更新
    """

    # 默认特征配置
    DEFAULT_CONFIG = {
        # 移动平均
        "ma_periods": [5, 10, 20, 60],
        # RSI
        "rsi_period": 14,
        # MACD
        "macd_fast": 12,
        "macd_slow": 26,
        "macd_signal": 9,
        # 布林带
        "boll_period": 20,
        "boll_std": 2,
        # ATR
        "atr_period": 14,
        # 成交量
        "volume_ma_period": 20,
    }

    def __init__(self, config: Optional[Dict] = None):
        """初始化特征工程

        Args:
            config: 特征配置字典，默认使用 DEFAULT_CONFIG
        """
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
        logger.info("FeatureEngineer 初始化完成")

    def compute_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算全部特征

        Args:
            df: 包含 OHLCV 数据的 DataFrame

        Returns:
            添加特征后的 DataFrame
        """
        # 复制数据，避免修改原数据
        result = df.copy()

        # 1. 移动平均线
        for period in self.config["ma_periods"]:
            result[f"ma{period}"] = result["close"].rolling(window=period).mean()

        # 2. RSI
        result = self._compute_rsi(result)

        # 3. MACD
        result = self._compute_macd(result)

        # 4. 布林带
        result = self._compute_bollinger(result)

        # 5. ATR
        result = self._compute_atr(result)

        # 6. 成交量均线
        result["volume_ma"] = result["volume"].rolling(
            window=self.config["volume_ma_period"]
        ).mean()
        result["volume_ratio"] = result["volume"] / result["volume_ma"]

        logger.debug("特征计算完成，共 %d 个特征", len(result.columns))
        return result

    def _compute_rsi(self, df: pd.DataFrame, period: Optional[int] = None) -> pd.DataFrame:
        """计算 RSI 指标

        RSI = 100 - 100 / (1 + RS)
        RS = 平均涨幅 / 平均跌幅
        """
        period = period or self.config["rsi_period"]

        delta = df["close"].diff()
        gain = delta.where(delta > 0, 0)
        loss = (-delta).where(delta < 0, 0)

        avg_gain = gain.rolling(window=period, min_periods=period).mean()
        avg_loss = loss.rolling(window=period, min_periods=period).mean()

        rs = avg_gain / avg_loss
        df["rsi"] = 100 - (100 / (1 + rs))

        return df

    def _compute_macd(
        self,
        df: pd.DataFrame,
        fast: Optional[int] = None,
        slow: Optional[int] = None,
        signal: Optional[int] = None,
    ) -> pd.DataFrame:
        """计算 MACD 指标

        MACD = EMA(fast) - EMA(slow)
        Signal = EMA(MACD, signal)
        Histogram = MACD - Signal
        """
        fast = fast or self.config["macd_fast"]
        slow = slow or self.config["macd_slow"]
        signal = signal or self.config["macd_signal"]

        ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
        ema_slow = df["close"].ewm(span=slow, adjust=False).mean()

        df["macd"] = ema_fast - ema_slow
        df["macd_signal"] = df["macd"].ewm(span=signal, adjust=False).mean()
        df["macd_hist"] = df["macd"] - df["macd_signal"]

        return df

    def _compute_bollinger(
        self,
        df: pd.DataFrame,
        period: Optional[int] = None,
        std: Optional[float] = None,
    ) -> pd.DataFrame:
        """计算布林带

        中轨 = MA(close, period)
        上轨 = 中轨 + std * std(close, period)
        下轨 = 中轨 - std * std(close, period)
        """
        period = period or self.config["boll_period"]
        std = std or self.config["boll_std"]

        df["boll_mid"] = df["close"].rolling(window=period).mean()
        rolling_std = df["close"].rolling(window=period).std()

        df["boll_upper"] = df["boll_mid"] + std * rolling_std
        df["boll_lower"] = df["boll_mid"] - std * rolling_std
        df["boll_width"] = (df["boll_upper"] - df["boll_lower"]) / df["boll_mid"]

        # 价格在布林带中的位置 (0-1)
        df["boll_position"] = (df["close"] - df["boll_lower"]) / (
            df["boll_upper"] - df["boll_lower"] + 1e-8
        )

        return df

    def _compute_atr(self, df: pd.DataFrame, period: Optional[int] = None) -> pd.DataFrame:
        """计算 ATR (平均真实波动幅度)

        TR = max(High - Low, |High - Close_prev|, |Low - Close_prev|)
        ATR = EMA(TR, period)
        """
        period = period or self.config["atr_period"]

        high = df["high"]
        low = df["low"]
        close_prev = df["close"].shift(1)

        tr1 = high - low
        tr2 = (high - close_prev).abs()
        tr3 = (low - close_prev).abs()

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        df["atr"] = tr.ewm(span=period, adjust=False).mean()

        # ATR 比率（相对于价格）
        df["atr_ratio"] = df["atr"] / df["close"]

        return df

    def normalize_features(
        self,
        df: pd.DataFrame,
        feature_cols: List[str],
        method: str = "zscore",
    ) -> pd.DataFrame:
        """特征标准化

        Args:
            df: 数据 DataFrame
            feature_cols: 需要标准化的特征列
            method: 标准化方法 ('zscore', 'minmax', 'robust')

        Returns:
            标准化后的 DataFrame
        """
        result = df.copy()

        if method == "zscore":
            # Z-Score 标准化
            for col in feature_cols:
                if col in result.columns:
                    mean = result[col].mean()
                    std = result[col].std()
                    if std > 0:
                        result[col] = (result[col] - mean) / std

        elif method == "minmax":
            # Min-Max 归一化
            for col in feature_cols:
                if col in result.columns:
                    min_val = result[col].min()
                    max_val = result[col].max()
                    if max_val > min_val:
                        result[col] = (result[col] - min_val) / (max_val - min_val)

        elif method == "robust":
            # Robust 标准化（对异常值不敏感）
            for col in feature_cols:
                if col in result.columns:
                    median = result[col].median()
                    q1 = result[col].quantile(0.25)
                    q3 = result[col].quantile(0.75)
                    iqr = q3 - q1
                    if iqr > 0:
                        result[col] = (result[col] - median) / iqr

        return result

    def select_features(
        self,
        df: pd.DataFrame,
        target_col: str = "close",
        method: str = "correlation",
        top_k: int = 10,
    ) -> List[str]:
        """特征选择

        Args:
            df: 数据 DataFrame
            target_col: 目标变量列
            method: 选择方法 ('correlation', 'variance')
            top_k: 选择的特征数量

        Returns:
            选中的特征列名列表
        """
        # 计算目标变量（未来收益率）
        target = df[target_col].shift(-1) / df[target_col] - 1

        if method == "correlation":
            # 基于相关性选择
            correlations = []
            for col in df.columns:
                if col not in [target_col, "stock_code", "trade_date", "stock_name"]:
                    corr = df[col].corr(target)
                    if not np.isnan(corr):
                        correlations.append((col, abs(corr)))

            # 按相关性排序
            correlations.sort(key=lambda x: x[1], reverse=True)
            selected = [col for col, _ in correlations[:top_k]]

        elif method == "variance":
            # 基于方差选择（去除低方差特征）
            variances = df.var(numeric_only=True).sort_values(ascending=False)
            selected = variances.head(top_k).index.tolist()

        else:
            # 默认返回所有数值特征
            selected = df.select_dtypes(include=[np.number]).columns.tolist()

        logger.info("特征选择完成：%s", selected)
        return selected

    def get_feature_names(self) -> List[str]:
        """获取所有特征名称

        Returns:
            特征名称列表
        """
        features = [
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]

        # 移动平均
        for period in self.config["ma_periods"]:
            features.append(f"ma{period}")

        # RSI
        features.append("rsi")

        # MACD
        features.extend(["macd", "macd_signal", "macd_hist"])

        # 布林带
        features.extend(["boll_upper", "boll_lower", "boll_mid", "boll_width", "boll_position"])

        # ATR
        features.extend(["atr", "atr_ratio"])

        # 成交量
        features.extend(["volume_ma", "volume_ratio"])

        return features


def create_feature_engineer(config: Optional[Dict] = None) -> FeatureEngineer:
    """创建特征工程处理器的工厂函数

    Args:
        config: 特征配置

    Returns:
        FeatureEngineer 实例
    """
    return FeatureEngineer(config)
