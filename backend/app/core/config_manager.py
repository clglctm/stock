"""
简化的配置管理器
提供基本的配置管理功能
"""

import os
import json
from typing import Dict, Any, Optional, Callable
from pathlib import Path
import logging

# 延迟导入以避免循环依赖
settings = None
database_manager = None

logger = logging.getLogger(__name__)

# 辅助函数：安全导入依赖
def _get_settings():
    global settings
    if settings is None:
        try:
            from app.core.config import settings as settings_import
            settings = settings_import
        except Exception as e:
            logger.error(f"导入settings失败: {e}")
            # 设置为None以避免无限循环
            settings = None
    return settings

def _get_database_manager():
    global database_manager
    if database_manager is None:
        try:
            from app.core.database_manager import database_manager as database_manager_import
            database_manager = database_manager_import
        except Exception as e:
            logger.error(f"导入database_manager失败: {e}")
            # 设置为None以避免无限循环
            database_manager = None
    return database_manager

class ConfigManager:
    """简化的配置管理器"""
    
    def __init__(self):
        self.config_file = Path("config.json")
        self._runtime_config = {}
        self._change_listeners: Dict[str, List[Callable]] = {}
        self._load_runtime_config()
    
    def _load_runtime_config(self):
        """加载运行时配置"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self._runtime_config = json.load(f)
                logger.info("运行时配置加载成功")
            else:
                logger.info("运行时配置文件不存在，使用默认配置")
        except Exception as e:
            logger.error(f"加载运行时配置失败: {e}")
            self._runtime_config = {}
    
    def _save_runtime_config(self):
        """保存运行时配置到文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._runtime_config, f, indent=2, ensure_ascii=False)
            logger.info("运行时配置保存成功")
        except Exception as e:
            logger.error(f"保存运行时配置失败: {e}")
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return self._runtime_config.get(key, default)
    
    def set_config(self, key: str, value: Any):
        """设置配置值"""
        old_value = self._runtime_config.get(key)
        self._runtime_config[key] = value
        self._save_runtime_config()
        
        # 通知监听者
        self._notify_listeners(key, old_value, value)
        
        logger.info(f"配置已更新: {key}")
    
    def update_configs(self, configs: Dict[str, Any]):
        """批量更新配置"""
        changes = []
        for key, value in configs.items():
            old_value = self._runtime_config.get(key)
            self._runtime_config[key] = value
            changes.append((key, old_value, value))
        
        self._save_runtime_config()
        
        # 通知监听者
        for key, old_value, new_value in changes:
            self._notify_listeners(key, old_value, new_value)
        
        logger.info(f"批量配置已更新: {list(configs.keys())}")
    
    def reload_config(self):
        """重新加载配置"""
        try:
            self._load_runtime_config()
            logger.info("配置重新加载成功")
        except Exception as e:
            logger.error(f"重新加载配置失败: {e}")
            raise
    
    def get_database_url(self) -> str:
        """获取数据库URL - 已废弃，使用 database_manager.get_engine() 代替"""
        # 延迟导入以避免循环依赖
        global settings, database_manager
        if database_manager is None:
            from app.core.database_manager import database_manager as database_manager_import
            database_manager = database_manager_import
        if settings is None:
            from app.core.config import settings as settings_import
            settings = settings_import

        logger.warning("get_database_url() 已废弃，建议直接使用 database_manager.get_engine()")
        engine = database_manager.get_engine()
        return str(engine.url)
    
    def get_ai_config(self) -> Dict[str, Any]:
        """获取AI配置（嵌套结构）"""
        # 延迟导入以避免循环依赖
        global settings
        if settings is None:
            from app.core.config import settings as settings_import
            settings = settings_import

        return {
            'selected_model': self.get_config('SELECTED_MODEL', 'deepseek'),
            'deepseek': {
                'api_key': self.get_config('DEEPSEEK_API_KEY', settings.DEEPSEEK_API_KEY),
                'api_url': self.get_config('DEEPSEEK_API_URL', settings.DEEPSEEK_API_URL),
                'model': self.get_config('DEEPSEEK_MODEL', settings.DEEPSEEK_MODEL)
            },
            'qwen': {
                'api_key': self.get_config('QWEN_API_KEY', settings.QWEN_API_KEY),
                'api_url': self.get_config('QWEN_API_URL', settings.QWEN_API_URL),
                'model': self.get_config('QWEN_MODEL', settings.QWEN_MODEL)
            }
        }
    
    def get_system_config(self) -> Dict[str, Any]:
        """获取系统配置"""
        return {
            'ENVIRONMENT': self.get_config('ENVIRONMENT', 'development'),
            'DEBUG': self.get_config('DEBUG', True),
            'LOG_LEVEL': self.get_config('LOG_LEVEL', 'INFO'),
            'API_REQUEST_TIMEOUT': self.get_config('API_REQUEST_TIMEOUT', settings.API_REQUEST_TIMEOUT),
            'CACHE_TTL': self.get_config('CACHE_TTL', settings.CACHE_TTL),
        }
    
    def get_data_sources_config(self) -> Dict[str, Any]:
        """获取数据源配置"""
        return self.get_config('data_sources', {
            'akshare': {
                'enabled': True,
                'timeout': 30,
                'retry_count': 3,
                'daily_limit': 1000,
                'is_default': True
            },
            'alpha_vantage': {
                'enabled': True,
                'api_key': 'GICZZNIN0MTUU6D6',
                'endpoint': 'https://www.alphavantage.co/query',
                'timeout': 30,
                'rate_limit': 5,
                'retry_count': 3,
                'daily_limit': 500,
                'is_default': False
            }
        })
    
    def update_data_sources_config(self, config: Dict[str, Any]):
        """更新数据源配置"""
        self.set_config('data_sources', config)
        logger.info("数据源配置更新成功")
    
    def is_data_source_enabled(self, source_name: str) -> bool:
        """检查数据源是否启用"""
        data_sources = self.get_data_sources_config()
        return data_sources.get(source_name, {}).get('enabled', False)
    
    def get_data_source_config(self, source_name: str) -> Optional[Dict[str, Any]]:
        """获取指定数据源的配置"""
        data_sources = self.get_data_sources_config()
        return data_sources.get(source_name)
    
    def subscribe_to_changes(self, config_type: str, callback: Callable) -> str:
        """订阅配置变更
        
        Args:
            config_type: 配置类型（ai, database, system等）
            callback: 回调函数，接收 (key, old_value, new_value) 参数
            
        Returns:
            str: 订阅ID
        """
        import uuid
        subscription_id = str(uuid.uuid4())
        
        if config_type not in self._change_listeners:
            self._change_listeners[config_type] = []
        
        from datetime import datetime
        
        self._change_listeners[config_type].append({
            'id': subscription_id,
            'callback': callback,
            'created_at': datetime.now().isoformat()
        })
        
        logger.info(f"配置变更订阅已创建: {config_type}, 订阅ID: {subscription_id}")
        
        return subscription_id
    
    def unsubscribe_from_changes(self, subscription_id: str) -> bool:
        """取消配置变更订阅"""
        for config_type, listeners in self._change_listeners.items():
            for i, listener in enumerate(listeners):
                if listener['id'] == subscription_id:
                    del listeners[i]
                    logger.info(f"配置变更订阅已取消: {subscription_id}")
                    return True
        
        logger.warning(f"取消订阅失败: {subscription_id}")
        return False
    
    def _notify_listeners(self, key: str, old_value: Any, new_value: Any) -> None:
        """通知监听者"""
        config_type = self._get_config_type(key)
        
        if config_type in self._change_listeners:
            for listener in self._change_listeners[config_type]:
                try:
                    listener['callback'](key, old_value, new_value)
                except Exception as e:
                    logger.error(f"监听者回调执行失败: {listener['id']}, 错误: {e}")
    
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

# 全局配置管理器实例
config_manager = ConfigManager()