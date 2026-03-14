"""
更新KNN训练配置脚本
将 standard_samples / minimum_samples / warn_threshold 设置为 400，并写入数据库为新版本活动配置。
"""

import asyncio
import logging
from app.core.knn_config import knn_algorithm_config
from app.core.database import SessionLocal

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    db = SessionLocal()
    try:
        new_training = {
            'standard_samples': 400,
            'minimum_samples': 400,
            'warn_threshold': 400,
        }
        result = await knn_algorithm_config.update_training_config(
            new_training_config=new_training,
            db=db,
            optimized_by='script:update_knn_training_config'
        )
        logger.info(f"更新完成: {result}")
    finally:
        try:
            db.close()
        except Exception:
            pass


if __name__ == "__main__":
    asyncio.run(main())


