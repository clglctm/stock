"""
每日LSTM-KNN训练任务（基础实现）
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from sqlalchemy import text

from app.core.database import SessionLocal
from app.schemas.lstm_knn_schema import TrainingRequest
from app.services.lstm_knn import LstmKnnService

logger = logging.getLogger(__name__)


class LstmKnnDailyTrainingTask:
    """迭代所有股票进行LSTM-KNN训练"""

    def __init__(self, period: str = "daily"):
        self.period = period

    async def run(self, limit: Optional[int] = None) -> None:
        session = SessionLocal()
        try:
            stock_codes = self._fetch_stock_codes(session, limit=limit)
            logger.info("LSTM-KNN日常训练开始，股票数: %d", len(stock_codes))

            service = LstmKnnService(db=session)
            for idx, code in enumerate(stock_codes, 1):
                logger.info("(%d/%d) 训练股票 %s", idx, len(stock_codes), code)
                request = TrainingRequest(stock_code=code, period=self.period, config_id=None, client_id=None)
                try:
                    await service.train_model(request)
                except Exception as exc:
                    logger.error("训练股票 %s 失败: %s", code, exc)

            logger.info("LSTM-KNN日常训练完成: %s", datetime.now())
        finally:
            session.close()

    def _fetch_stock_codes(self, session, limit: Optional[int]) -> List[str]:
        query = text(
            """
            SELECT DISTINCT stock_code
            FROM stock_kline_data
            WHERE period = :period
            ORDER BY stock_code
            """
        )
        params = {"period": self.period}
        result = session.execute(query, params)
        codes = [row[0] for row in result.fetchall()]
        if limit:
            codes = codes[:limit]
        return codes


async def main(limit: Optional[int] = None):
    task = LstmKnnDailyTrainingTask()
    await task.run(limit=limit)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())

