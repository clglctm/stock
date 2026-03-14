"""
热门股票分析API端点
==================

提供热门股票分析相关的API接口：
1. 获取热门股票数据
2. 流式分析热门股票
3. 技术指标计算

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import datetime
import json

from app.core.database import get_db
from app.services.hot_stocks_service import hot_stocks_service
from app.schemas.hot_stocks import HotStocksResponse, HotStocksAnalysisRequest

logger = logging.getLogger(__name__)

router = APIRouter(tags=["热门股票分析"])

@router.get("/data", response_model=HotStocksResponse)
async def get_hot_stocks_data(
    limit: Optional[int] = Query(None, ge=1, le=10000, description="获取股票数量限制，None表示获取所有"),
    days_back: int = Query(30, ge=7, le=365, description="回溯天数"),
    use_magic_sort: bool = Query(True, description="是否使用Magic_sort表作为数据源"),
    db: Session = Depends(get_db)
):
    """获取热门股票数据"""
    try:
        logger.info(f"获取热门股票数据请求: limit={limit}, days_back={days_back}, use_magic_sort={use_magic_sort}")
        
        stocks_data = await hot_stocks_service.get_hot_stocks_data(
            db=db,
            limit=limit,
            days_back=days_back,
            use_magic_sort=use_magic_sort
        )
        
        data_source = "Magic_sort表" if use_magic_sort else "stock_kline_data表"
        return HotStocksResponse(
            success=True,
            message=f"成功从{data_source}获取 {len(stocks_data)} 只股票数据",
            data=stocks_data,
            total_count=len(stocks_data)
        )
        
    except Exception as e:
        logger.error(f"获取热门股票数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取热门股票数据失败: {str(e)}"
        )

@router.post("/analyze")
async def analyze_hot_stocks(
    request: HotStocksAnalysisRequest,
    db: Session = Depends(get_db)
):
    """分析热门股票（流式输出）"""
    try:
        # 获取请求参数，支持无限制分析Magic_sort表中的所有股票
        limit = getattr(request, 'limit', None)
        use_magic_sort = getattr(request, 'use_magic_sort', True)
        
        logger.info(f"热门股票分析请求: limit={limit}, use_magic_sort={use_magic_sort}")
        
        async def generate_stream():
            try:
                async for chunk in hot_stocks_service.analyze_hot_stocks_stream(
                    db=db,
                    limit=limit,
                    use_magic_sort=use_magic_sort
                ):
                    # 将数据转换为JSON格式
                    json_data = json.dumps(chunk, ensure_ascii=False)
                    yield f"data: {json_data}\n\n"
                
                # 发送结束信号
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                logger.error(f"流式分析异常: {e}")
                error_chunk = {
                    "type": "analysis_error",
                    "message": f"分析异常: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                }
                json_data = json.dumps(error_chunk, ensure_ascii=False)
                yield f"data: {json_data}\n\n"
                yield "data: [DONE]\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
        
    except Exception as e:
        logger.error(f"热门股票分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"热门股票分析失败: {str(e)}"
        )

@router.get("/test")
async def test_hot_stocks_service(db: Session = Depends(get_db)):
    """测试热门股票服务"""
    try:
        logger.info("测试热门股票服务")
        
        # 测试获取少量数据，优先从Magic_sort表获取
        test_data = await hot_stocks_service.get_hot_stocks_data(
            db=db,
            limit=5,
            days_back=7,
            use_magic_sort=True
        )
        
        return {
            "success": True,
            "message": "热门股票服务测试成功",
            "test_data_count": len(test_data),
            "service_status": "正常",
            "data_source": "Magic_sort表"
        }
        
    except Exception as e:
        logger.error(f"热门股票服务测试失败: {e}")
        return {
            "success": False,
            "message": f"服务测试失败: {str(e)}",
            "service_status": "异常"
        }
