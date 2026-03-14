"""
神奇排序专用批量更新API
=========================

专门负责三个排序表（magic_sort、roc、roe）的完整重新计算和排序，
与K线数据更新完全独立。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
import uuid
import asyncio
from datetime import datetime

from app.api.deps import get_current_db
from app.core.database_manager import database_manager
from app.services.sorting_batch_update_executor import SortingBatchUpdateExecutor, StageResult
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

# 全球任务状态存储
TASK_STATUS_STORAGE = {}

class SortingBatchUpdateRequest(BaseModel):
    """排序批量更新请求"""
    force_refresh: bool = False
    recalculate_all: bool = False

class SortingBatchUpdateResponse(BaseModel):
    """排序批量更新响应"""
    task_id: str
    operation_type: str = "sorting_update"
    message: str

class SortingUpdateProgress(BaseModel):
    """排序更新进度"""
    task_id: str
    status: str  # 'running' | 'completed' | 'failed'
    current_stage: str  # 'roc_recalculation' | 'roe_recalculation' | 'magic_sort_update'
    stage_progress: Dict[str, Any]
    overall_stats: Dict[str, Any]
    last_update_time: str
    error_message: Optional[str] = None

@router.post("/batch-update/start", response_model=Dict[str, Any])
async def start_sorting_batch_update(
    request: SortingBatchUpdateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_current_db)
):
    """
    启动神奇排序专用批量更新
    
    专门处理排序表的重新计算，与K线数据更新完全独立
    """
    try:
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 初始化任务状态
        TASK_STATUS_STORAGE[task_id] = {
            "task_id": task_id,
            "status": "running",
            "current_stage": "data_update",  # 从第一阶段开始
            "stage_progress": {
                "data_update": {              # 新增：第一阶段
                    "status": "pending",
                    "total_stocks": 0,
                    "processed_stocks": 0,
                    "success_count": 0,
                    "error_count": 0,
                    "current_stock": "",
                    "execution_time": 0,
                    "recent_errors": []
                },
                "roc_recalculation": {
                    "status": "pending",
                    "processed_stocks": 0,
                    "success_count": 0,
                    "error_count": 0,
                    "execution_time": 0,
                    "recent_errors": []
                },
                "roe_recalculation": {
                    "status": "pending",
                    "processed_stocks": 0,
                    "success_count": 0,
                    "error_count": 0,
                    "execution_time": 0,
                    "recent_errors": []
                },
                "magic_sort_update": {
                    "status": "pending",
                    "processed_stocks": 0,
                    "success_count": 0,
                    "error_count": 0,
                    "execution_time": 0,
                    "recent_errors": []
                }
            },
            "overall_stats": {
                "total_stocks": 0,
                "success_count": 0,
                "error_count": 0,
                "execution_time": 0,
                "processing_start_time": datetime.now().isoformat(),
                "current_stock": ""
            },
            "last_update_time": datetime.now().isoformat(),
            "error_message": None
        }
        
        # 启动后台任务
        background_tasks.add_task(
            execute_sorting_batch_update,
            task_id,
            request.force_refresh,
            request.recalculate_all,
            db
        )
        
        logger.info(f"排序批量更新任务启动: {task_id}")
        
        return {
            "success": True,
            "data": {
                "task_id": task_id,
                "operation_type": "sorting_update",
                "message": "神奇排序批量更新任务已启动"
            }
        }
        
    except Exception as e:
        logger.error(f"启动排序批量更新失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"启动排序批量更新失败: {str(e)}")

@router.get("/batch-update/progress/{task_id}", response_model=SortingUpdateProgress)
async def get_sorting_update_progress(task_id: str):
    """
    获取排序更新进度
    """
    try:
        if task_id not in TASK_STATUS_STORAGE:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        task_status = TASK_STATUS_STORAGE[task_id]
        
        return SortingUpdateProgress(
            task_id=task_status["task_id"],
            status=task_status["status"],
            current_stage=task_status["current_stage"],
            stage_progress=task_status["stage_progress"],
            overall_stats=task_status["overall_stats"],
            last_update_time=task_status["last_update_time"],
            error_message=task_status.get("error_message")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取排序更新进度失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取进度失败: {str(e)}")

@router.delete("/batch-update/cancel/{task_id}")
async def cancel_sorting_update(task_id: str):
    """
    取消排序更新任务
    """
    try:
        if task_id not in TASK_STATUS_STORAGE:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        TASK_STATUS_STORAGE[task_id]["status"] = "cancelled"
        TASK_STATUS_STORAGE[task_id]["last_update_time"] = datetime.now().isoformat()
        
        logger.info(f"排序更新任务已取消: {task_id}")
        
        return {
            "success": True,
            "message": "任务已取消"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"取消排序更新任务失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"取消任务失败: {str(e)}")

async def execute_sorting_batch_update(
    task_id: str,
    force_refresh: bool,
    recalculate_all: bool,
    db: Session
):
    """
    执行排序批量更新的后台任务
    
    使用SortingBatchUpdateExecutor执行真实的四阶段批量更新
    """
    try:
        logger.info(f"开始执行排序批量更新: {task_id}")
        
        # 获取所有股票代码
        from app.models.financial import StockDataDetail
        stock_codes = [
            code[0] for code in 
            db.query(StockDataDetail.stock_code).all()
        ]
        
        if not stock_codes:
            TASK_STATUS_STORAGE[task_id]["status"] = "failed"
            TASK_STATUS_STORAGE[task_id]["error_message"] = "stockdatadetail表中没有股票数据"
            logger.error(f"stockdatadetail表中没有股票数据: {task_id}")
            return
        
        logger.info(f"找到 {len(stock_codes)} 支股票需要更新")
        
        # 更新任务状态
        TASK_STATUS_STORAGE[task_id]["overall_stats"]["total_stocks"] = len(stock_codes)
        
        # 创建执行器
        executor = SortingBatchUpdateExecutor(
            db=db,
            task_id=task_id,
            task_storage=TASK_STATUS_STORAGE[task_id]
        )
        
        # 第一阶段：数据获取与更新
        logger.info(f"[任务{task_id}] 开始第一阶段：数据获取与更新")
        TASK_STATUS_STORAGE[task_id]["current_stage"] = "data_update"
        TASK_STATUS_STORAGE[task_id]["stage_progress"]["data_update"]["status"] = "running"
        stage1_result = await executor.execute_stage_1_data_update(stock_codes)
        _update_task_storage_from_stage_result(task_id, "data_update", stage1_result)
        
        if stage1_result.status == "failed":
            TASK_STATUS_STORAGE[task_id]["status"] = "failed"
            TASK_STATUS_STORAGE[task_id]["error_message"] = "第一阶段执行失败"
            logger.error(f"[任务{task_id}] 第一阶段执行失败")
            return
        
        # 第二阶段：ROC计算与更新
        logger.info(f"[任务{task_id}] 开始第二阶段：ROC计算与更新")
        TASK_STATUS_STORAGE[task_id]["current_stage"] = "roc_recalculation"
        TASK_STATUS_STORAGE[task_id]["stage_progress"]["roc_recalculation"]["status"] = "running"
        stage2_result = await executor.execute_stage_2_roc_update(stock_codes)
        _update_task_storage_from_stage_result(task_id, "roc_recalculation", stage2_result)
        
        # 第三阶段：ROE计算与更新
        logger.info(f"[任务{task_id}] 开始第三阶段：ROE计算与更新")
        TASK_STATUS_STORAGE[task_id]["current_stage"] = "roe_recalculation"
        TASK_STATUS_STORAGE[task_id]["stage_progress"]["roe_recalculation"]["status"] = "running"
        stage3_result = await executor.execute_stage_3_roe_update(stock_codes)
        _update_task_storage_from_stage_result(task_id, "roe_recalculation", stage3_result)
        
        # 第四阶段：神奇排序更新
        logger.info(f"[任务{task_id}] 开始第四阶段：神奇排序更新")
        TASK_STATUS_STORAGE[task_id]["current_stage"] = "magic_sort_update"
        TASK_STATUS_STORAGE[task_id]["stage_progress"]["magic_sort_update"]["status"] = "running"
        stage4_result = await executor.execute_stage_4_magic_sort_update(stock_codes)
        _update_task_storage_from_stage_result(task_id, "magic_sort_update", stage4_result)
        
        # 完成
        total_execution_time = (
            stage1_result.execution_time + 
            stage2_result.execution_time + 
            stage3_result.execution_time + 
            stage4_result.execution_time
        )
        
        TASK_STATUS_STORAGE[task_id]["status"] = "completed"
        TASK_STATUS_STORAGE[task_id]["overall_stats"].update({
            "success_count": stage1_result.success_count,
            "error_count": stage1_result.error_count,
            "execution_time": total_execution_time,
            "processing_end_time": datetime.now().isoformat()
        })
        TASK_STATUS_STORAGE[task_id]["last_update_time"] = datetime.now().isoformat()
        
        logger.info(f'[任务{task_id}] 排序批量更新任务完成，总耗时 {total_execution_time:.2f}秒')
        
    except Exception as e:
        logger.error(f"[任务{task_id}] 排序批量更新执行失败: {str(e)}", exc_info=True)
        TASK_STATUS_STORAGE[task_id]["status"] = "failed"
        TASK_STATUS_STORAGE[task_id]["error_message"] = str(e)
        TASK_STATUS_STORAGE[task_id]["last_update_time"] = datetime.now().isoformat()


def _update_task_storage_from_stage_result(
    task_id: str, 
    stage_key: str, 
    result: StageResult
) -> None:
    """
    从阶段结果更新任务存储
    
    Args:
        task_id: 任务ID
        stage_key: 阶段键名
        result: 阶段执行结果
    """
    TASK_STATUS_STORAGE[task_id]["stage_progress"][stage_key].update({
        "status": result.status,
        "processed_stocks": result.processed_stocks,
        "success_count": result.success_count,
        "error_count": result.error_count,
        "execution_time": result.execution_time,
        "recent_errors": result.errors[-10:] if result.errors else []  # 只保留最近10个错误
    })
    TASK_STATUS_STORAGE[task_id]["last_update_time"] = datetime.now().isoformat()