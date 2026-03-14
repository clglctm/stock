"""
每月涨跌概率统计服务
====================

提供每月涨跌概率统计的数据操作和计算功能：
- 从stock_kline_data表统计最近3年的数据
- 按月份分组计算上涨概率和下跌概率
- 更新month_zdtj表

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-29
"""

import logging
from typing import List, Dict, Any
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.month_zdtj import MonthZdtj

logger = logging.getLogger(__name__)


class MonthlyTradingDayProbabilityService:
    """每月涨跌概率统计服务"""
    
    def get_all_data(self, db: Session) -> List[MonthZdtj]:
        """
        获取所有数据（按月份排序）
        
        Args:
            db: 数据库会话
            
        Returns:
            List[MonthZdtj]: 数据列表
        """
        try:
            results = db.query(MonthZdtj).order_by(MonthZdtj.month).all()
            # 将DECIMAL转换为float以确保JSON序列化正常
            for result in results:
                if hasattr(result, 'up_probability') and result.up_probability is not None:
                    result.up_probability = float(result.up_probability)
                if hasattr(result, 'down_probability') and result.down_probability is not None:
                    result.down_probability = float(result.down_probability)
            return results
        except Exception as e:
            logger.error(f"获取每月涨跌概率数据失败: {e}", exc_info=True)
            raise
    
    def update_statistics(self, db: Session) -> Dict[str, Any]:
        """
        更新统计数据
        1. 清空month_zdtj表
        2. 从stock_kline_data表统计最近3年的数据
        3. 按月份分组计算上涨概率和下跌概率
        4. 插入12条记录（1月到12月）
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 包含更新后的数据和统计信息
        """
        try:
            logger.info("开始更新每月涨跌概率统计...")
            
            # 1. 清空表数据
            db.query(MonthZdtj).delete()
            db.commit()
            logger.info("已清空month_zdtj表数据")
            
            # 2. 使用SQL聚合查询统计最近3年的数据
            # EXTRACT(MONTH FROM date)返回：1=1月，2=2月，...，12=12月
            query = text("""
                SELECT 
                    EXTRACT(MONTH FROM trade_date)::INTEGER as month,
                    COUNT(*) as total_trading_days,
                    SUM(CASE WHEN close_price > open_price THEN 1 ELSE 0 END) as up_days,
                    SUM(CASE WHEN close_price < open_price THEN 1 ELSE 0 END) as down_days,
                    COUNT(DISTINCT stock_code) as total_stocks
                FROM stock_kline_data
                WHERE period = 'daily'
                  AND open_price IS NOT NULL
                  AND close_price IS NOT NULL
                  AND trade_date >= CURRENT_DATE - INTERVAL '3 years'
                GROUP BY EXTRACT(MONTH FROM trade_date)
                ORDER BY month
            """)
            
            result = db.execute(query)
            rows = result.fetchall()
            
            logger.info(f"统计查询完成，获取到 {len(rows)} 条记录")
            
            # 3. 计算概率并插入数据
            inserted_data = []
            total_stocks_all = 0
            total_trading_days_all = 0
            
            # 创建月份到中文的映射
            month_names = {1: '1月', 2: '2月', 3: '3月', 4: '4月', 5: '5月', 6: '6月',
                          7: '7月', 8: '8月', 9: '9月', 10: '10月', 11: '11月', 12: '12月'}
            
            for row in rows:
                month = int(row[0])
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
                month_zdtj = MonthZdtj(
                    month=month,
                    up_probability=up_probability,
                    down_probability=down_probability,
                    total_trading_days=total_trading_days,
                    up_days=up_days,
                    down_days=down_days,
                    total_stocks=total_stocks
                )
                
                db.add(month_zdtj)
                
                # 记录插入的数据（转换为字典格式）
                inserted_data.append({
                    'month': month,
                    'month_name': month_names.get(month, f'{month}月'),
                    'up_probability': float(up_probability),
                    'down_probability': float(down_probability),
                    'total_trading_days': total_trading_days,
                    'up_days': up_days,
                    'down_days': down_days,
                    'total_stocks': total_stocks
                })
                
                total_stocks_all = max(total_stocks_all, total_stocks)  # 取最大值（因为不同月份可能有不同的股票数量）
                total_trading_days_all += total_trading_days
            
            # 4. 如果某些月份没有数据，插入默认记录
            existing_months = {row[0] for row in rows}
            for month in range(1, 13):
                if month not in existing_months:
                    month_zdtj = MonthZdtj(
                        month=month,
                        up_probability=Decimal('0.000'),
                        down_probability=Decimal('0.000'),
                        total_trading_days=0,
                        up_days=0,
                        down_days=0,
                        total_stocks=0
                    )
                    db.add(month_zdtj)
                    logger.warning(f"{month}月没有数据，插入默认记录")
            
            # 提交事务
            db.commit()
            logger.info(f"成功插入 {len(inserted_data)} 条记录到month_zdtj表")
            
            # 5. 获取更新后的数据并返回结果
            all_data = self.get_all_data(db)
            
            # 计算总体统计信息
            statistics = {
                'total_stocks': total_stocks_all,
                'total_trading_days': total_trading_days_all,
                'total_up_days': sum(d['up_days'] for d in inserted_data),
                'total_down_days': sum(d['down_days'] for d in inserted_data),
                'month_count': len(inserted_data)
            }
            
            return {
                'success': True,
                'message': '统计数据更新成功',
                'data': all_data,
                'statistics': statistics
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"更新每月涨跌概率统计失败: {e}", exc_info=True)
            raise


# 创建服务实例
monthly_trading_day_probability_service = MonthlyTradingDayProbabilityService()
