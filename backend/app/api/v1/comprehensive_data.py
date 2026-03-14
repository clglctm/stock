"""
综合股票数据API
提供实时数据、历史数据和财务数据的综合查询
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional, Dict, Any
import time
from datetime import datetime, date

from app.schemas.stock import ApiResponse, MetaInfo
from app.core.deps import get_common_deps, CommonDeps, validate_stock_code_dependency
from app.core.exceptions import DataSourceError, create_http_exception
from app.utils.helpers import build_api_response
import logging
# 已清理注释：FastDataSourceManager 和 config_manager 引用已移除

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/{stock_code}/comprehensive", response_model=ApiResponse)
async def get_comprehensive_stock_data(
    stock_code: str = Depends(validate_stock_code_dependency),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取股票综合数据：实时数据、历史数据、财务数据"""
    start_time = time.time()
    
    try:
        # 初始化数据源管理器
        config = config_manager.get_data_sources_config()
        data_source_manager = FastDataSourceManager(config)
        
        # 注册数据源
        # from app.services.stock_data_sources.akshare_service import AkShareService
        # from app.services.stock_data_sources.alpha_vantage_service import AlphaVantageService
        
        if config.akshare.enabled:
            akshare_source = AkShareService(config.akshare)
            data_source_manager.register_source(akshare_source)
        
        if config.alpha_vantage.enabled:
            alpha_vantage_source = AlphaVantageService(config.alpha_vantage)
            data_source_manager.register_source(alpha_vantage_source)
        
        # 并发获取不同类型的数据
        import asyncio
        
        async def get_realtime_data():
            """获取实时数据"""
            try:
                return await data_source_manager.get_realtime_data(stock_code)
            except Exception as e:
                logger.warning(f"获取实时数据失败: {e}")
                return None
        
        async def get_historical_data():
            """获取历史数据（最近一年）"""
            try:
                end_date = date.today()
                start_date = date(end_date.year - 1, end_date.month, end_date.day)
                return await data_source_manager.get_historical_data(
                    stock_code, 
                    start_date.strftime('%Y-%m-%d'),
                    end_date.strftime('%Y-%m-%d')
                )
            except Exception as e:
                logger.warning(f"获取历史数据失败: {e}")
                return None
        
        async def get_financial_data():
            """获取财务数据"""
            try:
                return await data_source_manager.get_financial_data(stock_code)
            except Exception as e:
                logger.warning(f"获取财务数据失败: {e}")
                return None
        
        # 并发执行所有数据获取任务
        realtime_task = asyncio.create_task(get_realtime_data())
        historical_task = asyncio.create_task(get_historical_data())
        financial_task = asyncio.create_task(get_financial_data())
        
        # 等待所有任务完成
        realtime_data, historical_data, financial_data = await asyncio.gather(
            realtime_task, historical_task, financial_task, return_exceptions=True
        )
        
        # 处理异常结果
        if isinstance(realtime_data, Exception):
            realtime_data = None
        if isinstance(historical_data, Exception):
            historical_data = None
        if isinstance(financial_data, Exception):
            financial_data = None
        
        # 构建综合数据响应
        comprehensive_data = {
            "stock_code": stock_code,
            "data_sources": {
                "realtime": "infoway" if realtime_data else None,
                "historical": "joinquant" if historical_data else None,
                "financial": "gugu" if financial_data else None
            },
            "realtime_data": realtime_data,
            "historical_data": historical_data,
            "financial_data": financial_data,
            "summary": _build_data_summary(realtime_data, historical_data, financial_data)
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 缓存机制已移除
            data_source="comprehensive"
        )
        
        return build_api_response(
            data=comprehensive_data,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise create_http_exception(
            DataSourceError("comprehensive_data", str(e))
        )

def _build_data_summary(realtime_data: Optional[Dict], 
                       historical_data: Optional[Dict], 
                       financial_data: Optional[Dict]) -> Dict[str, Any]:
    """构建数据摘要"""
    summary = {
        "data_availability": {
            "realtime": realtime_data is not None,
            "historical": historical_data is not None,
            "financial": financial_data is not None
        },
        "extracted_fields": {}
    }
    
    # 提取实时数据字段
    if realtime_data:
        summary["extracted_fields"].update({
            "current_price": realtime_data.get("current_price"),
            "high_price": realtime_data.get("high"),
            "low_price": realtime_data.get("low"),
            "volume": realtime_data.get("volume"),
            "change_amount": realtime_data.get("change_amount"),
            "change_percent": realtime_data.get("change_percent")
        })
    
    # 提取历史数据字段
    if historical_data and historical_data.get("data"):
        historical_records = historical_data["data"]
        if historical_records:
            # 获取最新交易日数据
            latest_record = historical_records[0]
            summary["extracted_fields"].update({
                "close_price": latest_record.get("close_price"),
                "daily_high": latest_record.get("high_price"),
                "daily_low": latest_record.get("low_price"),
                "daily_volume": latest_record.get("volume")
            })
            
            # 计算历史最高价和最低价
            all_highs = [record.get("high_price") for record in historical_records if record.get("high_price")]
            all_lows = [record.get("low_price") for record in historical_records if record.get("low_price")]
            
            if all_highs:
                summary["extracted_fields"]["historical_high"] = max(all_highs)
            if all_lows:
                summary["extracted_fields"]["historical_low"] = min(all_lows)
    
    # 提取财务数据字段
    if financial_data:
        financial_indicators = financial_data.get("indicators", {})
        summary["extracted_fields"].update({
            "net_profit": financial_indicators.get("net_income"),
            "current_liabilities": financial_indicators.get("current_liabilities"),
            "short_term_debt": financial_indicators.get("short_term_debt"),
            "roe": financial_indicators.get("roe"),
            "roa": financial_indicators.get("roa"),
            "pe_ratio": financial_indicators.get("pe_ratio"),
            "pb_ratio": financial_indicators.get("pb_ratio")
        })
    
    return summary
