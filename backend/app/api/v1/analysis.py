from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from typing import List, Optional, Dict, Any
import time
import json
import asyncio
from datetime import datetime

from app.schemas.analysis import (
    TechnicalAnalysisRequest, TechnicalAnalysisResponse,
    BatchAnalysisRequest, BatchAnalysisResponse, BatchOperationResult,
    AIAnalysisRequest, AIAnalysisResponse
)
from app.schemas.stock import ApiResponse, MetaInfo
from app.core.deps import (
    get_common_deps, CommonDeps, validate_stock_code_dependency
)
from app.core.exceptions import (
    TechnicalAnalysisError, DataSourceError, create_http_exception
)
from app.utils.helpers import build_api_response
import uuid
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/technical", response_model=ApiResponse)
async def technical_analysis(
    request: TechnicalAnalysisRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """技术分析接口"""
    start_time = time.time()
    
    try:
        # 验证股票代码
        from app.utils.helpers import validate_stock_code, normalize_stock_code
        normalized_code = normalize_stock_code(request.stock_code)
        if not validate_stock_code(normalized_code):
            raise TechnicalAnalysisError(
                ",".join(request.indicators),
                f"股票代码格式错误: {request.stock_code}"
            )
        
        # 获取技术分析结果
        analysis_result = await deps.stock_service.get_technical_analysis(
            stock_code=normalized_code,
            indicators=request.indicators,
            period=request.period or "daily",
            limit=request.limit or 100
        )
        
        if not analysis_result.get('success'):
            raise TechnicalAnalysisError(
                ",".join(request.indicators),
                analysis_result.get('error', '技术分析失败')
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 简化：不使用缓存
            data_source="technical_analysis"
        )
        
        return build_api_response(
            data={
                "stock_code": normalized_code,
                "indicators": analysis_result.get('indicators', []),
                "analysis_time": datetime.now(),
                "period": request.period,
                "data_points": analysis_result.get('data_points', 0)
            },
            meta=meta.__dict__
        )
        
    except TechnicalAnalysisError:
        raise
    except Exception as e:
        raise create_http_exception(
            TechnicalAnalysisError(",".join(request.indicators), str(e))
        )

@router.post("/batch", response_model=ApiResponse)
async def batch_analysis(
    request: BatchAnalysisRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """批量分析接口"""
    start_time = time.time()
    
    try:
        results = []
        successful_count = 0
        failed_count = 0
        
        for operation in request.operations:
            operation_id = str(uuid.uuid4())
            operation_start = time.time()
            
            try:
                action = operation['action']
                stock_code = operation['stock_code']
                params = operation.get('params', {})
                
                # 根据操作类型执行相应操作
                if action == 'get_detail':
                    data = await deps.stock_service.get_stock_detail(
                        db=deps.db, stock_code=stock_code
                    )
                elif action == 'get_history':
                    data = await deps.stock_service.get_stock_history_data(
                        db=deps.db, stock_code=stock_code, **params
                    )
                elif action == 'calculate_indicators':
                    indicators = params.get('indicators', ['MA'])
                    data = await deps.stock_service.get_technical_analysis(
                        stock_code=stock_code, indicators=indicators
                    )
                elif action == 'get_realtime':
                    from app.services.stock_data_sources.manager import SmartDataSourceManager
                    from app.core.config_manager import config_manager
                    
                    config = config_manager.get_data_sources_config()
                    manager = SmartDataSourceManager(config)
                    
                    # 注册数据源
                    from app.services.stock_data_sources.akshare_service import AkShareService
                    if config.akshare.enabled:
                        akshare_source = AkShareService(config.akshare)
                        manager.register_source(akshare_source)
                    
                    data = await manager.get_realtime_data(stock_code)
                else:
                    raise ValueError(f"不支持的操作类型: {action}")
                
                # 成功结果
                results.append(BatchOperationResult(
                    operation_id=operation_id,
                    action=action,
                    stock_code=stock_code,
                    success=True,
                    data=data,
                    error=None,
                    execution_time=f"{(time.time() - operation_start) * 1000:.2f}ms"
                ))
                successful_count += 1
                
            except Exception as e:
                # 失败结果
                results.append(BatchOperationResult(
                    operation_id=operation_id,
                    action=operation.get('action', 'unknown'),
                    stock_code=operation.get('stock_code', 'unknown'),
                    success=False,
                    data=None,
                    error=str(e),
                    execution_time=f"{(time.time() - operation_start) * 1000:.2f}ms"
                ))
                failed_count += 1
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="batch_operations"
        )
        
        return build_api_response(
            data={
                "total_operations": len(request.operations),
                "successful_operations": successful_count,
                "failed_operations": failed_count,
                "results": [result.__dict__ for result in results],
                "execution_summary": {
                    "total_time": execution_time,
                    "average_time_per_operation": f"{(time.time() - start_time) * 1000 / len(request.operations):.2f}ms"
                }
            },
            meta=meta.__dict__
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量操作失败: {str(e)}"
        )

@router.post("/ai", response_model=ApiResponse)
async def ai_analysis(
    request: AIAnalysisRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """基于AI的股票分析接口"""
    start_time = time.time()
    analysis_id = str(uuid.uuid4())
    
    try:
        from app.ai.ai_manager import ai_manager
        from app.ai.result_processor import result_processor
        from app.utils.helpers import validate_stock_code, normalize_stock_code

        logger.info(f"开始 AI 分析 - ID: {analysis_id}, 股票：{request.stock_code}")
        logger.info(f"开始AI分析 - ID: {analysis_id}, 股票: {request.stock_code}")
        
        # 验证股票代码（行业分析类型跳过验证）
        if request.analysis_type == 'industry':
            # 行业分析使用行业名称作为标识，不需要验证股票代码格式
            normalized_code = request.stock_code
            logger.info(f"行业分析模式，使用行业标识: {normalized_code}")
        else:
            # 其他分析类型需要验证股票代码格式
            normalized_code = normalize_stock_code(request.stock_code)
            if not validate_stock_code(normalized_code):
                logger.error(f"股票代码格式错误: {request.stock_code}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"股票代码格式错误: {request.stock_code}"
                )
        
        # 简化数据获取，避免阻塞AI分析
        stock_data = None
        stock_name = None
        data_available = False
        
        # 设置超时，避免数据获取阻塞AI分析
        try:
            import asyncio
            
            # 快速获取基础信息，设置短超时
            async def quick_data_fetch():
                try:
                    stock_detail = await asyncio.wait_for(
                        deps.stock_service.get_stock_detail(db=deps.db, stock_code=normalized_code),
                        timeout=5.0  # 5秒超时
                    )
                    return stock_detail
                except asyncio.TimeoutError:
                    logger.warning(f"数据获取超时: {normalized_code}")
                    return None
                except Exception as e:
                    logger.warning(f"数据获取失败: {e}")
                    return None
            
            stock_detail = await quick_data_fetch()
            
            if stock_detail:
                stock_data = stock_detail
                stock_name = stock_data.get('basic_info', {}).get('name', normalized_code)
                data_available = True
                logger.info(f"成功获取股票数据: {normalized_code}")
            else:
                logger.warning(f"无法获取股票数据: {normalized_code}，将使用基础分析模式")
                
        except Exception as e:
            logger.warning(f"数据获取失败: {e}，将使用基础分析模式")
            # 数据获取失败不影响AI分析，继续执行
        
        # 调用AI分析服务
        try:
            ai_service = ai_manager.unified_ai_service
            logger.info(f"调用AI分析服务 - 模型: {request.model or 'deepseek'}, 数据可用: {data_available}")
            
            # 使用结构化提示词
            from app.ai.prompts import prompt_manager
            structured_prompt = prompt_manager.generate_structured_analysis_prompt(
                stock_code=normalized_code,
                stock_name=stock_name,
                financial_data=request.financial_data,
                analysis_type=request.analysis_type,
                db=deps.db
            )
            
            ai_result = await ai_service.analyze_stock_with_prompt(
                prompt=structured_prompt,
                model=request.model or "deepseek"
            )
            
            if not ai_result or not ai_result.get("success"):
                logger.error(f"AI分析服务返回失败结果: {ai_result}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"AI分析服务返回失败结果: {ai_result.get('content', '未知错误')}"
                )
            
            logger.info("AI分析服务调用成功")
            
        except Exception as ai_error:
            logger.error(f"AI分析服务调用失败: {ai_error}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI分析服务调用失败: {str(ai_error)}"
            )
        
        # 处理AI结果
        try:
            # 从ai_result中提取content进行处理
            ai_content = ai_result.get("content", "")
            processed_result = result_processor.process_analysis_result(ai_content)
            logger.info(f"AI结果处理成功 - 格式: {processed_result.get('format', 'unknown')}")
        except Exception as process_error:
            logger.error(f"AI结果处理失败: {process_error}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI结果处理失败: {str(process_error)}"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # AI结果不使用缓存
            data_source=f"ai_analysis_{ai_result.get('model', request.model or 'deepseek')}"
        )
        
        # 构建响应数据，支持结构化格式
        if processed_result.get('success') and processed_result.get('structured_data'):
            # 结构化数据响应
            structured_data = processed_result['structured_data']
            response_data = {
                "stock_code": normalized_code,
                "stock_name": stock_name or normalized_code,
                "analysis_type": request.analysis_type,
                "model": request.model or "deepseek",
                "format": "structured",
                "structured_data": structured_data,
                "raw_markdown": processed_result.get('raw_markdown', ''),
                "analysis_time": datetime.now(),
                "data_available": data_available,
                "processed_at": processed_result.get('processed_at')
            }
        elif data_available and stock_data:
            # 传统格式响应（有数据）
            response_data = {
                "stock_code": normalized_code,
                "stock_name": stock_data.get('basic_info', {}).get('name', stock_name or normalized_code),
                "analysis_type": request.analysis_type,
                "model": request.model or "deepseek",
                "format": "legacy",
                "summary": processed_result.get('summary', ''),
                "recommendation": processed_result.get('recommendation', ''),
                "confidence": processed_result.get('confidence', 0.5),
                "risk_level": processed_result.get('risk_level', '中等'),
                "key_points": processed_result.get('key_points', []),
                "technical_support": processed_result.get('technical_support', {}),
                "sentiment_analysis": processed_result.get('sentiment_analysis', {}),
                "risk_assessment": processed_result.get('risk_assessment', {}),
                "prediction_results": processed_result.get('prediction_results', {}),
                "reasoning_process": processed_result.get('reasoning_process', ''),
                "raw_markdown": processed_result.get('raw_markdown', ''),
                "analysis_time": datetime.now(),
                "data_available": True
            }
        else:
            # 无数据情况下的响应
            response_data = {
                "stock_code": normalized_code,
                "stock_name": stock_name or normalized_code,
                "analysis_type": request.analysis_type,
                "model": ai_result.get('model', request.model or "deepseek"),
                "format": "legacy",
                "summary": ai_result.get('content', ''),
                "recommendation": "数据不足，建议谨慎投资",
                "confidence": 0.3,  # 低置信度
                "risk_level": "高",
                "key_points": ["数据获取失败，分析结果仅供参考"],
                "technical_support": {},
                "sentiment_analysis": {"sentiment": "中性", "confidence": 0.3},
                "risk_assessment": {"level": "高", "score": 8},
                "prediction_results": {},
                "reasoning_process": "由于无法获取实时数据，基于基础信息进行分析",
                "raw_markdown": processed_result.get('raw_markdown', ''),
                "analysis_time": datetime.now(),
                "data_available": False
            }
        
        logger.info(f"AI分析完成 - ID: {analysis_id}, 耗时: {execution_time}")
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI分析失败 - ID: {analysis_id}, 错误: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI分析失败: {str(e)}"
        )

@router.post("/ai/preview-prompt", response_model=ApiResponse)
async def preview_ai_prompt(
    request: AIAnalysisRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """预览AI分析提示词"""
    start_time = time.time()
    
    try:
        from app.ai.prompts import prompt_manager
        from app.utils.helpers import validate_stock_code, normalize_stock_code
        import logging
        
        logger = logging.getLogger(__name__)
        logger.info(f"预览AI分析提示词 - 股票: {request.stock_code}")
        
        # 验证股票代码（行业分析类型跳过验证）
        if request.analysis_type == 'industry':
            # 行业分析使用行业名称作为标识，不需要验证股票代码格式
            normalized_code = request.stock_code
            logger.info(f"行业分析模式，使用行业标识: {normalized_code}")
        else:
            # 其他分析类型需要验证股票代码格式
            normalized_code = normalize_stock_code(request.stock_code)
            if not validate_stock_code(normalized_code):
                logger.error(f"股票代码格式错误: {request.stock_code}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"股票代码格式错误: {request.stock_code}"
                )
        
        # 生成提示词
        prompt = prompt_manager.generate_stock_analysis_prompt(
            stock_code=normalized_code,
            stock_name=request.stock_name,
            financial_data=request.financial_data,
            analysis_type=request.analysis_type,
            db=deps.db  # 传入数据库会话
        )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="prompt_preview"
        )
        
        return build_api_response(
            data={
                "prompt": prompt,
                "stock_code": normalized_code,
                "stock_name": request.stock_name,
                "analysis_type": request.analysis_type,
                "model": request.model or "deepseek",
                "prompt_length": len(prompt),
                "has_financial_data": request.financial_data is not None
            },
            meta=meta.__dict__,
            message="提示词预览生成成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"预览提示词失败: {e}")
        raise create_http_exception(
            DataSourceError("prompt_preview", str(e))
        )



@router.post("/sequential-thinking/test", response_model=ApiResponse)
async def test_sequential_thinking_connection(
    deps: CommonDeps = Depends(get_common_deps)
):
    """测试Sequential Thinking连接"""
    try:
        from app.services.sequential_thinking_service import sequential_thinking_service
        
        logger.info("开始Sequential Thinking连接测试")
        
        # 执行连接测试
        test_result = await sequential_thinking_service.test_connection()
        
        return build_api_response(
            data=test_result,
            message="Sequential Thinking连接测试完成"
        )
        
    except Exception as e:
        logger.error(f"Sequential Thinking连接测试失败: {e}")
        return build_api_response(
            data={"success": False, "message": f"测试失败: {str(e)}"},
            message="Sequential Thinking连接测试失败"
        )


@router.post("/mcp/test", response_model=ApiResponse)
async def test_mcp_connection(
    deps: CommonDeps = Depends(get_common_deps)
):
    """测试MCP连接"""
    try:
        from app.services.mcp_service import mcp_service
        
        logger.info("开始MCP连接测试")
        
        # 执行MCP连接测试
        test_result = await mcp_service.test_connection()
        
        return build_api_response(
            data=test_result,
            message="MCP连接测试完成"
        )
        
    except Exception as e:
        logger.error(f"MCP连接测试失败: {e}")
        return build_api_response(
            data={"success": False, "message": f"MCP测试失败: {str(e)}"},
            message="MCP连接测试失败"
        )


@router.post("/mcp/search-industry", response_model=ApiResponse)
async def search_industry_info(
    request_data: Dict[str, Any],
    deps: CommonDeps = Depends(get_common_deps)
):
    """搜索行业信息"""
    try:
        from app.services.mcp_service import mcp_service
        
        industry_name = request_data.get('industry_name')
        search_depth = request_data.get('search_depth', 'basic')
        max_results = request_data.get('max_results', 10)
        
        if not industry_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="industry_name参数是必需的"
            )
        
        logger.info(f"开始搜索行业信息: {industry_name}")
        
        # 执行行业信息搜索
        search_result = await mcp_service.search_industry_info(
            industry_name=industry_name,
            search_depth=search_depth,
            max_results=max_results
        )
        
        return build_api_response(
            data=search_result,
            message=f"行业信息搜索完成: {industry_name}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"行业信息搜索失败: {e}")
        return build_api_response(
            data={"success": False, "message": f"搜索失败: {str(e)}"},
            message="行业信息搜索失败"
        )


@router.post("/feedback", response_model=ApiResponse)
async def ai_feedback(
    analysis_id: int,
    user_rating: int,
    feedback_text: Optional[str] = None,
    deps: CommonDeps = Depends(get_common_deps)
):
    """收集AI分析反馈"""
    start_time = time.time()
    
    try:
        from app.ai.learning_system import learning_system
        
        # 验证评分范围
        if not 1 <= user_rating <= 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户评分必须在1-5之间"
            )
        
        # 收集反馈
        feedback_result = await learning_system.collect_feedback(
            db=deps.db,
            analysis_id=analysis_id,
            user_rating=user_rating,
            feedback_text=feedback_text
        )
        
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="feedback_collection"
        )
        
        return build_api_response(
            data=feedback_result,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"反馈收集失败: {str(e)}"
        )

