#!/usr/bin/env python3
"""
stock_kline_data表重复数据检查脚本
==================================
检查stock_kline_data表中是否存在重复数据

重复数据标准：
1. 违反唯一约束的重复：同一股票代码、同一周期、同一日期有多条记录
2. 同一支股票在同一天有多条记录（不考虑周期）

作者: 股票分析大师团队
创建时间: 2025-01-16
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import Dict, List, Tuple
from collections import defaultdict
from datetime import datetime

# 设置数据库URL
DATABASE_URL = "postgresql://chenli:011235@localhost:5432/stock_analysis"

def check_unique_constraint_violations(engine) -> Tuple[int, List[Dict]]:
    """
    检查是否违反唯一约束（同一股票代码、同一周期、同一日期有多条记录）
    
    这个检查理论上不应该找到任何记录，因为数据库有UNIQUE(stock_code, period, trade_date)约束
    但如果约束被禁用或出现异常，可能会有重复数据
    
    Returns:
        (重复记录数, 重复记录详情列表)
    """
    print(f"\n{'='*60}")
    print(f"检查1: 违反唯一约束的重复数据")
    print(f"标准: 同一股票代码 + 同一周期 + 同一日期有多条记录")
    print(f"{'='*60}")
    
    with engine.connect() as conn:
        # 查找违反唯一约束的重复数据
        query = text("""
            SELECT 
                stock_code,
                period,
                trade_date,
                COUNT(*) as duplicate_count
            FROM stock_kline_data
            GROUP BY stock_code, period, trade_date
            HAVING COUNT(*) > 1
            ORDER BY duplicate_count DESC, stock_code, trade_date
        """)
        
        result = conn.execute(query)
        rows = result.fetchall()
        
        if not rows:
            print("✅ 未发现违反唯一约束的重复数据")
            print("   说明：所有记录的 (stock_code, period, trade_date) 组合都是唯一的")
            return 0, []
        
        print(f"⚠️  发现 {len(rows)} 组违反唯一约束的重复数据：")
        
        duplicate_details = []
        total_duplicate_records = 0
        
        for row in rows:
            stock_code, period, trade_date, duplicate_count = row
            total_duplicate_records += duplicate_count
            
            # 获取这些重复记录的详细信息
            detail_query = text("""
                SELECT 
                    id,
                    stock_code,
                    period,
                    trade_date,
                    open_price,
                    close_price,
                    high_price,
                    low_price,
                    volume,
                    turnover,
                    source,
                    created_at,
                    updated_at
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                  AND period = :period
                  AND trade_date = :trade_date
                ORDER BY created_at DESC
            """)
            
            detail_result = conn.execute(detail_query, {
                'stock_code': stock_code,
                'period': period,
                'trade_date': trade_date
            })
            
            detail_rows = detail_result.fetchall()
            
            duplicate_info = {
                'stock_code': stock_code,
                'period': period,
                'trade_date': trade_date.strftime('%Y-%m-%d'),
                'duplicate_count': duplicate_count,
                'records': []
            }
            
            for detail_row in detail_rows:
                record = {
                    'id': detail_row[0],
                    'open_price': float(detail_row[3]) if detail_row[3] else None,
                    'close_price': float(detail_row[4]) if detail_row[4] else None,
                    'high_price': float(detail_row[5]) if detail_row[5] else None,
                    'low_price': float(detail_row[6]) if detail_row[6] else None,
                    'volume': detail_row[7],
                    'turnover': float(detail_row[8]) if detail_row[8] else None,
                    'source': detail_row[9],
                    'created_at': detail_row[10].strftime('%Y-%m-%d %H:%M:%S') if detail_row[10] else None,
                    'updated_at': detail_row[11].strftime('%Y-%m-%d %H:%M:%S') if detail_row[11] else None,
                }
                duplicate_info['records'].append(record)
            
            duplicate_details.append(duplicate_info)
            
            print(f"\n  股票代码: {stock_code}, 周期: {period}, 日期: {trade_date}")
            print(f"  重复次数: {duplicate_count} 条记录")
            print(f"  记录详情:")
            for idx, record in enumerate(duplicate_info['records'], 1):
                print(f"    记录 {idx}:")
                print(f"      ID: {record['id']}")
                print(f"      价格: 开盘={record['open_price']}, 收盘={record['close_price']}, 最高={record['high_price']}, 最低={record['low_price']}")
                print(f"      成交量: {record['volume']}, 成交额: {record['turnover']}")
                print(f"      数据来源: {record['source']}")
                print(f"      创建时间: {record['created_at']}, 更新时间: {record['updated_at']}")
        
        print(f"\n📊 统计信息:")
        print(f"  重复组合数: {len(rows)}")
        print(f"  总重复记录数: {total_duplicate_records}")
        print(f"  正常记录数: {total_duplicate_records - len(rows)}")
        
        return total_duplicate_records, duplicate_details


def check_same_day_multiple_records(engine) -> Tuple[int, List[Dict]]:
    """
    检查同一支股票在同一天有多条记录（不考虑周期）
    
    这是用户定义的重复标准：同一支股票在同一天有多条记录
    注意：这种情况可能是正常的，因为可以有daily、weekly等不同周期
    
    Returns:
        (重复记录数, 重复记录详情列表)
    """
    print(f"\n{'='*60}")
    print(f"检查2: 同一股票在同一天有多条记录（不考虑周期）")
    print(f"标准: 同一股票代码 + 同一日期有多条记录（不同周期不算异常）")
    print(f"{'='*60}")
    
    with engine.connect() as conn:
        # 查找同一股票同一天有多条记录的情况
        query = text("""
            SELECT 
                stock_code,
                trade_date,
                COUNT(*) as record_count,
                array_agg(DISTINCT period ORDER BY period) as periods
            FROM stock_kline_data
            GROUP BY stock_code, trade_date
            HAVING COUNT(*) > 1
            ORDER BY record_count DESC, stock_code, trade_date
        """)
        
        result = conn.execute(query)
        rows = result.fetchall()
        
        if not rows:
            print("✅ 未发现同一股票同一天有多条记录的情况")
            return 0, []
        
        print(f"📊 发现 {len(rows)} 个股票-日期组合存在多条记录")
        
        # 统计按记录数分布
        count_distribution = defaultdict(int)
        period_combinations = defaultdict(int)
        
        duplicate_details = []
        total_records = 0
        
        for row in rows:
            stock_code, trade_date, record_count, periods = row
            total_records += record_count
            count_distribution[record_count] += 1
            
            periods_str = ', '.join(periods)
            period_combinations[periods_str] += 1
            
            # 获取这些记录的详细信息
            detail_query = text("""
                SELECT 
                    id,
                    stock_code,
                    period,
                    trade_date,
                    open_price,
                    close_price,
                    volume,
                    source,
                    created_at
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                  AND trade_date = :trade_date
                ORDER BY period, created_at DESC
            """)
            
            detail_result = conn.execute(detail_query, {
                'stock_code': stock_code,
                'trade_date': trade_date
            })
            
            detail_rows = detail_result.fetchall()
            
            duplicate_info = {
                'stock_code': stock_code,
                'trade_date': trade_date.strftime('%Y-%m-%d'),
                'record_count': record_count,
                'periods': periods,
                'records': []
            }
            
            for detail_row in detail_rows:
                record = {
                    'id': detail_row[0],
                    'period': detail_row[2],
                    'open_price': float(detail_row[4]) if detail_row[4] else None,
                    'close_price': float(detail_row[5]) if detail_row[5] else None,
                    'volume': detail_row[6],
                    'source': detail_row[7],
                    'created_at': detail_row[8].strftime('%Y-%m-%d %H:%M:%S') if detail_row[8] else None,
                }
                duplicate_info['records'].append(record)
            
            duplicate_details.append(duplicate_info)
        
        print(f"\n📈 记录数分布:")
        for count in sorted(count_distribution.keys()):
            print(f"  {count} 条记录/天: {count_distribution[count]} 个股票-日期组合")
        
        print(f"\n📊 周期组合分布（前10）:")
        sorted_combinations = sorted(period_combinations.items(), key=lambda x: x[1], reverse=True)[:10]
        for periods_str, count in sorted_combinations:
            print(f"  {periods_str}: {count} 个组合")
        
        print(f"\n🔍 详细信息（前20个示例）:")
        for idx, dup_info in enumerate(duplicate_details[:20], 1):
            print(f"\n  示例 {idx}: 股票代码={dup_info['stock_code']}, 日期={dup_info['trade_date']}")
            print(f"    记录数: {dup_info['record_count']}, 周期: {', '.join(dup_info['periods'])}")
            for rec in dup_info['records']:
                print(f"      - 周期: {rec['period']}, 收盘价: {rec['close_price']}, 来源: {rec['source']}, 创建时间: {rec['created_at']}")
        
        if len(duplicate_details) > 20:
            print(f"\n  ... 还有 {len(duplicate_details) - 20} 个组合未显示")
        
        print(f"\n📊 统计信息:")
        print(f"  总组合数: {len(rows)}")
        print(f"  总记录数: {total_records}")
        print(f"  平均每个组合的记录数: {total_records / len(rows):.2f}")
        
        return total_records, duplicate_details


def check_table_statistics(engine):
    """检查表的基本统计信息"""
    print(f"\n{'='*60}")
    print(f"表统计信息")
    print(f"{'='*60}")
    
    with engine.connect() as conn:
        # 总记录数
        total_query = text("SELECT COUNT(*) FROM stock_kline_data")
        total_count = conn.execute(total_query).scalar()
        print(f"总记录数: {total_count:,}")
        
        # 不同股票数
        stock_query = text("SELECT COUNT(DISTINCT stock_code) FROM stock_kline_data")
        stock_count = conn.execute(stock_query).scalar()
        print(f"不同股票数: {stock_count:,}")
        
        # 不同周期分布
        period_query = text("""
            SELECT period, COUNT(*) as count
            FROM stock_kline_data
            GROUP BY period
            ORDER BY count DESC
        """)
        period_result = conn.execute(period_query)
        print(f"\n周期分布:")
        for row in period_result:
            print(f"  {row[0]}: {row[1]:,} 条记录")
        
        # 日期范围
        date_range_query = text("""
            SELECT 
                MIN(trade_date) as min_date,
                MAX(trade_date) as max_date
            FROM stock_kline_data
        """)
        date_range_result = conn.execute(date_range_query).fetchone()
        if date_range_result and date_range_result[0]:
            print(f"\n日期范围: {date_range_result[0]} 到 {date_range_result[1]}")
        
        # 同一股票同一天平均记录数
        avg_query = text("""
            SELECT 
                AVG(record_count) as avg_count,
                MAX(record_count) as max_count
            FROM (
                SELECT stock_code, trade_date, COUNT(*) as record_count
                FROM stock_kline_data
                GROUP BY stock_code, trade_date
            ) as grouped
        """)
        avg_result = conn.execute(avg_query).fetchone()
        if avg_result:
            print(f"\n同一股票同一天:")
            print(f"  平均记录数: {avg_result[0]:.2f}")
            print(f"  最大记录数: {avg_result[1]}")


def main():
    """主函数"""
    print("="*60)
    print("stock_kline_data 表重复数据检查")
    print("="*60)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # 创建数据库引擎
        engine = create_engine(DATABASE_URL, echo=False)
        
        # 检查表是否存在
        with engine.connect() as conn:
            check_table = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'stock_kline_data'
                )
            """))
            
            if not check_table.scalar():
                print("❌ 错误: stock_kline_data 表不存在")
                sys.exit(1)
        
        # 显示表统计信息
        check_table_statistics(engine)
        
        # 检查1: 违反唯一约束的重复
        violation_count, violation_details = check_unique_constraint_violations(engine)
        
        # 检查2: 同一股票同一天多条记录
        same_day_count, same_day_details = check_same_day_multiple_records(engine)
        
        # 总结
        print(f"\n{'='*60}")
        print(f"检查总结")
        print(f"{'='*60}")
        print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"\n检查结果:")
        print(f"  1. 违反唯一约束的重复: {violation_count} 条记录 ({len(violation_details) if violation_details else 0} 个组合)")
        print(f"  2. 同一股票同一天多条记录: {same_day_count} 条记录 ({len(same_day_details) if same_day_details else 0} 个组合)")
        
        if violation_count > 0:
            print(f"\n⚠️  警告: 发现违反唯一约束的重复数据，这不应该存在！")
            print(f"   建议: 需要清理这些重复数据")
        
        if same_day_count > 0:
            print(f"\nℹ️  提示: 发现同一股票同一天有多条记录")
            print(f"   说明: 这可能是正常的，因为可以有daily、weekly等不同周期")
            print(f"   建议: 检查周期分布是否合理")
        
        if violation_count == 0 and same_day_count == 0:
            print(f"\n✅ 未发现任何重复数据")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

