"""
KNN批量预测API端点
==================

提供KNN批量预测的HTTP API接口：
- 获取当日预测结果
- 获取历史预测结果
- 手动触发批量预测
- 查询启动任务状态
- 验证预测准确性

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

import logging
import asyncio
from typing import List, Optional
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.services.knn_batch_predict_service import knn_batch_predict_service
from app.services.startup_task_service import startup_task_service
from app.services.knn_ai_analysis_service import knn_ai_analysis_service
from app.core.exceptions import create_http_exception, DataSourceError, BatchPredictionError

logger = logging.getLogger(__name__)

router = APIRouter()


# ==================== Pydantic模型定义 ====================

class BatchPredictionResponse(BaseModel):
    """批量预测响应模型"""
    stock_code: str = Field(..., description="股票代码")
    stock_name: str = Field(..., description="股票名称")
    current_price: float = Field(..., description="当前价格")
    current_trade_date: Optional[str] = Field(None, description="当前价格所在的交易日期（YYYY-MM-DD格式）")
    prediction_1day: float = Field(..., description="1天后预测价格")
    prediction_2day: float = Field(..., description="2天后预测价格")
    prediction_3day: float = Field(..., description="3天后预测价格")
    change_percent_1day: float = Field(..., description="1天预测涨跌幅")
    change_percent_2day: float = Field(..., description="2天预测涨跌幅")
    change_percent_3day: float = Field(..., description="3天预测涨跌幅")
    confidence_3day: float = Field(..., description="3天预测置信度")
    recommendation: str = Field(..., description="操作建议")
    recommendation_color: str = Field(..., description="建议颜色")
    status: str = Field(..., description="预测状态")
    error_message: Optional[str] = Field(None, description="错误信息")
    prediction_ids: Optional[dict] = Field(None, description="预测ID")


class StartupTaskStatusResponse(BaseModel):
    """启动任务状态响应模型"""
    current_status: str = Field(..., description="当前状态")
    is_running: bool = Field(..., description="是否正在运行")
    last_run_time: Optional[str] = Field(None, description="上次运行时间")
    last_run_date: Optional[str] = Field(None, description="上次运行日期")
    last_result: Optional[dict] = Field(None, description="上次运行结果")


class ExecuteResponse(BaseModel):
    """执行响应模型"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="消息")
    data: Optional[dict] = Field(None, description="结果数据")


