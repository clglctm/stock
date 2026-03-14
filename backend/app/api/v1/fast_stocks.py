"""
高效股票数据API
专注于快速数据获取，移除智能选择逻辑
支持批量请求、缓存状态查询和流式数据推送
"""

import logging
import time
import asyncio
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
import json

from app.core.deps import get_common_deps, CommonDeps
from app.core.connection_manager import connection_manager
from app.core.exceptions import create_http_exception, DataSourceError
from app.utils.helpers import build_api_response
from app.schemas.stock import MetaInfo

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/fast-stocks", tags=["高效股票数据"])

# 注意：此文件已被 fast_stocks_compat.py 兼容层替代
# 保留此文件是为了兼容性，但路由已在 api.py 中注释
# 已清理未使用的导入：BackgroundTasks, StockSearchRequest, config_manager

class SimpleDataSourceManager:
    """简化的数据源管理器"""
    
    def __init__(self):
        self.sources = {}
        self._initialized = False
    
    async def initialize(self):
        """初始化数据源"""
        if self._initialized:
            return
        
        # 数据源初始化功能已简化，直接使用数据库搜索
        self._initialized = True
        logger.info("简化数据源管理器初始化完成")
    
    async def get_realtime_data(self, symbol: str, source: str = "akshare"):
        """获取实时数据 - 使用现有服务"""
        if not self._initialized:
            await self.initialize()
        
        # 使用现有的股票查询服务获取实时数据
        from app.core.database import get_db
        from app.services.stock_query_service import StockQueryService
        
        db = next(get_db())
        try:
            query_service = StockQueryService(db=db)
            result = await query_service.query_stock_data(symbol)
            
            if result.get('success') and result.get('data'):
                data = result['data']
                # 转换为 fast-stocks 期望的格式
                from app.schemas.stock import StockRealtimeData
                from datetime import datetime
                
                return StockRealtimeData(
                    current_price=data.get('closing_price'),
                    change_amount=data.get('price_change'),
                    change_percent=data.get('price_change_percent'),
                    volume=data.get('trading_volume'),
                    turnover=data.get('turnover'),
                    high=data.get('highest_price'),
                    low=data.get('lowest_price'),
                    open_price=data.get('opening_price'),
                    pre_close=data.get('pre_close')
                )
            else:
                raise ValueError(f"无法获取股票数据: {symbol}")
        finally:
            db.close()
    
    async def search_stocks(self, query: str, limit: int = 10, source: str = "alpha_vantage"):
        """搜索股票 - 使用数据库搜索"""
        if not self._initialized:
            await self.initialize()
        
        # 由于数据源功能已简化，直接使用数据库搜索
        from app.core.database import get_db
        from app.services.stock_service import stock_service
        
        db = next(get_db())
        try:
            # 使用现有的股票服务进行搜索
            result = await stock_service.search_stocks(
                db=db,
                query=query,
                limit=limit,
                data_source=source
            )
            
            # 转换为 fast-stocks 期望的格式
            search_results = []
            for stock in result.get('stocks', []):
                search_results.append({
                    'symbol': stock['code'],
                    'name': stock['name'],
                    'region': stock['market'],
                    'industry': stock.get('industry', ''),
                    'exchange': stock['market']
                })
            
            return search_results
            
        finally:
            db.close()
    
    async def get_historical_data(
        self, 
        symbol: str, 
        start_date: str, 
        end_date: str, 
        source: str = "akshare"
    ):
        """获取历史数据 - 使用现有服务"""
        if not self._initialized:
            await self.initialize()
        
        # 使用现有的K线数据服务获取历史数据
        from app.services.akshare_service import AkShareService
        
        try:
            akshare_service = AkShareService()
            # 获取K线数据（start_date和end_date是字符串格式）
            result = await akshare_service.get_kline_data(
                stock_code=symbol,
                start_date=start_date,
                end_date=end_date,
                period="daily"
            )
            
            # akshare_service.get_kline_data 返回格式: {'data': List[Dict], 'stock_code': str, ...}
            if result and result.get('data'):
                kline_data = result['data']
                # 转换为历史数据格式
                history_list = []
                for item in kline_data:
                    history_list.append({
                        'date': item.get('date', ''),
                        'open_price': item.get('open', 0.0),
                        'close_price': item.get('close', 0.0),
                        'high_price': item.get('high', 0.0),
                        'low_price': item.get('low', 0.0),
                        'volume': item.get('volume', 0),
                        'turnover': item.get('turnover', 0.0)
                    })
                
                return {
                    'symbol': symbol,
                    'data': history_list,
                    'start_date': start_date,
                    'end_date': end_date,
                    'total': len(history_list)
                }
            else:
                raise ValueError(f"无法获取历史数据: {symbol}")
        except ValueError as e:
            raise ValueError(f"日期格式错误或数据获取失败: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取历史数据失败: {str(e)}")
    
    def get_available_sources(self) -> List[str]:
        """获取可用的数据源列表"""
        # 返回实际可用的数据源
        return ["akshare"]  # 当前只支持AkShare
    
    def get_source_status(self, source_name: str) -> Dict[str, Any]:
        """获取数据源状态"""
        return {
            "name": source_name,
            "status": "available" if source_name == "akshare" else "unavailable",
            "enabled": source_name == "akshare"
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return {
            "status": "healthy",
            "initialized": self._initialized,
            "available_sources": self.get_available_sources()
        }

async def get_fast_manager():
    """获取简化的数据源管理器"""
    manager = SimpleDataSourceManager()
    await manager.initialize()
    return manager

@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "message": "高效股票数据API运行正常"}

