"""
交易数据缓存服务
提供交易数据的缓存存储、查询和管理功能
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, func

from app.models.trading_data_cache import TradingDataCache

logger = logging.getLogger(__name__)


class TradingDataCacheService:
    """交易数据缓存服务"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def store_trading_data(self, stock_code: str, trading_data: Dict[str, Any], 
                               data_source: str = "akshare", confidence_score: float = 1.0) -> bool:
        """
        存储交易数据到缓存
        
        Args:
            stock_code: 股票代码
            trading_data: 交易数据字典
            data_source: 数据来源
            confidence_score: 置信度评分
            
        Returns:
            bool: 存储是否成功
        """
        try:
            # 数据验证：确保数据来源合法
            if not self._validate_data_source(data_source):
                logger.warning(f"拒绝存储数据：非法的数据源 '{data_source}'")
                return False
            
            # 数据验证：确保数据真实性
            if not self._validate_data_authenticity(trading_data, data_source):
                logger.warning(f"拒绝存储数据：数据真实性验证失败")
                return False
            
            # 检查是否已存在相同日期的数据
            existing_data = self.db.query(TradingDataCache).filter(
                and_(
                    TradingDataCache.stock_code == stock_code,
                    TradingDataCache.date == trading_data.get('date')
                )
            ).first()
            
            if existing_data:
                # 更新现有数据
                existing_data.closing_price = trading_data.get('closing_price')
                existing_data.highest_price = trading_data.get('highest_price')
                existing_data.lowest_price = trading_data.get('lowest_price')
                existing_data.trading_volume = trading_data.get('trading_volume')
                existing_data.opening_price = trading_data.get('opening_price')
                existing_data.data_source = data_source
                existing_data.confidence_score = confidence_score
                existing_data.updated_at = datetime.utcnow()
                
                logger.debug(f"更新缓存数据: {stock_code}, 日期: {trading_data.get('date')}")
            else:
                # 创建新数据
                cache_data = TradingDataCache(
                    stock_code=stock_code,
                    date=trading_data.get('date'),
                    closing_price=trading_data.get('closing_price'),
                    highest_price=trading_data.get('highest_price'),
                    lowest_price=trading_data.get('lowest_price'),
                    trading_volume=trading_data.get('trading_volume'),
                    opening_price=trading_data.get('opening_price'),
                    data_source=data_source,
                    confidence_score=confidence_score
                )
                self.db.add(cache_data)
                
                logger.debug(f"新增缓存数据: {stock_code}, 日期: {trading_data.get('date')}")
            
            self.db.commit()
            return True
            
        except Exception as e:
            logger.error(f"存储交易数据缓存失败: {stock_code}, 错误: {e}")
            self.db.rollback()
            return False
    
    async def get_latest_trading_data(self, stock_code: str, days_back: int = 30) -> Optional[Dict[str, Any]]:
        """
        获取最新的交易数据
        
        Args:
            stock_code: 股票代码
            days_back: 向前查找的天数
            
        Returns:
            Dict: 最新的交易数据，如果没有则返回None
        """
        try:
            # 计算查找的起始日期
            start_date = date.today() - timedelta(days=days_back)
            
            # 查询最新的有效数据
            latest_data = self.db.query(TradingDataCache).filter(
                and_(
                    TradingDataCache.stock_code == stock_code,
                    TradingDataCache.date >= start_date,
                    TradingDataCache.is_valid == 'true'
                )
            ).order_by(desc(TradingDataCache.date)).first()
            
            if latest_data:
                logger.debug(f"从缓存获取最新数据: {stock_code}, 日期: {latest_data.date}")
                return latest_data.to_dict()
            else:
                logger.debug(f"缓存中未找到数据: {stock_code}")
                return None
                
        except Exception as e:
            logger.error(f"获取缓存交易数据失败: {stock_code}, 错误: {e}")
            return None
    
    async def get_trading_data_by_date_range(self, stock_code: str, start_date: date, 
                                           end_date: date) -> List[Dict[str, Any]]:
        """
        获取指定日期范围的交易数据
        
        Args:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            List[Dict]: 交易数据列表
        """
        try:
            data_list = self.db.query(TradingDataCache).filter(
                and_(
                    TradingDataCache.stock_code == stock_code,
                    TradingDataCache.date >= start_date,
                    TradingDataCache.date <= end_date,
                    TradingDataCache.is_valid == 'true'
                )
            ).order_by(TradingDataCache.date).all()
            
            logger.debug(f"从缓存获取日期范围数据: {stock_code}, 数量: {len(data_list)}")
            return [data.to_dict() for data in data_list]
            
        except Exception as e:
            logger.error(f"获取缓存日期范围数据失败: {stock_code}, 错误: {e}")
            return []
    
    async def get_cache_statistics(self, stock_code: Optional[str] = None) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Args:
            stock_code: 股票代码，如果为None则统计所有
            
        Returns:
            Dict: 统计信息
        """
        try:
            query = self.db.query(TradingDataCache)
            if stock_code:
                query = query.filter(TradingDataCache.stock_code == stock_code)
            
            total_count = query.count()
            latest_date = query.order_by(desc(TradingDataCache.date)).first()
            oldest_date = query.order_by(TradingDataCache.date).first()
            
            # 按数据源统计
            source_stats = self.db.query(
                TradingDataCache.data_source,
                func.count(TradingDataCache.id).label('count')
            )
            if stock_code:
                source_stats = source_stats.filter(TradingDataCache.stock_code == stock_code)
            source_stats = source_stats.group_by(TradingDataCache.data_source).all()
            
            return {
                'total_records': total_count,
                'latest_date': latest_date.date.isoformat() if latest_date else None,
                'oldest_date': oldest_date.date.isoformat() if oldest_date else None,
                'source_distribution': {stat.data_source: stat.count for stat in source_stats}
            }
            
        except Exception as e:
            logger.error(f"获取缓存统计信息失败: {e}")
            return {}
    
    async def cleanup_old_data(self, days_to_keep: int = 365) -> int:
        """
        清理旧数据
        
        Args:
            days_to_keep: 保留天数
            
        Returns:
            int: 清理的记录数
        """
        try:
            cutoff_date = date.today() - timedelta(days=days_to_keep)
            
            deleted_count = self.db.query(TradingDataCache).filter(
                TradingDataCache.date < cutoff_date
            ).delete()
            
            self.db.commit()
            logger.info(f"清理旧缓存数据: {deleted_count} 条记录")
            return deleted_count
            
        except Exception as e:
            logger.error(f"清理旧缓存数据失败: {e}")
            self.db.rollback()
            return 0
    
    def _validate_data_source(self, data_source: str) -> bool:
        """
        验证数据源是否合法
        
        Args:
            data_source: 数据源名称
            
        Returns:
            bool: 是否合法
        """
        # 只允许来自真实外部数据源的数据
        allowed_sources = {
            'akshare',           # AkShare API
            'eastmoney',         # 东方财富API
            'sina',             # 新浪财经API
            'tencent',          # 腾讯财经API
            'netease',          # 网易财经API
            'ifeng',            # 凤凰财经API
            'sohu',             # 搜狐财经API
            'hexun',            # 和讯财经API
            'caijing',          # 财经网API
            'jinrong',          # 金融界API
        }
        
        return data_source.lower() in allowed_sources
    
    def _validate_data_authenticity(self, trading_data: Dict[str, Any], data_source: str) -> bool:
        """
        验证数据真实性
        
        Args:
            trading_data: 交易数据
            data_source: 数据源
            
        Returns:
            bool: 数据是否真实
        """
        try:
            # 检查必要字段
            required_fields = ['date', 'closing_price']
            for field in required_fields:
                if field not in trading_data or trading_data[field] is None:
                    logger.warning(f"数据验证失败：缺少必要字段 '{field}'")
                    return False
            
            # 检查价格合理性
            closing_price = trading_data.get('closing_price')
            if closing_price and (closing_price <= 0 or closing_price > 100000):
                logger.warning(f"数据验证失败：收盘价不合理 {closing_price}")
                return False
            
            # 检查最高价和最低价的逻辑关系
            highest_price = trading_data.get('highest_price')
            lowest_price = trading_data.get('lowest_price')
            
            if highest_price and lowest_price and highest_price < lowest_price:
                logger.warning(f"数据验证失败：最高价 {highest_price} 小于最低价 {lowest_price}")
                return False
            
            if closing_price and highest_price and closing_price > highest_price:
                logger.warning(f"数据验证失败：收盘价 {closing_price} 大于最高价 {highest_price}")
                return False
            
            if closing_price and lowest_price and closing_price < lowest_price:
                logger.warning(f"数据验证失败：收盘价 {closing_price} 小于最低价 {lowest_price}")
                return False
            
            # 检查成交量合理性
            trading_volume = trading_data.get('trading_volume')
            if trading_volume and (trading_volume < 0 or trading_volume > 10000000000):
                logger.warning(f"数据验证失败：成交量不合理 {trading_volume}")
                return False
            
            # 检查日期合理性
            data_date = trading_data.get('date')
            if data_date:
                from datetime import date, timedelta
                today = date.today()
                one_year_ago = today - timedelta(days=365)
                
                if isinstance(data_date, str):
                    data_date = datetime.strptime(data_date, '%Y-%m-%d').date()
                
                if data_date > today:
                    logger.warning(f"数据验证失败：日期 {data_date} 是未来日期")
                    return False
                
                if data_date < one_year_ago:
                    logger.warning(f"数据验证失败：日期 {data_date} 过于久远")
                    return False
            
            logger.debug(f"数据验证通过：{data_source}")
            return True
            
        except Exception as e:
            logger.error(f"数据验证异常: {e}")
            return False


def get_trading_data_cache_service(db: Session) -> TradingDataCacheService:
    """获取交易数据缓存服务实例"""
    return TradingDataCacheService(db)
