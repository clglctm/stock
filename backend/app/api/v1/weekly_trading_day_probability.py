"""
每周交易日涨跌概率统计API模块
====================

提供每周交易日涨跌概率统计的REST API接口

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.schemas.week_zdtj import WeekZdtjResponse, WeekZdtjStatisticsResponse
from app.services.weekly_trading_day_probability_service import weekly_trading_day_probability_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("", response_model=List[WeekZdtjResponse])
async def get_weekly_trading_day_probability(db: Session = Depends(get_db)):
    """
    获取每周交易日涨跌概率数据
    
    Returns:
        List[WeekZdtjResponse]: 周一到周五的涨跌概率数据列表
    """
    try:
        logger.info("API: 获取每周交易日涨跌概率数据")
        data = weekly_trading_day_probability_service.get_all_data(db)
        
        # 转换为响应格式
        result = []
        for item in data:
            result.append({
                'id': item.id,
                'weekday': item.weekday,
                'up_probability': float(item.up_probability) if hasattr(item, 'up_probability') and item.up_probability is not None else 0.0,
                'down_probability': float(item.down_probability) if hasattr(item, 'down_probability') and item.down_probability is not None else 0.0,
                'total_trading_days': item.total_trading_days,
                'up_days': item.up_days,
                'down_days': item.down_days,
                'total_stocks': item.total_stocks,
                'created_at': item.created_at,
                'updated_at': item.updated_at
            })
        
        logger.info(f"API: 成功返回 {len(result)} 条数据")
        return result
        
    except Exception as e:
        logger.error(f"API: 获取每周交易日涨跌概率数据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")


@router.post("/update", response_model=WeekZdtjStatisticsResponse)
async def update_weekly_trading_day_probability(db: Session = Depends(get_db)):
    """
    更新每周交易日涨跌概率统计数据
    
    操作流程：
    1. 清空week_zdtj表数据
    2. 从stock_kline_data表统计所有历史数据
    3. 按星期几分组计算上涨概率和下跌概率
    4. 插入5条记录（周一到周五）
    
    Returns:
        WeekZdtjStatisticsResponse: 更新后的数据和统计信息
    """
    try:
        logger.info("API: 开始更新每周交易日涨跌概率统计数据")
        result = weekly_trading_day_probability_service.update_statistics(db)
        
        logger.info(f"API: 统计数据更新成功，共 {len(result['data'])} 条记录")
        return WeekZdtjStatisticsResponse(
            success=result['success'],
            message=result['message'],
            data=result['data'],
            statistics=result['statistics']
        )
        
    except Exception as e:
        logger.error(f"API: 更新每周交易日涨跌概率统计数据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"更新统计数据失败: {str(e)}")

