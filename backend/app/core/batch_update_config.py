"""
批量更新配置管理
================

管理批量更新功能的配置参数，包括：
1. 默认批处理大小
2. 最大并发数
3. 超时时间
4. 重试次数
5. 缓存过期时间
6. 性能监控配置

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

import logging
import json
import os
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class BatchUpdateConfig:
    """批量更新配置类"""
    
    # 批处理配置
    default_batch_size: int = 10
    max_batch_size: int = 50
    min_batch_size: int = 1
    
    # 并发配置
    max_concurrent_tasks: int = 3
    max_concurrent_stocks: int = 5
    
    # 超时配置
    task_timeout: int = 3600  # 任务超时时间（秒）
    stock_timeout: int = 30   # 单个股票超时时间（秒）
    api_timeout: int = 30     # API调用超时时间（秒）
    
    # 重试配置
    max_retry_count: int = 3
    retry_delay_base: int = 2  # 重试延迟基数（秒）
    retry_delay_max: int = 60  # 最大重试延迟（秒）
    
    # 缓存配置
    cache_duration_financial: int = 3600   # 财务数据缓存时间（秒）
    cache_duration_market: int = 300       # 市场数据缓存时间（秒）
    cache_duration_basic: int = 86400      # 基本信息缓存时间（秒）
    
    # 性能监控配置
    enable_performance_monitoring: bool = True
    monitor_interval: int = 5              # 监控间隔（秒）
    max_history_size: int = 1000           # 最大历史记录数
    
    # 错误处理配置
    error_threshold: int = 50               # 错误阈值
    resource_limit_threshold: int = 80      # 资源限制阈值（%）
    
    # 数据源配置
    data_source_priority: list = None      # 数据源优先级
    data_source_timeout: int = 30          # 数据源超时时间
    data_source_retry_count: int = 3       # 数据源重试次数
    
    # 数据库配置
    db_connection_pool_size: int = 10       # 数据库连接池大小
    db_query_timeout: int = 30              # 数据库查询超时时间
    
    def __post_init__(self):
        if self.data_source_priority is None:
            self.data_source_priority = ['akshare', 'alpha_vantage', 'yahoo']


class BatchUpdateConfigManager:
    """批量更新配置管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        
        # 配置文件路径
        if config_file:
            self.config_file = Path(config_file)
        else:
            # 默认配置文件路径
            config_dir = Path(__file__).parent.parent.parent / "config"
            config_dir.mkdir(exist_ok=True)
            self.config_file = config_dir / "batch_update_config.json"
        
        # 默认配置
        self.config = BatchUpdateConfig()
        
        # 加载配置
        self.load_config()
        
        self.logger.info("批量更新配置管理器初始化完成")
    
    def load_config(self) -> bool:
        """
        从配置文件加载配置
        
        Returns:
            bool: 是否加载成功
        """
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                
                # 更新配置
                for key, value in config_data.items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)
                
                self.logger.info(f"配置已从文件加载: {self.config_file}")
                return True
            else:
                # 创建默认配置文件
                self.save_config()
                self.logger.info(f"创建默认配置文件: {self.config_file}")
                return True
                
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {str(e)}")
            return False
    
    def save_config(self) -> bool:
        """
        保存配置到配置文件
        
        Returns:
            bool: 是否保存成功
        """
        try:
            # 确保配置目录存在
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # 转换为字典并保存
            config_dict = asdict(self.config)
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"配置已保存到文件: {self.config_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"保存配置文件失败: {str(e)}")
            return False
    
    def get_config(self) -> BatchUpdateConfig:
        """
        获取当前配置
        
        Returns:
            BatchUpdateConfig: 当前配置
        """
        return self.config
    
    def update_config(self, **kwargs) -> bool:
        """
        更新配置参数
        
        Args:
            **kwargs: 要更新的配置参数
            
        Returns:
            bool: 是否更新成功
        """
        try:
            updated = False
            
            for key, value in kwargs.items():
                if hasattr(self.config, key):
                    old_value = getattr(self.config, key)
                    setattr(self.config, key, value)
                    
                    if old_value != value:
                        self.logger.info(f"配置更新: {key} = {value} (原值: {old_value})")
                        updated = True
                else:
                    self.logger.warning(f"未知配置参数: {key}")
            
            if updated:
                # 保存配置
                self.save_config()
            
            return True
            
        except Exception as e:
            self.logger.error(f"更新配置失败: {str(e)}")
            return False
    
    def reset_config(self) -> bool:
        """
        重置配置为默认值
        
        Returns:
            bool: 是否重置成功
        """
        try:
            self.config = BatchUpdateConfig()
            self.save_config()
            
            self.logger.info("配置已重置为默认值")
            return True
            
        except Exception as e:
            self.logger.error(f"重置配置失败: {str(e)}")
            return False
    
    def validate_config(self) -> Dict[str, Any]:
        """
        验证配置参数
        
        Returns:
            Dict[str, Any]: 验证结果
        """
        try:
            errors = []
            warnings = []
            
            # 验证批处理大小
            if self.config.default_batch_size < self.config.min_batch_size:
                errors.append(f"默认批处理大小 ({self.config.default_batch_size}) 小于最小值 ({self.config.min_batch_size})")
            
            if self.config.default_batch_size > self.config.max_batch_size:
                errors.append(f"默认批处理大小 ({self.config.default_batch_size}) 大于最大值 ({self.config.max_batch_size})")
            
            # 验证超时时间
            if self.config.task_timeout <= 0:
                errors.append(f"任务超时时间 ({self.config.task_timeout}) 必须大于0")
            
            if self.config.stock_timeout <= 0:
                errors.append(f"股票超时时间 ({self.config.stock_timeout}) 必须大于0")
            
            if self.config.api_timeout <= 0:
                errors.append(f"API超时时间 ({self.config.api_timeout}) 必须大于0")
            
            # 验证重试配置
            if self.config.max_retry_count < 0:
                errors.append(f"最大重试次数 ({self.config.max_retry_count}) 不能为负数")
            
            if self.config.retry_delay_base <= 0:
                errors.append(f"重试延迟基数 ({self.config.retry_delay_base}) 必须大于0")
            
            # 验证缓存时间
            if self.config.cache_duration_financial <= 0:
                warnings.append(f"财务数据缓存时间 ({self.config.cache_duration_financial}) 建议大于0")
            
            if self.config.cache_duration_market <= 0:
                warnings.append(f"市场数据缓存时间 ({self.config.cache_duration_market}) 建议大于0")
            
            # 验证并发配置
            if self.config.max_concurrent_tasks <= 0:
                errors.append(f"最大并发任务数 ({self.config.max_concurrent_tasks}) 必须大于0")
            
            if self.config.max_concurrent_stocks <= 0:
                errors.append(f"最大并发股票数 ({self.config.max_concurrent_stocks}) 必须大于0")
            
            # 验证资源阈值
            if self.config.resource_limit_threshold < 0 or self.config.resource_limit_threshold > 100:
                errors.append(f"资源限制阈值 ({self.config.resource_limit_threshold}) 必须在0-100之间")
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings,
                'config_summary': {
                    'batch_size': self.config.default_batch_size,
                    'max_concurrent_tasks': self.config.max_concurrent_tasks,
                    'task_timeout': self.config.task_timeout,
                    'max_retry_count': self.config.max_retry_count,
                    'enable_monitoring': self.config.enable_performance_monitoring
                }
            }
            
        except Exception as e:
            self.logger.error(f"验证配置失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f'验证过程发生异常: {str(e)}'],
                'warnings': [],
                'config_summary': {}
            }
    
    def get_config_summary(self) -> Dict[str, Any]:
        """
        获取配置摘要
        
        Returns:
            Dict[str, Any]: 配置摘要
        """
        try:
            return {
                'config_file': str(self.config_file),
                'config_exists': self.config_file.exists(),
                'batch_processing': {
                    'default_batch_size': self.config.default_batch_size,
                    'max_batch_size': self.config.max_batch_size,
                    'min_batch_size': self.config.min_batch_size
                },
                'concurrency': {
                    'max_concurrent_tasks': self.config.max_concurrent_tasks,
                    'max_concurrent_stocks': self.config.max_concurrent_stocks
                },
                'timeouts': {
                    'task_timeout': self.config.task_timeout,
                    'stock_timeout': self.config.stock_timeout,
                    'api_timeout': self.config.api_timeout
                },
                'retry': {
                    'max_retry_count': self.config.max_retry_count,
                    'retry_delay_base': self.config.retry_delay_base,
                    'retry_delay_max': self.config.retry_delay_max
                },
                'cache': {
                    'financial_duration': self.config.cache_duration_financial,
                    'market_duration': self.config.cache_duration_market,
                    'basic_duration': self.config.cache_duration_basic
                },
                'monitoring': {
                    'enabled': self.config.enable_performance_monitoring,
                    'interval': self.config.monitor_interval,
                    'max_history': self.config.max_history_size
                },
                'error_handling': {
                    'error_threshold': self.config.error_threshold,
                    'resource_threshold': self.config.resource_limit_threshold
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取配置摘要失败: {str(e)}")
            return {}
    
    def export_config(self, export_file: str) -> bool:
        """
        导出配置到指定文件
        
        Args:
            export_file: 导出文件路径
            
        Returns:
            bool: 是否导出成功
        """
        try:
            export_path = Path(export_file)
            export_path.parent.mkdir(parents=True, exist_ok=True)
            
            config_dict = asdict(self.config)
            
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"配置已导出到: {export_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出配置失败: {str(e)}")
            return False
    
    def import_config(self, import_file: str) -> bool:
        """
        从指定文件导入配置
        
        Args:
            import_file: 导入文件路径
            
        Returns:
            bool: 是否导入成功
        """
        try:
            import_path = Path(import_file)
            
            if not import_path.exists():
                self.logger.error(f"导入文件不存在: {import_path}")
                return False
            
            with open(import_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            # 验证导入的配置
            temp_config = BatchUpdateConfig()
            for key, value in config_data.items():
                if hasattr(temp_config, key):
                    setattr(temp_config, key, value)
            
            # 如果验证通过，更新配置
            self.config = temp_config
            self.save_config()
            
            self.logger.info(f"配置已从文件导入: {import_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导入配置失败: {str(e)}")
            return False


# 创建全局批量更新配置管理器实例
batch_update_config_manager = BatchUpdateConfigManager()
