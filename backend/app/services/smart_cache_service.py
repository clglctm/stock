"""
智能缓存服务
=============

提供智能的K线数据缓存机制，根据数据类型和周期动态设置TTL，
减少对AkShare的实时请求，降低IP封禁风险。

功能特性：
1. 根据数据类型和周期动态计算TTL
2. 缓存有效性检查
3. 支持日期范围查询
4. 自动缓存更新
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from app.models.stock import StockKlineData
from app.core.config_manager import config_manager

logger = logging.getLogger(__name__)


class SmartCacheService:
    """智能缓存服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self._load_cache_config()
    
    def _load_cache_config(self):
        """从配置加载缓存TTL设置"""
        try:
            anti_ban_config = config_manager.get_config('akshare_anti_ban', {})
            self.cache_enabled = anti_ban_config.get('cache_enabled', True)
            self.cache_ttl_daily = anti_ban_config.get('cache_ttl_daily', 3600)  # 日线数据1小时
            self.cache_ttl_minute = anti_ban_config.get('cache_ttl_minute', 300)  # 分钟数据5分钟
            self.cache_ttl_financial = anti_ban_config.get('cache_ttl_financial', 86400)  # 财务数据24小时
        except Exception as e:
            logger.warning(f"加载缓存配置失败，使用默认值: {e}")
            self.cache_enabled = True
            self.cache_ttl_daily = 3600
            self.cache_ttl_minute = 300
            self.cache_ttl_financial = 86400
    
    def _calculate_ttl(self, data_type: str, period: str) -> int:
        """
        根据数据类型和周期计算TTL（秒）
        
        Args:
            data_type: 数据类型（kline/financial）
            period: 数据周期（daily/weekly/monthly/minute等）
            
        Returns:
            int: TTL秒数
        """
        if data_type == 'financial':
            return self.cache_ttl_financial
        
        if period in ['daily', 'weekly', 'monthly', 'quarterly', 'yearly']:
            return self.cache_ttl_daily
        elif period in ['1min', '5min', '15min', '30min', '60min']:
            return self.cache_ttl_minute
        else:
            # 默认使用日线TTL
            return self.cache_ttl_daily
    
    async def get_cached_kline_data(
        self, 
        stock_code: str, 
        period: str, 
        start_date: Optional[str] = None, 
        end_date: Optional[str] = None,
        limit: Optional[int] = None
    ) -> Optional[List[Dict[str, Any]]]:
        """
        从缓存获取K线数据
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）
            limit: 限制返回数量
            
        Returns:
            Optional[List[Dict]]: K线数据列表，如果缓存无效或不存在则返回None
        """
        if not self.cache_enabled:
            return None
        
        try:
            # 检查缓存有效性
            ttl = self._calculate_ttl('kline', period)
            if not await self.is_cache_valid(stock_code, period, ttl):
                logger.debug(f"缓存已过期: {stock_code}, period={period}")
                return None
            
            # 构建查询
            query = self.db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == period
                )
            )
            
            # 添加日期过滤
            if start_date:
                try:
                    start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
                    query = query.filter(StockKlineData.trade_date >= start_dt)
                except ValueError:
                    logger.warning(f"开始日期格式错误: {start_date}")
            
            if end_date:
                try:
                    end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
                    query = query.filter(StockKlineData.trade_date <= end_dt)
                except ValueError:
                    logger.warning(f"结束日期格式错误: {end_date}")
            
            # 按日期降序排序
            query = query.order_by(desc(StockKlineData.trade_date))
            
            # 限制数量
            if limit:
                query = query.limit(limit)
            
            # 执行查询
            kline_records = query.all()
            
            if not kline_records:
                logger.debug(f"缓存中无数据: {stock_code}, period={period}")
                return None
            
            # 转换为字典列表
            kline_data = []
            for record in kline_records:
                kline_data.append({
                    'trade_date': record.trade_date.strftime('%Y-%m-%d') if record.trade_date else None,
                    'open_price': float(record.open_price) if record.open_price else 0.0,
                    'close_price': float(record.close_price) if record.close_price else 0.0,
                    'high_price': float(record.high_price) if record.high_price else 0.0,
                    'low_price': float(record.low_price) if record.low_price else 0.0,
                    'volume': int(record.volume) if record.volume else 0,
                    'turnover': float(record.turnover) if record.turnover else 0.0
                })
            
            logger.info(f"从缓存获取K线数据: {stock_code}, period={period}, 数量={len(kline_data)}")
            return kline_data
            
        except Exception as e:
            logger.error(f"获取缓存K线数据失败: {stock_code}, period={period}, 错误: {e}")
            return None
    
    async def cache_kline_data(
        self, 
        stock_code: str, 
        period: str, 
        data: List[Dict[str, Any]], 
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """
        缓存K线数据到数据库
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            data: K线数据列表
            ttl_seconds: TTL秒数（如果为None则自动计算）
            
        Returns:
            bool: 缓存是否成功
        """
        if not self.cache_enabled:
            return False
        
        try:
            if not data:
                return False
            
            # 如果没有指定TTL，自动计算
            if ttl_seconds is None:
                ttl_seconds = self._calculate_ttl('kline', period)
            
            saved_count = 0
            for data_item in data:
                try:
                    # 解析日期
                    trade_date_str = data_item.get('trade_date')
                    if not trade_date_str:
                        continue
                    
                    if isinstance(trade_date_str, str):
                        trade_date = datetime.strptime(trade_date_str, '%Y-%m-%d').date()
                    elif isinstance(trade_date_str, date):
                        trade_date = trade_date_str
                    else:
                        continue
                    
                    # 检查是否已存在
                    existing_record = self.db.query(StockKlineData).filter(
                        and_(
                            StockKlineData.stock_code == stock_code,
                            StockKlineData.period == period,
                            StockKlineData.trade_date == trade_date
                        )
                    ).first()
                    
                    if existing_record:
                        # 更新现有记录
                        existing_record.open_price = data_item.get('open_price', 0)
                        existing_record.close_price = data_item.get('close_price', 0)
                        existing_record.high_price = data_item.get('high_price', 0)
                        existing_record.low_price = data_item.get('low_price', 0)
                        existing_record.volume = data_item.get('volume', 0)
                        existing_record.turnover = data_item.get('turnover', 0)
                        existing_record.updated_at = datetime.now()
                    else:
                        # 创建新记录
                        new_record = StockKlineData(
                            stock_code=stock_code,
                            period=period,
                            trade_date=trade_date,
                            open_price=data_item.get('open_price', 0),
                            close_price=data_item.get('close_price', 0),
                            high_price=data_item.get('high_price', 0),
                            low_price=data_item.get('low_price', 0),
                            volume=data_item.get('volume', 0),
                            turnover=data_item.get('turnover', 0),
                            created_at=datetime.now(),
                            updated_at=datetime.now()
                        )
                        self.db.add(new_record)
                    
                    saved_count += 1
                    
                except Exception as e:
                    logger.warning(f"缓存单条K线数据失败: {e}")
                    continue
            
            # 提交事务
            self.db.commit()
            logger.info(f"K线数据缓存成功: {stock_code}, period={period}, 数量={saved_count}")
            return True
            
        except Exception as e:
            logger.error(f"缓存K线数据失败: {stock_code}, period={period}, 错误: {e}")
            self.db.rollback()
            return False
    
    async def is_cache_valid(
        self, 
        stock_code: str, 
        period: str, 
        max_age_seconds: int
    ) -> bool:
        """
        检查缓存是否有效
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            max_age_seconds: 最大缓存年龄（秒）
            
        Returns:
            bool: 缓存是否有效
        """
        try:
            # 查询最新的缓存记录
            latest_record = self.db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == period
                )
            ).order_by(desc(StockKlineData.updated_at)).first()
            
            if not latest_record:
                return False
            
            # 检查更新时间
            if latest_record.updated_at:
                age_seconds = (datetime.now() - latest_record.updated_at).total_seconds()
                return age_seconds < max_age_seconds
            
            # 如果没有更新时间，使用创建时间
            if latest_record.created_at:
                age_seconds = (datetime.now() - latest_record.created_at).total_seconds()
                return age_seconds < max_age_seconds
            
            return False
            
        except Exception as e:
            logger.error(f"检查缓存有效性失败: {stock_code}, period={period}, 错误: {e}")
            return False
    
    def get_cache_statistics(self, stock_code: Optional[str] = None) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Args:
            stock_code: 股票代码，如果为None则统计所有
            
        Returns:
            Dict: 统计信息
        """
        try:
            query = self.db.query(StockKlineData)
            if stock_code:
                query = query.filter(StockKlineData.stock_code == stock_code)
            
            total_count = query.count()
            latest_record = query.order_by(desc(StockKlineData.updated_at)).first()
            
            return {
                'total_records': total_count,
                'latest_update': latest_record.updated_at.isoformat() if latest_record and latest_record.updated_at else None,
                'cache_enabled': self.cache_enabled,
                'ttl_daily': self.cache_ttl_daily,
                'ttl_minute': self.cache_ttl_minute
            }
            
        except Exception as e:
            logger.error(f"获取缓存统计信息失败: {e}")
            return {}

