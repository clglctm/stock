"""
调度管理器
==========

功能特性：
1. 基于APScheduler的任务调度
2. 动态任务注册和取消
3. 配置热加载
4. 任务状态追踪

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from typing import Dict, Any, Callable, Optional
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

logger = logging.getLogger(__name__)


class SchedulerManager:
    """调度管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.scheduler = None
        self.job_states = {}  # 任务状态追踪
        self._init_scheduler()
        self._setup_event_listeners()
    
    def _init_scheduler(self):
        """初始化调度器"""
        jobstores = {
            'default': MemoryJobStore()
        }
        
        executors = {
            'default': ThreadPoolExecutor(5)
        }
        
        job_defaults = {
            'coalesce': True,  # 合并执行
            'max_instances': 3,  # 最大并发实例
            'misfire_grace_time': 3600  # 错过执行后的宽限时间
        }
        
        self.scheduler = BackgroundScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults,
            timezone='Asia/Shanghai'
        )
    
    def _setup_event_listeners(self):
        """设置事件监听器"""
        self.scheduler.add_listener(
            self._on_job_executed,
            EVENT_JOB_EXECUTED
        )
        self.scheduler.add_listener(
            self._on_job_error,
            EVENT_JOB_ERROR
        )
    
    def _on_job_executed(self, event):
        """任务执行成功事件"""
        job_id = event.job_id
        self.job_states[job_id] = {
            'status': 'success',
            'last_execution': datetime.now(),
            'execution_count': self.job_states.get(job_id, {}).get('execution_count', 0) + 1
        }
        self.logger.info(f"任务执行成功: {job_id}")
    
    def _on_job_error(self, event):
        """任务执行错误事件"""
        job_id = event.job_id
        exception = event.exception
        self.job_states[job_id] = {
            'status': 'error',
            'last_execution': datetime.now(),
            'error': str(exception),
            'execution_count': self.job_states.get(job_id, {}).get('execution_count', 0),
            'error_count': self.job_states.get(job_id, {}).get('error_count', 0) + 1
        }
        self.logger.error(f"任务执行失败: {job_id}, 错误: {exception}")
    
    def start(self):
        """启动调度器"""
        if not self.scheduler.running:
            self.scheduler.start()
            self.logger.info("调度器已启动")
    
    def stop(self):
        """停止调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            self.logger.info("调度器已停止")
    
    def add_interval_job(
        self,
        func: Callable,
        job_id: str,
        hours: int = 1,
        minutes: int = 0,
        **kwargs
    ) -> bool:
        """
        添加定时任务（按间隔）
        
        Args:
            func: 执行的函数
            job_id: 任务ID
            hours: 间隔小时数
            minutes: 间隔分钟数
            **kwargs: 其他参数
        
        Returns:
            是否成功添加
        """
        try:
            if self.has_job(job_id):
                self.remove_job(job_id)
            
            trigger = IntervalTrigger(hours=hours, minutes=minutes)
            self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=job_id,
                replace_existing=True,
                **kwargs
            )
            
            self.job_states[job_id] = {
                'status': 'pending',
                'created_at': datetime.now(),
                'trigger_type': 'interval',
                'interval_hours': hours,
                'interval_minutes': minutes
            }
            
            self.logger.info(f"已添加定时任务: {job_id}, 间隔: {hours}小时{minutes}分钟")
            return True
            
        except Exception as e:
            self.logger.error(f"添加定时任务失败: {job_id}, 错误: {e}")
            return False
    
    def add_cron_job(
        self,
        func: Callable,
        job_id: str,
        hour: str = '*',
        minute: str = '0',
        day_of_week: str = '*',
        **kwargs
    ) -> bool:
        """
        添加定时任务（按Cron表达式）
        
        Args:
            func: 执行的函数
            job_id: 任务ID
            hour: 小时 (0-23)
            minute: 分钟 (0-59)
            day_of_week: 星期几 (0-6, 0=Monday)
            **kwargs: 其他参数
        
        Returns:
            是否成功添加
        """
        try:
            if self.has_job(job_id):
                self.remove_job(job_id)
            
            trigger = CronTrigger(
                hour=hour,
                minute=minute,
                day_of_week=day_of_week
            )
            
            self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=job_id,
                replace_existing=True,
                **kwargs
            )
            
            self.job_states[job_id] = {
                'status': 'pending',
                'created_at': datetime.now(),
                'trigger_type': 'cron',
                'cron_hour': hour,
                'cron_minute': minute,
                'cron_day_of_week': day_of_week
            }
            
            self.logger.info(f"已添加Cron任务: {job_id}, Cron: {hour}:{minute} (星期{day_of_week})")
            return True
            
        except Exception as e:
            self.logger.error(f"添加Cron任务失败: {job_id}, 错误: {e}")
            return False
    
    def remove_job(self, job_id: str) -> bool:
        """
        移除任务
        
        Args:
            job_id: 任务ID
        
        Returns:
            是否成功移除
        """
        try:
            if self.has_job(job_id):
                self.scheduler.remove_job(job_id)
                self.job_states.pop(job_id, None)
                self.logger.info(f"已移除任务: {job_id}")
                return True
            else:
                self.logger.warning(f"任务不存在: {job_id}")
                return False
        except Exception as e:
            self.logger.error(f"移除任务失败: {job_id}, 错误: {e}")
            return False
    
    def has_job(self, job_id: str) -> bool:
        """检查任务是否存在"""
        return self.scheduler.get_job(job_id) is not None
    
    def get_job_state(self, job_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        return self.job_states.get(job_id)
    
    def get_all_jobs(self) -> Dict[str, Any]:
        """获取所有任务"""
        jobs = {}
        for job in self.scheduler.get_jobs():
            job_id = job.id
            state = self.job_states.get(job_id, {})
            jobs[job_id] = {
                'id': job_id,
                'name': job.name,
                'next_run_time': job.next_run_time.isoformat() if job.next_run_time else None,
                'trigger': str(job.trigger),
                'state': state
            }
        return jobs
    
    def pause_job(self, job_id: str) -> bool:
        """暂停任务"""
        try:
            if self.has_job(job_id):
                self.scheduler.pause_job(job_id)
                self.logger.info(f"已暂停任务: {job_id}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"暂停任务失败: {job_id}, 错误: {e}")
            return False
    
    def resume_job(self, job_id: str) -> bool:
        """恢复任务"""
        try:
            if self.has_job(job_id):
                self.scheduler.resume_job(job_id)
                self.logger.info(f"已恢复任务: {job_id}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"恢复任务失败: {job_id}, 错误: {e}")
            return False
    
    def get_scheduler_state(self) -> Dict[str, Any]:
        """获取调度器状态"""
        return {
            'running': self.scheduler.running,
            'jobs_count': len(self.scheduler.get_jobs()),
            'active_jobs': [j.id for j in self.scheduler.get_jobs()],
            'job_states': self.job_states
        }


# 创建全局实例
scheduler_manager = SchedulerManager()
