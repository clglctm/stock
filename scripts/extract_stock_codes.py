#!/usr/bin/env python3
"""
从AI分析报告中提取股票代码
==========================

功能：
1. 连接数据库
2. 查询 public.lstm_knn_ai 表最新记录
3. 从 ai_report 字段提取股票代码
4. 输出股票代码列表（每行一个）

作者: 股票分析系统
版本: v1.0
创建时间: 2026-02-28
"""

import sys
import re
import logging
from typing import List, Optional

# 数据库配置
DB_URL = "postgresql://chenli:011235@127.0.0.1:5432/stock_analysis"

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def get_latest_ai_report() -> Optional[str]:
    """
    从数据库获取最新的AI分析报告

    Returns:
        Optional[str]: AI报告内容，如果不存在返回None
    """
    try:
        from sqlalchemy import create_engine, text
        from sqlalchemy.orm import sessionmaker

        # 创建数据库引擎
        engine = create_engine(DB_URL)
        SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

        session = SessionLocal()
        try:
            # 查询最新的AI报告
            query = text("""
                SELECT ai_report
                FROM public.lstm_knn_ai
                ORDER BY created_at DESC
                LIMIT 1
            """)

            result = session.execute(query).fetchone()

            if result and result[0]:
                return result[0]
            else:
                logger.warning("数据库中未找到AI分析报告")
                return None

        finally:
            session.close()
            engine.dispose()

    except ImportError as e:
        logger.error(f"缺少必要的库: {e}")
        logger.error("请确保已安装 sqlalchemy: pip install sqlalchemy")
        return None
    except Exception as e:
        logger.error(f"查询数据库失败: {e}")
        return None


def extract_stock_codes(ai_report: str) -> List[str]:
    """
    从AI报告中提取股票代码

    AI报告格式示例：
    **第1名：股票名称（代码）**
    **第2名：股票名称（代码）**
    ...

    Args:
        ai_report: AI报告内容

    Returns:
        List[str]: 股票代码列表
    """
    if not ai_report:
        return []

    # 多种匹配模式尝试
    stock_codes = []

    # 模式1: **第X名：股票名称（代码）**
    pattern1 = r'\*\*第\d+名：[^（]*\（([A-Z0-9]{6,8})\）\*\*'
    matches1 = re.findall(pattern1, ai_report)
    stock_codes.extend(matches1)

    # 模式2: **第X名：股票名称（代码）**（全角括号）
    pattern2 = r'\*\*第\d+名：[^（]*（([A-Z0-9]{6,8})）\*\*'
    matches2 = re.findall(pattern2, ai_report)
    for code in matches2:
        if code not in stock_codes:
            stock_codes.append(code)

    # 模式3: 代码）模式（兼容性）
    pattern3 = r'([A-Z0-9]{6,8})[）)]'
    matches3 = re.findall(pattern3, ai_report)
    for code in matches3:
        if code not in stock_codes:
            stock_codes.append(code)

    # 去重并保持顺序
    unique_codes = []
    seen = set()
    for code in stock_codes:
        code_upper = code.upper()
        if code_upper not in seen:
            seen.add(code_upper)
            unique_codes.append(code_upper)

    return unique_codes


def main() -> int:
    """
    主函数

    Returns:
        int: 退出码（0=成功，1=失败）
    """
    logger.info("开始从AI分析报告中提取股票代码")
    logger.info("")

    # 步骤1：获取最新的AI报告
    logger.info("从数据库查询最新AI报告...")
    ai_report = get_latest_ai_report()

    if ai_report is None:
        logger.error("未找到AI分析报告，无法提取股票代码")
        return 1

    logger.info(f"AI报告长度: {len(ai_report)} 字符")
    logger.info("")

    # 步骤2：提取股票代码
    logger.info("提取股票代码...")
    stock_codes = extract_stock_codes(ai_report)

    if not stock_codes:
        logger.error("未能从AI报告中提取到股票代码")
        logger.error("AI报告内容:")
        logger.info("-" * 50)
        logger.info(ai_report[:500])  # 只显示前500字符
        if len(ai_report) > 500:
            logger.info("... (内容过长，已截断)")
        logger.info("-" * 50)
        return 1

    logger.info(f"成功提取 {len(stock_codes)} 支股票:")
    for i, code in enumerate(stock_codes, 1):
        logger.info(f"  {i}. {code}")

    # 步骤3：输出股票代码（每行一个）
    logger.info("")
    logger.info("输出股票代码列表:")
    for code in stock_codes:
        print(code)

    return 0


if __name__ == "__main__":
    sys.exit(main())