@router.get("/realtime/{symbol}")
async def get_realtime_data(
    symbol: str,
    source: str = Query("alpha_vantage", description="数据源: alpha_vantage, akshare")
):
    """获取实时股票数据"""
    start_time = time.time()
    
    try:
        # 验证数据源参数
        if source not in ["alpha_vantage", "akshare"]:
            raise HTTPException(
                status_code=400,
                detail=f"无效的数据源: {source}。支持的数据源: alpha_vantage, akshare"
            )
        
        # 获取数据源管理器
        manager = await get_fast_manager()
        
        # 获取实时数据
        stock_data = await manager.get_realtime_data(symbol, source)
        
        if not stock_data:
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票数据: {symbol}"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source=source
        )
        
        return build_api_response(
            data=stock_data.dict(),
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取实时数据失败 {symbol}: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks", str(e))
        )

@router.get("/historical/{symbol}")
async def get_historical_data(
    symbol: str,
    start_date: str = Query(..., description="开始日期 (YYYY-MM-DD)"),
    end_date: str = Query(..., description="结束日期 (YYYY-MM-DD)"),
    source: str = Query("alpha_vantage", description="数据源: alpha_vantage, akshare"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """获取历史股票数据"""
    start_time = time.time()
    
    try:
        # 验证数据源参数
        if source not in ["alpha_vantage", "akshare"]:
            raise HTTPException(
                status_code=400,
                detail=f"无效的数据源: {source}。支持的数据源: alpha_vantage, akshare"
            )
        
        # 验证日期格式
        try:
            from datetime import datetime
            datetime.strptime(start_date, "%Y-%m-%d")
            datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="日期格式错误，请使用 YYYY-MM-DD 格式"
            )
        
        # 获取数据源管理器
        manager = await get_fast_manager()
        
        # 获取历史数据
        historical_data = await manager.get_historical_data(symbol, start_date, end_date, source)
        
        if not historical_data:
            raise HTTPException(
                status_code=404,
                detail=f"未找到历史数据: {symbol}"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 缓存机制已移除
            data_source=source
        )
        
        # historical_data 已经是字典格式，直接使用
        return build_api_response(
            data=historical_data,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取历史数据失败 {symbol}: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks", str(e))
        )

@router.get("/search")
async def search_stocks(
    q: str = Query(..., min_length=1, max_length=50, description="搜索关键词"),
    limit: int = Query(10, ge=1, le=50, description="返回结果数量限制"),
    source: str = Query("alpha_vantage", description="数据源: alpha_vantage, akshare"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """搜索股票"""
    start_time = time.time()
    
    try:
        # 验证数据源参数
        if source not in ["alpha_vantage", "akshare"]:
            raise HTTPException(
                status_code=400,
                detail=f"无效的数据源: {source}。支持的数据源: alpha_vantage, akshare"
            )
        
        # 获取数据源管理器
        manager = await get_fast_manager()
        
        # 搜索股票
        search_results = await manager.search_stocks(q, limit, source)
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 缓存机制已移除
            data_source=source
        )
        
        return build_api_response(
            data=search_results,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"搜索股票失败 {q}: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks", str(e))
        )

@router.post("/batch")
async def batch_get_data(
    symbols: List[str],
    data_type: str = Query("realtime", description="数据类型: realtime, historical"),
    source: str = Query("alpha_vantage", description="数据源: alpha_vantage, akshare"),
    start_date: Optional[str] = Query(None, description="开始日期 (历史数据需要)"),
    end_date: Optional[str] = Query(None, description="结束日期 (历史数据需要)"),
    deps: CommonDeps = Depends(get_common_deps)
):
    """批量获取股票数据"""
    start_time = time.time()
    
    try:
        # 验证参数
        if len(symbols) > 50:
            raise HTTPException(
                status_code=400,
                detail="批量请求最多支持50个股票"
            )
        
        if source not in ["alpha_vantage", "akshare"]:
            raise HTTPException(
                status_code=400,
                detail=f"无效的数据源: {source}。支持的数据源: alpha_vantage, akshare"
            )
        
        if data_type == "historical" and (not start_date or not end_date):
            raise HTTPException(
                status_code=400,
                detail="历史数据需要提供开始日期和结束日期"
            )
        
        # 获取数据源管理器
        manager = await get_fast_manager()
        
        # 批量获取数据
        if data_type == "realtime":
            results = {}
            for symbol in symbols:
                try:
                    data = await manager.get_realtime_data(symbol, source)
                    # StockRealtimeData 是 Pydantic 模型，使用 .dict() 或 .model_dump()
                    results[symbol] = data.dict() if data else None
                except Exception as e:
                    logger.warning(f"获取 {symbol} 实时数据失败: {e}")
                    results[symbol] = None
        else:  # historical
            results = {}
            for symbol in symbols:
                try:
                    data = await manager.get_historical_data(symbol, start_date, end_date, source)
                    # get_historical_data 返回的是字典，直接使用
                    results[symbol] = data if data else None
                except Exception as e:
                    logger.warning(f"获取 {symbol} 历史数据失败: {e}")
                    results[symbol] = None
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 缓存机制已移除
            data_source=source
        )
        
        return build_api_response(
            data=results,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"批量获取数据失败: {e}")
        raise create_http_exception(
            DataSourceError("fast_stocks", str(e))
        )

