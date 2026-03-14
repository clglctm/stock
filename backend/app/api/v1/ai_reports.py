"""
AI分析报告API路由 - AI智能分析报告管理核心接口
==============================================

核心功能：
1. 提供AI分析报告的创建和管理接口
2. 支持多种分析类型的报告生成
3. 提供报告内容的更新和修改功能
4. 支持报告状态查询和历史记录
5. 集成指数AI分析服务

技术特性：
- 流式响应：支持实时流式报告生成
- 多模型支持：集成多种AI模型服务
- 状态管理：完整的报告状态跟踪
- 内容管理：支持报告内容的动态更新
- 错误处理：完善的错误处理和重试机制

支持的接口：
- 报告创建：创建新的AI分析报告
- 报告生成：生成AI分析内容
- 内容更新：更新报告内容
- 状态查询：查询报告生成状态
- 历史记录：获取报告历史记录

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
最后更新: 2025-01-14
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
import logging

from app.core.deps import get_db
from app.services.ai_report_service import AIReportService
from app.services.index_ai_analysis_service import IndexAIAnalysisService
from app.services.industry_analysis_service import IndustryAnalysisService
from app.schemas.ai_report import (
    AIReportResponse,
    AIReportGenerateRequest,
    AIReportUpdateContentRequest,
    AIReportStatusResponse,
    AIReportCreateRequest
)

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/", response_model=AIReportResponse)
async def create_ai_report(
    request: AIReportCreateRequest,
    db: Session = Depends(get_db)
):
    """
    创建AI分析报告（新增端点）
    
    Args:
        request: 创建请求参数
        db: 数据库会话
        
    Returns:
        创建的AI报告数据
    """
    try:
        # 输入验证
        if not request.stock_code or not request.stock_code.strip():
            raise HTTPException(
                status_code=400,
                detail="股票代码不能为空"
            )
        
        if not request.stock_name or not request.stock_name.strip():
            raise HTTPException(
                status_code=400,
                detail="股票名称不能为空"
            )
        
        if not request.analysis_report or not request.analysis_report.strip():
            raise HTTPException(
                status_code=400,
                detail="分析报告内容不能为空"
            )
        
        # 验证报告内容长度
        if len(request.analysis_report) > 100000:  # 100KB限制
            raise HTTPException(
                status_code=400,
                detail="报告内容过长，请减少内容后重试"
            )
        
        service = AIReportService(db)
        
        # 检查是否已存在报告
        existing_report = service.get_report(request.stock_code)
        if existing_report:
            # 如果已存在，更新内容
            report = service.update_report_content(
                stock_code=request.stock_code,
                content=request.analysis_report
            )
            logger.info(f"更新现有AI报告: {request.stock_code}")
        else:
            # 创建新报告
            from app.models.ai_report import AIReport
            from datetime import datetime
            
            new_report = AIReport(
                stock_code=request.stock_code,
                stock_name=request.stock_name,
                analysis_report=request.analysis_report,
                report_status='completed',
                generation_started_at=request.generation_started_at or datetime.now(),
                generation_completed_at=request.generation_completed_at or datetime.now(),
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            db.add(new_report)
            db.commit()
            db.refresh(new_report)
            
            report = new_report
            logger.info(f"创建新AI报告: {request.stock_code}")
        
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建AI报告失败: {request.stock_code}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"创建AI报告失败: {str(e)}"
        )

@router.get("/{stock_code}", response_model=AIReportResponse)
async def get_ai_report(
    stock_code: str,
    db: Session = Depends(get_db)
):
    """
    获取AI分析报告（增强版，带详细错误处理）
    
    Args:
        stock_code: 股票代码
        db: 数据库会话
        
    Returns:
        AI报告数据
    """
    try:
        # 输入验证
        if not stock_code or not stock_code.strip():
            raise HTTPException(
                status_code=400,
                detail="股票代码不能为空"
            )
        
        # 验证股票代码格式（6位数字或指数代码）
        if not (len(stock_code) == 6 and stock_code.isdigit()) and stock_code not in ['1A0001', '399001', '1B0300', '399006']:
            logger.warning(f"股票代码格式可能不正确: {stock_code}")
        
        service = AIReportService(db)
        report = service.get_report(stock_code)
        
        if not report:
            # 如果不存在，返回404
            raise HTTPException(
                status_code=404,
                detail=f"股票 {stock_code} 的AI报告不存在"
            )
        
        logger.info(f"成功获取AI报告: {stock_code}")
        return report
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"参数验证失败: {stock_code}, 错误: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"参数验证失败: {str(e)}"
        )
    except Exception as e:
        logger.error(f"获取AI报告失败: {stock_code}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取AI报告失败: {str(e)}"
        )

@router.post("/{stock_code}/generate", response_model=AIReportStatusResponse)
async def generate_ai_report(
    stock_code: str,
    request: AIReportGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    生成AI分析报告（增强版，带详细错误处理）
    
    Args:
        stock_code: 股票代码
        request: 生成请求参数
        db: 数据库会话
        
    Returns:
        生成状态
    """
    try:
        # 输入验证
        if not stock_code or not stock_code.strip():
            raise HTTPException(
                status_code=400,
                detail="股票代码不能为空"
            )
        
        if not request.stock_name or not request.stock_name.strip():
            raise HTTPException(
                status_code=400,
                detail="股票名称不能为空"
            )
        
        # 验证股票代码格式
        if not (len(stock_code) == 6 and stock_code.isdigit()) and stock_code not in ['1A0001', '399001', '1B0300', '399006']:
            logger.warning(f"股票代码格式可能不正确: {stock_code}")
        
        service = AIReportService(db)
        
        # 检查是否已有正在生成的报告
        existing_report = service.get_report(stock_code)
        if existing_report and existing_report.report_status == 'generating' and not request.force_regenerate:
            # 检查是否超时（超过10分钟认为超时）
            if existing_report.generation_started_at:
                from datetime import datetime, timedelta
                elapsed = datetime.now() - existing_report.generation_started_at
                if elapsed < timedelta(minutes=10):
                    return AIReportStatusResponse(
                        stock_code=stock_code,
                        report_status='generating',
                        message='报告正在生成中，请稍候',
                        updated_at=existing_report.generation_started_at
                    )
        
        result = await service.generate_report(
            stock_code=stock_code,
            stock_name=request.stock_name,
            force_regenerate=request.force_regenerate
        )
        
        logger.info(f"AI报告生成请求处理完成: {stock_code}, 状态: {result['status']}")
        return AIReportStatusResponse(
            stock_code=stock_code,
            report_status=result['status'],
            message=result['message'],
            updated_at=result.get('completed_at')
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"参数验证失败: {stock_code}, 错误: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"参数验证失败: {str(e)}"
        )
    except Exception as e:
        logger.error(f"生成AI报告失败: {stock_code}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"生成AI报告失败: {str(e)}"
        )

