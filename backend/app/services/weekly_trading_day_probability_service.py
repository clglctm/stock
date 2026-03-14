"""
每周交易日涨跌概率统计服务
====================

提供每周交易日涨跌概率统计的数据操作和计算功能：
- 从stock_kline_data表统计所有历史数据
- 按星期几分组计算上涨概率和下跌概率
- 更新week_zdtj表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

import logging
from typing import List, Dict, Any
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.week_zdtj import WeekZdtj

logger = logging.getLogger(__name__)


class WeeklyTradingDayProbabilityService:
    """每周交易日涨跌概率统计服务"""
    
    def get_all_data(self, db: Session) -> List[WeekZdtj]:
        """
        获取所有数据（按星期几排序）
        
        Args:
            db: 数据库会话
            
        Returns:
            List[WeekZdtj]: 数据列表
        """
        try:
            results = db.query(WeekZdtj).order_by(WeekZdtj.weekday).all()
            # 将DECIMAL转换为float以确保JSON序列化正常
            for result in results:
                if hasattr(result, 'up_probability') and result.up_probability is not None:
                    result.up_probability = float(result.up_probability)
                if hasattr(result, 'down_probability') and result.down_probability is not None:
                    result.down_probability = float(result.down_probability)
            return results
        except Exception as e:
            logger.error(f"获取每周交易日涨跌概率数据失败: {e}", exc_info=True)
            raise
    
    def update_statistics(self, db: Session) -> Dict[str, Any]:
        """
        更新统计数据
        1. 清空week_zdtj表
        2. 从stock_kline_data表统计所有历史数据
        3. 按星期几分组计算上涨概率和下跌概率
        4. 插入5条记录（周一到周五）
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 包含更新后的数据和统计信息
        """
        try:
            logger.info("开始更新每周交易日涨跌概率统计...")
            
            # 1. 清空表数据
            db.query(WeekZdtj).delete()
            db.commit()
            logger.info("已清空week_zdtj表数据")
            
            # 2. 使用SQL聚合查询统计所有历史数据
            # PostgreSQL的EXTRACT(DOW FROM date)返回：0=周日，1=周一，2=周二，3=周三，4=周四，5=周五，6=周六
            # 我们只统计周一到周五（1-5）
            query = text("""
                SELECT 
                    EXTRACT(DOW FROM trade_date)::INTEGER as weekday,
                    COUNT(*) as total_trading_days,
                    SUM(CASE WHEN close_price > open_price THEN 1 ELSE 0 END) as up_days,
                    SUM(CASE WHEN close_price < open_price THEN 1 ELSE 0 END) as down_days,
                    COUNT(DISTINCT stock_code) as total_stocks
                FROM stock_kline_data
                WHERE period = 'daily'
                  AND open_price IS NOT NULL
                  AND close_price IS NOT NULL
                  AND EXTRACT(DOW FROM trade_date) BETWEEN 1 AND 5
                GROUP BY EXTRACT(DOW FROM trade_date)
                ORDER BY weekday
            """)
            
            result = db.execute(query)
            rows = result.fetchall()
            
            logger.info(f"统计查询完成，获取到 {len(rows)} 条记录")
            
            # 3. 计算概率并插入数据
            inserted_data = []
            total_stocks_all = 0
            total_trading_days_all = 0
            
            # 创建星期几到中文的映射
            weekday_names = {1: '周一', 2: '周二', 3: '周三', 4: '周四', 5: '周五'}
            
            for row in rows:
                weekday = int(row[0])
                total_trading_days = int(row[1])
                up_days = int(row[2])
                down_days = int(row[3])
                total_stocks = int(row[4])
                
                # 计算概率
                if total_trading_days > 0:
                    up_probability = Decimal(str(round(up_days / total_trading_days, 3)))
                    down_probability = Decimal(str(round(down_days / total_trading_days, 3)))
                else:
                    up_probability = Decimal('0.000')
                    down_probability = Decimal('0.000')
                
                # 创建记录
                week_zdtj = WeekZdtj(
                    weekday=weekday,
                    up_probability=up_probability,
                    down_probability=down_probability,
                    total_trading_days=total_trading_days,
                    up_days=up_days,
                    down_days=down_days,
                    total_stocks=total_stocks
                )
                
                db.add(week_zdtj)
                
                # 记录插入的数据（转换为字典格式）
                inserted_data.append({
                    'weekday': weekday,
                    'weekday_name': weekday_names.get(weekday, f'周{weekday}'),
                    'up_probability': float(up_probability),
                    'down_probability': float(down_probability),
                    'total_trading_days': total_trading_days,
                    'up_days': up_days,
                    'down_days': down_days,
                    'total_stocks': total_stocks
                })
                
                total_stocks_all = max(total_stocks_all, total_stocks)  # 取最大值（因为不同星期几可能有不同的股票数量）
                total_trading_days_all += total_trading_days
            
            # 4. 如果某些星期几没有数据，插入默认记录
            existing_weekdays = {row[0] for row in rows}
            for weekday in range(1, 6):
                if weekday not in existing_weekdays:
                    week_zdtj = WeekZdtj(
                        weekday=weekday,
                        up_probability=Decimal('0.000'),
                        down_probability=Decimal('0.000'),
                        total_trading_days=0,
                        up_days=0,
                        down_days=0,
                        total_stocks=0
                    )
                    db.add(week_zdtj)
                    logger.warning(f"星期{weekday}没有数据，插入默认记录")
            
            # 提交事务
            db.commit()
            logger.info(f"成功插入 {len(inserted_data)} 条记录到week_zdtj表")
            
            # 5. 获取更新后的数据并返回结果
            all_data = self.get_all_data(db)
            
            # 计算总体统计信息
            statistics = {
                'total_stocks': total_stocks_all,
                'total_trading_days': total_trading_days_all,
                'total_up_days': sum(d['up_days'] for d in inserted_data),
                'total_down_days': sum(d['down_days'] for d in inserted_data),
                'weekday_count': len(inserted_data)
            }
            
            return {
                'success': True,
                'message': '统计数据更新成功',
                'data': all_data,
                'statistics': statistics
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"更新每周交易日涨跌概率统计失败: {e}", exc_info=True)
            raise


# 创建服务实例
weekly_trading_day_probability_service = WeeklyTradingDayProbabilityService()

