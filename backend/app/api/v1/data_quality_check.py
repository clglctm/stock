"""
数据质量检查API
================

功能特性：
1. 单只股票质量查询
2. 批量质量检查
3. 质量报告生成
4. 质量问题统计

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from pydantic import BaseModel

from app.services.data_quality_service import data_quality_service
from app.schemas.stock import ApiResponse
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()


class BatchCheckRequest(BaseModel):
    """批量检查请求"""
    stock_codes: Optional[List[str]] = None
    period: str = "daily"


@router.get("/stock/{stock_code}", response_model=ApiResponse)
async def get_stock_quality(
    stock_code: str,
    period: str = Query("daily", description="数据周期"),
    days: int = Query(365, description="检查天数")
):
    """获取单只股票的数据质量"""
    try:
        quality = await data_quality_service.check_stock_data_quality(
            stock_code=stock_code,
            period=period,
            days=days
        )
        
        return build_api_response(
            data=quality,
            message=f"股票 {stock_code} 数据质量查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取股票质量失败 {stock_code}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch-check", response_model=ApiResponse)
async def batch_check_quality(request: BatchCheckRequest):
    """批量检查股票数据质量"""
    try:
        result = await data_quality_service.batch_check_quality(
            stock_codes=request.stock_codes,
            period=request.period
        )
        
        return build_api_response(
            data=result,
            message="批量质量检查完成",
            success=True
        )
    except Exception as e:
        logger.error(f"批量质量检查失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/report", response_model=ApiResponse)
async def generate_quality_report(
    stock_code: Optional[str] = Query(None, description="股票代码，不填表示整体报告"),
    period: str = Query("daily", description="数据周期")
):
    """生成数据质量报告"""
    try:
        report = await data_quality_service.generate_quality_report(
            stock_code=stock_code,
            period=period
        )
        
        return build_api_response(
            data=report,
            message="数据质量报告生成成功",
            success=True
        )
    except Exception as e:
        logger.error(f"生成质量报告失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary", response_model=ApiResponse)
async def get_quality_summary(period: str = Query("daily", description="数据周期")):
    """获取数据质量摘要统计"""
    try:
        # 获取整体报告
        report = await data_quality_service.generate_quality_report(
            stock_code=None,
            period=period
        )
        
        # 返回摘要信息
        summary = {
            'total_stocks': report.get('statistics', {}).get('total_stocks', 0),
            'average_score': report.get('statistics', {}).get('average_score', 0),
            'quality_distribution': report.get('summary', {}),
            'generated_at': report.get('generated_at')
        }
        
        return build_api_response(
            data=summary,
            message="质量摘要查询成功",
            success=True
        )
    except Exception as e:
        logger.error(f"获取质量摘要失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
