#!/usr/bin/env python3
"""
DQN历史数据清理脚本
==================
清理所有股票的历史数据，只保留每个股票的最新版本
"""

import sys
import os
import logging
import asyncio

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from app.core.database_manager import database_manager
from app.services.dqn.cleanup_service import DQNCleanupService

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_db_session() -> Session:
    """获取数据库会话"""
    SessionLocal = database_manager.get_session_factory()
    return SessionLocal()


async def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("开始清理所有股票的历史数据")
    logger.info("=" * 60)
    
    db = None
    try:
        # 获取数据库会话
        db = get_db_session()
        logger.info("数据库连接成功")
        
        # 创建清理服务
        cleanup_service = DQNCleanupService(db=db)
        
        # 执行清理
        logger.info("\n开始清理所有股票的历史数据...")
        result = await cleanup_service.cleanup_all_stocks()
        
        if result.get("success"):
            logger.info("\n" + "=" * 60)
            logger.info("清理完成！")
            logger.info(f"  总股票数: {result.get('total_stocks', 0)}")
            logger.info(f"  成功清理: {result.get('success_count', 0)} 个")
            logger.info(f"  清理失败: {result.get('fail_count', 0)} 个")
            logger.info("=" * 60)
            
            # 显示详细结果
            if result.get("results"):
                logger.info("\n详细清理结果:")
                for stock_result in result["results"]:
                    stock_code = stock_result.get("stock_code", "未知")
                    if stock_result.get("success"):
                        model_info = stock_result.get("model_versions", {})
                        signal_info = stock_result.get("trading_signals", {})
                        config_info = stock_result.get("training_configs", {})
                        
                        logger.info(f"\n股票 {stock_code}:")
                        if isinstance(model_info, dict):
                            deleted_versions = model_info.get("deleted_versions", 0)
                            deleted_files = model_info.get("deleted_files", 0)
                            if deleted_versions > 0 or deleted_files > 0:
                                logger.info(f"  - 模型版本: 删除 {deleted_versions} 个版本, {deleted_files} 个文件")
                        
                        if isinstance(signal_info, dict):
                            deleted_signals = signal_info.get("deleted_signals", 0)
                            if deleted_signals > 0:
                                logger.info(f"  - 交易信号: 删除 {deleted_signals} 条")
                        
                        if isinstance(config_info, dict):
                            deleted_configs = config_info.get("deleted_configs", 0)
                            if deleted_configs > 0:
                                logger.info(f"  - 训练配置: 删除 {deleted_configs} 个")
                    else:
                        error = stock_result.get("error", "未知错误")
                        logger.warning(f"股票 {stock_code} 清理失败: {error}")
        else:
            logger.error(f"清理失败: {result.get('error', '未知错误')}")
            sys.exit(1)
        
    except Exception as e:
        logger.error(f"清理过程出错: {e}", exc_info=True)
        sys.exit(1)
    finally:
        if db:
            db.close()
            logger.info("数据库连接已关闭")


if __name__ == "__main__":
    asyncio.run(main())
