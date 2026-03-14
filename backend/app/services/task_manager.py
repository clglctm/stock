"""
任务管理器
==========

管理批量更新任务的生命周期，包括：
1. 任务创建和状态管理
2. 任务进度跟踪
3. 任务结果存储
4. 任务清理机制

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

import logging
import uuid
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, desc
from dataclasses import dataclass

from app.models.financial import MagicSort
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


@dataclass
class TaskStatus:
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BatchUpdateTask:
    """批量更新任务数据类"""
    task_id: str
    status: str
    total_stocks: int
    processed_stocks: int = 0
    error_count: int = 0
    success_count: int = 0
    force_refresh: bool = False
    batch_size: int = 10
    created_at: datetime = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class TaskManager:
    """任务管理器 - 处理批量更新任务的生命周期"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("任务管理器初始化完成")
    
    def create_task(self, db: Session, total_stocks: int, force_refresh: bool = False, 
                   batch_size: int = 10) -> str:
        """
        创建新的批量更新任务
        
        Args:
            db: 数据库会话
            total_stocks: 总股票数量
            force_refresh: 是否强制刷新
            batch_size: 批处理大小
            
        Returns:
            str: 任务ID
        """
        try:
            # 生成唯一任务ID
            task_id = str(uuid.uuid4())
            
            # 插入任务记录
            insert_sql = text("""
                INSERT INTO batch_update_tasks 
                (task_id, status, total_stocks, processed_stocks, error_count, success_count, 
                 force_refresh, batch_size, created_at)
                VALUES 
                (:task_id, :status, :total_stocks, :processed_stocks, :error_count, :success_count,
                 :force_refresh, :batch_size, :created_at)
            """)
            
            db.execute(insert_sql, {
                'task_id': task_id,
                'status': TaskStatus.PENDING,
                'total_stocks': total_stocks,
                'processed_stocks': 0,
                'error_count': 0,
                'success_count': 0,
                'force_refresh': force_refresh,
                'batch_size': batch_size,
                'created_at': datetime.now()
            })
            
            # 创建进度记录
            progress_sql = text("""
                INSERT INTO batch_update_progress 
                (task_id, current_stage, current_stock, estimated_time_remaining, last_update_time)
                VALUES 
                (:task_id, :current_stage, :current_stock, :estimated_time_remaining, :last_update_time)
            """)
            
            db.execute(progress_sql, {
                'task_id': task_id,
                'current_stage': 'stock_data_update',
                'current_stock': None,
                'estimated_time_remaining': 0,
                'last_update_time': datetime.now()
            })
            
            db.commit()
            
            self.logger.info(f"创建批量更新任务成功: {task_id}, 总股票数: {total_stocks}")
            return task_id
            
        except Exception as e:
            db.rollback()
            error_msg = f"创建任务失败: {str(e)}"
            self.logger.error(error_msg)
            raise DataSourceError("create_task", error_msg)
    
    def start_task(self, db: Session, task_id: str) -> bool:
        """
        启动任务
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            bool: 是否启动成功
        """
        try:
            update_sql = text("""
                UPDATE batch_update_tasks 
                SET status = :status, started_at = :started_at
                WHERE task_id = :task_id AND status = :old_status
            """)
            
            result = db.execute(update_sql, {
                'status': TaskStatus.RUNNING,
                'started_at': datetime.now(),
                'task_id': task_id,
                'old_status': TaskStatus.PENDING
            })
            
            if result.rowcount == 0:
                self.logger.warning(f"任务 {task_id} 不存在或状态不是pending")
                return False
            
            # 更新进度记录
            progress_sql = text("""
                UPDATE batch_update_progress 
                SET current_stage = :current_stage, last_update_time = :last_update_time
                WHERE task_id = :task_id
            """)
            
            db.execute(progress_sql, {
                'current_stage': 'stock_data_update',
                'last_update_time': datetime.now(),
                'task_id': task_id
            })
            
            db.commit()
            
            self.logger.info(f"任务 {task_id} 启动成功")
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"启动任务失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def update_task_progress(self, db: Session, task_id: str, processed_stocks: int,
                           success_count: int, error_count: int, current_stock: str = None,
                           current_stage: str = None) -> bool:
        """
        更新任务进度
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            processed_stocks: 已处理股票数
            success_count: 成功数量
            error_count: 错误数量
            current_stock: 当前处理的股票代码
            current_stage: 当前阶段
            
        Returns:
            bool: 是否更新成功
        """
        try:
            # 更新任务表
            task_sql = text("""
                UPDATE batch_update_tasks 
                SET processed_stocks = :processed_stocks, 
                    success_count = :success_count, 
                    error_count = :error_count
                WHERE task_id = :task_id
            """)
            
            db.execute(task_sql, {
                'processed_stocks': processed_stocks,
                'success_count': success_count,
                'error_count': error_count,
                'task_id': task_id
            })
            
            # 更新进度表
            progress_sql = text("""
                UPDATE batch_update_progress 
                SET current_stock = :current_stock, 
                    last_update_time = :last_update_time
                WHERE task_id = :task_id
            """)
            
            db.execute(progress_sql, {
                'current_stock': current_stock,
                'last_update_time': datetime.now(),
                'task_id': task_id
            })
            
            # 如果提供了当前阶段，也更新阶段
            if current_stage:
                stage_sql = text("""
                    UPDATE batch_update_progress 
                    SET current_stage = :current_stage
                    WHERE task_id = :task_id
                """)
                
                db.execute(stage_sql, {
                    'current_stage': current_stage,
                    'task_id': task_id
                })
            
            db.commit()
            
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"更新任务进度失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def complete_task(self, db: Session, task_id: str, success: bool = True, 
                     error_message: str = None) -> bool:
        """
        完成任务
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            success: 是否成功
            error_message: 错误信息
            
        Returns:
            bool: 是否完成成功
        """
        try:
            status = TaskStatus.COMPLETED if success else TaskStatus.FAILED
            
            update_sql = text("""
                UPDATE batch_update_tasks 
                SET status = :status, completed_at = :completed_at, error_message = :error_message
                WHERE task_id = :task_id
            """)
            
            db.execute(update_sql, {
                'status': status,
                'completed_at': datetime.now(),
                'error_message': error_message,
                'task_id': task_id
            })
            
            # 更新进度表
            progress_sql = text("""
                UPDATE batch_update_progress 
                SET current_stage = :current_stage, last_update_time = :last_update_time
                WHERE task_id = :task_id
            """)
            
            db.execute(progress_sql, {
                'current_stage': 'completed',
                'last_update_time': datetime.now(),
                'task_id': task_id
            })
            
            db.commit()
            
            self.logger.info(f"任务 {task_id} 完成，状态: {status}")
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"完成任务失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def cancel_task(self, db: Session, task_id: str) -> bool:
        """
        取消任务
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            bool: 是否取消成功
        """
        try:
            update_sql = text("""
                UPDATE batch_update_tasks 
                SET status = :status, completed_at = :completed_at
                WHERE task_id = :task_id AND status IN (:pending_status, :running_status)
            """)
            
            result = db.execute(update_sql, {
                'status': TaskStatus.CANCELLED,
                'completed_at': datetime.now(),
                'task_id': task_id,
                'pending_status': TaskStatus.PENDING,
                'running_status': TaskStatus.RUNNING
            })
            
            if result.rowcount == 0:
                self.logger.warning(f"任务 {task_id} 不存在或无法取消")
                return False
            
            # 更新进度表
            progress_sql = text("""
                UPDATE batch_update_progress 
                SET current_stage = :current_stage, last_update_time = :last_update_time
                WHERE task_id = :task_id
            """)
            
            db.execute(progress_sql, {
                'current_stage': 'cancelled',
                'last_update_time': datetime.now(),
                'task_id': task_id
            })
            
            db.commit()
            
            self.logger.info(f"任务 {task_id} 已取消")
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"取消任务失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def get_task(self, db: Session, task_id: str) -> Optional[BatchUpdateTask]:
        """
        获取任务信息
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Optional[BatchUpdateTask]: 任务信息
        """
        try:
            query_sql = text("""
                SELECT task_id, status, total_stocks, processed_stocks, error_count, 
                       success_count, force_refresh, batch_size, created_at, started_at, 
                       completed_at, error_message
                FROM batch_update_tasks 
                WHERE task_id = :task_id
            """)
            
            result = db.execute(query_sql, {'task_id': task_id}).fetchone()
            
            if not result:
                return None
            
            return BatchUpdateTask(
                task_id=result.task_id,
                status=result.status,
                total_stocks=result.total_stocks,
                processed_stocks=result.processed_stocks,
                error_count=result.error_count,
                success_count=result.success_count,
                force_refresh=result.force_refresh,
                batch_size=result.batch_size,
                created_at=result.created_at,
                started_at=result.started_at,
                completed_at=result.completed_at,
                error_message=result.error_message
            )
            
        except Exception as e:
            error_msg = f"获取任务信息失败: {str(e)}"
            self.logger.error(error_msg)
            return None
    
    def get_task_progress(self, db: Session, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务进度信息
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Optional[Dict[str, Any]]: 进度信息
        """
        try:
            query_sql = text("""
                SELECT t.task_id, t.status, t.total_stocks, t.processed_stocks, 
                       t.error_count, t.success_count, t.created_at, t.started_at,
                       p.current_stage, p.current_stock, p.estimated_time_remaining, 
                       p.last_update_time
                FROM batch_update_tasks t
                LEFT JOIN batch_update_progress p ON t.task_id = p.task_id
                WHERE t.task_id = :task_id
            """)
            
            result = db.execute(query_sql, {'task_id': task_id}).fetchone()
            
            if not result:
                return None
            
            # 计算进度百分比
            progress_percentage = 0
            if result.total_stocks > 0:
                progress_percentage = int((result.processed_stocks / result.total_stocks) * 100)
            
            # 计算预计剩余时间
            estimated_time_remaining = result.estimated_time_remaining
            if result.started_at and result.processed_stocks > 0:
                elapsed_time = (datetime.now() - result.started_at).total_seconds()
                avg_time_per_stock = elapsed_time / result.processed_stocks
                remaining_stocks = result.total_stocks - result.processed_stocks
                estimated_time_remaining = int(remaining_stocks * avg_time_per_stock)
            
            return {
                'task_id': result.task_id,
                'status': result.status,
                'total_stocks': result.total_stocks,
                'processed_stocks': result.processed_stocks,
                'progress_percentage': progress_percentage,
                'error_count': result.error_count,
                'success_count': result.success_count,
                'current_stage': result.current_stage,
                'current_stock': result.current_stock,
                'estimated_time_remaining': estimated_time_remaining,
                'created_at': result.created_at.isoformat() if result.created_at else None,
                'started_at': result.started_at.isoformat() if result.started_at else None,
                'last_update_time': result.last_update_time.isoformat() if result.last_update_time else None
            }
            
        except Exception as e:
            error_msg = f"获取任务进度失败: {str(e)}"
            self.logger.error(error_msg)
            return None
    
    def get_all_stock_codes(self, db: Session) -> List[str]:
        """
        获取stockdatadetail表中所有股票代码
        
        Args:
            db: 数据库会话
            
        Returns:
            List[str]: 股票代码列表
        """
        try:
            from app.models.financial import StockDataDetail
            stock_codes = db.query(StockDataDetail.stock_code).all()
            return [code[0] for code in stock_codes]
            
        except Exception as e:
            error_msg = f"获取股票代码列表失败: {str(e)}"
            self.logger.error(error_msg)
            return []
    
    def cleanup_old_tasks(self, db: Session, days: int = 7) -> int:
        """
        清理旧任务记录
        
        Args:
            db: 数据库会话
            days: 保留天数
            
        Returns:
            int: 清理的记录数
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # 删除旧任务（级联删除进度和日志）
            delete_sql = text("""
                DELETE FROM batch_update_tasks 
                WHERE created_at < :cutoff_date 
                AND status IN (:completed_status, :failed_status, :cancelled_status)
            """)
            
            result = db.execute(delete_sql, {
                'cutoff_date': cutoff_date,
                'completed_status': TaskStatus.COMPLETED,
                'failed_status': TaskStatus.FAILED,
                'cancelled_status': TaskStatus.CANCELLED
            })
            
            db.commit()
            
            cleaned_count = result.rowcount
            self.logger.info(f"清理了 {cleaned_count} 个旧任务记录")
            return cleaned_count
            
        except Exception as e:
            db.rollback()
            error_msg = f"清理旧任务失败: {str(e)}"
            self.logger.error(error_msg)
            return 0


# 创建全局任务管理器实例
task_manager = TaskManager()
