"""
LSTM-KNN批量预测与信号API
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.lstm_knn_schema import (
    BatchRunResponse,
    StrongSignalListResponse,
    CrossComparisonResponse,
    CrossComparisonStatsResponse,
    LstmKnnAIResponse,
    LstmKnnAIReportResponse,
    LstmKnnAIDatesResponse,
    MagicNineTurnResponse,
    MagicNineTurnItem,
)
from app.services.lstm_knn import LstmKnnService
from app.services.lstm_knn_ai_analysis_service import LstmKnnAIAnalysisService

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LstmKnnService:
    return LstmKnnService(db=db)


@router.post("/batch/run", response_model=BatchRunResponse)
async def run_batch_prediction(
    service: LstmKnnService = Depends(get_service),
):
    """
    全量训练并预测所有股票（1/2/3日），识别强烈买入信号
    """
    try:
        return await service.run_batch_prediction()
    except Exception as exc:  # pragma: no cover
        logger.error("批量预测执行失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/signal/latest", response_model=StrongSignalListResponse)
async def get_latest_strong_signals(
    service: LstmKnnService = Depends(get_service),
):
    """
    获取最新批次的强烈买入信号列表
    """
    try:
        return await service.get_latest_signals()
    except Exception as exc:  # pragma: no cover
        logger.error("获取强烈买入信号失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/cross-compare", response_model=CrossComparisonStatsResponse)
async def cross_compare_signals(
    service: LstmKnnService = Depends(get_service),
):
    """
    执行交叉比对，将LSTM-KNN和KNN批量预测的结果进行比对并存入数据库
    """
    try:
        return await service.cross_compare_signals()
    except Exception as exc:  # pragma: no cover
        logger.error("交叉比对失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/cross-compare/results", response_model=CrossComparisonResponse)
async def get_cross_comparison_results(
    service: LstmKnnService = Depends(get_service),
):
    """
    获取交叉比对结果
    """
    try:
        return await service.get_cross_comparison_results()
    except Exception as exc:  # pragma: no cover
        logger.error("获取交叉比对结果失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/cross-compare/ai-analysis/generate-prompt", response_model=Dict[str, Any])
async def generate_ai_analysis_prompt(
    db: Session = Depends(get_db),
):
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
        service = LstmKnnAIAnalysisService(db=db)
        result = await service.generate_prompt_only()
        return result
    except Exception as exc:  # pragma: no cover
        logger.error("生成提示词失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/cross-compare/ai-analysis", response_model=LstmKnnAIResponse)
async def analyze_cross_comparison_results(
    db: Session = Depends(get_db),
):
    """
    生成基于交叉比对结果的AI分析报告
    """
    try:
        service = LstmKnnAIAnalysisService(db=db)
        result = await service.generate_ai_analysis()
        return LstmKnnAIResponse(
            success=result['success'],
            report_id=result.get('report_id'),
            message=result['message'],
            created_at=result.get('created_at')
        )
    except Exception as exc:  # pragma: no cover
        logger.error("AI分析失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/cross-compare/ai-analysis/latest", response_model=LstmKnnAIReportResponse)
async def get_latest_ai_analysis(
    db: Session = Depends(get_db),
):
    """
    获取最新的AI分析报告
    """
    try:
        service = LstmKnnAIAnalysisService(db=db)
        report = service.get_latest_report()
        
        if not report:
            return LstmKnnAIReportResponse(
                success=False,
                data=None,
                error='暂无AI分析报告'
            )
        
        return LstmKnnAIReportResponse(
            success=True,
            data={
                'id': report.id,
                'created_at': report.created_at,
                'ai_report': report.ai_report
            },
            error=None
        )
    except Exception as exc:  # pragma: no cover
        logger.error("获取最新AI分析报告失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/cross-compare/ai-analysis/dates", response_model=LstmKnnAIDatesResponse)
async def get_ai_analysis_dates(
    db: Session = Depends(get_db),
):
    """
    获取所有可用的AI分析报告日期列表
    """
    try:
        service = LstmKnnAIAnalysisService(db=db)
        dates = service.get_available_dates()
        
        return LstmKnnAIDatesResponse(
            success=True,
            data=dates,
            error=None
        )
    except Exception as exc:  # pragma: no cover
        logger.error("获取AI分析报告日期列表失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/cross-compare/ai-analysis/by-date", response_model=LstmKnnAIReportResponse)
async def get_ai_analysis_by_date(
    date: str = Query(..., description="目标日期，格式为 YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    """
    根据日期获取AI分析报告
    
    Args:
        date: 目标日期，格式为 "YYYY-MM-DD"
    """
    try:
        service = LstmKnnAIAnalysisService(db=db)
        report = service.get_report_by_date(date)
        
        if not report:
            return LstmKnnAIReportResponse(
                success=False,
                data=None,
                error=f'日期 {date} 没有找到AI分析报告'
            )
        
        return LstmKnnAIReportResponse(
            success=True,
            data={
                'id': report.id,
                'created_at': report.created_at,
                'ai_report': report.ai_report
            },
            error=None
        )
    except Exception as exc:  # pragma: no cover
        logger.error("根据日期获取AI分析报告失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/magic-nine-turn/filter", response_model=MagicNineTurnResponse)
async def filter_magic_nine_turn(
    service: LstmKnnService = Depends(get_service),
):
    """
    执行神奇九转筛选
    """
    try:
        result = await service.filter_magic_nine_turn()
        
        # 转换为响应格式（confidence_3day设置为None）
        items = [
            MagicNineTurnItem(
                stock_code=stock["stock_code"],
                stock_name=stock["stock_name"],
                nine_turn_signal=stock["nine_turn_signal"],
                confidence_3day=None,
            )
            for stock in result.get("results", [])
        ]
        
        return MagicNineTurnResponse(
            success=result.get("success", False),
            message=result.get("message"),
            total=result.get("total", 0),
            results=items,
            filter_time=result.get("filter_time"),
        )
    except Exception as exc:  # pragma: no cover
        logger.error("神奇九转筛选失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/magic-nine-turn/results", response_model=MagicNineTurnResponse)
async def get_magic_nine_turn_results(
    service: LstmKnnService = Depends(get_service),
):
    """
    获取最新的神奇九转筛选结果
    """
    try:
        result = await service.get_magic_nine_turn_results()
        
        # 转换为响应格式（confidence_3day设置为None）
        items = [
            MagicNineTurnItem(
                stock_code=stock["stock_code"],
                stock_name=stock["stock_name"],
                nine_turn_signal=stock["nine_turn_signal"],
                confidence_3day=None,
            )
            for stock in result.get("results", [])
        ]
        
        return MagicNineTurnResponse(
            success=result.get("success", True),
            total=result.get("total", 0),
            results=items,
            filter_time=result.get("filter_time"),
        )
    except Exception as exc:  # pragma: no cover
        logger.error("获取神奇九转筛选结果失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

