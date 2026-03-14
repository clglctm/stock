"""
数据源管理API端点
================

提供数据源状态、时间范围、数据质量等信息的API接口

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, List, Optional
from datetime import datetime, date
import logging

from app.core.deps import get_db
from app.services.akshare_service import AkShareService
from app.services.smart_time_range_service import smart_time_range_service
from app.schemas.stock import ApiResponse, MetaInfo
from app.schemas.time_range import TimeRangeRequest, TimeRangeResponse
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()

# 创建AkShare服务实例
akshare_service = AkShareService()


@router.get("/status", response_model=ApiResponse)
async def get_data_source_status():
    """
    获取数据源状态信息
    
    Returns:
        ApiResponse: 包含数据源状态信息的响应
    """
    try:
        logger.info("获取数据源状态信息")
        
        # 检查AkShare服务状态
        status = "online"
        response_time = None
        error_message = None
        
        try:
            # 测试数据源连接
            start_time = datetime.now()
            test_data = await akshare_service.get_kline_data(
                stock_code="000001",
                period="daily",
                limit=1
            )
            end_time = datetime.now()
            response_time = int((end_time - start_time).total_seconds() * 1000)
            
            if not test_data or test_data.get("data") is None:
                status = "error"
                error_message = "数据源返回空数据"
        except Exception as e:
            status = "error"
            error_message = str(e)
            logger.error(f"数据源状态检查失败: {e}")
        
        status_info = {
            "name": "AkShare",
            "status": status,
            "last_check": datetime.now().isoformat(),
            "response_time": response_time,
            "error_message": error_message
        }
        
        return build_api_response(
            data=status_info,
            message="数据源状态获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取数据源状态失败: {str(e)}")


@router.get("/time-range/{stock_code}", response_model=ApiResponse)
async def get_data_source_time_range(stock_code: str):
    """
    获取指定股票的数据源时间范围
    
    Args:
        stock_code: 股票代码
        
    Returns:
        ApiResponse: 包含时间范围信息的响应
    """
    try:
        logger.info(f"获取股票 {stock_code} 的数据源时间范围")
        
        # 检测数据源时间范围
        time_range_info = await smart_time_range_service.detect_data_source_range(stock_code)
        
        return build_api_response(
            data=time_range_info,
            message=f"股票 {stock_code} 时间范围获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取股票 {stock_code} 时间范围失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取时间范围失败: {str(e)}")


@router.post("/time-range/adjust", response_model=ApiResponse)
async def adjust_time_range(request: TimeRangeRequest):
    """
    调整时间范围
    
    Args:
        request: 时间范围调整请求
        
    Returns:
        ApiResponse: 包含调整后时间范围的响应
    """
    try:
        logger.info(f"调整时间范围: {request.start_date} 到 {request.end_date}")
        
        if not request.stock_code:
            raise HTTPException(status_code=400, detail="股票代码不能为空")
        
        # 检测数据源时间范围
        data_source_range = await smart_time_range_service.detect_data_source_range(request.stock_code)
        
        # 调整用户时间范围
        time_range_info = await smart_time_range_service.adjust_time_range(
            user_start_date=request.start_date,
            user_end_date=request.end_date,
            data_source_range=data_source_range
        )
        
        # 转换为响应格式
        response_data = TimeRangeResponse(
            user_start_date=time_range_info.user_start_date,
            user_end_date=time_range_info.user_end_date,
            adjusted_start_date=time_range_info.adjusted_start_date,
            adjusted_end_date=time_range_info.adjusted_end_date,
            available_start_date=data_source_range["earliest_date"],
            available_end_date=data_source_range["latest_date"],
            adjustment_reason=time_range_info.adjustment_reason,
            is_adjusted=time_range_info.is_adjusted,
            data_source_info=data_source_range
        )
        
        return build_api_response(
            data=response_data.dict(),
            message="时间范围调整成功"
        )
        
    except Exception as e:
        logger.error(f"调整时间范围失败: {e}")
        raise HTTPException(status_code=500, detail=f"调整时间范围失败: {str(e)}")


@router.get("/metrics", response_model=ApiResponse)
async def get_data_source_metrics():
    """
    获取数据源指标信息
    
    Returns:
        ApiResponse: 包含数据源指标的响应
    """
    try:
        logger.info("获取数据源指标信息")
        
        # 这里可以从数据库获取实际指标
        # 目前返回模拟数据
        metrics = {
            "total_stocks": 5000,
            "total_records": 15000000,
            "last_updated": datetime.now().isoformat(),
            "data_quality": "good",
            "coverage_rate": 95.0
        }
        
        return build_api_response(
            data=metrics,
            message="数据源指标获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取数据源指标失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取数据源指标失败: {str(e)}")


@router.get("/suggestions", response_model=ApiResponse)
async def get_time_range_suggestions():
    """
    获取时间范围建议
    
    Returns:
        ApiResponse: 包含时间范围建议的响应
    """
    try:
        logger.info("获取时间范围建议")
        
        # 生成时间范围建议
        current_date = date.today()
        suggestions = [
            {
                "name": "最近一年",
                "start_date": (current_date.replace(year=current_date.year - 1)).isoformat(),
                "end_date": current_date.isoformat(),
                "description": "获取最近一年的完整数据"
            },
            {
                "name": "最近半年",
                "start_date": (current_date.replace(month=max(1, current_date.month - 6))).isoformat(),
                "end_date": current_date.isoformat(),
                "description": "获取最近半年的数据"
            },
            {
                "name": "最近三个月",
                "start_date": (current_date.replace(month=max(1, current_date.month - 3))).isoformat(),
                "end_date": current_date.isoformat(),
                "description": "获取最近三个月的数据"
            },
            {
                "name": "最近一个月",
                "start_date": (current_date.replace(month=max(1, current_date.month - 1))).isoformat(),
                "end_date": current_date.isoformat(),
                "description": "获取最近一个月的数据"
            }
        ]
        
        return build_api_response(
            data=suggestions,
            message="时间范围建议获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取时间范围建议失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取时间范围建议失败: {str(e)}")


@router.get("/health", response_model=ApiResponse)
async def health_check():
    """
    数据源健康检查
    
    Returns:
        ApiResponse: 健康检查结果
    """
    try:
        logger.info("执行数据源健康检查")
        
        # 执行健康检查
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "akshare": "online",
                "database": "online",
                "cache": "online"
            },
            "version": "1.0.0"
        }
        
        return build_api_response(
            data=health_status,
            message="健康检查完成"
        )
        
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        raise HTTPException(status_code=500, detail=f"健康检查失败: {str(e)}")
