"""
指数AI分析API端点
================

提供指数AI分析报告的生成、查询和更新接口。

功能特性：
- 生成指数AI分析报告
- 查询指数AI分析报告
- 更新指数AI分析报告
- 完整的错误处理和日志记录

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.index_ai_analysis_service import IndexAIAnalysisService

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/index-analysis", tags=["指数AI分析"])


# 请求模型
class IndexAIAnalysisRequest(BaseModel):
    """指数AI分析请求"""
    index_name: str = Field(..., description="指数名称")
    force_regenerate: bool = Field(False, description="是否强制重新生成")


class IndexAIReportUpdateRequest(BaseModel):
    """指数AI报告更新请求"""
    analysis_report: str = Field(..., description="分析报告内容")


# 响应模型
class IndexAIAnalysisResponse(BaseModel):
    """指数AI分析响应"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    index_code: str = Field(..., description="指数代码")
    index_name: str = Field(..., description="指数名称")
    report_content: Optional[str] = Field(None, description="报告内容")
    generated_at: Optional[str] = Field(None, description="生成时间")


class IndexAIReportResponse(BaseModel):
    """指数AI报告响应"""
    stock_code: str = Field(..., description="指数代码")
    stock_name: str = Field(..., description="指数名称")
    analysis_report: Optional[str] = Field(None, description="分析报告内容")
    report_status: str = Field(..., description="报告状态")
    generation_completed_at: Optional[datetime] = Field(None, description="生成完成时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")


@router.post("/{index_code}/generate-report", response_model=IndexAIAnalysisResponse)
async def generate_index_ai_report(
    index_code: str,
    request: IndexAIAnalysisRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    生成指数AI分析报告
    
    Args:
        index_code: 指数代码 (1A0001, 399001, 1B0300, 399006)
        request: 生成请求参数
        db: 数据库会话
        
    Returns:
        生成结果
    """
    try:
        # 输入验证
        if not index_code or not index_code.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="指数代码不能为空"
            )
        
        if not request.index_name or not request.index_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="指数名称不能为空"
            )
        
        # 验证指数代码格式
        valid_index_codes = ['1A0001', '399001', '1B0300', '399006']
        if index_code not in valid_index_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的指数代码: {index_code}，支持的代码: {', '.join(valid_index_codes)}"
            )
        
        logger.info(f"收到指数AI分析报告生成请求: {request.index_name} ({index_code})")
        
        # 创建服务实例
        service = IndexAIAnalysisService(db)
        
        # 检查是否已有正在生成的报告
        existing_report = await service.get_index_report(index_code)
        if existing_report and existing_report['report_status'] == 'generating' and not request.force_regenerate:
            logger.info(f"指数 {request.index_name} ({index_code}) 报告正在生成中")
            return IndexAIAnalysisResponse(
                success=True,
                message="报告正在生成中，请稍后查询结果",
                index_code=index_code,
                index_name=request.index_name,
                report_content=None,
                generated_at=None
            )
        
        # 启动后台任务生成报告
        background_tasks.add_task(
            service.generate_index_ai_report,
            index_code=index_code,
            index_name=request.index_name,
            force_regenerate=request.force_regenerate
        )
        
        logger.info(f"指数AI分析报告生成任务已启动: {request.index_name} ({index_code})")
        return IndexAIAnalysisResponse(
            success=True,
            message="指数AI分析报告生成任务已启动，请稍后查询结果",
            index_code=index_code,
            index_name=request.index_name,
            report_content=None,
            generated_at=None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成指数AI分析报告异常: {index_code}, 错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"生成指数AI分析报告失败: {str(e)}"
        )


@router.get("/{index_code}/report", response_model=IndexAIReportResponse)
async def get_index_ai_report(
    index_code: str,
    db: Session = Depends(get_db)
):
    """
    获取指数AI分析报告
    
    Args:
        index_code: 指数代码
        db: 数据库会话
        
    Returns:
        指数AI报告
    """
    try:
        # 输入验证
        if not index_code or not index_code.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="指数代码不能为空"
            )
        
        logger.info(f"查询指数AI分析报告: {index_code}")
        
        # 创建服务实例
        service = IndexAIAnalysisService(db)
        
        # 获取报告
        report_data = await service.get_index_report(index_code)
        
        if not report_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到指数 {index_code} 的AI分析报告"
            )
        
        logger.info(f"获取指数AI分析报告成功: {index_code}")
        
        return IndexAIReportResponse(
            stock_code=report_data['stock_code'],
            stock_name=report_data['stock_name'],
            analysis_report=report_data['analysis_report'],
            report_status=report_data['report_status'],
            generation_completed_at=report_data['generation_completed_at'],
            updated_at=report_data['updated_at']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取指数AI分析报告异常: {index_code}, 错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取指数AI分析报告失败: {str(e)}"
        )


@router.put("/{index_code}/report", response_model=IndexAIReportResponse)
async def update_index_ai_report(
    index_code: str,
    request: IndexAIReportUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    更新指数AI分析报告
    
    Args:
        index_code: 指数代码
        request: 更新请求参数
        db: 数据库会话
        
    Returns:
        更新后的指数AI报告
    """
    try:
        # 输入验证
        if not index_code or not index_code.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="指数代码不能为空"
            )
        
        if not request.analysis_report or not request.analysis_report.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="分析报告内容不能为空"
            )
        
        logger.info(f"更新指数AI分析报告: {index_code}")
        
        # 创建服务实例
        service = IndexAIAnalysisService(db)
        
        # 更新报告（这里需要获取指数名称，暂时使用默认值）
        index_name = service.index_mapping.get(index_code, f"指数{index_code}")
        success = await service.save_index_report_to_db(
            index_code=index_code,
            index_name=index_name,
            content=request.analysis_report
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="更新指数AI分析报告失败"
            )
        
        # 获取更新后的报告
        report_data = await service.get_index_report(index_code)
        
        if not report_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="更新后无法获取报告数据"
            )
        
        logger.info(f"更新指数AI分析报告成功: {index_code}")
        
        return IndexAIReportResponse(
            stock_code=report_data['stock_code'],
            stock_name=report_data['stock_name'],
            analysis_report=report_data['analysis_report'],
            report_status=report_data['report_status'],
            generation_completed_at=report_data['generation_completed_at'],
            updated_at=report_data['updated_at']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新指数AI分析报告异常: {index_code}, 错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新指数AI分析报告失败: {str(e)}"
        )


@router.get("/supported-indices")
async def get_supported_indices():
    """
    获取支持的指数列表
    
    Returns:
        支持的指数信息
    """
    try:
        supported_indices = [
            {
                "code": "1A0001",
                "name": "上证指数",
                "description": "上海证券交易所综合股价指数"
            },
            {
                "code": "399001", 
                "name": "深证成指",
                "description": "深圳证券交易所成份股价指数"
            },
            {
                "code": "1B0300",
                "name": "沪深300",
                "description": "沪深300指数"
            },
            {
                "code": "399006",
                "name": "创业板指",
                "description": "创业板指数"
            }
        ]
        
        logger.info("获取支持的指数列表成功")
        
        return {
            "success": True,
            "message": "获取支持的指数列表成功",
            "supported_indices": supported_indices,
            "total_count": len(supported_indices)
        }
        
    except Exception as e:
        logger.error(f"获取支持的指数列表异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取支持的指数列表失败: {str(e)}"
        )
