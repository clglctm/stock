"""
神奇排序API接口
==============

实现用户要求的"加入神奇排序"功能：
1. 从输入框获取股票代码或股票名称
2. 从数据库stockdatadetail表中读取股票数据
3. 如果查不到数据，提示"请先点击读取数据"
4. 计算ROC和ROE指标
5. 更新排序表和序号

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import logging
import time
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.api.deps import get_current_db
from app.core.exceptions import DataSourceError, create_http_exception
from app.models.financial import StockDataDetail
from app.services.calculation_engine import calculation_engine
from app.services.sorting_manager import sorting_manager
from app.services.error_handler import magic_sort_error_handler, ErrorContext
from app.services.user_feedback import magic_sort_feedback_service
from app.services.batch_update_service import batch_update_service
from app.schemas.batch_update import BatchUpdateStartResponse, BatchUpdateProgressResponse, BatchUpdateCancelResponse
from app.schemas.stock import ApiResponse, MetaInfo
from app.utils.helpers import build_api_response
from app.utils.helpers import validate_stock_code, normalize_stock_code

# 导入排序专用批量更新API
from app.api.v1.magic_sort.sorting_batch_update import router as sorting_batch_update_router

logger = logging.getLogger(__name__)


def create_error_response(message: str, success: bool = False, status_code: int = 400) -> Dict[str, Any]:
    """创建错误响应"""
    return build_api_response(
        data=None,
        message=message,
        success=success
    )

router = APIRouter()

# 注册排序专用批量更新路由
router.include_router(sorting_batch_update_router, prefix="/sorting", tags=["排序批量更新"])


@router.post("/add-stock", response_model=ApiResponse)
async def add_stock_to_magic_sort(
    stock_code: str = Query(..., description="股票代码或股票名称"),
    force_refresh: bool = Query(True, description="是否强制刷新数据"),
    db: Session = Depends(get_current_db)
):
    """
    将股票加入神奇排序系统
    
    执行流程：
    1. 验证股票代码格式
    2. 从stockdatadetail表查询股票数据
    3. 如果查不到数据，返回错误提示
    4. 计算ROC和ROE指标
    5. 执行完整的神奇排序流程
    """
    start_time = time.time()
    
    try:
        # 步骤1: 验证股票代码格式
        normalized_code = normalize_stock_code(stock_code)
        if not validate_stock_code(normalized_code):
            return create_error_response(f"股票代码格式错误: {stock_code}")
        
        logger.info(f"开始将股票 {normalized_code} 加入神奇排序系统，force_refresh={force_refresh}")
        
        
        # 步骤2: 从stockdatadetail表查询股票数据
        stock_detail = db.query(StockDataDetail).filter(
            StockDataDetail.stock_code == normalized_code
        ).first()
        
        # 判断是否需要从AkShare获取数据
        need_fetch = False
        fetch_reason = ""
        
        if not stock_detail:
            need_fetch = True
            fetch_reason = "数据不存在"
        elif force_refresh:
            need_fetch = True
            fetch_reason = "用户强制刷新"
        else:
            # 智能检测：检查数据时效性
            from app.core.config import settings
            if stock_detail.updated_at:
                # 处理时区问题：移除tzinfo进行比较
                updated_at_naive = stock_detail.updated_at.replace(tzinfo=None) if stock_detail.updated_at.tzinfo else stock_detail.updated_at
                time_diff = datetime.now() - updated_at_naive
                if time_diff.total_seconds() > settings.MAGIC_SORT_DATA_FRESHNESS_THRESHOLD:
                    need_fetch = True
                    fetch_reason = f"数据过期（{time_diff.total_seconds()/3600:.1f}小时）"
        
        if need_fetch:
            # 从AkShare获取最新财务数据
            logger.info(f"从AkShare获取股票 {normalized_code} 的最新数据，原因: {fetch_reason}")
            
            try:
                from app.services.stock_query_service import StockQueryService
                query_service = StockQueryService(db)
                
                # 使用StockQueryService获取真实财务数据（19项核心指标）
                query_result = await query_service.query_stock_data(normalized_code)
                
                if not query_result.get('success'):
                    raise Exception(f"获取财务数据失败: {query_result.get('message', '未知错误')}")
                
                financial_data = query_result.get('data', {})
                
                if stock_detail:
                    # 更新现有记录
                    stock_detail.stock_name = financial_data.get('stock_name', stock_detail.stock_name)
                    stock_detail.market_cap = financial_data.get('market_cap', 0)
                    stock_detail.net_profit = financial_data.get('net_profit', 0)
                    stock_detail.fixed_assets = financial_data.get('fixed_assets', 0)
                    stock_detail.accounts_receivable = financial_data.get('accounts_receivable', 0)
                    stock_detail.other_receivables = financial_data.get('other_receivables', 0)
                    stock_detail.prepaid_expenses = financial_data.get('prepaid_expenses', 0)
                    stock_detail.inventory = financial_data.get('inventory', 0)
                    stock_detail.current_liabilities = financial_data.get('current_liabilities', 0)
                    stock_detail.short_term_debt = financial_data.get('short_term_debt', 0)
                    stock_detail.non_current_liabilities = financial_data.get('non_current_liabilities', 0)
                    stock_detail.notes_payable = financial_data.get('notes_payable', 0)
                    stock_detail.long_term_debt = financial_data.get('long_term_debt', 0)
                    stock_detail.bonds_payable = financial_data.get('bonds_payable', 0)
                    stock_detail.cash_and_equivalents = financial_data.get('cash_and_equivalents', 0)
                    stock_detail.trading_securities = financial_data.get('trading_securities', 0)
                    stock_detail.closing_price = financial_data.get('closing_price', 0)
                    stock_detail.highest_price = financial_data.get('highest_price', 0)
                    stock_detail.lowest_price = financial_data.get('lowest_price', 0)
                    stock_detail.trading_volume = financial_data.get('trading_volume', 0)
                    stock_detail.data_source = financial_data.get('data_source', 'akshare')
                    stock_detail.data_quality_score = financial_data.get('data_quality_score', 0.95)
                    stock_detail.data_freshness = datetime.now()
                    stock_detail.updated_at = datetime.now()
                    logger.info(f"更新股票 {normalized_code} 的财务数据")
                else:
                    # 创建新的StockDataDetail记录
                    stock_detail = StockDataDetail(
                        stock_code=normalized_code,
                        stock_name=financial_data.get('stock_name', f'股票{normalized_code}'),
                        market_cap=financial_data.get('market_cap', 0),
                        net_profit=financial_data.get('net_profit', 0),
                        fixed_assets=financial_data.get('fixed_assets', 0),
                        accounts_receivable=financial_data.get('accounts_receivable', 0),
                        other_receivables=financial_data.get('other_receivables', 0),
                        prepaid_expenses=financial_data.get('prepaid_expenses', 0),
                        inventory=financial_data.get('inventory', 0),
                        current_liabilities=financial_data.get('current_liabilities', 0),
                        short_term_debt=financial_data.get('short_term_debt', 0),
                        non_current_liabilities=financial_data.get('non_current_liabilities', 0),
                        notes_payable=financial_data.get('notes_payable', 0),
                        long_term_debt=financial_data.get('long_term_debt', 0),
                        bonds_payable=financial_data.get('bonds_payable', 0),
                        cash_and_equivalents=financial_data.get('cash_and_equivalents', 0),
                        trading_securities=financial_data.get('trading_securities', 0),
                        closing_price=financial_data.get('closing_price', 0),
                        highest_price=financial_data.get('highest_price', 0),
                        lowest_price=financial_data.get('lowest_price', 0),
                        trading_volume=financial_data.get('trading_volume', 0),
                        industry=financial_data.get('industry', '未知'),
                        pe_ratio=financial_data.get('pe_ratio', 0),
                        pb_ratio=financial_data.get('pb_ratio', 0),
                        revenue=financial_data.get('revenue', 0),
                        turnover=financial_data.get('turnover', 0),
                        change_percent=financial_data.get('change_percent', 0),
                        data_source=financial_data.get('data_source', 'akshare'),
                        data_quality_score=financial_data.get('data_quality_score', 0.95),
                        data_freshness=datetime.now(),
                        updated_at=datetime.now()
                    )
                    db.add(stock_detail)
                    logger.info(f"创建股票 {normalized_code} 的新财务数据记录")
                
                # 保存到数据库
                db.commit()
                db.refresh(stock_detail)
                
                logger.info(f"成功获取并保存股票 {normalized_code} 的财务数据到StockDataDetail表")
                
            except Exception as e:
                logger.error(f"从AkShare获取财务数据失败: {e}")
                return create_error_response(f"无法获取股票 {stock_code} 的财务数据: {str(e)}")
        else:
            logger.info(f"使用数据库中的现有数据: {stock_detail.stock_code} - {stock_detail.stock_name}")
        
        logger.info(f"股票数据准备完成: {stock_detail.stock_code} - {stock_detail.stock_name}")
        
        # 步骤3: 计算ROC和ROE指标
        calc_result = calculation_engine.calculate_both_metrics(stock_detail)
        
        # 检查是否至少有一个指标计算成功
        if not calc_result.roc_valid and not calc_result.roe_valid:
            error_details = []
            if not calc_result.roc_valid:
                error_details.append(f"ROC计算失败: {calc_result.roc_error}")
            if not calc_result.roe_valid:
                error_details.append(f"ROE计算失败: {calc_result.roe_error}")
            
            # 使用错误处理器处理计算错误
            context = ErrorContext(
                stock_code=normalized_code,
                endpoint="/magic-sort/add-stock",
                method="POST",
                operation="calculate_metrics"
            )
            error_info = magic_sort_error_handler.handle_calculation_error(
                stock_code=stock_code,
                error=Exception(f"计算失败: {'; '.join(error_details)}"),
                context=context
            )
            
            # 创建用户反馈
            magic_sort_feedback_service.calculation_error(
                stock_code=stock_code,
                missing_fields=["财务数据字段"]
            )
            
            return create_error_response(error_info.user_message)
        
        # 记录部分计算成功的情况
        if not calc_result.roc_valid or not calc_result.roe_valid:
            partial_success_msg = []
            if calc_result.roc_valid:
                partial_success_msg.append(f"ROC={calc_result.roc_value:.6f}")
            if calc_result.roe_valid:
                partial_success_msg.append(f"ROE={calc_result.roe_value:.6f}")
            logger.info(f"部分计算成功: {', '.join(partial_success_msg)}")
        
        logger.info(f"计算完成: ROC={calc_result.roc_value:.6f}, ROE={calc_result.roe_value:.6f}")
        
        # 步骤4: 执行完整的神奇排序流程
        sort_result = sorting_manager.add_stock_to_magic_sort_complete(
            db=db,
            stock_code=normalized_code,
            stock_name=stock_detail.stock_name,
            roc_value=calc_result.roc_value,
            roe_value=calc_result.roe_value,
            roc_valid=calc_result.roc_valid,
            roe_valid=calc_result.roe_valid
        )
        
        if not sort_result['success']:
            return create_error_response(f"加入神奇排序失败: {sort_result.get('error', '未知错误')}")
        
        # 构建响应数据
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        
        response_data = {
            'stock_code': sort_result['stock_code'],
            'stock_name': sort_result['stock_name'],
            'roc_value': sort_result['roc_value'],
            'roe_value': sort_result['roe_value'],
            'roc_rank': sort_result['roc_rank'],
            'roe_rank': sort_result['roe_rank'],
            'magic_score': sort_result['magic_score'],
            'final_rank': sort_result['final_rank'],
            'calculation_details': calc_result.calculation_details,
            'message': sort_result['message']
        }
        
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="magic_sort_calculation"
        )
        
        logger.info(f"股票 {normalized_code} 成功加入神奇排序系统，最终排名: {sort_result['final_rank']}")
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"股票 {stock_code} 已成功加入神奇排序系统"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"加入神奇排序失败: {e}")
        raise create_http_exception(
            DataSourceError("add_to_magic_sort", str(e))
        )


@router.get("/rankings", response_model=ApiResponse)
async def get_magic_sort_rankings(
    page: int = Query(1, ge=1, description="页码"),
    limit: int = Query(50, ge=1, le=100, description="每页数量"),
    sort_type: str = Query("magic_sort", description="排序类型: magic_sort, roc, roe"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    db: Session = Depends(get_current_db)
):
    """
    获取神奇排序结果
    
    支持获取三种排序结果：
    - magic_sort: 神奇得分排序（升序）
    - roc: ROC排序（降序）
    - roe: ROE排序（降序）
    """
    start_time = time.time()
    
    try:
        from app.models.financial import MagicSort, ROC, ROE
        
        # 计算偏移量
        offset = (page - 1) * limit
        
        # 根据排序类型查询数据 - 优化查询性能
        if sort_type == "magic_sort":
            # 使用优化的查询方式，直接使用索引
            if search:
                search_filter = f"%{search}%"
                # 先获取总数（使用索引优化）
                total = db.query(MagicSort).filter(
                    (MagicSort.stock_code.like(search_filter)) |
                    (MagicSort.stock_name.like(search_filter))
                ).count()
                # 使用覆盖索引进行分页查询
                results = db.query(MagicSort).filter(
                    (MagicSort.stock_code.like(search_filter)) |
                    (MagicSort.stock_name.like(search_filter))
                ).order_by(MagicSort.sequence_number).offset(offset).limit(limit).all()
            else:
                # 无搜索条件时，使用更高效的查询
                total = db.query(MagicSort).count()
                # 直接使用索引进行排序查询，避免复杂的查询计划
                results = db.query(MagicSort).order_by(MagicSort.sequence_number).offset(offset).limit(limit).all()
            model_class = MagicSort
        elif sort_type == "roc":
            query = db.query(ROC)
            model_class = ROC
            order_by = ROC.sequence_number
            if search:
                search_filter = f"%{search}%"
                query = query.filter(
                    (ROC.stock_code.like(search_filter)) |
                    (ROC.stock_name.like(search_filter))
                )
            total = query.count()
            results = query.order_by(order_by).offset(offset).limit(limit).all()
        elif sort_type == "roe":
            query = db.query(ROE)
            model_class = ROE
            order_by = ROE.sequence_number
            if search:
                search_filter = f"%{search}%"
                query = query.filter(
                    (ROE.stock_code.like(search_filter)) |
                    (ROE.stock_name.like(search_filter))
                )
            total = query.count()
            results = query.order_by(order_by).offset(offset).limit(limit).all()
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的排序类型，支持: magic_sort, roc, roe"
            )
        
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
            'statistics': statistics
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        
        # 性能监控日志
        logger.info(f"Magic排序查询完成: {sort_type}, 页码: {page}, 数量: {limit}, 耗时: {execution_time}, 结果数: {len(results)}")
        
        # 记录性能指标到数据库（可选）
        if hasattr(db, 'execute'):
            try:
                # 记录查询性能指标
                performance_sql = text("""
                    INSERT INTO query_performance_log 
                    (endpoint, query_type, execution_time_ms, result_count, timestamp)
                    VALUES (:endpoint, :query_type, :execution_time_ms, :result_count, :timestamp)
                """)
                db.execute(performance_sql, {
                    'endpoint': 'magic_sort_rankings',
                    'query_type': sort_type,
                    'execution_time_ms': float(execution_time.replace('ms', '')),
                    'result_count': len(results),
                    'timestamp': datetime.now()
                })
            except Exception as perf_error:
                logger.warning(f"记录性能指标失败: {perf_error}")
        
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,  # 直接从数据库获取
            data_source="database"
        )
        
        return build_api_response(
            data=result,
            meta=meta.__dict__,
            message=f"获取{sort_type}排序结果成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取排序结果失败: {e}")
        raise create_http_exception(
            DataSourceError("get_rankings", str(e))
        )


@router.get("/statistics", response_model=ApiResponse)
async def get_magic_sort_statistics(
    db: Session = Depends(get_current_db)
):
    """
    获取神奇排序统计信息
    
    返回各表的记录数量和排名范围
    """
    start_time = time.time()
    
    try:
        # 获取排序统计信息
        stats_result = sorting_manager.get_sorting_statistics(db)
        
        if not stats_result['success']:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"获取统计信息失败: {stats_result.get('error', '未知错误')}"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=stats_result['statistics'],
            meta=meta.__dict__,
            message="获取神奇排序统计信息成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise create_http_exception(
            DataSourceError("get_statistics", str(e))
        )


@router.post("/refresh-rankings", response_model=ApiResponse)
async def refresh_magic_sort_rankings(
    db: Session = Depends(get_current_db)
):
    """
    刷新所有排序表的排名
    
    重新计算所有表的序号，确保排序正确
    """
    start_time = time.time()
    
    try:
        logger.info("开始刷新所有排序表的排名")
        
        # 批量更新排序
        batch_result = sorting_manager.batch_update_rankings(db)
        
        if not batch_result['success']:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"刷新排序失败: {batch_result.get('error', '未知错误')}"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="ranking_refresh"
        )
        
        logger.info(f"排序刷新完成，共更新 {batch_result['total_updated']} 条记录")
        
        return build_api_response(
            data=batch_result,
            meta=meta.__dict__,
            message=f"排序刷新完成，共更新 {batch_result['total_updated']} 条记录"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"刷新排序失败: {e}")
        raise create_http_exception(
            DataSourceError("refresh_rankings", str(e))
        )


@router.get("/stock/{stock_code}", response_model=ApiResponse)
async def get_stock_magic_sort_info(
    stock_code: str,
    db: Session = Depends(get_current_db)
):
    """
    获取指定股票的神奇排序信息
    
    返回股票在ROC、ROE、MagicSort三个表中的详细信息
    """
    start_time = time.time()
    
    try:
        # 验证股票代码
        normalized_code = normalize_stock_code(stock_code)
        if not validate_stock_code(normalized_code):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"股票代码格式错误: {stock_code}"
            )
        
        from app.models.financial import MagicSort, ROC, ROE
        
        # 查询三个表的记录
        roc_record = db.query(ROC).filter(ROC.stock_code == normalized_code).first()
        roe_record = db.query(ROE).filter(ROE.stock_code == normalized_code).first()
        magic_record = db.query(MagicSort).filter(MagicSort.stock_code == normalized_code).first()
        
        if not roc_record and not roe_record and not magic_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"股票 {stock_code} 不在神奇排序系统中"
            )
        
        # 构建响应数据
        response_data = {
            'stock_code': normalized_code,
            'roc_info': roc_record.to_dict() if roc_record else None,
            'roe_info': roe_record.to_dict() if roe_record else None,
            'magic_sort_info': magic_record.to_dict() if magic_record else None
        }
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="database"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"获取股票 {stock_code} 的神奇排序信息成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取股票神奇排序信息失败: {e}")
        raise create_http_exception(
            DataSourceError("get_stock_info", str(e))
        )


@router.post("/batch-update-all", response_model=ApiResponse)
async def batch_update_all_stocks(
    force_refresh: bool = Query(False, description="是否强制刷新所有数据"),
    batch_size: int = Query(10, ge=1, le=50, description="批处理大小"),
    db: Session = Depends(get_current_db)
):
    """
    批量更新所有stockdatadetail表中的股票数据
    
    执行流程：
    1. 从stockdatadetail表读取所有股票代码
    2. 分批获取19项核心指标数据
    3. 计算ROC和ROE指标
    4. 更新排序表和序号
    5. 返回任务ID用于进度跟踪
    """
    start_time = time.time()
    
    try:
        logger.info(f"开始批量更新任务，强制刷新: {force_refresh}, 批处理大小: {batch_size}")
        
        # 启动批量更新任务
        task_id = await batch_update_service.start_batch_update(
            db=db,
            force_refresh=force_refresh,
            batch_size=batch_size
        )
        
        # 构建响应数据
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        
        response_data = {
            'task_id': task_id,
            'force_refresh': force_refresh,
            'batch_size': batch_size,
            'status': 'started',
            'message': '批量更新任务已启动'
        }
        
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="batch_update_service"
        )
        
        logger.info(f"批量更新任务启动成功: {task_id}")
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message="批量更新任务已启动，请使用任务ID查询进度"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启动批量更新任务失败: {e}")
        raise create_http_exception(
            DataSourceError("batch_update_all", str(e))
        )


@router.get("/batch-update-progress/{task_id}", response_model=ApiResponse)
async def get_batch_update_progress(
    task_id: str,
    db: Session = Depends(get_current_db)
):
    """
    获取批量更新任务进度
    
    返回详细的进度信息，包括：
    - 总体进度百分比
    - 当前处理阶段
    - 当前处理的股票
    - 预计剩余时间
    - 成功/失败统计
    """
    start_time = time.time()
    
    try:
        # 获取任务进度
        progress_info = batch_update_service.get_batch_update_progress(db, task_id)
        
        if not progress_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"任务 {task_id} 不存在"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="progress_tracker"
        )
        
        return build_api_response(
            data=progress_info,
            meta=meta.__dict__,
            message=f"获取任务 {task_id} 进度成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取批量更新进度失败: {e}")
        raise create_http_exception(
            DataSourceError("get_batch_progress", str(e))
        )


@router.post("/batch-update-cancel/{task_id}", response_model=ApiResponse)
async def cancel_batch_update(
    task_id: str,
    db: Session = Depends(get_current_db)
):
    """
    取消批量更新任务
    
    只能取消状态为pending或running的任务
    """
    start_time = time.time()
    
    try:
        # 取消任务
        success = batch_update_service.cancel_batch_update(db, task_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"无法取消任务 {task_id}，可能任务不存在或已完成"
            )
        
        # 构建响应
        execution_time = f"{(time.time() - start_time) * 1000:.2f}ms"
        
        response_data = {
            'task_id': task_id,
            'status': 'cancelled',
            'message': '任务已取消'
        }
        
        meta = MetaInfo(
            execution_time=execution_time,
            cache_hit=False,
            data_source="batch_update_service"
        )
        
        logger.info(f"批量更新任务已取消: {task_id}")
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__,
            message=f"任务 {task_id} 已成功取消"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"取消批量更新任务失败: {e}")
        raise create_http_exception(
            DataSourceError("cancel_batch_update", str(e))
        )
