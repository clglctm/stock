"""
股票数据API路由 - 股票数据获取和管理核心接口
==============================================

核心功能：
1. 提供股票搜索和查询接口
2. 支持历史数据和实时数据获取
3. 提供股票详情和基础信息查询
4. 支持多种数据源的数据获取
5. 提供API健康检查和状态监控

技术特性：
- RESTful API设计：符合REST规范的接口设计
- 数据验证：严格的输入参数验证和类型检查
- 错误处理：统一的错误处理和异常管理
- 响应标准化：标准化的API响应格式
- 性能优化：支持分页和限制查询结果

支持的接口：
- 股票搜索：支持关键词搜索股票
- 历史数据：获取股票历史价格数据
- 实时数据：获取股票实时价格信息
- 股票详情：获取股票详细信息
- 健康检查：API服务状态检查

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
最后更新: 2025-01-14
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional
import time
from datetime import datetime

from app.schemas.stock import (
    StockSearchRequest, StockSearchResponse, StockDetailResponse,
    HistoryDataRequest, HistoryDataResponse, RealtimeDataResponse,
    ApiResponse, MetaInfo, PaginationInfo
)
from app.core.deps import (
    get_common_deps, CommonDeps, validate_stock_code_dependency
)
from app.core.exceptions import (
    StockCodeValidationError, DataSourceError, create_http_exception
)
from app.utils.helpers import build_api_response

router = APIRouter()

@router.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "message": "股票分析API运行正常"}

@router.get("/search", response_model=ApiResponse)
async def search_stocks(
    q: str = Query(..., min_length=1, max_length=50, description="搜索关键词"),
    limit: Optional[int] = Query(10, ge=1, le=50, description="返回结果数量限制"),
    data_source: Optional[str] = Query("alpha_vantage", description="数据源选择: alpha_vantage, akshare"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """股票搜索"""
    start_time = time.time()
    
    try:
        # 验证数据源参数
        valid_sources = ["alpha_vantage", "akshare"]
        if data_source not in valid_sources:
            raise HTTPException(
                status_code=400, 
                detail=f"无效的数据源: {data_source}。支持的数据源: {', '.join(valid_sources)}"
            )
        
        # 构建搜索请求
        search_request = StockSearchRequest(
            query=q,
            limit=limit
        )
        
        # 执行搜索
        search_result = await deps.stock_service.search_stocks(
            db=deps.db,
            query=search_request.query,
            limit=search_request.limit or 10,
            data_source=data_source
        )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 简化：不使用缓存
            data_source=data_source
        )
        
        return build_api_response(
            data=search_result,
            meta=meta.__dict__
        )
        
    except Exception as e:
        raise create_http_exception(
            DataSourceError("search", str(e))
        )

@router.get("/{stock_code}", response_model=ApiResponse)
async def get_stock_detail(
    stock_code: str = Depends(validate_stock_code_dependency),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取股票详细信息"""
    start_time = time.time()
    
    try:
        # 获取股票详情
        stock_detail = await deps.stock_service.get_stock_detail(
            db=deps.db,
            stock_code=stock_code
        )
        
        if not stock_detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"股票 {stock_code} 不存在"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 简化：不使用缓存
            data_source="akshare+database"
        )
        
        return build_api_response(
            data=stock_detail,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise create_http_exception(
            DataSourceError("stock_detail", str(e))
        )

@router.get("/{stock_code}/history", response_model=ApiResponse)
async def get_stock_history(
    stock_code: str = Depends(validate_stock_code_dependency),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    period: Optional[str] = Query("daily", description="数据周期"),
    limit: Optional[int] = Query(100, ge=1, le=1000, description="数据条数限制"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取股票历史数据"""
    start_time = time.time()
    
    try:
        # 获取历史数据
        history_data = await deps.stock_service.get_stock_history_data(
            db=deps.db,
            stock_code=stock_code,
            start_date=start_date,
            end_date=end_date,
            limit=limit or 100
        )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 简化：不使用缓存
            data_source="akshare"
        )
        
        return build_api_response(
            data=history_data,
            meta=meta.__dict__
        )
        
    except Exception as e:
        raise create_http_exception(
            DataSourceError("history_data", str(e))
        )

@router.get("/{stock_code}/realtime", response_model=ApiResponse)
async def get_stock_realtime(
    stock_code: str = Depends(validate_stock_code_dependency),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取股票实时行情"""
    start_time = time.time()
    
    try:
        # 获取实时数据
        # from app.services.stock_data_sources.manager import SmartDataSourceManager
        from app.core.config_manager import config_manager
        
        config = config_manager.get_data_sources_config()
        manager = SmartDataSourceManager(config)
        
        # 注册数据源
        # from app.services.stock_data_sources.akshare_service import AkShareService
        if config.akshare.enabled:
            akshare_source = AkShareService(config.akshare)
            manager.register_source(akshare_source)
        
        realtime_data = await manager.get_realtime_data(stock_code)
        
        if not realtime_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"无法获取股票 {stock_code} 的实时数据"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="akshare_realtime"
        )
        
        return build_api_response(
            data={
                "stock_code": stock_code,
                "realtime_data": realtime_data,
                "update_time": datetime.now()
            },
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise create_http_exception(
            DataSourceError("realtime_data", str(e))
        )