@router.put("/{stock_code}/content", response_model=AIReportResponse)
async def update_report_content(
    stock_code: str,
    request: AIReportUpdateContentRequest,
    db: Session = Depends(get_db)
):
    """
    更新报告内容（用户编辑后保存）（增强版，带详细错误处理和验证）
    
    Args:
        stock_code: 股票代码
        request: 更新请求
        db: 数据库会话
        
    Returns:
        更新后的报告数据
    """
    try:
        # 输入验证
        if not stock_code or not stock_code.strip():
            raise HTTPException(
                status_code=400,
                detail="股票代码不能为空"
            )
        
        if not request.analysis_report or not request.analysis_report.strip():
            raise HTTPException(
                status_code=400,
                detail="报告内容不能为空"
            )
        
        # 验证报告内容长度
        if len(request.analysis_report) > 100000:  # 100KB限制
            raise HTTPException(
                status_code=400,
                detail="报告内容过长，请减少内容后重试"
            )
        
        # 验证股票代码格式
        if not (len(stock_code) == 6 and stock_code.isdigit()) and stock_code not in ['1A0001', '399001', '1B0300', '399006']:
            logger.warning(f"股票代码格式可能不正确: {stock_code}")
        
        service = AIReportService(db)
        
        # 检查报告是否存在
        existing_report = service.get_report(stock_code)
        if not existing_report:
            logger.warning(f"报告不存在，将创建新记录: {stock_code}")
            # 如果报告不存在，创建一个新的
            existing_report = service.create_empty_report(stock_code, f"股票{stock_code}")
        
        # 更新报告内容
        report = service.update_report_content(
            stock_code=stock_code,
            content=request.analysis_report
        )
        
        # 验证更新结果
        if not report or not report.analysis_report:
            logger.error(f"更新后验证失败: {stock_code}")
            raise HTTPException(
                status_code=500,
                detail="报告更新失败，请重试"
            )
        
        # 验证内容是否一致
        if report.analysis_report != request.analysis_report:
            logger.warning(f"保存的内容与请求内容不完全一致: {stock_code}")
        
        logger.info(f"成功更新报告内容: {stock_code}, 内容长度: {len(report.analysis_report)}")
        return report
        
    except ValueError as e:
        logger.error(f"报告不存在: {stock_code}, 错误: {e}")
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新报告内容失败: {stock_code}, 错误: {e}")
        # 根据错误类型返回不同的状态码
        if "connection" in str(e).lower() or "timeout" in str(e).lower():
            raise HTTPException(
                status_code=503,
                detail="服务暂时不可用，请稍后重试"
            )
        elif "integrity" in str(e).lower() or "constraint" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail="数据冲突，请刷新后重试"
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"更新报告内容失败: {str(e)}"
            )

