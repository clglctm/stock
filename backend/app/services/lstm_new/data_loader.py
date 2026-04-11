"""LSTM 预测系统数据加载器

功能:
- 从数据库加载股票历史数据
- 支持批量预加载，减少 IO 等待
- 增量数据处理支持
- 内存优化：流式加载
"""

import logging
from typing import Dict, List, Optional, Tuple, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass
class StockDataBatch:
    """股票数据批次"""

    stock_code: str
    stock_name: str
    features: np.ndarray  # (seq_len, feature_dim)
    labels: Optional[np.ndarray] = None  # (predict_days,)
    dates: Optional[np.ndarray] = None  # 日期数组
    metadata: Optional[Dict] = None  # 额外元数据


class LSTMDataLoader:
    """LSTM 预测系统数据加载器

    特点:
    - 批量预加载：一次性加载多只股票数据
    - 内存优化：流式处理，避免一次性加载全部数据
    - 增量支持：支持只加载新增数据
    """

    # 默认特征列（映射到 StockKlineData 表字段）
    DEFAULT_FEATURES = [
        "open_price",
        "high_price",
        "low_price",
        "close_price",
        "volume",
        "turnover",
    ]

    def __init__(
        self,
        sequence_length: int = 60,
        predict_days: List[int] = None,
        feature_columns: List[str] = None,
        use_adj_close: bool = False,
    ):
        """初始化数据加载器

        Args:
            sequence_length: 序列长度（默认 60 天）
            predict_days: 预测天数列表（默认 [1, 2, 3, 4, 5]）
            feature_columns: 特征列名列表
            use_adj_close: 是否使用复权价格（默认 False）
        """
        self.sequence_length = sequence_length
        self.predict_days = predict_days or [1, 2, 3, 4, 5]
        self.feature_columns = feature_columns or self.DEFAULT_FEATURES
        self.use_adj_close = use_adj_close

        logger.info(
            "LSTMDataLoader 初始化：seq_len=%d, features=%d, predict_days=%s",
            sequence_length,
            len(self.feature_columns),
            predict_days,
        )

    def load_stock_data(
        self,
        db: Session,
        stock_code: str,
        end_date: Optional[datetime] = None,
        check_length: bool = True,
    ) -> Optional[StockDataBatch]:
        """加载单只股票数据

        Args:
            db: 数据库会话
            stock_code: 股票代码
            end_date: 结束日期（默认使用最新日期）
            check_length: 是否检查数据长度

        Returns:
            StockDataBatch 对象，如果数据不足则返回 None
        """
        from app.models.stock import StockKlineData

        # 直接查询最新的 N+max(predict_days) 条数据（按交易日数量，而非日期范围）
        required_length = self.sequence_length + max(self.predict_days) + 10  # 额外缓冲

        query = (
            db.query(StockKlineData)
            .filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily',
            )
            .order_by(StockKlineData.trade_date.desc())
            .limit(required_length)
        )

        df = pd.read_sql(query.statement, db.bind)

        if df.empty:
            logger.warning("股票 %s 无数据", stock_code)
            return None

        # 反转为升序
        df = df.sort_values('trade_date').reset_index(drop=True)

        # 检查数据长度
        if check_length and len(df) < self.sequence_length + max(self.predict_days):
            logger.warning(
                "股票 %s 数据不足：需要 %d 天，实际 %d 天",
                stock_code,
                self.sequence_length + max(self.predict_days),
                len(df),
            )
            return None

        # 获取股票名称（需要从 Stock 表联立查询，这里先留空）
        stock_name = ""

        # 构建特征矩阵
        features = self._extract_features(df)

        if features is None or len(features) < self.sequence_length:
            return None

        # 构建标签（未来价格变化）
        labels = self._build_labels(df)

        # 提取日期
        dates = df["trade_date"].values if "trade_date" in df.columns else None

        # 获取最新收盘价作为当前价格
        current_price = float(df["close_price"].iloc[-1]) if "close_price" in df.columns else 0

        return StockDataBatch(
            stock_code=stock_code,
            stock_name=stock_name,
            features=features,
            labels=labels,
            dates=dates,
            metadata={
                "raw_length": len(df),
                "feature_length": len(features),
                "current_price": current_price,
            },
        )

    def load_batch(
        self,
        db: Session,
        stock_codes: List[str],
        end_date: Optional[datetime] = None,
        skip_insufficient: bool = True,
    ) -> Iterator[StockDataBatch]:
        """批量加载股票数据

        使用迭代器模式，避免内存溢出。

        Args:
            db: 数据库会话
            stock_codes: 股票代码列表
            end_date: 结束日期
            skip_insufficient: 是否跳过数据不足的股票

        Yields:
            StockDataBatch 对象
        """
        total = len(stock_codes)
        loaded = 0
        skipped = 0

        for i, stock_code in enumerate(stock_codes):
            try:
                batch = self.load_stock_data(
                    db, stock_code, end_date, check_length=not skip_insufficient
                )

                if batch is not None:
                    loaded += 1
                    yield batch
                else:
                    skipped += 1

                # 进度日志（每 50 只股票）
                if (i + 1) % 50 == 0:
                    logger.info(
                        "批量加载进度：%d/%d, 已加载：%d, 跳过：%d",
                        i + 1,
                        total,
                        loaded,
                        skipped,
                    )

            except Exception as e:
                logger.error("加载股票 %s 失败：%s", stock_code, e)
                skipped += 1

        logger.info(
            "批量加载完成：总计 %d, 成功 %d, 跳过 %d", total, loaded, skipped
        )

    def load_batch_preload(
        self,
        db: Session,
        stock_codes: List[str],
        end_date: Optional[datetime] = None,
        max_stocks: int = 500,
    ) -> Dict[str, StockDataBatch]:
        """预加载一批股票数据到内存

        适用于中小批量预测场景。

        Args:
            db: 数据库会话
            stock_codes: 股票代码列表
            end_date: 结束日期
            max_stocks: 最大加载股票数量

        Returns:
            字典：{stock_code: StockDataBatch}
        """
        results = {}

        # 限制加载数量
        if len(stock_codes) > max_stocks:
            logger.warning(
                "股票数量 %d 超过限制 %d，只加载前 %d 只",
                len(stock_codes),
                max_stocks,
                max_stocks,
            )
            stock_codes = stock_codes[:max_stocks]

        for stock_code in stock_codes:
            try:
                batch = self.load_stock_data(db, stock_code, end_date)
                if batch is not None:
                    results[stock_code] = batch
            except Exception as e:
                logger.error("预加载股票 %s 失败：%s", stock_code, e)

        logger.info("预加载完成：%d/%d 只股票", len(results), len(stock_codes))
        return results

    def _extract_features(self, df: pd.DataFrame) -> Optional[np.ndarray]:
        """从 DataFrame 提取特征矩阵

        改进策略：
        1. 价格特征：保留原始价格尺度，使用价格比率而非对数收益率
        2. 成交量特征：使用相对比率保留原始信号
        3. 避免过度压缩极端值，让模型能学习大幅波动模式

        Args:
            df: 股票数据 DataFrame

        Returns:
            特征矩阵 (n_samples, feature_dim)
        """
        # 复制数据，避免修改原数据
        feature_df = pd.DataFrame()

        for col in self.feature_columns:
            if col in df.columns:
                feature_df[col] = df[col]

        if feature_df.empty:
            return None

        # 处理缺失值
        feature_df = feature_df.ffill().bfill()

        # 【改进】价格归一化：使用价格比率（保留原始尺度）
        # 相比对数收益率，价格比率更能保留大幅波动信号
        price_cols = ["open_price", "high_price", "low_price", "close_price"]
        for col in price_cols:
            if col in feature_df.columns:
                # 使用价格比率：当前价格 / 前一日价格
                # 这种形式保留原始价格尺度，让模型能学习极端波动
                feature_df[col] = feature_df[col] / feature_df[col].shift(1)
                # 减 1 转换为变化率形式，但保留原始尺度信息
                feature_df[col] = feature_df[col] - 1

        # 【改进】成交量标准化：使用相对比率，保留异常放量信号
        if "volume" in feature_df.columns:
            # 使用 20 日移动平均标准化
            rolling_mean = feature_df["volume"].rolling(20, min_periods=1).mean()
            # 避免除以 0
            rolling_mean = rolling_mean.replace(0, 1)
            # 成交量比率：当日成交量 / 20 日均量
            # 保留异常放量信号（如 2 倍、3 倍等极端值）
            feature_df["volume"] = feature_df["volume"] / rolling_mean

        # 删除 NaN
        feature_df = feature_df.dropna()

        if len(feature_df) < self.sequence_length:
            return None

        # 返回最后 sequence_length 天
        return feature_df.values[-self.sequence_length :]

    def _build_labels(
        self, df: pd.DataFrame
    ) -> Optional[np.ndarray]:
        """构建预测标签（未来收益率）

        Args:
            df: 股票数据 DataFrame

        Returns:
            标签数组 (len(predict_days),)
        """
        if "close_price" not in df.columns or len(df) < max(self.predict_days) + 1:
            return None

        close_prices = df["close_price"].values
        current_price = close_prices[-1]

        labels = []
        for days in self.predict_days:
            if len(close_prices) > days:
                future_price = close_prices[-(days + 1)]
                # 计算未来收益率
                future_return = (future_price - current_price) / current_price
                labels.append(future_return)
            else:
                labels.append(0.0)

        return np.array(labels)


def create_dataloader(
    sequence_length: int = 60,
    predict_days: List[int] = None,
    feature_columns: List[str] = None,
    batch_size: int = 32,
) -> LSTMDataLoader:
    """创建数据加载器的工厂函数

    Args:
        sequence_length: 序列长度
        predict_days: 预测天数列表
        feature_columns: 特征列名
        batch_size: 批次大小（用于批量加载时的优化）

    Returns:
        初始化好的 LSTMDataLoader
    """
    return LSTMDataLoader(
        sequence_length=sequence_length,
        predict_days=predict_days,
        feature_columns=feature_columns,
    )
