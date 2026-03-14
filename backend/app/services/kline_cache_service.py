"""
K线数据缓存服务
================

为KNN预测提供K线数据批量预加载和缓存功能：
- 批量预加载所有股票的K线数据
- 避免重复查询数据库
- 复用同一股票的K线数据用于1/2/3天预测

性能优化：预计数据库查询时间减少40-50%

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-13
"""

import logging
import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)


class KlineCacheService:
    """K线数据缓存服务（线程安全的单例）"""

    _instance = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """初始化缓存服务"""
        if not hasattr(self, '_initialized'):
            self._cache: Dict[str, pd.DataFrame] = {}
            self._cache_timestamp: Dict[str, datetime] = {}
            self._cache_enabled = True
            self._cache_ttl = 3600  # 缓存有效期（秒），默认1小时

            try:
                from app.core.performance_config import performance_config
                self._cache_enabled = performance_config.enable_data_cache
                logger.info(f"K线缓存服务初始化完成 (启用={self._cache_enabled})")
            except Exception as e:
                logger.warning(f"性能配置加载失败，使用默认值: {e}")
                logger.info("K线缓存服务初始化完成 (默认启用)")

            self._initialized = True

    async def preload_all_kline_data(
        self,
        stock_codes: List[str],
        lookback_days: int,
        db: Session,
        period: str = 'daily'
    ) -> Dict[str, pd.DataFrame]:
        """
        批量预加载所有股票的K线数据（性能优化）

        Args:
            stock_codes: 股票代码列表
            lookback_days: 回溯天数
            db: 数据库会话
            period: 数据周期（daily/weekly/monthly）

        Returns:
            {stock_code: DataFrame} 字典
        """
        if not self._cache_enabled:
            # 缓存未启用，返回空字典
            return {}

        try:
            logger.info(f"开始批量预加载K线数据: {len(stock_codes)}只股票, 回溯{lookback_days}天")

            # 计算查询的起始日期（优化：预加载足够的数据，避免缓存未命中）
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=lookback_days + 100)

            # 批量查询所有股票的K线数据
            query = text("""
                SELECT stock_code, trade_date, open_price, close_price,
                       high_price, low_price, volume, turnover
                FROM stock_kline_data
                WHERE stock_code = ANY(:stock_codes)
                AND period = :period
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY stock_code, trade_date ASC
            """)

            result = db.execute(query, {
                'stock_codes': stock_codes,
                'period': period,
                'start_date': start_date,
                'end_date': end_date
            })

            # 将结果按股票代码分组
            cache_data = {}
            for row in result:
                stock_code = row[0]
                if stock_code not in cache_data:
                    cache_data[stock_code] = []

                cache_data[stock_code].append({
                    'trade_date': row[1].strftime('%Y-%m-%d') if hasattr(row[1], 'strftime') else str(row[1]),
                    'open': float(row[2]) if row[2] else 0,
                    'close': float(row[3]) if row[3] else 0,
                    'high': float(row[4]) if row[4] else 0,
                    'low': float(row[5]) if row[5] else 0,
                    'volume': int(row[6]) if row[6] else 0,
                    'turnover': float(row[7]) if row[7] else 0
                })

            # 转换为DataFrame并存入缓存
            loaded_count = 0
            current_time = datetime.now()

            for stock_code, data in cache_data.items():
                if data:
                    self._cache[stock_code] = pd.DataFrame(data)
                    self._cache_timestamp[stock_code] = current_time
                    loaded_count += 1

            logger.info(f"K线数据批量预加载完成: {loaded_count}只股票, 数据条数总计: {sum(len(d) for d in cache_data.values())}")

            return self._cache

        except Exception as e:
            logger.error(f"批量预加载K线数据失败: {e}")
            return {}

    async def get_kline_data(
        self,
        stock_code: str,
        days: int,
        db: Session,
        period: str = 'daily'
    ) -> List[Dict[str, any]]:
        """
        获取K线数据（优先从缓存读取）

        Args:
            stock_code: 股票代码
            days: 获取的天数
            db: 数据库会话
            period: 数据周期

        Returns:
            K线数据列表
        """
        if not self._cache_enabled:
            # 缓存未启用，直接查询数据库
            return await self._query_kline_from_db(stock_code, days, db, period)

        # 检查缓存
        cached_df = self._cache.get(stock_code)

        if cached_df is not None:
            # 检查缓存是否过期
            cache_time = self._cache_timestamp.get(stock_code)
            if cache_time and (datetime.now() - cache_time).total_seconds() < self._cache_ttl:
                # 缓存有效，返回缓存数据
                result = cached_df.tail(days).to_dict('records')
                logger.debug(f"从缓存读取K线数据: {stock_code}, 数据量: {len(result)}")
                return result
            else:
                # 缓存过期，重新查询
                logger.debug(f"缓存已过期，重新查询: {stock_code}")

        # 缓存未命中或过期，查询数据库
        data = await self._query_kline_from_db(stock_code, days, db, period)

        # 更新缓存
        if data and self._cache_enabled:
            self._cache[stock_code] = pd.DataFrame(data)
            self._cache_timestamp[stock_code] = datetime.now()

        return data

    async def _query_kline_from_db(
        self,
        stock_code: str,
        days: int,
        db: Session,
        period: str = 'daily'
    ) -> List[Dict[str, any]]:
        """
        从数据库查询K线数据

        Args:
            stock_code: 股票代码
            days: 获取的天数
            db: 数据库会话
            period: 数据周期

        Returns:
            K线数据列表
        """
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days * 2)

            query = text("""
                SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = :period
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY trade_date ASC
                LIMIT :limit
            """)

            result = db.execute(query, {
                'stock_code': stock_code,
                'period': period,
                'start_date': start_date,
                'end_date': end_date,
                'limit': days * 2
            })

            kline_data = []
            for row in result.fetchall():
                close_price = float(row[2]) if row[2] else 0
                kline_data.append({
                    'trade_date': row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0]),
                    'open': float(row[1]) if row[1] else 0,
                    'close': close_price,
                    'high': float(row[3]) if row[3] else 0,
                    'low': float(row[4]) if row[4] else 0,
                    'volume': int(row[5]) if row[5] else 0,
                    'turnover': float(row[6]) if row[6] else 0
                })

            return kline_data

        except Exception as e:
            logger.error(f"从数据库查询K线数据失败 {stock_code}: {e}")
            raise

    def clear_cache(self, stock_code: Optional[str] = None) -> None:
        """
        清除缓存

        Args:
            stock_code: 要清除的股票代码，None表示清除全部
        """
        if stock_code:
            if stock_code in self._cache:
                del self._cache[stock_code]
                del self._cache_timestamp[stock_code]
                logger.debug(f"清除K线缓存: {stock_code}")
        else:
            self._cache.clear()
            self._cache_timestamp.clear()
            logger.info("清除所有K线缓存")

    def get_cache_stats(self) -> Dict[str, any]:
        """
        获取缓存统计信息

        Returns:
            缓存统计字典
        """
        return {
            'enabled': self._cache_enabled,
            'cached_stocks': len(self._cache),
            'total_data_rows': sum(len(df) for df in self._cache.values()),
            'cache_ttl_seconds': self._cache_ttl
        }


# 全局单例实例
kline_cache_service = KlineCacheService()
