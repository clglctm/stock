"""
DQN 市场数据服务
================
为 DQN 训练和预测提供高效的数据访问层

功能:
1. K 线数据获取 (带缓存)
2. 特征工程计算
3. 数据向量化处理
4. 训练/验证数据分割

性能目标:
- 数据获取 < 50ms (缓存命中 < 10ms)
- 特征计算 < 100ms
- 支持批量数据预取

作者：DQN 重构团队
版本：v1.0
创建时间：2026-04-03
"""

import logging
import hashlib
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, date
import numpy as np

from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.stock import StockKlineData
from app.services.redis_cache_service import RedisCacheService, get_cache_service

logger = logging.getLogger(__name__)


class DQNMarketDataService:
    """
    DQN 市场数据服务

    提供:
    - 高效的 K 线数据获取
    - 智能缓存策略
    - 向量化特征计算
    - 训练数据准备
    """

    # 默认配置
    DEFAULT_CONFIG = {
        'default_limit': 500,       # 默认获取数据条数
        'cache_enabled': True,      # 启用缓存
        'vectorized_features': True, # 向量化特征计算
    }

    def __init__(
        self,
        cache_service: Optional[RedisCacheService] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化数据服务

        Args:
            cache_service: Redis 缓存服务
            config: 配置字典
        """
        self.cache_service = cache_service or get_cache_service()
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}

        logger.info(
            f"DQN 市场数据服务初始化完成："
            f"cache_enabled={self.config['cache_enabled']}, "
            f"vectorized={self.config['vectorized_features']}"
        )

    async def get_kline_data(
        self,
        stock_code: str,
        period: str = 'daily',
        limit: Optional[int] = None,
        use_cache: bool = True
    ) -> List[Dict[str, Any]]:
        """
        获取 K 线数据

        Args:
            stock_code: 股票代码
            period: 数据周期 (daily/weekly/monthly)
            limit: 获取条数
            use_cache: 是否使用缓存

        Returns:
            K 线数据列表
        """
        limit = limit or self.config['default_limit']

        # 尝试从缓存获取
        if use_cache and self.config['cache_enabled']:
            cached = await self.cache_service.get_kline(stock_code, period, limit)
            if cached:
                logger.debug(f"缓存命中：{stock_code} {period} x {limit}")
                return cached

        # 从数据库获取
        db = None
        try:
            from app.core.database import get_db
            db = next(get_db())

            kline_data = db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == period
            ).order_by(
                desc(StockKlineData.trade_date)
            ).limit(limit).all()

            if not kline_data:
                logger.warning(f"未找到 K 线数据：{stock_code} {period}")
                return []

            # 转换为字典列表
            result = []
            for k in kline_data:
                result.append({
                    'trade_date': k.trade_date.isoformat() if hasattr(k.trade_date, 'isoformat') else str(k.trade_date),
                    'open': float(k.open_price) if k.open_price else 0.0,
                    'high': float(k.high_price) if k.high_price else 0.0,
                    'low': float(k.low_price) if k.low_price else 0.0,
                    'close': float(k.close_price) if k.close_price else 0.0,
                    'volume': float(k.volume) if k.volume else 0.0,
                    'turnover': float(k.turnover) if k.turnover else 0.0,
                })

            # 反转顺序（从旧到新）
            result.reverse()

            # 写入缓存
            if use_cache and self.config['cache_enabled']:
                await self.cache_service.set_kline(stock_code, period, limit, result)

            logger.debug(f"获取 K 线数据：{stock_code} {period} x {len(result)}")
            return result

        except Exception as e:
            logger.error(f"获取 K 线数据失败：{stock_code}, error={e}")
            return []

        finally:
            if db:
                db.close()

    def compute_features(
        self,
        kline_data: List[Dict[str, Any]],
        feature_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, np.ndarray]:
        """
        计算特征 (向量化实现)

        Args:
            kline_data: K 线数据
            feature_config: 特征配置

        Returns:
            特征字典
        """
        if not kline_data or len(kline_data) < 30:
            logger.warning(f"数据不足，无法计算特征：{len(kline_data)}条")
            return {}

        # 提取基础数据为 numpy 数组
        closes = np.array([d['close'] for d in kline_data], dtype=np.float32)
        opens = np.array([d['open'] for d in kline_data], dtype=np.float32)
        highs = np.array([d['high'] for d in kline_data], dtype=np.float32)
        lows = np.array([d['low'] for d in kline_data], dtype=np.float32)
        volumes = np.array([d['volume'] for d in kline_data], dtype=np.float32)

        features = {}

        # 1. 价格特征
        features['returns'] = np.diff(closes) / closes[:-1]
        features['log_returns'] = np.diff(np.log(closes))

        # 2. 波动率特征 (滚动标准差)
        vol_window = feature_config.get('volatility_window', 20) if feature_config else 20
        features['volatility'] = self._rolling_std(closes, vol_window)

        # 3. 移动平均特征
        ma_periods = feature_config.get('ma_periods', [5, 10, 20, 30]) if feature_config else [5, 10, 20, 30]
        for period in ma_periods:
            features[f'ma_{period}'] = self._rolling_mean(closes, period)
            features[f'ma_ratio_{period}'] = closes / self._rolling_mean(closes, period) - 1

        # 4. 成交量特征
        vol_ma = self._rolling_mean(volumes, 20)
        features['volume_ratio'] = volumes / vol_ma - 1

        # 5. 价格范围特征
        features['price_range'] = (highs - lows) / closes

        # 6. 动量特征
        momentum_periods = feature_config.get('momentum_periods', [5, 10, 20]) if feature_config else [5, 10, 20]
        for period in momentum_periods:
            features[f'momentum_{period}'] = closes[period:] / closes[:-period] - 1

        logger.debug(f"计算特征完成：{len(features)}个特征")
        return features

    def prepare_training_data(
        self,
        stock_code: str,
        period: str = 'daily',
        sequence_length: int = 60,
        train_ratio: float = 0.8,
        use_cache: bool = True
    ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
        """
        准备训练数据

        Args:
            stock_code: 股票代码
            period: 数据周期
            sequence_length: 序列长度
            train_ratio: 训练集比例
            use_cache: 是否使用缓存

        Returns:
            (X_train, y_train, metadata)
        """
        # 获取数据
        kline_data = self.get_kline_data(stock_code, period, limit=500, use_cache=use_cache)

        if not kline_data or len(kline_data) < sequence_length + 50:
            logger.warning(f"数据不足：{stock_code}, need>{sequence_length + 50}, got={len(kline_data)}")
            return None, None, {}

        # 计算特征
        features = self.compute_features(kline_data)

        if not features or 'returns' not in features:
            logger.error("特征计算失败")
            return None, None, {}

        # 构建特征矩阵
        feature_keys = ['returns', 'log_returns', 'volatility', 'volume_ratio', 'price_range']
        valid_keys = [k for k in feature_keys if k in features]

        if len(valid_keys) < 3:
            logger.error("有效特征不足")
            return None, None, {}

        # 对齐特征长度
        min_len = min(len(features[k]) for k in valid_keys)
        feature_matrix = np.column_stack([features[k][-min_len:] for k in valid_keys])

        # 处理 NaN
        feature_matrix = np.nan_to_num(feature_matrix, nan=0.0, posinf=0.0, neginf=0.0)

        # 构建序列数据
        X, y = self._create_sequences(feature_matrix, sequence_length)

        if len(X) < 100:
            logger.warning(f"序列数据不足：{len(X)}")
            return None, None, {}

        # 分割训练/验证集
        split_idx = int(len(X) * train_ratio)
        X_train = X[:split_idx]
        y_train = y[:split_idx]

        metadata = {
            'stock_code': stock_code,
            'period': period,
            'sequence_length': sequence_length,
            'feature_count': len(valid_keys),
            'train_size': len(X_train),
            'total_samples': len(X),
        }

        logger.info(
            f"训练数据准备完成："
            f"stock={stock_code}, train_size={len(X_train)}, "
            f"features={valid_keys}"
        )

        return X_train, y_train, metadata

    def _create_sequences(
        self,
        data: np.ndarray,
        sequence_length: int
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        创建序列数据

        Args:
            data: 特征矩阵 [n_samples, n_features]
            sequence_length: 序列长度

        Returns:
            (X, y) - X: [n_sequences, sequence_length, n_features], y: [n_sequences]
        """
        X = []
        y = []

        for i in range(len(data) - sequence_length):
            X.append(data[i:i + sequence_length])
            # 预测下一个时间点的收益率
            y.append(data[i + sequence_length, 0])  # 第一个特征是收益率

        return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)

    def _rolling_mean(self, data: np.ndarray, window: int) -> np.ndarray:
        """计算滚动均值"""
        result = np.full_like(data, np.nan)
        for i in range(window - 1, len(data)):
            result[i] = np.mean(data[i - window + 1:i + 1])
        return result

    def _rolling_std(self, data: np.ndarray, window: int) -> np.ndarray:
        """计算滚动标准差"""
        result = np.full_like(data, np.nan)
        for i in range(window - 1, len(data)):
            result[i] = np.std(data[i - window + 1:i + 1])
        return result

    async def get_data_summary(
        self,
        stock_code: str,
        period: str = 'daily'
    ) -> Dict[str, Any]:
        """
        获取数据摘要

        Args:
            stock_code: 股票代码
            period: 数据周期

        Returns:
            数据摘要
        """
        kline_data = await self.get_kline_data(stock_code, period, limit=500)

        if not kline_data:
            return {}

        closes = [d['close'] for d in kline_data]

        return {
            'stock_code': stock_code,
            'period': period,
            'total_records': len(kline_data),
            'date_range': {
                'start': kline_data[0]['trade_date'] if kline_data else None,
                'end': kline_data[-1]['trade_date'] if kline_data else None,
            },
            'price_stats': {
                'current': closes[-1] if closes else 0,
                'min': min(closes) if closes else 0,
                'max': max(closes) if closes else 0,
                'avg': sum(closes) / len(closes) if closes else 0,
            },
            'volatility': np.std(np.diff(closes) / closes[:-1]) if len(closes) > 1 else 0,
        }


# 全局服务实例
_service: Optional[DQNMarketDataService] = None


def get_dqn_market_data_service() -> DQNMarketDataService:
    """获取数据服务单例"""
    global _service
    if _service is None:
        _service = DQNMarketDataService()
    return _service


logger.info("DQN 市场数据服务模块加载完成")
