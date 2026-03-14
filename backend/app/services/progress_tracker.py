"""
进度跟踪器
==========

专门用于跟踪批量更新任务的进度，提供：
1. 实时进度计算
2. 时间估算
3. 阶段状态管理
4. 性能统计

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

import logging
import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
from dataclasses import dataclass

from app.services.task_manager import task_manager, TaskStatus

logger = logging.getLogger(__name__)


@dataclass
class ProgressStage:
    """进度阶段枚举 - 四步骤更新流程"""
    PENDING = "pending"
    STOCK_DATA_UPDATE = "stock_data_update"      # 股票数据更新
    ROC_TABLE_UPDATE = "roc_table_update"        # ROC表更新
    ROE_TABLE_UPDATE = "roe_table_update"        # ROE表更新
    MAGIC_SORT_UPDATE = "magic_sort_update"      # 神奇排序表更新
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    
    # 兼容性：保留旧阶段名称映射
    FETCHING = "stock_data_update"               # 映射到股票数据更新
    CALCULATING = "roc_table_update"             # 映射到ROC表更新
    UPDATING = "magic_sort_update"               # 映射到神奇排序表更新


@dataclass
class ProgressMetrics:
    """进度指标数据类 - 支持四步骤进度跟踪"""
    task_id: str
    total_stocks: int
    processed_stocks: int
    progress_percentage: float
    current_stage: str
    current_stock: str
    estimated_time_remaining: int
    success_count: int
    error_count: int
    success_rate: float
    avg_time_per_stock: float
    start_time: Optional[datetime]
    last_update_time: datetime
    
    # 新增：四步骤进度跟踪
    stage_progress: Dict[str, Dict[str, Any]] = None  # 各阶段进度详情
    stage_stats: Dict[str, Dict[str, Any]] = None     # 各阶段统计信息
    active_stage: Optional[str] = None                # 当前活跃阶段


class ProgressTracker:
    """进度跟踪器 - 专门跟踪批量更新任务进度"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("进度跟踪器初始化完成")
    
    def calculate_progress_metrics(self, db: Session, task_id: str) -> Optional[ProgressMetrics]:
        """
        计算进度指标 - 支持四步骤进度跟踪
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Optional[ProgressMetrics]: 进度指标
        """
        try:
            # 获取任务和进度信息
            progress_info = task_manager.get_task_progress(db, task_id)
            if not progress_info:
                return None
            
            # 计算进度百分比
            progress_percentage = 0.0
            if progress_info['total_stocks'] > 0:
                progress_percentage = (progress_info['processed_stocks'] / progress_info['total_stocks']) * 100
            
            # 计算成功率
            success_rate = 0.0
            total_processed = progress_info['success_count'] + progress_info['error_count']
            if total_processed > 0:
                success_rate = (progress_info['success_count'] / total_processed) * 100
            
            # 计算平均处理时间
            avg_time_per_stock = 0.0
            estimated_time_remaining = progress_info['estimated_time_remaining']
            
            if progress_info['started_at'] and progress_info['processed_stocks'] > 0:
                start_time = datetime.fromisoformat(progress_info['started_at'].replace('Z', '+00:00'))
                elapsed_time = (datetime.now() - start_time).total_seconds()
                avg_time_per_stock = elapsed_time / progress_info['processed_stocks']
                
                # 重新计算预计剩余时间
                remaining_stocks = progress_info['total_stocks'] - progress_info['processed_stocks']
                estimated_time_remaining = int(remaining_stocks * avg_time_per_stock)
            
            # 计算阶段级进度
            stage_progress = self.calculate_stage_progress(db, task_id)
            stage_stats = self.get_stage_statistics(db, task_id)
            active_stage = self.determine_active_stage(progress_info['current_stage'])
            
            return ProgressMetrics(
                task_id=task_id,
                total_stocks=progress_info['total_stocks'],
                processed_stocks=progress_info['processed_stocks'],
                progress_percentage=progress_percentage,
                current_stage=progress_info['current_stage'],
                current_stock=progress_info['current_stock'] or '',
                estimated_time_remaining=estimated_time_remaining,
                success_count=progress_info['success_count'],
                error_count=progress_info['error_count'],
                success_rate=success_rate,
                avg_time_per_stock=avg_time_per_stock,
                start_time=datetime.fromisoformat(progress_info['started_at'].replace('Z', '+00:00')) if progress_info['started_at'] else None,
                last_update_time=datetime.fromisoformat(progress_info['last_update_time'].replace('Z', '+00:00')),
                stage_progress=stage_progress,
                stage_stats=stage_stats,
                active_stage=active_stage
            )
            
        except Exception as e:
            error_msg = f"计算进度指标失败: {str(e)}"
            self.logger.error(error_msg)
            return None
    
    def update_stage(self, db: Session, task_id: str, stage: str, 
                    current_stock: str = None) -> bool:
        """
        更新处理阶段
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stage: 新阶段
            current_stock: 当前处理的股票代码
            
        Returns:
            bool: 是否更新成功
        """
        try:
            update_sql = text("""
                UPDATE batch_update_progress 
                SET current_stage = :current_stage, 
                    current_stock = :current_stock,
                    last_update_time = :last_update_time
                WHERE task_id = :task_id
            """)
            
            db.execute(update_sql, {
                'current_stage': stage,
                'current_stock': current_stock,
                'last_update_time': datetime.now(),
                'task_id': task_id
            })
            
            db.commit()
            
            self.logger.debug(f"任务 {task_id} 阶段更新为: {stage}")
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"更新阶段失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def log_stock_processing(self, db: Session, task_id: str, stock_code: str, 
                           stage: str, status: str, message: str = None, 
                           execution_time_ms: int = None) -> bool:
        """
        记录股票处理日志
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stock_code: 股票代码
            stage: 处理阶段
            status: 处理状态
            message: 消息
            execution_time_ms: 执行时间（毫秒）
            
        Returns:
            bool: 是否记录成功
        """
        try:
            insert_sql = text("""
                INSERT INTO batch_update_logs 
                (task_id, stock_code, stage, status, message, execution_time_ms, created_at)
                VALUES 
                (:task_id, :stock_code, :stage, :status, :message, :execution_time_ms, :created_at)
            """)
            
            db.execute(insert_sql, {
                'task_id': task_id,
                'stock_code': stock_code,
                'stage': stage,
                'status': status,
                'message': message,
                'execution_time_ms': execution_time_ms,
                'created_at': datetime.now()
            })
            
            db.commit()
            
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"记录处理日志失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def get_processing_statistics(self, db: Session, task_id: str) -> Dict[str, Any]:
        """
        获取处理统计信息
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            # 获取总体统计
            stats_sql = text("""
                SELECT 
                    COUNT(*) as total_logs,
                    COUNT(CASE WHEN status = 'success' THEN 1 END) as success_logs,
                    COUNT(CASE WHEN status = 'error' THEN 1 END) as error_logs,
                    COUNT(CASE WHEN status = 'warning' THEN 1 END) as warning_logs,
                    AVG(execution_time_ms) as avg_execution_time,
                    MIN(execution_time_ms) as min_execution_time,
                    MAX(execution_time_ms) as max_execution_time
                FROM batch_update_logs 
                WHERE task_id = :task_id
            """)
            
            result = db.execute(stats_sql, {'task_id': task_id}).fetchone()
            
            if not result:
                return {
                    'total_logs': 0,
                    'success_logs': 0,
                    'error_logs': 0,
                    'warning_logs': 0,
                    'success_rate': 0.0,
                    'avg_execution_time': 0.0,
                    'min_execution_time': 0,
                    'max_execution_time': 0
                }
            
            success_rate = 0.0
            if result.total_logs > 0:
                success_rate = (result.success_logs / result.total_logs) * 100
            
            return {
                'total_logs': result.total_logs,
                'success_logs': result.success_logs,
                'error_logs': result.error_logs,
                'warning_logs': result.warning_logs,
                'success_rate': success_rate,
                'avg_execution_time': float(result.avg_execution_time or 0),
                'min_execution_time': result.min_execution_time or 0,
                'max_execution_time': result.max_execution_time or 0
            }
            
        except Exception as e:
            error_msg = f"获取处理统计失败: {str(e)}"
            self.logger.error(error_msg)
            return {}
    
    def get_stage_statistics(self, db: Session, task_id: str) -> Dict[str, Any]:
        """
        获取各阶段统计信息
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 阶段统计信息
        """
        try:
            stage_sql = text("""
                SELECT 
                    stage,
                    COUNT(*) as total_count,
                    COUNT(CASE WHEN status = 'success' THEN 1 END) as success_count,
                    COUNT(CASE WHEN status = 'error' THEN 1 END) as error_count,
                    AVG(execution_time_ms) as avg_time
                FROM batch_update_logs 
                WHERE task_id = :task_id
                GROUP BY stage
                ORDER BY stage
            """)
            
            results = db.execute(stage_sql, {'task_id': task_id}).fetchall()
            
            stage_stats = {}
            for result in results:
                stage_stats[result.stage] = {
                    'total_count': result.total_count,
                    'success_count': result.success_count,
                    'error_count': result.error_count,
                    'success_rate': (result.success_count / result.total_count * 100) if result.total_count > 0 else 0,
                    'avg_time': float(result.avg_time or 0)
                }
            
            return stage_stats
            
        except Exception as e:
            error_msg = f"获取阶段统计失败: {str(e)}"
            self.logger.error(error_msg)
            return {}
    
    def estimate_completion_time(self, db: Session, task_id: str) -> int:
        """
        估算完成时间
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            int: 预计剩余时间（秒）
        """
        try:
            metrics = self.calculate_progress_metrics(db, task_id)
            if not metrics or not metrics.start_time:
                return 0
            
            # 如果已经完成，返回0
            if metrics.processed_stocks >= metrics.total_stocks:
                return 0
            
            # 基于平均处理时间估算
            if metrics.avg_time_per_stock > 0:
                remaining_stocks = metrics.total_stocks - metrics.processed_stocks
                return int(remaining_stocks * metrics.avg_time_per_stock)
            
            return 0
            
        except Exception as e:
            error_msg = f"估算完成时间失败: {str(e)}"
            self.logger.error(error_msg)
            return 0
    
    def get_recent_errors(self, db: Session, task_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取最近的错误记录
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            limit: 限制数量
            
        Returns:
            List[Dict[str, Any]]: 错误记录列表
        """
        try:
            error_sql = text("""
                SELECT stock_code, stage, message, execution_time_ms, created_at
                FROM batch_update_logs 
                WHERE task_id = :task_id AND status = 'error'
                ORDER BY created_at DESC
                LIMIT :limit
            """)
            
            results = db.execute(error_sql, {'task_id': task_id, 'limit': limit}).fetchall()
            
            errors = []
            for result in results:
                errors.append({
                    'stock_code': result.stock_code,
                    'stage': result.stage,
                    'message': result.message,
                    'execution_time_ms': result.execution_time_ms,
                    'created_at': result.created_at.isoformat()
                })
            
            return errors
            
        except Exception as e:
            error_msg = f"获取错误记录失败: {str(e)}"
            self.logger.error(error_msg)
            return []
    
    def format_time_remaining(self, seconds: int) -> str:
        """
        格式化剩余时间显示
        
        Args:
            seconds: 剩余秒数
            
        Returns:
            str: 格式化的时间字符串
        """
        if seconds <= 0:
            return "即将完成"
        
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60
        
        if hours > 0:
            return f"{hours}小时{minutes}分钟"
        elif minutes > 0:
            return f"{minutes}分钟{seconds}秒"
        else:
            return f"{seconds}秒"
    
    def calculate_stage_progress(self, db: Session, task_id: str) -> Dict[str, Dict[str, Any]]:
        """
        计算各阶段进度详情
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Dict[str, Dict[str, Any]]: 各阶段进度详情
        """
        try:
            # 获取任务信息
            task_info = task_manager.get_task_progress(db, task_id)
            if not task_info:
                return {}
            
            total_stocks = task_info['total_stocks']
            processed_stocks = task_info['processed_stocks']
            current_stage = task_info['current_stage']
            
            # 定义四个阶段
            stages = {
                'stock_data_update': {
                    'name': '股票数据更新',
                    'description': '从外部数据源获取数据更新stockdatadetail表',
                    'icon': '📊',
                    'order': 1
                },
                'roc_table_update': {
                    'name': 'ROC表更新',
                    'description': '计算ROC值存入ROC表并动态更新排序',
                    'icon': '📈',
                    'order': 2
                },
                'roe_table_update': {
                    'name': 'ROE表更新',
                    'description': '计算ROE值存入ROE表并动态更新排序',
                    'icon': '📉',
                    'order': 3
                },
                'magic_sort_update': {
                    'name': '神奇排序表更新',
                    'description': '计算神奇得分更新magic_sort表并动态更新排序',
                    'icon': '🎯',
                    'order': 4
                }
            }
            
            stage_progress = {}
            
            for stage_key, stage_info in stages.items():
                # 计算阶段进度
                if stage_key == current_stage:
                    # 当前阶段：根据已处理股票数计算进度
                    progress_percentage = (processed_stocks / total_stocks * 100) if total_stocks > 0 else 0
                    status = 'active'
                elif self.is_stage_completed(stage_key, current_stage):
                    # 已完成阶段
                    progress_percentage = 100.0
                    status = 'completed'
                else:
                    # 未开始阶段
                    progress_percentage = 0.0
                    status = 'pending'
                
                stage_progress[stage_key] = {
                    'name': stage_info['name'],
                    'description': stage_info['description'],
                    'icon': stage_info['icon'],
                    'order': stage_info['order'],
                    'progress_percentage': round(progress_percentage, 1),
                    'status': status,
                    'processed_stocks': processed_stocks if stage_key == current_stage else (total_stocks if status == 'completed' else 0),
                    'total_stocks': total_stocks
                }
            
            return stage_progress
            
        except Exception as e:
            error_msg = f"计算阶段进度失败: {str(e)}"
            self.logger.error(error_msg)
            return {}
    
    def is_stage_completed(self, stage_key: str, current_stage: str) -> bool:
        """
        判断阶段是否已完成
        
        Args:
            stage_key: 阶段键
            current_stage: 当前阶段
            
        Returns:
            bool: 是否已完成
        """
        stage_order = {
            'stock_data_update': 1,
            'roc_table_update': 2,
            'roe_table_update': 3,
            'magic_sort_update': 4
        }
        
        if stage_key not in stage_order or current_stage not in stage_order:
            return False
        
        return stage_order[stage_key] < stage_order[current_stage]
    
    def determine_active_stage(self, current_stage: str) -> Optional[str]:
        """
        确定当前活跃阶段
        
        Args:
            current_stage: 当前阶段
            
        Returns:
            Optional[str]: 活跃阶段
        """
        if current_stage in ['stock_data_update', 'roc_table_update', 'roe_table_update', 'magic_sort_update']:
            return current_stage
        return None
    
    def get_progress_summary(self, db: Session, task_id: str) -> Dict[str, Any]:
        """
        获取进度摘要信息 - 支持四步骤进度跟踪
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 进度摘要
        """
        try:
            # 首先尝试获取四阶段进度信息
            from app.services.batch_processing import four_stage_progress_tracker
            
            four_stage_progress = four_stage_progress_tracker.get_progress_summary(db, task_id)
            if four_stage_progress:
                # 返回四阶段进度信息
                return {
                    'task_id': task_id,
                    'progress_percentage': four_stage_progress['overall_progress_percentage'],
                    'processed_stocks': four_stage_progress['total_processed_stocks'],
                    'total_stocks': four_stage_progress['total_stocks'],
                    'current_stage': four_stage_progress['current_active_stage'] or 'completed',
                    'current_stock': '',  # 四阶段模式下不显示单个股票
                    'estimated_time_remaining': four_stage_progress['estimated_total_time_remaining'],
                    'formatted_time_remaining': four_stage_progress['formatted_time_remaining'],
                    'success_rate': round((four_stage_progress['total_success_count'] / four_stage_progress['total_stocks'] * 100) if four_stage_progress['total_stocks'] > 0 else 0, 2),
                    'success_count': four_stage_progress['total_success_count'],
                    'error_count': four_stage_progress['total_error_count'],
                    'processing_stats': {
                        'total_logs': four_stage_progress['total_processed_stocks'],
                        'success_logs': four_stage_progress['total_success_count'],
                        'error_logs': four_stage_progress['total_error_count'],
                        'warning_logs': 0,
                        'success_rate': round((four_stage_progress['total_success_count'] / four_stage_progress['total_stocks'] * 100) if four_stage_progress['total_stocks'] > 0 else 0, 2),
                        'avg_execution_time': 0.0,
                        'min_execution_time': 0,
                        'max_execution_time': 0
                    },
                    'stage_stats': {},  # 四阶段模式下使用stage_progress
                    'recent_errors': [],  # 四阶段模式下暂不显示错误详情
                    'last_update_time': four_stage_progress['last_update_time'],
                    # 四阶段进度信息
                    'stage_progress': four_stage_progress['stage_progress'],
                    'active_stage': four_stage_progress['current_active_stage'],
                    # 四阶段模式标识
                    'is_four_stage_mode': True
                }
            
            # 回退到传统模式
            metrics = self.calculate_progress_metrics(db, task_id)
            if not metrics:
                return {}
            
            processing_stats = self.get_processing_statistics(db, task_id)
            stage_stats = self.get_stage_statistics(db, task_id)
            recent_errors = self.get_recent_errors(db, task_id, 5)
            
            return {
                'task_id': task_id,
                'progress_percentage': round(metrics.progress_percentage, 2),
                'processed_stocks': metrics.processed_stocks,
                'total_stocks': metrics.total_stocks,
                'current_stage': metrics.current_stage,
                'current_stock': metrics.current_stock,
                'estimated_time_remaining': metrics.estimated_time_remaining,
                'formatted_time_remaining': self.format_time_remaining(metrics.estimated_time_remaining),
                'success_rate': round(metrics.success_rate, 2),
                'success_count': metrics.success_count,
                'error_count': metrics.error_count,
                'processing_stats': processing_stats,
                'stage_stats': stage_stats,
                'recent_errors': recent_errors,
                'last_update_time': metrics.last_update_time.isoformat(),
                # 传统模式进度信息
                'stage_progress': metrics.stage_progress or {},
                'active_stage': metrics.active_stage,
                # 传统模式标识
                'is_four_stage_mode': False
            }
            
        except Exception as e:
            error_msg = f"获取进度摘要失败: {str(e)}"
            self.logger.error(error_msg)
            return {}


# 创建全局进度跟踪器实例
progress_tracker = ProgressTracker()
