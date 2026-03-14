"""
KNN算法优化API端点
==================

提供KNN算法优化相关的HTTP API接口。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

import logging
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.services.knn_optimization_service import knn_optimization_service
from app.core.knn_config import knn_algorithm_config

logger = logging.getLogger(__name__)

router = APIRouter()


# ==================== Pydantic模型定义 ====================

class StatisticsResponse(BaseModel):
    """统计数据响应"""
    period: dict = Field(..., description="统计周期")
    total_predictions: int = Field(..., description="总预测数")
    overall: dict = Field(..., description="整体统计")
    by_prediction_days: dict = Field(..., description="按预测天数分组")
    trend: list = Field(..., description="趋势数据")
    model_performance: Optional[dict] = Field(None, description="模型性能对比")
    current_config: dict = Field(..., description="当前配置")


class OptimizationRequest(BaseModel):
    """优化请求"""
    trigger_user: str = Field(default='manual', description="触发用户")


class OptimizationAnalysisResponse(BaseModel):
    """优化分析响应"""
    old_weights: dict = Field(..., description="当前权重")
    new_weights: dict = Field(..., description="建议权重")
    current_performance: dict = Field(..., description="当前性能")
    expected_performance: dict = Field(..., description="预期性能")
    expected_improvement: float = Field(..., description="预期提升")
    optimization_method: str = Field(..., description="优化方法")
    sample_size: int = Field(..., description="样本数量")


class ApplyOptimizationRequest(BaseModel):
    """应用优化请求"""
    optimization_result: dict = Field(..., description="优化结果")
    trigger_user: str = Field(default='manual', description="触发用户")


class ApplyOptimizationResponse(BaseModel):
    """应用优化响应"""
    success: bool = Field(..., description="是否成功")
    optimization_id: int = Field(..., description="优化记录ID")
    config_version: int = Field(..., description="新配置版本")
    message: str = Field(..., description="消息")


class OptimizationHistoryResponse(BaseModel):
    """优化历史响应"""
    histories: list = Field(..., description="历史记录列表")


class CurrentConfigResponse(BaseModel):
    """当前配置响应"""
    version: int = Field(..., description="版本号")
    ensemble_weights: dict = Field(..., description="集成权重")
    k_value_range: dict = Field(..., description="K值范围")
    feature_config: dict = Field(..., description="特征配置")
    training_config: dict = Field(..., description="训练配置")
    last_updated: Optional[str] = Field(None, description="最后更新时间")
    optimized_by: Optional[str] = Field(None, description="优化者")


class SuggestionResponse(BaseModel):
    """优化建议响应"""
    should_optimize: bool = Field(..., description="是否建议优化")
    reason: Optional[str] = Field(None, description="建议原因")


# ==================== API端点实现 ====================

@router.get("/statistics", response_model=StatisticsResponse)
async def get_statistics(
    days: int = Query(default=7, ge=1, le=30, description="统计天数"),
    db: Session = Depends(get_db)
):
    """
    获取批量预测统计数据
    
    包括准确率、误差指标、趋势分析等
    
    Args:
        days: 统计天数（7-90天）
        
    Returns:
        StatisticsResponse: 统计数据
    """
    try:
        logger.info(f"API: 获取KNN统计数据，周期={days}天")
        
        stats = await knn_optimization_service.get_batch_prediction_statistics(
            db=db,
            days=days
        )
        
        logger.info(f"API: 成功返回统计数据，总预测数={stats['total_predictions']}")
        
        return stats
        
    except Exception as e:
        logger.error(f"API: 获取统计数据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取统计数据失败: {str(e)}")


@router.post("/analyze", response_model=OptimizationAnalysisResponse)
async def analyze_optimization(
    request: OptimizationRequest,
    db: Session = Depends(get_db)
):
    """
    分析并生成优化建议
    
    不实际应用，只返回优化分析结果
    
    Args:
        request: 优化请求
        
    Returns:
        OptimizationAnalysisResponse: 优化分析结果
    """
    try:
        logger.info(f"API: 分析优化建议，用户={request.trigger_user}")
        
        result = await knn_optimization_service.optimize_parameters(
            db=db,
            trigger_user=request.trigger_user
        )
        
        logger.info(f"API: 分析完成，预期提升={result['expected_improvement']*100:.2f}%")
        
        return result
        
    except ValueError as e:
        logger.warning(f"API: 分析优化失败(参数错误): {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"API: 分析优化失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析优化失败: {str(e)}")


@router.post("/apply", response_model=ApplyOptimizationResponse)
async def apply_optimization(
    request: ApplyOptimizationRequest,
    db: Session = Depends(get_db)
):
    """
    应用优化结果
    
    将优化后的参数写入数据库并更新全局配置
    
    Args:
        request: 应用优化请求
        
    Returns:
        ApplyOptimizationResponse: 应用结果
    """
    try:
        logger.info(f"API: 应用优化，用户={request.trigger_user}")
        
        result = await knn_optimization_service.apply_optimization(
            db=db,
            optimization_result=request.optimization_result,
            trigger_user=request.trigger_user
        )
        
        logger.info(f"API: ✅ 优化已应用，新版本=v{result['config_version']}")
        
        return result
        
    except Exception as e:
        logger.error(f"API: 应用优化失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"应用优化失败: {str(e)}")


@router.get("/history", response_model=OptimizationHistoryResponse)
async def get_optimization_history(
    limit: int = Query(default=10, ge=1, le=50, description="返回记录数"),
    db: Session = Depends(get_db)
):
    """
    获取优化历史记录
    
    Args:
        limit: 返回记录数（1-50）
        
    Returns:
        OptimizationHistoryResponse: 历史记录列表
    """
    try:
        logger.info(f"API: 获取优化历史，limit={limit}")
        
        histories = await knn_optimization_service.get_optimization_history(
            db=db,
            limit=limit
        )
        
        logger.info(f"API: 成功返回{len(histories)}条历史记录")
        
        return {"histories": histories}
        
    except Exception as e:
        logger.error(f"API: 获取优化历史失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取优化历史失败: {str(e)}")


@router.get("/config", response_model=CurrentConfigResponse)
async def get_current_config():
    """
    获取当前算法配置
    
    Returns:
        CurrentConfigResponse: 当前配置
    """
    try:
        logger.info("API: 获取当前配置")
        
        config = knn_algorithm_config.get_full_config()
        
        logger.info(f"API: 返回配置版本=v{config['version']}")
        
        return config
        
    except Exception as e:
        logger.error(f"API: 获取配置失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


@router.get("/suggestion", response_model=SuggestionResponse)
async def get_optimization_suggestion(
    db: Session = Depends(get_db)
):
    """
    获取优化建议
    
    判断当前是否应该进行优化
    
    Returns:
        SuggestionResponse: 优化建议
    """
    try:
        logger.info("API: 检查优化建议")
        
        should_optimize, reason = await knn_optimization_service.should_suggest_optimization(db)
        
        logger.info(f"API: 建议优化={should_optimize}, 原因={reason}")
        
        return {
            "should_optimize": should_optimize,
            "reason": reason
        }
        
    except Exception as e:
        logger.error(f"API: 获取优化建议失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取优化建议失败: {str(e)}")


@router.get("/health")
async def health_check():
    """
    健康检查
    
    Returns:
        dict: 健康状态
    """
    return {
        "status": "healthy",
        "service": "knn_optimization",
        "config_version": knn_algorithm_config.version,
        "timestamp": datetime.now().isoformat()
    }

