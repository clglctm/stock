"""
AI KNN报告API路由
=================

提供AI KNN分析报告的REST API接口

核心功能：
1. 获取最新AI KNN分析报告
2. 根据ID获取指定报告
3. 生成新的AI KNN分析报告

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-27
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any
import logging

from app.core.deps import get_db
from app.services.ai_knn_report_service import AIKNNReportService
from app.services.knn_ai_analysis_service import knn_ai_analysis_service
from app.schemas.ai_knn_report import (
    AIKNNReportResponse,
    AIKNNReportCreate,
    AIKNNReportListResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/latest", response_model=AIKNNReportListResponse)
async def get_latest_report(db: Session = Depends(get_db)):
    """
    获取最新的AI KNN分析报告
    
    Args:
        db: 数据库会话
        
    Returns:
        最新报告数据
    """
    try:
        service = AIKNNReportService(db)
        report = service.get_latest_report()
        
        if not report:
            return AIKNNReportListResponse(
                success=False,
                data=None,
                message="暂无AI KNN分析报告"
            )
        
        return AIKNNReportListResponse(
            success=True,
            data=AIKNNReportResponse.from_orm(report),
            message="获取成功"
        )
    except Exception as e:
        logger.error(f"获取最新AI KNN报告失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取最新AI KNN报告失败: {str(e)}"
        )


@router.post("/generate", response_model=AIKNNReportListResponse)
async def generate_report(
    request: AIKNNReportCreate,
    db: Session = Depends(get_db)
):
    """
    生成新的AI KNN分析报告
    
    Args:
        request: 报告创建请求
        db: 数据库会话
        
    Returns:
        创建的报告数据
    """
    try:
        # 验证请求数据
        if not request.ai_report or not request.ai_report.strip():
            raise HTTPException(
                status_code=400,
                detail="报告内容不能为空"
            )
        
        # 验证内容长度
        if len(request.ai_report) > 1000000:  # 1MB限制
            raise HTTPException(
                status_code=400,
                detail="报告内容过长，请减少内容后重试"
            )
        
        service = AIKNNReportService(db)
        report = service.create_report(request.ai_report)
        
        return AIKNNReportListResponse(
            success=True,
            data=AIKNNReportResponse.from_orm(report),
            message="报告生成成功"
        )
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"生成AI KNN报告失败，验证错误: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"数据验证失败: {str(e)}"
        )
    except Exception as e:
        logger.error(f"生成AI KNN报告失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"生成AI KNN报告失败: {str(e)}"
        )


@router.get("/status", response_model=Dict[str, Any])
async def get_ai_analysis_status():
    """
    获取AI分析任务状态
    
    用于前端轮询查询AI分析进度
    
    Returns:
        Dict[str, Any]: 任务状态
            - is_running: bool - 是否正在运行
            - progress: int - 进度百分比（0-100）
            - total_stocks: int - 总股票数
            - current_step: str - 当前步骤描述
            - error: str - 错误信息（如果有）
            - report_id: int - 报告ID（完成后）
            - start_time: str - 开始时间
    """
    try:
        logger.debug("API: 获取AI分析任务状态")
        status = knn_ai_analysis_service.get_analysis_status()
        return status
    except Exception as e:
        logger.error(f"获取AI分析状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取AI分析状态失败: {str(e)}"
        )


@router.post("/generate-prompt", response_model=Dict[str, Any])
async def generate_prompt():
    """
    生成AI分析提示词（不调用AI，仅生成提示词）
    
    Returns:
        Dict[str, Any]: 
            - success: bool - 是否成功
            - prompt: str - 提示词内容
            - total_stocks: int - 股票数量
            - message: str - 消息
    """
    try:
        logger.info("API: 生成AI分析提示词")
        result = await knn_ai_analysis_service.generate_prompt_only()
        return result
    except Exception as e:
        logger.error(f"生成提示词失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"生成提示词失败: {str(e)}"
        )


@router.post("/start-analysis", response_model=Dict[str, Any])
async def start_ai_analysis(db: Session = Depends(get_db)):
    """
    启动AI KNN分析任务（异步）
    
    功能：
    1. 从knn_batch_predict表获取最新batch_date的所有股票
    2. 计算技术指标（MACD、RSI、KDJ、BOLL）
    3. 生成AI提示词并调用AI模型
    4. 保存报告到ai_knn_report表
    
    Returns:
        Dict[str, Any]: 任务启动结果
            - success: bool - 是否成功启动
            - message: str - 消息
            - task_started: bool - 任务是否已启动
    """
    try:
        logger.info("API: 启动AI KNN分析任务")
        
        # 检查是否已有分析任务正在运行
        status = knn_ai_analysis_service.get_analysis_status()
        if status['is_running']:
            logger.warning("AI分析任务已在运行中")
            return {
                'success': False,
                'message': '已有AI分析任务正在运行，请等待完成后再试',
                'task_started': False
            }
        
        # 创建异步任务
        import asyncio
        asyncio.create_task(
            knn_ai_analysis_service.generate_knn_ai_analysis_async()
        )
        logger.info("AI分析异步任务已创建")
        
        return {
            'success': True,
            'message': 'AI分析任务已启动，请通过/status端点查询进度',
            'task_started': True
        }
        
    except Exception as e:
        logger.error(f"启动AI分析任务失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"启动AI分析任务失败: {str(e)}"
        )


@router.get("/{report_id}", response_model=AIKNNReportListResponse)
async def get_report_by_id(report_id: int, db: Session = Depends(get_db)):
    """
    根据ID获取AI KNN分析报告
    
    Args:
        report_id: 报告ID
        db: 数据库会话
        
    Returns:
        指定报告数据
    """
    try:
        # 验证report_id
        if report_id <= 0:
            raise HTTPException(
                status_code=400,
                detail="报告ID必须大于0"
            )
        
        service = AIKNNReportService(db)
        report = service.get_report_by_id(report_id)
        
        if not report:
            raise HTTPException(
                status_code=404,
                detail=f"报告不存在，ID: {report_id}"
            )
        
        return AIKNNReportListResponse(
            success=True,
            data=AIKNNReportResponse.from_orm(report),
            message="获取成功"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取AI KNN报告失败，ID: {report_id}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取AI KNN报告失败: {str(e)}"
        )

