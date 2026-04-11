"""
今天股票预测结果 API
==================
提供今天股票预测结果的查询接口
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.today_stock import TodayStock

router = APIRouter()

@router.get("/latest")
async def get_latest_today_stocks(
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    获取 today_stocks 表中的所有股票预测结果

    Args:
        limit: 返回记录数量限制，默认 100 条

    Returns:
        股票记录列表
    """
    # 直接查询表中所有数据，按 id 降序排列
    stocks = db.query(TodayStock).order_by(
        TodayStock.id.desc()
    ).limit(limit).all()

    return {
        "success": True,
        "data": [stock.to_dict() for stock in stocks],
        "total": len(stocks)
    }
