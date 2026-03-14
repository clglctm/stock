"""
多维价格分析API模块
====================

提供多维价格分析的REST API接口：
- 综合分析接口
- 支撑阻力位分析接口
- 周期检测接口
- 形态识别接口
- 流式接口
- 历史结果查询接口

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-28
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.schemas.multi_dimensional_price_analysis import (
    MultiDimensionalAnalysisRequest,
    MultiDimensionalAnalysisResponse,
    PivotPointRequest,
    PivotPointResponse,
    WaveletCycleRequest,
    WaveletCycleResponse,
    PatternRecognitionRequest,
    PatternRecognitionResponse,
    TradingDecision
)
from app.services.multi_dimensional_price_analysis_service import (
    MultiDimensionalPriceAnalysisService
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/analyze", response_model=MultiDimensionalAnalysisResponse)
async def analyze_all_dimensions(
    request: MultiDimensionalAnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    综合分析所有维度
    
    同时计算支撑阻力位、周期检测和形态识别
    """
    try:
        logger.info(f"API: 开始多维价格分析 - {request.stock_code}")
        
        service = MultiDimensionalPriceAnalysisService(db)
        
        result = service.analyze_all_dimensions(
            stock_code=request.stock_code,
            period=request.period,
            start_date=request.start_date,
            end_date=request.end_date,
            include_pivot_points=request.include_pivot_points,
            include_cycles=request.include_cycles,
            include_patterns=request.include_patterns,
            use_cache=request.use_cache
        )
        
        # 转换为响应格式
        pivot_response = None
        if result.get('pivot_points'):
            try:
                pivot_response = PivotPointResponse(**result['pivot_points'])
            except Exception as e:
                logger.warning(f"转换支撑阻力位响应失败: {e}")
        
        cycle_response = None
        if result.get('wavelet_cycles'):
            try:
                cycle_response = WaveletCycleResponse(**result['wavelet_cycles'])
            except Exception as e:
                logger.warning(f"转换周期检测响应失败: {e}")
        
        pattern_response = None
        if result.get('patterns'):
            try:
                pattern_response = PatternRecognitionResponse(**result['patterns'])
            except Exception as e:
                logger.warning(f"转换形态识别响应失败: {e}")
        
        trading_decision = None
        if result.get('trading_decision'):
            try:
                trading_decision = TradingDecision(**result['trading_decision'])
            except Exception as e:
                logger.warning(f"转换交易决策响应失败: {e}")
        
        timestamp = datetime.now()
        if result.get('timestamp'):
            try:
                if isinstance(result['timestamp'], str):
                    timestamp = datetime.fromisoformat(result['timestamp'].replace('Z', '+00:00'))
            except Exception:
                pass
        
        response = MultiDimensionalAnalysisResponse(
            success=result.get('success', True),
            message=result.get('message', '分析完成'),
            stock_code=result['stock_code'],
            period=result['period'],
            start_date=result['start_date'],
            end_date=result['end_date'],
            pivot_points=pivot_response,
            wavelet_cycles=cycle_response,
            patterns=pattern_response,
            trading_decision=trading_decision,
            analysis_time=result.get('analysis_time', 0.0),
            timestamp=timestamp
        )
        
        logger.info(f"API: 多维价格分析完成 - {request.stock_code}")
        return response
        
    except Exception as e:
        logger.error(f"API: 多维价格分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/pivot-points", response_model=PivotPointResponse)
async def get_pivot_points(
    request: PivotPointRequest,
    db: Session = Depends(get_db)
):
    """
    获取动态支撑阻力位分析结果
    """
    try:
        logger.info(f"API: 获取支撑阻力位 - {request.stock_code}")
        
        service = MultiDimensionalPriceAnalysisService(db)
        kline_data = service.get_kline_data(
            request.stock_code,
            request.period,
            request.start_date,
            request.end_date
        )
        
        result = service.calculate_dynamic_pivot_points(
            kline_data,
            request.vwap_window,
            request.alpha_window
        )
        
        response = PivotPointResponse(**result)
        logger.info(f"API: 支撑阻力位分析完成 - {request.stock_code}")
        return response
        
    except Exception as e:
        logger.error(f"API: 支撑阻力位分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/cycles", response_model=WaveletCycleResponse)
async def get_wavelet_cycles(
    request: WaveletCycleRequest,
    db: Session = Depends(get_db)
):
    """
    获取小波周期检测结果
    """
    try:
        logger.info(f"API: 获取周期检测 - {request.stock_code}")
        
        service = MultiDimensionalPriceAnalysisService(db)
        kline_data = service.get_kline_data(
            request.stock_code,
            request.period,
            request.start_date,
            request.end_date
        )
        
        result = service.calculate_wavelet_cycles(
            kline_data,
            request.min_scale,
            request.max_scale,
            request.significance_threshold
        )
        
        response = WaveletCycleResponse(**result)
        logger.info(f"API: 周期检测完成 - {request.stock_code}")
        return response
        
    except Exception as e:
        logger.error(f"API: 周期检测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/patterns", response_model=PatternRecognitionResponse)
async def recognize_patterns(
    request: PatternRecognitionRequest,
    db: Session = Depends(get_db)
):
    """
    获取价格形态识别结果
    """
    try:
        logger.info(f"API: 获取形态识别 - {request.stock_code}")
        
        service = MultiDimensionalPriceAnalysisService(db)
        kline_data = service.get_kline_data(
            request.stock_code,
            request.period,
            request.start_date,
            request.end_date
        )
        
        result = service.recognize_price_patterns(
            kline_data,
            request.pattern_types,
            request.confidence_threshold
        )
        
        response = PatternRecognitionResponse(**result)
        logger.info(f"API: 形态识别完成 - {request.stock_code}")
        return response
        
    except Exception as e:
        logger.error(f"API: 形态识别失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.get("/history/{stock_code}")
async def get_history_results(
    stock_code: str,
    period: str = Query("daily", description="数据周期"),
    db: Session = Depends(get_db)
):
    """
    获取历史分析结果（从缓存或数据库）
    """
    try:
        logger.info(f"API: 获取历史结果 - {stock_code}")
        
        service = MultiDimensionalPriceAnalysisService(db)
        cached_result = service.get_cached_result(stock_code, period)
        
        if cached_result:
            return {
                "success": True,
                "message": "获取历史结果成功",
                "data": cached_result,
                "from_cache": True
            }
        else:
            return {
                "success": False,
                "message": "未找到历史结果",
                "data": None,
                "from_cache": False
            }
        
    except Exception as e:
        logger.error(f"API: 获取历史结果失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")

