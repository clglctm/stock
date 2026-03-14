"""
数据质量查询API接口
==================

功能特性：
1. 数据覆盖统计
2. 质量报告
3. 缺失数据查询

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional

from app.core.deps import get_db
from app.services.local_cache_service import local_cache_service
from app.schemas.stock import ApiResponse
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/coverage/{stock_code}", response_model=ApiResponse)
async def get_stock_coverage(
    stock_code: str,
    period: str = "daily",
    db: Session = Depends(get_db)
):
    """
    获取指定股票的数据覆盖情况
    
    Args:
        stock_code: 股票代码
        period: 数据周期
    """
    try:
        coverage_data = await local_cache_service.get_data_coverage(stock_code, period)
        
        if not coverage_data.get('success'):
            raise HTTPException(
                status_code=404,
                detail=coverage_data.get('error', '查询失败')
            )
        
        return build_api_response(
            data=coverage_data['data'],
            message="查询成功",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取数据覆盖统计失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据覆盖统计失败: {str(e)}"
        )


@router.get("/coverage", response_model=ApiResponse)
async def get_all_stocks_coverage(db: Session = Depends(get_db)):
    """
    获取所有股票的数据覆盖统计
    """
    try:
        coverage_data = await local_cache_service.get_all_stocks_coverage()
        
        if not coverage_data.get('success'):
            raise HTTPException(
                status_code=500,
                detail=coverage_data.get('error', '查询失败')
            )
        
        return build_api_response(
            data=coverage_data,
            message="查询成功",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取所有股票覆盖统计失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取所有股票覆盖统计失败: {str(e)}"
        )


@router.get("/missing-data", response_model=ApiResponse)
async def get_missing_data(
    stock_code: Optional[str] = None,
    period: str = "daily",
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    查询缺失数据
    
    Args:
        stock_code: 股票代码（可选）
        period: 数据周期
        limit: 返回记录数
    """
    try:
        if stock_code:
            # 查询特定股票的缺失数据
            query = text("""
                SELECT 
                    stock_code,
                    missing_dates
                FROM data_quality_check
                WHERE stock_code = :stock_code 
                  AND data_period = :period
                  AND missing_dates IS NOT NULL
                ORDER BY check_date DESC
                LIMIT 1
            """)
            
            result = db.execute(query, {
                'stock_code': stock_code,
                'period': period
            })
            
            row = result.fetchone()
            
            if row and row[1]:
                missing_dates = row[1]
            else:
                missing_dates = []
        else:
            # 查询所有股票的缺失数据汇总
            query = text("""
                SELECT 
                    stock_code,
                    ARRAY_AGG(DISTINCT UNNEST(missing_dates)) as missing_dates
                FROM data_quality_check
                WHERE data_period = :period
                  AND missing_dates IS NOT NULL
                GROUP BY stock_code
                ORDER BY stock_code
                LIMIT :limit
            """)
            
            result = db.execute(query, {
                'period': period,
                'limit': limit
            })
            
            missing_data = []
            for row in result.fetchall():
                if row[1]:
                    missing_data.append({
                        'stock_code': row[0],
                        'missing_dates': row[1]
                    })
            
            return build_api_response(
                data={
                    'items': missing_data,
                    'total': len(missing_data)
                },
                message="查询成功",
                success=True
            )
        
        return build_api_response(
            data={
                'stock_code': stock_code,
                'missing_dates': missing_dates
            },
            message="查询成功",
            success=True
        )
        
    except Exception as e:
        logger.error(f"查询缺失数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"查询缺失数据失败: {str(e)}"
        )


@router.get("/quality-summary", response_model=ApiResponse)
async def get_quality_summary(
    stock_code: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取质量汇总信息
    
    Args:
        stock_code: 股票代码（可选）
    """
    try:
        if stock_code:
            # 查询特定股票的质量汇总
            query = text("""
                SELECT 
                    stock_code, period,
                    total_records, unique_dates,
                    earliest_date, latest_date,
                    avg_quality_score, avg_completeness,
                    validation_rate
                FROM mv_stock_data_quality_summary
                WHERE stock_code = :stock_code
            """)
            
            result = db.execute(query, {'stock_code': stock_code})
            
            quality_items = []
            for row in result.fetchall():
                quality_items.append({
                    'stock_code': row[0],
                    'period': row[1],
                    'total_records': row[2],
                    'unique_dates': row[3],
                    'earliest_date': row[4].isoformat() if row[4] else None,
                    'latest_date': row[5].isoformat() if row[5] else None,
                    'avg_quality_score': float(row[6]) if row[6] else 0,
                    'avg_completeness': float(row[7]) if row[7] else 0,
                    'validation_rate': float(row[8]) if row[8] else 0
                })
        else:
            # 查询所有股票的质量汇总
            query = text("""
                SELECT 
                    stock_code, period,
                    total_records, unique_dates,
                    earliest_date, latest_date,
                    avg_quality_score, avg_completeness,
                    validation_rate
                FROM mv_stock_data_quality_summary
                ORDER BY avg_quality_score DESC
                LIMIT 100
            """)
            
            result = db.execute(query)
            
            quality_items = []
            for row in result.fetchall():
                quality_items.append({
                    'stock_code': row[0],
                    'period': row[1],
                    'total_records': row[2],
                    'unique_dates': row[3],
                    'earliest_date': row[4].isoformat() if row[4] else None,
                    'latest_date': row[5].isoformat() if row[5] else None,
                    'avg_quality_score': float(row[6]) if row[6] else 0,
                    'avg_completeness': float(row[7]) if row[7] else 0,
                    'validation_rate': float(row[8]) if row[8] else 0
                })
        
        return build_api_response(
            data={
                'items': quality_items,
                'total': len(quality_items)
            },
            message="查询成功",
            success=True
        )
        
    except Exception as e:
        logger.error(f"获取质量汇总失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取质量汇总失败: {str(e)}"
        )


@router.get("/statistics", response_model=ApiResponse)
async def get_data_quality_statistics(db: Session = Depends(get_db)):
    """
    获取数据质量统计数据
    """
    try:
        query = text("""
            SELECT 
                COUNT(DISTINCT stock_code) as total_stocks,
                AVG(coverage_rate) as avg_coverage_rate,
                AVG(quality_score) as avg_quality_score,
                COUNT(CASE WHEN coverage_rate >= 90 THEN 1 END) as high_coverage_count,
                COUNT(CASE WHEN coverage_rate < 50 THEN 1 END) as low_coverage_count,
                MIN(earliest_date) as earliest_data_date,
                MAX(latest_date) as latest_data_date
            FROM stock_data_coverage
        """)
        
        result = db.execute(query)
        row = result.fetchone()
        
        statistics = {
            'total_stocks': row[0],
            'avg_coverage_rate': float(row[1]) if row[1] else 0,
            'avg_quality_score': float(row[2]) if row[2] else 0,
            'high_coverage_count': row[3],  # 覆盖率>=90%
            'low_coverage_count': row[4],   # 覆盖率<50%
            'earliest_data_date': row[5].isoformat() if row[5] else None,
            'latest_data_date': row[6].isoformat() if row[6] else None
        }
        
        return build_api_response(
            data=statistics,
            message="查询成功",
            success=True
        )
        
    except Exception as e:
        logger.error(f"获取质量统计数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取质量统计数据失败: {str(e)}"
        )
