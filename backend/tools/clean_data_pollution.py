#!/usr/bin/env python3
"""
数据污染清理脚本
==================
以stocks表为基准，清理所有表中的股票代码和股票名称错误数据

作者: 股票分析大师团队
创建时间: 2025-10-10
"""

import sys
import argparse
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import Dict, List, Tuple

# 数据库连接URL
DATABASE_URL = "postgresql://chenli:011235@localhost:5432/stock_analysis"

# 需要清理的表列表
TABLES_TO_CLEAN = [
    'stockdatadetail',
    'roc',
    'roe',
    'magic_sort',
    'knn_predictions'
]


def get_stock_mapping(engine) -> Dict[str, str]:
    """
    从stocks表获取正确的股票代码-名称映射
    
    Args:
        engine: SQLAlchemy Engine对象
        
    Returns:
        Dict[str, str]: 股票代码到股票名称的映射字典
    """
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT code, name FROM stocks ORDER BY code
        """))
        return {row[0]: row[1] for row in result}


def clean_table(session, table_name: str, stock_mapping: Dict[str, str], dry_run: bool) -> Dict:
    """
    清理单个表的数据污染
    
    Args:
        session: SQLAlchemy Session对象
        table_name: 表名
        stock_mapping: 正确的股票代码-名称映射
        dry_run: 是否预览模式（True时不实际执行修改）
        
    Returns:
        Dict: 清理统计信息 {'deleted': int, 'updated': int, 'errors': List[str]}
    """
    stats = {'deleted': 0, 'updated': 0, 'errors': []}
    
    try:
        # 6.1 检查表是否存在
        check_table = session.execute(text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = :table_name
            )
        """), {"table_name": table_name})
        
        if not check_table.scalar():
            stats['errors'].append(f"表 {table_name} 不存在")
            return stats
        
        # 6.2 删除不在stocks表中的记录
        if dry_run:
            # 预览模式：只统计要删除的记录数
            count_result = session.execute(text(f"""
                SELECT COUNT(*) FROM {table_name}
                WHERE stock_code NOT IN (SELECT code FROM stocks)
            """))
            stats['deleted'] = count_result.scalar()
        else:
            # 实际执行删除
            delete_result = session.execute(text(f"""
                DELETE FROM {table_name}
                WHERE stock_code NOT IN (SELECT code FROM stocks)
            """))
            stats['deleted'] = delete_result.rowcount
        
        # 6.3 构建CASE WHEN语句批量更新错误的股票名称
        # 首先查询需要更新的记录
        query_result = session.execute(text(f"""
            SELECT DISTINCT t.stock_code, t.stock_name, s.name
            FROM {table_name} t
            JOIN stocks s ON t.stock_code = s.code
            WHERE t.stock_name != s.name
        """))
        
        updates_needed = list(query_result)
        
        if updates_needed:
            if dry_run:
                # 预览模式：只统计要更新的记录数
                stats['updated'] = len(updates_needed)
            else:
                # 构建CASE WHEN语句
                case_statements = []
                stock_codes_to_update = []
                
                for stock_code, current_name, correct_name in updates_needed:
                    escaped_name = correct_name.replace("'", "''")
                    case_statements.append(f"WHEN '{stock_code}' THEN '{escaped_name}'")
                    stock_codes_to_update.append(f"'{stock_code}'")
                
                if case_statements:
                    update_sql = f"""
                        UPDATE {table_name}
                        SET stock_name = CASE stock_code
                            {' '.join(case_statements)}
                        END
                        WHERE stock_code IN ({', '.join(stock_codes_to_update)})
                    """
                    update_result = session.execute(text(update_sql))
                    stats['updated'] = update_result.rowcount
        
    except Exception as e:
        stats['errors'].append(f"清理表 {table_name} 时发生错误: {str(e)}")
    
    return stats


