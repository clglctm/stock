#!/usr/bin/env python3
"""
数据污染检查脚本
==================
检查所有表中的股票代码和股票名称是否与stocks表一致

作者: 股票分析大师团队
创建时间: 2025-10-10
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import Dict, List, Tuple

# 设置数据库URL
DATABASE_URL = "postgresql://chenli:011235@localhost:5432/stock_analysis"

def get_stock_name_mapping(engine) -> Dict[str, str]:
    """
    从stocks表获取正确的股票代码-名称映射
    
    Returns:
        Dict[股票代码, 股票名称]
    """
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT code, name FROM stocks ORDER BY code
        """))
        return {row[0]: row[1] for row in result}


def check_table_pollution(
    engine, 
    table_name: str, 
    stock_mapping: Dict[str, str]
) -> Tuple[int, List[Dict]]:
    """
    检查指定表中的数据污染情况
    
    Args:
        engine: 数据库引擎
        table_name: 表名
        stock_mapping: 正确的股票代码-名称映射
        
    Returns:
        (总记录数, 污染记录列表)
    """
    print(f"\n{'='*60}")
    print(f"检查表: {table_name}")
    print(f"{'='*60}")
    
    with engine.connect() as conn:
        # 检查表是否存在
        check_table = conn.execute(text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = :table_name
            )
        """), {"table_name": table_name})
        
        if not check_table.scalar():
            print(f"⚠️  表 {table_name} 不存在，跳过")
            return 0, []
        
        # 获取总记录数
        total_count = conn.execute(text(f"""
            SELECT COUNT(*) FROM {table_name}
        """)).scalar()
        
        print(f"📊 总记录数: {total_count}")
        
        if total_count == 0:
            print(f"✅ 表为空，无需检查")
            return 0, []
        
        # 查询所有记录的股票代码和名称
        result = conn.execute(text(f"""
            SELECT stock_code, stock_name 
            FROM {table_name}
            WHERE stock_code IS NOT NULL
        """))
        
        polluted_records = []
        correct_count = 0
        not_in_stocks = 0
        
        for row in result:
            stock_code = row[0]
            stock_name = row[1]
            
            # 检查股票代码是否在stocks表中
            if stock_code not in stock_mapping:
                not_in_stocks += 1
                polluted_records.append({
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'correct_name': None,
                    'issue': 'NOT_IN_STOCKS'
                })
                continue
            
            # 检查股票名称是否正确
            correct_name = stock_mapping[stock_code]
            if stock_name != correct_name:
                polluted_records.append({
                    'stock_code': stock_code,
                    'stock_name': stock_name,
                    'correct_name': correct_name,
                    'issue': 'NAME_MISMATCH'
                })
            else:
                correct_count += 1
        
        # 输出统计结果
        print(f"✅ 正确记录: {correct_count}")
        print(f"❌ 名称错误: {len([r for r in polluted_records if r['issue'] == 'NAME_MISMATCH'])}")
        print(f"🗑️  不在stocks表中: {not_in_stocks}")
        
        # 显示污染记录详情（前10条）
        if polluted_records:
            print(f"\n污染记录详情（显示前10条）:")
            for i, record in enumerate(polluted_records[:10], 1):
                if record['issue'] == 'NOT_IN_STOCKS':
                    print(f"  {i}. [{record['stock_code']}] {record['stock_name']} - ⚠️ 不在stocks表中")
                else:
                    print(f"  {i}. [{record['stock_code']}] {record['stock_name']} -> {record['correct_name']}")
            
            if len(polluted_records) > 10:
                print(f"  ... 还有 {len(polluted_records) - 10} 条污染记录")
        
        return total_count, polluted_records


def main():
    """主函数"""
    print("=" * 60)
    print("数据污染检查工具")
    print("=" * 60)
    
    try:
        # 创建数据库引擎
        engine = create_engine(DATABASE_URL, pool_pre_ping=True)
        print(f"✅ 已连接数据库: {DATABASE_URL}")
        
        # 获取stocks表的正确映射
        print("\n📖 正在读取stocks表...")
        stock_mapping = get_stock_name_mapping(engine)
        print(f"✅ 已读取 {len(stock_mapping)} 个股票的正确信息")
        
        # 显示几个示例
        print("\n示例股票:")
        for i, (code, name) in enumerate(list(stock_mapping.items())[:5], 1):
            print(f"  {i}. {code}: {name}")
        
        # 需要检查的表（包含stock_code和stock_name）
        tables_to_check = [
            'stockdatadetail',
            'roc',
            'roe', 
            'magic_sort',
            'knn_predictions',
            'ai_macd_signals',
            'macd_backtest_results',
            'macd_parameter_optimization',
            'analysis_records',
            'ai_analysis_records'
        ]
        
        # 检查每个表
        total_pollution_count = 0
        report = {}
        
        for table_name in tables_to_check:
            total, polluted = check_table_pollution(engine, table_name, stock_mapping)
            report[table_name] = {
                'total': total,
                'polluted_count': len(polluted),
                'polluted_records': polluted
            }
            total_pollution_count += len(polluted)
        
        # 生成总结报告
        print("\n" + "=" * 60)
        print("总结报告")
        print("=" * 60)
        print(f"检查的表数量: {len(tables_to_check)}")
        print(f"发现的污染记录总数: {total_pollution_count}")
        
        print("\n各表污染情况:")
        for table_name, data in report.items():
            if data['total'] > 0:
                pollution_rate = (data['polluted_count'] / data['total'] * 100) if data['total'] > 0 else 0
                status = "🔴" if data['polluted_count'] > 0 else "✅"
                print(f"  {status} {table_name}: {data['polluted_count']}/{data['total']} ({pollution_rate:.1f}%)")
        
        # 保存详细报告到文件
        report_file = "/Users/chenli/Desktop/AI 编程/股票分析/data_pollution_report.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("数据污染详细报告\n")
            f.write("=" * 80 + "\n\n")
            
            for table_name, data in report.items():
                if data['polluted_count'] > 0:
                    f.write(f"\n表: {table_name}\n")
                    f.write(f"总记录数: {data['total']}\n")
                    f.write(f"污染记录数: {data['polluted_count']}\n")
                    f.write("-" * 80 + "\n")
                    
                    for record in data['polluted_records']:
                        if record['issue'] == 'NOT_IN_STOCKS':
                            f.write(f"  [{record['stock_code']}] {record['stock_name']} - ⚠️ 不在stocks表中（待删除）\n")
                        else:
                            f.write(f"  [{record['stock_code']}] {record['stock_name']} -> {record['correct_name']}\n")
                    f.write("\n")
        
        print(f"\n📄 详细报告已保存至: {report_file}")
        
        if total_pollution_count > 0:
            print("\n⚠️  发现数据污染，建议运行清理脚本进行修复")
        else:
            print("\n✅ 未发现数据污染，数据完整性良好")
        
        engine.dispose()
        
    except Exception as e:
        print(f"❌ 检查过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

