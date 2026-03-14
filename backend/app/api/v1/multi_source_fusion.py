"""
多源数据融合API
==============

功能特性：
1. 多源数据对比查询
2. 数据一致性检查
3. 数据质量报告
4. 数据源状态查询
5. 数据源质量评分

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging

from app.services.data_source_manager import data_source_manager
from app.services.data_consistency_service import data_consistency_service
from app.services.monitor_service import monitor_service
from app.services.data_quality_service import data_quality_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/data-source/status")
async def get_data_source_status() -> Dict[str, Any]:
    """获取所有数据源状态"""
    try:
        status = monitor_service.get_data_source_status()
        return {
            "success": True,
            "data": status
        }
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/data-source/{source_name}/health")
async def get_source_health(source_name: str) -> Dict[str, Any]:
    """获取特定数据源的健康状态"""
    try:
        status = data_source_manager.get_source_status()
        
        if source_name not in status:
            raise HTTPException(status_code=404, detail=f"数据源 {source_name} 不存在")
        
        source_status = status[source_name]
        metrics = data_source_manager.source_metrics.get(
            data_source_manager._get_source_type_by_name(source_name)
        )
        
        return {
            "success": True,
            "data": {
                "source_name": source_name,
                "status": source_status,
                "metrics": {
                    "total_requests": metrics.total_requests if metrics else 0,
                    "successful_requests": metrics.successful_requests if metrics else 0,
                    "failed_requests": metrics.failed_requests if metrics else 0,
                    "avg_response_time": metrics.avg_response_time if metrics else 0,
                    "health_score": metrics.health_score if metrics else 0,
                    "consecutive_failures": metrics.consecutive_failures if metrics else 0,
                    "isolated_until": metrics.isolated_until.isoformat() if metrics and metrics.isolated_until else None
                }
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取数据源健康状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/quality/comparison")
async def get_quality_comparison_report() -> Dict[str, Any]:
    """获取数据源质量对比报告"""
    try:
        report = monitor_service.generate_quality_comparison_report()
        return {
            "success": True,
            "data": report
        }
    except Exception as e:
        logger.error(f"生成质量对比报告失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/monitoring/overview")
async def get_monitoring_overview() -> Dict[str, Any]:
    """获取监控总览"""
    try:
        overview = await monitor_service.get_monitoring_overview()
        return {
            "success": True,
            "data": overview
        }
    except Exception as e:
        logger.error(f"获取监控总览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/data/compare")
async def compare_data_sources(
    stock_code: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    period: str = "daily"
) -> Dict[str, Any]:
    """对比多个数据源的数据"""
    try:
        # 从多个数据源获取数据
        data_sources = [
            'eastmoney',
            'sina',
            'tencent',
            'local_cache'
        ]
        
        data_from_sources = {}
        
        for source_name in data_sources:
            try:
                # 这里应该调用实际的数据获取方法
                # 为了演示，暂时返回空数据
                data_from_sources[source_name] = []
            except Exception as e:
                logger.warning(f"从 {source_name} 获取数据失败: {e}")
                continue
        
        # 对比数据
        comparison_result = data_consistency_service.compare_data_sources(data_from_sources)
        
        return {
            "success": True,
            "data": {
                "stock_code": stock_code,
                "comparison_result": comparison_result
            }
        }
    except Exception as e:
        logger.error(f"对比数据源失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/quality/stock/{stock_code}")
async def get_stock_quality(
    stock_code: str,
    period: str = "daily",
    days: int = 365
) -> Dict[str, Any]:
    """获取单只股票的数据质量"""
    try:
        quality = await data_quality_service.check_stock_data_quality(
            stock_code=stock_code,
            period=period,
            days=days
        )
        
        return {
            "success": True,
            "data": quality
        }
    except Exception as e:
        logger.error(f"获取股票质量失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/quality/summary")
async def get_quality_summary(
    period: str = "daily",
    limit: int = 100
) -> Dict[str, Any]:
    """获取数据质量汇总"""
    try:
        summary = await data_quality_service.batch_check_quality(
            stock_codes=None,
            period=period
        )
        
        return {
            "success": True,
            "data": summary
        }
    except Exception as e:
        logger.error(f"获取质量汇总失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 辅助函数
def _get_source_type_by_name(source_name: str):
    """通过名称获取数据源类型"""
    from app.services.data_source_manager import DataSourceType
    
    name_map = {
        'akshare': DataSourceType.AKSHARE,
        'eastmoney': DataSourceType.EASTMONEY,
        'sina': DataSourceType.SINA,
        'tencent': DataSourceType.TENCENT,
        'local_cache': DataSourceType.LOCAL_CACHE
    }
    
    return name_map.get(source_name.lower(), None)
