"""
批量更新错误处理器
==================

专门处理批量更新过程中的各种错误，包括：
1. 数据获取错误
2. 计算错误
3. 数据库更新错误
4. 任务超时
5. 系统资源不足

作者: 股票分析大师团队
版本: v3.3
创建时间: 2025-01-15
"""

import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass

from app.services.error_handler import ErrorContext, ErrorInfo
from app.services.user_feedback import magic_sort_feedback_service

logger = logging.getLogger(__name__)


class BatchUpdateErrorType(Enum):
    """批量更新错误类型"""
    DATA_FETCH_ERROR = "data_fetch_error"
    CALCULATION_ERROR = "calculation_error"
    DATABASE_ERROR = "database_error"
    TASK_TIMEOUT = "task_timeout"
    RESOURCE_LIMIT = "resource_limit"
    NETWORK_ERROR = "network_error"
    VALIDATION_ERROR = "validation_error"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class BatchUpdateError:
    """批量更新错误信息"""
    error_type: BatchUpdateErrorType
    stock_code: str
    stage: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = None
    retry_count: int = 0
    max_retries: int = 3
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class BatchUpdateErrorHandler:
    """批量更新错误处理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_counts = {}  # 错误计数
        self.error_history = []  # 错误历史
        self.max_history_size = 1000
        
        # 错误处理策略
        self.error_strategies = {
            BatchUpdateErrorType.DATA_FETCH_ERROR: self._handle_data_fetch_error,
            BatchUpdateErrorType.CALCULATION_ERROR: self._handle_calculation_error,
            BatchUpdateErrorType.DATABASE_ERROR: self._handle_database_error,
            BatchUpdateErrorType.TASK_TIMEOUT: self._handle_task_timeout,
            BatchUpdateErrorType.RESOURCE_LIMIT: self._handle_resource_limit,
            BatchUpdateErrorType.NETWORK_ERROR: self._handle_network_error,
            BatchUpdateErrorType.VALIDATION_ERROR: self._handle_validation_error,
            BatchUpdateErrorType.UNKNOWN_ERROR: self._handle_unknown_error
        }
        
        self.logger.info("批量更新错误处理器初始化完成")
    
    def handle_error(self, error: BatchUpdateError, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        处理批量更新错误
        
        Args:
            error: 错误信息
            context: 上下文信息
            
        Returns:
            Dict[str, Any]: 处理结果
        """
        try:
            # 记录错误
            self._record_error(error)
            
            # 更新错误计数
            self._update_error_count(error.error_type)
            
            # 获取处理策略
            handler = self.error_strategies.get(error.error_type, self._handle_unknown_error)
            
            # 执行处理策略
            result = handler(error, context or {})
            
            # 创建用户反馈
            self._create_user_feedback(error, result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"处理批量更新错误失败: {str(e)}")
            return {
                'should_retry': False,
                'should_skip': True,
                'should_stop': False,
                'user_message': f'处理错误时发生异常: {str(e)}',
                'technical_message': str(e),
                'error_code': 'BATCH_ERROR_HANDLER_FAILED'
            }
    
    def _record_error(self, error: BatchUpdateError):
        """记录错误到历史"""
        self.error_history.append(error)
        
        # 限制历史记录大小
        if len(self.error_history) > self.max_history_size:
            self.error_history = self.error_history[-self.max_history_size:]
    
    def _update_error_count(self, error_type: BatchUpdateErrorType):
        """更新错误计数"""
        if error_type not in self.error_counts:
            self.error_counts[error_type] = 0
        self.error_counts[error_type] += 1
    
    def _handle_data_fetch_error(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理数据获取错误"""
        self.logger.warning(f"数据获取错误: {error.stock_code} - {error.message}")
        
        # 检查重试次数
        if error.retry_count < error.max_retries:
            return {
                'should_retry': True,
                'should_skip': False,
                'should_stop': False,
                'retry_delay': min(2 ** error.retry_count, 30),  # 指数退避，最大30秒
                'user_message': f'股票 {error.stock_code} 数据获取失败，正在重试...',
                'technical_message': error.message,
                'error_code': 'DATA_FETCH_RETRY'
            }
        else:
            return {
                'should_retry': False,
                'should_skip': True,
                'should_stop': False,
                'user_message': f'股票 {error.stock_code} 数据获取失败，已跳过',
                'technical_message': f'重试次数已达上限: {error.message}',
                'error_code': 'DATA_FETCH_FAILED'
            }
    
    def _handle_calculation_error(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理计算错误"""
        self.logger.warning(f"计算错误: {error.stock_code} - {error.message}")
        
        return {
            'should_retry': False,
            'should_skip': True,
            'should_stop': False,
            'user_message': f'股票 {error.stock_code} 指标计算失败，已跳过',
            'technical_message': error.message,
            'error_code': 'CALCULATION_FAILED'
        }
    
    def _handle_database_error(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理数据库错误"""
        self.logger.error(f"数据库错误: {error.stock_code} - {error.message}")
        
        # 检查是否是连接错误
        if 'connection' in error.message.lower() or 'timeout' in error.message.lower():
            return {
                'should_retry': True,
                'should_skip': False,
                'should_stop': False,
                'retry_delay': 5,
                'user_message': f'数据库连接异常，正在重试...',
                'technical_message': error.message,
                'error_code': 'DATABASE_CONNECTION_RETRY'
            }
        else:
            return {
                'should_retry': False,
                'should_skip': True,
                'should_stop': False,
                'user_message': f'股票 {error.stock_code} 数据库更新失败，已跳过',
                'technical_message': error.message,
                'error_code': 'DATABASE_UPDATE_FAILED'
            }
    
    def _handle_task_timeout(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理任务超时错误"""
        self.logger.error(f"任务超时: {error.stock_code} - {error.message}")
        
        return {
            'should_retry': False,
            'should_skip': True,
            'should_stop': False,
            'user_message': f'股票 {error.stock_code} 处理超时，已跳过',
            'technical_message': error.message,
            'error_code': 'TASK_TIMEOUT'
        }
    
    def _handle_resource_limit(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理资源限制错误"""
        self.logger.error(f"资源限制: {error.stock_code} - {error.message}")
        
        return {
            'should_retry': False,
            'should_skip': True,
            'should_stop': True,  # 资源不足时停止整个任务
            'user_message': '系统资源不足，批量更新已停止',
            'technical_message': error.message,
            'error_code': 'RESOURCE_LIMIT_EXCEEDED'
        }
    
    def _handle_network_error(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理网络错误"""
        self.logger.warning(f"网络错误: {error.stock_code} - {error.message}")
        
        # 检查重试次数
        if error.retry_count < error.max_retries:
            return {
                'should_retry': True,
                'should_skip': False,
                'should_stop': False,
                'retry_delay': min(3 ** error.retry_count, 60),  # 网络错误重试间隔更长
                'user_message': f'网络连接异常，正在重试...',
                'technical_message': error.message,
                'error_code': 'NETWORK_RETRY'
            }
        else:
            return {
                'should_retry': False,
                'should_skip': True,
                'should_stop': False,
                'user_message': f'股票 {error.stock_code} 网络连接失败，已跳过',
                'technical_message': f'网络重试次数已达上限: {error.message}',
                'error_code': 'NETWORK_FAILED'
            }
    
    def _handle_validation_error(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理验证错误"""
        self.logger.warning(f"验证错误: {error.stock_code} - {error.message}")
        
        return {
            'should_retry': False,
            'should_skip': True,
            'should_stop': False,
            'user_message': f'股票 {error.stock_code} 数据验证失败，已跳过',
            'technical_message': error.message,
            'error_code': 'VALIDATION_FAILED'
        }
    
    def _handle_unknown_error(self, error: BatchUpdateError, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理未知错误"""
        self.logger.error(f"未知错误: {error.stock_code} - {error.message}")
        
        return {
            'should_retry': False,
            'should_skip': True,
            'should_stop': False,
            'user_message': f'股票 {error.stock_code} 处理失败，已跳过',
            'technical_message': error.message,
            'error_code': 'UNKNOWN_ERROR'
        }
    
    def _create_user_feedback(self, error: BatchUpdateError, result: Dict[str, Any]):
        """创建用户反馈"""
        try:
            if result.get('should_stop', False):
                # 任务停止级别的错误
                magic_sort_feedback_service.create_error_feedback(
                    title="批量更新任务已停止",
                    content=f"由于以下原因，批量更新任务已停止：\n\n" \
                           f"股票: {error.stock_code}\n" \
                           f"阶段: {error.stage}\n" \
                           f"错误: {result.get('user_message', error.message)}\n\n" \
                           f"请检查系统状态后重新启动任务。",
                    error_code=result.get('error_code', 'UNKNOWN')
                )
            elif result.get('should_skip', False):
                # 跳过级别的错误
                magic_sort_feedback_service.create_warning_feedback(
                    title=f"股票 {error.stock_code} 处理失败",
                    content=f"股票 {error.stock_code} 在 {error.stage} 阶段处理失败：\n\n" \
                           f"{result.get('user_message', error.message)}\n\n" \
                           f"该股票已跳过，批量更新将继续处理其他股票。"
                )
        except Exception as e:
            self.logger.error(f"创建用户反馈失败: {str(e)}")
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """获取错误统计信息"""
        try:
            # 按错误类型统计
            error_type_stats = {}
            for error_type, count in self.error_counts.items():
                error_type_stats[error_type.value] = count
            
            # 按股票统计
            stock_error_stats = {}
            for error in self.error_history:
                if error.stock_code not in stock_error_stats:
                    stock_error_stats[error.stock_code] = 0
                stock_error_stats[error.stock_code] += 1
            
            # 按阶段统计
            stage_error_stats = {}
            for error in self.error_history:
                if error.stage not in stage_error_stats:
                    stage_error_stats[error.stage] = 0
                stage_error_stats[error.stage] += 1
            
            # 最近错误
            recent_errors = self.error_history[-10:] if self.error_history else []
            
            return {
                'total_errors': len(self.error_history),
                'error_type_stats': error_type_stats,
                'stock_error_stats': stock_error_stats,
                'stage_error_stats': stage_error_stats,
                'recent_errors': [
                    {
                        'stock_code': error.stock_code,
                        'stage': error.stage,
                        'error_type': error.error_type.value,
                        'message': error.message,
                        'timestamp': error.timestamp.isoformat(),
                        'retry_count': error.retry_count
                    }
                    for error in recent_errors
                ]
            }
            
        except Exception as e:
            self.logger.error(f"获取错误统计失败: {str(e)}")
            return {}
    
    def clear_error_history(self):
        """清除错误历史"""
        self.error_history.clear()
        self.error_counts.clear()
        self.logger.info("错误历史已清除")
    
    def should_stop_task(self, error_threshold: int = 50) -> bool:
        """判断是否应该停止任务"""
        try:
            # 如果错误数量超过阈值
            if len(self.error_history) > error_threshold:
                return True
            
            # 如果资源限制错误过多
            resource_errors = self.error_counts.get(BatchUpdateErrorType.RESOURCE_LIMIT, 0)
            if resource_errors > 5:
                return True
            
            # 如果数据库错误过多
            db_errors = self.error_counts.get(BatchUpdateErrorType.DATABASE_ERROR, 0)
            if db_errors > 20:
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"判断是否停止任务失败: {str(e)}")
            return False


# 创建全局批量更新错误处理器实例
batch_update_error_handler = BatchUpdateErrorHandler()
