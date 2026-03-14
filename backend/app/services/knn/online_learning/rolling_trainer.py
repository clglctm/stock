"""
滚动窗口训练模块
=================

实现在线学习和模型自动更新：
- 滚动窗口：使用最近N天数据训练
- 定期重训练：每日/每周自动重训练
- 模型缓存：缓存训练好的模型
- 性能监控：跟踪模型性能变化

作者: KNN增强团队
版本: v2.0
创建时间: 2025-10-12
"""

import numpy as np
import logging
import pickle
import hashlib
from typing import Dict, Any, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sklearn.base import BaseEstimator

logger = logging.getLogger(__name__)


class RollingWindowTrainer:
    """滚动窗口训练器"""
    
    def __init__(
        self,
        window_size: int = 200,
        retrain_frequency: str = 'weekly',
        db: Optional[Session] = None
    ):
        """
        初始化滚动窗口训练器
        
        Args:
            window_size: 训练窗口大小（天数）
            retrain_frequency: 重训练频率 'daily', 'weekly', 'monthly'
            db: 数据库会话
        """
        self.window_size = window_size
        self.retrain_frequency = retrain_frequency
        self.db = db
        self.model_cache = {}
        self.performance_history = []
        
        logger.info(f"滚动窗口训练器初始化: window={window_size}, freq={retrain_frequency}")
    
    async def should_retrain(
        self,
        stock_code: str,
        last_train_date: Optional[date] = None
    ) -> bool:
        """
        判断是否需要重训练
        
        Args:
            stock_code: 股票代码
            last_train_date: 上次训练日期
            
        Returns:
            是否需要重训练
        """
        try:
            if last_train_date is None:
                return True
            
            days_since_train = (datetime.now().date() - last_train_date).days
            
            if self.retrain_frequency == 'daily':
                return days_since_train >= 1
            elif self.retrain_frequency == 'weekly':
                return days_since_train >= 7
            elif self.retrain_frequency == 'monthly':
                return days_since_train >= 30
            
            return False
            
        except Exception as e:
            logger.error(f"判断重训练失败: {e}")
            return False
    
    def cache_trained_model(
        self,
        stock_code: str,
        model: BaseEstimator,
        train_date: date,
        model_config: Dict[str, Any]
    ):
        """缓存训练好的模型"""
        try:
            cache_key = f"{stock_code}_{train_date.isoformat()}"
            
            self.model_cache[cache_key] = {
                'model': model,
                'train_date': train_date,
                'config': model_config,
                'cached_at': datetime.now()
            }
            
            logger.debug(f"模型已缓存: {cache_key}")
            
        except Exception as e:
            logger.error(f"缓存模型失败: {e}")
    
    def get_cached_model(
        self,
        stock_code: str,
        max_age_days: int = 7
    ) -> Optional[Dict[str, Any]]:
        """获取缓存的模型"""
        try:
            # 查找最新的缓存
            matching_keys = [
                key for key in self.model_cache.keys()
                if key.startswith(stock_code)
            ]
            
            if not matching_keys:
                return None
            
            # 选择最新的
            latest_key = max(matching_keys)
            cached = self.model_cache[latest_key]
            
            # 检查是否过期
            age_days = (datetime.now().date() - cached['train_date']).days
            if age_days > max_age_days:
                logger.debug(f"缓存模型已过期: {latest_key}, age={age_days}天")
                return None
            
            return cached
            
        except Exception as e:
            logger.error(f"获取缓存模型失败: {e}")
            return None


class ModelUpdater:
    """模型更新器"""
    
    def __init__(self, db: Session):
        """初始化模型更新器"""
        self.db = db
        self.rolling_trainer = RollingWindowTrainer(db=db)
        self.update_queue = []
        
        logger.info("模型更新器初始化完成")
    
    async def schedule_update(
        self,
        stock_code: str,
        priority: int = 0
    ):
        """调度模型更新"""
        self.update_queue.append({
            'stock_code': stock_code,
            'priority': priority,
            'scheduled_at': datetime.now()
        })
        
        logger.info(f"模型更新已调度: {stock_code}, 优先级={priority}")
    
    def get_update_statistics(self) -> Dict:
        """获取更新统计"""
        return {
            'queue_length': len(self.update_queue),
            'performance_history_count': len(self.rolling_trainer.performance_history)
        }