@router.get("/industry/{industry_name}", response_model=AIReportResponse)
async def get_industry_report(
    industry_name: str,
    db: Session = Depends(get_db)
):
    """
    通过行业名称获取行业分析报告
    
    Args:
        industry_name: 行业中文名称（如"科技"）
        db: 数据库会话
        
    Returns:
        行业AI报告数据
    """
    try:
        service = AIReportService(db)
        report = service.get_industry_report_by_name(industry_name)
        
        if not report:
            # 如果不存在，返回404
            raise HTTPException(
                status_code=404,
                detail=f"行业 {industry_name} 的分析报告不存在"
            )
        
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取行业报告失败: {industry_name}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取行业报告失败: {str(e)}"
        )

@router.put("/industry/{industry_id}", response_model=AIReportResponse)
async def update_industry_report(
    industry_id: str,
    request: AIReportUpdateContentRequest,
    industry_name: str = None,
    db: Session = Depends(get_db)
):
    """
    更新行业报告内容（如果不存在则创建）
    
    Args:
        industry_id: 行业ID（英文，如"technology"）
        request: 更新请求，包含新的报告内容
        industry_name: 行业中文名称（查询参数，创建新记录时需要）
        db: 数据库会话
        
    Returns:
        更新后的报告数据
    """
    try:
        service = AIReportService(db)
        report = service.update_industry_report(
            industry_id=industry_id,
            report_content=request.analysis_report,
            industry_name=industry_name
        )
        
        return report
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"更新行业报告失败: {industry_id}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"更新行业报告失败: {str(e)}"
        )


