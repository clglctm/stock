"""
高级性能监控服务
================

提供全面的性能监控、指标收集、报告生成和智能分析功能。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import logging
import time
import asyncio
import psutil
import threading
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """性能指标数据类"""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    disk_usage_percent: float
    network_io_bytes: int
    active_connections: int
    processing_queue_size: int
    success_rate: float
    avg_response_time: float
    throughput_per_second: float


@dataclass
class SystemHealthStatus:
    """系统健康状态"""
    overall_status: str  # healthy, warning, critical
    cpu_status: str
    memory_status: str
    disk_status: str
    network_status: str
    application_status: str
    recommendations: List[str] = field(default_factory=list)


class AdvancedPerformanceMonitor:
    """高级性能监控服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 监控配置
        self.monitoring_interval = 30  # 秒
        self.metrics_history_size = 1000
        self.alert_thresholds = {
            'cpu_percent': 80.0,
            'memory_percent': 85.0,
            'disk_usage_percent': 90.0,
            'response_time': 10.0,  # 秒
            'success_rate': 0.7  # 70%
        }
        
        # 指标存储
        self.metrics_history = deque(maxlen=self.metrics_history_size)
        self.real_time_metrics = {}
        self.performance_stats = defaultdict(list)
        
        # 监控状态
        self.is_monitoring = False
        self.monitoring_task = None
        self.alert_callbacks = []
        
        # 数据库连接监控
        self.db_connection_pool = None
        
        self.logger.info("高级性能监控服务初始化完成")
    
    async def start_monitoring(self):
        """启动性能监控"""
        if self.is_monitoring:
            self.logger.warning("性能监控已在运行")
            return
        
        self.is_monitoring = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("性能监控已启动")
    
    async def stop_monitoring(self):
        """停止性能监控"""
        if not self.is_monitoring:
            return
        
        self.is_monitoring = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("性能监控已停止")
    
    async def _monitoring_loop(self):
        """监控循环"""
        while self.is_monitoring:
            try:
                # 收集性能指标
                metrics = await self._collect_performance_metrics()
                self.metrics_history.append(metrics)
                
                # 更新实时指标
                self._update_realtime_metrics(metrics)
                
                # 检查健康状态
                health_status = await self._check_system_health(metrics)
                
                # 检查告警
                await self._check_alerts(metrics, health_status)
                
                # 等待下次监控
                await asyncio.sleep(self.monitoring_interval)
                
            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    async def _collect_performance_metrics(self) -> PerformanceMetrics:
        """收集性能指标"""
        try:
            # 系统资源指标
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            network = psutil.net_io_counters()
            
            # 应用指标
            processing_queue_size = await self._get_processing_queue_size()
            success_rate = await self._calculate_success_rate()
            avg_response_time = await self._calculate_avg_response_time()
            throughput = await self._calculate_throughput()
            
            # 数据库连接数
            active_connections = await self._get_active_db_connections()
            
            return PerformanceMetrics(
                timestamp=datetime.now(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                memory_used_mb=memory.used / (1024 * 1024),
                disk_usage_percent=disk.percent,
                network_io_bytes=network.bytes_sent + network.bytes_recv,
                active_connections=active_connections,
                processing_queue_size=processing_queue_size,
                success_rate=success_rate,
                avg_response_time=avg_response_time,
                throughput_per_second=throughput
            )
            
        except Exception as e:
            self.logger.error(f"收集性能指标失败: {e}")
            # 返回默认指标
            return PerformanceMetrics(
                timestamp=datetime.now(),
                cpu_percent=0.0,
                memory_percent=0.0,
                memory_used_mb=0.0,
                disk_usage_percent=0.0,
                network_io_bytes=0,
                active_connections=0,
                processing_queue_size=0,
                success_rate=0.0,
                avg_response_time=0.0,
                throughput_per_second=0.0
            )
    
    async def _get_processing_queue_size(self) -> int:
        """获取处理队列大小"""
        try:
            # 这里可以查询实际的处理队列大小
            # 暂时返回模拟值
            return 0
        except Exception as e:
            self.logger.error(f"获取处理队列大小失败: {e}")
            return 0
    
    async def _calculate_success_rate(self) -> float:
        """计算成功率"""
        try:
            # 从最近的指标历史中计算成功率
            if len(self.metrics_history) < 2:
                return 1.0
            
            recent_metrics = list(self.metrics_history)[-10:]  # 最近10个指标
            total_requests = sum(m.throughput_per_second for m in recent_metrics)
            successful_requests = sum(m.throughput_per_second * m.success_rate for m in recent_metrics)
            
            return successful_requests / total_requests if total_requests > 0 else 1.0
            
        except Exception as e:
            self.logger.error(f"计算成功率失败: {e}")
            return 1.0
    
    async def _calculate_avg_response_time(self) -> float:
        """计算平均响应时间"""
        try:
            # 从最近的指标历史中计算平均响应时间
            if len(self.metrics_history) < 2:
                return 0.0
            
            recent_metrics = list(self.metrics_history)[-10:]  # 最近10个指标
            avg_time = sum(m.avg_response_time for m in recent_metrics) / len(recent_metrics)
            
            return avg_time
            
        except Exception as e:
            self.logger.error(f"计算平均响应时间失败: {e}")
            return 0.0
    
    async def _calculate_throughput(self) -> float:
        """计算吞吐量"""
        try:
            # 从数据库或日志中计算实际吞吐量
            # 暂时返回模拟值
            return 10.0
            
        except Exception as e:
            self.logger.error(f"计算吞吐量失败: {e}")
            return 0.0
    
    async def _get_active_db_connections(self) -> int:
        """获取活跃数据库连接数"""
        try:
            db = next(get_db())
            result = db.execute(text("SELECT count(*) FROM pg_stat_activity"))
            count = result.scalar()
            return count or 0
            
        except Exception as e:
            self.logger.error(f"获取数据库连接数失败: {e}")
            return 0
    
    def _update_realtime_metrics(self, metrics: PerformanceMetrics):
        """更新实时指标"""
        self.real_time_metrics = {
            'cpu_percent': metrics.cpu_percent,
            'memory_percent': metrics.memory_percent,
            'memory_used_mb': metrics.memory_used_mb,
            'disk_usage_percent': metrics.disk_usage_percent,
            'active_connections': metrics.active_connections,
            'processing_queue_size': metrics.processing_queue_size,
            'success_rate': metrics.success_rate,
            'avg_response_time': metrics.avg_response_time,
            'throughput_per_second': metrics.throughput_per_second,
            'last_updated': metrics.timestamp.isoformat()
        }
    
    async def _check_system_health(self, metrics: PerformanceMetrics) -> SystemHealthStatus:
        """检查系统健康状态"""
        recommendations = []
        
        # CPU状态检查
        if metrics.cpu_percent > self.alert_thresholds['cpu_percent']:
            cpu_status = 'critical'
            recommendations.append(f"CPU使用率过高: {metrics.cpu_percent:.1f}%")
        elif metrics.cpu_percent > self.alert_thresholds['cpu_percent'] * 0.8:
            cpu_status = 'warning'
            recommendations.append(f"CPU使用率较高: {metrics.cpu_percent:.1f}%")
        else:
            cpu_status = 'healthy'
        
        # 内存状态检查
        if metrics.memory_percent > self.alert_thresholds['memory_percent']:
            memory_status = 'critical'
            recommendations.append(f"内存使用率过高: {metrics.memory_percent:.1f}%")
        elif metrics.memory_percent > self.alert_thresholds['memory_percent'] * 0.8:
            memory_status = 'warning'
            recommendations.append(f"内存使用率较高: {metrics.memory_percent:.1f}%")
        else:
            memory_status = 'healthy'
        
        # 磁盘状态检查
        if metrics.disk_usage_percent > self.alert_thresholds['disk_usage_percent']:
            disk_status = 'critical'
            recommendations.append(f"磁盘使用率过高: {metrics.disk_usage_percent:.1f}%")
        elif metrics.disk_usage_percent > self.alert_thresholds['disk_usage_percent'] * 0.8:
            disk_status = 'warning'
            recommendations.append(f"磁盘使用率较高: {metrics.disk_usage_percent:.1f}%")
        else:
            disk_status = 'healthy'
        
        # 网络状态检查
        network_status = 'healthy'  # 简化处理
        
        # 应用状态检查
        if metrics.success_rate < self.alert_thresholds['success_rate']:
            application_status = 'critical'
            recommendations.append(f"成功率过低: {metrics.success_rate:.1%}")
        elif metrics.avg_response_time > self.alert_thresholds['response_time']:
            application_status = 'warning'
            recommendations.append(f"响应时间过长: {metrics.avg_response_time:.2f}秒")
        else:
            application_status = 'healthy'
        
        # 总体状态
        if any(status in ['critical'] for status in [cpu_status, memory_status, disk_status, application_status]):
            overall_status = 'critical'
        elif any(status in ['warning'] for status in [cpu_status, memory_status, disk_status, application_status]):
            overall_status = 'warning'
        else:
            overall_status = 'healthy'
        
        return SystemHealthStatus(
            overall_status=overall_status,
            cpu_status=cpu_status,
            memory_status=memory_status,
            disk_status=disk_status,
            network_status=network_status,
            application_status=application_status,
            recommendations=recommendations
        )
    
    async def _check_alerts(self, metrics: PerformanceMetrics, health_status: SystemHealthStatus):
        """检查告警"""
        if health_status.overall_status in ['critical', 'warning']:
            alert_data = {
                'timestamp': metrics.timestamp.isoformat(),
                'severity': health_status.overall_status,
                'metrics': {
                    'cpu_percent': metrics.cpu_percent,
                    'memory_percent': metrics.memory_percent,
                    'disk_usage_percent': metrics.disk_usage_percent,
                    'success_rate': metrics.success_rate,
                    'avg_response_time': metrics.avg_response_time
                },
                'health_status': {
                    'cpu_status': health_status.cpu_status,
                    'memory_status': health_status.memory_status,
                    'disk_status': health_status.disk_status,
                    'application_status': health_status.application_status
                },
                'recommendations': health_status.recommendations
            }
            
            # 触发告警回调
            for callback in self.alert_callbacks:
                try:
                    await callback(alert_data)
                except Exception as e:
                    self.logger.error(f"告警回调执行失败: {e}")
    
    def add_alert_callback(self, callback: Callable):
        """添加告警回调"""
        self.alert_callbacks.append(callback)
        self.logger.info(f"添加告警回调: {callback.__name__}")
    
    def remove_alert_callback(self, callback: Callable):
        """移除告警回调"""
        if callback in self.alert_callbacks:
            self.alert_callbacks.remove(callback)
            self.logger.info(f"移除告警回调: {callback.__name__}")
    
    def get_realtime_metrics(self) -> Dict[str, Any]:
        """获取实时指标"""
        return self.real_time_metrics.copy()
    
    def get_metrics_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """获取指标历史"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        history = []
        for metrics in self.metrics_history:
            if metrics.timestamp >= cutoff_time:
                history.append({
                    'timestamp': metrics.timestamp.isoformat(),
                    'cpu_percent': metrics.cpu_percent,
                    'memory_percent': metrics.memory_percent,
                    'memory_used_mb': metrics.memory_used_mb,
                    'disk_usage_percent': metrics.disk_usage_percent,
                    'network_io_bytes': metrics.network_io_bytes,
                    'active_connections': metrics.active_connections,
                    'processing_queue_size': metrics.processing_queue_size,
                    'success_rate': metrics.success_rate,
                    'avg_response_time': metrics.avg_response_time,
                    'throughput_per_second': metrics.throughput_per_second
                })
        
        return history
    
    async def generate_performance_report(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """生成性能报告"""
        try:
            # 筛选时间范围内的指标
            filtered_metrics = [
                m for m in self.metrics_history
                if start_time <= m.timestamp <= end_time
            ]
            
            if not filtered_metrics:
                return {
                    'error': '指定时间范围内没有性能数据',
                    'start_time': start_time.isoformat(),
                    'end_time': end_time.isoformat()
                }
            
            # 计算统计信息
            cpu_values = [m.cpu_percent for m in filtered_metrics]
            memory_values = [m.memory_percent for m in filtered_metrics]
            disk_values = [m.disk_usage_percent for m in filtered_metrics]
            success_rates = [m.success_rate for m in filtered_metrics]
            response_times = [m.avg_response_time for m in filtered_metrics]
            throughputs = [m.throughput_per_second for m in filtered_metrics]
            
            report = {
                'report_info': {
                    'start_time': start_time.isoformat(),
                    'end_time': end_time.isoformat(),
                    'duration_hours': (end_time - start_time).total_seconds() / 3600,
                    'data_points': len(filtered_metrics),
                    'generated_at': datetime.now().isoformat()
                },
                'system_metrics': {
                    'cpu': {
                        'avg': sum(cpu_values) / len(cpu_values),
                        'min': min(cpu_values),
                        'max': max(cpu_values),
                        'peak_usage': max(cpu_values)
                    },
                    'memory': {
                        'avg': sum(memory_values) / len(memory_values),
                        'min': min(memory_values),
                        'max': max(memory_values),
                        'peak_usage': max(memory_values)
                    },
                    'disk': {
                        'avg': sum(disk_values) / len(disk_values),
                        'min': min(disk_values),
                        'max': max(disk_values),
                        'current_usage': disk_values[-1] if disk_values else 0
                    }
                },
                'application_metrics': {
                    'success_rate': {
                        'avg': sum(success_rates) / len(success_rates),
                        'min': min(success_rates),
                        'max': max(success_rates)
                    },
                    'response_time': {
                        'avg': sum(response_times) / len(response_times),
                        'min': min(response_times),
                        'max': max(response_times)
                    },
                    'throughput': {
                        'avg': sum(throughputs) / len(throughputs),
                        'min': min(throughputs),
                        'max': max(throughputs),
                        'total_processed': sum(throughputs) * len(filtered_metrics)
                    }
                },
                'health_analysis': {
                    'overall_health': self._analyze_overall_health(filtered_metrics),
                    'performance_trend': self._analyze_performance_trend(filtered_metrics),
                    'resource_utilization': self._analyze_resource_utilization(filtered_metrics),
                    'recommendations': self._generate_recommendations(filtered_metrics)
                }
            }
            
            return report
            
        except Exception as e:
            self.logger.error(f"生成性能报告失败: {e}")
            return {
                'error': f'生成性能报告失败: {str(e)}',
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }
    
    def _analyze_overall_health(self, metrics: List[PerformanceMetrics]) -> str:
        """分析整体健康状态"""
        if not metrics:
            return 'unknown'
        
        critical_count = 0
        warning_count = 0
        
        for m in metrics:
            if (m.cpu_percent > self.alert_thresholds['cpu_percent'] or
                m.memory_percent > self.alert_thresholds['memory_percent'] or
                m.disk_usage_percent > self.alert_thresholds['disk_usage_percent'] or
                m.success_rate < self.alert_thresholds['success_rate']):
                critical_count += 1
            elif (m.cpu_percent > self.alert_thresholds['cpu_percent'] * 0.8 or
                  m.memory_percent > self.alert_thresholds['memory_percent'] * 0.8 or
                  m.disk_usage_percent > self.alert_thresholds['disk_usage_percent'] * 0.8):
                warning_count += 1
        
        total_points = len(metrics)
        critical_ratio = critical_count / total_points
        warning_ratio = warning_count / total_points
        
        if critical_ratio > 0.3:
            return 'critical'
        elif warning_ratio > 0.5 or critical_ratio > 0.1:
            return 'warning'
        else:
            return 'healthy'
    
    def _analyze_performance_trend(self, metrics: List[PerformanceMetrics]) -> Dict[str, Any]:
        """分析性能趋势"""
        if len(metrics) < 2:
            return {'trend': 'insufficient_data'}
        
        # 计算趋势（简单线性回归）
        cpu_trend = self._calculate_trend([m.cpu_percent for m in metrics])
        memory_trend = self._calculate_trend([m.memory_percent for m in metrics])
        success_trend = self._calculate_trend([m.success_rate for m in metrics])
        
        return {
            'cpu_trend': cpu_trend,
            'memory_trend': memory_trend,
            'success_rate_trend': success_trend,
            'overall_trend': 'improving' if success_trend['slope'] > 0 else 'degrading'
        }
    
    def _calculate_trend(self, values: List[float]) -> Dict[str, Any]:
        """计算趋势"""
        if len(values) < 2:
            return {'slope': 0, 'direction': 'stable'}
        
        n = len(values)
        x_values = list(range(n))
        
        # 简单线性回归
        x_mean = sum(x_values) / n
        y_mean = sum(values) / n
        
        numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, values))
        denominator = sum((x - x_mean) ** 2 for x in x_values)
        
        slope = numerator / denominator if denominator != 0 else 0
        
        if abs(slope) < 0.1:
            direction = 'stable'
        elif slope > 0:
            direction = 'increasing'
        else:
            direction = 'decreasing'
        
        return {
            'slope': slope,
            'direction': direction,
            'change_rate': abs(slope) / y_mean if y_mean != 0 else 0
        }
    
    def _analyze_resource_utilization(self, metrics: List[PerformanceMetrics]) -> Dict[str, Any]:
        """分析资源利用率"""
        if not metrics:
            return {}
        
        cpu_avg = sum(m.cpu_percent for m in metrics) / len(metrics)
        memory_avg = sum(m.memory_percent for m in metrics) / len(metrics)
        disk_avg = sum(m.disk_usage_percent for m in metrics) / len(metrics)
        
        return {
            'cpu_utilization': {
                'average': cpu_avg,
                'efficiency': 'high' if cpu_avg < 50 else 'medium' if cpu_avg < 80 else 'low'
            },
            'memory_utilization': {
                'average': memory_avg,
                'efficiency': 'high' if memory_avg < 60 else 'medium' if memory_avg < 85 else 'low'
            },
            'disk_utilization': {
                'average': disk_avg,
                'efficiency': 'high' if disk_avg < 70 else 'medium' if disk_avg < 90 else 'low'
            }
        }
    
    def _generate_recommendations(self, metrics: List[PerformanceMetrics]) -> List[str]:
        """生成优化建议"""
        recommendations = []
        
        if not metrics:
            return recommendations
        
        # 计算平均值
        avg_cpu = sum(m.cpu_percent for m in metrics) / len(metrics)
        avg_memory = sum(m.memory_percent for m in metrics) / len(metrics)
        avg_disk = sum(m.disk_usage_percent for m in metrics) / len(metrics)
        avg_success_rate = sum(m.success_rate for m in metrics) / len(metrics)
        
        # CPU建议
        if avg_cpu > 80:
            recommendations.append("CPU使用率过高，建议优化算法或增加服务器资源")
        elif avg_cpu > 60:
            recommendations.append("CPU使用率较高，建议监控性能瓶颈")
        
        # 内存建议
        if avg_memory > 85:
            recommendations.append("内存使用率过高，建议优化内存使用或增加内存")
        elif avg_memory > 70:
            recommendations.append("内存使用率较高，建议检查内存泄漏")
        
        # 磁盘建议
        if avg_disk > 90:
            recommendations.append("磁盘空间不足，建议清理或扩容")
        elif avg_disk > 80:
            recommendations.append("磁盘使用率较高，建议定期清理")
        
        # 成功率建议
        if avg_success_rate < 0.8:
            recommendations.append("成功率较低，建议检查错误日志和优化处理逻辑")
        elif avg_success_rate < 0.9:
            recommendations.append("成功率有待提高，建议优化异常处理")
        
        return recommendations


# 创建全局实例
advanced_performance_monitor = AdvancedPerformanceMonitor()