@router.get("/cache-status")
async def get_cache_status():
    """获取缓存状态（已简化）"""
    try:
        # 缓存机制和错误统计功能已移除
        return {
            "success": True,
            "message": "缓存状态获取成功",
            "data": {
                "cache_stats": None,
                "error_stats": {},  # 错误统计功能已移除
                "timestamp": time.time()
            }
        }
        
    except Exception as e:
        logger.error(f"获取缓存状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取缓存状态失败: {str(e)}"
        )

@router.get("/sources/status")
async def get_sources_status():
    """获取数据源状态"""
    try:
        # 获取数据源管理器
        manager = await get_fast_manager()
        
        # 获取所有数据源状态
        sources_status = {}
        for source_name in manager.get_available_sources():
            sources_status[source_name] = manager.get_source_status(source_name)
        
        # 健康检查
        health_status = await manager.health_check()
        
        return {
            "success": True,
            "message": "数据源状态获取成功",
            "data": {
                "sources": sources_status,
                "health_status": health_status,
                "timestamp": time.time()
            }
        }
        
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源状态失败: {str(e)}"
        )

@router.get("/stream/{symbol}")
async def stream_realtime_data(
    symbol: str,
    source: str = Query("alpha_vantage", description="数据源: alpha_vantage, akshare"),
    interval: int = Query(5, ge=1, le=60, description="更新间隔（秒）"),
    max_duration: int = Query(300, ge=60, le=3600, description="最大连接时长（秒）")
):
    """流式推送实时数据"""
    
    async def generate_data():
        """生成流式数据"""
        manager = await get_fast_manager()
        start_time = time.time()
        client_connected = True
        error_count = 0
        max_errors = 5  # 最大连续错误次数
        
        # 生成连接ID
        connection_id = f"sse_{symbol}_{int(time.time() * 1000)}"
        
        # 注册连接到连接管理器
        await connection_manager.add_connection(
            connection_id=connection_id,
            connection_type='sse',
            endpoint=f"/fast-stocks/stream/{symbol}",
            client_info={'symbol': symbol, 'source': source, 'interval': interval},
            metadata={'max_duration': max_duration}
        )
        
        try:
            # 发送连接确认
            yield f"data: {json.dumps({'type': 'connected', 'symbol': symbol, 'connection_id': connection_id, 'timestamp': time.time()})}\n\n"
            
            while client_connected:
                # 检查连接时长限制
                if time.time() - start_time > max_duration:
                    logger.info(f"连接超时，自动断开: {symbol}")
                    yield f"data: {json.dumps({'type': 'timeout', 'symbol': symbol, 'message': '连接超时，自动断开'})}\n\n"
                    break
                
                try:
                    # 获取实时数据（添加超时）
                    stock_data = await asyncio.wait_for(
                        manager.get_realtime_data(symbol, source), 
                        timeout=10.0
                    )
                    
                    if stock_data:
                        # 构建SSE格式数据
                        # StockRealtimeData 是 Pydantic 模型，使用 .dict() 或 .model_dump()
                        stock_data_dict = stock_data.dict() if hasattr(stock_data, 'dict') else stock_data
                        data = {
                            "type": "data",
                            "symbol": symbol,
                            "data": stock_data_dict,
                            "timestamp": time.time(),
                            "source": source
                        }
                        
                        yield f"data: {json.dumps(data)}\n\n"
                        error_count = 0  # 重置错误计数
                        
                        # 更新连接活动时间
                        await connection_manager.update_activity(connection_id)
                    else:
                        error_count += 1
                        # 发送错误信息
                        error_data = {
                            "type": "error",
                            "symbol": symbol,
                            "error": "数据获取失败",
                            "timestamp": time.time(),
                            "source": source,
                            "error_count": error_count
                        }
                        yield f"data: {json.dumps(error_data)}\n\n"
                        
                        # 如果错误次数过多，断开连接
                        if error_count >= max_errors:
                            logger.warning(f"错误次数过多，断开连接: {symbol}")
                            break
                
                except asyncio.TimeoutError:
                    error_count += 1
                    logger.warning(f"获取数据超时: {symbol}")
                    timeout_data = {
                        "type": "timeout",
                        "symbol": symbol,
                        "error": "数据获取超时",
                        "timestamp": time.time(),
                        "source": source,
                        "error_count": error_count
                    }
                    yield f"data: {json.dumps(timeout_data)}\n\n"
                    
                    if error_count >= max_errors:
                        break
                
                except asyncio.CancelledError:
                    logger.info(f"客户端断开连接: {symbol}")
                    client_connected = False
                    break
                
                # 等待下次更新，但可被中断
                try:
                    await asyncio.sleep(interval)
                except asyncio.CancelledError:
                    logger.info(f"客户端断开连接: {symbol}")
                    client_connected = False
                    break
                    
        except Exception as e:
            logger.error(f"流式数据推送失败: {e}")
            error_data = {
                "type": "error",
                "symbol": symbol,
                "error": str(e),
                "timestamp": time.time(),
                "source": source
            }
            yield f"data: {json.dumps(error_data)}\n\n"
        finally:
            # 发送断开确认
            yield f"data: {json.dumps({'type': 'disconnected', 'symbol': symbol, 'connection_id': connection_id, 'timestamp': time.time()})}\n\n"
            
            # 从连接管理器中移除连接
            await connection_manager.remove_connection(connection_id)
            
            logger.info(f"流式数据推送结束: {symbol}, 连接ID: {connection_id}")
    
    return StreamingResponse(
        generate_data(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control"
        }
    )

