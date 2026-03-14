"""
数据源健康监控服务
=================

实时监控多个数据源的健康状态，提供性能分析和告警功能。

功能特性：
1. 实时健康度监控
2. 性能指标收集
3. 异常检测和告警
4. 历史数据分析
5. 自动故障恢复
6. 监控报告生成

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from collections import deque, defaultdict
import statistics

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """告警级别"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class HealthStatus(Enum):
    """健康状态"""
    EXCELLENT = "excellent"    # 优秀 (90-100%)
    GOOD = "good"             # 良好 (70-89%)
    FAIR = "fair"             # 一般 (50-69%)
    POOR = "poor"             # 较差 (30-49%)
    CRITICAL = "critical"     # 严重 (0-29%)


@dataclass
class HealthMetrics:
    """健康指标"""
    timestamp: datetime
    source_type: str
    health_score: float
    response_time: float
    success_rate: float
    error_count: int
    status: HealthStatus
    alerts: List[str] = field(default_factory=list)


@dataclass
class AlertRule:
    """告警规则"""
    name: str
    condition: Callable[[Dict[str, Any]], bool]
    level: AlertLevel
    message: str
    enabled: bool = True


class SourceHealthMonitor:
    """数据源健康监控器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 监控数据存储
        self.health_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.current_metrics: Dict[str, HealthMetrics] = {}
        
        # 告警系统
        self.alerts: List[Dict[str, Any]] = []
        self.alert_rules: List[AlertRule] = []
        self.alert_callbacks: List[Callable] = []
        
        # 监控配置
        self.config = {
            'monitoring_interval': 30,      # 监控间隔（秒）
            'health_check_timeout': 10,     # 健康检查超时（秒）
            'alert_retention_days': 7,      # 告警保留天数
            'metrics_retention_hours': 24,  # 指标保留小时数
            'auto_recovery_enabled': True,  # 自动恢复
            'performance_thresholds': {
                'excellent': 0.9,
                'good': 0.7,
                'fair': 0.5,
                'poor': 0.3,
                'critical': 0.0
            }
        }
        
        # 监控任务
        self.monitoring_task: Optional[asyncio.Task] = None
        self.is_running = False
        
        # 初始化告警规则
        self._initialize_alert_rules()
        
        self.logger.info("数据源健康监控器初始化完成")
    
    def _initialize_alert_rules(self):
        """初始化告警规则"""
        # 健康度告警
        self.alert_rules.append(AlertRule(
            name="health_score_low",
            condition=lambda metrics: metrics.get('health_score', 1.0) < 0.3,
            level=AlertLevel.CRITICAL,
            message="数据源健康度严重下降"
        ))
        
        self.alert_rules.append(AlertRule(
            name="health_score_degraded",
            condition=lambda metrics: metrics.get('health_score', 1.0) < 0.5,
            level=AlertLevel.WARNING,
            message="数据源健康度下降"
        ))
        
        # 响应时间告警
        self.alert_rules.append(AlertRule(
            name="response_time_high",
            condition=lambda metrics: metrics.get('avg_response_time', 0) > 10000,
            level=AlertLevel.WARNING,
            message="数据源响应时间过长"
        ))
        
        # 成功率告警
        self.alert_rules.append(AlertRule(
            name="success_rate_low",
            condition=lambda metrics: metrics.get('success_rate', 1.0) < 0.5,
            level=AlertLevel.ERROR,
            message="数据源成功率过低"
        ))
        
        # 连续失败告警
        self.alert_rules.append(AlertRule(
            name="consecutive_failures",
            condition=lambda metrics: metrics.get('consecutive_failures', 0) > 5,
            level=AlertLevel.CRITICAL,
            message="数据源连续失败次数过多"
        ))
    
    async def start_monitoring(self):
        """启动监控"""
        if self.is_running:
            return
        
        self.is_running = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("数据源健康监控已启动")
    
    async def stop_monitoring(self):
        """停止监控"""
        self.is_running = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        self.logger.info("数据源健康监控已停止")
    
    async def _monitoring_loop(self):
        """监控循环"""
        while self.is_running:
            try:
                await self._collect_health_metrics()
                await self._check_alerts()
                await self._cleanup_old_data()
                await asyncio.sleep(self.config['monitoring_interval'])
            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(60)  # 异常时延长间隔
    
    async def _collect_health_metrics(self):
        """收集健康指标"""
        try:
            from app.services.data_source_manager import data_source_manager
            
            # 获取所有数据源状态
            source_status = data_source_manager.get_source_status()
            
            for source_type, status in source_status.items():
                if not status.get('enabled', False):
                    continue
                
                # 计算健康度评分
                health_score = self._calculate_health_score(status)
                
                # 确定健康状态
                health_status = self._determine_health_status(health_score)
                
                # 创建健康指标
                metrics = HealthMetrics(
                    timestamp=datetime.now(),
                    source_type=source_type,
                    health_score=health_score,
                    response_time=status.get('avg_response_time', 0),
                    success_rate=status.get('success_rate', 0),
                    error_count=status.get('failed_requests', 0),
                    status=health_status
                )
                
                # 存储指标
                self.health_history[source_type].append(metrics)
                self.current_metrics[source_type] = metrics
                
                self.logger.debug(f"数据源 {source_type} 健康度: {health_score:.3f} ({health_status.value})")
                
        except Exception as e:
            self.logger.error(f"收集健康指标失败: {e}")
    
    def _calculate_health_score(self, status: Dict[str, Any]) -> float:
        """计算健康度评分"""
        try:
            # 基础成功率权重
            success_rate = status.get('success_rate', 0)
            success_weight = 0.4
            
            # 响应时间权重
            avg_response_time = status.get('avg_response_time', 0)
            response_time_score = max(0, 1 - (avg_response_time / 10000))  # 10秒为基准
            response_weight = 0.3
            
            # 连续失败惩罚
            consecutive_failures = status.get('consecutive_failures', 0)
            failure_penalty = max(0, 1 - (consecutive_failures * 0.1))
            failure_weight = 0.2
            
            # 总请求数权重（请求越多，稳定性越好）
            total_requests = status.get('total_requests', 0)
            request_score = min(1, total_requests / 100)  # 100次请求为满分
            request_weight = 0.1
            
            # 综合评分
            health_score = (
                success_rate * success_weight +
                response_time_score * response_weight +
                failure_penalty * failure_weight +
                request_score * request_weight
            )
            
            return max(0, min(1, health_score))
            
        except Exception as e:
            self.logger.error(f"计算健康度评分失败: {e}")
            return 0.0
    
    def _determine_health_status(self, health_score: float) -> HealthStatus:
        """确定健康状态"""
        thresholds = self.config['performance_thresholds']
        
        if health_score >= thresholds['excellent']:
            return HealthStatus.EXCELLENT
        elif health_score >= thresholds['good']:
            return HealthStatus.GOOD
        elif health_score >= thresholds['fair']:
            return HealthStatus.FAIR
        elif health_score >= thresholds['poor']:
            return HealthStatus.POOR
        else:
            return HealthStatus.CRITICAL
    
    async def _check_alerts(self):
        """检查告警"""
        for source_type, metrics in self.current_metrics.items():
            metrics_dict = {
                'source_type': source_type,
                'health_score': metrics.health_score,
                'avg_response_time': metrics.response_time,
                'success_rate': metrics.success_rate,
                'consecutive_failures': 0,  # 需要从数据源管理器获取
                'timestamp': metrics.timestamp
            }
            
            for rule in self.alert_rules:
                if not rule.enabled:
                    continue
                
                try:
                    if rule.condition(metrics_dict):
                        await self._trigger_alert(rule, metrics_dict)
                except Exception as e:
                    self.logger.error(f"检查告警规则 {rule.name} 失败: {e}")
    
    async def _trigger_alert(self, rule: AlertRule, metrics: Dict[str, Any]):
        """触发告警"""
        alert = {
            'id': f"{rule.name}_{metrics['source_type']}_{int(time.time())}",
            'rule_name': rule.name,
            'level': rule.level.value,
            'message': rule.message,
            'source_type': metrics['source_type'],
            'timestamp': datetime.now(),
            'metrics': metrics,
            'acknowledged': False
        }
        
        self.alerts.append(alert)
        
        # 调用告警回调
        for callback in self.alert_callbacks:
            try:
                await callback(alert)
            except Exception as e:
                self.logger.error(f"告警回调失败: {e}")
        
        self.logger.warning(f"告警触发: {rule.name} - {rule.message} "
                          f"(数据源: {metrics['source_type']}, 级别: {rule.level.value})")
    
    async def _cleanup_old_data(self):
        """清理旧数据"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=self.config['metrics_retention_hours'])
            
            # 清理历史指标
            for source_type in list(self.health_history.keys()):
                while (self.health_history[source_type] and 
                       self.health_history[source_type][0].timestamp < cutoff_time):
                    self.health_history[source_type].popleft()
            
            # 清理旧告警
            alert_cutoff = datetime.now() - timedelta(days=self.config['alert_retention_days'])
            self.alerts = [alert for alert in self.alerts 
                          if alert['timestamp'] > alert_cutoff]
            
        except Exception as e:
            self.logger.error(f"清理旧数据失败: {e}")
    
    def add_alert_callback(self, callback: Callable):
        """添加告警回调"""
        self.alert_callbacks.append(callback)
    
    def get_health_summary(self) -> Dict[str, Any]:
        """获取健康摘要"""
        summary = {
            'timestamp': datetime.now().isoformat(),
            'total_sources': len(self.current_metrics),
            'source_status': {},
            'overall_health': 'unknown',
            'active_alerts': len([a for a in self.alerts if not a['acknowledged']]),
            'health_distribution': {
                'excellent': 0,
                'good': 0,
                'fair': 0,
                'poor': 0,
                'critical': 0
            }
        }
        
        if not self.current_metrics:
            return summary
        
        # 统计各状态数量
        for metrics in self.current_metrics.values():
            summary['health_distribution'][metrics.status.value] += 1
            
            summary['source_status'][metrics.source_type] = {
                'health_score': round(metrics.health_score, 3),
                'status': metrics.status.value,
                'response_time': round(metrics.response_time, 2),
                'success_rate': round(metrics.success_rate, 3),
                'error_count': metrics.error_count,
                'last_update': metrics.timestamp.isoformat()
            }
        
        # 计算整体健康度
        avg_health_score = sum(m.health_score for m in self.current_metrics.values()) / len(self.current_metrics)
        summary['overall_health'] = self._determine_health_status(avg_health_score).value
        summary['overall_health_score'] = round(avg_health_score, 3)
        
        return summary
    
    def get_source_health_history(self, source_type: str, hours: int = 24) -> List[Dict[str, Any]]:
        """获取数据源健康历史"""
        if source_type not in self.health_history:
            return []
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        history = []
        
        for metrics in self.health_history[source_type]:
            if metrics.timestamp >= cutoff_time:
                history.append({
                    'timestamp': metrics.timestamp.isoformat(),
                    'health_score': round(metrics.health_score, 3),
                    'status': metrics.status.value,
                    'response_time': round(metrics.response_time, 2),
                    'success_rate': round(metrics.success_rate, 3),
                    'error_count': metrics.error_count
                })
        
        return history
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """获取活跃告警"""
        return [alert for alert in self.alerts if not alert['acknowledged']]
    
    def acknowledge_alert(self, alert_id: str):
        """确认告警"""
        for alert in self.alerts:
            if alert['id'] == alert_id:
                alert['acknowledged'] = True
                self.logger.info(f"告警已确认: {alert_id}")
                break
    
    def get_performance_report(self, hours: int = 24) -> Dict[str, Any]:
        """获取性能报告"""
        report = {
            'period_hours': hours,
            'generated_at': datetime.now().isoformat(),
            'source_performance': {},
            'trends': {},
            'recommendations': []
        }
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        for source_type in self.health_history:
            history = [m for m in self.health_history[source_type] 
                      if m.timestamp >= cutoff_time]
            
            if not history:
                continue
            
            # 计算性能指标
            health_scores = [m.health_score for m in history]
            response_times = [m.response_time for m in history]
            success_rates = [m.success_rate for m in history]
            
            report['source_performance'][source_type] = {
                'avg_health_score': round(statistics.mean(health_scores), 3),
                'min_health_score': round(min(health_scores), 3),
                'max_health_score': round(max(health_scores), 3),
                'avg_response_time': round(statistics.mean(response_times), 2),
                'avg_success_rate': round(statistics.mean(success_rates), 3),
                'data_points': len(history),
                'current_status': self.current_metrics.get(source_type, {}).status.value if source_type in self.current_metrics else 'unknown'
            }
            
            # 计算趋势
            if len(health_scores) >= 2:
                trend = 'stable'
                if health_scores[-1] > health_scores[0] + 0.1:
                    trend = 'improving'
                elif health_scores[-1] < health_scores[0] - 0.1:
                    trend = 'declining'
                
                report['trends'][source_type] = trend
        
        # 生成建议
        report['recommendations'] = self._generate_recommendations(report)
        
        return report
    
    def _generate_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """生成优化建议"""
        recommendations = []
        
        for source_type, perf in report['source_performance'].items():
            if perf['avg_health_score'] < 0.5:
                recommendations.append(f"数据源 {source_type} 健康度较低，建议检查网络连接和API状态")
            
            if perf['avg_response_time'] > 5000:
                recommendations.append(f"数据源 {source_type} 响应时间过长，建议优化网络配置")
            
            if perf['avg_success_rate'] < 0.7:
                recommendations.append(f"数据源 {source_type} 成功率较低，建议增加重试机制")
        
        if not recommendations:
            recommendations.append("所有数据源运行正常，无需特别优化")
        
        return recommendations


# 创建全局实例
source_health_monitor = SourceHealthMonitor()
