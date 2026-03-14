"""
配置事件定义
============

定义配置变更相关的事件类型和数据结构
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)

class ConfigEventType(Enum):
    """配置事件类型"""
    CONFIG_CHANGED = "config_changed"
    CONFIG_VALIDATED = "config_validated"
    CONFIG_ERROR = "config_error"
    CONFIG_RELOADED = "config_reloaded"
    CONFIG_CACHE_INVALIDATED = "config_cache_invalidated"

class ConfigChangeType(Enum):
    """配置变更类型"""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    RELOAD = "reload"

@dataclass
class ConfigChangeEvent:
    """配置变更事件"""
    event_type: ConfigEventType
    change_type: ConfigChangeType
    config_type: str  # ai, database, system等
    key: str
    old_value: Any
    new_value: Any
    timestamp: str
    user_id: Optional[str] = None
    source: str = "system"  # system, user, api等
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        data = asdict(self)
        data['event_type'] = self.event_type.value
        data['change_type'] = self.change_type.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConfigChangeEvent':
        """从字典创建实例"""
        data['event_type'] = ConfigEventType(data['event_type'])
        data['change_type'] = ConfigChangeType(data['change_type'])
        return cls(**data)

@dataclass
class ConfigValidationEvent:
    """配置验证事件"""
    config_type: str
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    timestamp: str
    validated_by: str = "system"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)

@dataclass
class ConfigErrorEvent:
    """配置错误事件"""
    config_type: str
    error_type: str
    error_message: str
    error_details: Optional[Dict[str, Any]] = None
    timestamp: str = None
    recoverable: bool = True
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)

class ConfigEventFactory:
    """配置事件工厂"""
    
    @staticmethod
    def create_config_change_event(
        config_type: str,
        key: str,
        old_value: Any,
        new_value: Any,
        change_type: ConfigChangeType = ConfigChangeType.UPDATE,
        user_id: Optional[str] = None,
        source: str = "system",
        metadata: Optional[Dict[str, Any]] = None
    ) -> ConfigChangeEvent:
        """创建配置变更事件"""
        return ConfigChangeEvent(
            event_type=ConfigEventType.CONFIG_CHANGED,
            change_type=change_type,
            config_type=config_type,
            key=key,
            old_value=old_value,
            new_value=new_value,
            timestamp=datetime.now().isoformat(),
            user_id=user_id,
            source=source,
            metadata=metadata
        )
    
    @staticmethod
    def create_config_validation_event(
        config_type: str,
        is_valid: bool,
        errors: List[str] = None,
        warnings: List[str] = None,
        validated_by: str = "system"
    ) -> ConfigValidationEvent:
        """创建配置验证事件"""
        return ConfigValidationEvent(
            config_type=config_type,
            is_valid=is_valid,
            errors=errors or [],
            warnings=warnings or [],
            timestamp=datetime.now().isoformat(),
            validated_by=validated_by
        )
    
    @staticmethod
    def create_config_error_event(
        config_type: str,
        error_type: str,
        error_message: str,
        error_details: Optional[Dict[str, Any]] = None,
        recoverable: bool = True
    ) -> ConfigErrorEvent:
        """创建配置错误事件"""
        return ConfigErrorEvent(
            config_type=config_type,
            error_type=error_type,
            error_message=error_message,
            error_details=error_details,
            recoverable=recoverable
        )

class ConfigEventValidator:
    """配置事件验证器"""
    
    @staticmethod
    def validate_config_change_event(event: ConfigChangeEvent) -> bool:
        """验证配置变更事件"""
        try:
            # 检查必需字段
            if not event.config_type or not event.key:
                return False
            
            # 检查事件类型
            if not isinstance(event.event_type, ConfigEventType):
                return False
            
            # 检查变更类型
            if not isinstance(event.change_type, ConfigChangeType):
                return False
            
            # 检查时间戳格式
            datetime.fromisoformat(event.timestamp)
            
            return True
        except Exception as e:
            logger.error(f"配置变更事件验证失败: {e}")
            return False
    
    @staticmethod
    def validate_config_validation_event(event: ConfigValidationEvent) -> bool:
        """验证配置验证事件"""
        try:
            # 检查必需字段
            if not event.config_type:
                return False
            
            # 检查布尔值
            if not isinstance(event.is_valid, bool):
                return False
            
            # 检查列表类型
            if not isinstance(event.errors, list) or not isinstance(event.warnings, list):
                return False
            
            # 检查时间戳格式
            datetime.fromisoformat(event.timestamp)
            
            return True
        except Exception as e:
            logger.error(f"配置验证事件验证失败: {e}")
            return False

# 全局事件工厂实例
config_event_factory = ConfigEventFactory()
