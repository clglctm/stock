#!/usr/bin/env python3
"""
清理无效股票记录脚本
==================
删除stocks表中不在当前有效A股列表中的记录
同时清理所有关联数据（利用外键CASCADE）

作者: 股票分析大师团队
创建时间: 2025-01-15
"""

import os
import sys
import json
import argparse
import logging
from datetime import datetime
from typing import Dict, List, Set, Tuple, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import akshare as ak
import pandas as pd

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('cleanup_invalid_stocks.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


def load_database_config() -> str:
    """
    从config.json加载数据库连接URL
    
    Returns:
        str: 数据库连接URL
    """
    try:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            'config.json'
        )
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            database_url = config.get('DATABASE_URL', '')
            
            if not database_url:
                raise ValueError("DATABASE_URL not found in config.json")
            
            logger.info(f"已加载数据库配置")
            return database_url
            
    except Exception as e:
        logger.error(f"加载数据库配置失败: {e}")
        # 使用默认配置
        default_url = "postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"
        logger.warning(f"使用默认数据库配置: {default_url}")
        return default_url


def get_valid_a_stocks() -> Set[str]:
    """
    从AkShare获取当前有效的A股列表
    
    Returns:
        Set[str]: 有效A股代码集合
    """
    try:
        logger.info("开始从AkShare获取有效A股列表...")
        
        # 使用AkShare获取A股股票代码和名称
        stock_info_df = ak.stock_info_a_code_name()
        
        if stock_info_df.empty:
            raise Exception("AkShare返回空数据")
        
        valid_stocks = set()
        
        for _, row in stock_info_df.iterrows():
            code = str(row['code']).strip()
            
            # 验证股票代码格式（6位数字）
            if code.isdigit() and len(code) == 6:
                # 验证是否为A股（排除B股等）
                # A股代码规则：
                # 上海：600, 601, 603, 605, 688, 689开头
                # 深圳：000, 001, 002, 003, 300, 301开头
                if (code.startswith(('600', '601', '603', '605', '688', '689')) or
                    code.startswith(('000', '001', '002', '003', '300', '301'))):
                    valid_stocks.add(code)
        
        logger.info(f"从AkShare获取到 {len(valid_stocks)} 只有效A股")
        return valid_stocks
        
    except Exception as e:
        logger.error(f"从AkShare获取股票列表失败: {e}")
        raise Exception(f"AkShare数据获取失败: {str(e)}")


