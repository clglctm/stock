"""
神奇排序K线数据批量更新API接口 - 多数据源版本
==============================================

实现用户要求的"更新神奇排序中股票的数据"功能：
1. 获取时间区间选择的时间范围
2. 读取MagicSort表中的所有股票代码，使用多数据源获取K线数据
3. 将获取到的所有股票的数据存入stock_kline_data表中

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-14
多数据源集成: 2025-01-20
"""

import logging
import asyncio
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.core.deps import get_db
from app.models.financial import MagicSort
from app.models.stock import StockKlineData
from app.services.akshare_service import AkShareService
from app.services.magic_sort_batch_update_service import magic_sort_batch_update_service
from app.services.smart_time_range_service import smart_time_range_service
from app.services.time_range_validation_service import time_range_validation_service
from app.schemas.stock import ApiResponse, MetaInfo
from app.schemas.time_range import TimeRangeResponse
from app.utils.helpers import build_api_response
from app.core.websocket_manager import websocket_manager, ProgressTracker
from app.services.smart_retry_manager import smart_retry_manager
from app.services.batch_monitor import batch_processing_monitor
from app.services.data_source_manager import data_source_manager
from app.services.source_health_monitor import source_health_monitor
from app.services.progressive_update_manager import progressive_update_manager

logger = logging.getLogger(__name__)

router = APIRouter()


class BatchUpdateRequest(BaseModel):
    """批量更新请求模型"""
    start_date: str = Field(..., description="开始日期 (YYYY-MM-DD)")
    end_date: str = Field(..., description="结束日期 (YYYY-MM-DD)")
    period: str = Field(default="daily", description="数据周期")


class BatchUpdateResponse(BaseModel):
    """批量更新响应模型"""
    total_stocks: int = Field(..., description="总股票数")
    processed_stocks: int = Field(..., description="已处理股票数")
    successful_stocks: int = Field(..., description="成功股票数")
    failed_stocks: int = Field(..., description="失败股票数")
    success_rate: float = Field(..., description="成功率")
    total_kline_records: int = Field(..., description="总K线记录数")
    processing_time: str = Field(..., description="处理时间")
    results: List[Dict[str, Any]] = Field(..., description="详细结果列表")


