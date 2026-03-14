"""
AI智能选股定时任务
=================

自动生成AI智能选股推荐的后台任务

作者: 股票分析大师团队
版本: v2.0
创建时间: 2025-01-15
"""

import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.services.ai_stock_selection_service import ai_stock_selection_service

logger = logging.getLogger(__name__)

class AIStockSelectionScheduler:
    """AI智能选股定时任务调度器"""
    
    def __init__(self):
        self.is_running = False
        self.task_interval = 3600  # 1小时执行一次
        self.last_run_time = None
        
    async def start_scheduler(self):
        """启动定时任务调度器"""
        if self.is_running:
            logger.warning("AI智能选股定时任务已在运行中")
            return
        
        self.is_running = True
        logger.info("启动AI智能选股定时任务调度器")
        
        try:
            while self.is_running:
                await self._run_generation_task()
                await asyncio.sleep(self.task_interval)
        except Exception as e:
            logger.error(f"AI智能选股定时任务异常: {e}")
        finally:
            self.is_running = False
    
    async def stop_scheduler(self):
        """停止定时任务调度器"""
        self.is_running = False
        logger.info("停止AI智能选股定时任务调度器")
    
    async def _run_generation_task(self):
        """执行AI推荐生成任务"""
        try:
            logger.info("开始执行AI智能选股推荐生成任务")
            
            # 检查是否需要生成新的推荐
            if not await self._should_generate_new_recommendation():
                logger.info("跳过AI推荐生成，已有最新推荐")
                return
            
            # 生成新的AI推荐
            db = SessionLocal()
            try:
                result = await ai_stock_selection_service.generate_ai_recommendation(db)
                
                if result["success"]:
                    logger.info(f"AI智能选股推荐生成成功: {result}")
                    self.last_run_time = datetime.now()
                else:
                    logger.error(f"AI智能选股推荐生成失败: {result['error']}")
                    
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"执行AI推荐生成任务失败: {e}")
    
    async def _should_generate_new_recommendation(self) -> bool:
        """检查是否需要生成新的推荐"""
        try:
            db = SessionLocal()
            try:
                # 检查是否有最近1小时内的成功推荐
                one_hour_ago = datetime.now() - timedelta(hours=1)
                
                from app.models.ai_stocks import AIStocks
                recent_recommendation = db.query(AIStocks).filter(
                    AIStocks.status == "completed",
                    AIStocks.created_at >= one_hour_ago
                ).first()
                
                return recent_recommendation is None
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"检查是否需要生成新推荐失败: {e}")
            return True  # 出错时默认生成
    
    async def force_generate_recommendation(self):
        """强制生成新的AI推荐"""
        logger.info("强制生成AI智能选股推荐")
        await self._run_generation_task()

# 全局调度器实例
ai_stock_selection_scheduler = AIStockSelectionScheduler()
