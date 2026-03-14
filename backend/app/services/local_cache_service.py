"""
本地缓存数据源服务
=================

基于数据库现有K线数据的本地数据源服务，当外部数据源不可用时使用。

功能特性：
1. 从数据库读取现有K线数据
2. 数据格式标准化
3. 高性能和低延迟
4. 作为外部数据源的备用方案

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-20
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

from app.services.data_source_manager import DataSourceInterface, DataSourceType
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)


class LocalCacheService(DataSourceInterface):
    """本地缓存数据源服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("本地缓存数据源服务初始化完成")
    
    def get_source_type(self) -> DataSourceType:
        """获取数据源类型"""
        return DataSourceType.LOCAL_CACHE
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            db = SessionLocal()
            try:
                # 检查数据库连接和数据可用性
                from sqlalchemy import text
                result = db.execute(text('SELECT COUNT(*) FROM stock_kline_data'))
                count = result.scalar()
                return count > 0
            finally:
                db.close()
        except Exception as e:
            self.logger.error(f"本地缓存健康检查失败: {e}")
            return False
    
    async def get_kline_data(self, stock_code: str, period: str = "daily", 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: int = 1000) -> Dict[str, Any]:
        """获取K线数据"""
        try:
            db = SessionLocal()
            try:
                # 构建查询
                from sqlalchemy import text
                
                # 设置默认日期范围
                if not start_date:
                    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
                if not end_date:
                    end_date = datetime.now().strftime('%Y-%m-%d')
                
                # 查询K线数据
                query = text("""
                    SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
                    FROM stock_kline_data 
                    WHERE stock_code = :stock_code 
                    AND trade_date >= :start_date 
                    AND trade_date <= :end_date
                    ORDER BY trade_date DESC
                    LIMIT :limit
                """)
                
                result = db.execute(query, {
                    'stock_code': stock_code,
                    'start_date': start_date,
                    'end_date': end_date,
                    'limit': limit
                })
                
                kline_data = []
                for row in result.fetchall():
                    kline_data.append({
                        'trade_date': row[0].strftime('%Y-%m-%d') if row[0] else '',
                        'open_price': float(row[1]) if row[1] else 0,
                        'close_price': float(row[2]) if row[2] else 0,
                        'high_price': float(row[3]) if row[3] else 0,
                        'low_price': float(row[4]) if row[4] else 0,
                        'volume': int(row[5]) if row[5] else 0,
                        'turnover': float(row[6]) if row[6] else 0,
                        'stock_code': stock_code,
                        'source': 'local_cache'
                    })
                
                self.logger.info(f"本地缓存获取K线数据成功: {stock_code}, 数据量: {len(kline_data)}")
                
                return {
                    'success': True,
                    'data': kline_data,
                    'source': 'local_cache',
                    'count': len(kline_data)
                }
                
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"本地缓存获取K线数据失败 {stock_code}: {e}")
            raise
    
    async def get_stock_basic_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        try:
            db = SessionLocal()
            try:
                from sqlalchemy import text
                
                # 查询股票基本信息
                query = text("""
                    SELECT stock_code, stock_name, market_cap, pe_ratio, pb_ratio
                    FROM stocks 
                    WHERE stock_code = :stock_code
                """)
                
                result = db.execute(query, {'stock_code': stock_code})
                row = result.fetchone()
                
                if row:
                    return {
                        'success': True,
                        'data': {
                            'stock_code': row[0],
                            'stock_name': row[1],
                            'market_cap': float(row[2]) if row[2] else 0,
                            'pe_ratio': float(row[3]) if row[3] else 0,
                            'pb_ratio': float(row[4]) if row[4] else 0
                        },
                        'source': 'local_cache'
                    }
                else:
                    return {
                        'success': False,
                        'data': None,
                        'source': 'local_cache',
                        'error': '股票信息不存在'
                    }
                    
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"本地缓存获取股票基本信息失败 {stock_code}: {e}")
            raise
    
    async def get_data_coverage(self, stock_code: str, period: str = "daily") -> Dict[str, Any]:
        """获取数据覆盖统计"""
        try:
            db = SessionLocal()
            try:
                from sqlalchemy import text
                
                query = text("""
                    SELECT 
                        stock_code, period, total_days, covered_days, 
                        coverage_rate, earliest_date, latest_date, 
                        last_update_date, quality_score
                    FROM stock_data_coverage
                    WHERE stock_code = :stock_code AND period = :period
                """)
                
                result = db.execute(query, {
                    'stock_code': stock_code,
                    'period': period
                })
                
                row = result.fetchone()
                
                if row:
                    return {
                        'success': True,
                        'data': {
                            'stock_code': row[0],
                            'period': row[1],
                            'total_days': row[2],
                            'covered_days': row[3],
                            'coverage_rate': float(row[4]) if row[4] else 0,
                            'earliest_date': row[5].strftime('%Y-%m-%d') if row[5] else None,
                            'latest_date': row[6].strftime('%Y-%m-%d') if row[6] else None,
                            'last_update_date': row[7].strftime('%Y-%m-%d') if row[7] else None,
                            'quality_score': float(row[8]) if row[8] else 0
                        }
                    }
                else:
                    # 如果没有统计数据，返回空结果
                    return {
                        'success': True,
                        'data': {
                            'stock_code': stock_code,
                            'period': period,
                            'total_days': 0,
                            'covered_days': 0,
                            'coverage_rate': 0,
                            'earliest_date': None,
                            'latest_date': None,
                            'last_update_date': None,
                            'quality_score': 0
                        }
                    }
                    
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"获取数据覆盖统计失败 {stock_code}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def get_all_stocks_coverage(self) -> Dict[str, Any]:
        """获取所有股票的数据覆盖统计"""
        try:
            db = SessionLocal()
            try:
                from sqlalchemy import text
                
                query = text("""
                    SELECT 
                        stock_code,
                        COUNT(*) as total_periods,
                        SUM(covered_days) as total_covered_days,
                        AVG(coverage_rate) as avg_coverage_rate,
                        AVG(quality_score) as avg_quality_score,
                        MIN(earliest_date) as earliest_date,
                        MAX(latest_date) as latest_date
                    FROM stock_data_coverage
                    GROUP BY stock_code
                    ORDER BY avg_coverage_rate DESC
                """)
                
                result = db.execute(query)
                
                stocks_data = []
                for row in result.fetchall():
                    stocks_data.append({
                        'stock_code': row[0],
                        'total_periods': row[1],
                        'total_covered_days': row[2],
                        'avg_coverage_rate': float(row[3]) if row[3] else 0,
                        'avg_quality_score': float(row[4]) if row[4] else 0,
                        'earliest_date': row[5].strftime('%Y-%m-%d') if row[5] else None,
                        'latest_date': row[6].strftime('%Y-%m-%d') if row[6] else None
                    })
                
                return {
                    'success': True,
                    'data': stocks_data,
                    'count': len(stocks_data)
                }
                    
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"获取所有股票数据覆盖统计失败: {e}")
            return {
                'success': False,
                'error': str(e)
            }


# 创建全局实例
local_cache_service = LocalCacheService()
