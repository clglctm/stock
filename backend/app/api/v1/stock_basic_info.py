"""
股票基本信息更新API接口
提供股票基本信息的批量更新、进度查询和统计功能
"""

import logging
import asyncio
import uuid
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel

from app.core.database import get_db
from app.services.stock_basic_info_service import StockBasicInfoService
from app.services.cleanup_invalid_stocks_service import cleanup_invalid_stocks
from app.core.exceptions import create_http_exception, DataSourceError
from app.models.stock import Stock

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stock-basic-info", tags=["股票基本信息"])

# 全局任务状态存储（实际生产环境应使用Redis等持久化存储）
task_status = {}

# 任务状态持久化到数据库
import json
from app.models.batch_update import BatchUpdateTask


class UpdateTaskResponse(BaseModel):
    """更新任务响应模型"""
    success: bool
    task_id: str
    message: str
    data: Optional[Dict[str, Any]] = None


class ProgressResponse(BaseModel):
    """进度查询响应模型"""
    success: bool
    task_id: str
    status: str
    progress: Dict[str, Any]
    message: str


class StatsResponse(BaseModel):
    """统计信息响应模型"""
    success: bool
    data: Dict[str, Any]
    message: str


@router.post("/update-all", response_model=UpdateTaskResponse)
async def update_all_stocks_basic_info(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    批量更新所有股票基本信息
    
    Returns:
        UpdateTaskResponse: 任务启动响应
    """
    try:
        logger.info("开始批量更新股票基本信息")
        
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 初始化任务状态
        task_status[task_id] = {
            'status': 'processing',
            'total': 0,
            'processed': 0,
            'success': 0,
            'errors': 0,
            'percentage': 0,
            'current_market': 'ALL',
            'start_time': datetime.now(),
            'message': '正在获取股票列表...'
        }
        
        # 持久化任务状态到数据库
        await _save_task_status_to_db(db, task_id, task_status[task_id])
        
        # 添加后台任务
        background_tasks.add_task(
            process_stock_basic_info_update,
            task_id,
            db
        )
        
        logger.info(f"股票基本信息更新任务已启动: {task_id}")
        
        return UpdateTaskResponse(
            success=True,
            task_id=task_id,
            message="股票基本信息更新任务已启动",
            data={
                'task_id': task_id,
                'estimated_total': 5000,  # 预估总数
                'status': 'processing'
            }
        )
        
    except Exception as e:
        logger.error(f"启动股票基本信息更新任务失败: {e}")
        raise create_http_exception(
            DataSourceError("update_all_stocks", str(e))
        )


@router.get("/progress/{task_id}", response_model=ProgressResponse)
async def get_update_progress(task_id: str):
    """
    获取更新进度
    
    Args:
        task_id: 任务ID
        
    Returns:
        ProgressResponse: 进度信息
    """
    try:
        # 首先尝试从内存获取
        if task_id in task_status:
            task_info = task_status[task_id]
        else:
            # 从数据库加载任务状态
            task_info = await _load_task_status_from_db(task_id)
            if not task_info:
                raise HTTPException(
                    status_code=404,
                    detail="任务不存在"
                )
        
        return ProgressResponse(
            success=True,
            task_id=task_id,
            status=task_info['status'],
            progress={
                'total': task_info['total'],
                'processed': task_info['processed'],
                'success': task_info['success'],
                'errors': task_info['errors'],
                'percentage': task_info['percentage'],
                'current_market': task_info['current_market'],
                'elapsed_time': (datetime.now() - task_info['start_time']).total_seconds()
            },
            message=task_info['message']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取任务进度失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取任务进度失败: {str(e)}"
        )


@router.get("/stats", response_model=StatsResponse)
async def get_stock_basic_info_stats(db: Session = Depends(get_db)):
    """
    获取股票基本信息统计
    
    Args:
        db: 数据库会话
        
    Returns:
        StatsResponse: 统计信息
    """
    try:
        logger.info("获取股票基本信息统计")
        
        service = StockBasicInfoService()
        
        # 获取统计信息
        total_count = await service.get_stock_count(db)
        last_update_time = await service.get_last_update_time(db)
        
        # 按市场统计
        sh_count = db.query(Stock).filter(Stock.market == 'SH').count()
        sz_count = db.query(Stock).filter(Stock.market == 'SZ').count()
        
        # 按行业统计（取前10个）
        industry_stats = db.execute(
            text("""
            SELECT industry, COUNT(*) as count 
            FROM stocks 
            WHERE industry IS NOT NULL 
            GROUP BY industry 
            ORDER BY count DESC 
            LIMIT 10
            """)
        ).fetchall()
        
        stats = {
            'total_count': total_count,
            'shanghai_count': sh_count,
            'shenzhen_count': sz_count,
            'last_update_time': last_update_time.isoformat() if last_update_time else None,
            'industry_distribution': [
                {'industry': row[0], 'count': row[1]} 
                for row in industry_stats
            ],
            'data_freshness': '实时' if last_update_time and (datetime.now() - last_update_time).days < 1 else '需要更新'
        }
        
        logger.info(f"统计信息获取完成: 总计 {total_count} 只股票")
        
        return StatsResponse(
            success=True,
            data=stats,
            message="统计信息获取成功"
        )
        
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise create_http_exception(
            DataSourceError("get_stats", str(e))
        )


async def process_stock_basic_info_update(task_id: str, db: Session):
    """
    处理股票基本信息更新任务
    
    Args:
        task_id: 任务ID
        db: 数据库会话
    """
    try:
        logger.info(f"开始处理任务 {task_id}")
        
        # 更新任务状态
        task_status[task_id]['message'] = '正在从Baostock获取股票列表...'
        
        # 创建服务实例
        service = StockBasicInfoService()
        
        # 获取股票基本信息
        result = await service.get_all_stocks_basic_info()
        stocks_data = result['stocks']
        stats = result['stats']
        
        # 更新任务状态
        task_status[task_id].update({
            'total': len(stocks_data),
            'message': f'获取到 {len(stocks_data)} 只股票，开始保存到数据库...'
        })
        
        # 保存到数据库
        save_result = await service.save_to_database(db, stocks_data, task_id)
        
        # 更新任务状态：开始清理无效记录
        task_status[task_id].update({
            'message': '正在清理无效股票记录（退市股票、非A股等）...'
        })
        await _save_task_status_to_db(db, task_id, task_status[task_id])
        
        # 清理无效股票记录（退市股票、非A股等）
        cleanup_result = None
        try:
            cleanup_result = cleanup_invalid_stocks(db)
            logger.info(f"清理无效记录完成: {cleanup_result['message']}")
        except Exception as cleanup_error:
            logger.warning(f"清理无效记录时发生错误（不影响主流程）: {cleanup_error}")
            # 清理失败不影响主流程，只记录警告
        
        # 更新最终状态
        final_message = f'更新完成: 插入 {save_result["inserted"]} 条, 更新 {save_result["updated"]} 条, 错误 {save_result["errors"]} 条'
        if cleanup_result and cleanup_result['deleted_count'] > 0:
            final_message += f'；清理无效记录 {cleanup_result["deleted_count"]} 条'
        
        task_status[task_id].update({
            'status': 'completed',
            'processed': save_result['total'],
            'success': save_result['inserted'] + save_result['updated'],
            'errors': save_result['errors'],
            'percentage': 100,
            'message': final_message,
            'end_time': datetime.now(),
            'final_stats': {
                **save_result,
                'cleanup_result': cleanup_result
            }
        })
        
        logger.info(f"任务 {task_id} 处理完成")
        
    except Exception as e:
        logger.error(f"任务 {task_id} 处理失败: {e}")
        
        # 更新错误状态
        task_status[task_id].update({
            'status': 'error',
            'message': f'处理失败: {str(e)}',
            'end_time': datetime.now()
        })
        
        # 持久化错误状态到数据库
        try:
            db = next(get_db())
            await _save_task_status_to_db(db, task_id, task_status[task_id])
            db.close()
        except Exception as db_error:
            logger.error(f"保存任务错误状态到数据库失败: {db_error}")


async def _save_task_status_to_db(db: Session, task_id: str, status_data: Dict[str, Any]):
    """
    保存任务状态到数据库
    
    Args:
        db: 数据库会话
        task_id: 任务ID
        status_data: 状态数据
    """
    try:
        # 查找现有任务记录
        existing_task = db.query(BatchUpdateTask).filter(BatchUpdateTask.task_id == task_id).first()
        
        if existing_task:
            # 更新现有任务
            existing_task.status = status_data.get('status', 'unknown')
            existing_task.progress_percentage = status_data.get('percentage', 0)
            existing_task.total_items = status_data.get('total', 0)
            existing_task.processed_items = status_data.get('processed', 0)
            existing_task.success_count = status_data.get('success', 0)
            existing_task.error_count = status_data.get('errors', 0)
            existing_task.message = status_data.get('message', '')
            existing_task.updated_at = datetime.now()
            
            # 保存详细状态到metadata字段
            metadata = {
                'current_market': status_data.get('current_market', 'ALL'),
                'start_time': status_data.get('start_time').isoformat() if status_data.get('start_time') else None,
                'end_time': status_data.get('end_time').isoformat() if status_data.get('end_time') else None,
                'final_stats': status_data.get('final_stats', {})
            }
            existing_task.metadata = json.dumps(metadata)
            
        else:
            # 创建新任务记录
            metadata = {
                'current_market': status_data.get('current_market', 'ALL'),
                'start_time': status_data.get('start_time').isoformat() if status_data.get('start_time') else None,
                'end_time': status_data.get('end_time').isoformat() if status_data.get('end_time') else None,
                'final_stats': status_data.get('final_stats', {})
            }
            
            new_task = BatchUpdateTask(
                task_id=task_id,
                task_type='stock_basic_info_update',
                status=status_data.get('status', 'unknown'),
                progress_percentage=status_data.get('percentage', 0),
                total_items=status_data.get('total', 0),
                processed_items=status_data.get('processed', 0),
                success_count=status_data.get('success', 0),
                error_count=status_data.get('errors', 0),
                message=status_data.get('message', ''),
                metadata=json.dumps(metadata),
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            db.add(new_task)
        
        db.commit()
        logger.debug(f"任务状态已保存到数据库: {task_id}")
        
    except Exception as e:
        logger.error(f"保存任务状态到数据库失败: {e}")
        db.rollback()


async def _load_task_status_from_db(task_id: str) -> Optional[Dict[str, Any]]:
    """
    从数据库加载任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        Optional[Dict[str, Any]]: 任务状态数据
    """
    try:
        db = next(get_db())
        task = db.query(BatchUpdateTask).filter(BatchUpdateTask.task_id == task_id).first()
        db.close()
        
        if not task:
            return None
        
        # 解析metadata
        metadata = json.loads(task.metadata) if task.metadata else {}
        
        status_data = {
            'status': task.status,
            'total': task.total_items,
            'processed': task.processed_items,
            'success': task.success_count,
            'errors': task.error_count,
            'percentage': task.progress_percentage,
            'current_market': metadata.get('current_market', 'ALL'),
            'message': task.message,
            'start_time': datetime.fromisoformat(metadata['start_time']) if metadata.get('start_time') else None,
            'end_time': datetime.fromisoformat(metadata['end_time']) if metadata.get('end_time') else None,
            'final_stats': metadata.get('final_stats', {})
        }
        
        return status_data
        
    except Exception as e:
        logger.error(f"从数据库加载任务状态失败: {e}")
        return None


@router.delete("/tasks/{task_id}")
async def clear_task_status(task_id: str):
    """
    清理任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        Dict: 清理结果
    """
    try:
        if task_id in task_status:
            del task_status[task_id]
            return {
                'success': True,
                'message': f'任务 {task_id} 状态已清理'
            }
        else:
            return {
                'success': False,
                'message': '任务不存在'
            }
    except Exception as e:
        logger.error(f"清理任务状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"清理任务状态失败: {str(e)}"
        )


@router.get("/tasks")
async def list_active_tasks():
    """
    列出所有活跃任务
    
    Returns:
        Dict: 任务列表
    """
    try:
        active_tasks = []
        for task_id, task_info in task_status.items():
            active_tasks.append({
                'task_id': task_id,
                'status': task_info['status'],
                'progress': task_info['percentage'],
                'start_time': task_info['start_time'].isoformat(),
                'message': task_info['message']
            })
        
        return {
            'success': True,
            'data': {
                'active_tasks': active_tasks,
                'total_tasks': len(active_tasks)
            },
            'message': f'当前有 {len(active_tasks)} 个活跃任务'
        }
        
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取任务列表失败: {str(e)}"
        )
