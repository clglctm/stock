"""
AI智能选股API端点
================

提供AI智能选股相关的API接口：
1. 生成AI智能选股推荐
2. 获取最新AI推荐内容
3. 获取AI推荐历史记录

作者: 股票分析大师团队
版本: v2.0
创建时间: 2025-01-15
"""

import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.services.ai_stock_selection_service import ai_stock_selection_service
from app.models.ai_stocks import AIStocks

logger = logging.getLogger(__name__)

router = APIRouter(tags=["AI智能选股"])

class AIRecommendationRequest(BaseModel):
    """AI推荐生成请求模型"""
    industry_filter: Optional[List[str]] = None
    limit: Optional[int] = None

@router.post("/generate")
async def generate_ai_recommendation(
    request: Optional[AIRecommendationRequest] = None,
    db: Session = Depends(get_db)
):
    """生成AI智能选股推荐"""
    try:
        logger.info("收到AI智能选股推荐生成请求")
        
        # 获取筛选参数
        industry_filter = request.industry_filter if request else None
        limit = request.limit if request else None
        
        result = await ai_stock_selection_service.generate_ai_recommendation(
            db,
            industry_filter=industry_filter,
            limit=limit
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": f"AI智能选股推荐生成成功，分析了 {result['stocks_analyzed']} 只股票",
                "data": {
                    "ai_record_id": result["ai_record_id"],
                    "stocks_analyzed": result["stocks_analyzed"],
                    "analysis_duration_ms": result["analysis_duration_ms"],
                    "memory_usage_mb": result["memory_usage_mb"],
                    "status": result.get("status", "completed")
                }
            }
        else:
            error_msg = result.get("error", "未知错误")
            logger.error(f"AI智能选股推荐生成失败: {error_msg}")
            raise HTTPException(
                status_code=500,
                detail=f"AI智能选股推荐生成失败: {error_msg}"
            )
        
    except Exception as e:
        logger.error(f"生成AI智能选股推荐失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"生成AI智能选股推荐失败: {str(e)}"
        )

@router.post("/force-generate")
async def force_generate_ai_recommendation(
    db: Session = Depends(get_db)
):
    """强制生成AI智能选股推荐（忽略时间限制）"""
    try:
        logger.info("收到强制生成AI智能选股推荐请求")
        
        result = await ai_stock_selection_service.generate_ai_recommendation(db)
        
        if result["success"]:
            return {
                "success": True,
                "message": f"强制生成AI智能选股推荐成功，分析了 {result['stocks_analyzed']} 只股票",
                "data": {
                    "ai_record_id": result["ai_record_id"],
                    "stocks_analyzed": result["stocks_analyzed"],
                    "analysis_duration_ms": result["analysis_duration_ms"],
                    "memory_usage_mb": result["memory_usage_mb"]
                }
            }
        else:
            raise HTTPException(
                status_code=500,
                detail=f"强制生成AI智能选股推荐失败: {result['error']}"
            )
        
    except Exception as e:
        logger.error(f"强制生成AI智能选股推荐失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"强制生成AI智能选股推荐失败: {str(e)}"
        )

@router.get("/latest")
async def get_latest_ai_recommendation(
    db: Session = Depends(get_db)
):
    """获取最新的AI推荐内容"""
    try:
        logger.info("收到获取最新AI推荐内容请求")
        
        recommendation = await ai_stock_selection_service.get_latest_ai_recommendation(db)
        
        if recommendation:
            return {
                "success": True,
                "message": "成功获取最新AI推荐内容",
                "data": recommendation
            }
        else:
            return {
                "success": False,
                "message": "没有找到已完成的AI推荐记录",
                "data": None
            }
        
    except Exception as e:
        logger.error(f"获取最新AI推荐内容失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取最新AI推荐内容失败: {str(e)}"
        )

@router.get("/history")
async def get_ai_recommendation_history(
    limit: int = Query(10, ge=1, le=50, description="获取记录数量限制"),
    db: Session = Depends(get_db)
):
    """获取AI推荐历史记录"""
    try:
        logger.info(f"收到获取AI推荐历史请求，限制: {limit}")
        
        history = await ai_stock_selection_service.get_ai_recommendation_history(db, limit)
        
        return {
            "success": True,
            "message": f"成功获取 {len(history)} 条AI推荐历史记录",
            "data": history
        }
        
    except Exception as e:
        logger.error(f"获取AI推荐历史失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取AI推荐历史失败: {str(e)}"
        )

@router.get("/progress/{record_id}")
async def get_ai_recommendation_progress(
    record_id: int,
    db: Session = Depends(get_db)
):
    """获取AI推荐生成进度"""
    try:
        ai_record = db.query(AIStocks).filter(AIStocks.id == record_id).first()
        
        if not ai_record:
            raise HTTPException(
                status_code=404,
                detail=f"未找到ID为 {record_id} 的AI推荐记录"
            )
        
        # 计算内容长度
        content_length = len(ai_record.ai_recommendation_content) if ai_record.ai_recommendation_content else 0
        
        return {
            "success": True,
            "message": "成功获取AI推荐进度",
            "data": {
                "progress_percentage": ai_record.progress_percentage,
                "processed_stocks": ai_record.processed_stocks,
                "total_stocks": ai_record.total_stocks,
                "status": ai_record.status,
                "content_length": content_length,
                "content_preview": ai_record.ai_recommendation_content[:100] if ai_record.ai_recommendation_content and len(ai_record.ai_recommendation_content) > 0 else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取AI推荐进度失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取AI推荐进度失败: {str(e)}"
        )

@router.get("/status")
async def get_ai_recommendation_status(
    db: Session = Depends(get_db)
):
    """获取AI推荐生成状态"""
    try:
        # 查询最新的分析记录
        latest_record = db.query(AIStocks).order_by(AIStocks.created_at.desc()).first()
        
        if not latest_record:
            return {
                "success": True,
                "message": "没有找到任何AI推荐记录",
                "data": {
                    "status": "no_records",
                    "last_analysis_time": None
                }
            }
        
        return {
            "success": True,
            "message": "成功获取AI推荐状态",
            "data": {
                "status": latest_record.status,
                "last_analysis_time": latest_record.created_at.isoformat() if latest_record.created_at else None,
                "stocks_analyzed": latest_record.stocks_analyzed,
                "analysis_duration_ms": latest_record.analysis_duration_ms,
                "error_message": latest_record.error_message,
                "progress_percentage": latest_record.progress_percentage,
                "processed_stocks": latest_record.processed_stocks,
                "total_stocks": latest_record.total_stocks
            }
        }
        
    except Exception as e:
        logger.error(f"获取AI推荐状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取AI推荐状态失败: {str(e)}"
        )
