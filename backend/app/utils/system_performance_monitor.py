"""
简化的系统性能监控模块
提供基本的系统性能监控功能
"""

import logging
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class SystemPerformanceMonitor:
    """简化的系统性能监控器"""
    
    def __init__(self):
        self.start_time = datetime.now()
        logger.info("系统性能监控器初始化完成")
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        return {
            "status": "healthy",
            "monitoring_active": True,
            "uptime": str(datetime.now() - self.start_time)
        }

# 全局实例
_system_performance_monitor = None

def get_system_performance_monitor() -> SystemPerformanceMonitor:
    """获取系统性能监控器实例"""
    global _system_performance_monitor
    if _system_performance_monitor is None:
        _system_performance_monitor = SystemPerformanceMonitor()
    return _system_performance_monitor