"""
四阶段进度跟踪器
================

专门跟踪四阶段批量更新任务的进度，提供：
1. 四阶段独立进度跟踪
2. 统一的进度聚合接口
3. 实时进度推送支持
4. 详细的进度统计信息

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

import logging
import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class StageProgress:
    """单个阶段的进度信息"""
    stage_name: str
    stage_key: str
    description: str
    icon: str
    order: int
    status: str  # pending, active, completed, error
    progress_percentage: float
    processed_stocks: int
    total_stocks: int
    success_count: int
    error_count: int
    data_records_count: int
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    current_stock: Optional[str]
    estimated_time_remaining: int
    error_message: Optional[str] = None
    recent_errors: Optional[List[Dict[str, Any]]] = None


@dataclass
class FourStageProgress:
    """四阶段总体进度信息"""
    task_id: str
    total_stocks: int
    overall_progress_percentage: float
    current_active_stage: Optional[str]
    stages: Dict[str, StageProgress]
    start_time: datetime
    last_update_time: datetime
    estimated_total_time_remaining: int


class FourStageProgressTracker:
    """四阶段进度跟踪器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("四阶段进度跟踪器初始化完成")
        
        # 定义四个阶段
        self.stages_config = {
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
    
    def initialize_task_progress(self, db: Session, task_id: str, 
                               total_stocks: int) -> bool:
        """
        初始化任务进度跟踪
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            total_stocks: 总股票数量
            
        Returns:
            bool: 是否初始化成功
        """
        try:
            # 删除现有的进度记录（如果存在）
            delete_sql = text("DELETE FROM four_stage_progress WHERE task_id = :task_id")
            db.execute(delete_sql, {'task_id': task_id})
            
            # 初始化四个阶段的进度记录
            current_time = datetime.now()
            
            for stage_key, stage_config in self.stages_config.items():
                insert_sql = text("""
                    INSERT INTO four_stage_progress 
                    (task_id, stage_key, stage_name, description, icon, stage_order, 
                     status, progress_percentage, processed_stocks, total_stocks, 
                     success_count, error_count, data_records_count, start_time, last_update_time)
                    VALUES 
                    (:task_id, :stage_key, :stage_name, :description, :icon, :stage_order,
                     'pending', 0.0, 0, :total_stocks, 0, 0, 0, NULL, :last_update_time)
                """)
                
                db.execute(insert_sql, {
                    'task_id': task_id,
                    'stage_key': stage_key,
                    'stage_name': stage_config['name'],
                    'description': stage_config['description'],
                    'icon': stage_config['icon'],
                    'stage_order': stage_config['order'],
                    'total_stocks': total_stocks,
                    'last_update_time': current_time
                })
            
            db.commit()
            
            self.logger.info(f"任务 {task_id} 的四阶段进度跟踪初始化完成")
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"初始化任务进度跟踪失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def update_stage_progress(self, db: Session, task_id: str, stage_key: str,
                            status: str = None, progress_percentage: float = None,
                            processed_stocks: int = None, success_count: int = None,
                            error_count: int = None, data_records_count: int = None,
                            current_stock: str = None, error_message: str = None, 
                            recent_errors: List[Dict[str, Any]] = None) -> bool:
        """
        更新阶段进度
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stage_key: 阶段键
            status: 阶段状态
            progress_percentage: 进度百分比
            processed_stocks: 已处理股票数
            success_count: 成功数量
            error_count: 失败数量
            data_records_count: 数据条数
            current_stock: 当前处理的股票
            error_message: 错误信息
            recent_errors: 最近的错误列表
            
        Returns:
            bool: 是否更新成功
        """
        try:
            update_fields = []
            update_values = {'task_id': task_id, 'stage_key': stage_key}
            
            if status is not None:
                update_fields.append("status = :status")
                update_values['status'] = status
                
                # 如果状态变为active，记录开始时间
                if status == 'active':
                    update_fields.append("start_time = :start_time")
                    update_values['start_time'] = datetime.now()
                
                # 如果状态变为completed或error，记录结束时间
                if status in ['completed', 'error']:
                    update_fields.append("end_time = :end_time")
                    update_values['end_time'] = datetime.now()
            
            if progress_percentage is not None:
                update_fields.append("progress_percentage = :progress_percentage")
                update_values['progress_percentage'] = progress_percentage
            
            if processed_stocks is not None:
                update_fields.append("processed_stocks = :processed_stocks")
                update_values['processed_stocks'] = processed_stocks
            
            if success_count is not None:
                update_fields.append("success_count = :success_count")
                update_values['success_count'] = success_count
            
            if error_count is not None:
                update_fields.append("error_count = :error_count")
                update_values['error_count'] = error_count
            
            if data_records_count is not None:
                update_fields.append("data_records_count = :data_records_count")
                update_values['data_records_count'] = data_records_count
            
            if current_stock is not None:
                update_fields.append("current_stock = :current_stock")
                update_values['current_stock'] = current_stock
            
            if error_message is not None:
                update_fields.append("error_message = :error_message")
                update_values['error_message'] = error_message
            
            if recent_errors is not None:
                import json
                update_fields.append("recent_errors = :recent_errors")
                update_values['recent_errors'] = json.dumps(recent_errors, ensure_ascii=False)
            
            # 总是更新最后更新时间
            update_fields.append("last_update_time = :last_update_time")
            update_values['last_update_time'] = datetime.now()
            
            if update_fields:
                update_sql = text(f"""
                    UPDATE four_stage_progress 
                    SET {', '.join(update_fields)}
                    WHERE task_id = :task_id AND stage_key = :stage_key
                """)
                
                db.execute(update_sql, update_values)
                db.commit()
                
                self.logger.debug(f"任务 {task_id} 阶段 {stage_key} 进度已更新")
                return True
            
            return False
            
        except Exception as e:
            db.rollback()
            error_msg = f"更新阶段进度失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def get_task_progress(self, db: Session, task_id: str) -> Optional[FourStageProgress]:
        """
        获取任务的四阶段进度
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Optional[FourStageProgress]: 四阶段进度信息
        """
        try:
            # 获取所有阶段的进度信息
            query_sql = text("""
                SELECT stage_key, stage_name, description, icon, stage_order,
                       status, progress_percentage, processed_stocks, total_stocks,
                       success_count, error_count, data_records_count, start_time, end_time, 
                       current_stock, error_message, recent_errors, last_update_time
                FROM four_stage_progress 
                WHERE task_id = :task_id
                ORDER BY stage_order
            """)
            
            results = db.execute(query_sql, {'task_id': task_id}).fetchall()
            
            if not results:
                return None
            
            # 构建阶段进度信息
            stages = {}
            total_stocks = 0
            current_active_stage = None
            overall_progress = 0.0
            start_time = None
            last_update_time = None
            
            for result in results:
                if total_stocks == 0:
                    total_stocks = result.total_stocks
                
                if start_time is None:
                    start_time = result.last_update_time
                
                if last_update_time is None or result.last_update_time > last_update_time:
                    last_update_time = result.last_update_time
                
                if result.status == 'active':
                    current_active_stage = result.stage_key
                
                # 解析recent_errors JSON
                recent_errors = None
                if result.recent_errors:
                    try:
                        import json
                        recent_errors = json.loads(result.recent_errors)
                    except (json.JSONDecodeError, TypeError):
                        recent_errors = None
                
                stage_progress = StageProgress(
                    stage_name=result.stage_name,
                    stage_key=result.stage_key,
                    description=result.description,
                    icon=result.icon,
                    order=result.stage_order,
                    status=result.status,
                    progress_percentage=result.progress_percentage,
                    processed_stocks=result.processed_stocks,
                    total_stocks=result.total_stocks,
                    success_count=result.success_count,
                    error_count=result.error_count,
                    data_records_count=result.data_records_count,
                    start_time=result.start_time,
                    end_time=result.end_time,
                    current_stock=result.current_stock,
                    estimated_time_remaining=0,  # 稍后计算
                    error_message=result.error_message,
                    recent_errors=recent_errors
                )
                
                stages[result.stage_key] = stage_progress
                overall_progress += float(result.progress_percentage)
            
            # 计算总体进度（四个阶段的平均值）
            if stages:
                overall_progress = float(overall_progress) / len(stages)
            
            # 计算预计剩余时间
            estimated_total_time_remaining = self._calculate_estimated_time_remaining(
                stages, current_active_stage, start_time
            )
            
            return FourStageProgress(
                task_id=task_id,
                total_stocks=total_stocks,
                overall_progress_percentage=overall_progress,
                current_active_stage=current_active_stage,
                stages=stages,
                start_time=start_time,
                last_update_time=last_update_time,
                estimated_total_time_remaining=estimated_total_time_remaining
            )
            
        except Exception as e:
            error_msg = f"获取任务进度失败: {str(e)}"
            self.logger.error(error_msg)
            return None
    
    def _calculate_estimated_time_remaining(self, stages: Dict[str, StageProgress],
                                          current_active_stage: Optional[str],
                                          start_time: Optional[datetime]) -> int:
        """
        计算预计剩余时间
        
        Args:
            stages: 阶段进度信息
            current_active_stage: 当前活跃阶段
            start_time: 开始时间
            
        Returns:
            int: 预计剩余时间（秒）
        """
        try:
            if not start_time or not current_active_stage:
                return 0
            
            current_time = datetime.now()
            # 确保时间对象都是naive或aware
            if start_time.tzinfo is None:
                start_time = start_time.replace(tzinfo=None)
            if current_time.tzinfo is not None:
                current_time = current_time.replace(tzinfo=None)
            elapsed_time = (current_time - start_time).total_seconds()
            
            # 获取当前活跃阶段的进度
            active_stage = stages.get(current_active_stage)
            if not active_stage or active_stage.progress_percentage <= 0:
                return 0
            
            # 计算当前阶段的预计剩余时间
            stage_remaining_time = (elapsed_time / active_stage.progress_percentage * 100) - elapsed_time
            
            # 计算后续阶段的预计时间（基于当前阶段的速度）
            remaining_stages = 0
            for stage_key, stage in stages.items():
                if stage.order > active_stage.order and stage.status != 'completed':
                    remaining_stages += 1
            
            # 估算后续阶段的总时间（基于当前阶段时间）
            future_stages_time = stage_remaining_time * remaining_stages
            
            total_remaining_time = stage_remaining_time + future_stages_time
            
            return max(0, int(total_remaining_time))
            
        except Exception as e:
            self.logger.error(f"计算预计剩余时间失败: {str(e)}")
            return 0
    
    def cleanup_task_progress(self, db: Session, task_id: str) -> bool:
        """
        清理任务进度记录
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            bool: 是否清理成功
        """
        try:
            delete_sql = text("DELETE FROM four_stage_progress WHERE task_id = :task_id")
            db.execute(delete_sql, {'task_id': task_id})
            db.commit()
            
            self.logger.info(f"任务 {task_id} 的进度记录已清理")
            return True
            
        except Exception as e:
            db.rollback()
            error_msg = f"清理任务进度记录失败: {str(e)}"
            self.logger.error(error_msg)
            return False
    
    def get_progress_summary(self, db: Session, task_id: str) -> Dict[str, Any]:
        """
        获取进度摘要信息（用于API响应）
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 进度摘要信息
        """
        try:
            progress = self.get_task_progress(db, task_id)
            if not progress:
                return {}
            
            # 构建阶段进度信息
            stage_progress = {}
            for stage_key, stage in progress.stages.items():
                stage_progress[stage_key] = {
                    'name': stage.stage_name,
                    'description': stage.description,
                    'icon': stage.icon,
                    'order': stage.order,
                    'progress_percentage': stage.progress_percentage,
                    'status': stage.status,
                    'processed_stocks': stage.processed_stocks,
                    'total_stocks': stage.total_stocks,
                    'success_count': stage.success_count,
                    'error_count': stage.error_count,
                    'data_records_count': stage.data_records_count,
                    'current_stock': stage.current_stock,
                    'estimated_time_remaining': stage.estimated_time_remaining,
                    'error_message': stage.error_message,
                    'recent_errors': stage.recent_errors
                }
            
            # 计算总体统计
            total_processed = sum(stage.processed_stocks for stage in progress.stages.values())
            total_success = sum(stage.success_count for stage in progress.stages.values())
            total_error = sum(stage.error_count for stage in progress.stages.values())
            total_data_records = sum(stage.data_records_count for stage in progress.stages.values())
            
            return {
                'task_id': task_id,
                'overall_progress_percentage': progress.overall_progress_percentage,
                'total_stocks': progress.total_stocks,
                'total_processed_stocks': total_processed,
                'total_success_count': total_success,
                'total_error_count': total_error,
                'total_data_records_count': total_data_records,
                'current_active_stage': progress.current_active_stage,
                'estimated_total_time_remaining': progress.estimated_total_time_remaining,
                'formatted_time_remaining': self._format_time_remaining(progress.estimated_total_time_remaining),
                'stage_progress': stage_progress,
                'start_time': progress.start_time.isoformat() if progress.start_time else None,
                'last_update_time': progress.last_update_time.isoformat() if progress.last_update_time else None
            }
            
        except Exception as e:
            error_msg = f"获取进度摘要失败: {str(e)}"
            self.logger.error(error_msg)
            return {}
    
    def _format_time_remaining(self, seconds: int) -> str:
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


# 创建全局进度跟踪器实例
four_stage_progress_tracker = FourStageProgressTracker()
