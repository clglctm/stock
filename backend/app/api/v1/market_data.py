"""
指数数据API接口
提供指数数据更新和查询功能
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Dict, Any, List
import logging
from datetime import datetime

from app.services.market_data_service import MarketDataService, MARKET_INDICES
from app.schemas.stock import ApiResponse, MetaInfo
from app.schemas.market_data import (
    MarketDataQueryRequest, MarketIndicatorRequest, MarketAnalysisRequest,
    MarketDataResponse, MarketIndicatorResponse, MarketAnalysisResponse
)
from app.utils.helpers import build_api_response

logger = logging.getLogger(__name__)

router = APIRouter()

# 初始化服务实例
# market_data_service = MarketDataService()  # 注释掉全局实例

@router.post("/update", response_model=ApiResponse)
async def update_market_data(
    start_date: str = Query(..., description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(..., description="结束日期 YYYY-MM-DD")
):
    """
    更新指数数据
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        ApiResponse: 更新结果
    """
    try:
        logger.info(f"收到指数数据更新请求: {start_date} 至 {end_date}")
        
        # 每次请求都创建新的服务实例，确保使用最新代码
        market_data_service = MarketDataService()
        
        # 调用服务更新数据
        result = await market_data_service.update_market_data(start_date, end_date)
        
        # 构建响应
        meta = MetaInfo(
            execution_time="0ms",
            cache_hit=False,
            data_source="baostock_index"
        )
        
        return build_api_response(
            data=result,
            meta=meta.__dict__
        )
        
    except Exception as e:
        logger.error(f"指数数据更新API失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"指数数据更新失败: {str(e)}"
        )

@router.get("/summary", response_model=ApiResponse)
async def get_market_data_summary():
    """
    获取指数数据摘要
    
    Returns:
        ApiResponse: 数据摘要
    """
    try:
        logger.info("获取指数数据摘要")
        
        # 获取数据摘要
        summary = await market_data_service.get_market_data_summary()
        
        # 构建响应
        meta = MetaInfo(
            execution_time="0ms",
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=summary,
            meta=meta.__dict__
        )
        
    except Exception as e:
        logger.error(f"获取指数数据摘要失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据摘要失败: {str(e)}"
        )

@router.get("/indices")
async def get_available_indices():
    """
    获取可用的指数列表
    
    Returns:
        Dict: 指数列表
    """
    try:
        from app.services.market_data_service import MARKET_INDICES
        
        indices = []
        for key, value in MARKET_INDICES.items():
            indices.append({
                'id': key,
                'code': value['code'],
                'name': value['name']
            })
        
        return {
            'indices': indices,
            'message': '获取指数列表成功'
        }
        
    except Exception as e:
        logger.error(f"获取指数列表失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取指数列表失败: {str(e)}"
        )

@router.get("/query", response_model=ApiResponse)
async def query_market_data(
    index_type: str = Query(..., description="指数类型: shanghai, shenzhen, csi300, gem"),
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
    limit: int = Query(1000, ge=1, le=10000, description="数据条数限制")
):
    """
    查询指数数据
    
    Args:
        index_type: 指数类型
        start_date: 开始日期
        end_date: 结束日期
        limit: 数据条数限制
        
    Returns:
        ApiResponse: 指数数据
    """
    try:
        logger.info(f"查询指数数据: {index_type}, 开始: {start_date}, 结束: {end_date}")
        
        # 验证指数类型
        if index_type not in MARKET_INDICES:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的指数类型: {index_type}"
            )
        
        index_info = MARKET_INDICES[index_type]
        
        # 获取指数数据
        market_data = await market_data_service.get_market_data_by_index(
            index_code=index_info['code'],
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        
        if not market_data:
            raise HTTPException(
                status_code=404,
                detail=f"未找到指数 {index_info['name']} 的数据"
            )
        
        # 构建响应数据
        response_data = {
            'index_info': {
                'id': index_type,
                'code': index_info['code'],
                'name': index_info['name']
            },
            'market_data': market_data,
            'total_records': len(market_data)
        }
        
        meta = MetaInfo(
            execution_time="0ms",
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询指数数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"查询指数数据失败: {str(e)}"
        )

@router.get("/indicators", response_model=ApiResponse)
async def get_market_indicators(
    index_type: str = Query(..., description="指数类型: shanghai, shenzhen, csi300, gem"),
    indicators: str = Query("MACD,RSI,KDJ,BOLL,MA", description="技术指标列表，逗号分隔"),
    limit: int = Query(1000, ge=1, le=10000, description="数据条数限制")
):
    """
    获取指数技术指标
    
    Args:
        index_type: 指数类型
        indicators: 技术指标列表
        limit: 数据条数限制
        
    Returns:
        ApiResponse: 技术指标数据
    """
    try:
        logger.info(f"获取指数技术指标: {index_type}, 指标: {indicators}")
        
        # 验证指数类型
        if index_type not in MARKET_INDICES:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的指数类型: {index_type}"
            )
        
        index_info = MARKET_INDICES[index_type]
        
        # 解析指标列表
        indicator_list = [ind.strip().upper() for ind in indicators.split(',')]
        
        # 获取市场数据
        market_data = await market_data_service.get_market_data_by_index(
            index_code=index_info['code'],
            limit=limit
        )
        
        if not market_data:
            raise HTTPException(
                status_code=404,
                detail=f"未找到指数 {index_info['name']} 的数据"
            )
        
        # 计算技术指标
        indicator_data = market_data_service.calculate_market_indicators(market_data, indicator_list)
        
        # 构建响应数据
        response_data = {
            'index_info': {
                'id': index_type,
                'code': index_info['code'],
                'name': index_info['name']
            },
            'indicators': indicator_data
        }
        
        meta = MetaInfo(
            execution_time="0ms",
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取指数技术指标失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取指数技术指标失败: {str(e)}"
        )

@router.get("/analysis/{index_type}", response_model=ApiResponse)
async def get_market_analysis(
    index_type: str,
    indicators: str = Query("MACD,RSI,KDJ,BOLL,MA", description="技术指标列表，逗号分隔"),
    limit: int = Query(1000, ge=1, le=10000, description="数据条数限制")
):
    """
    获取指数完整分析数据
    
    Args:
        index_type: 指数类型
        indicators: 技术指标列表
        limit: 数据条数限制
        
    Returns:
        ApiResponse: 完整分析数据
    """
    try:
        logger.info(f"获取指数完整分析: {index_type}, 指标: {indicators}")
        
        # 验证指数类型
        if index_type not in MARKET_INDICES:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的指数类型: {index_type}"
            )
        
        index_info = MARKET_INDICES[index_type]
        
        # 解析指标列表
        indicator_list = [ind.strip().upper() for ind in indicators.split(',')]
        
        # 获取完整分析数据
        analysis_data = await market_data_service.get_market_data_with_indicators(
            index_code=index_info['code'],
            indicators=indicator_list,
            limit=limit
        )
        
        if not analysis_data:
            raise HTTPException(
                status_code=404,
                detail=f"未找到指数 {index_info['name']} 的分析数据"
            )
        
        meta = MetaInfo(
            execution_time="0ms",
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=analysis_data,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取指数完整分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取指数完整分析失败: {str(e)}"
        )