class ValidationResponse(BaseModel):
    """验证响应模型（已禁用回测，返回占位信息）"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="提示信息")


class ProgressResponse(BaseModel):
    """进度响应模型"""
    is_running: bool = Field(..., description="是否正在运行")
    total: int = Field(..., description="总股票数")
    current: int = Field(..., description="当前已处理数")
    current_stock: str = Field(..., description="当前处理股票")
    success_count: int = Field(..., description="成功数量")
    failed_count: int = Field(..., description="失败数量")
    start_time: Optional[str] = Field(None, description="开始时间")


# ==================== API端点实现 ====================

@router.get("/today", response_model=List[BatchPredictionResponse])
async def get_today_predictions(
    db: Session = Depends(get_db)
):
    """
    获取当日批量预测结果
    
    用于前端页面自动加载当日的预测数据
    
    Returns:
        List[BatchPredictionResponse]: 预测结果列表，按sequence_number排序
    """
    try:
        logger.info("API: 获取当日批量预测结果")
        
        predictions = await knn_batch_predict_service.get_today_predictions(db)
        
        logger.info(f"成功获取{len(predictions)}条当日预测结果")
        
        return predictions
        
    except DataSourceError as e:
        logger.error(f"获取当日预测失败: {e}")
        raise create_http_exception(e, 503)
    except Exception as e:
        logger.error(f"获取当日预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取当日预测失败: {str(e)}")


@router.get("/latest/count")
async def get_latest_predictions_count(
    recommendation_filter: Optional[str] = Query(None, description="建议筛选：强烈买入、买入、持有、卖出、强烈卖出"),
    high_potential_only: Optional[bool] = Query(None, description="是否只显示高潜力股票"),
    db: Session = Depends(get_db)
):
    """
    获取最近一次批量预测结果的总数
    
    Args:
        recommendation_filter: 建议筛选条件
        
    Returns:
        int: 预测结果总数
    """
    try:
        logger.info(f"API: 获取最近一次批量预测结果总数，filter={recommendation_filter}, high_potential_only={high_potential_only}")

        count = await knn_batch_predict_service.get_latest_predictions_count(
            db, recommendation_filter=recommendation_filter, high_potential_only=high_potential_only
        )
        
        logger.info(f"最新预测结果总数: {count}")
        
        return {"total": count}
        
    except DataSourceError as e:
        logger.error(f"获取预测结果总数失败: {e}")
        raise create_http_exception(e, 503)
    except Exception as e:
        logger.error(f"获取预测结果总数失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取预测结果总数失败: {str(e)}")


@router.get("/latest", response_model=List[BatchPredictionResponse])
async def get_latest_predictions(
    page: int = Query(1, ge=1, description="页码，从1开始"),
    page_size: int = Query(50, ge=1, le=100, description="每页数据条数，默认50条"),
    recommendation_filter: Optional[str] = Query(None, description="建议筛选：强烈买入、买入、持有、卖出、强烈卖出"),
    high_potential_only: Optional[bool] = Query(None, description="是否只显示高潜力股票"),
    db: Session = Depends(get_db)
):
    """
    获取最近一次的批量预测结果（分页）
    
    用于前端页面自动加载最新的预测数据，不限于当日
    支持分页查询和筛选，每页默认50条记录
    
    Args:
        page: 页码，从1开始
        page_size: 每页数据条数，默认50条，最大100条
        recommendation_filter: 建议筛选条件
        
    Returns:
        List[BatchPredictionResponse]: 最近一次的预测结果列表，按sequence_number排序
    """
    try:
        logger.info(f"API: 获取最近一次批量预测结果，page={page}, page_size={page_size}, filter={recommendation_filter}, high_potential_only={high_potential_only}")
        logger.info(f"API: 筛选参数类型: {type(recommendation_filter)}, 值: '{recommendation_filter}'")

        predictions = await knn_batch_predict_service.get_latest_predictions_paginated(
            db, page=page, page_size=page_size, recommendation_filter=recommendation_filter, high_potential_only=high_potential_only
        )
        
        logger.info(f"成功获取{len(predictions)}条最新预测结果（第{page}页）")
        
        return predictions
        
    except DataSourceError as e:
        logger.error(f"获取最新预测失败: {e}")
        raise create_http_exception(e, 503)
    except Exception as e:
        logger.error(f"获取最新预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取最新预测失败: {str(e)}")


@router.get("/relevant/{data_type}/{data_code}", response_model=List[BatchPredictionResponse])
async def get_relevant_predictions(
    data_type: str,
    data_code: str,
    db: Session = Depends(get_db)
):
    """
    获取与指定数据类型相关的预测结果
    
    Args:
        data_type: 数据类型 ('index' 或 'stock')
        data_code: 数据代码 (指数代码或股票代码)
        
    Returns:
        List[BatchPredictionResponse]: 相关预测结果列表
    """
    try:
        logger.info(f"API: 获取相关预测结果 - data_type={data_type}, data_code={data_code}")
        
        # 验证数据类型
        if data_type not in ['index', 'stock']:
            raise HTTPException(status_code=400, detail="数据类型错误，应为'index'或'stock'")
        
        # 验证数据代码格式
        if not data_code or len(data_code.strip()) == 0:
            raise HTTPException(status_code=400, detail="数据代码不能为空")
        
        predictions = await knn_batch_predict_service.get_relevant_predictions(
            db, data_type, data_code.strip()
        )
        
        logger.info(f"成功获取{len(predictions)}条相关预测结果")
        
        return predictions
        
    except HTTPException:
        raise
    except DataSourceError as e:
        logger.error(f"获取相关预测失败: {e}")
        raise create_http_exception(e, 503)
    except Exception as e:
        logger.error(f"获取相关预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取相关预测失败: {str(e)}")


@router.get("/history/{target_date}", response_model=List[BatchPredictionResponse])
async def get_predictions_by_date(
    target_date: str,
    db: Session = Depends(get_db)
):
    """
    获取指定日期的预测结果
    
    Args:
        target_date: 目标日期（YYYY-MM-DD格式）
        
    Returns:
        List[BatchPredictionResponse]: 预测结果列表
    """
    try:
        logger.info(f"API: 获取{target_date}的批量预测结果")
        
        # 解析日期
        try:
            date_obj = datetime.strptime(target_date, '%Y-%m-%d').date()
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为YYYY-MM-DD")
        
        predictions = await knn_batch_predict_service.get_predictions_by_date(db, date_obj)
        
        logger.info(f"成功获取{len(predictions)}条{target_date}的预测结果")
        
        return predictions
        
    except HTTPException:
        raise
    except DataSourceError as e:
        logger.error(f"获取历史预测失败: {e}")
        raise create_http_exception(e, 503)
    except Exception as e:
        logger.error(f"获取历史预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取历史预测失败: {str(e)}")


@router.post("/execute", response_model=ExecuteResponse)
async def execute_batch_prediction(
    force: bool = Query(True, description="是否强制重新预测"),
    db: Session = Depends(get_db)
):
    """
    手动触发批量预测 - 基于stock_kline_data表的所有股票
    
    根据stock_kline_data表中的所有股票重新进行KNN集成学习算法预测，
    只保存"强烈买入"或"强烈卖出"的股票到knn_batch_predict表
    
    Args:
        force: 是否强制重新预测（默认True）
        
    Returns:
        ExecuteResponse: 执行结果
    """
    try:
        logger.info(f"API: 手动触发批量预测，force={force}")
        
        # 执行批量预测
        result = await knn_batch_predict_service.execute_batch_prediction(db, force=force)
        
        return ExecuteResponse(
            success=True,
            message=f"批量预测已完成: 成功{result['success']}/{result['total']}",
            data=result
        )
        
    except BatchPredictionError as e:
        logger.error(f"批量预测失败: {e}")
        raise create_http_exception(e, 500)
    except Exception as e:
        logger.error(f"批量预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"批量预测失败: {str(e)}")


@router.get("/progress", response_model=ProgressResponse)
async def get_prediction_progress():
    """
    获取批量预测进度
    
    用于前端轮询当前预测进度
    
    Returns:
        ProgressResponse: 进度信息
    """
    try:
        logger.debug("API: 获取批量预测进度")
        
        progress = knn_batch_predict_service.get_progress()
        
        return ProgressResponse(**progress)
        
    except Exception as e:
        logger.error(f"获取预测进度失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取预测进度失败: {str(e)}")


@router.get("/status", response_model=StartupTaskStatusResponse)
async def get_startup_task_status():
    """
    查询启动任务状态
    
    用于前端查询后台任务的执行状态
    
    Returns:
        StartupTaskStatusResponse: 启动任务状态
    """
    try:
        logger.info("API: 查询启动任务状态")
        
        status = startup_task_service.get_status()
        
        return StartupTaskStatusResponse(**status)
        
    except Exception as e:
        logger.error(f"查询启动任务状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询启动任务状态失败: {str(e)}")


@router.post("/validate/{target_date}", response_model=ValidationResponse)
async def validate_predictions(
    target_date: str,
    db: Session = Depends(get_db)
):
    """
    验证功能已关闭（无回测需求），返回占位信息
    
    Args:
        target_date: 验证日期（YYYY-MM-DD格式）
        
    Returns:
        ValidationResponse: 验证结果
    """
    try:
        logger.info(f"API: 验证功能已关闭，请勿调用 /validate 接口")
        return ValidationResponse(success=False, message="validation disabled")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"验证预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"验证预测失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "knn_batch_predict",
        "version": "1.0"
    }