@router.post("/cache/clear")
async def clear_cache(
    pattern: Optional[str] = Query(None, description="缓存键模式，为空则清空所有缓存")
):
    """清理缓存"""
    try:
        # 缓存机制已移除
        message = "缓存机制已移除，无需清理"
        
        return {
            "success": True,
            "message": message,
            "data": {
                "pattern": pattern,
                "timestamp": time.time()
            }
        }
        
    except Exception as e:
        logger.error(f"清理缓存失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"清理缓存失败: {str(e)}"
        )

@router.get("/sources/available")
async def get_available_sources():
    """获取可用的数据源列表"""
    try:
        manager = await get_fast_manager()
        sources = manager.get_available_sources()
        
        source_info = []
        for source in sources:
            if source == "alpha_vantage":
                source_info.append({
                    "name": "alpha_vantage",
                    "type": "alpha_vantage",
                    "description": "Alpha Vantage - 全球股票数据源（默认）",
                    "features": ["实时数据", "历史数据", "股票搜索", "技术指标", "基本面数据"]
                })
            elif source == "akshare":
                source_info.append({
                    "name": "akshare",
                    "type": "akshare",
                    "description": "AKShare - 免费的A股数据源",
                    "features": ["实时数据", "历史数据", "股票搜索", "财务报表"]
                })
        
        return {
            "success": True,
            "message": "可用数据源列表获取成功",
            "data": source_info
        }
        
    except Exception as e:
        logger.error(f"获取可用数据源列表失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取数据源列表失败: {str(e)}"
        )


@router.get("/connection-stats")
async def get_connection_stats():
    """获取连接统计信息"""
    try:
        stats = await connection_manager.get_connection_stats()
        return build_api_response(
            success=True,
            data=stats,
            message="获取连接统计成功"
        )
    except Exception as e:
        logger.error(f"获取连接统计失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取连接统计失败: {str(e)}"
        )

