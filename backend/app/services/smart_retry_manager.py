"""
智能重试管理器
==============

功能特性：
- 错误类型感知重试策略
- 指数退避 + 随机抖动算法
- 网络状况自适应调整
- 重试历史记录和分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import asyncio
import random
import logging
import time
from typing import Dict, Any, Optional, Callable, List, Tuple
from enum import Enum
from dataclasses import dataclass
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class RetryErrorType(Enum):
    """重试错误类型枚举"""
    NETWORK_ERROR = "network_error"
    PARSE_ERROR = "parse_error"
    RATE_LIMIT = "rate_limit"
    SERVER_ERROR = "server_error"
    TIMEOUT_ERROR = "timeout_error"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class RetryConfig:
    """重试配置"""
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 30.0
    jitter_factor: float = 0.1
    backoff_multiplier: float = 2.0
    
    # 错误类型特定配置
    error_type_configs: Dict[RetryErrorType, Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.error_type_configs is None:
            self.error_type_configs = {
                RetryErrorType.NETWORK_ERROR: {
                    'retries': 3,
                    'delay_range': (1, 5),
                    'backoff_multiplier': 1.5
                },
                RetryErrorType.PARSE_ERROR: {
                    'retries': 2,
                    'delay_range': (0.5, 2),
                    'backoff_multiplier': 1.2
                },
                RetryErrorType.RATE_LIMIT: {
                    'retries': 5,
                    'delay_range': (5, 30),
                    'backoff_multiplier': 2.0
                },
                RetryErrorType.SERVER_ERROR: {
                    'retries': 3,
                    'delay_range': (2, 10),
                    'backoff_multiplier': 1.8
                },
                RetryErrorType.TIMEOUT_ERROR: {
                    'retries': 4,
                    'delay_range': (1, 8),
                    'backoff_multiplier': 1.5
                },
                RetryErrorType.UNKNOWN_ERROR: {
                    'retries': 2,
                    'delay_range': (1, 3),
                    'backoff_multiplier': 1.3
                }
            }


@dataclass
class RetryAttempt:
    """重试尝试记录"""
    attempt_number: int
    error_type: RetryErrorType
    error_message: str
    delay_used: float
    timestamp: datetime
    success: bool = False


class SmartRetryManager:
    """智能重试管理器"""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        if config is None:
            # 从配置管理器获取配置
            try:
                from app.config.batch_processing_config import batch_processing_config_manager
                config_manager = batch_processing_config_manager.get_config()
                config = RetryConfig(
                    max_retries=config_manager.retry.max_retries,
                    base_delay=config_manager.retry.base_delay,
                    max_delay=config_manager.retry.max_delay,
                    jitter_factor=config_manager.retry.jitter_factor,
                    backoff_multiplier=config_manager.retry.backoff_multiplier,
                    error_type_configs={
                        RetryErrorType.NETWORK_ERROR: {
                            'retries': config_manager.retry.network_error_retries,
                            'delay_range': config_manager.retry.network_error_delay_range,
                            'backoff_multiplier': config_manager.retry.network_error_backoff
                        },
                        RetryErrorType.PARSE_ERROR: {
                            'retries': config_manager.retry.parse_error_retries,
                            'delay_range': config_manager.retry.parse_error_delay_range,
                            'backoff_multiplier': config_manager.retry.parse_error_backoff
                        },
                        RetryErrorType.RATE_LIMIT: {
                            'retries': config_manager.retry.rate_limit_retries,
                            'delay_range': config_manager.retry.rate_limit_delay_range,
                            'backoff_multiplier': config_manager.retry.rate_limit_backoff
                        },
                        RetryErrorType.SERVER_ERROR: {
                            'retries': config_manager.retry.server_error_retries,
                            'delay_range': config_manager.retry.server_error_delay_range,
                            'backoff_multiplier': config_manager.retry.server_error_backoff
                        },
                        RetryErrorType.TIMEOUT_ERROR: {
                            'retries': config_manager.retry.timeout_error_retries,
                            'delay_range': config_manager.retry.timeout_error_delay_range,
                            'backoff_multiplier': config_manager.retry.timeout_error_backoff
                        },
                        RetryErrorType.UNKNOWN_ERROR: {
                            'retries': config_manager.retry.unknown_error_retries,
                            'delay_range': config_manager.retry.unknown_error_delay_range,
                            'backoff_multiplier': config_manager.retry.unknown_error_backoff
                        }
                    }
                )
            except Exception as e:
                logger.warning(f"无法从配置管理器加载配置，使用默认配置: {e}")
                config = RetryConfig()
        
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.retry_history: List[RetryAttempt] = []
        self.network_health_score = 1.0  # 网络健康度评分 (0-1)
        
        self.logger.info("智能重试管理器初始化完成")
    
    def classify_error(self, error: Exception) -> RetryErrorType:
        """错误分类"""
        error_msg = str(error).lower()
        
        if any(keyword in error_msg for keyword in [
            'connection', 'network', 'timeout', 'disconnected', 
            'connection aborted', 'remote end closed'
        ]):
            return RetryErrorType.NETWORK_ERROR
        
        elif any(keyword in error_msg for keyword in [
            'invalid literal', 'parse', 'json', 'decode', 'format'
        ]):
            return RetryErrorType.PARSE_ERROR
        
        elif any(keyword in error_msg for keyword in [
            'rate limit', 'too many requests', '429', 'quota'
        ]):
            return RetryErrorType.RATE_LIMIT
        
        elif any(keyword in error_msg for keyword in [
            'server error', '500', '502', '503', '504'
        ]):
            return RetryErrorType.SERVER_ERROR
        
        elif 'timeout' in error_msg:
            return RetryErrorType.TIMEOUT_ERROR
        
        else:
            return RetryErrorType.UNKNOWN_ERROR
    
    def calculate_delay(self, attempt: int, error_type: RetryErrorType) -> float:
        """计算重试延迟时间"""
        # 获取错误类型特定配置
        error_config = self.config.error_type_configs.get(error_type, {})
        base_delay = error_config.get('delay_range', (self.config.base_delay, self.config.max_delay))[0]
        max_delay = error_config.get('delay_range', (self.config.base_delay, self.config.max_delay))[1]
        backoff_multiplier = error_config.get('backoff_multiplier', self.config.backoff_multiplier)
        
        # 指数退避计算
        delay = base_delay * (backoff_multiplier ** (attempt - 1))
        
        # 限制最大延迟
        delay = min(delay, max_delay)
        
        # 添加随机抖动
        jitter = delay * self.config.jitter_factor * random.uniform(-1, 1)
        delay += jitter
        
        # 网络健康度调整
        delay *= (2 - self.network_health_score)  # 网络越差，延迟越长
        
        return max(0.1, delay)  # 最小延迟0.1秒
    
    def should_retry(self, attempt: int, error_type: RetryErrorType) -> bool:
        """判断是否应该重试"""
        error_config = self.config.error_type_configs.get(error_type, {})
        max_retries = error_config.get('retries', self.config.max_retries)
        
        return attempt <= max_retries
    
    def update_network_health(self, success: bool, response_time: float):
        """更新网络健康度评分"""
        if success:
            # 成功请求，根据响应时间调整健康度
            if response_time < 200:  # 响应时间 < 200ms
                self.network_health_score = min(1.0, self.network_health_score + 0.05)
            elif response_time < 500:  # 响应时间 < 500ms
                self.network_health_score = min(1.0, self.network_health_score + 0.02)
            else:  # 响应时间 > 500ms
                self.network_health_score = max(0.1, self.network_health_score - 0.01)
        else:
            # 失败请求，降低健康度
            self.network_health_score = max(0.1, self.network_health_score - 0.1)
        
        self.logger.debug(f"网络健康度更新: {self.network_health_score:.2f}")
    
    async def execute_with_retry(
        self, 
        func: Callable, 
        *args, 
        **kwargs
    ) -> Any:
        """
        执行带重试的函数
        
        Args:
            func: 要执行的函数
            *args: 函数参数
            **kwargs: 函数关键字参数
            
        Returns:
            函数执行结果
            
        Raises:
            Exception: 所有重试都失败后抛出最后一个异常
        """
        last_error = None
        start_time = time.time()
        
        for attempt in range(1, self.config.max_retries + 1):
            try:
                self.logger.debug(f"执行重试尝试 {attempt}/{self.config.max_retries}")
                
                # 执行函数
                result = await func(*args, **kwargs)
                
                # 记录成功尝试
                response_time = (time.time() - start_time) * 1000
                self.update_network_health(True, response_time)
                
                retry_attempt = RetryAttempt(
                    attempt_number=attempt,
                    error_type=RetryErrorType.NETWORK_ERROR,  # 成功时使用默认类型
                    error_message="Success",
                    delay_used=0,
                    timestamp=datetime.now(),
                    success=True
                )
                self.retry_history.append(retry_attempt)
                
                if attempt > 1:
                    self.logger.info(f"重试成功（第{attempt}次尝试），响应时间: {response_time:.2f}ms")
                
                return result
                
            except Exception as e:
                last_error = e
                error_type = self.classify_error(e)
                
                # 记录失败尝试
                retry_attempt = RetryAttempt(
                    attempt_number=attempt,
                    error_type=error_type,
                    error_message=str(e),
                    delay_used=0,
                    timestamp=datetime.now(),
                    success=False
                )
                self.retry_history.append(retry_attempt)
                
                self.logger.warning(f"重试尝试 {attempt} 失败: {error_type.value} - {str(e)[:100]}")
                
                # 判断是否应该继续重试
                if not self.should_retry(attempt, error_type):
                    self.logger.error(f"达到最大重试次数，停止重试: {error_type.value}")
                    break
                
                # 计算延迟时间
                delay = self.calculate_delay(attempt, error_type)
                retry_attempt.delay_used = delay
                
                self.logger.debug(f"等待 {delay:.2f} 秒后重试...")
                await asyncio.sleep(delay)
        
        # 更新网络健康度（失败）
        response_time = (time.time() - start_time) * 1000
        self.update_network_health(False, response_time)
        
        # 所有重试都失败
        error_msg = f"所有重试都失败，最后错误: {str(last_error)}"
        self.logger.error(error_msg)
        raise Exception(error_msg) from last_error
    
    def get_retry_statistics(self) -> Dict[str, Any]:
        """获取重试统计信息"""
        if not self.retry_history:
            return {
                'total_attempts': 0,
                'success_rate': 0,
                'average_attempts': 0,
                'error_type_distribution': {},
                'network_health_score': self.network_health_score
            }
        
        total_attempts = len(self.retry_history)
        successful_attempts = sum(1 for attempt in self.retry_history if attempt.success)
        success_rate = successful_attempts / total_attempts if total_attempts > 0 else 0
        
        # 按错误类型统计
        error_type_counts = {}
        for attempt in self.retry_history:
            error_type = attempt.error_type.value
            error_type_counts[error_type] = error_type_counts.get(error_type, 0) + 1
        
        # 计算平均尝试次数（按操作分组）
        operation_groups = {}
        for attempt in self.retry_history:
            # 这里可以根据实际需求调整分组逻辑
            group_key = f"{attempt.timestamp.strftime('%Y-%m-%d %H:%M')}"
            if group_key not in operation_groups:
                operation_groups[group_key] = []
            operation_groups[group_key].append(attempt)
        
        average_attempts = sum(len(group) for group in operation_groups.values()) / len(operation_groups) if operation_groups else 0
        
        # 转换最近的尝试记录为字典格式
        recent_attempts = []
        for attempt in (self.retry_history[-10:] if len(self.retry_history) > 10 else self.retry_history):
            recent_attempts.append({
                'attempt_number': attempt.attempt_number,
                'error_type': attempt.error_type.value,
                'error_message': attempt.error_message,
                'delay_used': attempt.delay_used,
                'timestamp': attempt.timestamp.isoformat(),
                'success': attempt.success
            })
        
        return {
            'total_attempts': total_attempts,
            'success_rate': success_rate,
            'average_attempts': average_attempts,
            'error_type_distribution': error_type_counts,
            'network_health_score': self.network_health_score,
            'recent_attempts': recent_attempts
        }
    
    def reset_statistics(self):
        """重置统计信息"""
        self.retry_history.clear()
        self.network_health_score = 1.0
        self.logger.info("重试统计信息已重置")


# 创建全局实例
smart_retry_manager = SmartRetryManager()
