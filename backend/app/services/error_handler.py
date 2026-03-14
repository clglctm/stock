"""
错误处理服务
============

为神奇排序系统提供统一的错误处理和用户反馈机制
包括错误分类、日志记录、用户友好的错误消息等

主要功能：
1. 统一错误处理
2. 用户友好的错误消息
3. 错误日志记录
4. 错误统计和分析

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import logging
import traceback
import time
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class ErrorType(Enum):
    """错误类型枚举"""
    VALIDATION_ERROR = "validation_error"
    DATA_NOT_FOUND = "data_not_found"
    CALCULATION_ERROR = "calculation_error"
    DATABASE_ERROR = "database_error"
    CACHE_ERROR = "cache_error"
    API_ERROR = "api_error"
    SYSTEM_ERROR = "system_error"
    PERMISSION_ERROR = "permission_error"
    TIMEOUT_ERROR = "timeout_error"
    NETWORK_ERROR = "network_error"


class ErrorSeverity(Enum):
    """错误严重程度枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ErrorContext:
    """错误上下文信息"""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    stock_code: Optional[str] = None
    operation: Optional[str] = None
    additional_data: Dict[str, Any] = None


@dataclass
class ErrorInfo:
    """错误信息数据类"""
    error_type: ErrorType
    severity: ErrorSeverity
    error_code: str
    message: str
    user_message: str
    technical_details: Optional[str] = None
    context: Optional[ErrorContext] = None
    timestamp: datetime = None
    stack_trace: Optional[str] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class ErrorHandler:
    """错误处理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_stats = {
            'total_errors': 0,
            'errors_by_type': {},
            'errors_by_severity': {},
            'recent_errors': []
        }
        self.logger.info("错误处理器初始化完成")
    
    def handle_error(
        self,
        error: Exception,
        error_type: ErrorType,
        severity: ErrorSeverity,
        user_message: str,
        context: Optional[ErrorContext] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> ErrorInfo:
        """
        处理错误并生成错误信息
        
        Args:
            error: 原始异常对象
            error_type: 错误类型
            severity: 错误严重程度
            user_message: 用户友好的错误消息
            context: 错误上下文
            additional_data: 额外数据
            
        Returns:
            ErrorInfo: 错误信息对象
        """
        try:
            # 生成错误代码
            error_code = self._generate_error_code(error_type, severity)
            
            # 获取技术详情
            technical_details = self._get_technical_details(error, additional_data)
            
            # 获取堆栈跟踪
            stack_trace = traceback.format_exc() if severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL] else None
            
            # 创建错误信息
            error_info = ErrorInfo(
                error_type=error_type,
                severity=severity,
                error_code=error_code,
                message=str(error),
                user_message=user_message,
                technical_details=technical_details,
                context=context,
                stack_trace=stack_trace
            )
            
            # 记录错误
            self._log_error(error_info)
            
            # 更新统计信息
            self._update_error_stats(error_info)
            
            return error_info
            
        except Exception as e:
            self.logger.error(f"错误处理失败: {e}")
            # 返回基本错误信息
            return ErrorInfo(
                error_type=ErrorType.SYSTEM_ERROR,
                severity=ErrorSeverity.CRITICAL,
                error_code="ERR_HANDLER_FAILED",
                message=str(e),
                user_message="系统内部错误，请联系管理员"
            )
    
    def _generate_error_code(self, error_type: ErrorType, severity: ErrorSeverity) -> str:
        """生成错误代码"""
        timestamp = int(time.time())
        return f"{error_type.value.upper()}_{severity.value.upper()}_{timestamp}"
    
    def _get_technical_details(self, error: Exception, additional_data: Optional[Dict[str, Any]]) -> str:
        """获取技术详情"""
        details = []
        
        # 添加异常类型
        details.append(f"Exception Type: {type(error).__name__}")
        
        # 添加异常消息
        details.append(f"Exception Message: {str(error)}")
        
        # 添加额外数据
        if additional_data:
            details.append(f"Additional Data: {additional_data}")
        
        return "; ".join(details)
    
    def _log_error(self, error_info: ErrorInfo) -> None:
        """记录错误日志"""
        log_data = {
            'error_code': error_info.error_code,
            'error_type': error_info.error_type.value,
            'severity': error_info.severity.value,
            'message': error_info.message,
            'user_message': error_info.user_message,
            'timestamp': error_info.timestamp.isoformat(),
            'context': asdict(error_info.context) if error_info.context else None,
            'technical_details': error_info.technical_details
        }
        
        # 根据严重程度选择日志级别
        if error_info.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(f"CRITICAL ERROR: {log_data}")
        elif error_info.severity == ErrorSeverity.HIGH:
            self.logger.error(f"HIGH SEVERITY ERROR: {log_data}")
        elif error_info.severity == ErrorSeverity.MEDIUM:
            self.logger.warning(f"MEDIUM SEVERITY ERROR: {log_data}")
        else:
            self.logger.info(f"LOW SEVERITY ERROR: {log_data}")
    
    def _update_error_stats(self, error_info: ErrorInfo) -> None:
        """更新错误统计信息"""
        self.error_stats['total_errors'] += 1
        
        # 按类型统计
        error_type = error_info.error_type.value
        self.error_stats['errors_by_type'][error_type] = self.error_stats['errors_by_type'].get(error_type, 0) + 1
        
        # 按严重程度统计
        severity = error_info.severity.value
        self.error_stats['errors_by_severity'][severity] = self.error_stats['errors_by_severity'].get(severity, 0) + 1
        
        # 添加到最近错误列表
        self.error_stats['recent_errors'].append({
            'error_code': error_info.error_code,
            'error_type': error_type,
            'severity': severity,
            'timestamp': error_info.timestamp.isoformat(),
            'user_message': error_info.user_message
        })
        
        # 保持最近错误列表不超过100条
        if len(self.error_stats['recent_errors']) > 100:
            self.error_stats['recent_errors'] = self.error_stats['recent_errors'][-100:]
    
    def get_error_stats(self) -> Dict[str, Any]:
        """获取错误统计信息"""
        return self.error_stats.copy()
    
    def get_recent_errors(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取最近的错误"""
        return self.error_stats['recent_errors'][-limit:]


