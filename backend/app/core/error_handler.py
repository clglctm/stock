# 错误处理器
# 功能：提供统一的错误处理、重试机制和降级策略
# 创建时间：2025-01-14

import asyncio
import logging
from typing import Dict, List, Optional, Any, Callable, Type, Union
from datetime import datetime, timedelta
from functools import wraps
import traceback

logger = logging.getLogger(__name__)


class RetryConfig:
    """重试配置"""
    
    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter


class ErrorHandler:
    """错误处理器"""
    
    def __init__(self):
        self.error_stats: Dict[str, Dict[str, Any]] = {}
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}
    
    def record_error(self, operation: str, error: Exception, context: Dict[str, Any] = None):
        """记录错误统计"""
        error_key = f"{operation}:{type(error).__name__}"
        
        if error_key not in self.error_stats:
            self.error_stats[error_key] = {
                'count': 0,
                'last_error': None,
                'first_error': None,
                'contexts': []
            }
        
        stats = self.error_stats[error_key]
        stats['count'] += 1
        stats['last_error'] = datetime.now()
        
        if stats['first_error'] is None:
            stats['first_error'] = datetime.now()
        
        if context:
            stats['contexts'].append(context)
            # 只保留最近10个上下文
            if len(stats['contexts']) > 10:
                stats['contexts'] = stats['contexts'][-10:]
        
        logger.error(f"错误记录: {operation} - {type(error).__name__}: {str(error)}")
    
    def get_error_stats(self, operation: str = None) -> Dict[str, Any]:
        """获取错误统计"""
        if operation:
            return {k: v for k, v in self.error_stats.items() if k.startswith(operation)}
        return self.error_stats
    
    def is_circuit_breaker_open(self, operation: str) -> bool:
        """检查熔断器是否开启"""
        if operation not in self.circuit_breakers:
            return False
        
        breaker = self.circuit_breakers[operation]
        if breaker['state'] == 'open':
            # 检查是否可以尝试恢复
            if datetime.now() - breaker['last_failure'] > timedelta(seconds=breaker['timeout']):
                breaker['state'] = 'half_open'
                return False
            return True
        
        return False
    
    def record_circuit_breaker_failure(self, operation: str, timeout: int = 60):
        """记录熔断器失败"""
        if operation not in self.circuit_breakers:
            self.circuit_breakers[operation] = {
                'state': 'closed',
                'failure_count': 0,
                'last_failure': None,
                'timeout': timeout
            }
        
        breaker = self.circuit_breakers[operation]
        breaker['failure_count'] += 1
        breaker['last_failure'] = datetime.now()
        
        # 如果失败次数超过阈值，开启熔断器
        if breaker['failure_count'] >= 5:
            breaker['state'] = 'open'
            logger.warning(f"熔断器开启: {operation}")
    
    def record_circuit_breaker_success(self, operation: str):
        """记录熔断器成功"""
        if operation in self.circuit_breakers:
            breaker = self.circuit_breakers[operation]
            breaker['state'] = 'closed'
            breaker['failure_count'] = 0
            logger.info(f"熔断器关闭: {operation}")


