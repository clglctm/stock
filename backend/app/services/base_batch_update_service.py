"""
基础批量更新服务
===============

提供批量更新的通用功能，包括：
1. 任务管理
2. 进度跟踪
3. 错误处理
4. 日志记录

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import logging
import asyncio
import uuid
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from sqlalchemy.orm import Session
from abc import ABC, abstractmethod

from app.services.task_manager import task_manager, TaskStatus
from app.models.batch_update import BatchUpdateTask, BatchUpdateTaskLog
from app.schemas.batch_update import BatchUpdateTaskStatus
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


class BaseBatchUpdateService(ABC):
    """基础批量更新服务抽象类"""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = logging.getLogger(f"{__name__}.{service_name}")
        self.logger.info(f"{service_name}批量更新服务初始化完成")
    
    @abstractmethod
    async def get_stock_codes(self, db: Session) -> List[str]:
        """获取需要更新的股票代码列表"""
        pass
    
    @abstractmethod
    async def process_stock_batch(self, db: Session, stock_codes: List[str], 
                                batch_id: str) -> Dict[str, Any]:
        """处理股票批次"""
        pass
    
    async def start_batch_update(self, db: Session, force_refresh: bool = False) -> Dict[str, Any]:
        """启动批量更新任务"""
        try:
            # 生成任务ID
            task_id = f"{self.service_name}_batch_{uuid.uuid4().hex[:8]}"
            
            self.logger.info(f"启动{self.service_name}批量更新任务: {task_id}")
            
            # 获取股票代码
            stock_codes = await self.get_stock_codes(db)
            
            if not stock_codes:
                return {
                    'success': False,
                    'error': '没有找到需要更新的股票数据',
                    'task_id': None
                }
            
            # 创建任务记录
            task = BatchUpdateTask(
                task_id=task_id,
                status="pending",
                total_stocks=len(stock_codes),
                processed_stocks=0,
                success_count=0,
                error_count=0,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            db.add(task)
            db.commit()
            
            # 启动异步处理
            asyncio.create_task(self._execute_batch_update(db, task_id, stock_codes))
            
            return {
                'success': True,
                'task_id': task_id,
                'total_stocks': len(stock_codes)
            }
            
        except Exception as e:
            self.logger.error(f"启动{self.service_name}批量更新失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'task_id': None
            }
    
    async def _execute_batch_update(self, db: Session, task_id: str, stock_codes: List[str]):
        """执行批量更新"""
        try:
            # 更新任务状态
            task_manager.update_task_status(db, task_id, TaskStatus.RUNNING)
            
            # 处理批次
            result = await self.process_stock_batch(db, stock_codes, task_id)
            
            # 更新任务状态
            if result['success']:
                task_manager.update_task_status(db, task_id, TaskStatus.COMPLETED)
            else:
                task_manager.update_task_status(db, task_id, TaskStatus.FAILED)
                
        except Exception as e:
            self.logger.error(f"执行{self.service_name}批量更新失败: {e}")
            task_manager.update_task_status(db, task_id, TaskStatus.FAILED)
    
    def get_task_status(self, db: Session, task_id: str) -> Dict[str, Any]:
        """获取任务状态"""
        try:
            task = db.query(BatchUpdateTask).filter(BatchUpdateTask.task_id == task_id).first()
            if not task:
                return {'error': '任务不存在'}
            
            return {
                'task_id': task.task_id,
                'status': task.status,
                'total_stocks': task.total_stocks,
                'processed_stocks': task.processed_stocks,
                'success_count': task.success_count,
                'error_count': task.error_count,
                'created_at': task.created_at.isoformat() if task.created_at else None,
                'updated_at': task.updated_at.isoformat() if task.updated_at else None
            }
        except Exception as e:
            self.logger.error(f"获取任务状态失败: {e}")
            return {'error': str(e)}
