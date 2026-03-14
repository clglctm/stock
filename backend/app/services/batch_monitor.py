"""
批量处理监控服务
================

功能特性：
- 实时监控批量处理状态
- 性能指标收集和分析
- 错误统计和趋势分析
- 网络健康度监控
- 处理效率评估

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import asyncio
import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque
import json

logger = logging.getLogger(__name__)


@dataclass
class ProcessingMetrics:
    """处理指标"""
    task_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_stocks: int = 0
    processed_stocks: int = 0
    successful_stocks: int = 0
    failed_stocks: int = 0
    total_kline_records: int = 0
    processing_time: float = 0.0
    success_rate: float = 0.0
    error_type_counts: Dict[str, int] = field(default_factory=dict)
    network_health_score: float = 1.0
    micro_batch_count: int = 0
    avg_response_time: float = 0.0


@dataclass
class NetworkHealthMetrics:
    """网络健康指标"""
    timestamp: datetime
    health_score: float
    success_rate: float
    avg_response_time: float
    error_count: int
    total_requests: int


@dataclass
class ErrorTrend:
    """错误趋势"""
    error_type: str
    count: int
    timestamp: datetime
    trend: str  # 'increasing', 'decreasing', 'stable'


class BatchProcessingMonitor:
    """批量处理监控器"""
    
    def __init__(self, max_history_size: int = 1000):
        self.max_history_size = max_history_size
        self.logger = logging.getLogger(__name__)
        
        # 处理指标历史
        self.processing_history: deque = deque(maxlen=max_history_size)
        
        # 网络健康历史
        self.network_health_history: deque = deque(maxlen=max_history_size)
        
        # 错误趋势分析
        self.error_trends: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        
        # 实时统计
        self.current_stats = {
            'active_tasks': 0,
            'total_processed_today': 0,
            'success_rate_today': 0.0,
            'avg_processing_time': 0.0,
            'network_health_score': 1.0
        }
        
        self.logger.info("批量处理监控器初始化完成")
    
    def start_task_monitoring(self, task_id: str, total_stocks: int) -> ProcessingMetrics:
        """开始任务监控"""
        metrics = ProcessingMetrics(
            task_id=task_id,
            start_time=datetime.now(),
            total_stocks=total_stocks
        )
        
        self.current_stats['active_tasks'] += 1
        self.logger.info(f"开始监控任务: {task_id}, 股票数量: {total_stocks}")
        
        return metrics
    
    def update_task_progress(self, metrics: ProcessingMetrics, 
                           processed: int, successful: int, failed: int,
                           kline_records: int = 0, error_type_counts: Dict[str, int] = None):
        """更新任务进度"""
        metrics.processed_stocks = processed
        metrics.successful_stocks = successful
        metrics.failed_stocks = failed
        metrics.total_kline_records = kline_records
        
        if error_type_counts:
            metrics.error_type_counts.update(error_type_counts)
        
        # 计算成功率
        if processed > 0:
            metrics.success_rate = successful / processed
        
        # 更新错误趋势
        if error_type_counts:
            for error_type, count in error_type_counts.items():
                self.error_trends[error_type].append({
                    'count': count,
                    'timestamp': datetime.now()
                })
        
        self.logger.debug(f"任务 {metrics.task_id} 进度更新: 处理{processed}, 成功{successful}, 失败{failed}")
    
    def complete_task_monitoring(self, metrics: ProcessingMetrics, 
                               network_health_score: float = 1.0,
                               micro_batch_count: int = 0,
                               avg_response_time: float = 0.0):
        """完成任务监控"""
        metrics.end_time = datetime.now()
        metrics.processing_time = (metrics.end_time - metrics.start_time).total_seconds()
        metrics.network_health_score = network_health_score
        metrics.micro_batch_count = micro_batch_count
        metrics.avg_response_time = avg_response_time
        
        # 添加到历史记录
        self.processing_history.append(metrics)
        
        # 更新实时统计
        self.current_stats['active_tasks'] = max(0, self.current_stats['active_tasks'] - 1)
        self.current_stats['total_processed_today'] += metrics.processed_stocks
        
        # 更新今日成功率
        today_metrics = self.get_today_metrics()
        if today_metrics['total_processed'] > 0:
            self.current_stats['success_rate_today'] = today_metrics['successful'] / today_metrics['total_processed']
        
        # 更新平均处理时间
        if len(self.processing_history) > 0:
            avg_time = sum(m.processing_time for m in self.processing_history) / len(self.processing_history)
            self.current_stats['avg_processing_time'] = avg_time
        
        self.current_stats['network_health_score'] = network_health_score
        
        self.logger.info(f"任务 {metrics.task_id} 监控完成: 耗时{metrics.processing_time:.2f}秒, 成功率{metrics.success_rate:.2%}")
    
    def update_network_health(self, health_score: float, success_rate: float, 
                            avg_response_time: float, error_count: int, total_requests: int):
        """更新网络健康度"""
        health_metrics = NetworkHealthMetrics(
            timestamp=datetime.now(),
            health_score=health_score,
            success_rate=success_rate,
            avg_response_time=avg_response_time,
            error_count=error_count,
            total_requests=total_requests
        )
        
        self.network_health_history.append(health_metrics)
        self.current_stats['network_health_score'] = health_score
        
        self.logger.debug(f"网络健康度更新: {health_score:.2f}, 成功率: {success_rate:.2%}")
    
    def get_task_metrics(self, task_id: str) -> Optional[ProcessingMetrics]:
        """获取特定任务的指标"""
        for metrics in self.processing_history:
            if metrics.task_id == task_id:
                return metrics
        return None
    
    def get_today_metrics(self) -> Dict[str, Any]:
        """获取今日指标"""
        today = datetime.now().date()
        today_metrics = []
        
        for metrics in self.processing_history:
            if metrics.start_time.date() == today:
                today_metrics.append(metrics)
        
        if not today_metrics:
            return {
                'total_processed': 0,
                'successful': 0,
                'failed': 0,
                'success_rate': 0.0,
                'avg_processing_time': 0.0,
                'total_kline_records': 0
            }
        
        total_processed = sum(m.processed_stocks for m in today_metrics)
        successful = sum(m.successful_stocks for m in today_metrics)
        failed = sum(m.failed_stocks for m in today_metrics)
        total_kline_records = sum(m.total_kline_records for m in today_metrics)
        avg_processing_time = sum(m.processing_time for m in today_metrics) / len(today_metrics)
        
        return {
            'total_processed': total_processed,
            'successful': successful,
            'failed': failed,
            'success_rate': successful / total_processed if total_processed > 0 else 0.0,
            'avg_processing_time': avg_processing_time,
            'total_kline_records': total_kline_records,
            'task_count': len(today_metrics)
        }
    
    def get_error_trends(self, hours: int = 24) -> Dict[str, ErrorTrend]:
        """获取错误趋势"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        trends = {}
        
        for error_type, history in self.error_trends.items():
            recent_counts = [entry['count'] for entry in history 
                           if entry['timestamp'] >= cutoff_time]
            
            if len(recent_counts) >= 2:
                if recent_counts[-1] > recent_counts[0]:
                    trend = 'increasing'
                elif recent_counts[-1] < recent_counts[0]:
                    trend = 'decreasing'
                else:
                    trend = 'stable'
            else:
                trend = 'stable'
            
            trends[error_type] = ErrorTrend(
                error_type=error_type,
                count=recent_counts[-1] if recent_counts else 0,
                timestamp=datetime.now(),
                trend=trend
            )
        
        return trends
    
    def get_network_health_trend(self, hours: int = 24) -> List[NetworkHealthMetrics]:
        """获取网络健康趋势"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [metrics for metrics in self.network_health_history 
                if metrics.timestamp >= cutoff_time]
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        if not self.processing_history:
            return {
                'total_tasks': 0,
                'avg_success_rate': 0.0,
                'avg_processing_time': 0.0,
                'best_performance_task': None,
                'worst_performance_task': None,
                'network_health_trend': 'stable'
            }
        
        # 计算平均成功率
        avg_success_rate = sum(m.success_rate for m in self.processing_history) / len(self.processing_history)
        
        # 计算平均处理时间
        avg_processing_time = sum(m.processing_time for m in self.processing_history) / len(self.processing_history)
        
        # 找到最佳和最差性能任务
        best_task = max(self.processing_history, key=lambda m: m.success_rate)
        worst_task = min(self.processing_history, key=lambda m: m.success_rate)
        
        # 网络健康趋势
        recent_health = self.get_network_health_trend(1)  # 最近1小时
        if len(recent_health) >= 2:
            if recent_health[-1].health_score > recent_health[0].health_score:
                health_trend = 'improving'
            elif recent_health[-1].health_score < recent_health[0].health_score:
                health_trend = 'degrading'
            else:
                health_trend = 'stable'
        else:
            health_trend = 'stable'
        
        return {
            'total_tasks': len(self.processing_history),
            'avg_success_rate': avg_success_rate,
            'avg_processing_time': avg_processing_time,
            'best_performance_task': {
                'task_id': best_task.task_id,
                'success_rate': best_task.success_rate,
                'processing_time': best_task.processing_time
            },
            'worst_performance_task': {
                'task_id': worst_task.task_id,
                'success_rate': worst_task.success_rate,
                'processing_time': worst_task.processing_time
            },
            'network_health_trend': health_trend,
            'current_stats': self.current_stats
        }
    
    def generate_monitoring_report(self) -> Dict[str, Any]:
        """生成监控报告"""
        today_metrics = self.get_today_metrics()
        error_trends = self.get_error_trends()
        performance_summary = self.get_performance_summary()
        network_health_trend = self.get_network_health_trend()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'today_metrics': today_metrics,
            'error_trends': {k: {
                'error_type': v.error_type,
                'count': v.count,
                'trend': v.trend
            } for k, v in error_trends.items()},
            'performance_summary': performance_summary,
            'network_health': {
                'current_score': self.current_stats['network_health_score'],
                'recent_trend': network_health_trend[-5:] if network_health_trend else []
            },
            'recommendations': self._generate_recommendations(today_metrics, error_trends, performance_summary)
        }
        
        return report
    
    def _generate_recommendations(self, today_metrics: Dict[str, Any], 
                                error_trends: Dict[str, ErrorTrend],
                                performance_summary: Dict[str, Any]) -> List[str]:
        """生成优化建议"""
        recommendations = []
        
        # 基于成功率的建议
        if today_metrics['success_rate'] < 0.8:
            recommendations.append("成功率较低，建议检查网络连接和数据源稳定性")
        
        # 基于错误趋势的建议
        for trend in error_trends.values():
            if trend.trend == 'increasing' and trend.count > 10:
                recommendations.append(f"{trend.error_type}错误呈上升趋势，建议调整重试策略")
        
        # 基于处理时间的建议
        if performance_summary['avg_processing_time'] > 300:  # 5分钟
            recommendations.append("平均处理时间较长，建议优化批次大小或增加并行度")
        
        # 基于网络健康的建议
        if self.current_stats['network_health_score'] < 0.5:
            recommendations.append("网络健康度较低，建议增加重试延迟或减少并发请求")
        
        if not recommendations:
            recommendations.append("系统运行正常，无需特别优化")
        
        return recommendations
    
    def export_metrics(self, file_path: str) -> bool:
        """导出指标到文件"""
        try:
            report = self.generate_monitoring_report()
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False, default=str)
            
            self.logger.info(f"监控指标已导出到: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出监控指标失败: {e}")
            return False
    
    def clear_old_data(self, days: int = 7):
        """清理旧数据"""
        cutoff_time = datetime.now() - timedelta(days=days)
        
        # 清理处理历史
        self.processing_history = deque(
            [m for m in self.processing_history if m.start_time >= cutoff_time],
            maxlen=self.max_history_size
        )
        
        # 清理网络健康历史
        self.network_health_history = deque(
            [m for m in self.network_health_history if m.timestamp >= cutoff_time],
            maxlen=self.max_history_size
        )
        
        # 清理错误趋势
        for error_type in list(self.error_trends.keys()):
            self.error_trends[error_type] = deque(
                [entry for entry in self.error_trends[error_type] 
                 if entry['timestamp'] >= cutoff_time],
                maxlen=100
            )
        
        self.logger.info(f"已清理 {days} 天前的监控数据")


# 创建全局监控器实例
batch_processing_monitor = BatchProcessingMonitor()
