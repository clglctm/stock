"""
数据需求配置管理器
================

管理不同业务模块的数据需求配置，支持动态配置和运行时调整。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import json
import logging
import os
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class DataRequirementsManager:
    """数据需求配置管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config_file_path = Path(__file__).parent.parent.parent / "config" / "data_requirements.json"
        self.config_cache = {}
        self.last_loaded = None
        self.cache_ttl = 300  # 5分钟缓存
        
        self.logger.info("数据需求配置管理器初始化完成")
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            # 检查缓存是否有效
            if (self.config_cache and self.last_loaded and 
                (datetime.now() - self.last_loaded).seconds < self.cache_ttl):
                return self.config_cache
            
            # 检查配置文件是否存在
            if not self.config_file_path.exists():
                self.logger.error(f"配置文件不存在: {self.config_file_path}")
                return self._get_default_config()
            
            # 加载配置文件
            with open(self.config_file_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 更新缓存
            self.config_cache = config
            self.last_loaded = datetime.now()
            
            self.logger.info(f"数据需求配置加载成功，模块数量: {len(config)}")
            return config
            
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "magic_sort": {
                "module_name": "神奇排序",
                "description": "ROC和ROE计算模块",
                "enabled": True,
                "core_fields": {
                    "roc": ["net_profit", "fixed_assets", "accounts_receivable", "notes_payable"],
                    "roe": ["net_profit", "market_cap", "short_term_debt", "long_term_debt"]
                },
                "extended_fields": ["bonds_payable", "cash_and_equivalents"],
                "skip_fields": ["closing_price", "trading_volume", "realtime_data"],
                "validation_threshold": 0.3,
                "data_sources": ["akshare_ths", "akshare_balance"],
                "fallback_strategy": "use_historical_data"
            }
        }
    
    def get_requirements(self, module_name: str) -> Dict[str, Any]:
        """
        获取指定模块的数据需求配置
        
        Args:
            module_name: 模块名称
            
        Returns:
            Dict[str, Any]: 模块配置
        """
        try:
            config = self._load_config()
            
            if module_name not in config:
                self.logger.warning(f"未找到模块配置: {module_name}")
                return {}
            
            module_config = config[module_name]
            
            # 检查模块是否启用
            if not module_config.get('enabled', False):
                self.logger.warning(f"模块 {module_name} 未启用")
                return {}
            
            self.logger.debug(f"获取模块配置成功: {module_name}")
            return module_config
            
        except Exception as e:
            self.logger.error(f"获取模块配置失败: {e}")
            return {}
    
    def get_all_enabled_modules(self) -> List[str]:
        """获取所有启用的模块列表"""
        try:
            config = self._load_config()
            enabled_modules = [
                name for name, module_config in config.items() 
                if module_config.get('enabled', False)
            ]
            
            self.logger.info(f"启用的模块: {enabled_modules}")
            return enabled_modules
            
        except Exception as e:
            self.logger.error(f"获取启用模块列表失败: {e}")
            return ["magic_sort"]  # 默认返回神奇排序模块
    
    def validate_requirements(self, module_name: str, data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        验证数据是否满足模块需求
        
        Args:
            module_name: 模块名称
            data: 数据字典
            
        Returns:
            Tuple[bool, Dict[str, Any]]: (是否满足需求, 验证详情)
        """
        try:
            requirements = self.get_requirements(module_name)
            
            if not requirements:
                return False, {"error": f"模块 {module_name} 未配置或未启用"}
            
            validation_result = {
                "module_name": module_name,
                "timestamp": datetime.now().isoformat(),
                "validation_details": {}
            }
            
            # 验证核心字段
            core_fields = requirements.get('core_fields', {})
            if isinstance(core_fields, dict):
                # 处理嵌套的核心字段配置
                for category, fields in core_fields.items():
                    available_fields = []
                    for field in fields:
                        if field in data and data[field] is not None and data[field] != 0:
                            available_fields.append(field)
                    
                    validation_result["validation_details"][category] = {
                        "required": fields,
                        "available": available_fields,
                        "completeness": len(available_fields) / len(fields) if fields else 0
                    }
            else:
                # 处理简单的核心字段列表
                available_core = []
                for field in core_fields:
                    if field in data and data[field] is not None and data[field] != 0:
                        available_core.append(field)
                
                validation_result["validation_details"]["core_fields"] = {
                    "required": core_fields,
                    "available": available_core,
                    "completeness": len(available_core) / len(core_fields) if core_fields else 0
                }
            
            # 验证扩展字段
            extended_fields = requirements.get('extended_fields', [])
            available_extended = []
            for field in extended_fields:
                if field in data and data[field] is not None and data[field] != 0:
                    available_extended.append(field)
            
            validation_result["validation_details"]["extended_fields"] = {
                "required": extended_fields,
                "available": available_extended,
                "completeness": len(available_extended) / len(extended_fields) if extended_fields else 0
            }
            
            # 计算总体完整性
            all_required = []
            if isinstance(core_fields, dict):
                for fields in core_fields.values():
                    all_required.extend(fields)
            else:
                all_required.extend(core_fields)
            
            all_available = []
            for field in all_required:
                if field in data and data[field] is not None and data[field] != 0:
                    all_available.append(field)
            
            overall_completeness = len(all_available) / len(all_required) if all_required else 0
            validation_threshold = requirements.get('validation_threshold', 0.5)
            
            is_valid = overall_completeness >= validation_threshold
            
            validation_result["overall_result"] = {
                "is_valid": is_valid,
                "completeness": overall_completeness,
                "threshold": validation_threshold,
                "required_fields_count": len(all_required),
                "available_fields_count": len(all_available)
            }
            
            self.logger.info(f"模块 {module_name} 数据验证完成: {'通过' if is_valid else '失败'}")
            return is_valid, validation_result
            
        except Exception as e:
            self.logger.error(f"验证模块需求失败: {e}")
            return False, {"error": str(e)}
    
    def get_data_sources(self, module_name: str) -> List[str]:
        """获取模块的数据源列表"""
        try:
            requirements = self.get_requirements(module_name)
            return requirements.get('data_sources', ['akshare_ths'])
        except Exception as e:
            self.logger.error(f"获取数据源列表失败: {e}")
            return ['akshare_ths']
    
    def get_performance_config(self, module_name: str) -> Dict[str, Any]:
        """获取模块的性能配置"""
        try:
            requirements = self.get_requirements(module_name)
            return requirements.get('performance_config', {
                "max_concurrent": 5,
                "retry_attempts": 3,
                "timeout": 30
            })
        except Exception as e:
            self.logger.error(f"获取性能配置失败: {e}")
            return {
                "max_concurrent": 5,
                "retry_attempts": 3,
                "timeout": 30
            }
    
    def get_fallback_strategy(self, module_name: str) -> str:
        """获取模块的故障转移策略"""
        try:
            requirements = self.get_requirements(module_name)
            return requirements.get('fallback_strategy', 'use_historical_data')
        except Exception as e:
            self.logger.error(f"获取故障转移策略失败: {e}")
            return 'use_historical_data'
    
    def update_config(self, module_name: str, updates: Dict[str, Any]) -> bool:
        """
        更新模块配置
        
        Args:
            module_name: 模块名称
            updates: 更新的配置项
            
        Returns:
            bool: 是否更新成功
        """
        try:
            config = self._load_config()
            
            if module_name not in config:
                self.logger.error(f"模块 {module_name} 不存在")
                return False
            
            # 更新配置
            config[module_name].update(updates)
            
            # 保存配置文件
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            # 清除缓存
            self.config_cache = {}
            self.last_loaded = None
            
            self.logger.info(f"模块 {module_name} 配置更新成功")
            return True
            
        except Exception as e:
            self.logger.error(f"更新模块配置失败: {e}")
            return False
    
    def reload_config(self):
        """重新加载配置文件"""
        self.config_cache = {}
        self.last_loaded = None
        self.logger.info("配置文件重新加载完成")


# 创建全局实例
data_requirements_manager = DataRequirementsManager()