@router.post("/batch-update-kline", response_model=ApiResponse)
async def batch_update_magic_sort_kline(
    request: BatchUpdateRequest,
    client_id: Optional[str] = Query(None, description="WebSocket客户端ID"),
    task_id: Optional[str] = Query(None, description="任务ID"),
    timeout: int = Query(600, description="处理超时时间（秒）"),
    db: Session = Depends(get_db)
):
    """
    批量更新神奇排序中所有股票的K线数据 - 多数据源版本
    
    操作逻辑：
    1. 获取时间区间选择的时间范围
    2. 读取MagicSort表中的所有股票代码
    3. 使用多数据源渐进式更新架构处理
    4. 智能故障切换和重试机制
    5. 将数据存入stock_kline_data表中（更新或新增）
    6. 通过WebSocket实时推送进度
    7. 提供详细的多数据源状态和统计信息
    """
    start_time = datetime.now()
    
    # 生成task_id（如果未提供）
    if not task_id:
        task_id = str(uuid.uuid4())
    
    # 初始化WebSocket进度跟踪器
    progress_tracker = ProgressTracker(websocket_manager) if client_id else None
    
    try:
        logger.info(f"开始多数据源批量更新K线数据，任务ID: {task_id}")
        
        # 获取时间范围（简化处理）
        logger.info(f"处理时间范围: {request.start_date} 至 {request.end_date}")
        
        # 获取神奇排序股票列表
        magic_sort_stocks = db.query(MagicSort).all()
        
        if not magic_sort_stocks:
            logger.warning("MagicSort表中没有股票数据")
            return build_api_response(
                data={
                    "total_stocks": 0,
                    "processed_stocks": 0,
                    "successful_stocks": 0,
                    "failed_stocks": 0,
                    "total_kline_records": 0,
                    "processing_time": "0ms",
                    "results": []
                },
                message="MagicSort表中没有股票数据",
                success=True
            )
        
        logger.info(f"找到 {len(magic_sort_stocks)} 只股票需要更新K线数据")
        
        # 提取股票代码列表
        stock_codes = [stock.stock_code for stock in magic_sort_stocks]
        
        # 使用多数据源批量更新服务（添加超时控制）
        try:
            batch_result = await asyncio.wait_for(
                magic_sort_batch_update_service.process_stock_batch(
                    db=db,
                    stock_codes=stock_codes,
                    batch_id=task_id,
                    client_id=client_id,
                    start_date=request.start_date,
                    end_date=request.end_date,
                    period=request.period
                ),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.error(f"批量更新超时 ({timeout}秒)")
            return build_api_response(
                data={
                    "total_stocks": len(stock_codes),
                    "processed_stocks": 0,
                    "successful_stocks": 0,
                    "failed_stocks": len(stock_codes),
                    "total_kline_records": 0,
                    "processing_time": f"{timeout}秒(超时)",
                    "results": []
                },
                message=f"批量更新超时 ({timeout}秒)，请稍后重试",
                success=False
            )
        
        # 计算处理时间
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # 构建响应数据（使用写库口径与详细统计）
        response_data = {
            "total_stocks": batch_result.get('total_stocks', len(stock_codes)),
            "processed_stocks": batch_result.get('successful_stocks', 0) + batch_result.get('failed_stocks', 0),
            "successful_stocks": batch_result.get('successful_stocks', 0),
            "failed_stocks": batch_result.get('failed_stocks', 0),
            "success_rate": batch_result.get('success_rate', 0.0),
            "total_kline_records": batch_result.get('total_kline_records', 0),
            "processing_time": f"{processing_time:.1f}秒",
            "data_source_status": batch_result.get('data_source_status', {}),
            "progressive_report": batch_result.get('progressive_report', {}),
            "task_id": task_id
        }
        
        # 发送完成通知
        if progress_tracker:
            await progress_tracker.send_completion(
                task_id=task_id,
                success=batch_result.get('success', True),
                message=f"批量更新完成！总计{response_data['total_stocks']}只股票，成功{response_data['successful_stocks']}只，失败{response_data['failed_stocks']}只，成功率{response_data['success_rate']:.1f}%，共保存{response_data['total_kline_records']}条K线记录，耗时{response_data['processing_time']}"
            )
        
        logger.info(f"多数据源批量更新完成: 成功率 {response_data['success_rate']:.1f}%, "
                   f"耗时 {processing_time:.1f}秒")
        
        return build_api_response(
            data=response_data,
            message=f"批量更新完成！总计{response_data['total_stocks']}只股票，成功{response_data['successful_stocks']}只，失败{response_data['failed_stocks']}只，成功率{response_data['success_rate']:.1f}%，共保存{response_data['total_kline_records']}条K线记录，耗时{response_data['processing_time']}",
            success=True
        )
        
    except Exception as e:
        logger.error(f"多数据源批量更新失败: {e}")
        
        # 发送错误通知
        if progress_tracker:
            await progress_tracker.send_error(
                task_id=task_id,
                error_message=str(e)
            )
        
        raise HTTPException(
            status_code=500,
            detail=f"批量更新失败: {str(e)}"
        )


# ==================== 多数据源API端点 ====================

@router.get("/data-sources/status")
async def get_data_sources_status():
    """获取所有数据源状态"""
    try:
        logger.info("获取数据源状态")
        
        # 获取数据源状态
        source_status = data_source_manager.get_source_status()
        
        # 获取健康监控摘要
        health_summary = source_health_monitor.get_health_summary()
        
        response_data = {
            "source_status": source_status,
            "health_summary": health_summary,
            "timestamp": datetime.now().isoformat()
        }
        
        return build_api_response(
            success=True,
            data=response_data,
            message="数据源状态获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源状态失败: {str(e)}"
        )


@router.get("/data-sources/{source_type}/health-history")
async def get_source_health_history(
    source_type: str,
    hours: int = Query(24, ge=1, le=168, description="查询小时数，范围1-168")
):
    """获取指定数据源的健康历史"""
    try:
        logger.info(f"获取数据源 {source_type} 的健康历史，时间范围: {hours}小时")
        
        health_history = source_health_monitor.get_source_health_history(source_type, hours)
        
        response_data = {
            "source_type": source_type,
            "hours": hours,
            "health_history": health_history,
            "data_points": len(health_history)
        }
        
        return build_api_response(
            success=True,
            data=response_data,
            message=f"数据源 {source_type} 健康历史获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取数据源健康历史失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源健康历史失败: {str(e)}"
        )


@router.get("/data-sources/alerts")
async def get_active_alerts():
    """获取活跃告警"""
    try:
        logger.info("获取活跃告警")
        
        active_alerts = source_health_monitor.get_active_alerts()
        
        response_data = {
            "active_alerts": active_alerts,
            "alert_count": len(active_alerts),
            "timestamp": datetime.now().isoformat()
        }
        
        return build_api_response(
            success=True,
            data=response_data,
            message="活跃告警获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取活跃告警失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取活跃告警失败: {str(e)}"
        )


@router.post("/data-sources/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: str):
    """确认告警"""
    try:
        logger.info(f"确认告警: {alert_id}")
        
        source_health_monitor.acknowledge_alert(alert_id)
        
        return build_api_response(
            success=True,
            data={"alert_id": alert_id},
            message="告警确认成功"
        )
        
    except Exception as e:
        logger.error(f"确认告警失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"确认告警失败: {str(e)}"
        )


@router.get("/data-sources/performance-report")
async def get_performance_report(
    hours: int = Query(24, ge=1, le=168, description="报告时间范围，单位小时")
):
    """获取数据源性能报告"""
    try:
        logger.info(f"生成数据源性能报告，时间范围: {hours}小时")
        
        performance_report = source_health_monitor.get_performance_report(hours)
        
        return build_api_response(
            success=True,
            data=performance_report,
            message="性能报告生成成功"
        )
        
    except Exception as e:
        logger.error(f"生成性能报告失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"生成性能报告失败: {str(e)}"
        )


@router.post("/data-sources/reset-metrics")
async def reset_data_source_metrics(source_type: Optional[str] = None):
    """重置数据源指标"""
    try:
        logger.info(f"重置数据源指标: {source_type or 'all'}")
        
        data_source_manager.reset_source_metrics(source_type)
        
        return build_api_response(
            success=True,
            data={"source_type": source_type},
            message="数据源指标重置成功"
        )
        
    except Exception as e:
        logger.error(f"重置数据源指标失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"重置数据源指标失败: {str(e)}"
        )


@router.get("/progressive-update/status")
async def get_progressive_update_status():
    """获取渐进式更新状态"""
    try:
        logger.info("获取渐进式更新状态")
        
        progress_info = progressive_update_manager._get_progress_info()
        
        return build_api_response(
            success=True,
            data=progress_info,
            message="渐进式更新状态获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取渐进式更新状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取渐进式更新状态失败: {str(e)}"
        )


@router.post("/progressive-update/stop")
async def stop_progressive_update():
    """停止渐进式更新"""
    try:
        logger.info("停止渐进式更新")
        
        progressive_update_manager.stop_update()
        
        return build_api_response(
            success=True,
            data={},
            message="渐进式更新已停止"
        )
        
    except Exception as e:
        logger.error(f"停止渐进式更新失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"停止渐进式更新失败: {str(e)}"
        )