#!/usr/bin/env python3
"""
将stock_kline_data表的数据同步到stock_date表
从stock_kline_data读取所有股票的日期范围，并写入stock_date表
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.models.stock import StockKlineData
from app.models.stock_date import StockDate
from app.services.stock_date_service import StockDateService
from sqlalchemy import func, distinct
from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv()

def sync_stock_date_from_kline_data():
    """从stock_kline_data同步数据到stock_date表"""
    print("=" * 80)
    print("开始同步stock_kline_data数据到stock_date表")
    print("=" * 80)
    
    db = SessionLocal()
    service = StockDateService(db=db)
    
    try:
        # 1. 查询stock_kline_data表中所有唯一的股票代码和周期组合
        print("\n步骤1: 查询stock_kline_data表中的股票列表...")
        stock_periods = db.query(
            StockKlineData.stock_code,
            StockKlineData.period
        ).distinct().all()
        
        print(f"找到 {len(stock_periods)} 个股票-周期组合")
        
        if len(stock_periods) == 0:
            print("⚠️  stock_kline_data表中没有数据，无需同步")
            return True
        
        total_updated = 0
        total_created = 0
        total_failed = 0
        
        # 2. 遍历每个股票-周期组合，计算日期范围和记录数
        print("\n步骤2: 计算每个股票的日期范围...")
        for idx, (stock_code, period) in enumerate(stock_periods, 1):
            try:
                # 查询该股票在该周期下的最小最大日期和记录数
                stats = db.query(
                    func.min(StockKlineData.trade_date).label('min_date'),
                    func.max(StockKlineData.trade_date).label('max_date'),
                    func.count(StockKlineData.id).label('count')
                ).filter(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == period
                ).first()
                
                if not stats or not stats.min_date or not stats.max_date:
                    print(f"  ⚠️  [{idx}/{len(stock_periods)}] {stock_code} ({period}): 无有效数据")
                    continue
                
                start_date = stats.min_date
                end_date = stats.max_date
                record_count = stats.count
                
                # 3. 检查stock_date表中是否已存在该记录
                existing = db.query(StockDate).filter(
                    StockDate.stock_code == stock_code,
                    StockDate.period == period,
                    StockDate.status == 'active'
                ).first()
                
                if existing:
                    # 已存在，更新记录
                    existing.start_date = start_date
                    existing.end_date = end_date
                    existing.record_count = record_count
                    existing.updated_at = datetime.now()
                    db.commit()
                    total_updated += 1
                    print(f"  ✅ [{idx}/{len(stock_periods)}] {stock_code} ({period}): 更新日期范围 {start_date} 到 {end_date}, 记录数: {record_count}")
                else:
                    # 不存在，创建新记录
                    segment = service.add_time_segment(
                        stock_code=stock_code,
                        period=period,
                        start_date=start_date,
                        end_date=end_date,
                        record_count=record_count,
                        db=db
                    )
                    total_created += 1
                    print(f"  ✅ [{idx}/{len(stock_periods)}] {stock_code} ({period}): 创建日期范围 {start_date} 到 {end_date}, 记录数: {record_count}")
                    
            except Exception as e:
                total_failed += 1
                print(f"  ❌ [{idx}/{len(stock_periods)}] {stock_code} ({period}): 处理失败 - {str(e)}")
                db.rollback()
                continue
        
        # 4. 总结
        print("\n" + "=" * 80)
        print("同步完成!")
        print(f"  总共处理: {len(stock_periods)} 个股票-周期组合")
        print(f"  新建记录: {total_created} 条")
        print(f"  更新记录: {total_updated} 条")
        print(f"  失败记录: {total_failed} 条")
        print("=" * 80)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 同步过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        return False
        
    finally:
        db.close()

if __name__ == '__main__':
    success = sync_stock_date_from_kline_data()
    sys.exit(0 if success else 1)

