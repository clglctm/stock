"""
LSTM-KNN数据加载与预处理
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Optional, Tuple

import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.services.feature_engineering_service import FeatureEngineeringService
from app.utils.trading_calendar import get_latest_trading_day, get_previous_trading_day

logger = logging.getLogger(__name__)


class LstmKnnDataLoader:
    """负责从数据库加载指定股票的历史数据并构建LSTM输入窗口"""

    def __init__(self, db: Session):
        self.db = db
        self.feature_service = FeatureEngineeringService()

    async def load_series(
        self,
        stock_code: str,
        period: str,
        window_size: int,
        lookback_multiplier: float = 8.0,
        *,
        lookback_days: Optional[int] = None,
        min_lookback_days: int = 400,
        max_lookback_days: Optional[int] = 2000,
        adaptive: bool = True,
        max_rows: Optional[int] = None,
    ) -> pd.DataFrame:
        """
        加载历史数据并返回按日期排序的DataFrame

        Args:
            stock_code: 股票代码
            period: 数据周期，目前支持'daily'
            window_size: 滑窗长度
            lookback_multiplier: 滑窗倍数，控制历史长度（默认8.0）
            lookback_days: 固定回溯天数，优先级高于倍数
            min_lookback_days: 最小回溯天数下限
            max_lookback_days: 最大回溯天数上限（None 表示不开启）
            adaptive: 是否根据样本量自动扩展回溯窗口
            max_rows: 限制返回的最大行数（最新数据优先）
        """
        if lookback_days is not None and lookback_days > 0:
            days = lookback_days
        else:
            base_days = int(window_size * lookback_multiplier)
            days = max(base_days, min_lookback_days, 200)
        if max_lookback_days:
            days = min(days, max_lookback_days)
        if period != "daily":
            logger.warning("目前仅支持daily周期，收到%s", period)

        latest_trading_day = get_latest_trading_day()
        if latest_trading_day is None:
            logger.error("无法获取最新交易日，无法加载数据")
            return pd.DataFrame()
        end_date = latest_trading_day
        query = text(
            """
            SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
            FROM stock_kline_data
            WHERE stock_code = :stock_code
              AND period = :period
              AND trade_date >= :start_date
              AND trade_date <= :end_date
            ORDER BY trade_date ASC
            """
        )

        target_rows = []
        attempts = 0
        required_min_samples = max(window_size + 50, int(window_size * 1.5))

        while True:
            attempts += 1
            start_date = end_date - timedelta(days=days)
            result = self.db.execute(
                query,
                {
                    "stock_code": stock_code,
                    "period": period,
                    "start_date": start_date,
                    "end_date": end_date,
                },
            )
            rows = result.fetchall()
            target_rows = rows

            if not adaptive:
                break

            if rows and len(rows) >= required_min_samples:
                break

            if max_lookback_days and days >= max_lookback_days:
                break

            next_days = int(days * 1.5)
            if max_lookback_days:
                next_days = min(next_days, max_lookback_days)

            if next_days == days:
                break

            logger.debug(
                "股票%s(%s)数据不足(%d/%d)，尝试扩大回溯窗口至%d天",
                stock_code,
                period,
                len(rows),
                required_min_samples,
                next_days,
            )
            days = next_days

            # 安全阈值，避免无限循环
            if attempts >= 5:
                break

        rows = target_rows

        if not rows:
            logger.error("未查询到股票%s(%s)的K线数据", stock_code, period)
            return pd.DataFrame()

        df = pd.DataFrame(
            rows,
            columns=[
                "trade_date",
                "open",
                "close",
                "high",
                "low",
                "volume",
                "turnover",
            ],
        )
        df["trade_date"] = pd.to_datetime(df["trade_date"])
        df = df.sort_values("trade_date").reset_index(drop=True)
        df = df[df["close"].notna()]

        if max_rows and len(df) > max_rows:
            df = df.tail(max_rows).reset_index(drop=True)

        # 验证数据中包含最新交易日或上一个交易日的数据
        if not df.empty:
            latest_data_date = df["trade_date"].max()
            if isinstance(latest_data_date, pd.Timestamp):
                latest_data_date = latest_data_date.date()
            elif not isinstance(latest_data_date, date):
                latest_data_date = pd.to_datetime(latest_data_date).date()
            
            previous_trading_day = get_previous_trading_day()
            
            if latest_data_date != end_date:
                if previous_trading_day and latest_data_date == previous_trading_day:
                    logger.info(
                        "股票%s(%s)最新数据日期%s是上一个交易日（最新交易日%s无数据）",
                        stock_code, period, latest_data_date, end_date
                    )
                else:
                    logger.warning(
                        "股票%s(%s)最新数据日期%s不是最新交易日%s或上一个交易日%s，数据可能不完整",
                        stock_code, period, latest_data_date, end_date, previous_trading_day if previous_trading_day else "N/A"
                    )

        if len(df) < window_size:
            logger.warning("股票%s数据不足，期望%d行，当前%d行", stock_code, window_size, len(df))

        return df

    async def build_lstm_windows(
        self,
        stock_code: str,
        period: str,
        window_size: int,
        lookahead_days: int,
        *,
        lookback_multiplier: float = 8.0,
        lookback_days: Optional[int] = None,
        min_lookback_days: int = 400,
        max_lookback_days: Optional[int] = 2000,
        adaptive: bool = True,
    ) -> Tuple[pd.DataFrame, Optional[pd.Series]]:
        """
        构造LSTM训练窗口与目标收益序列
        返回特征DataFrame及未来收益Series

        Args:
            stock_code: 股票代码
            period: 数据周期
            window_size: 滑窗长度
            lookahead_days: 预测天数
            lookback_multiplier: 滑窗历史倍数
            lookback_days: 固定回溯天数
            min_lookback_days: 最小回溯天数
            max_lookback_days: 最大回溯天数
            adaptive: 是否自适应扩展窗口
        """
        df = await self.load_series(
            stock_code,
            period,
            window_size,
            lookback_multiplier=lookback_multiplier,
            lookback_days=lookback_days,
            min_lookback_days=min_lookback_days,
            max_lookback_days=max_lookback_days,
            adaptive=adaptive,
        )
        if df.empty:
            return df, None

        df["future_close"] = df["close"].shift(-lookahead_days)
        df["target_pct"] = (df["future_close"] - df["close"]) / df["close"]
        targets = df["target_pct"].iloc[window_size:]

        # 用最近window_size行的滑窗作为训练集
        features = df.drop(columns=["future_close", "target_pct"])
        return features, targets

