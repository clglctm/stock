"""
今天股票预测结果API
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
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    获取最新日期的股票预测结果

    Args:
        limit: 返回记录数量限制，默认10条

    Returns:
        最新日期的股票记录列表
    """
    # 查询最新日期
    latest_date_query = db.query(
        TodayStock.created_at
    ).order_by(TodayStock.created_at.desc()).first()

    if not latest_date_query:
        return {"success": True, "data": [], "message": "暂无数据"}

    latest_date = latest_date_query[0]

    # 获取该日期的股票记录
    stocks = db.query(TodayStock).filter(
        TodayStock.created_at == latest_date
    ).order_by(TodayStock.id.desc()).limit(limit).all()

    return {
        "success": True,
        "data": [stock.to_dict() for stock in stocks],
        "latest_date": latest_date.isoformat()
    }