def get_database_stocks(engine) -> Tuple[List[Dict], int]:
    """
    查询数据库中的股票列表
    
    Args:
        engine: SQLAlchemy Engine对象
        
    Returns:
        Tuple[List[Dict], int]: (股票列表, 总记录数)
    """
    try:
        logger.info("开始查询数据库中的股票记录...")
        
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT id, code, name, market, industry
                FROM stocks
                ORDER BY code
            """))
            
            stocks = []
            for row in result:
                stocks.append({
                    'id': row[0],
                    'code': row[1],
                    'name': row[2],
                    'market': row[3],
                    'industry': row[4]
                })
            
            total_count = len(stocks)
            logger.info(f"数据库中当前有 {total_count} 条股票记录")
            
            return stocks, total_count
            
    except Exception as e:
        logger.error(f"查询数据库股票列表失败: {e}")
        raise


def identify_stocks_to_delete(
    db_stocks: List[Dict],
    valid_stocks: Set[str]
) -> Tuple[List[Dict], Dict[str, int]]:
    """
    识别需要删除的股票
    
    Args:
        db_stocks: 数据库中的股票列表
        valid_stocks: 有效A股代码集合
        
    Returns:
        Tuple[List[Dict], Dict[str, int]]: (待删除股票列表, 分类统计)
    """
    to_delete = []
    stats = {
        'total': 0,
        'delisted': 0,  # 退市股票（曾经是A股但现在不在有效列表中）
        'non_a_stock': 0,  # 非A股（B股、港股等）
        'invalid_format': 0,  # 无效格式
        'other': 0  # 其他原因
    }
    
    for stock in db_stocks:
        code = stock['code']
        
        # 检查是否在有效列表中
        if code not in valid_stocks:
            # 分类判断
            if not (code.isdigit() and len(code) == 6):
                # 无效格式
                stock['delete_reason'] = 'invalid_format'
                stats['invalid_format'] += 1
            elif (code.startswith(('600', '601', '603', '605', '688', '689')) or
                  code.startswith(('000', '001', '002', '003', '300', '301'))):
                # 曾经是A股，现在不在有效列表中（可能是退市）
                stock['delete_reason'] = 'delisted'
                stats['delisted'] += 1
            else:
                # 非A股（如B股：200开头，900开头等）
                stock['delete_reason'] = 'non_a_stock'
                stats['non_a_stock'] += 1
            
            to_delete.append(stock)
            stats['total'] += 1
    
    return to_delete, stats


def execute_deletion(
    session,
    stocks_to_delete: List[Dict],
    dry_run: bool
) -> Dict[str, any]:
    """
    执行删除操作
    
    Args:
        session: SQLAlchemy Session对象
        stocks_to_delete: 待删除股票列表
        dry_run: 是否预览模式
        
    Returns:
        Dict: 删除统计信息
    """
    stats = {
        'deleted_count': 0,
        'deleted_codes': [],
        'errors': []
    }
    
    try:
        if not stocks_to_delete:
            logger.info("没有需要删除的股票")
            return stats
        
        # 获取待删除的股票代码列表
        codes_to_delete = [stock['code'] for stock in stocks_to_delete]
        
        if dry_run:
            # 预览模式：只统计
            stats['deleted_count'] = len(codes_to_delete)
            stats['deleted_codes'] = codes_to_delete[:20]  # 只显示前20个
            logger.info(f"预览模式：将删除 {stats['deleted_count']} 条记录")
        else:
            # 执行删除
            # 使用临时表方式批量删除，利用外键CASCADE自动清理关联数据
            # 1. 创建临时表
            session.execute(text("""
                CREATE TEMP TABLE temp_stocks_to_delete (code VARCHAR(10) PRIMARY KEY)
            """))
            
            # 2. 批量插入待删除的代码（分批插入）
            batch_size = 1000
            for i in range(0, len(codes_to_delete), batch_size):
                batch_codes = codes_to_delete[i:i + batch_size]
                values = ','.join([f"('{code}')" for code in batch_codes])
                insert_sql = text(f"""
                    INSERT INTO temp_stocks_to_delete (code) VALUES {values}
                """)
                session.execute(insert_sql)
            
            # 3. 执行删除
            delete_sql = text("""
                DELETE FROM stocks
                WHERE code IN (SELECT code FROM temp_stocks_to_delete)
            """)
            
            result = session.execute(delete_sql)
            
            # 4. 删除临时表
            session.execute(text("DROP TABLE temp_stocks_to_delete"))
            
            stats['deleted_count'] = result.rowcount
            stats['deleted_codes'] = codes_to_delete[:20]  # 只显示前20个
            
            logger.info(f"已删除 {stats['deleted_count']} 条股票记录")
            logger.info(f"关联数据已通过CASCADE自动清理")
        
        return stats
        
    except Exception as e:
        error_msg = f"执行删除操作失败: {str(e)}"
        stats['errors'].append(error_msg)
        logger.error(error_msg)
        raise


def verify_deletion(engine, expected_count: int) -> bool:
    """
    验证删除结果
    
    Args:
        engine: SQLAlchemy Engine对象
        expected_count: 期望的记录数（有效A股数量）
        
    Returns:
        bool: 验证是否通过
    """
    try:
        logger.info("开始验证删除结果...")
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM stocks"))
            actual_count = result.scalar()
            
            logger.info(f"删除后记录数: {actual_count}")
            logger.info(f"期望记录数: {expected_count}")
            
            if actual_count == expected_count:
                logger.info("✅ 验证通过：记录数与有效A股数量一致")
                return True
            else:
                diff = abs(actual_count - expected_count)
                logger.warning(f"⚠️ 验证警告：记录数差异 {diff} 条")
                return False
                
    except Exception as e:
        logger.error(f"验证删除结果失败: {e}")
        return False


def generate_report(
    stats: Dict,
    stocks_to_delete: List[Dict],
    valid_count: int,
    db_count_before: int,
    db_count_after: int,
    output_file: str
) -> None:
    """
    生成清理报告
    
    Args:
        stats: 统计信息
        stocks_to_delete: 待删除股票列表
        valid_count: 有效A股数量
        db_count_before: 删除前数据库记录数
        db_count_after: 删除后数据库记录数
        output_file: 报告文件路径
    """
    try:
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report_lines = [
            "=" * 80,
            "清理无效股票记录报告",
            "=" * 80,
            f"",
            f"清理时间: {current_time}",
            f"",
            "=" * 80,
            "总体统计",
            "=" * 80,
            f"删除前记录数: {db_count_before}",
            f"有效A股数量: {valid_count}",
            f"待删除记录数: {len(stocks_to_delete)}",
            f"删除后记录数: {db_count_after}",
            f"",
            "=" * 80,
            "删除分类统计",
            "=" * 80,
            f"退市股票: {stats.get('delisted', 0)} 条",
            f"非A股股票: {stats.get('non_a_stock', 0)} 条",
            f"无效格式: {stats.get('invalid_format', 0)} 条",
            f"其他原因: {stats.get('other', 0)} 条",
            f"总计: {stats.get('total', 0)} 条",
            f"",
        ]
        
        # 添加待删除股票详情（前50条）
        if stocks_to_delete:
            report_lines.extend([
                "=" * 80,
                "待删除股票详情（前50条）",
                "=" * 80,
                f"{'代码':<10} {'名称':<30} {'市场':<6} {'删除原因':<20}",
                "-" * 80
            ])
            
            for stock in stocks_to_delete[:50]:
                code = stock['code']
                name = stock['name'][:28] if len(stock['name']) > 28 else stock['name']
                market = stock.get('market', 'N/A')
                reason = stock.get('delete_reason', 'unknown')
                
                report_lines.append(
                    f"{code:<10} {name:<30} {market:<6} {reason:<20}"
                )
            
            if len(stocks_to_delete) > 50:
                report_lines.append(f"\n... 还有 {len(stocks_to_delete) - 50} 条记录未显示")
        
        report_lines.append("")
        report_lines.append("=" * 80)
        report_lines.append("报告结束")
        report_lines.append("=" * 80)
        
        # 写入文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        logger.info(f"清理报告已保存至: {output_file}")
        
    except Exception as e:
        logger.error(f"生成报告失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='清理无效股票记录工具')
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='预览模式，不实际执行删除'
    )
    parser.add_argument(
        '--report',
        type=str,
        default='cleanup_invalid_stocks_report.txt',
        help='清理报告文件路径'
    )
    args = parser.parse_args()
    
    print("=" * 80)
    print("清理无效股票记录工具")
    print("=" * 80)
    print(f"模式: {'预览模式 (不会实际删除数据)' if args.dry_run else '执行模式 (将删除数据)'}")
    print(f"报告文件: {args.report}")
    print("=" * 80)
    
    engine = None
    session = None
    
    try:
        # 1. 加载数据库配置
        database_url = load_database_config()
        
        # 2. 创建数据库引擎
        engine = create_engine(database_url, pool_pre_ping=True)
        logger.info("✅ 已连接数据库")
        
        # 3. 获取有效A股列表
        valid_stocks = get_valid_a_stocks()
        valid_count = len(valid_stocks)
        logger.info(f"✅ 有效A股数量: {valid_count}")
        
        # 4. 查询数据库中的股票
        db_stocks, db_count_before = get_database_stocks(engine)
        logger.info(f"✅ 数据库当前记录数: {db_count_before}")
        
        # 5. 识别需要删除的股票
        stocks_to_delete, delete_stats = identify_stocks_to_delete(
            db_stocks,
            valid_stocks
        )
        
        logger.info("=" * 80)
        logger.info("删除分析结果")
        logger.info("=" * 80)
        logger.info(f"待删除总数: {delete_stats['total']} 条")
        logger.info(f"  - 退市股票: {delete_stats['delisted']} 条")
        logger.info(f"  - 非A股股票: {delete_stats['non_a_stock']} 条")
        logger.info(f"  - 无效格式: {delete_stats['invalid_format']} 条")
        logger.info(f"  - 其他原因: {delete_stats['other']} 条")
        
        if not stocks_to_delete:
            logger.info("✅ 没有需要删除的记录，数据库数据已是最新状态")
            return True
        
        # 6. 确认删除操作
        if not args.dry_run:
            print("\n" + "=" * 80)
            print("⚠️  警告：即将执行删除操作")
            print("=" * 80)
            print(f"将删除 {len(stocks_to_delete)} 条股票记录")
            print(f"所有关联数据将通过CASCADE自动删除")
            print("=" * 80)
            response = input("\n是否继续? (yes/no): ")
            if response.lower() not in ['yes', 'y']:
                print("已取消删除操作")
                return False
        
        # 7. 执行删除
        Session = sessionmaker(bind=engine)
        session = Session()
        
        try:
            if not args.dry_run:
                session.begin()
            
            deletion_result = execute_deletion(
                session,
                stocks_to_delete,
                args.dry_run
            )
            
            if not args.dry_run:
                session.commit()
                logger.info("✅ 事务已提交，删除操作完成")
            else:
                session.rollback()
                logger.info("⚠️  预览模式：事务已回滚，未实际删除数据")
            
            # 8. 验证删除结果
            if not args.dry_run:
                db_count_after = db_count_before - deletion_result['deleted_count']
                verify_result = verify_deletion(engine, valid_count)
                
                if not verify_result:
                    logger.warning("⚠️  验证发现记录数不完全匹配，请手动检查")
            else:
                db_count_after = db_count_before  # 预览模式不实际删除
            
            # 9. 生成报告
            generate_report(
                delete_stats,
                stocks_to_delete,
                valid_count,
                db_count_before,
                db_count_after,
                args.report
            )
            
            logger.info("=" * 80)
            logger.info("清理操作完成")
            logger.info("=" * 80)
            
            return True
            
        except Exception as e:
            if session:
                session.rollback()
            logger.error(f"执行删除操作时发生错误: {e}")
            raise
            
        finally:
            if session:
                session.close()
    
    except Exception as e:
        logger.error(f"清理过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        if engine:
            engine.dispose()


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
