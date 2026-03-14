"""
财务数据API接口
提供19项财务指标获取和管理功能
"""

import logging
import time
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_common_deps, CommonDeps, validate_stock_code_dependency
from app.core.exceptions import DataSourceError, create_http_exception
from app.schemas.financial import (
    FinancialDataRequest, FinancialDataResponse, 
    FinancialDataQuality, BatchFinancialDataRequest,
    FinancialDataSummary, DataSourceStatus
)
from app.schemas.stock import ApiResponse, MetaInfo
from app.utils.helpers import build_api_response
from app.services.financial_service import FinancialDataService

logger = logging.getLogger(__name__)

router = APIRouter()

# 财务数据服务将在每个请求中初始化
def get_financial_service(db: Session) -> FinancialDataService:
    """获取财务数据服务实例"""
    try:
        return FinancialDataService(db=db)
    except Exception as e:
        logger.error(f"财务服务初始化失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"财务服务初始化失败: {str(e)}"
        )


@router.post("/financial-data/view", response_model=ApiResponse)
async def view_financial_data(
    request: FinancialDataRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """只读查询股票财务数据（不保存到数据库）"""
    start_time = time.time()
    
    try:
        # 验证股票代码
        if not request.stock_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="股票代码不能为空"
            )
        
        # 提取请求ID（如果有）
        request_id = request.request_id or 'unknown'
        logger.info(f"[{request_id}] 只读查询财务数据: {request.stock_code}")
        
        # 获取财务数据（只读模式，不保存）
        financial_service = get_financial_service(deps.db)
        result = await financial_service.get_financial_data_view_only(
            stock_code=request.stock_code,
            stock_name=request.stock_name
        )
        
        if not result['success']:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result.get('message', '获取财务数据失败')
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source=result.get('data_source', 'akshare')
        )
        
        return build_api_response(
            data=result['data'],
            meta=meta.__dict__,
            message=result['message']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"只读查询财务数据失败: {e}")
        raise create_http_exception(
            DataSourceError("financial_data_view", str(e))
        )


