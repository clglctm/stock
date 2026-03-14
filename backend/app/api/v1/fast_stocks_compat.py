"""
fast_stocks API 兼容层
=====================

将 fast_stocks API 请求转发到 unified_stock_api，保持向后兼容。

目的：
1. 允许前端逐步迁移到 unified_stock_api
2. 保持现有前端代码正常工作
3. 为后续删除 fast_stocks 做准备

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from fastapi.responses import StreamingResponse
import json

from app.core.deps import get_common_deps, CommonDeps
from app.core.exceptions import create_http_exception, DataSourceError
from app.utils.helpers import build_api_response
from app.schemas.stock import MetaInfo

# 导入 unified_stock_api 的路由处理函数
from app.api.v1 import unified_stock_api

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/fast-stocks", tags=["高效股票数据（兼容层）"])


@router.get("/health")
async def health_check():
    """健康检查 - 兼容层"""
    return {"status": "healthy", "message": "高效股票数据API兼容层运行正常"}


@router.get("/realtime/{symbol}")
async def get_realtime_data_compat(
    symbol: str,
    source: str = Query("akshare", description="数据源: alpha_vantage, akshare"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """
    获取实时股票数据 - 兼容层
    转发到 unified_stock_api: /stocks/{stock_code}/realtime
    """
    try:
        # 转发到 unified_stock_api
        return await unified_stock_api.get_realtime_data(
            stock_code=symbol,
            source=source,
            deps=deps
        )
    except Exception as e:
        logger.error(f"兼容层转发实时数据失败 {symbol}: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks_compat", str(e))
        )


@router.get("/historical/{symbol}")
async def get_historical_data_compat(
    symbol: str,
    start_date: str = Query(..., description="开始日期 (YYYY-MM-DD)"),
    end_date: str = Query(..., description="结束日期 (YYYY-MM-DD)"),
    source: str = Query("akshare", description="数据源: alpha_vantage, akshare"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """
    获取历史股票数据 - 兼容层
    转发到 unified_stock_api: /stocks/{stock_code}/historical
    """
    try:
        # 转发到 unified_stock_api
        return await unified_stock_api.get_historical_data(
            stock_code=symbol,
            start_date=start_date,
            end_date=end_date,
            source=source,
            deps=deps
        )
    except Exception as e:
        logger.error(f"兼容层转发历史数据失败 {symbol}: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks_compat", str(e))
        )


@router.get("/search")
async def search_stocks_compat(
    q: str = Query(..., min_length=1, max_length=50, description="搜索关键词"),
    limit: int = Query(10, ge=1, le=50, description="返回结果数量限制"),
    source: str = Query("akshare", description="数据源: alpha_vantage, akshare"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """
    搜索股票 - 兼容层
    转发到 unified_stock_api: /stocks/search
    """
    try:
        # 转发到 unified_stock_api
        return await unified_stock_api.search_stocks(
            q=q,
            limit=limit,
            data_source=source,
            deps=deps
        )
    except Exception as e:
        logger.error(f"兼容层转发搜索请求失败: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks_compat", str(e))
        )


@router.post("/batch")
async def batch_get_data_compat(
    symbols: List[str],
    data_type: str = Query("realtime", description="数据类型: realtime, historical"),
    source: str = Query("akshare", description="数据源: alpha_vantage, akshare"),
    start_date: Optional[str] = Query(None, description="开始日期 (历史数据需要)"),
    end_date: Optional[str] = Query(None, description="结束日期 (历史数据需要)"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """
    批量获取股票数据 - 兼容层
    转发到 unified_stock_api: /stocks/batch
    """
    try:
        # 转发到 unified_stock_api
        # 注意：unified_stock_api 的 batch 端点使用不同的参数格式
        # 这里需要适配参数格式
        if data_type == "realtime":
            # 对于实时数据，直接调用 unified_stock_api 的 batch 端点
            return await unified_stock_api.batch_get_stocks(
                symbols=symbols,
                source=source,
                deps=deps
            )
        else:
            # 历史数据需要逐个调用
            results = {}
            errors = []
            for symbol in symbols:
                try:
                    data = await unified_stock_api.get_historical_data(
                        stock_code=symbol,
                        start_date=start_date or "",
                        end_date=end_date or "",
                        source=source,
                        deps=deps
                    )
                    if data and data.get('success'):
                        results[symbol] = data.get('data')
                    else:
                        errors.append({
                            "symbol": symbol,
                            "error": "获取历史数据失败"
                        })
                except Exception as e:
                    errors.append({
                        "symbol": symbol,
                        "error": str(e)
                    })
            
            return build_api_response(
                data={
                    "results": results,
                    "errors": errors
                },
                meta=MetaInfo(
                    total=len(symbols),
                    success_count=len(results),
                    error_count=len(errors)
                ).__dict__
            )
    except Exception as e:
        logger.error(f"兼容层转发批量请求失败: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks_compat", str(e))
        )


@router.get("/cache-status")
async def get_cache_status_compat():
    """获取缓存状态 - 兼容层（已简化）"""
    try:
        # 缓存机制已移除，返回空状态
        return {
            "success": True,
            "message": "缓存状态获取成功",
            "data": {
                "cache_stats": None,
                "error_stats": {},
                "timestamp": None
            }
        }
    except Exception as e:
        logger.error(f"获取缓存状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取缓存状态失败: {str(e)}"
        )


@router.get("/sources/status")
async def get_sources_status_compat():
    """获取数据源状态 - 兼容层"""
    try:
        from app.api.v1.fast_stocks import get_fast_manager
        manager = await get_fast_manager()
        sources = manager.get_available_sources()
        
        status = {}
        for source in sources:
            status[source] = manager.get_source_status(source)
        
        return {
            "success": True,
            "data": status
        }
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源状态失败: {str(e)}"
        )


@router.get("/sources/available")
async def get_available_sources_compat():
    """获取可用数据源 - 兼容层"""
    try:
        from app.api.v1.fast_stocks import get_fast_manager
        manager = await get_fast_manager()
        sources = manager.get_available_sources()
        
        return {
            "success": True,
            "data": sources
        }
    except Exception as e:
        logger.error(f"获取可用数据源失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取可用数据源失败: {str(e)}"
        )


@router.get("/stream/{symbol}")
async def stream_data_compat(
    symbol: str,
    source: str = Query("akshare", description="数据源: alpha_vantage, akshare"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """
    流式数据推送 - 兼容层
    注意：unified_stock_api 暂不支持流式数据，这里返回单次数据
    """
    try:
        # 获取实时数据
        data = await unified_stock_api.get_realtime_data(
            stock_code=symbol,
            source=source,
            deps=deps
        )
        
        # 转换为流式响应格式
        async def generate():
            yield f"data: {json.dumps(data.dict() if hasattr(data, 'dict') else data)}\n\n"
        
        return StreamingResponse(generate(), media_type="text/event-stream")
    except Exception as e:
        logger.error(f"兼容层流式数据失败 {symbol}: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks_compat", str(e))
        )


@router.post("/cache/clear")
async def clear_cache_compat():
    """清除缓存 - 兼容层（已简化）"""
    try:
        # 缓存机制已移除，返回成功
        return {
            "success": True,
            "message": "缓存清除成功（缓存机制已移除）"
        }
    except Exception as e:
        logger.error(f"清除缓存失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"清除缓存失败: {str(e)}"
        )


@router.get("/connection-stats")
async def get_connection_stats_compat():
    """获取连接统计 - 兼容层"""
    try:
        # 返回简化的连接统计
        return {
            "success": True,
            "data": {
                "active_connections": 0,
                "total_requests": 0,
                "timestamp": None
            }
        }
    except Exception as e:
        logger.error(f"获取连接统计失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取连接统计失败: {str(e)}"
        )
