"""
监控服务
========

功能特性：
1. 执行状态监控
2. 实时数据统计
3. 告警规则配置
4. 监控数据可视化

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from collections import deque
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import SessionLocal
from app.services.data_source_manager import data_source_manager

logger = logging.getLogger(__name__)


class MonitorService:
    """监控服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 监控数据缓存
        self.execution_history = deque(maxlen=1000)  # 最近1000次执行记录
        self.error_logs = deque(maxlen=500)  # 最近500个错误日志
        self.performance_metrics = deque(maxlen=100)  # 最近100个性能指标
        
        self.logger.info("监控服务初始化完成")
    
    def record_execution(
        self,
        task_name: str,
        status: str,
        execution_time: float,
        success_count: int = 0,
        failed_count: int = 0,
        error_message: Optional[str] = None
    ):
        """记录任务执行"""
        record = {
            'timestamp': datetime.now(),
            'task_name': task_name,
            'status': status,  # 'success', 'failed', 'partial'
            'execution_time': execution_time,
            'success_count': success_count,
            'failed_count': failed_count,
            'error_message': error_message
        }
        
        self.execution_history.append(record)
        
        # 如果是失败或部分成功，记录到错误日志
        if status in ['failed', 'partial']:
            self.error_logs.append(record)
    
    def get_execution_stats(self, hours: int = 24) -> Dict[str, Any]:
        """获取执行统计"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # 过滤指定时间范围内的记录
        recent_records = [
            r for r in self.execution_history
            if r['timestamp'] >= cutoff_time
        ]
        
        if not recent_records:
            return {
                'total_executions': 0,
                'success_rate': 0,
                'average_execution_time': 0,
                'total_success': 0,
                'total_failed': 0
            }
        
        # 计算统计信息
        total = len(recent_records)
        success = sum(1 for r in recent_records if r['status'] == 'success')
        failed = sum(1 for r in recent_records if r['status'] == 'failed')
        avg_time = sum(r['execution_time'] for r in recent_records) / total
        
        return {
            'total_executions': total,
            'success_count': success,
            'failed_count': failed,
            'success_rate': round(success / total * 100, 2) if total > 0 else 0,
            'average_execution_time': round(avg_time, 2),
            'total_success_stocks': sum(r['success_count'] for r in recent_records),
            'total_failed_stocks': sum(r['failed_count'] for r in recent_records)
        }
    
    def get_error_summary(self, hours: int = 24) -> List[Dict[str, Any]]:
        """获取错误摘要"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        recent_errors = [
            r for r in self.error_logs
            if r['timestamp'] >= cutoff_time
        ]
        
        # 按错误类型分组
        error_types = {}
        for error in recent_errors:
            error_msg = error['error_message'] or 'Unknown'
            # 简化错误消息
            error_key = error_msg[:100]  # 取前100个字符
            
            if error_key not in error_types:
                error_types[error_key] = {
                    'error_message': error_key,
                    'count': 0,
                    'last_occurrence': error['timestamp']
                }
            
            error_types[error_key]['count'] += 1
            if error['timestamp'] > error_types[error_key]['last_occurrence']:
                error_types[error_key]['last_occurrence'] = error['timestamp']
        
        # 转换为列表并按次数排序
        error_summary = sorted(
            error_types.values(),
            key=lambda x: x['count'],
            reverse=True
        )
        
        return error_summary[:10]  # 返回前10个最常见错误
    
    def check_alerts(self) -> List[Dict[str, Any]]:
        """检查告警条件"""
        alerts = []
        
        # 获取最近1小时的统计
        stats = self.get_execution_stats(hours=1)
        
        # 检查成功率
        if stats['success_rate'] < 50 and stats['total_executions'] > 0:
            alerts.append({
                'level': 'critical',
                'title': '成功率过低',
                'message': f'最近1小时成功率仅 {stats["success_rate"]:.1f}%',
                'timestamp': datetime.now()
            })
        
        # 检查执行次数
        if stats['total_executions'] == 0:
            alerts.append({
                'level': 'warning',
                'title': '无任务执行',
                'message': '最近1小时内没有执行任何任务',
                'timestamp': datetime.now()
            })
        
        # 检查最近错误
        error_summary = self.get_error_summary(hours=1)
        if error_summary and error_summary[0]['count'] > 10:
            alerts.append({
                'level': 'warning',
                'title': '错误频发',
                'message': f"错误 '{error_summary[0]['error_message']}' 在最近1小时内出现 {error_summary[0]['count']} 次",
                'timestamp': datetime.now()
            })
        
        return alerts
    
    def get_task_performance(self, task_name: str, hours: int = 24) -> Dict[str, Any]:
        """获取任务性能分析"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        task_records = [
            r for r in self.execution_history
            if r['task_name'] == task_name and r['timestamp'] >= cutoff_time
        ]
        
        if not task_records:
            return {
                'task_name': task_name,
                'executions': 0,
                'success_rate': 0,
                'average_time': 0
            }
        
        # 计算性能指标
        total = len(task_records)
        success = sum(1 for r in task_records if r['status'] == 'success')
        avg_time = sum(r['execution_time'] for r in task_records) / total
        min_time = min(r['execution_time'] for r in task_records)
        max_time = max(r['execution_time'] for r in task_records)
        
        return {
            'task_name': task_name,
            'executions': total,
            'success_count': success,
            'failed_count': total - success,
            'success_rate': round(success / total * 100, 2),
            'average_time': round(avg_time, 2),
            'min_time': round(min_time, 2),
            'max_time': round(max_time, 2),
            'total_stocks_processed': sum(r['success_count'] + r['failed_count'] for r in task_records)
        }
    
    def get_recent_executions(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取最近的执行记录"""
        recent = list(self.execution_history)[-limit:]
        
        # 格式化时间
        for record in recent:
            record['timestamp'] = record['timestamp'].isoformat()
        
        return recent
    
    async def get_database_stats(self) -> Dict[str, Any]:
        """获取数据库统计信息"""
        db = SessionLocal()
        try:
            # 获取K线数据统计
            kline_query = text("""
                SELECT 
                    COUNT(DISTINCT stock_code) as total_stocks,
                    COUNT(*) as total_records,
                    MIN(trade_date) as earliest_date,
                    MAX(trade_date) as latest_date
                FROM stock_kline_data
            """)
            
            kline_result = db.execute(kline_query).fetchone()
            
            # 获取数据覆盖率统计
            coverage_query = text("""
                SELECT 
                    AVG(coverage_rate) as avg_coverage,
                    COUNT(*) as covered_stocks
                FROM stock_data_coverage
                WHERE period = 'daily'
            """)
            
            coverage_result = db.execute(coverage_query).fetchone()
            
            return {
                'kline_data': {
                    'total_stocks': kline_result[0],
                    'total_records': kline_result[1],
                    'earliest_date': kline_result[2].isoformat() if kline_result[2] else None,
                    'latest_date': kline_result[3].isoformat() if kline_result[3] else None
                },
                'coverage': {
                    'average_coverage': round(coverage_result[0], 2) if coverage_result[0] else 0,
                    'covered_stocks': coverage_result[1]
                },
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"获取数据库统计失败: {e}")
            return {'error': str(e)}
        finally:
            db.close()
    
    def get_data_source_status(self) -> Dict[str, Any]:
        """获取数据源状态"""
        try:
            # 从数据源管理器获取状态
            source_status = data_source_manager.get_source_status()
            
            # 添加统计分析
            total_requests = sum(s['total_requests'] for s in source_status.values())
            total_success = sum(s['successful_requests'] for s in source_status.values())
            total_failed = sum(s['failed_requests'] for s in source_status.values())
            
            return {
                'sources': source_status,
                'summary': {
                    'total_requests': total_requests,
                    'total_success': total_success,
                    'total_failed': total_failed,
                    'overall_success_rate': round(total_success / total_requests * 100, 2) if total_requests > 0 else 0,
                    'active_sources': sum(1 for s in source_status.values() if s['status'] != 'offline'),
                    'healthy_sources': sum(1 for s in source_status.values() if s['status'] == 'healthy')
                },
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"获取数据源状态失败: {e}")
            return {'error': str(e)}
    
    def generate_quality_comparison_report(self) -> Dict[str, Any]:
        """生成数据质量对比报告"""
        try:
            from app.services.data_quality_service import data_quality_service
            
            # 获取数据源状态
            source_status = data_source_manager.get_source_status()
            
            # 生成各数据源的质量评分
            quality_scores = {}
            for source_name, status in source_status.items():
                quality_scores[source_name] = {
                    'health_score': status['health_score'],
                    'success_rate': status['success_rate'],
                    'avg_response_time': status['avg_response_time'],
                    'quality_level': self._classify_quality_level(
                        status['health_score'],
                        status['success_rate']
                    )
                }
            
            # 排序获取最佳和最差数据源
            sorted_sources = sorted(
                quality_scores.items(),
                key=lambda x: x[1]['health_score'],
                reverse=True
            )
            
            return {
                'sources_quality': quality_scores,
                'best_source': {
                    'name': sorted_sources[0][0],
                    'score': sorted_sources[0][1]['health_score']
                } if sorted_sources else None,
                'worst_source': {
                    'name': sorted_sources[-1][0],
                    'score': sorted_sources[-1][1]['health_score']
                } if sorted_sources and len(sorted_sources) > 1 else None,
                'recommendations': self._generate_recommendations(quality_scores),
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"生成质量对比报告失败: {e}")
            return {'error': str(e)}
    
    def _classify_quality_level(self, health_score: float, success_rate: float) -> str:
        """分类质量等级"""
        avg_score = (health_score + success_rate) / 2
        
        if avg_score >= 0.9:
            return 'excellent'
        elif avg_score >= 0.7:
            return 'good'
        elif avg_score >= 0.5:
            return 'fair'
        else:
            return 'poor'
    
    def _generate_recommendations(self, quality_scores: Dict[str, Any]) -> List[str]:
        """生成推荐建议"""
        recommendations = []
        
        # 检查低质量数据源
        for source_name, scores in quality_scores.items():
            if scores['quality_level'] in ['fair', 'poor']:
                recommendations.append(
                    f"数据源 {source_name} 质量较低，建议检查其连接性和数据完整性"
                )
        
        # 检查高响应时间
        for source_name, scores in quality_scores.items():
            if scores['avg_response_time'] > 5000:  # 超过5秒
                recommendations.append(
                    f"数据源 {source_name} 响应时间较慢 ({scores['avg_response_time']:.0f}ms)，建议优化"
                )
        
        return recommendations
    
    async def get_monitoring_overview(self) -> Dict[str, Any]:
        """获取监控总览"""
        try:
            # 获取各种统计信息
            execution_stats = self.get_execution_stats(hours=24)
            data_source_status = self.get_data_source_status()
            quality_report = self.generate_quality_comparison_report()
            database_stats = await self.get_database_stats()
            
            return {
                'system_health': self._calculate_system_health(execution_stats, data_source_status),
                'execution_stats': execution_stats,
                'data_source_status': data_source_status['summary'],
                'quality_report': quality_report,
                'database_stats': database_stats,
                'alerts': self.check_alerts(),
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"获取监控总览失败: {e}")
            return {'error': str(e)}
    
    def _calculate_system_health(
        self,
        execution_stats: Dict[str, Any],
        data_source_status: Dict[str, Any]
    ) -> Dict[str, Any]:
        """计算系统健康度"""
        try:
            # 综合成功率
            exec_success_rate = execution_stats.get('success_rate', 0)
            source_success_rate = data_source_status.get('summary', {}).get('overall_success_rate', 0)
            
            overall_health = (exec_success_rate + source_success_rate) / 2
            
            # 健康等级
            if overall_health >= 90:
                health_level = 'healthy'
                health_color = 'green'
            elif overall_health >= 70:
                health_level = 'warning'
                health_color = 'yellow'
            else:
                health_level = 'critical'
                health_color = 'red'
            
            return {
                'overall_score': round(overall_health, 2),
                'level': health_level,
                'color': health_color,
                'execution_success_rate': exec_success_rate,
                'data_source_success_rate': source_success_rate
            }
        except Exception as e:
            self.logger.error(f"计算系统健康度失败: {e}")
            return {'overall_score': 0, 'level': 'unknown'}


# 创建全局实例
monitor_service = MonitorService()