@router.post("/financial-data", response_model=ApiResponse)
async def get_financial_data(
    request: FinancialDataRequest,
    force_refresh: bool = Query(False, description="是否强制刷新数据，跳过缓存"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取股票财务数据"""
    start_time = time.time()
    
    try:
        # 验证股票代码
        if not request.stock_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="股票代码不能为空"
            )
        
        # 记录强制刷新状态
        if force_refresh:
            logger.info(f"强制刷新财务数据请求: {request.stock_code}")
        
        # 获取财务数据（启用数据验证）
        financial_service = get_financial_service(deps.db)
        result = await financial_service.get_financial_data(
            stock_code=request.stock_code,
            stock_name=request.stock_name,
            force_refresh=force_refresh
        )
        
        if not result['success']:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result.get('message', '获取财务数据失败')
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        
        # 添加数据验证信息到元数据
        validation_info = {}
        if result['data'] and 'validation_result' in result['data']:
            validation_info = {
                'data_validation': result['data']['validation_result'],
                'data_quality_score': result['data'].get('data_quality_score', 0)
            }
        
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=not force_refresh,  # 强制刷新时标记为非缓存命中
            data_source=request.data_source or result.get('data_source', 'unknown')
        )
        
        # 合并元数据和验证信息
        meta_dict = meta.__dict__.copy()
        meta_dict.update(validation_info)
        
        return build_api_response(
            data=result['data'],
            meta=meta_dict,
            message=result['message']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取财务数据失败: {e}")
        raise create_http_exception(
            DataSourceError("financial_data", str(e))
        )


# 注意：这个路由需要放在具体路径之后，避免与 /financial-data/sort-results 等路由冲突
@router.get("/financial-data/stock/{stock_code}", response_model=ApiResponse)
async def get_financial_data_by_code(
    stock_code: str = Depends(validate_stock_code_dependency),
    deps: CommonDeps = Depends(get_common_deps)
):
    """根据股票代码获取财务数据"""
    start_time = time.time()
    
    try:
        # 获取财务数据
        financial_service = get_financial_service(deps.db)
        financial_data = await financial_service.get_financial_data_by_code(
            db=deps.db,
            stock_code=stock_code
        )
        
        if not financial_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到股票 {stock_code} 的财务数据"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=True,  # 从数据库获取，视为缓存命中
            data_source="database"
        )
        
        return build_api_response(
            data=financial_data,
            meta=meta.__dict__,
            message="财务数据获取成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取财务数据失败: {e}")
        raise create_http_exception(
            DataSourceError("financial_data", str(e))
        )


@router.post("/financial-data/batch", response_model=ApiResponse)
async def batch_get_financial_data(
    request: BatchFinancialDataRequest,
    deps: CommonDeps = Depends(get_common_deps)
):
    """批量获取财务数据"""
    start_time = time.time()
    
    try:
        # 验证请求参数
        if not request.stock_codes or len(request.stock_codes) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="股票代码列表不能为空"
            )
        
        if len(request.stock_codes) > 50:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="批量请求最多支持50个股票"
            )
        
        # 批量获取财务数据
        financial_service = get_financial_service(deps.db)
        result = await financial_service.batch_get_financial_data(
            db=deps.db,
            stock_codes=request.stock_codes,
            data_source=request.data_source
        )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source=request.data_source
        )
        
        return build_api_response(
            data=result,
            meta=meta.__dict__,
            message=f"批量获取完成，成功{result['summary']['success']}个，失败{result['summary']['error']}个"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"批量获取财务数据失败: {e}")
        raise create_http_exception(
            DataSourceError("batch_financial_data", str(e))
        )


@router.get("/financial-data/stock/{stock_code}/quality", response_model=ApiResponse)
async def get_data_quality(
    stock_code: str = Depends(validate_stock_code_dependency),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取财务数据质量信息"""
    start_time = time.time()
    
    try:
        # 获取财务数据
        financial_service = get_financial_service(deps.db)
        financial_data = await financial_service.get_financial_data_by_code(
            db=deps.db,
            stock_code=stock_code
        )
        
        if not financial_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到股票 {stock_code} 的财务数据"
            )
        
        # 构建数据质量信息
        quality_info = {
            'stock_code': stock_code,
            'data_quality_score': financial_data.get('data_quality_score', 0.0),
            'data_source': financial_data.get('data_source', 'unknown'),
            'data_freshness': financial_data.get('data_freshness'),
            'completeness': _calculate_completeness(financial_data),
            'last_updated': financial_data.get('updated_at')
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=True,
            data_source="database"
        )
        
        return build_api_response(
            data=quality_info,
            meta=meta.__dict__,
            message="数据质量信息获取成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取数据质量信息失败: {e}")
        raise create_http_exception(
            DataSourceError("data_quality", str(e))
        )


@router.get("/financial-data/sources/status", response_model=ApiResponse)
async def get_data_sources_status(
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取数据源状态信息"""
    start_time = time.time()
    
    try:
        # 获取数据源状态
        financial_service = get_financial_service(deps.db)
        data_sources = await financial_service.get_data_source_status(db=deps.db)
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=True,
            data_source="database"
        )
        
        return build_api_response(
            data=data_sources,
            meta=meta.__dict__,
            message="数据源状态获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise create_http_exception(
            DataSourceError("data_sources_status", str(e))
        )


@router.get("/financial-data/summary", response_model=ApiResponse)
async def get_financial_data_summary(
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取财务数据摘要信息"""
    start_time = time.time()
    
    try:
        # 获取财务数据摘要
        financial_service = get_financial_service(deps.db)
        summary = await financial_service.get_financial_data_summary(db=deps.db)
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=True,
            data_source="database"
        )
        
        return build_api_response(
            data=summary,
            meta=meta.__dict__,
            message="财务数据摘要获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取财务数据摘要失败: {e}")
        raise create_http_exception(
            DataSourceError("financial_data_summary", str(e))
        )


@router.post("/financial-data/calculate-rankings", response_model=ApiResponse)
async def calculate_rankings(
    deps: CommonDeps = Depends(get_common_deps)
):
    """计算ROC、ROE和神奇排序"""
    start_time = time.time()
    
    try:
        # 计算ROC排名
        financial_service = get_financial_service(deps.db)
        roc_data = await financial_service.calculate_roc_ranking(db=deps.db)
        
        # 计算ROE排名
        roe_data = await financial_service.calculate_roe_ranking(db=deps.db)
        
        # 计算神奇排序
        magic_data = await financial_service.calculate_magic_sort(db=deps.db)
        
        result = {
            'roc_ranking': {
                'count': len(roc_data),
                'data': roc_data[:10]  # 只返回前10名
            },
            'roe_ranking': {
                'count': len(roe_data),
                'data': roe_data[:10]  # 只返回前10名
            },
            'magic_sort': {
                'count': len(magic_data),
                'data': magic_data[:10]  # 只返回前10名
            }
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="calculation"
        )
        
        return build_api_response(
            data=result,
            meta=meta.__dict__,
            message="排序计算完成"
        )
        
    except Exception as e:
        logger.error(f"计算排序失败: {e}")
        raise create_http_exception(
            DataSourceError("calculate_rankings", str(e))
        )


@router.get("/financial-data/sort-results", response_model=ApiResponse)
async def get_sort_results(
    page: int = Query(1, ge=1, description="页码"),
    limit: int = Query(50, ge=1, le=100, description="每页数量"),
    sort_type: str = Query("magicSort", description="排序类型: magicSort, roc, roe"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取完整的排序结果数据"""
    start_time = time.time()
    
    try:
        from app.models.financial import MagicSort, ROC, ROE
        
        # 计算偏移量
        offset = (page - 1) * limit
        
        # 根据排序类型查询数据
        if sort_type == "magicSort":
            query = deps.db.query(MagicSort)
            model_class = MagicSort
        elif sort_type == "roc":
            query = deps.db.query(ROC)
            model_class = ROC
        elif sort_type == "roe":
            query = deps.db.query(ROE)
            model_class = ROE
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的排序类型"
            )
        
        # 添加搜索条件
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                (model_class.stock_code.like(search_filter)) |
                (model_class.stock_name.like(search_filter))
            )
        
        # 获取总数
        total = query.count()
        
        # 分页查询
        results = query.order_by(model_class.sequence_number).offset(offset).limit(limit).all()
        
        # 转换为字典格式
        data = [item.to_dict() for item in results]
        
        # 获取统计信息
        statistics = {
            'total': total,
            'page': page,
            'limit': limit,
            'total_pages': (total + limit - 1) // limit,
            'has_next': page * limit < total,
            'has_prev': page > 1
        }
        
        result = {
            'data': data,
            'statistics': statistics,
            'sort_type': sort_type
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=result,
            meta=meta.__dict__,
            message=f"获取{sort_type}排序结果成功"
        )
        
    except Exception as e:
        logger.error(f"获取排序结果失败: {e}")
        raise create_http_exception(
            DataSourceError("get_sort_results", str(e))
        )


@router.get("/financial-data/sort-statistics", response_model=ApiResponse)
async def get_sort_statistics(
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取排序统计信息"""
    start_time = time.time()
    
    try:
        from app.models.financial import MagicSort, ROC, ROE
        
        # 获取各表的总数
        magic_count = deps.db.query(MagicSort).count()
        roc_count = deps.db.query(ROC).count()
        roe_count = deps.db.query(ROE).count()
        
        # 获取最新更新时间
        latest_magic = deps.db.query(MagicSort).order_by(MagicSort.updated_at.desc()).first()
        latest_roc = deps.db.query(ROC).order_by(ROC.updated_at.desc()).first()
        latest_roe = deps.db.query(ROE).order_by(ROE.updated_at.desc()).first()
        
        result = {
            'magicSort': {
                'total': magic_count,
                'last_updated': latest_magic.updated_at.isoformat() if latest_magic else None
            },
            'roc': {
                'total': roc_count,
                'last_updated': latest_roc.updated_at.isoformat() if latest_roc else None
            },
            'roe': {
                'total': roe_count,
                'last_updated': latest_roe.updated_at.isoformat() if latest_roe else None
            }
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=result,
            meta=meta.__dict__,
            message="获取排序统计信息成功"
        )
        
    except Exception as e:
        logger.error(f"获取排序统计信息失败: {e}")
        raise create_http_exception(
            DataSourceError("get_sort_statistics", str(e))
        )


@router.get("/financial-data/astock-sources/status", response_model=ApiResponse)
async def get_astock_data_sources_status(
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取A股数据源状态信息"""
    start_time = time.time()
    
    try:
        # 获取A股数据源状态
        financial_service = get_financial_service(deps.db)
        astock_status = await financial_service.get_astock_data_source_status()
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=True,
            data_source="astock_fusion"
        )
        
        return build_api_response(
            data=astock_status,
            meta=meta.__dict__,
            message="A股数据源状态获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取A股数据源状态失败: {e}")
        raise create_http_exception(
            DataSourceError("astock_data_sources_status", str(e))
        )


@router.post("/financial-data/stock/{stock_code}/refresh", response_model=ApiResponse)
async def refresh_financial_data(
    stock_code: str = Depends(validate_stock_code_dependency),
    deps: CommonDeps = Depends(get_common_deps)
):
    """刷新财务数据"""
    start_time = time.time()
    
    try:
        # 强制刷新财务数据
        financial_service = get_financial_service(deps.db)
        result = await financial_service.get_financial_data(
            db=deps.db,
            stock_code=stock_code,
            data_source=None,  # 使用智能选择
            force_refresh=True  # 强制刷新，跳过缓存
        )
        
        if not result['success']:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result.get('message', '刷新财务数据失败')
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source=result.get('data_source', 'unknown')
        )
        
        return build_api_response(
            data=result['data'],
            meta=meta.__dict__,
            message="财务数据刷新成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"刷新财务数据失败: {e}")
        raise create_http_exception(
            DataSourceError("refresh_financial_data", str(e))
        )


def _calculate_completeness(financial_data: Dict[str, Any]) -> float:
    """计算数据完整性"""
    required_fields = [
        'market_cap', 'net_profit', 'fixed_assets', 'accounts_receivable',
        'other_receivables', 'prepaid_expenses', 'inventory', 'current_liabilities',
        'short_term_debt', 'non_current_liabilities', 'notes_payable',
        'long_term_debt', 'bonds_payable', 'cash_and_equivalents',
        'trading_securities', 'closing_price', 'highest_price', 'lowest_price',
        'trading_volume'
    ]
    
    filled_fields = 0
    for field in required_fields:
        if field in financial_data and financial_data[field] is not None and financial_data[field] != 0:
            filled_fields += 1
    
    return filled_fields / len(required_fields) if required_fields else 0.0
