"""
神奇排序错误处理器
================

专门用于神奇排序批量更新的错误处理：
1. 错误分类和统计
2. 详细错误信息收集
3. 智能错误分析
4. 改进建议生成

特点：
- 智能错误分类
- 详细的错误统计
- 错误趋势分析
- 自动改进建议

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from collections import defaultdict
import threading

logger = logging.getLogger(__name__)


@dataclass
class ErrorRecord:
    """错误记录数据类"""
    task_id: str
    stock_code: str
    stage: str
    error_type: str
    error_message: str
    timestamp: datetime
    retry_count: int = 0
    suggestion: Optional[str] = None


@dataclass
class ErrorStatistics:
    """错误统计数据类"""
    total_errors: int
    error_types: Dict[str, int]
    stage_errors: Dict[str, int]
    recent_errors: List[ErrorRecord]
    error_trend: Dict[str, int]  # 按小时统计错误趋势


class MagicSortErrorHandler:
    """
    神奇排序错误处理器
    
    专门用于处理神奇排序批量更新过程中的错误
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._error_storage = {}  # 存储错误数据
        self._lock = threading.Lock()  # 线程锁
        
        # 错误分类定义
        self.error_categories = {
            'network': {
                'name': '网络连接错误',
                'description': '网络超时、连接失败、API限制等',
                'icon': '🌐',
                'color': '#ff9800',
                'examples': ['网络超时', '连接失败', 'API限制', '服务器无响应']
            },
            'data': {
                'name': '数据格式错误',
                'description': '数据格式不正确、字段缺失、解析失败等',
                'icon': '📊',
                'color': '#2196f3',
                'examples': ['数据格式错误', '字段缺失', '数据类型不匹配', 'JSON解析失败']
            },
            'calculation': {
                'name': '计算错误',
                'description': 'ROC/ROE计算失败、分母为零、数值溢出等',
                'icon': '🧮',
                'color': '#9c27b0',
                'examples': ['分母为零', '计算异常', '数值溢出', '公式错误']
            },
            'database': {
                'name': '数据库错误',
                'description': '数据库连接失败、事务回滚、约束违反等',
                'icon': '🗄️',
                'color': '#f44336',
                'examples': ['连接失败', '事务回滚', '约束违反', 'SQL错误']
            },
            'validation': {
                'name': '数据验证错误',
                'description': '必填字段缺失、数据范围错误、格式验证失败等',
                'icon': '✅',
                'color': '#4caf50',
                'examples': ['必填字段缺失', '数据范围错误', '格式验证失败', '业务规则违反']
            },
            'processing': {
                'name': '处理错误',
                'description': '处理过程中的异常、内存不足、超时等',
                'icon': '⚙️',
                'color': '#607d8b',
                'examples': ['处理异常', '内存不足', '处理超时', '系统错误']
            },
            'other': {
                'name': '其他错误',
                'description': '未知错误、系统异常、配置错误等',
                'icon': '❓',
                'color': '#795548',
                'examples': ['未知错误', '系统异常', '配置错误', '未分类错误']
            }
        }
        
        self.logger.info("神奇排序错误处理器初始化完成")

    def reset_statistics(self) -> None:
        """重置错误统计"""
        try:
            with self._lock:
                self._error_storage.clear()
                self.logger.info("错误统计已重置")
        except Exception as e:
            self.logger.error(f"重置错误统计失败: {e}")

    def record_error(
        self,
        task_id: str,
        stock_code: str,
        stage: str,
        error_message: str,
        error_type: str = 'other'
    ) -> None:
        """
        记录错误
        
        Args:
            task_id: 任务ID
            stock_code: 股票代码
            stage: 阶段
            error_message: 错误信息
            error_type: 错误类型
        """
        try:
            with self._lock:
                # 初始化任务错误存储
                if task_id not in self._error_storage:
                    self._error_storage[task_id] = []
                
                # 创建错误记录
                error_record = ErrorRecord(
                    task_id=task_id,
                    stock_code=stock_code,
                    stage=stage,
                    error_type=error_type,
                    error_message=error_message,
                    timestamp=datetime.utcnow(),
                    suggestion=self._generate_suggestion(error_type, error_message)
                )
                
                # 添加到存储
                self._error_storage[task_id].append(error_record)
                
                # 保持最近1000个错误记录
                if len(self._error_storage[task_id]) > 1000:
                    self._error_storage[task_id] = self._error_storage[task_id][-1000:]
                
                self.logger.debug(f"记录错误: {task_id}/{stock_code}/{stage}/{error_type}")
                
        except Exception as e:
            self.logger.error(f"记录错误失败: {e}")

    def _generate_suggestion(self, error_type: str, error_message: str) -> str:
        """
        生成改进建议
        
        Args:
            error_type: 错误类型
            error_message: 错误信息
            
        Returns:
            str: 改进建议
        """
        try:
            suggestions = {
                'network': [
                    '检查网络连接状态',
                    '增加重试机制和超时设置',
                    '优化API调用频率避免限制',
                    '考虑使用多个数据源作为备份'
                ],
                'data': [
                    '增强数据验证和清洗机制',
                    '完善数据源适配器处理格式变化',
                    '添加数据完整性检查',
                    '优化数据解析逻辑'
                ],
                'calculation': [
                    '增加计算前的数据有效性检查',
                    '优化ROC/ROE计算公式处理边界情况',
                    '添加数值范围验证',
                    '实现计算异常的安全处理'
                ],
                'database': [
                    '优化数据库连接池配置',
                    '增加数据库事务重试机制',
                    '检查数据库约束和索引',
                    '优化SQL查询性能'
                ],
                'validation': [
                    '完善数据验证规则',
                    '增加缺失数据的自动填充机制',
                    '优化业务规则验证逻辑',
                    '添加数据质量评估'
                ],
                'processing': [
                    '优化处理逻辑减少异常',
                    '增加内存使用监控',
                    '实现处理超时机制',
                    '添加系统资源检查'
                ],
                'other': [
                    '检查系统配置和依赖',
                    '增加详细日志记录',
                    '实现错误监控和告警',
                    '优化异常处理机制'
                ]
            }
            
            type_suggestions = suggestions.get(error_type, suggestions['other'])
            return type_suggestions[0] if type_suggestions else '请检查系统配置和日志'
            
        except Exception as e:
            self.logger.error(f"生成改进建议失败: {e}")
            return '请联系技术支持'

    def _categorize_error(self, error_message: str) -> str:
        """
        自动分类错误
        
        Args:
            error_message: 错误信息
            
        Returns:
            str: 错误类型
        """
        try:
            error_lower = error_message.lower()
            
            # 网络相关错误
            if any(keyword in error_lower for keyword in ['网络', 'timeout', '连接', 'connection', 'api限制']):
                return 'network'
            
            # 数据相关错误
            elif any(keyword in error_lower for keyword in ['数据', '格式', '解析', 'parse', 'json']):
                return 'data'
            
            # 计算相关错误
            elif any(keyword in error_lower for keyword in ['计算', '分母', '除零', 'calculation', 'division']):
                return 'calculation'
            
            # 数据库相关错误
            elif any(keyword in error_lower for keyword in ['数据库', 'sql', '事务', 'database', 'transaction']):
                return 'database'
            
            # 验证相关错误
            elif any(keyword in error_lower for keyword in ['验证', '必填', '缺失', 'validation', 'required']):
                return 'validation'
            
            # 处理相关错误
            elif any(keyword in error_lower for keyword in ['处理', '内存', '超时', 'processing', 'memory']):
                return 'processing'
            
            else:
                return 'other'
                
        except Exception as e:
            self.logger.error(f"错误分类失败: {e}")
            return 'other'

    def get_task_errors(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务错误详情
        
        Args:
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 错误详情
        """
        try:
            with self._lock:
                if task_id not in self._error_storage:
                    return {
                        'task_id': task_id,
                        'total_errors': 0,
                        'error_types': {},
                        'stage_errors': {},
                        'detailed_errors': [],
                        'recommendations': []
                    }
                
                errors = self._error_storage[task_id]
                
                # 统计错误类型
                error_types = defaultdict(int)
                stage_errors = defaultdict(int)
                
                detailed_errors = []
                for error in errors:
                    error_types[error.error_type] += 1
                    stage_errors[error.stage] += 1
                    
                    detailed_errors.append({
                        'stock_code': error.stock_code,
                        'stage': error.stage,
                        'error_type': error.error_type,
                        'error_message': error.error_message,
                        'timestamp': error.timestamp.isoformat(),
                        'retry_count': error.retry_count,
                        'suggestion': error.suggestion
                    })
                
                # 生成改进建议
                recommendations = self._generate_recommendations(error_types)
                
                return {
                    'task_id': task_id,
                    'total_errors': len(errors),
                    'error_types': dict(error_types),
                    'stage_errors': dict(stage_errors),
                    'detailed_errors': detailed_errors,
                    'recommendations': recommendations
                }
                
        except Exception as e:
            self.logger.error(f"获取任务错误详情失败: {e}")
            return {
                'task_id': task_id,
                'total_errors': 0,
                'error_types': {},
                'stage_errors': {},
                'detailed_errors': [],
                'recommendations': ['获取错误详情失败，请检查系统状态']
            }

    def _generate_recommendations(self, error_types: Dict[str, int]) -> List[str]:
        """
        生成改进建议
        
        Args:
            error_types: 错误类型统计
            
        Returns:
            List[str]: 改进建议列表
        """
        try:
            recommendations = []
            
            for error_type, count in error_types.items():
                if error_type in self.error_categories:
                    category = self.error_categories[error_type]
                    
                    if error_type == 'network' and count > 0:
                        recommendations.append('优化网络连接和重试机制')
                        recommendations.append('考虑使用多个数据源作为备份')
                    elif error_type == 'data' and count > 0:
                        recommendations.append('增强数据验证和清洗机制')
                        recommendations.append('完善数据源适配器')
                    elif error_type == 'calculation' and count > 0:
                        recommendations.append('优化ROC/ROE计算公式')
                        recommendations.append('增加计算前的数据有效性检查')
                    elif error_type == 'database' and count > 0:
                        recommendations.append('优化数据库连接和事务处理')
                        recommendations.append('检查数据库约束和索引')
                    elif error_type == 'validation' and count > 0:
                        recommendations.append('完善数据验证规则')
                        recommendations.append('增加缺失数据的处理机制')
                    elif error_type == 'processing' and count > 0:
                        recommendations.append('优化处理逻辑和资源管理')
                        recommendations.append('增加系统监控和告警')
                    elif error_type == 'other' and count > 0:
                        recommendations.append('检查系统配置和依赖')
                        recommendations.append('增加详细日志记录')
            
            # 去重并限制数量
            unique_recommendations = list(dict.fromkeys(recommendations))
            return unique_recommendations[:10]  # 最多返回10个建议
            
        except Exception as e:
            self.logger.error(f"生成改进建议失败: {e}")
            return ['请联系技术支持获取帮助']

    def get_error_statistics(self, task_id: str) -> ErrorStatistics:
        """
        获取错误统计信息
        
        Args:
            task_id: 任务ID
            
        Returns:
            ErrorStatistics: 错误统计信息
        """
        try:
            with self._lock:
                if task_id not in self._error_storage:
                    return ErrorStatistics(
                        total_errors=0,
                        error_types={},
                        stage_errors={},
                        recent_errors=[],
                        error_trend={}
                    )
                
                errors = self._error_storage[task_id]
                
                # 统计错误类型
                error_types = defaultdict(int)
                stage_errors = defaultdict(int)
                error_trend = defaultdict(int)
                
                # 最近24小时的错误
                recent_cutoff = datetime.utcnow() - timedelta(hours=24)
                recent_errors = []
                
                for error in errors:
                    error_types[error.error_type] += 1
                    stage_errors[error.stage] += 1
                    
                    # 错误趋势（按小时）
                    hour_key = error.timestamp.strftime('%Y-%m-%d %H:00')
                    error_trend[hour_key] += 1
                    
                    # 最近错误
                    if error.timestamp >= recent_cutoff:
                        recent_errors.append(error)
                
                return ErrorStatistics(
                    total_errors=len(errors),
                    error_types=dict(error_types),
                    stage_errors=dict(stage_errors),
                    recent_errors=recent_errors,
                    error_trend=dict(error_trend)
                )
                
        except Exception as e:
            self.logger.error(f"获取错误统计信息失败: {e}")
            return ErrorStatistics(
                total_errors=0,
                error_types={},
                stage_errors={},
                recent_errors=[],
                error_trend={}
            )

    def get_error_categories(self) -> Dict[str, Any]:
        """
        获取错误分类信息
        
        Returns:
            Dict[str, Any]: 错误分类信息
        """
        return self.error_categories

    def cleanup_old_errors(self, max_age_hours: int = 72) -> None:
        """
        清理旧错误数据
        
        Args:
            max_age_hours: 最大保留时间（小时）
        """
        try:
            with self._lock:
                current_time = datetime.utcnow()
                cutoff_time = current_time - timedelta(hours=max_age_hours)
                
                for task_id in list(self._error_storage.keys()):
                    # 过滤旧错误
                    self._error_storage[task_id] = [
                        error for error in self._error_storage[task_id]
                        if error.timestamp >= cutoff_time
                    ]
                    
                    # 如果任务没有错误了，删除任务记录
                    if not self._error_storage[task_id]:
                        del self._error_storage[task_id]
                
                self.logger.info(f"清理了超过 {max_age_hours} 小时的旧错误数据")
                
        except Exception as e:
            self.logger.error(f"清理旧错误数据失败: {e}")


# 创建单例实例
magic_sort_error_handler = MagicSortErrorHandler()
