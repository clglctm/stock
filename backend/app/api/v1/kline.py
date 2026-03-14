"""
K线数据API接口
提供K线数据的获取、存储和查询功能
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
import logging
from datetime import datetime, date

from app.core.deps import get_db
from app.core.database_manager import DatabaseManager
from app.services.akshare_service import AkShareService
from app.services.enhanced_kline_service import single_stock_update_service
from app.models.stock import StockKlineData
from app.schemas.kline import KlineDataResponse, KlineDataRequest

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/kline-data", response_model=KlineDataResponse)
async def get_kline_data(
    request: KlineDataRequest,
    force_refresh: bool = Query(False, description="是否强制刷新数据，跳过缓存"),
    db: Session = Depends(get_db)
):
    """获取K线数据 - 仅从数据库获取"""
    try:
        logger.info(f"开始获取K线数据: {request.stock_code}, 周期: {request.period}")
        
        # 验证股票代码（支持股票代码和指数代码）
        if not request.stock_code:
            raise HTTPException(status_code=400, detail="股票代码不能为空")
        
        # 检查是否为指数代码（如1A0001, 399001, 1B0300, 399006）
        is_index_code = request.stock_code in ['1A0001', '399001', '1B0300', '399006']
        # 检查是否为股票代码（6位数字格式，如000001）
        is_stock_code = len(request.stock_code) == 6 and request.stock_code.isdigit()
        
        if not (is_index_code or is_stock_code):
            raise HTTPException(status_code=400, detail="股票代码格式不正确，应为6位数字（如000001）或指数代码（如1A0001）")
        
        # 只从数据库获取数据
        cached_data = await _get_cached_kline_data(
            db, 
            request.stock_code, 
            request.period, 
            request.limit,
            request.start_date,
            request.end_date,
            request.page,
            request.page_size
        )
        
        if cached_data and cached_data.get('data') and len(cached_data['data']) > 0:
            logger.info(f"从数据库获取K线数据成功: {request.stock_code}, 数据量: {len(cached_data['data'])}")
            return KlineDataResponse(
                success=True,
                data=cached_data,
                message="K线数据获取成功",
                force_refresh=False
            )
        else:
            # 数据库中没有数据，提示用户更新数据
            logger.warning(f"数据库中未找到K线数据: {request.stock_code}")
            raise HTTPException(
                status_code=404, 
                detail=f"数据库中未找到股票 {request.stock_code} 的K线数据，请更新该股票的数据"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取K线数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取K线数据失败: {str(e)}")

@router.post("/update-kline-data", response_model=KlineDataResponse)
async def update_kline_data(
    request: KlineDataRequest,
    force_refresh: bool = Query(True, description="是否强制从外部数据源获取"),
    db: Session = Depends(get_db)
):
    """更新单支股票的K线数据 - 独立功能，不使用降级操作，只返回真实数据"""
    try:
        logger.info(f"开始更新K线数据: {request.stock_code}, 周期: {request.period}")
        
        # 验证股票代码
        if not request.stock_code or len(request.stock_code) != 6:
            raise HTTPException(status_code=400, detail="股票代码格式不正确")
        
        # 使用单支股票更新服务进行增量更新
        result = await single_stock_update_service.get_incremental_data(
            stock_code=request.stock_code,
            period=request.period or "daily",
            start_date=request.start_date,
            end_date=request.end_date
        )
        
        if not result['success']:
            raise HTTPException(
                status_code=404,
                detail=result['message']
            )
        
        # 构建响应数据
        response_data = {
            'stock_code': request.stock_code,
            'period': request.period or "daily",
            'data': [],  # 增量更新不返回具体数据
            'data_source': 'akshare',
            'timestamp': datetime.now().isoformat(),
            'data_quality_score': result.get('quality_score', 0.95),
            'data_freshness': '实时数据',
            'total_count': result['data_count'],
            'incremental_count': result['incremental_count']
        }
        
        logger.info(f"K线数据更新成功: {request.stock_code}, 新增: {result['incremental_count']}, 总计: {result['data_count']}")
        
        return KlineDataResponse(
            success=True,
            data=response_data,
            message=result['message'],
            force_refresh=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新K线数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新K线数据失败: {str(e)}")

@router.post("/batch-update-kline-data")
async def batch_update_kline_data(
    stock_codes: List[str],
    period: str = Query("daily", description="数据周期"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    task_id: Optional[str] = Query(None, description="任务ID"),
    client_id: Optional[str] = Query(None, description="客户端ID"),
    db: Session = Depends(get_db)
):
    """批量更新多只股票的K线数据 - 独立功能，不使用降级操作，只返回真实数据"""
    try:
        logger.info(f"开始批量更新K线数据: {len(stock_codes)}只股票")
        
        # 验证股票代码
        for stock_code in stock_codes:
            if not stock_code or len(stock_code) != 6:
                raise HTTPException(status_code=400, detail=f"股票代码格式不正确: {stock_code}")
        
        # 使用单支股票更新服务进行批量更新
        result = await single_stock_update_service.batch_update_stocks(
            stock_codes=stock_codes,
            period=period,
            start_date=start_date,
            end_date=end_date,
            task_id=task_id,
            client_id=client_id
        )
        
        # 精简失败原因透传（不包含完整堆栈，仅上游简述）
        return {
            'success': result['success'],
            'message': result['message'],
            'data': {
                'results': result['results'],
                'success_count': result['success_count'],
                'failed_count': result['failed_count'],
                'total_count': result['total_count']
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"批量更新K线数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"批量更新K线数据失败: {str(e)}")

@router.get("/kline-data/{stock_code}", response_model=KlineDataResponse)
async def get_kline_data_by_code(
    stock_code: str,
    period: str = Query("daily", description="数据周期：daily, weekly, monthly"),
    limit: int = Query(6000, description="数据条数限制"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    page: Optional[int] = Query(None, description="页码，从1开始"),
    page_size: Optional[int] = Query(None, description="每页数据条数"),
    db: Session = Depends(get_db)
):
    """根据股票代码获取K线数据"""
    try:
        # 如果指定了时间范围，不使用分页
        if start_date or end_date:
            request = KlineDataRequest(
                stock_code=stock_code,
                period=period,
                limit=limit,
                start_date=start_date,
                end_date=end_date,
                page=None,
                page_size=None
            )
        else:
            request = KlineDataRequest(
                stock_code=stock_code,
                period=period,
                limit=limit,
                start_date=start_date,
                end_date=end_date,
                page=page,
                page_size=page_size
            )
        return await get_kline_data(request, force_refresh=False, db=db)
        
    except Exception as e:
        logger.error(f"根据股票代码获取K线数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取K线数据失败: {str(e)}")

async def _get_cached_kline_data(
    db: Session, 
    stock_code: str, 
    period: str, 
    limit: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    page: Optional[int] = None,
    page_size: Optional[int] = None
) -> Optional[Dict[str, Any]]:
    """获取缓存的K线数据"""
    try:
        # 构建查询条件
        query = db.query(StockKlineData).filter(
            StockKlineData.stock_code == stock_code,
            StockKlineData.period == period
        )
        
        # 添加日期范围过滤
        if start_date:
            query = query.filter(StockKlineData.trade_date >= start_date)
        if end_date:
            query = query.filter(StockKlineData.trade_date <= end_date)
        
        # 获取总数
        total_count = query.count()
        
        # 添加排序和分页
        query = query.order_by(StockKlineData.trade_date.desc())
        
        # 如果指定了时间范围，返回该范围内的所有数据，不使用分页
        if start_date or end_date:
            kline_records = query.all()
        elif page and page_size:
            # 如果指定了分页参数，使用分页
            offset = (page - 1) * page_size
            kline_records = query.offset(offset).limit(page_size).all()
        else:
            # 否则使用limit限制
            kline_records = query.limit(limit or 1000).all()
        
        if not kline_records:
            return None
        
        # 转换数据格式
        kline_data = []
        for record in reversed(kline_records):  # 按时间正序排列
            kline_data.append({
                'trade_date': record.trade_date.strftime('%Y-%m-%d'),
                'open_price': float(record.open_price) if record.open_price else 0,
                'close_price': float(record.close_price) if record.close_price else 0,
                'high_price': float(record.high_price) if record.high_price else 0,
                'low_price': float(record.low_price) if record.low_price else 0,
                'volume': int(record.volume) if record.volume else 0,
                'turnover': float(record.turnover) if record.turnover else 0
            })
        
        # 构建分页信息
        pagination_info = {}
        if page and page_size:
            total_pages = (total_count + page_size - 1) // page_size
            pagination_info = {
                'current_page': page,
                'total_pages': total_pages,
                'total_count': total_count,
                'page_size': page_size
            }
        
        return {
            'stock_code': stock_code,
            'period': period,
            'data': kline_data,
            'data_source': 'database',
            'timestamp': datetime.now().isoformat(),
            'data_quality_score': 0.95,
            'data_freshness': '缓存数据',
            'total_count': len(kline_data),
            'pagination': pagination_info if pagination_info else None
        }
        
    except Exception as e:
        logger.error(f"获取缓存K线数据失败: {e}")
        return None

async def _save_kline_data(db: Session, stock_code: str, period: str, kline_data: List[Dict[str, Any]]):
    """保存K线数据到数据库"""
    try:
        saved_count = 0
        
        for data_item in kline_data:
            # 检查数据是否已存在
            existing_record = db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == period,
                StockKlineData.trade_date == data_item['trade_date']
            ).first()
            
            if existing_record:
                # 更新现有记录
                existing_record.open_price = data_item.get('open_price', 0)
                existing_record.close_price = data_item.get('close_price', 0)
                existing_record.high_price = data_item.get('high_price', 0)
                existing_record.low_price = data_item.get('low_price', 0)
                existing_record.volume = data_item.get('volume', 0)
                existing_record.turnover = data_item.get('turnover', 0)
                existing_record.updated_at = datetime.now()
            else:
                # 创建新记录
                new_record = StockKlineData(
                    stock_code=stock_code,
                    period=period,
                    trade_date=data_item['trade_date'],
                    open_price=data_item.get('open_price', 0),
                    close_price=data_item.get('close_price', 0),
                    high_price=data_item.get('high_price', 0),
                    low_price=data_item.get('low_price', 0),
                    volume=data_item.get('volume', 0),
                    turnover=data_item.get('turnover', 0),
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
                db.add(new_record)
            
            saved_count += 1
        
        # 提交事务
        db.commit()
        logger.info(f"K线数据保存成功: {stock_code}, 保存数量: {saved_count}")
        
    except Exception as e:
        db.rollback()
        logger.error(f"保存K线数据失败: {e}")
        raise Exception(f"保存K线数据失败: {str(e)}")