def execute_cleanup(engine, stock_mapping: Dict[str, str], dry_run: bool) -> Dict:
    """
    在事务中执行所有表的清理
    
    Args:
        engine: SQLAlchemy Engine对象
        stock_mapping: 正确的股票代码-名称映射
        dry_run: 是否预览模式
        
    Returns:
        Dict: 总体清理统计信息
    """
    # 7.1 创建数据库session
    Session = sessionmaker(bind=engine)
    session = Session()
    
    overall_stats = {
        'tables': {},
        'total_deleted': 0,
        'total_updated': 0,
        'success': False,
        'errors': []
    }
    
    try:
        # 7.2 开启事务
        session.begin()
        
        # 7.3 遍历所有表调用clean_table
        for table_name in TABLES_TO_CLEAN:
            print(f"\n{'='*60}")
            print(f"清理表: {table_name}")
            print(f"{'='*60}")
            
            table_stats = clean_table(session, table_name, stock_mapping, dry_run)
            overall_stats['tables'][table_name] = table_stats
            overall_stats['total_deleted'] += table_stats['deleted']
            overall_stats['total_updated'] += table_stats['updated']
            
            if table_stats['errors']:
                overall_stats['errors'].extend(table_stats['errors'])
            
            # 显示统计信息
            if table_stats['errors']:
                for error in table_stats['errors']:
                    print(f"❌ {error}")
            else:
                print(f"🗑️  将删除记录: {table_stats['deleted']}")
                print(f"✏️  将更新记录: {table_stats['updated']}")
        
        # 7.4 如果非dry-run模式，提交事务；否则回滚
        if not dry_run:
            session.commit()
            overall_stats['success'] = True
            print(f"\n✅ 事务已提交，所有更改已保存")
        else:
            session.rollback()
            overall_stats['success'] = True
            print(f"\n⚠️  预览模式：事务已回滚，未实际修改数据")
            
    except Exception as e:
        # 7.5 异常处理和事务回滚
        session.rollback()
        error_msg = f"执行清理时发生错误: {str(e)}"
        overall_stats['errors'].append(error_msg)
        print(f"\n❌ {error_msg}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()
    
    return overall_stats


def verify_cleanup(engine) -> bool:
    """
    验证清理结果
    
    Args:
        engine: SQLAlchemy Engine对象
        
    Returns:
        bool: 是否所有数据都已清理（True表示无污染）
    """
    print(f"\n{'='*60}")
    print("验证清理结果")
    print(f"{'='*60}")
    
    # 8.1 重新运行污染检查逻辑
    stock_mapping = get_stock_mapping(engine)
    total_pollution = 0
    
    for table_name in TABLES_TO_CLEAN:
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
                continue
            
            # 检查不在stocks表中的记录
            not_in_stocks = conn.execute(text(f"""
                SELECT COUNT(*) FROM {table_name}
                WHERE stock_code NOT IN (SELECT code FROM stocks)
            """)).scalar()
            
            # 检查名称不匹配的记录
            name_mismatch = conn.execute(text(f"""
                SELECT COUNT(*) FROM {table_name} t
                JOIN stocks s ON t.stock_code = s.code
                WHERE t.stock_name != s.name
            """)).scalar()
            
            table_pollution = not_in_stocks + name_mismatch
            total_pollution += table_pollution
            
            if table_pollution > 0:
                print(f"❌ {table_name}: 仍有 {table_pollution} 条污染记录")
            else:
                print(f"✅ {table_name}: 数据完整")
    
    # 8.2 返回是否还有污染数据
    if total_pollution == 0:
        print(f"\n✅ 验证通过：所有表的数据都已清理完成")
        return True
    else:
        print(f"\n⚠️  验证失败：仍有 {total_pollution} 条污染记录")
        return False


def generate_cleanup_report(stats: Dict, output_file: str) -> None:
    """
    生成清理报告
    
    Args:
        stats: 清理统计信息
        output_file: 报告文件路径
        
    Returns:
        None
    """
    # 9.1 包含清理时间
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report_lines = [
        "# 数据污染清理报告",
        f"",
        f"**清理时间**: {current_time}",
        f"**清理状态**: {'成功' if stats['success'] else '失败'}",
        f"",
        "---",
        f"",
        "## 总体统计",
        f"",
        f"- **总删除记录数**: {stats['total_deleted']}",
        f"- **总更新记录数**: {stats['total_updated']}",
        f"- **总影响记录数**: {stats['total_deleted'] + stats['total_updated']}",
        f"",
        "---",
        f"",
        "## 各表详细统计",
        f""
    ]
    
    # 9.2 包含每个表的统计信息
    for table_name, table_stats in stats['tables'].items():
        report_lines.extend([
            f"### {table_name}",
            f"",
            f"- 删除记录: {table_stats['deleted']}",
            f"- 更新记录: {table_stats['updated']}",
            f"- 总影响记录: {table_stats['deleted'] + table_stats['updated']}"
        ])
        
        if table_stats['errors']:
            report_lines.append(f"- ⚠️ 错误:")
            for error in table_stats['errors']:
                report_lines.append(f"  - {error}")
        
        report_lines.append(f"")
    
    # 错误信息
    if stats['errors']:
        report_lines.extend([
            "---",
            "",
            "## 错误信息",
            ""
        ])
        for error in stats['errors']:
            report_lines.append(f"- ❌ {error}")
        report_lines.append("")
    
    # 9.3 包含总计数据（已在总体统计中）
    
    # 9.4 写入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report_lines))
    
    print(f"\n📄 清理报告已保存至: {output_file}")


def main():
    """
    主函数
    
    Returns:
        bool: 成功返回True，失败返回False
    """
    # 10.1 解析命令行参数
    parser = argparse.ArgumentParser(description='数据污染清理工具')
    parser.add_argument('--dry-run', action='store_true', help='预览模式，不实际执行修改')
    parser.add_argument('--report', type=str, 
                       default='/Users/chenli/Desktop/AI 编程/股票分析/cleanup_report.md',
                       help='清理报告文件路径')
    args = parser.parse_args()
    
    # 10.2 打印清理工具标题和配置信息
    print("=" * 60)
    print("数据污染清理工具")
    print("=" * 60)
    print(f"数据库: {DATABASE_URL}")
    print(f"模式: {'预览模式 (不会实际修改数据)' if args.dry_run else '执行模式 (将修改数据)'}")
    print(f"报告文件: {args.report}")
    print("=" * 60)
    
    try:
        # 10.3 创建数据库引擎
        engine = create_engine(DATABASE_URL, pool_pre_ping=True)
        print(f"\n✅ 已连接数据库")
        
        # 10.4 获取stocks表的正确映射
        print(f"\n📖 正在读取stocks表的正确映射...")
        stock_mapping = get_stock_mapping(engine)
        
        # 10.5 显示基准数据统计
        print(f"✅ 已读取 {len(stock_mapping)} 个股票的正确信息")
        print(f"\n示例股票:")
        for i, (code, name) in enumerate(list(stock_mapping.items())[:5], 1):
            print(f"  {i}. {code}: {name}")
        
        # 10.6 如果是dry-run模式，显示警告提示
        if args.dry_run:
            print(f"\n⚠️  预览模式：将显示需要清理的数据，但不会实际修改")
        else:
            print(f"\n⚠️  执行模式：将实际修改数据库，请确认后继续")
            response = input("是否继续? (yes/no): ")
            if response.lower() not in ['yes', 'y']:
                print("已取消清理操作")
                return False
        
        # 10.7 调用execute_cleanup执行清理
        print(f"\n开始清理数据...")
        stats = execute_cleanup(engine, stock_mapping, args.dry_run)
        
        # 10.8 显示清理统计结果
        print(f"\n{'='*60}")
        print("清理统计结果")
        print(f"{'='*60}")
        print(f"总删除记录数: {stats['total_deleted']}")
        print(f"总更新记录数: {stats['total_updated']}")
        print(f"总影响记录数: {stats['total_deleted'] + stats['total_updated']}")
        
        if stats['errors']:
            print(f"\n错误数量: {len(stats['errors'])}")
            for error in stats['errors']:
                print(f"  ❌ {error}")
        
        # 10.9 调用verify_cleanup验证清理效果
        if not args.dry_run and stats['success']:
            verify_result = verify_cleanup(engine)
            if not verify_result:
                print(f"\n⚠️  警告：验证发现仍有污染数据，建议再次运行清理脚本")
        
        # 10.10 生成清理报告
        generate_cleanup_report(stats, args.report)
        
        # 10.11 关闭数据库连接
        engine.dispose()
        
        if stats['success']:
            print(f"\n✅ 清理完成")
            return True
        else:
            print(f"\n❌ 清理过程中出现错误")
            return False
            
    except Exception as e:
        print(f"\n❌ 清理过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

