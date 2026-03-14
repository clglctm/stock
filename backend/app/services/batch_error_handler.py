"""
批量更新错误处理器
================

专门处理批量更新过程中的错误处理和股票跳过逻辑，确保严格遵循"真实数据原则"。

主要功能：
1. 分类错误类型
2. 决定是否跳过股票
3. 生成详细错误报告
4. 记录失败原因

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-24
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from enum import Enum


class ErrorCategory(Enum):
    """错误分类"""
    DATA_FETCH_FAILED = "数据获取失败"
    DATA_VALIDATION_FAILED = "数据验证失败"
    DATA_STORAGE_FAILED = "数据存储失败"
    CALCULATION_FAILED = "计算失败"
    SORTING_UPDATE_FAILED = "排序更新失败"
    NETWORK_ERROR = "网络错误"
    API_ERROR = "API错误"
    DATABASE_ERROR = "数据库错误"
    UNEXPECTED_ERROR = "未预期错误"


class SkipDecision(Enum):
    """跳过决策"""
    SKIP_STOCK = "跳过股票"
    RETRY_LATER = "稍后重试"
    ABORT_BATCH = "中止批量更新"


class BatchErrorHandler:
    """批量更新错误处理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("批量更新错误处理器初始化完成")
        
        # 定义不同错误类型的处理策略
        self.error_handling_rules = {
            # 数据获取失败 - 跳过股票
            ErrorCategory.DATA_FETCH_FAILED: {
                'action': SkipDecision.SKIP_STOCK,
                'reason': '无法获取真实数据，严格遵循不使用模拟数据原则',
                'severity': 'high'
            },
            # 数据验证失败 - 跳过股票
            ErrorCategory.DATA_VALIDATION_FAILED: {
                'action': SkipDecision.SKIP_STOCK,
                'reason': '数据质量不合格，不符合严格验证标准',
                'severity': 'high'
            },
            # 数据存储失败 - 跳过股票
            ErrorCategory.DATA_STORAGE_FAILED: {
                'action': SkipDecision.SKIP_STOCK,
                'reason': '无法将真实数据存储到数据库',
                'severity': 'medium'
            },
            # 计算失败 - 跳过股票
            ErrorCategory.CALCULATION_FAILED: {
                'action': SkipDecision.SKIP_STOCK,
                'reason': '无法基于真实数据完成计算',
                'severity': 'medium'
            },
            # 排序更新失败 - 跳过股票
            ErrorCategory.SORTING_UPDATE_FAILED: {
                'action': SkipDecision.SKIP_STOCK,
                'reason': '排序表更新失败',
                'severity': 'medium'
            },
            # 网络错误 - 稍后重试
            ErrorCategory.NETWORK_ERROR: {
                'action': SkipDecision.RETRY_LATER,
                'reason': '网络连接问题，可稍后重试',
                'severity': 'low'
            },
            # API错误 - 跳过股票
            ErrorCategory.API_ERROR: {
                'action': SkipDecision.SKIP_STOCK,
                'reason': '外部API错误',
                'severity': 'high'
            },
            # 数据库错误 - 中止批量更新
            ErrorCategory.DATABASE_ERROR: {
                'action': SkipDecision.ABORT_BATCH,
                'reason': '数据库连接或操作失败',
                'severity': 'critical'
            },
            # 未预期错误 - 跳过股票
            ErrorCategory.UNEXPECTED_ERROR: {
                'action': SkipDecision.SKIP_STOCK,
                'reason': '发生未预期错误',
                'severity': 'high'
            }
        }
        
        # 严重错误计数器（用于判断是否中止批量更新）
        self.critical_error_count = 0
        self.max_critical_errors = 20  # 最大允许的严重错误数（调整为更合理的阈值）
        
        # 跳过统计
        self.skip_statistics = {
            'total_processed': 0,
            'total_skipped': 0,
            'skip_by_category': {},
            'successful': 0
        }
    
    def categorize_error(self, error: Exception, context: str = "") -> ErrorCategory:
        """
        根据错误类型和上下文分类错误
        
        Args:
            error: 异常对象
            context: 错误上下文（如：data_fetching, validation等）
            
        Returns:
            ErrorCategory: 错误分类
        """
        error_msg = str(error).lower()
        
        # 根据上下文判断
        if context == "data_fetching":
            if "网络" in error_msg or "timeout" in error_msg or "connection" in error_msg:
                return ErrorCategory.NETWORK_ERROR
            elif "api" in error_msg or "akshare" in error_msg:
                return ErrorCategory.API_ERROR
            else:
                return ErrorCategory.DATA_FETCH_FAILED
        
        elif context == "validation":
            return ErrorCategory.DATA_VALIDATION_FAILED
        
        elif context == "data_saving":
            if "数据库" in error_msg or "database" in error_msg or "connection" in error_msg:
                return ErrorCategory.DATABASE_ERROR
            else:
                return ErrorCategory.DATA_STORAGE_FAILED
        
        elif context == "calculation":
            return ErrorCategory.CALCULATION_FAILED
        
        elif context == "sorting":
            return ErrorCategory.SORTING_UPDATE_FAILED
        
        # 根据错误信息判断
        if "网络" in error_msg or "timeout" in error_msg or "connection" in error_msg:
            return ErrorCategory.NETWORK_ERROR
        elif "数据库" in error_msg or "database" in error_msg:
            return ErrorCategory.DATABASE_ERROR
        elif "api" in error_msg or "akshare" in error_msg:
            return ErrorCategory.API_ERROR
        elif "验证" in error_msg or "validation" in error_msg:
            return ErrorCategory.DATA_VALIDATION_FAILED
        elif "计算" in error_msg or "calculation" in error_msg:
            return ErrorCategory.CALCULATION_FAILED
        else:
            return ErrorCategory.UNEXPECTED_ERROR
    
    def handle_error(self, stock_code: str, error: Exception, context: str = "") -> Dict[str, Any]:
        """
        处理错误并返回处理决策
        
        Args:
            stock_code: 股票代码
            error: 异常对象
            context: 错误上下文
            
        Returns:
            Dict[str, Any]: 错误处理结果
        """
        try:
            # 分类错误
            error_category = self.categorize_error(error, context)
            handling_rule = self.error_handling_rules[error_category]
            
            # 更新统计
            self.skip_statistics['total_processed'] += 1
            if handling_rule['action'] == SkipDecision.SKIP_STOCK:
                self.skip_statistics['total_skipped'] += 1
                category_name = error_category.value
                self.skip_statistics['skip_by_category'][category_name] = \
                    self.skip_statistics['skip_by_category'].get(category_name, 0) + 1
            
            # 检查严重错误
            if handling_rule['severity'] in ['high', 'critical']:
                self.critical_error_count += 1
            
            # 生成处理结果
            result = {
                'stock_code': stock_code,
                'error_message': str(error),
                'error_category': error_category.value,
                'context': context,
                'action': handling_rule['action'].value,
                'reason': handling_rule['reason'],
                'severity': handling_rule['severity'],
                'timestamp': datetime.now().isoformat(),
                'should_abort_batch': self._should_abort_batch(handling_rule)
            }
            
            # 记录日志
            log_level = {
                'low': self.logger.info,
                'medium': self.logger.warning,
                'high': self.logger.error,
                'critical': self.logger.critical
            }[handling_rule['severity']]
            
            log_level(f"错误处理 - 股票: {stock_code}, 分类: {error_category.value}, "
                     f"决策: {handling_rule['action'].value}, 原因: {handling_rule['reason']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"错误处理器本身发生异常: {str(e)}")
            # 发生异常时默认跳过股票
            return {
                'stock_code': stock_code,
                'error_message': str(error),
                'error_category': ErrorCategory.UNEXPECTED_ERROR.value,
                'context': context,
                'action': SkipDecision.SKIP_STOCK.value,
                'reason': '错误处理器异常，安全起见跳过股票',
                'severity': 'high',
                'timestamp': datetime.now().isoformat(),
                'should_abort_batch': False
            }
    
    def _should_abort_batch(self, handling_rule: Dict[str, Any]) -> bool:
        """
        判断是否应该中止整个批量更新
        
        Args:
            handling_rule: 处理规则
            
        Returns:
            bool: 是否中止批量更新
        """
        # 直接中止的情况
        if handling_rule['action'] == SkipDecision.ABORT_BATCH:
            return True
        
        # 严重错误过多的情况
        if self.critical_error_count >= self.max_critical_errors:
            self.logger.critical(f"严重错误过多 ({self.critical_error_count}/{self.max_critical_errors})，建议中止批量更新")
            return True
        
        return False
    
    def generate_failure_summary(self, task_id: str) -> Dict[str, Any]:
        """
        生成失败统计摘要
        
        Args:
            task_id: 任务ID
            
        Returns:
            Dict[str, Any]: 失败摘要
        """
        total_processed = self.skip_statistics['total_processed']
        total_skipped = self.skip_statistics['total_skipped']
        success_rate = ((total_processed - total_skipped) / total_processed * 100) if total_processed > 0 else 0
        
        summary = {
            'task_id': task_id,
            'timestamp': datetime.now().isoformat(),
            'statistics': {
                'total_processed': total_processed,
                'successful': total_processed - total_skipped,
                'skipped': total_skipped,
                'success_rate': f"{success_rate:.1f}%"
            },
            'skip_breakdown': self.skip_statistics['skip_by_category'],
            'critical_errors': self.critical_error_count,
            'recommendations': self._generate_recommendations()
        }
        
        return summary
    
    def _generate_recommendations(self) -> List[str]:
        """
        根据错误统计生成改进建议
        
        Returns:
            List[str]: 建议列表
        """
        recommendations = []
        
        # 分析跳过原因并给出建议
        skip_by_category = self.skip_statistics['skip_by_category']
        
        if skip_by_category.get(ErrorCategory.DATA_FETCH_FAILED.value, 0) > 0:
            recommendations.append("数据获取失败较多，建议检查AkShare API连接和股票代码有效性")
        
        if skip_by_category.get(ErrorCategory.DATA_VALIDATION_FAILED.value, 0) > 0:
            recommendations.append("数据验证失败较多，建议检查数据质量标准是否过于严格")
        
        if skip_by_category.get(ErrorCategory.NETWORK_ERROR.value, 0) > 0:
            recommendations.append("网络错误较多，建议检查网络连接稳定性")
        
        if skip_by_category.get(ErrorCategory.DATABASE_ERROR.value, 0) > 0:
            recommendations.append("数据库错误较多，建议检查数据库连接和存储空间")
        
        if self.critical_error_count > 0:
            recommendations.append("存在严重错误，建议详细检查日志并解决根本问题")
        
        success_rate = ((self.skip_statistics['total_processed'] - self.skip_statistics['total_skipped']) / 
                       self.skip_statistics['total_processed'] * 100) if self.skip_statistics['total_processed'] > 0 else 0
        
        if success_rate < 50:
            recommendations.append("成功率过低，建议暂停批量更新并检查系统配置")
        elif success_rate < 80:
            recommendations.append("成功率偏低，建议优化数据获取和验证流程")
        
        if not recommendations:
            recommendations.append("批量更新运行良好，继续保持当前配置")
        
        return recommendations
    
    def reset_statistics(self):
        """重置统计信息（用于新的批量更新任务）"""
        self.critical_error_count = 0
        self.skip_statistics = {
            'total_processed': 0,
            'total_skipped': 0,
            'skip_by_category': {},
            'successful': 0
        }
        self.logger.info("错误统计信息已重置")
    
    def get_skip_rate(self) -> float:
        """
        获取当前跳过率
        
        Returns:
            float: 跳过率 (0.0-1.0)
        """
        total = self.skip_statistics['total_processed']
        if total == 0:
            return 0.0
        return self.skip_statistics['total_skipped'] / total


# 创建全局错误处理器实例
batch_error_handler = BatchErrorHandler()
