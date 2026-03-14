"""
增强配置管理器
==============

基于原有ConfigManager的增强版本，支持事件通知和缓存机制
"""
import logging
import json
import os
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
from pathlib import Path

from app.core.config_manager import ConfigManager
from app.core.config import settings
from app.core.event_bus import event_bus
from app.core.config_events import (
    config_event_factory, 
    ConfigChangeType, 
    ConfigEventValidator
)

logger = logging.getLogger(__name__)

class EnhancedConfigManager(ConfigManager):
    """增强配置管理器"""
    
    def __init__(self):
        super().__init__()
        self._config_cache: Dict[str, Any] = {}
        self._cache_ttl: Dict[str, datetime] = {}
        self._default_cache_ttl = timedelta(minutes=5)
        self._change_listeners: Dict[str, List[Callable]] = {}
        self._config_history: List[Dict[str, Any]] = []
        self._max_history = 50
        
        logger.info("增强配置管理器初始化完成")
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """获取配置（带缓存）"""
        # 检查缓存
        if self._is_cache_valid(key):
            logger.debug(f"从缓存获取配置: {key}")
            return self._config_cache.get(key, default)
        
        # 从父类获取配置
        value = super().get_config(key, default)
        
        # 更新缓存
        self._update_cache(key, value)
        
        return value
    
    def set_config(self, key: str, value: Any) -> None:
        """设置配置（带事件通知）"""
        old_value = self.get_config(key)
        
        # 调用父类方法
        super().set_config(key, value)
        
        # 更新缓存
        self._update_cache(key, value)
        
        # 创建变更事件
        event = config_event_factory.create_config_change_event(
            config_type=self._get_config_type(key),
            key=key,
            old_value=old_value,
            new_value=value,
            change_type=ConfigChangeType.UPDATE,
            source="api"
        )
        
        # 验证事件
        if ConfigEventValidator.validate_config_change_event(event):
            # 发布事件
            event_bus.publish("config_changed", event.to_dict())
            
            # 记录历史
            self._add_to_history(event.to_dict())
            
            # 通知监听者
            self._notify_listeners(key, old_value, value)
            
            logger.info(f"配置已更新: {key}, 事件已发布")
        else:
            logger.error(f"配置变更事件验证失败: {key}")
    
    def update_configs(self, configs: Dict[str, Any]) -> None:
        """批量更新配置（带事件通知）"""
        changes = []
        
        for key, value in configs.items():
            old_value = self.get_config(key)
            changes.append({
                'key': key,
                'old_value': old_value,
                'new_value': value,
                'config_type': self._get_config_type(key)
            })
        
        # 调用父类方法
        super().update_configs(configs)
        
        # 更新缓存
        for key, value in configs.items():
            self._update_cache(key, value)
        
        # 创建批量变更事件
        batch_event = {
            'event_type': 'config_batch_changed',
            'changes': changes,
            'timestamp': datetime.now().isoformat(),
            'source': 'api'
        }
        
        # 发布批量事件
        event_bus.publish("config_batch_changed", batch_event)
        
        # 记录历史
        self._add_to_history(batch_event)
        
        # 通知监听者
        for change in changes:
            self._notify_listeners(change['key'], change['old_value'], change['new_value'])
        
        logger.info(f"批量配置已更新: {len(configs)} 项")
    
    def subscribe_to_changes(self, config_type: str, callback: Callable) -> str:
        """订阅配置变更
        
        Args:
            config_type: 配置类型（ai, database, system等）
            callback: 回调函数，接收 (key, old_value, new_value) 参数
            
        Returns:
            str: 订阅ID
        """
        if config_type not in self._change_listeners:
            self._change_listeners[config_type] = []
        
        subscription_id = event_bus.subscribe(f"config_changed", callback)
        self._change_listeners[config_type].append({
            'id': subscription_id,
            'callback': callback,
            'created_at': datetime.now().isoformat()
        })
        
        logger.info(f"配置变更订阅已创建: {config_type}, 订阅ID: {subscription_id}")
        return subscription_id
    
    def unsubscribe_from_changes(self, subscription_id: str) -> bool:
        """取消配置变更订阅"""
        success = event_bus.unsubscribe(subscription_id)
        
        if success:
            # 从监听者列表中移除
            for config_type, listeners in self._change_listeners.items():
                self._change_listeners[config_type] = [
                    listener for listener in listeners 
                    if listener['id'] != subscription_id
                ]
            
            logger.info(f"配置变更订阅已取消: {subscription_id}")
        else:
            logger.warning(f"取消订阅失败: {subscription_id}")
        
        return success
    
    def get_config_with_cache(self, key: str, default: Any = None, ttl_minutes: int = 5) -> Any:
        """获取配置（指定缓存TTL）"""
        # 设置自定义TTL
        custom_ttl = timedelta(minutes=ttl_minutes)
        
        # 检查缓存
        if self._is_cache_valid(key, custom_ttl):
            logger.debug(f"从缓存获取配置: {key}")
            return self._config_cache.get(key, default)
        
        # 从父类获取配置
        value = super().get_config(key, default)
        
        # 更新缓存（使用自定义TTL）
        self._update_cache(key, value, custom_ttl)
        
        return value
    
    def invalidate_cache(self, key: Optional[str] = None) -> None:
        """使缓存失效"""
        if key is None:
            # 清除所有缓存
            self._config_cache.clear()
            self._cache_ttl.clear()
            logger.info("所有配置缓存已清除")
        else:
            # 清除指定键的缓存
            if key in self._config_cache:
                del self._config_cache[key]
            if key in self._cache_ttl:
                del self._cache_ttl[key]
            logger.info(f"配置缓存已清除: {key}")
    
    def get_config_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取配置变更历史"""
        return self._config_history[-limit:] if limit > 0 else self._config_history.copy()
    
    def reload_config(self) -> None:
        """重新加载配置（带事件通知）"""
        try:
            # 调用父类方法
            super().reload_config()
            
            # 清除缓存
            self.invalidate_cache()
            
            # 创建重载事件
            reload_event = {
                'event_type': 'config_reloaded',
                'timestamp': datetime.now().isoformat(),
                'source': 'system'
            }
            
            # 发布事件
            event_bus.publish("config_reloaded", reload_event)
            
            # 记录历史
            self._add_to_history(reload_event)
            
            logger.info("配置重新加载完成，事件已发布")
            
        except Exception as e:
            logger.error(f"配置重新加载失败: {e}")
            
            # 创建错误事件
            error_event = config_event_factory.create_config_error_event(
                config_type="system",
                error_type="reload_failed",
                error_message=str(e),
                recoverable=True
            )
            
            # 发布错误事件
            event_bus.publish("config_error", error_event.to_dict())
            
            raise
    
    def get_ai_config(self) -> Dict[str, Any]:
        """获取AI配置（带缓存）"""
        cache_key = "ai_config"
        
        # 检查缓存
        if self._is_cache_valid(cache_key):
            logger.debug("从缓存获取AI配置")
            return self._config_cache.get(cache_key, {})
        
        # 获取AI配置
        ai_config = {
            'DEEPSEEK_API_KEY': self.get_config('DEEPSEEK_API_KEY', settings.DEEPSEEK_API_KEY),
            'DEEPSEEK_API_URL': self.get_config('DEEPSEEK_API_URL', settings.DEEPSEEK_API_URL),
            'DEEPSEEK_MODEL': self.get_config('DEEPSEEK_MODEL', settings.DEEPSEEK_MODEL),
            'QWEN_API_KEY': self.get_config('QWEN_API_KEY', settings.QWEN_API_KEY),
            'QWEN_API_URL': self.get_config('QWEN_API_URL', settings.QWEN_API_URL),
            'QWEN_MODEL': self.get_config('QWEN_MODEL', settings.QWEN_MODEL),
            'SELECTED_MODEL': self.get_config('SELECTED_MODEL', 'deepseek'),
        }
        
        # 更新缓存
        self._update_cache(cache_key, ai_config)
        
        return ai_config
    
    def get_stats(self) -> Dict[str, Any]:
        """获取配置管理器统计信息"""
        return {
            'cache_size': len(self._config_cache),
            'history_size': len(self._config_history),
            'listeners_count': sum(len(listeners) for listeners in self._change_listeners.values()),
            'listeners_by_type': {
                config_type: len(listeners) 
                for config_type, listeners in self._change_listeners.items()
            },
            'event_bus_stats': event_bus.get_stats()
        }
    
    def _is_cache_valid(self, key: str, ttl: Optional[timedelta] = None) -> bool:
        """检查缓存是否有效"""
        if key not in self._config_cache:
            return False
        
        if key not in self._cache_ttl:
            return False
        
        cache_time = self._cache_ttl[key]
        effective_ttl = ttl or self._default_cache_ttl
        
        return datetime.now() < cache_time + effective_ttl
    
    def _update_cache(self, key: str, value: Any, ttl: Optional[timedelta] = None) -> None:
        """更新缓存"""
        self._config_cache[key] = value
        self._cache_ttl[key] = datetime.now()
        
        if ttl:
            # 如果指定了TTL，更新默认TTL
            self._default_cache_ttl = ttl
    
    def _get_config_type(self, key: str) -> str:
        """根据键名推断配置类型"""
        if key.startswith('DEEPSEEK_') or key.startswith('QWEN_') or key == 'SELECTED_MODEL':
            return 'ai'
        elif key.startswith('DATABASE_') or key == 'DATABASE_URL':
            return 'database'
        elif key in ['ENVIRONMENT', 'DEBUG', 'LOG_LEVEL', 'API_REQUEST_TIMEOUT', 'CACHE_TTL']:
            return 'system'
        else:
            return 'other'
    
    def _notify_listeners(self, key: str, old_value: Any, new_value: Any) -> None:
        """通知监听者"""
        config_type = self._get_config_type(key)
        
        if config_type in self._change_listeners:
            for listener in self._change_listeners[config_type]:
                try:
                    listener['callback'](key, old_value, new_value)
                except Exception as e:
                    logger.error(f"监听者回调执行失败: {listener['id']}, 错误: {e}")
    
    def _add_to_history(self, event: Dict[str, Any]) -> None:
        """添加到历史记录"""
        self._config_history.append(event)
        if len(self._config_history) > self._max_history:
            self._config_history.pop(0)

# 全局增强配置管理器实例
enhanced_config_manager = EnhancedConfigManager()