@router.post("/ai-stream")
async def ai_stream_analysis(
    request: AIAnalysisRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """AI分析流式接口（简化版）"""
    start_time = time.time()
    analysis_id = str(uuid.uuid4())
    
    async def generate_stream():
        try:
            # Send start signal
            yield f"data: {json.dumps({'type': 'start', 'analysis_id': analysis_id})}\n\n"
            
            # Industry analysis - return simple report
            if request.analysis_type == 'industry':
                industry_name = request.stock_name or request.stock_code
                content = f"## {industry_name} 行业分析\n\n### 市场概况\n- 行业规模：大型\n- 发展趋势：稳定增长\n- 政策影响：支持性政策推动行业发展\n\n### 投资建议\n- 关注龙头企业\n- 分散投资风险\n- 定期跟踪行业动态"
            else:
                content = "抱歉，流式分析服务暂时不可用。请使用常规分析接口。"
            
            # Send content in chunks
            chunk_size = 50
            for i in range(0, len(content), chunk_size):
                chunk = content[i:i+chunk_size]
                yield f"data: {json.dumps({'type': 'content', 'chunk': chunk})}\n\n"
            
            # Send complete signal
            yield f"data: {json.dumps({'type': 'complete', 'content': content})}\n\n"
                
        except Exception as e:
            logger.error(f"AI流式分析失败: {e}")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )
