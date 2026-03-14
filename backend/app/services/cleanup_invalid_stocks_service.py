"""
清理无效股票记录服务
==================
在更新股票基本信息后，自动清理无效记录（退市股票、非A股等）
"""

import logging
from typing import Dict, List, Set, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text
import akshare as ak

logger = logging.getLogger(__name__)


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


def identify_stocks_to_delete(
    db: Session,
    valid_stocks: Set[str]
) -> Tuple[List[str], Dict[str, int]]:
    """
    识别需要删除的股票代码
    
    Args:
        db: 数据库会话
        valid_stocks: 有效A股代码集合
        
    Returns:
        Tuple[List[str], Dict[str, int]]: (待删除股票代码列表, 分类统计)
    """
    try:
        # 查询数据库中的所有股票代码
        result = db.execute(text("""
            SELECT code FROM stocks
        """))
        
        db_codes = [row[0] for row in result]
        
        to_delete = []
        stats = {
            'total': 0,
            'delisted': 0,  # 退市股票（曾经是A股但现在不在有效列表中）
            'non_a_stock': 0,  # 非A股（B股、港股等）
            'invalid_format': 0,  # 无效格式
        }
        
        for code in db_codes:
            # 检查是否在有效列表中
            if code not in valid_stocks:
                # 分类判断
                if not (code.isdigit() and len(code) == 6):
                    # 无效格式
                    stats['invalid_format'] += 1
                elif (code.startswith(('600', '601', '603', '605', '688', '689')) or
                      code.startswith(('000', '001', '002', '003', '300', '301'))):
                    # 曾经是A股，现在不在有效列表中（可能是退市）
                    stats['delisted'] += 1
                else:
                    # 非A股（如B股：200开头，900开头等）
                    stats['non_a_stock'] += 1
                
                to_delete.append(code)
                stats['total'] += 1
        
        return to_delete, stats
        
    except Exception as e:
        logger.error(f"识别待删除股票失败: {e}")
        raise


def cleanup_invalid_stocks(db: Session) -> Dict[str, any]:
    """
    清理无效股票记录
    
    Args:
        db: 数据库会话
        
    Returns:
        Dict: 清理统计信息
    """
    try:
        logger.info("开始清理无效股票记录...")
        
        # 1. 获取有效A股列表
        valid_stocks = get_valid_a_stocks()
        valid_count = len(valid_stocks)
        logger.info(f"有效A股数量: {valid_count}")
        
        # 2. 识别需要删除的股票
        codes_to_delete, delete_stats = identify_stocks_to_delete(db, valid_stocks)
        
        if not codes_to_delete:
            logger.info("没有需要删除的无效股票记录")
            return {
                'deleted_count': 0,
                'stats': delete_stats,
                'message': '没有需要删除的记录'
            }
        
        logger.info(f"发现 {delete_stats['total']} 条无效记录需要删除:")
        logger.info(f"  - 退市股票: {delete_stats['delisted']} 条")
        logger.info(f"  - 非A股股票: {delete_stats['non_a_stock']} 条")
        logger.info(f"  - 无效格式: {delete_stats['invalid_format']} 条")
        
        # 3. 执行删除（使用临时表批量删除，利用外键CASCADE自动清理关联数据）
        # 创建临时表
        db.execute(text("""
            CREATE TEMP TABLE temp_stocks_to_delete (code VARCHAR(10) PRIMARY KEY)
        """))
        
        # 批量插入待删除的代码（分批插入）
        batch_size = 1000
        for i in range(0, len(codes_to_delete), batch_size):
            batch_codes = codes_to_delete[i:i + batch_size]
            values = ','.join([f"('{code}')" for code in batch_codes])
            insert_sql = text(f"""
                INSERT INTO temp_stocks_to_delete (code) VALUES {values}
            """)
            db.execute(insert_sql)
        
        # 执行删除
        delete_sql = text("""
            DELETE FROM stocks
            WHERE code IN (SELECT code FROM temp_stocks_to_delete)
        """)
        
        result = db.execute(delete_sql)
        deleted_count = result.rowcount
        
        # 删除临时表
        db.execute(text("DROP TABLE temp_stocks_to_delete"))
        
        logger.info(f"已删除 {deleted_count} 条无效股票记录")
        logger.info(f"关联数据已通过CASCADE自动清理")
        
        return {
            'deleted_count': deleted_count,
            'stats': delete_stats,
            'message': f'成功删除 {deleted_count} 条无效记录'
        }
        
    except Exception as e:
        logger.error(f"清理无效股票记录失败: {e}")
        raise Exception(f"清理无效股票记录失败: {str(e)}")
