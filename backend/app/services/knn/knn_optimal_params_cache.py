"""
KNN最优参数缓存服务
==================

提供KNN预测参数的缓存管理功能：
1. 缓存每只股票的最优K值
2. 缓存最优特征配置
3. 自动过期和重新计算

作者: KNN增强团队
版本: v1.0
创建时间: 2026-03-29
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)


class KNNParamsCache:
    """KNN参数缓存管理器"""

    # 缓存过期时间（天）
    CACHE_EXPIRE_DAYS = 30

    def __init__(self):
        """初始化缓存管理器"""
        self._memory_cache: Dict[str, Dict] = {}  # 内存缓存，减少数据库查询
        logger.info("KNN参数缓存管理器初始化完成")

    def get_optimal_params(
        self,
        stock_code: str,
        db: Session
    ) -> Optional[Dict]:
        """
        获取缓存的最优参数

        Args:
            stock_code: 股票代码
            db: 数据库会话

        Returns:
            缓存参数字典或 None（如果缓存不存在或已过期）
        """
        # 1. 先检查内存缓存
        if stock_code in self._memory_cache:
            cached = self._memory_cache[stock_code]
            if not self._is_expired(cached):
                logger.debug(f"内存缓存命中: {stock_code}")
                return cached

        # 2. 查询数据库缓存
        try:
            query = text("""
                SELECT stock_code, stock_name, optimal_k, k_accuracy,
                       optimal_feature_count, selected_features, sample_count,
                       cross_val_score, last_updated, expires_at
                FROM knn_optimal_params_cache
                WHERE stock_code = :stock_code
            """)

            result = db.execute(query, {'stock_code': stock_code}).fetchone()

            if not result:
                logger.debug(f"缓存不存在: {stock_code}")
                return None

            # 转换为字典
            cached_params = {
                'stock_code': result[0],
                'stock_name': result[1],
                'optimal_k': result[2],
                'k_accuracy': float(result[3]) if result[3] else None,
                'optimal_feature_count': result[4],
                'selected_features': result[5],
                'sample_count': result[6],
                'cross_val_score': float(result[7]) if result[7] else None,
                'last_updated': result[8],
                'expires_at': result[9]
            }

            # 检查是否过期
            if self._is_expired(cached_params):
                logger.info(f"缓存已过期: {stock_code}")
                # 删除过期缓存
                self._delete_cache(stock_code, db)
                return None

            # 更新内存缓存
            self._memory_cache[stock_code] = cached_params
            logger.debug(f"数据库缓存命中: {stock_code}, K={cached_params['optimal_k']}")
            return cached_params

        except Exception as e:
            logger.error(f"获取缓存失败: {stock_code}, 错误: {e}")
            return None

    def update_cache(
        self,
        stock_code: str,
        params: Dict[str, Any],
        db: Session
    ) -> bool:
        """
        更新缓存参数

        Args:
            stock_code: 股票代码
            params: 参数字典，包含:
                - optimal_k: 最优K值
                - k_accuracy: 交叉验证准确率
                - optimal_feature_count: 最优特征数量
                - selected_features: 选中的特征列表
                - sample_count: 样本数
                - cross_val_score: 交叉验证分数
                - stock_name: 股票名称（可选）
            db: 数据库会话

        Returns:
            是否更新成功
        """
        try:
            # 计算过期时间
            expires_at = datetime.now() + timedelta(days=self.CACHE_EXPIRE_DAYS)

            query = text("""
                INSERT INTO knn_optimal_params_cache (
                    stock_code, stock_name, optimal_k, k_accuracy,
                    optimal_feature_count, selected_features, sample_count,
                    cross_val_score, expires_at
                ) VALUES (
                    :stock_code, :stock_name, :optimal_k, :k_accuracy,
                    :optimal_feature_count, :selected_features, :sample_count,
                    :cross_val_score, :expires_at
                )
                ON CONFLICT (stock_code) DO UPDATE SET
                    stock_name = EXCLUDED.stock_name,
                    optimal_k = EXCLUDED.optimal_k,
                    k_accuracy = EXCLUDED.k_accuracy,
                    optimal_feature_count = EXCLUDED.optimal_feature_count,
                    selected_features = EXCLUDED.selected_features,
                    sample_count = EXCLUDED.sample_count,
                    cross_val_score = EXCLUDED.cross_val_score,
                    last_updated = NOW(),
                    expires_at = EXCLUDED.expires_at
            """)

            import json

            db.execute(query, {
                'stock_code': stock_code,
                'stock_name': params.get('stock_name', stock_code),
                'optimal_k': params.get('optimal_k', 10),
                'k_accuracy': params.get('k_accuracy'),
                'optimal_feature_count': params.get('optimal_feature_count', 40),
                'selected_features': json.dumps(params.get('selected_features', [])),
                'sample_count': params.get('sample_count', 0),
                'cross_val_score': params.get('cross_val_score'),
                'expires_at': expires_at
            })

            db.commit()

            # 更新内存缓存
            cached_params = {
                'stock_code': stock_code,
                'stock_name': params.get('stock_name', stock_code),
                'optimal_k': params.get('optimal_k', 10),
                'k_accuracy': params.get('k_accuracy'),
                'optimal_feature_count': params.get('optimal_feature_count', 40),
                'selected_features': params.get('selected_features', []),
                'sample_count': params.get('sample_count', 0),
                'cross_val_score': params.get('cross_val_score'),
                'last_updated': datetime.now(),
                'expires_at': expires_at
            }
            self._memory_cache[stock_code] = cached_params

            logger.info(f"缓存更新成功: {stock_code}, K={params.get('optimal_k')}, 准确率={params.get('k_accuracy'):.2%}")
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"更新缓存失败: {stock_code}, 错误: {e}")
            return False

    def invalidate_cache(self, stock_code: str, db: Session) -> bool:
        """
        使缓存失效（强制重新计算）

        Args:
            stock_code: 股票代码
            db: 数据库会话

        Returns:
            是否删除成功
        """
        return self._delete_cache(stock_code, db)

    def should_recalculate(
        self,
        stock_code: str,
        db: Session
    ) -> bool:
        """
        判断是否需要重新计算参数

        Args:
            stock_code: 股票代码
            db: 数据库会话

        Returns:
            是否需要重新计算
        """
        cached = self.get_optimal_params(stock_code, db)
        return cached is None

    def get_all_cached_stocks(self, db: Session) -> List[Dict]:
        """
        获取所有缓存的股票参数

        Args:
            db: 数据库会话

        Returns:
            缓存参数列表
        """
        try:
            query = text("""
                SELECT stock_code, stock_name, optimal_k, k_accuracy,
                       optimal_feature_count, sample_count, last_updated
                FROM knn_optimal_params_cache
                WHERE expires_at IS NULL OR expires_at > NOW()
                ORDER BY k_accuracy DESC NULLS LAST
                LIMIT 100
            """)

            results = db.execute(query).fetchall()

            return [
                {
                    'stock_code': r[0],
                    'stock_name': r[1],
                    'optimal_k': r[2],
                    'k_accuracy': float(r[3]) if r[3] else None,
                    'optimal_feature_count': r[4],
                    'sample_count': r[5],
                    'last_updated': r[6]
                }
                for r in results
            ]

        except Exception as e:
            logger.error(f"获取所有缓存失败: {e}")
            return []

    def get_cache_stats(self, db: Session) -> Dict:
        """
        获取缓存统计信息

        Args:
            db: 数据库会话

        Returns:
            统计信息字典
        """
        try:
            query = text("""
                SELECT
                    COUNT(*) as total_cached,
                    COUNT(CASE WHEN expires_at > NOW() OR expires_at IS NULL THEN 1 END) as valid_cached,
                    AVG(k_accuracy) as avg_accuracy,
                    MAX(last_updated) as last_update
                FROM knn_optimal_params_cache
            """)

            result = db.execute(query).fetchone()

            return {
                'total_cached': result[0],
                'valid_cached': result[1],
                'avg_accuracy': float(result[2]) if result[2] else 0,
                'last_update': result[3]
            }

        except Exception as e:
            logger.error(f"获取缓存统计失败: {e}")
            return {
                'total_cached': 00,
                'valid_cached': 0,
                'avg_accuracy': 0,
                'last_update': None
            }

    def _is_expired(self, cached_params: Dict) -> bool:
        """检查缓存是否过期"""
        if not cached_params.get('expires_at'):
            return False

        expires_at = cached_params['expires_at']
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)

        return datetime.now() > expires_at

    def _delete_cache(self, stock_code: str, db: Session) -> bool:
        """删除缓存"""
        try:
            query = text("""
                DELETE FROM knn_optimal_params_cache
                WHERE stock_code = :stock_code
            """)

            db.execute(query, {'stock_code': stock_code})
            db.commit()

            # 清除内存缓存
            if stock_code in self._memory_cache:
                del self._memory_cache[stock_code]

            logger.info(f"缓存已删除: {stock_code}")
            return True

        except Exception as e:
            db.rollback()
            logger.error(f"删除缓存失败: {stock_code}, 错误: {e}")
            return False

    def clear_memory_cache(self):
        """清除所有内存缓存"""
        self._memory_cache.clear()
        logger.info("内存缓存已清空")

    def preload_cache(self, stock_codes: List[str], db: Session) -> int:
        """
        预加载多只股票的缓存到内存

        Args:
            stock_codes: 股票代码列表
            db: 数据库会话

        Returns:
            成功加载的数量
        """
        loaded = 0
        for stock_code in stock_codes:
            if self.get_optimal_params(stock_code, db):
                loaded += 1

        logger.info(f"预加载缓存完成: {loaded}/{len(stock_codes)}")
        return loaded


    def batch_update_cache(
        self,
        updates: List[Dict[str, Any]],
        db: Session
    ) -> int:
        """
        批量更新缓存

        Args:
            updates: 更新列表，每个元素包含 stock_code 和 params
            db: 数据库会话

        Returns:
            成功更新的数量
        """
        success_count = 0
        for update in updates:
            stock_code = update.get('stock_code')
            params = update.get('params', {})
            if self.update_cache(stock_code, params, db):
                success_count += 1

        logger.info(f"批量更新缓存完成: {success_count}/{len(updates)}")
        return success_count


# 创建全局单例
knn_params_cache = KNNParamsCache()
