"""
事件总线系统
============

提供系统内的事件发布和订阅机制，支持配置变更通知
"""
import logging
import asyncio
from typing import Dict, List, Callable, Any, Optional
from datetime import datetime
import uuid

logger = logging.getLogger(__name__)

class EventBus:
    """事件总线"""
    
    def __init__(self):
        self._subscribers: Dict[str, List[Dict[str, Any]]] = {}
        self._event_history: List[Dict[str, Any]] = []
        self._max_history = 100
        logger.info("事件总线初始化完成")
    
    def subscribe(self, event_type: str, callback: Callable, priority: int = 0) -> str:
        """订阅事件
        
        Args:
            event_type: 事件类型
            callback: 回调函数
            priority: 优先级（数字越小优先级越高）
            
        Returns:
            subscription_id: 订阅ID，用于取消订阅
        """
        subscription_id = str(uuid.uuid4())
        
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        
        subscriber_info = {
            'id': subscription_id,
            'callback': callback,
            'priority': priority,
            'created_at': datetime.now().isoformat()
        }
        
        self._subscribers[event_type].append(subscriber_info)
        # 按优先级排序
        self._subscribers[event_type].sort(key=lambda x: x['priority'])
        
        logger.info(f"事件订阅成功: {event_type}, 订阅ID: {subscription_id}")
        return subscription_id
    
    def unsubscribe(self, subscription_id: str) -> bool:
        """取消订阅
        
        Args:
            subscription_id: 订阅ID
            
        Returns:
            bool: 是否成功取消订阅
        """
        for event_type, subscribers in self._subscribers.items():
            for i, subscriber in enumerate(subscribers):
                if subscriber['id'] == subscription_id:
                    del subscribers[i]
                    logger.info(f"事件订阅已取消: {event_type}, 订阅ID: {subscription_id}")
                    return True
        
        logger.warning(f"未找到订阅ID: {subscription_id}")
        return False
    
    def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """发布事件
        
        Args:
            event_type: 事件类型
            data: 事件数据
        """
        event_info = {
            'type': event_type,
            'data': data,
            'timestamp': datetime.now().isoformat(),
            'id': str(uuid.uuid4())
        }
        
        # 记录事件历史
        self._event_history.append(event_info)
        if len(self._event_history) > self._max_history:
            self._event_history.pop(0)
        
        # 通知订阅者
        if event_type in self._subscribers:
            subscribers = self._subscribers[event_type].copy()
            for subscriber in subscribers:
                try:
                    subscriber['callback'](event_info)
                except Exception as e:
                    logger.error(f"事件回调执行失败: {subscriber['id']}, 错误: {e}")
        
        logger.info(f"事件已发布: {event_type}")
    
    async def publish_async(self, event_type: str, data: Dict[str, Any]) -> None:
        """异步发布事件
        
        Args:
            event_type: 事件类型
            data: 事件数据
        """
        event_info = {
            'type': event_type,
            'data': data,
            'timestamp': datetime.now().isoformat(),
            'id': str(uuid.uuid4())
        }
        
        # 记录事件历史
        self._event_history.append(event_info)
        if len(self._event_history) > self._max_history:
            self._event_history.pop(0)
        
        # 异步通知订阅者
        if event_type in self._subscribers:
            subscribers = self._subscribers[event_type].copy()
            tasks = []
            for subscriber in subscribers:
                try:
                    if asyncio.iscoroutinefunction(subscriber['callback']):
                        tasks.append(subscriber['callback'](event_info))
                    else:
                        subscriber['callback'](event_info)
                except Exception as e:
                    logger.error(f"事件回调执行失败: {subscriber['id']}, 错误: {e}")
            
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info(f"异步事件已发布: {event_type}")
    
    def get_subscribers(self, event_type: str) -> List[Dict[str, Any]]:
        """获取指定事件类型的订阅者
        
        Args:
            event_type: 事件类型
            
        Returns:
            List[Dict]: 订阅者列表
        """
        return self._subscribers.get(event_type, []).copy()
    
    def get_event_history(self, event_type: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """获取事件历史
        
        Args:
            event_type: 事件类型过滤（可选）
            limit: 返回数量限制
            
        Returns:
            List[Dict]: 事件历史列表
        """
        history = self._event_history.copy()
        
        if event_type:
            history = [event for event in history if event['type'] == event_type]
        
        return history[-limit:] if limit > 0 else history
    
    def get_stats(self) -> Dict[str, Any]:
        """获取事件总线统计信息
        
        Returns:
            Dict: 统计信息
        """
        total_subscribers = sum(len(subscribers) for subscribers in self._subscribers.values())
        
        return {
            'total_event_types': len(self._subscribers),
            'total_subscribers': total_subscribers,
            'total_events_published': len(self._event_history),
            'event_types': list(self._subscribers.keys()),
            'subscribers_by_type': {
                event_type: len(subscribers) 
                for event_type, subscribers in self._subscribers.items()
            }
        }

# 全局事件总线实例
event_bus = EventBus()
