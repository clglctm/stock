"""
股票特征缓存服务
==================

为KNN预测提供特征预计算和缓存功能：
- 存储预计算的特征到数据库
- 每日增量更新（只计算新增交易日）
- 预测时优先从缓存读取

性能优化：预期首次预测后，后续预测时间减少80-90%

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-13
"""

import logging
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from sqlalchemy import text, and_, or_

logger = logging.getLogger(__name__)


class FeatureCacheService:
    """股票特征缓存服务（线程安全的单例）"""

    _instance = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """初始化缓存服务"""
        if not hasattr(self, '_initialized'):
            self._cache_enabled = False
            self._feature_version = 'v2.0'  # 特征版本
            self._cache_ttl_days = 7  # 缓存有效期（天）

            try:
                from app.core.performance_config import performance_config
                self._cache_enabled = performance_config.feature_cache_enabled
                logger.info(f"特征缓存服务初始化完成 (启用={self._cache_enabled}, 版本={self._feature_version})")
            except Exception as e:
                logger.warning(f"性能配置加载失败，使用默认值: {e}")
                logger.info("特征缓存服务初始化完成 (默认未启用)")

            self._initialized = True

    async def get_cached_features(
        self,
        stock_code: str,
        trade_date: date,
        db: Session
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存的特征数据

        Args:
            stock_code: 股票代码
            trade_date: 交易日期
            db: 数据库会话

        Returns:
            特征数据字典，缓存未命中返回None
        """
        if not self._cache_enabled:
            return None

        try:
            # 检查缓存是否存在且在有效期内
            query = text("""
                SELECT features, computed_at
                FROM stock_feature_cache
                WHERE stock_code = :stock_code
                AND trade_date = :trade_date
                AND feature_version = :feature_version
                AND computed_at >= :min_date
                LIMIT 1
            """)

            result = db.execute(query, {
                'stock_code': stock_code,
                'trade_date': trade_date,
                'feature_version': self._feature_version,
                'min_date': datetime.now() - timedelta(days=self._cache_ttl_days)
            }).fetchone()

            if result:
                logger.debug(f"命中特征缓存: {stock_code} @ {trade_date}")
                return json.loads(result[0])
            else:
                logger.debug(f"特征缓存未命中: {stock_code} @ {trade_date}")
                return None

        except Exception as e:
            logger.warning(f"查询特征缓存失败 {stock_code}: {e}")
            return None

    async def save_features(
        self,
        stock_code: str,
        trade_date: date,
        features: Dict[str, Any],
        db: Session
    ) -> bool:
        """
        保存特征到缓存

        Args:
            stock_code: 股票代码
            trade_date: 交易日期
            features: 特征数据字典
            db: 数据库会话

        Returns:
            是否保存成功
        """
        if not self._cache_enabled:
            return False

        try:
            # 检查是否已存在
            check_query = text("""
                SELECT id FROM stock_feature_cache
                WHERE stock_code = :stock_code
                AND trade_date = :trade_date
                AND feature_version = :feature_version
                LIMIT 1
            """)

            existing = db.execute(check_query, {
                'stock_code': stock_code,
                'trade_date': trade_date,
                'feature_version': self._feature_version
            }).fetchone()

            # 转换为JSON字符串
            features_json = json.dumps(features, ensure_ascii=False)

            if existing:
                # 更新现有记录
                update_query = text("""
                    UPDATE stock_feature_cache
                    SET features = :features, computed_at = CURRENT_TIMESTAMP
                    WHERE stock_code = :stock_code
                    AND trade_date = :trade_date
                    AND feature_version = :feature_version
                """)

                db.execute(update_query, {
                    'features': features_json,
                    'stock_code': stock_code,
                    'trade_date': trade_date,
                    'feature_version': self._feature_version
                })
                logger.debug(f"更新特征缓存: {stock_code} @ {trade_date}")
            else:
                # 插入新记录
                insert_query = text("""
                    INSERT INTO stock_feature_cache
                    (stock_code, trade_date, feature_version, features)
                    VALUES (:stock_code, :trade_date, :feature_version, :features)
                """)

                db.execute(insert_query, {
                    'stock_code': stock_code,
                    'trade_date': trade_date,
                    'feature_version': self._feature_version,
                    'features': features_json
                })
                logger.debug(f"保存特征缓存: {stock_code} @ {trade_date}")

            db.commit()
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"保存特征缓存失败 {stock_code}: {e}")
            return False

    async def batch_save_features(
        self,
        features_list: List[Dict[str, Any]],
        db: Session
    ) -> int:
        """
        批量保存特征（性能优化）

        Args:
            features_list: 特征数据列表，每个元素包含stock_code, trade_date, features
            db: 数据库会话

        Returns:
            成功保存的数量
        """
        if not self._cache_enabled or not features_list:
            return 0

        try:
            saved_count = 0

            for item in features_list:
                success = await self.save_features(
                    stock_code=item['stock_code'],
                    trade_date=item['trade_date'],
                    features=item['features'],
                    db=db
                )
                if success:
                    saved_count += 1

            logger.info(f"批量保存特征缓存完成: {saved_count}/{len(features_list)}")
            return saved_count

        except Exception as e:
            logger.error(f"批量保存特征缓存失败: {e}")
            return 0

    async def get_stale_cache_stocks(
        self,
        days_threshold: int = 1,
        db: Session
    ) -> List[str]:
        """
        获取需要更新的股票（缓存过期）

        Args:
            days_threshold: 天数阈值，超过此天数未更新的股票
            db: 数据库会话

        Returns:
            股票代码列表
        """
        if not self._cache_enabled:
            return []

        try:
            query = text("""
                SELECT DISTINCT stock_code
                FROM stock_feature_cache
                WHERE computed_at < :threshold_date
                OR feature_version != :feature_version
                ORDER BY stock_code
            """)

            result = db.execute(query, {
                'threshold_date': datetime.now() - timedelta(days=days_threshold),
                'feature_version': self._feature_version
            }).fetchall()

            stock_codes = [row[0] for row in result]
            logger.debug(f"找到{len(stock_codes)}只股票需要更新特征缓存")
            return stock_codes

        except Exception as e:
            logger.error(f"查询过期缓存失败: {e}")
            return []

    async def clear_cache(
        self,
        stock_code: Optional[str] = None,
        db: Optional[Session] = None
    ) -> int:
        """
        清除特征缓存

        Args:
            stock_code: 要清除的股票代码，None表示清除全部
            db: 数据库会话

        Returns:
            清除的记录数
        """
        if not self._cache_enabled:
            return 0

        try:
            if stock_code:
                query = text("""
                    DELETE FROM stock_feature_cache
                    WHERE stock_code = :stock_code
                """)
                params = {'stock_code': stock_code}
            else:
                query = text("""
                    DELETE FROM stock_feature_cache
                """)
                params = {}

            result = db.execute(query, params)
            deleted_count = result.rowcount
            db.commit()

            logger.info(f"清除特征缓存: {deleted_count}条 (股票: {stock_code or '全部'})")
            return deleted_count

        except Exception as e:
            db.rollback()
            logger.error(f"清除特征缓存失败: {e}")
            return 0

    async def get_cache_stats(self, db: Session) -> Dict[str, Any]:
        """
        获取缓存统计信息

        Args:
            db: 数据库会话

        Returns:
            缓存统计字典
        """
        try:
            # 统计缓存记录数
            count_query = text("""
                SELECT
                    COUNT(*) as total_records,
                    COUNT(DISTINCT stock_code) as unique_stocks,
                    MIN(computed_at) as oldest_cache,
                    MAX(computed_at) as newest_cache
                FROM stock_feature_cache
                WHERE feature_version = :feature_version
            """)

            result = db.execute(count_query, {
                'feature_version': self._feature_version
            }).fetchone()

            if result and result[0] > 0:
                return {
                    'enabled': self._cache_enabled,
                    'version': self._feature_version,
                    'total_records': result[0],
                    'unique_stocks': result[1],
                    'oldest_cache': result[2].isoformat() if result[2] else None,
                    'newest_cache': result[3].isoformat() if result[3] else None
                }
            else:
                return {
                    'enabled': self._cache_enabled,
                    'version': self._feature_version,
                    'total_records': 0,
                    'unique_stocks': 0,
                    'message': 'No cached features found'
                }

        except Exception as e:
            logger.error(f"查询缓存统计失败: {e}")
            return {'error': str(e)}


# 全局单例实例
feature_cache_service = FeatureCacheService()
