#!/usr/bin/env python3
"""
更新股票列表脚本
从 AkShare 获取最新 A 股列表并更新到数据库
"""

import os
import sys
import logging

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """主函数"""
    from app.services.stock_basic_info_service import StockBasicInfoService
    from app.core.database import SessionLocal

    logger.info("=" * 80)
    logger.info("更新股票列表")
    logger.info("=" * 80)

    try:
        # 初始化服务
        service = StockBasicInfoService()

        # 获取股票列表
        logger.info("正在从 AkShare 获取股票列表...")
        result = await service.get_all_stocks_basic_info()
        stocks = result.get('stocks', [])
        stats = result.get('stats', {})

        logger.info(f"获取到 {len(stocks)} 只股票")
        logger.info(f"  - 上海: {stats.get('shanghai_count', 0)}")
        logger.info(f"  - 深圳: {stats.get('shenzhen_count', 0)}")

        # 保存到数据库
        logger.info("正在保存到数据库...")
        db = SessionLocal()

        try:
            save_stats = await service.save_to_database(db, stocks)

            logger.info(f"保存完成:")
            logger.info(f"  - 插入: {save_stats['inserted']}")
            logger.info(f"  - 更新: {save_stats['updated']}")
            logger.info(f"  - 错误: {save_stats['errors']}")

            # 验证结果
            count = await service.get_stock_count(db)
            logger.info(f"数据库中当前股票数量: {count}")

        finally:
            db.close()

        logger.info("=" * 80)
        logger.info("更新完成!")
        logger.info("=" * 80)

        return True

    except Exception as e:
        logger.error(f"更新失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    import asyncio
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
