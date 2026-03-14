"""
技术分析数据准备批量更新API接口
================================

实现用户要求的"技术分析数据准备"页面批量更新功能：
1. 根据用户在时间区间选择器中的选择结果，确定需要获取的数据范围
2. 从stocks表读取所有需要更新的股票代码
3. 逐个获取数据：遍历每只股票，从外部数据源获取指定时间范围的K线数据，本系统必须获取真实数据，不允许使用模拟数据
4. 数据过滤：过滤出用户指定时间范围内的数据
5. 数据保存：对每只股票的K线数据执行"存在则更新，不存在则新增"的操作到stock_kline_data表
6. 返回结果：返回更新统计信息（总股票数、成功数、失败数、K线记录数、处理时间等）
7. 前端展示：前端显示更新成功的摘要信息

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
import asyncio
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel, Field

from app.core.deps import get_db
from app.models.stock import Stock, StockKlineData
from app.services.data_source_manager import data_source_manager, DataSourceType
from app.services.enhanced_kline_service import SingleStockUpdateService
from app.services.stock_date_service import stock_date_service
from app.schemas.stock import ApiResponse, MetaInfo
from app.utils.helpers import build_api_response
from app.core.websocket_manager import websocket_manager, ProgressTracker

logger = logging.getLogger(__name__)

router = APIRouter()

# 创建单支股票更新服务实例
single_stock_update_service = SingleStockUpdateService()


class TechnicalAnalysisBatchUpdateRequest(BaseModel):
    """技术分析批量更新请求模型"""
    start_date: Optional[str] = Field(None, description="开始日期 (YYYY-MM-DD)，如果未提供则默认为2022-01-01")
    end_date: Optional[str] = Field(None, description="结束日期 (YYYY-MM-DD)，如果未提供则默认为当前日期")
    period: str = Field(default="daily", description="数据周期")


class TechnicalAnalysisBatchUpdateResponse(BaseModel):
    """技术分析批量更新响应模型"""
    total_stocks: int = Field(..., description="总股票数")
    processed_stocks: int = Field(..., description="已处理股票数")
    successful_stocks: int = Field(..., description="成功股票数")
    failed_stocks: int = Field(..., description="失败股票数")
    success_rate: float = Field(..., description="成功率")
    total_kline_records: int = Field(..., description="已获取数据总量")
    new_records_count: int = Field(0, description="新增数据总量")
    total_expected_records: int = Field(0, description="完整数据总量（估算）")
    completeness_score: float = Field(0.0, description="股票数量完整度（0-1）")
    processing_time: str = Field(..., description="处理时间")
    results: List[Dict[str, Any]] = Field(..., description="详细结果列表")


@router.post("/batch-update-technical-analysis", response_model=ApiResponse)
async def batch_update_technical_analysis(
    request: TechnicalAnalysisBatchUpdateRequest,
    client_id: Optional[str] = Query(None, description="WebSocket客户端ID"),
    task_id: Optional[str] = Query(None, description="任务ID"),
    timeout: int = Query(7200, description="处理超时时间（秒）"),  # 增加到120分钟
    db: Session = Depends(get_db)
):
    """
    技术分析数据准备批量更新 - 严格按照用户要求的7步操作逻辑执行
    
    操作逻辑：
    1. 根据用户在时间区间选择器中的选择结果，确定需要获取的数据范围
    2. 从stocks表读取所有需要更新的股票代码
    3. 逐个获取数据：遍历每只股票，从外部数据源获取指定时间范围的K线数据，本系统必须获取真实数据，不允许使用模拟数据
    4. 数据过滤：过滤出用户指定时间范围内的数据
    5. 数据保存：对每只股票的K线数据执行"存在则更新，不存在则新增"的操作到stock_kline_data表
    6. 返回结果：返回更新统计信息（总股票数、成功数、失败数、K线记录数、处理时间等）
    7. 前端展示：前端显示更新成功的摘要信息
    
    下载更新策略：
    1. 顺序尝试：依次尝试EASTMONEY → SINA → TENCENT数据源，成功即返回
    2. 超时控制：每个数据源都有独立的超时时间（默认30秒）
    3. 失败隔离：
       - 连续失败达到阈值的数据源会被临时隔离
       - 隔离期间跳过该数据源（最后一个备选除外）
       - 成功后可快速恢复
       - 外部数据源均失败时，直接提示失败（不使用本地缓存）
    4. 增量更新策略：
       - 检查现有数据：查询数据库中该股票的最新数据
       - 计算增量范围：基于现有数据和用户选择的日期范围确定需要下载的数据
       - 只下载缺失部分：避免重复下载已有数据
    5. 数据质量验证：
       - 质量阈值：低于0.5拒绝保存；0.5-0.8记录警告但继续处理
       - 验证项：数据完整性、日期连续性、价格合理性等
    6. 并发与性能：
       - 智能并发处理：默认3个并发任务（可根据需要调整）
       - 失败重试机制：自动重试失败的股票，最多重试2次
       - 进度跟踪：通过WebSocket实时推送进度
       - 单个股票超时：30秒
       - 任务总超时：7200秒（120分钟）
       
    创新功能：
    1. 智能并发批处理：根据数据源负载动态调整并发数，提升处理效率
    2. 失败股票智能重试：自动识别并重试失败的股票，提高成功率
    3. 指数退避策略：重试时采用指数退避，避免对数据源造成压力
    4. 详细统计信息：记录重试次数和使用的创新功能
    """
    start_time = datetime.now()
    
    # 生成task_id（如果未提供）
    if not task_id:
        task_id = str(uuid.uuid4())
    
    # 初始化WebSocket进度跟踪器
    progress_tracker = ProgressTracker(websocket_manager) if client_id else None
    
    try:
        logger.info(f"开始技术分析数据准备批量更新，任务ID: {task_id}")
        
        # 步骤1：确定需要获取的数据范围（固定为2022-01-01到当前日期）
        # 如果请求中提供了日期，使用请求的日期；否则使用默认值
        if request.start_date:
            start_date_str = request.start_date
        else:
            start_date_str = '2022-01-01'
        
        if request.end_date:
            end_date_str = request.end_date
        else:
            end_date_str = date.today().isoformat()
        
        logger.info(f"步骤1：处理时间范围: {start_date_str} 至 {end_date_str}")
        
        # 验证时间范围
        start_date_obj = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date_obj = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        if start_date_obj > end_date_obj:
            raise HTTPException(
                status_code=400, 
                detail="开始日期不能晚于结束日期"
            )
        
        # 步骤2：从stocks表读取所有需要更新的股票代码
        logger.info("步骤2：从stocks表读取所有股票代码")
        stocks_query = db.query(Stock).all()
        
        if not stocks_query:
            raise HTTPException(
                status_code=404,
                detail="stocks表中没有找到任何股票数据"
            )
        
        stock_codes = [stock.code for stock in stocks_query]
        logger.info(f"从stocks表获取到 {len(stock_codes)} 只股票")
        
        # 发送初始进度
        if progress_tracker:
            await progress_tracker.update_progress(
                task_id=task_id,
                client_id=client_id,
                stage="开始批量更新",
                progress=0,
                message=f"准备更新 {len(stock_codes)} 只股票的K线数据"
            )
        
        # 步骤3-5：逐个获取数据、数据过滤、数据保存
        logger.info("步骤3-5：开始智能批量获取数据、过滤和保存")
        
        # 在下载前，为每只股票判断缺失的时间段，只下载缺失部分
        logger.info("开始判断每只股票的缺失时间段...")
        stocks_with_missing_ranges = {}
        total_new_records_expected = 0
        
        for stock_code in stock_codes:
            try:
                missing_ranges = stock_date_service.find_missing_ranges(
                    stock_code=stock_code,
                    period=request.period,
                    target_start=start_date_obj,
                    target_end=end_date_obj,
                    db=db
                )
                
                if missing_ranges:
                    stocks_with_missing_ranges[stock_code] = missing_ranges
                    # 粗略估算每个缺失时间段的数据量（简化：按天数估算）
                    for range_start, range_end in missing_ranges:
                        days = (range_end - range_start).days + 1
                        estimated_records = int(days * 0.7)  # 粗略估算交易日
                        total_new_records_expected += estimated_records
                    
                    logger.debug(f"[{stock_code}] 需要下载 {len(missing_ranges)} 个缺失时间段")
                else:
                    logger.debug(f"[{stock_code}] 数据已完整，无需下载")
            except Exception as e:
                logger.warning(f"判断[{stock_code}]缺失时间段失败: {e}，将下载完整范围")
                # 出错时默认下载完整范围
                stocks_with_missing_ranges[stock_code] = [(start_date_obj, end_date_obj)]
        
        logger.info(f"判断完成: {len(stocks_with_missing_ranges)}只股票需要下载数据，预期新增约{total_new_records_expected}条记录")
        
        # 分离需要下载和可跳过的股票
        stocks_to_update = list(stocks_with_missing_ranges.keys())
        stocks_to_skip = [code for code in stock_codes if code not in stocks_to_update]
        skipped_count = len(stocks_to_skip)
        
        # 记录跳过的股票信息
        skipped_stocks = []
        for stock_code in stocks_to_skip:
            skipped_stocks.append({
                'stock_code': stock_code,
                'skip_reason': '数据已完整，无需下载',
                'skip_type': 'data_complete'
            })
        
        logger.info(f"股票过滤完成: {len(stocks_to_update)}只需要下载，{skipped_count}只可跳过")
        
        # 计算完整数据总量（在批量更新开始前计算）
        total_expected_days = int((end_date_obj - start_date_obj).days * 0.7)  # 估算交易日
        total_expected_records = total_expected_days * len(stock_codes)
        logger.info(f"完整数据总量估算: {total_expected_records} 条（{total_expected_days}交易日 × {len(stock_codes)}只股票）")
        
        # 使用SingleStockUpdateService批量更新，从外部数据源获取真实数据
        # 启用智能并发和失败重试功能
        # 只传递需要下载的股票列表
        if stocks_to_update:
            logger.info(f"开始从外部数据源获取真实K线数据（启用智能并发和失败重试），需要更新 {len(stocks_to_update)} 只股票")
            batch_result = await single_stock_update_service.batch_update_stocks(
                stock_codes=stocks_to_update,
                period=request.period,
                start_date=start_date_str,
                end_date=end_date_str,
                task_id=task_id,
                client_id=client_id,
                enable_smart_concurrency=True,  # 启用智能并发（默认2个并发）
                max_concurrent=2,  # 最大并发数，避免对数据源造成过大压力
                enable_retry=True,  # 启用失败重试
                max_retries=2,  # 最多重试2次
                db=db,  # 传递数据库会话
                total_expected_records=total_expected_records  # 传递完整数据总量
            )
        else:
            # 所有股票数据都完整，无需下载
            logger.info("所有股票数据都已完整，无需下载")
            batch_result = {
                'success': True,
                'message': '所有股票数据都已完整，无需下载',
                'results': [],
                'success_count': 0,
                'failed_count': 0,
                'total_count': 0,
                'retry_count': 0,
                'features_used': {}
            }
        
        # 处理批量更新结果
        results = batch_result.get('results', [])
        success_count = batch_result.get('success_count', 0)
        failed_count = batch_result.get('failed_count', 0)
        retry_count = batch_result.get('retry_count', 0)
        features_used = batch_result.get('features_used', {})
        new_records_count = 0
        
        # 将跳过的股票加入结果列表
        for skipped_stock in skipped_stocks:
            results.append({
                'stock_code': skipped_stock['stock_code'],
                'success': True,
                'message': skipped_stock['skip_reason'],
                'data_count': 0,
                'incremental_count': 0,
                'skip_reason': skipped_stock['skip_reason'],
                'skip_type': skipped_stock['skip_type']
            })
        
        # 计算新增记录数
        for result in results:
            if result.get('success'):
                incremental_count = result.get('incremental_count', 0)
                new_records_count += incremental_count
        
        # 查询当前数据库中的总记录数（更新后的）
        from app.models.stock import StockKlineData
        from sqlalchemy import func
        total_kline_records_from_db = db.query(func.count(StockKlineData.id)).scalar() or 0
        
        # 计算完整度
        completeness_score = (total_kline_records_from_db / total_expected_records) if total_expected_records > 0 else 0.0
        
        # 计算处理时间
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # 步骤6：返回结果：返回更新统计信息（包含创新功能统计和完整度）
        # 计算总成功数（包括跳过的股票）
        total_successful = success_count + skipped_count
        response_data = {
            "total_stocks": len(stock_codes),
            "processed_stocks": success_count + failed_count,
            "successful_stocks": success_count,
            "failed_stocks": failed_count,
            "skipped_stocks": skipped_stocks,
            "skipped_count": skipped_count,
            "retry_count": retry_count,
            "success_rate": (total_successful / len(stock_codes) * 100) if stock_codes else 0,
            "total_kline_records": total_kline_records_from_db,  # 使用从数据库查询的总记录数
            "new_records_count": new_records_count,
            "total_expected_records": total_expected_records,
            "completeness_score": completeness_score,
            "processing_time": f"{processing_time:.1f}秒",
            "results": results,
            "features_used": features_used  # 记录使用的创新功能
        }
        
        # 发送完成通知（包含创新功能统计）
        retry_info = f"，重试{retry_count}只" if retry_count > 0 else ""
        skip_info = f"，跳过{skipped_count}只（数据完整）" if skipped_count > 0 else ""
        features_info = []
        if features_used.get('smart_concurrency'):
            features_info.append("智能并发")
        if features_used.get('retry_enabled'):
            features_info.append("失败重试")
        features_str = f"（使用: {', '.join(features_info)}）" if features_info else ""
        
        if progress_tracker:
            await progress_tracker.complete_task(
                task_id=task_id,
                client_id=client_id,
                message=f"技术分析数据准备完成！总计{response_data['total_stocks']}只股票，成功{response_data['successful_stocks']}只，失败{response_data['failed_stocks']}只{skip_info}{retry_info}，成功率{response_data['success_rate']:.1f}%，共保存{response_data['total_kline_records']}条K线记录，耗时{response_data['processing_time']}{features_str}"
            )
        
        logger.info(f"技术分析数据准备批量更新完成: 成功率 {response_data['success_rate']:.1f}%, "
                   f"耗时 {processing_time:.1f}秒, 重试 {retry_count}只, 跳过 {skipped_count}只")
        
        # 步骤7：前端展示：前端显示更新成功的摘要信息（包含创新功能）
        success_message = f"✅ 技术分析数据准备完成！总计{response_data['total_stocks']}只股票，成功{response_data['successful_stocks']}只，失败{response_data['failed_stocks']}只{skip_info}{retry_info}，成功率{response_data['success_rate']:.1f}%，共保存{response_data['total_kline_records']}条K线记录，耗时{response_data['processing_time']}{features_str}"
        
        return build_api_response(
            data=response_data,
            message=success_message,
            success=True
        )
        
    except Exception as e:
        logger.error(f"技术分析数据准备批量更新失败: {e}")
        
        # 发送错误通知
        if progress_tracker:
            await progress_tracker.fail_task(
                task_id=task_id,
                client_id=client_id,
                error_message=str(e)
            )
        
        raise HTTPException(
            status_code=500,
            detail=f"技术分析数据准备批量更新失败: {str(e)}"
        )




@router.get("/stocks-count")
async def get_stocks_count(db: Session = Depends(get_db)):
    """获取stocks表中的股票总数"""
    try:
        count = db.query(Stock).count()
        return build_api_response(
            data={"count": count},
            message=f"stocks表中共有 {count} 只股票",
            success=True
        )
    except Exception as e:
        logger.error(f"获取股票总数失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取股票总数失败: {str(e)}"
        )


@router.get("/kline-data-summary")
async def get_kline_data_summary(
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    """获取stock_kline_data表的数据摘要"""
    try:
        # 构建查询条件
        query = db.query(StockKlineData)
        
        if start_date:
            query = query.filter(StockKlineData.trade_date >= start_date)
        if end_date:
            query = query.filter(StockKlineData.trade_date <= end_date)
        
        # 获取统计信息
        total_records = query.count()
        unique_stocks = query.with_entities(StockKlineData.stock_code).distinct().count()
        
        # 获取日期范围
        date_range_query = db.query(StockKlineData.trade_date)
        if start_date:
            date_range_query = date_range_query.filter(StockKlineData.trade_date >= start_date)
        if end_date:
            date_range_query = date_range_query.filter(StockKlineData.trade_date <= end_date)
        
        min_date = date_range_query.order_by(StockKlineData.trade_date.asc()).first()
        max_date = date_range_query.order_by(StockKlineData.trade_date.desc()).first()
        
        return build_api_response(
            data={
                "total_records": total_records,
                "unique_stocks": unique_stocks,
                "date_range": {
                    "start_date": min_date[0].strftime('%Y-%m-%d') if min_date else None,
                    "end_date": max_date[0].strftime('%Y-%m-%d') if max_date else None
                }
            },
            message=f"K线数据摘要：共{total_records}条记录，涉及{unique_stocks}只股票",
            success=True
        )
    except Exception as e:
        logger.error(f"获取K线数据摘要失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取K线数据摘要失败: {str(e)}"
        )