@router.get("/index/{index_code}", response_model=AIReportResponse)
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
        指数AI报告数据
    """
    try:
        # 输入验证
        if not index_code or not index_code.strip():
            raise HTTPException(
                status_code=400,
                detail="指数代码不能为空"
            )
        
        logger.info(f"查询指数AI分析报告: {index_code}")
        
        # 创建指数分析服务实例
        index_service = IndexAIAnalysisService(db)
        
        # 获取报告
        report_data = await index_service.get_index_report(index_code)
        
        if not report_data:
            raise HTTPException(
                status_code=404,
                detail=f"未找到指数 {index_code} 的AI分析报告"
            )
        
        logger.info(f"获取指数AI分析报告成功: {index_code}")
        
        return AIReportResponse(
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
            status_code=500,
            detail=f"获取指数AI分析报告失败: {str(e)}"
        )


@router.put("/index/{index_code}", response_model=AIReportResponse)
async def update_index_ai_report(
    index_code: str,
    request: AIReportUpdateContentRequest,
    db: Session = Depends(get_db)
):
    """
    更新指数AI分析报告

    Args:
        index_code: 指数代码
        request: 更新请求参数
        db: 数据库会话

    Returns:
        更新后的指数AI报告数据
    """
    try:
        # 输入验证
        if not index_code or not index_code.strip():
            raise HTTPException(
                status_code=400,
                detail="指数代码不能为空"
            )

        if not request.analysis_report or not request.analysis_report.strip():
            raise HTTPException(
                status_code=400,
                detail="分析报告内容不能为空"
            )

        logger.info(f"更新指数AI分析报告: {index_code}")

        # 创建指数分析服务实例
        index_service = IndexAIAnalysisService(db)

        # 获取指数名称
        index_name = index_service.index_mapping.get(index_code, f"指数{index_code}")

        # 更新报告
        success = await index_service.save_index_report_to_db(
            index_code=index_code,
            index_name=index_name,
            content=request.analysis_report
        )

        if not success:
            raise HTTPException(
                status_code=500,
                detail="更新指数AI分析报告失败"
            )

        # 获取更新后的报告
        report_data = await index_service.get_index_report(index_code)

        if not report_data:
            raise HTTPException(
                status_code=500,
                detail="更新后无法获取报告数据"
            )

        logger.info(f"更新指数AI分析报告成功: {index_code}")

        return AIReportResponse(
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
            status_code=500,
            detail=f"更新指数AI分析报告失败: {str(e)}"
        )


@router.post("/industry/{industry_id}/generate")
async def generate_industry_report(
    industry_id: str,
    request: AIReportGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    生成行业分析报告（流式输出）

    Args:
        industry_id: 行业英文ID（如 'technology'）
        request: 生成请求参数
        db: 数据库会话

    Returns:
        流式生成响应
    """
    try:
        # 输入验证
        if not industry_id or not industry_id.strip():
            raise HTTPException(
                status_code=400,
                detail="行业ID不能为空"
            )

        industry_name = request.stock_name or industry_id

        logger.info(f"开始生成行业分析报告: {industry_name} ({industry_id})")

        # 创建行业分析服务实例
        service = IndustryAnalysisService(db)

        # 流式生成报告
        from fastapi.responses import StreamingResponse
        import json

        async def generate():
            accumulated_content = ""

            async for result in service.generate_industry_report(
                industry_id=industry_id,
                industry_name=industry_name,
                use_mcp_search=True,
                use_sequential_thinking=True
            ):
                # 将结果转换为 SSE 格式
                data = json.dumps(result, ensure_ascii=False)
                yield f"data: {data}\n\n"

                # 累积内容
                if result.get("type") == "content" and result.get("chunk"):
                    accumulated_content += result.get("chunk", "")

                # 生成完成后保存到数据库
                elif result.get("type") == "complete":
                    if accumulated_content:
                        save_result = service.save_report_to_database(
                            industry_id=industry_id,
                            industry_name=industry_name,
                            analysis_report=accumulated_content,
                            report_status='completed'
                        )
                        if not save_result.get("success"):
                            logger.error(f"保存报告失败: {save_result.get('error')}")

            # 发送结束信号
            end_data = json.dumps({"type": "end"}, ensure_ascii=False)
            yield f"data: {end_data}\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成行业分析报告失败: {industry_id}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"生成行业分析报告失败: {str(e)}"
        )

