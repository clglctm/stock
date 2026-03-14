"""
每月涨跌概率统计API模块
====================

提供每月涨跌概率统计的REST API接口

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-29
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.schemas.month_zdtj import MonthZdtjResponse, MonthZdtjStatisticsResponse
from app.services.monthly_trading_day_probability_service import monthly_trading_day_probability_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("", response_model=List[MonthZdtjResponse])
async def get_monthly_trading_day_probability(db: Session = Depends(get_db)):
    """
    获取每月涨跌概率数据
    
    Returns:
        List[MonthZdtjResponse]: 1月到12月的涨跌概率数据列表
    """
    try:
        logger.info("API: 获取每月涨跌概率数据")
        data = monthly_trading_day_probability_service.get_all_data(db)
        
        # 转换为响应格式
        result = []
        for item in data:
            result.append({
                'id': item.id,
                'month': item.month,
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
        logger.error(f"API: 获取每月涨跌概率数据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")


@router.post("/update", response_model=MonthZdtjStatisticsResponse)
async def update_monthly_trading_day_probability(db: Session = Depends(get_db)):
    """
    更新每月涨跌概率统计数据
    
    操作流程：
    1. 清空month_zdtj表数据
    2. 从stock_kline_data表统计最近3年的数据
    3. 按月份分组计算上涨概率和下跌概率
    4. 插入12条记录（1月到12月）
    
    Returns:
        MonthZdtjStatisticsResponse: 更新后的数据和统计信息
    """
    try:
        logger.info("API: 开始更新每月涨跌概率统计数据")
        result = monthly_trading_day_probability_service.update_statistics(db)
        
        logger.info(f"API: 统计数据更新成功，共 {len(result['data'])} 条记录")
        return MonthZdtjStatisticsResponse(
            success=result['success'],
            message=result['message'],
            data=result['data'],
            statistics=result['statistics']
        )
        
    except Exception as e:
        logger.error(f"API: 更新每月涨跌概率统计数据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"更新统计数据失败: {str(e)}")
