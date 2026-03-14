"""
数据源状态API接口
================

提供数据源状态查询、监控和测试功能

主要功能：
1. 获取数据源状态信息
2. 测试数据源连接
3. 获取健康报告
4. 管理监控服务
5. 清除错误历史

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, status, Query
from pydantic import BaseModel, Field

from app.services.data_source_monitor_service import data_source_monitor_service
from app.schemas.stock import ApiResponse
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()


class DataSourceTestRequest(BaseModel):
    """数据源测试请求模型"""
    source_name: str = Field(..., description="数据源名称")
    test_params: Optional[Dict[str, Any]] = Field(default=None, description="测试参数")


class DataSourceTestResponse(BaseModel):
    """数据源测试响应模型"""
    success: bool = Field(..., description="测试是否成功")
    response_time: float = Field(..., description="响应时间（秒）")
    result: Optional[Dict[str, Any]] = Field(default=None, description="测试结果")
    error: Optional[str] = Field(default=None, description="错误信息")
    timestamp: str = Field(..., description="测试时间戳")


@router.get("/status", response_model=ApiResponse)
async def get_data_source_status(
    source_name: Optional[str] = Query(None, description="数据源名称，不指定则返回所有数据源状态")
):
    """
    获取数据源状态信息
    
    Args:
        source_name: 数据源名称，可选
        
    Returns:
        ApiResponse: 包含数据源状态信息的响应
    """
    try:
        logger.info(f"获取数据源状态: {source_name or 'all'}")
        
        status_info = data_source_monitor_service.get_data_source_status(source_name)
        
        if "error" in status_info:
            raise HTTPException(
                status_code=404,
                detail=status_info["error"]
            )
        
        return build_api_response(
            data=status_info,
            message=f"成功获取数据源状态: {source_name or 'all'}",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源状态失败: {str(e)}"
        )


@router.get("/time-range", response_model=ApiResponse)
async def get_data_source_time_range():
    """
    获取数据源时间范围信息
    
    Returns:
        ApiResponse: 包含数据源时间范围信息的响应
    """
    try:
        logger.info("获取数据源时间范围信息")
        
        # 获取所有数据源状态
        all_status = data_source_monitor_service.get_data_source_status()
        
        # 提取时间范围信息
        time_range_info = {}
        for source_name, source_info in all_status.get("data_sources", {}).items():
            time_range_info[source_name] = {
                "earliest_date": source_info.get("earliest_date"),
                "latest_date": source_info.get("latest_date"),
                "status": source_info.get("status"),
                "last_updated": source_info.get("last_updated")
            }
        
        return build_api_response(
            data={
                "time_ranges": time_range_info,
                "monitoring_active": all_status.get("monitoring_active", False)
            },
            message="成功获取数据源时间范围信息",
            success=True
        )
        
    except Exception as e:
        logger.error(f"获取数据源时间范围信息失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源时间范围信息失败: {str(e)}"
        )


@router.post("/test", response_model=ApiResponse)
async def test_data_source(request: DataSourceTestRequest):
    """
    测试数据源连接
    
    Args:
        request: 数据源测试请求
        
    Returns:
        ApiResponse: 包含测试结果的响应
    """
    try:
        logger.info(f"测试数据源: {request.source_name}")
        
        test_result = await data_source_monitor_service.test_data_source(
            request.source_name,
            request.test_params
        )
        
        if not test_result["success"]:
            raise HTTPException(
                status_code=400,
                detail=test_result["error"]
            )
        
        return build_api_response(
            data=test_result,
            message=f"数据源 {request.source_name} 测试成功",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"测试数据源失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"测试数据源失败: {str(e)}"
        )


@router.get("/health-report", response_model=ApiResponse)
async def get_health_report():
    """
    获取数据源健康报告
    
    Returns:
        ApiResponse: 包含健康报告的响应
    """
    try:
        logger.info("获取数据源健康报告")
        
        health_report = data_source_monitor_service.get_health_report()
        
        return build_api_response(
            data=health_report,
            message="成功获取数据源健康报告",
            success=True
        )
        
    except Exception as e:
        logger.error(f"获取健康报告失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取健康报告失败: {str(e)}"
        )


@router.post("/start-monitoring", response_model=ApiResponse)
async def start_monitoring():
    """
    启动数据源监控
    
    Returns:
        ApiResponse: 包含启动结果的响应
    """
    try:
        logger.info("启动数据源监控")
        
        await data_source_monitor_service.start_monitoring()
        
        return build_api_response(
            data={"monitoring_active": True},
            message="数据源监控已启动",
            success=True
        )
        
    except Exception as e:
        logger.error(f"启动数据源监控失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"启动数据源监控失败: {str(e)}"
        )


@router.post("/stop-monitoring", response_model=ApiResponse)
async def stop_monitoring():
    """
    停止数据源监控
    
    Returns:
        ApiResponse: 包含停止结果的响应
    """
    try:
        logger.info("停止数据源监控")
        
        await data_source_monitor_service.stop_monitoring()
        
        return build_api_response(
            data={"monitoring_active": False},
            message="数据源监控已停止",
            success=True
        )
        
    except Exception as e:
        logger.error(f"停止数据源监控失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"停止数据源监控失败: {str(e)}"
        )


@router.delete("/error-history", response_model=ApiResponse)
async def clear_error_history(
    source_name: Optional[str] = Query(None, description="数据源名称，不指定则清除所有数据源的错误历史")
):
    """
    清除数据源错误历史
    
    Args:
        source_name: 数据源名称，可选
        
    Returns:
        ApiResponse: 包含清除结果的响应
    """
    try:
        logger.info(f"清除数据源错误历史: {source_name or 'all'}")
        
        data_source_monitor_service.clear_error_history(source_name)
        
        message = f"已清除数据源 {source_name} 的错误历史" if source_name else "已清除所有数据源的错误历史"
        
        return build_api_response(
            data={"cleared": True},
            message=message,
            success=True
        )
        
    except Exception as e:
        logger.error(f"清除错误历史失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"清除错误历史失败: {str(e)}"
        )


@router.get("/metrics", response_model=ApiResponse)
async def get_data_source_metrics(
    source_name: Optional[str] = Query(None, description="数据源名称，不指定则返回所有数据源的指标")
):
    """
    获取数据源性能指标
    
    Args:
        source_name: 数据源名称，可选
        
    Returns:
        ApiResponse: 包含性能指标的响应
    """
    try:
        logger.info(f"获取数据源性能指标: {source_name or 'all'}")
        
        status_info = data_source_monitor_service.get_data_source_status(source_name)
        
        if "error" in status_info:
            raise HTTPException(
                status_code=404,
                detail=status_info["error"]
            )
        
        # 提取性能指标
        if source_name:
            metrics = status_info.get("metrics", {})
        else:
            metrics = {}
            for name, info in status_info.get("data_sources", {}).items():
                metrics[name] = info.get("metrics", {})
        
        return build_api_response(
            data={
                "metrics": metrics,
                "timestamp": status_info.get("timestamp")
            },
            message=f"成功获取数据源性能指标: {source_name or 'all'}",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取数据源性能指标失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源性能指标失败: {str(e)}"
        )


@router.get("/quick-check", response_model=ApiResponse)
async def quick_check():
    """
    快速检查数据源状态
    
    Returns:
        ApiResponse: 包含快速检查结果的响应
    """
    try:
        logger.info("执行数据源快速检查")
        
        # 获取健康报告
        health_report = data_source_monitor_service.get_health_report()
        
        # 提取关键信息
        quick_status = {
            "overall_status": health_report.get("overall_status"),
            "monitoring_active": health_report.get("monitoring_active"),
            "summary": health_report.get("summary", {}),
            "timestamp": health_report.get("timestamp")
        }
        
        return build_api_response(
            data=quick_status,
            message="数据源快速检查完成",
            success=True
        )
        
    except Exception as e:
        logger.error(f"数据源快速检查失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"数据源快速检查失败: {str(e)}"
        )
