"""
批量处理配置管理
================

功能特性：
- 微批次处理配置
- 智能重试配置
- 网络健康监控配置
- 动态配置更新

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class MicroBatchConfig:
    """微批次配置"""
    min_batch_size: int = 5
    max_batch_size: int = 20
    parallel_workers: int = 3
    batch_size_adjustment_factor: float = 0.1
    network_latency_threshold: int = 500  # ms
    success_rate_threshold: float = 0.8
    priority_weight_market_cap: float = 0.4
    priority_weight_success_rate: float = 0.4
    priority_weight_freshness: float = 0.2
    batch_interval_delay: float = 0.5  # 微批次间延迟（秒）


@dataclass
class RetryConfig:
    """重试配置"""
    max_retries: int = 5
    base_delay: float = 1.0
    max_delay: float = 30.0
    jitter_factor: float = 0.1
    backoff_multiplier: float = 2.0
    
    # 错误类型特定配置
    network_error_retries: int = 3
    network_error_delay_range: tuple = (1, 5)
    network_error_backoff: float = 1.5
    
    parse_error_retries: int = 2
    parse_error_delay_range: tuple = (0.5, 2)
    parse_error_backoff: float = 1.2
    
    rate_limit_retries: int = 5
    rate_limit_delay_range: tuple = (5, 30)
    rate_limit_backoff: float = 2.0
    
    server_error_retries: int = 3
    server_error_delay_range: tuple = (2, 10)
    server_error_backoff: float = 1.8
    
    timeout_error_retries: int = 4
    timeout_error_delay_range: tuple = (1, 8)
    timeout_error_backoff: float = 1.5
    
    unknown_error_retries: int = 2
    unknown_error_delay_range: tuple = (1, 3)
    unknown_error_backoff: float = 1.3


@dataclass
class NetworkHealthConfig:
    """网络健康监控配置"""
    health_check_interval: int = 300  # 健康检查间隔（秒）
    health_score_update_factor: float = 0.05  # 健康度更新因子
    health_score_decay_factor: float = 0.1  # 健康度衰减因子
    min_health_score: float = 0.1  # 最小健康度
    max_health_score: float = 1.0  # 最大健康度
    
    # 响应时间阈值
    excellent_response_time: int = 200  # ms
    good_response_time: int = 500  # ms
    poor_response_time: int = 1000  # ms
    
    # 成功率阈值
    excellent_success_rate: float = 0.95
    good_success_rate: float = 0.85
    poor_success_rate: float = 0.70


@dataclass
class BatchProcessingConfig:
    """批量处理总配置"""
    micro_batch: MicroBatchConfig
    retry: RetryConfig
    network_health: NetworkHealthConfig
    
    # 全局配置
    enable_parallel_processing: bool = True
    enable_smart_retry: bool = True
    enable_network_health_monitoring: bool = True
    enable_error_classification: bool = True
    
    # 日志配置
    log_level: str = "INFO"
    log_retry_details: bool = True
    log_network_health: bool = True
    log_error_statistics: bool = True


class BatchProcessingConfigManager:
    """批量处理配置管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or self._get_default_config_file()
        self.config: Optional[BatchProcessingConfig] = None
        self.logger = logging.getLogger(__name__)
        
        # 加载配置
        self.load_config()
    
    def _get_default_config_file(self) -> str:
        """获取默认配置文件路径"""
        config_dir = Path(__file__).parent.parent.parent / "config"
        config_dir.mkdir(exist_ok=True)
        return str(config_dir / "batch_processing_config.json")
    
    def load_config(self) -> BatchProcessingConfig:
        """加载配置"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                
                # 构建配置对象
                self.config = BatchProcessingConfig(
                    micro_batch=MicroBatchConfig(**config_data.get('micro_batch', {})),
                    retry=RetryConfig(**config_data.get('retry', {})),
                    network_health=NetworkHealthConfig(**config_data.get('network_health', {})),
                    **config_data.get('global', {})
                )
                
                self.logger.info(f"配置已从文件加载: {self.config_file}")
            else:
                # 使用默认配置
                self.config = self._get_default_config()
                self.save_config()
                self.logger.info("使用默认配置并保存到文件")
            
            return self.config
            
        except Exception as e:
            self.logger.error(f"加载配置失败: {e}")
            self.config = self._get_default_config()
            return self.config
    
    def save_config(self) -> bool:
        """保存配置到文件"""
        try:
            if self.config is None:
                self.logger.error("配置为空，无法保存")
                return False
            
            # 转换为字典格式
            config_dict = {
                'micro_batch': asdict(self.config.micro_batch),
                'retry': asdict(self.config.retry),
                'network_health': asdict(self.config.network_health),
                'global': {
                    'enable_parallel_processing': self.config.enable_parallel_processing,
                    'enable_smart_retry': self.config.enable_smart_retry,
                    'enable_network_health_monitoring': self.config.enable_network_health_monitoring,
                    'enable_error_classification': self.config.enable_error_classification,
                    'log_level': self.config.log_level,
                    'log_retry_details': self.config.log_retry_details,
                    'log_network_health': self.config.log_network_health,
                    'log_error_statistics': self.config.log_error_statistics
                }
            }
            
            # 保存到文件
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"配置已保存到文件: {self.config_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"保存配置失败: {e}")
            return False
    
    def _get_default_config(self) -> BatchProcessingConfig:
        """获取默认配置"""
        return BatchProcessingConfig(
            micro_batch=MicroBatchConfig(),
            retry=RetryConfig(),
            network_health=NetworkHealthConfig()
        )
    
    def update_micro_batch_config(self, **kwargs) -> bool:
        """更新微批次配置"""
        try:
            if self.config is None:
                return False
            
            # 更新配置
            for key, value in kwargs.items():
                if hasattr(self.config.micro_batch, key):
                    setattr(self.config.micro_batch, key, value)
            
            # 保存配置
            return self.save_config()
            
        except Exception as e:
            self.logger.error(f"更新微批次配置失败: {e}")
            return False
    
    def update_retry_config(self, **kwargs) -> bool:
        """更新重试配置"""
        try:
            if self.config is None:
                return False
            
            # 更新配置
            for key, value in kwargs.items():
                if hasattr(self.config.retry, key):
                    setattr(self.config.retry, key, value)
            
            # 保存配置
            return self.save_config()
            
        except Exception as e:
            self.logger.error(f"更新重试配置失败: {e}")
            return False
    
    def update_network_health_config(self, **kwargs) -> bool:
        """更新网络健康配置"""
        try:
            if self.config is None:
                return False
            
            # 更新配置
            for key, value in kwargs.items():
                if hasattr(self.config.network_health, key):
                    setattr(self.config.network_health, key, value)
            
            # 保存配置
            return self.save_config()
            
        except Exception as e:
            self.logger.error(f"更新网络健康配置失败: {e}")
            return False
    
    def get_config(self) -> BatchProcessingConfig:
        """获取当前配置"""
        if self.config is None:
            self.load_config()
        return self.config
    
    def get_config_dict(self) -> Dict[str, Any]:
        """获取配置字典"""
        if self.config is None:
            self.load_config()
        
        return {
            'micro_batch': asdict(self.config.micro_batch),
            'retry': asdict(self.config.retry),
            'network_health': asdict(self.config.network_health),
            'global': {
                'enable_parallel_processing': self.config.enable_parallel_processing,
                'enable_smart_retry': self.config.enable_smart_retry,
                'enable_network_health_monitoring': self.config.enable_network_health_monitoring,
                'enable_error_classification': self.config.enable_error_classification,
                'log_level': self.config.log_level,
                'log_retry_details': self.config.log_retry_details,
                'log_network_health': self.config.log_network_health,
                'log_error_statistics': self.config.log_error_statistics
            }
        }
    
    def reset_to_default(self) -> bool:
        """重置为默认配置"""
        try:
            self.config = self._get_default_config()
            return self.save_config()
        except Exception as e:
            self.logger.error(f"重置配置失败: {e}")
            return False
    
    def validate_config(self) -> Dict[str, Any]:
        """验证配置"""
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        try:
            if self.config is None:
                validation_result['valid'] = False
                validation_result['errors'].append("配置为空")
                return validation_result
            
            # 验证微批次配置
            if self.config.micro_batch.min_batch_size > self.config.micro_batch.max_batch_size:
                validation_result['valid'] = False
                validation_result['errors'].append("最小批次大小不能大于最大批次大小")
            
            if self.config.micro_batch.min_batch_size < 1:
                validation_result['valid'] = False
                validation_result['errors'].append("最小批次大小不能小于1")
            
            if self.config.micro_batch.max_batch_size > 100:
                validation_result['warnings'].append("最大批次大小过大，可能影响性能")
            
            # 验证重试配置
            if self.config.retry.max_retries < 0:
                validation_result['valid'] = False
                validation_result['errors'].append("最大重试次数不能为负数")
            
            if self.config.retry.base_delay < 0:
                validation_result['valid'] = False
                validation_result['errors'].append("基础延迟不能为负数")
            
            # 验证网络健康配置
            if not (0 <= self.config.network_health.min_health_score <= 1):
                validation_result['valid'] = False
                validation_result['errors'].append("最小健康度必须在0-1之间")
            
            if not (0 <= self.config.network_health.max_health_score <= 1):
                validation_result['valid'] = False
                validation_result['errors'].append("最大健康度必须在0-1之间")
            
            if self.config.network_health.min_health_score > self.config.network_health.max_health_score:
                validation_result['valid'] = False
                validation_result['errors'].append("最小健康度不能大于最大健康度")
            
        except Exception as e:
            validation_result['valid'] = False
            validation_result['errors'].append(f"配置验证异常: {e}")
        
        return validation_result


# 创建全局配置管理器实例
batch_processing_config_manager = BatchProcessingConfigManager()