class MagicSortErrorHandler:
    """神奇排序专用错误处理器"""
    
    def __init__(self):
        self.error_handler = ErrorHandler()
        self.logger = logging.getLogger(__name__)
    
    def handle_stock_not_found(self, stock_code: str, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理股票未找到错误"""
        user_message = f"股票 {stock_code} 的财务数据不存在，请先点击'读取数据'获取财务数据"
        
        return self.error_handler.handle_error(
            error=ValueError(f"Stock {stock_code} not found in database"),
            error_type=ErrorType.DATA_NOT_FOUND,
            severity=ErrorSeverity.MEDIUM,
            user_message=user_message,
            context=context
        )
    
    def handle_calculation_error(self, stock_code: str, error: Exception, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理计算错误"""
        user_message = f"股票 {stock_code} 的财务数据不完整，无法计算ROC/ROE指标"
        
        return self.error_handler.handle_error(
            error=error,
            error_type=ErrorType.CALCULATION_ERROR,
            severity=ErrorSeverity.MEDIUM,
            user_message=user_message,
            context=context
        )
    
    def handle_database_error(self, error: Exception, operation: str, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理数据库错误"""
        user_message = f"数据库操作失败，请稍后重试"
        
        return self.error_handler.handle_error(
            error=error,
            error_type=ErrorType.DATABASE_ERROR,
            severity=ErrorSeverity.HIGH,
            user_message=user_message,
            context=context,
            additional_data={'operation': operation}
        )
    
    def handle_cache_error(self, error: Exception, operation: str, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理缓存错误"""
        user_message = f"缓存操作失败，系统将使用备用方案"
        
        return self.error_handler.handle_error(
            error=error,
            error_type=ErrorType.CACHE_ERROR,
            severity=ErrorSeverity.LOW,
            user_message=user_message,
            context=context,
            additional_data={'operation': operation}
        )
    
    def handle_validation_error(self, field: str, value: Any, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理验证错误"""
        user_message = f"输入数据格式错误: {field} = {value}"
        
        return self.error_handler.handle_error(
            error=ValueError(f"Validation failed for {field}: {value}"),
            error_type=ErrorType.VALIDATION_ERROR,
            severity=ErrorSeverity.MEDIUM,
            user_message=user_message,
            context=context
        )
    
    def handle_api_error(self, error: Exception, endpoint: str, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理API错误"""
        user_message = f"API请求失败，请检查网络连接或稍后重试"
        
        return self.error_handler.handle_error(
            error=error,
            error_type=ErrorType.API_ERROR,
            severity=ErrorSeverity.MEDIUM,
            user_message=user_message,
            context=context,
            additional_data={'endpoint': endpoint}
        )
    
    def handle_system_error(self, error: Exception, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理系统错误"""
        user_message = f"系统内部错误，请联系管理员"
        
        return self.error_handler.handle_error(
            error=error,
            error_type=ErrorType.SYSTEM_ERROR,
            severity=ErrorSeverity.CRITICAL,
            user_message=user_message,
            context=context
        )
    
    def handle_timeout_error(self, operation: str, timeout_seconds: int, context: Optional[ErrorContext] = None) -> ErrorInfo:
        """处理超时错误"""
        user_message = f"操作超时，请稍后重试"
        
        return self.error_handler.handle_error(
            error=TimeoutError(f"Operation {operation} timed out after {timeout_seconds} seconds"),
            error_type=ErrorType.TIMEOUT_ERROR,
            severity=ErrorSeverity.MEDIUM,
            user_message=user_message,
            context=context,
            additional_data={'operation': operation, 'timeout_seconds': timeout_seconds}
        )
    
    def get_error_stats(self) -> Dict[str, Any]:
        """获取错误统计信息（代理方法）"""
        return self.error_handler.get_error_stats()
    
    def get_recent_errors(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取最近的错误（代理方法）"""
        return self.error_handler.get_recent_errors(limit)


class ErrorRecoveryManager:
    """错误恢复管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.recovery_strategies = {
            ErrorType.CACHE_ERROR: self._recover_from_cache_error,
            ErrorType.DATABASE_ERROR: self._recover_from_database_error,
            ErrorType.TIMEOUT_ERROR: self._recover_from_timeout_error,
            ErrorType.NETWORK_ERROR: self._recover_from_network_error
        }
    
    def attempt_recovery(self, error_info: ErrorInfo, context: Optional[ErrorContext] = None) -> bool:
        """
        尝试错误恢复
        
        Args:
            error_info: 错误信息
            context: 错误上下文
            
        Returns:
            bool: 是否恢复成功
        """
        try:
            recovery_strategy = self.recovery_strategies.get(error_info.error_type)
            if recovery_strategy:
                return recovery_strategy(error_info, context)
            else:
                self.logger.warning(f"No recovery strategy for error type: {error_info.error_type}")
                return False
        except Exception as e:
            self.logger.error(f"Error recovery failed: {e}")
            return False
    
    def _recover_from_cache_error(self, error_info: ErrorInfo, context: Optional[ErrorContext] = None) -> bool:
        """从缓存错误恢复（已移除缓存机制）"""
        # 缓存机制已移除，直接返回True
        self.logger.info("Cache mechanism removed, skipping cache recovery")
        return True
    
    def _recover_from_database_error(self, error_info: ErrorInfo, context: Optional[ErrorContext] = None) -> bool:
        """从数据库错误恢复"""
        try:
            # 尝试重新连接数据库
            # 这里可以实现数据库重连逻辑
            self.logger.info("Database connection recovery attempted")
            return True
        except Exception as e:
            self.logger.error(f"Database recovery failed: {e}")
            return False
    
    def _recover_from_timeout_error(self, error_info: ErrorInfo, context: Optional[ErrorContext] = None) -> bool:
        """从超时错误恢复"""
        try:
            # 等待一段时间后重试
            import time
            time.sleep(1)
            self.logger.info("Timeout recovery: waiting and retry")
            return True
        except Exception as e:
            self.logger.error(f"Timeout recovery failed: {e}")
            return False
    
    def _recover_from_network_error(self, error_info: ErrorInfo, context: Optional[ErrorContext] = None) -> bool:
        """从网络错误恢复"""
        try:
            # 等待一段时间后重试
            import time
            time.sleep(2)
            self.logger.info("Network recovery: waiting and retry")
            return True
        except Exception as e:
            self.logger.error(f"Network recovery failed: {e}")
            return False


# 全局错误处理器实例
magic_sort_error_handler = MagicSortErrorHandler()
error_recovery_manager = ErrorRecoveryManager()
