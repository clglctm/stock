"""
神奇排序服务
============

专门处理神奇排序相关的业务逻辑：
- 缓存管理
- 查询优化
- 性能监控

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.financial import MagicSort, ROC, ROE

logger = logging.getLogger(__name__)


class MagicSortService:
    """神奇排序服务"""
    
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 1800  # 30分钟缓存
        self.performance_stats = {
            'total_queries': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'avg_query_time': 0.0
        }
    
    def _generate_cache_key(self, sort_type: str, page: int, limit: int, search: str = None) -> str:
        """生成缓存键"""
        return f"magic_sort:{sort_type}:{page}:{limit}:{search or ''}"
    
    def _is_cache_valid(self, cache_entry: Dict) -> bool:
        """检查缓存是否有效"""
        if not cache_entry:
            return False
        
        cache_time = cache_entry.get('timestamp', 0)
        return time.time() - cache_time < self.cache_ttl
    
    def _get_from_cache(self, cache_key: str) -> Optional[Dict]:
        """从缓存获取数据"""
        cache_entry = self.cache.get(cache_key)
        if self._is_cache_valid(cache_entry):
            self.performance_stats['cache_hits'] += 1
            logger.debug(f"缓存命中: {cache_key}")
            return cache_entry['data']
        
        if cache_entry:
            del self.cache[cache_key]
        
        self.performance_stats['cache_misses'] += 1
        return None
    
    def _set_cache(self, cache_key: str, data: Dict) -> None:
        """设置缓存"""
        self.cache[cache_key] = {
            'data': data,
            'timestamp': time.time()
        }
        
        # 清理过期缓存
        self._cleanup_expired_cache()
    
    def _cleanup_expired_cache(self) -> None:
        """清理过期缓存"""
        current_time = time.time()
        expired_keys = []
        
        for key, entry in self.cache.items():
            if current_time - entry['timestamp'] > self.cache_ttl:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.cache[key]
    
    async def get_rankings_optimized(
        self, 
        db: Session, 
        sort_type: str = "magic_sort",
        page: int = 1,
        limit: int = 50,
        search: str = None
    ) -> Dict[str, Any]:
        """优化的排序查询方法"""
        start_time = time.time()
        self.performance_stats['total_queries'] += 1
        
        # 检查缓存
        cache_key = self._generate_cache_key(sort_type, page, limit, search)
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
        
        try:
            # 计算偏移量
            offset = (page - 1) * limit
            
            # 使用优化的查询
            if sort_type == "magic_sort":
                results, total = await self._query_magic_sort_optimized(db, offset, limit, search)
            elif sort_type == "roc":
                results, total = await self._query_roc_optimized(db, offset, limit, search)
            elif sort_type == "roe":
                results, total = await self._query_roe_optimized(db, offset, limit, search)
            else:
                raise ValueError(f"无效的排序类型: {sort_type}")
            
            # 构建响应数据
            data = [item.to_dict() for item in results]
            statistics = {
                'total': total,
                'page': page,
                'limit': limit,
                'total_pages': (total + limit - 1) // limit,
                'has_next': page * limit < total,
                'has_prev': page > 1
            }
            
            result = {
                'data': data,
                'statistics': statistics
            }
            
            # 缓存结果
            self._set_cache(cache_key, result)
            
            # 更新性能统计
            execution_time = time.time() - start_time
            self._update_performance_stats(execution_time)
            
            logger.info(f"优化查询完成: {sort_type}, 页码: {page}, 数量: {limit}, 耗时: {execution_time:.3f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"优化查询失败: {e}")
            raise
    
    async def _query_magic_sort_optimized(
        self, 
        db: Session, 
        offset: int, 
        limit: int, 
        search: str = None
    ) -> tuple[List[MagicSort], int]:
        """优化的Magic_sort查询"""
        if search:
            search_filter = f"%{search}%"
            # 使用原生SQL优化查询
            count_sql = text("""
                SELECT COUNT(*) FROM magic_sort 
                WHERE stock_code ILIKE :search OR stock_name ILIKE :search
            """)
            total = db.execute(count_sql, {'search': search_filter}).scalar()
            
            query_sql = text("""
                SELECT stock_code, stock_name, magic_score, roc_rank, roe_rank, sequence_number,
                       created_at, updated_at
                FROM magic_sort 
                WHERE stock_code ILIKE :search OR stock_name ILIKE :search
                ORDER BY sequence_number ASC
                LIMIT :limit OFFSET :offset
            """)
            result = db.execute(query_sql, {
                'search': search_filter,
                'limit': limit,
                'offset': offset
            })
        else:
            # 无搜索条件时使用更高效的查询
            count_sql = text("SELECT COUNT(*) FROM magic_sort")
            total = db.execute(count_sql).scalar()
            
            query_sql = text("""
                SELECT stock_code, stock_name, magic_score, roc_rank, roe_rank, sequence_number,
                       created_at, updated_at
                FROM magic_sort 
                ORDER BY sequence_number ASC
                LIMIT :limit OFFSET :offset
            """)
            result = db.execute(query_sql, {
                'limit': limit,
                'offset': offset
            })
        
        # 转换为模型对象
        results = []
        for row in result:
            magic_sort = MagicSort()
            magic_sort.stock_code = row.stock_code
            magic_sort.stock_name = row.stock_name
            magic_sort.magic_score = row.magic_score
            magic_sort.roc_rank = row.roc_rank
            magic_sort.roe_rank = row.roe_rank
            magic_sort.sequence_number = row.sequence_number
            magic_sort.created_at = row.created_at
            magic_sort.updated_at = row.updated_at
            results.append(magic_sort)
        
        return results, total
    
    async def _query_roc_optimized(
        self, 
        db: Session, 
        offset: int, 
        limit: int, 
        search: str = None
    ) -> tuple[List[ROC], int]:
        """优化的ROC查询"""
        query = db.query(ROC)
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                (ROC.stock_code.like(search_filter)) |
                (ROC.stock_name.like(search_filter))
            )
        
        total = query.count()
        results = query.order_by(ROC.sequence_number).offset(offset).limit(limit).all()
        
        return results, total
    
    async def _query_roe_optimized(
        self, 
        db: Session, 
        offset: int, 
        limit: int, 
        search: str = None
    ) -> tuple[List[ROE], int]:
        """优化的ROE查询"""
        query = db.query(ROE)
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                (ROE.stock_code.like(search_filter)) |
                (ROE.stock_name.like(search_filter))
            )
        
        total = query.count()
        results = query.order_by(ROE.sequence_number).offset(offset).limit(limit).all()
        
        return results, total
    
    def _update_performance_stats(self, execution_time: float) -> None:
        """更新性能统计"""
        total_queries = self.performance_stats['total_queries']
        current_avg = self.performance_stats['avg_query_time']
        
        # 计算移动平均
        new_avg = (current_avg * (total_queries - 1) + execution_time) / total_queries
        self.performance_stats['avg_query_time'] = new_avg
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        cache_hit_rate = 0.0
        if self.performance_stats['total_queries'] > 0:
            cache_hit_rate = self.performance_stats['cache_hits'] / self.performance_stats['total_queries']
        
        return {
            **self.performance_stats,
            'cache_hit_rate': cache_hit_rate,
            'cache_size': len(self.cache),
            'cache_ttl': self.cache_ttl
        }
    
    def clear_cache(self) -> None:
        """清除所有缓存"""
        self.cache.clear()
        logger.info("神奇排序缓存已清除")
    
    def preload_top_stocks(self, db: Session, limit: int = 50) -> None:
        """预加载热门股票数据"""
        try:
            cache_key = self._generate_cache_key("magic_sort", 1, limit)
            if not self._get_from_cache(cache_key):
                logger.info(f"预加载前{limit}只神奇排序股票")
                # 触发缓存加载
                import asyncio
                asyncio.create_task(self.get_rankings_optimized(db, "magic_sort", 1, limit))
        except Exception as e:
            logger.warning(f"预加载失败: {e}")


# 创建全局服务实例
magic_sort_service = MagicSortService()
