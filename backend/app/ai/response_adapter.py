"""
AI响应适配器
============

智能适配不同AI模型的数据格式差异，提供统一的接口
支持模型特定解析器、智能字段检测和配置驱动解析
"""
import logging
import json
from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class BaseParser(ABC):
    """基础解析器接口"""
    
    @abstractmethod
    def parse_delta(self, delta: Dict[str, Any]) -> Optional[str]:
        """解析数据块，提取内容"""
        pass
    
    @abstractmethod
    def is_finish_signal(self, delta: Dict[str, Any]) -> bool:
        """检查是否为完成信号"""
        pass

class QwenParser(BaseParser):
    """QWEN模型专用解析器"""
    
    def parse_delta(self, delta: Dict[str, Any]) -> Optional[str]:
        """解析QWEN数据块"""
        # QWEN使用reasoning_content字段
        if "reasoning_content" in delta and delta["reasoning_content"] is not None:
            return delta["reasoning_content"]
        return None
    
    def is_finish_signal(self, delta: Dict[str, Any]) -> bool:
        """检查QWEN完成信号"""
        # QWEN的完成信号在delta中
        if "finish_reason" in delta and delta["finish_reason"]:
            return True
        return False

class DeepSeekParser(BaseParser):
    """DeepSeek模型专用解析器"""
    
    def parse_delta(self, delta: Dict[str, Any]) -> Optional[str]:
        """解析DeepSeek数据块"""
        # DeepSeek使用标准content字段
        if "content" in delta and delta["content"]:
            return delta["content"]
        return None
    
    def is_finish_signal(self, delta: Dict[str, Any]) -> bool:
        """检查DeepSeek完成信号"""
        return False  # 具体实现需要根据实际API响应调整

class AIResponseAdapter:
    """AI响应适配器 - 混合兼容性策略"""
    
    def __init__(self):
        self.field_priority = ['content', 'reasoning_content', 'text', 'message']
        self.model_parsers = {
            'qwen': QwenParser(),
            'deepseek': DeepSeekParser(),
            'qwen3': QwenParser(),  # 支持不同版本
        }
        self.model_configs = {}
        self._load_model_configs()
        logger.info("AI响应适配器初始化完成")
    
    def _load_model_configs(self):
        """加载模型配置"""
        try:
            from app.core.config_manager import ConfigManager
            config_manager = ConfigManager()
            config = config_manager.get_data_sources_config()
            
            # 从配置文件加载模型字段映射
            self.model_configs = config.get('model_field_mapping', {
                'qwen': {
                    'content_field': 'reasoning_content',
                    'finish_field': 'finish_reason',
                    'parser_class': 'QwenParser'
                },
                'deepseek': {
                    'content_field': 'content',
                    'finish_field': 'finish_reason',
                    'parser_class': 'DeepSeekParser'
                }
            })
            logger.info(f"模型配置加载完成: {list(self.model_configs.keys())}")
        except Exception as e:
            logger.warning(f"加载模型配置失败，使用默认配置: {e}")
            self.model_configs = {}
    
    def extract_content(self, delta: Dict[str, Any], model: str = None) -> Optional[str]:
        """
        提取内容 - 混合兼容性策略
        
        策略优先级：
        1. 模型特定解析器
        2. 智能字段检测
        3. 配置驱动解析
        4. 原始字段检测
        """
        try:
            # 第一级：模型特定解析器
            if model and model in self.model_parsers:
                parser = self.model_parsers[model]
                content = parser.parse_delta(delta)
                if content:
                    logger.debug(f"模型特定解析器成功提取内容: {model}")
                    return content
            
            # 第二级：智能字段检测
            for field in self.field_priority:
                if field in delta and delta[field]:
                    logger.debug(f"智能字段检测成功: {field}")
                    return delta[field]
            
            # 第三级：配置驱动解析
            if model and model in self.model_configs:
                config = self.model_configs[model]
                content_field = config.get('content_field')
                if content_field and content_field in delta and delta[content_field]:
                    logger.debug(f"配置驱动解析成功: {content_field}")
                    return delta[content_field]
            
            # 第四级：原始字段检测（兜底）- 排除系统字段
            exclude_fields = {'role', 'index', 'logprobs', 'finish_reason', 'stop_reason'}
            for key, value in delta.items():
                if (isinstance(value, str) and value.strip() and 
                    key not in exclude_fields):
                    logger.debug(f"原始字段检测成功: {key}")
                    return value
            
            # 检查是否为系统字段（不产生警告）
            if self._is_system_field(delta):
                logger.debug(f"跳过系统字段: {delta}")
                return None
            
            logger.warning(f"无法从数据块中提取内容: {delta}")
            return None
            
        except Exception as e:
            logger.error(f"内容提取失败: {e}")
            return None
    
    def _is_system_field(self, delta: Dict[str, Any]) -> bool:
        """检查是否为系统字段"""
        # QWEN系统字段模式
        if len(delta) == 2 and 'role' in delta and 'content' in delta:
            return True
        
        # 只有空content字段的情况
        if len(delta) == 1 and 'content' in delta and delta['content'] == '':
            return True
            
        return False
    
    def is_finish_signal(self, delta: Dict[str, Any], model: str = None) -> bool:
        """检查是否为完成信号"""
        try:
            # 使用模型特定解析器
            if model and model in self.model_parsers:
                parser = self.model_parsers[model]
                if parser.is_finish_signal(delta):
                    return True
            
            # 通用完成信号检测
            finish_fields = ['finish_reason', 'stop_reason', 'done']
            for field in finish_fields:
                if field in delta and delta[field]:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"完成信号检测失败: {e}")
            return False
    
    def get_parser_stats(self) -> Dict[str, Any]:
        """获取解析器统计信息"""
        return {
            'supported_models': list(self.model_parsers.keys()),
            'field_priority': self.field_priority,
            'model_configs': list(self.model_configs.keys()),
            'adapter_version': '1.0.0'
        }

# 全局适配器实例
response_adapter = AIResponseAdapter()

def get_response_adapter():
    """获取响应适配器实例"""
    return response_adapter