def retry_on_failure(
    retry_config: RetryConfig = None,
    exceptions: tuple = (Exception,),
    operation: str = None
):
    """重试装饰器"""
    if retry_config is None:
        retry_config = RetryConfig()
    
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            error_handler = get_error_handler()
            last_exception = None
            
            for attempt in range(retry_config.max_attempts):
                try:
                    # 检查熔断器
                    if operation and error_handler.is_circuit_breaker_open(operation):
                        raise Exception(f"熔断器开启: {operation}")
                    
                    result = await func(*args, **kwargs)
                    
                    # 记录成功
                    if operation:
                        error_handler.record_circuit_breaker_success(operation)
                    
                    return result
                    
                except exceptions as e:
                    last_exception = e
                    
                    # 记录错误
                    if operation:
                        error_handler.record_error(operation, e, {
                            'attempt': attempt + 1,
                            'args': str(args)[:100],
                            'kwargs': str(kwargs)[:100]
                        })
                        error_handler.record_circuit_breaker_failure(operation)
                    
                    # 如果是最后一次尝试，直接抛出异常
                    if attempt == retry_config.max_attempts - 1:
                        break
                    
                    # 计算延迟时间
                    delay = min(
                        retry_config.base_delay * (retry_config.exponential_base ** attempt),
                        retry_config.max_delay
                    )
                    
                    # 添加抖动
                    if retry_config.jitter:
                        import random
                        delay *= (0.5 + random.random() * 0.5)
                    
                    logger.warning(f"重试 {operation or func.__name__} 第 {attempt + 1} 次，延迟 {delay:.2f}s")
                    await asyncio.sleep(delay)
            
            # 所有重试都失败了
            logger.error(f"重试失败: {operation or func.__name__}，已尝试 {retry_config.max_attempts} 次")
            raise last_exception
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            error_handler = get_error_handler()
            last_exception = None
            
            for attempt in range(retry_config.max_attempts):
                try:
                    # 检查熔断器
                    if operation and error_handler.is_circuit_breaker_open(operation):
                        raise Exception(f"熔断器开启: {operation}")
                    
                    result = func(*args, **kwargs)
                    
                    # 记录成功
                    if operation:
                        error_handler.record_circuit_breaker_success(operation)
                    
                    return result
                    
                except exceptions as e:
                    last_exception = e
                    
                    # 记录错误
                    if operation:
                        error_handler.record_error(operation, e, {
                            'attempt': attempt + 1,
                            'args': str(args)[:100],
                            'kwargs': str(kwargs)[:100]
                        })
                        error_handler.record_circuit_breaker_failure(operation)
                    
                    # 如果是最后一次尝试，直接抛出异常
                    if attempt == retry_config.max_attempts - 1:
                        break
                    
                    # 计算延迟时间
                    delay = min(
                        retry_config.base_delay * (retry_config.exponential_base ** attempt),
                        retry_config.max_delay
                    )
                    
                    # 添加抖动
                    if retry_config.jitter:
                        import random
                        delay *= (0.5 + random.random() * 0.5)
                    
                    logger.warning(f"重试 {operation or func.__name__} 第 {attempt + 1} 次，延迟 {delay:.2f}s")
                    import time
                    time.sleep(delay)
            
            # 所有重试都失败了
            logger.error(f"重试失败: {operation or func.__name__}，已尝试 {retry_config.max_attempts} 次")
            raise last_exception
        
        # 根据函数类型返回相应的包装器
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def fallback_on_failure(fallback_func: Callable, exceptions: tuple = (Exception,)):
    """降级装饰器"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except exceptions as e:
                logger.warning(f"主函数失败，使用降级函数: {func.__name__} - {str(e)}")
                return await fallback_func(*args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except exceptions as e:
                logger.warning(f"主函数失败，使用降级函数: {func.__name__} - {str(e)}")
                return fallback_func(*args, **kwargs)
        
        # 根据函数类型返回相应的包装器
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def handle_errors(
    operation: str = None,
    log_level: int = logging.ERROR,
    return_default: Any = None
):
    """错误处理装饰器"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()
                if operation:
                    error_handler.record_error(operation, e)
                
                logger.log(log_level, f"操作失败: {operation or func.__name__} - {str(e)}")
                logger.debug(f"错误详情: {traceback.format_exc()}")
                
                if return_default is not None:
                    return return_default
                raise e
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()
                if operation:
                    error_handler.record_error(operation, e)
                
                logger.log(log_level, f"操作失败: {operation or func.__name__} - {str(e)}")
                logger.debug(f"错误详情: {traceback.format_exc()}")
                
                if return_default is not None:
                    return return_default
                raise e
        
        # 根据函数类型返回相应的包装器
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# 全局错误处理器实例
_error_handler = None

def get_error_handler() -> ErrorHandler:
    """获取错误处理器实例"""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler


# 预定义的重试配置
class RetryConfigs:
    """重试配置常量"""
    FAST = RetryConfig(max_attempts=2, base_delay=0.5, max_delay=5.0)
    STANDARD = RetryConfig(max_attempts=3, base_delay=1.0, max_delay=30.0)
    SLOW = RetryConfig(max_attempts=5, base_delay=2.0, max_delay=60.0)
    NETWORK = RetryConfig(max_attempts=3, base_delay=1.0, max_delay=10.0, exponential_base=1.5)
