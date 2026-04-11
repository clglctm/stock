"""LSTM 预测系统特征工程

功能:
- 技术指标计算
- 特征标准化
- 增量特征更新
- 特征选择
"""

import logging
import hashlib
import json
import time
from typing import Dict, List, Optional, Tuple
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class FeatureCache:
    """特征缓存管理器（Phase1 性能优化）

    功能:
    - 基于数据哈希的缓存键生成
    - 文件级缓存存储 (Parquet 格式)
    - TTL 过期控制
    """

    def __init__(self, cache_dir: str = "/tmp/lstm_feature_cache", ttl_hours: int = 24):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = ttl_hours * 3600
        self._stats = {"hits": 0, "misses": 0, "writes": 0}
        logger.info(f"FeatureCache 初始化完成：{cache_dir}, TTL={ttl_hours}h")

    def _compute_hash(self, df: pd.DataFrame) -> str:
        """计算数据哈希值作为缓存键"""
        # 使用关键列计算哈希 (避免索引差异)
        key_cols = ['open_price', 'high_price', 'low_price', 'close_price', 'volume']
        available_cols = [c for c in key_cols if c in df.columns]
        if not available_cols:
            available_cols = df.columns[:5].tolist()
        data_sample = df[available_cols].tail(300).to_csv(index=False).encode('utf-8')
        return hashlib.md5(data_sample).hexdigest()

    def _get_cache_path(self, stock_code: str, data_hash: str) -> Path:
        """获取缓存文件路径"""
        return self.cache_dir / f"{stock_code}_{data_hash}.parquet"

    def get(self, stock_code: str, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """从缓存获取特征数据"""
        if not hasattr(self, 'enabled') or not self.enabled:
            return None

        data_hash = self._compute_hash(df)
        cache_path = self._get_cache_path(stock_code, data_hash)

        if cache_path.exists():
            # 检查 TTL
            age = time.time() - cache_path.stat().st_mtime
            if age < self.ttl_seconds:
                try:
                    cached = pd.read_parquet(cache_path)
                    self._stats["hits"] += 1
                    logger.debug(f"缓存命中：{stock_code} (age={age/3600:.1f}h)")
                    return cached
                except Exception as e:
                    logger.warning(f"读取缓存失败：{e}")

        self._stats["misses"] += 1
        return None

    def set(self, stock_code: str, features_df: pd.DataFrame) -> None:
        """保存特征到缓存"""
        if not hasattr(self, 'enabled') or not self.enabled:
            return

        # 清理旧缓存（同一股票）
        old_files = list(self.cache_dir.glob(f"{stock_code}_*.parquet"))
        for old_file in old_files:
            try:
                old_file.unlink()
            except Exception:
                pass

        # 保存新缓存 (使用 parquet 格式)
        data_hash = self._compute_hash(features_df)
        cache_path = self._get_cache_path(stock_code, data_hash)
        try:
            features_df.to_parquet(cache_path, index=False)
            self._stats["writes"] += 1
            logger.debug(f"缓存写入：{stock_code}")
        except Exception as e:
            logger.warning(f"写入缓存失败：{e}")

    def clear(self, stock_code: Optional[str] = None) -> int:
        """清理缓存"""
        if stock_code:
            files = list(self.cache_dir.glob(f"{stock_code}_*.parquet"))
        else:
            files = list(self.cache_dir.glob("*.parquet"))

        for f in files:
            f.unlink()

        logger.info(f"清理缓存：{len(files)} 文件")
        return len(files)

    def get_stats(self) -> Dict:
        """获取缓存统计"""
        total = self._stats["hits"] + self._stats["misses"]
        hit_rate = self._stats["hits"] / total * 100 if total > 0 else 0
        return {
            **self._stats,
            "total": total,
            "hit_rate": f"{hit_rate:.1f}%"
        }

    def disable(self):
        """禁用缓存"""
        self.enabled = False

    def enable(self):
        """启用缓存"""
        self.enabled = True


class FeatureEngineer:
    """特征工程处理器

    支持:
    - 基础技术指标计算
    - 特征标准化/归一化
    - 增量特征更新
    - Phase1: 特征缓存机制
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

    # Phase1 优化：全局缓存实例
    _global_cache: Optional[FeatureCache] = None

    @classmethod
    def get_global_cache(cls) -> Optional[FeatureCache]:
        """获取全局缓存实例"""
        if cls._global_cache is None:
            cls._global_cache = FeatureCache()
        return cls._global_cache

    def __init__(self, config: Optional[Dict] = None, use_cache: bool = True):
        """初始化特征工程

        Args:
            config: 特征配置字典，默认使用 DEFAULT_CONFIG
            use_cache: 是否启用特征缓存（Phase1 优化）
        """
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
        self.use_cache = use_cache
        self.cache = self.get_global_cache() if use_cache else None
        if self.cache:
            self.cache.enabled = use_cache
        logger.info(f"FeatureEngineer 初始化完成 (cache={use_cache})")

    def compute_features(self, df: pd.DataFrame, stock_code: Optional[str] = None) -> pd.DataFrame:
        """计算全部特征（Phase1 优化：支持缓存）

        Args:
            df: 包含 OHLCV 数据的 DataFrame
            stock_code: 股票代码（用于缓存键）

        Returns:
            添加特征后的 DataFrame
        """
        # Phase1 优化：尝试从缓存获取
        if self.cache and stock_code:
            cached = self.cache.get(stock_code, df)
            if cached is not None:
                logger.info(f"使用缓存特征：{stock_code}")
                return cached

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

        # 7. 高阶特征 - 波动率
        result = self._compute_volatility_features(result)

        # 8. 高阶特征 - 动量
        result = self._compute_momentum_features(result)

        # 9. 高阶特征 - 量价关系
        result = self._compute_volume_price_features(result)

        # 10. 高阶特征 - KDJ
        result = self._compute_kdj(result)

        logger.debug("特征计算完成，共 %d 个特征", len(result.columns))

        # Phase1 优化：保存到缓存
        if self.cache and stock_code:
            self.cache.set(stock_code, result)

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

    def _compute_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算波动率特征

        v4.0 改进：使用简单收益率代替对数收益率，保留原始价格尺度和极端波动信号

        包括:
        - 简单收益率（代替对数收益率）
        - 实现波动率 (5 日/20 日)
        - Parkinson 波动率
        - 价格波动幅度
        """
        # 【v4.0 改进】简单收益率：保留原始价格尺度
        # 相比对数收益率，简单收益率更能反映实际价格波动
        df["simple_return"] = df["close"] / df["close"].shift(1) - 1

        # 实现波动率（基于简单收益率）
        df["realized_vol_5d"] = df["simple_return"].rolling(5).std() * np.sqrt(252)
        df["realized_vol_20d"] = df["simple_return"].rolling(20).std() * np.sqrt(252)
        df["vol_ratio"] = df["realized_vol_5d"] / df["realized_vol_20d"]

        # Parkinson 波动率 (基于高低点)
        df["parkinson_vol"] = (
            np.log(df["high"] / df["low"]) ** 2
        ).rolling(20).mean() * np.sqrt(252) / (4 * np.log(2))

        # 价格波动幅度
        df["price_range"] = (df["high"] - df["low"]) / df["close"]
        df["price_range_ma5"] = df["price_range"].rolling(5).mean()

        return df

    def _compute_momentum_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算动量特征

        包括:
        - 多周期动量
        - 加速度
        - 价格相对位置
        """
        # 多周期动量
        for period in [5, 10, 20, 60]:
            df[f"momentum_{period}d"] = df["close"] / df["close"].shift(period) - 1

        # 动量加速度 (动量的变化率)
        df["momentum_accel"] = df["momentum_5d"] - df["momentum_5d"].shift(5)

        # 价格相对 N 日新高/新低的位置
        df["high_20d"] = df["high"].rolling(20).max()
        df["low_20d"] = df["low"].rolling(20).min()
        df["price_position"] = (df["close"] - df["low_20d"]) / (df["high_20d"] - df["low_20d"] + 1e-8)

        # 价格与均线的偏离度
        for period in [5, 10, 20, 60]:
            df[f"ma_deviation_{period}d"] = df["close"] / df[f"ma{period}"] - 1

        return df

    def _compute_volume_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算量价关系特征

        包括:
        - VWAP (成交量加权平均价)
        - OBV (能量潮)
        - 量价相关性
        """
        # VWAP
        df["vwap"] = (df["close"] * df["volume"]).cumsum() / df["volume"].cumsum()
        df["vwap_ratio"] = df["close"] / df["vwap"]

        # OBV (能量潮)
        df["obv"] = (np.sign(df["close"].diff()) * df["volume"]).cumsum()
        df["obv_ma"] = df["obv"].rolling(10).mean()
        df["obv_ratio"] = df["obv"] / df["obv_ma"]

        # 量价相关性 (10 日滚动)
        df["vol_price_corr"] = df["close"].rolling(10).corr(df["volume"])

        # 资金流向指标
        df["money_flow"] = (
            (df["close"] - df["low"]) - (df["high"] - df["close"])
        ) / (df["high"] - df["low"] + 1e-8) * df["volume"]
        df["money_flow_ma"] = df["money_flow"].rolling(10).mean()

        return df

    def _compute_kdj(
        self,
        df: pd.DataFrame,
        n: int = 9,
        m1: int = 3,
        m2: int = 3,
    ) -> pd.DataFrame:
        """计算 KDJ 指标

        RSV = (收盘价 - N 日最低价) / (N 日最高价 - N 日最低价) * 100
        K = RSV 的 M1 日移动平均
        D = K 的 M2 日移动平均
        J = 3 * K - 2 * D
        """
        low_n = df["low"].rolling(n).min()
        high_n = df["high"].rolling(n).max()

        rsv = (df["close"] - low_n) / (high_n - low_n + 1e-8) * 100
        df["kdj_k"] = rsv.ewm(span=m1, adjust=False).mean()
        df["kdj_d"] = df["kdj_k"].ewm(span=m2, adjust=False).mean()
        df["kdj_j"] = 3 * df["kdj_k"] - 2 * df["kdj_d"]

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

        # 波动率特征（v4.0：使用简单收益率）
        features.extend(["simple_return", "realized_vol_5d", "realized_vol_20d", "vol_ratio", "parkinson_vol", "price_range", "price_range_ma5"])

        # 动量特征
        features.extend(["momentum_5d", "momentum_10d", "momentum_20d", "momentum_60d", "momentum_accel", "price_position"])
        for period in [5, 10, 20, 60]:
            features.append(f"ma_deviation_{period}d")

        # 量价关系特征
        features.extend(["vwap", "vwap_ratio", "obv", "obv_ma", "obv_ratio", "vol_price_corr", "money_flow", "money_flow_ma"])

        # KDJ 指标
        features.extend(["kdj_k", "kdj_d", "kdj_j"])

        # 高低点
        features.extend(["high_20d", "low_20d"])

        return features


def create_feature_engineer(config: Optional[Dict] = None) -> FeatureEngineer:
    """创建特征工程处理器的工厂函数

    Args:
        config: 特征配置

    Returns:
        FeatureEngineer 实例
    """
    return FeatureEngineer(config)
