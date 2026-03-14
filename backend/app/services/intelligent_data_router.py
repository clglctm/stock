"""
智能数据源路由
=============

实现智能的数据源路由，支持故障转移、负载均衡和健康检查。

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import logging
import asyncio
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from app.services.akshare_service import AkShareService
from app.services.magic_sort_data_fetcher import magic_sort_data_fetcher
from app.core.data_requirements import data_requirements_manager
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


class DataSourceStatus(Enum):
    """数据源状态枚举"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class DataSourceHealth:
    """数据源健康状态"""
    name: str
    status: DataSourceStatus
    success_rate: float
    avg_response_time: float
    last_success: Optional[datetime]
    last_failure: Optional[datetime]
    error_count: int
    success_count: int
    consecutive_failures: int


class IntelligentDataRouter:
    """智能数据源路由"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 数据源注册表
        self.data_sources = {
            'akshare_ths': {
                'handler': self._fetch_from_akshare_ths,
                'priority': 1,
                'enabled': True,
                'description': '同花顺财务摘要API'
            },
            'akshare_balance': {
                'handler': self._fetch_from_akshare_balance,
                'priority': 2,
                'enabled': True,
                'description': '同花顺资产负债表API'
            },
            'magic_sort_fetcher': {
                'handler': self._fetch_from_magic_sort_fetcher,
                'priority': 1,
                'enabled': True,
                'description': '神奇排序专用获取器'
            },
            'historical_data': {
                'handler': self._fetch_from_historical_data,
                'priority': 99,
                'enabled': True,
                'description': '历史数据'
            }
        }
        
        # 健康状态监控
        self.health_status = {}
        self.health_check_interval = 300  # 5分钟
        self.last_health_check = None
        
        # 初始化健康状态
        for source_name in self.data_sources:
            self.health_status[source_name] = DataSourceHealth(
                name=source_name,
                status=DataSourceStatus.UNKNOWN,
                success_rate=1.0,
                avg_response_time=0.0,
                last_success=None,
                last_failure=None,
                error_count=0,
                success_count=0,
                consecutive_failures=0
            )
        
        self.logger.info("智能数据源路由初始化完成")
    
    async def get_data_with_fallback(self, stock_code: str, module_name: str) -> Dict[str, Any]:
        """
        带故障转移的数据获取
        
        Args:
            stock_code: 股票代码
            module_name: 模块名称
            
        Returns:
            Dict[str, Any]: 获取的数据
        """
        try:
            self.logger.info(f"开始智能路由数据获取: {stock_code}, 模块: {module_name}")
            
            # 获取模块的数据源配置
            data_sources = data_requirements_manager.get_data_sources(module_name)
            fallback_strategy = data_requirements_manager.get_fallback_strategy(module_name)
            
            # 按优先级排序数据源
            sorted_sources = self._sort_sources_by_priority(data_sources)
            
            last_error = None
            
            # 尝试每个数据源
            for source_name in sorted_sources:
                if not self._is_source_available(source_name):
                    self.logger.warning(f"数据源 {source_name} 不可用，跳过")
                    continue
                
                try:
                    self.logger.debug(f"尝试数据源: {source_name}")
                    start_time = time.time()
                    
                    # 获取数据
                    data = await self._fetch_data_from_source(source_name, stock_code, module_name)
                    
                    # 记录成功
                    response_time = time.time() - start_time
                    self._record_success(source_name, response_time)
                    
                    self.logger.info(f"数据获取成功: {source_name}, 耗时: {response_time:.2f}秒")
                    return data
                    
                except Exception as e:
                    last_error = e
                    self.logger.warning(f"数据源 {source_name} 获取失败: {e}")
                    self._record_failure(source_name, str(e))
                    continue
            
            # 所有数据源都失败，执行故障转移策略
            return await self._execute_fallback_strategy(fallback_strategy, stock_code, module_name, last_error)
            
        except Exception as e:
            self.logger.error(f"智能路由数据获取失败: {e}")
            raise DataSourceError("intelligent_router", f"数据获取失败: {e}")
    
    def _sort_sources_by_priority(self, data_sources: List[str]) -> List[str]:
        """按优先级和健康状态排序数据源"""
        def sort_key(source_name):
            source_config = self.data_sources.get(source_name, {})
            health = self.health_status.get(source_name, DataSourceHealth(
                source_name, DataSourceStatus.UNKNOWN, 0.0, 0.0, None, None, 0, 0, 0
            ))
            
            # 优先级权重 (越小越优先)
            priority_weight = source_config.get('priority', 999)
            
            # 健康状态权重 (健康的数据源优先)
            health_weight = {
                DataSourceStatus.HEALTHY: 0,
                DataSourceStatus.DEGRADED: 1,
                DataSourceStatus.UNHEALTHY: 2,
                DataSourceStatus.UNKNOWN: 3
            }.get(health.status, 3)
            
            # 成功率权重 (成功率高的优先)
            success_weight = 1 - health.success_rate
            
            return (health_weight, priority_weight, success_weight)
        
        return sorted(data_sources, key=sort_key)
    
    def _is_source_available(self, source_name: str) -> bool:
        """检查数据源是否可用"""
        source_config = self.data_sources.get(source_name, {})
        if not source_config.get('enabled', False):
            return False
        
        health = self.health_status.get(source_name, DataSourceHealth(
            source_name, DataSourceStatus.UNKNOWN, 0.0, 0.0, None, None, 0, 0, 0
        ))
        
        # 如果连续失败次数过多，标记为不可用
        if health.consecutive_failures >= 5:
            return False
        
        return True
    
    async def _fetch_data_from_source(self, source_name: str, stock_code: str, module_name: str) -> Dict[str, Any]:
        """从指定数据源获取数据"""
        source_config = self.data_sources.get(source_name, {})
        handler = source_config.get('handler')
        
        if not handler:
            raise DataSourceError(source_name, f"数据源 {source_name} 没有可用的处理器")
        
        return await handler(stock_code, module_name)
    
    async def _fetch_from_akshare_ths(self, stock_code: str, module_name: str) -> Dict[str, Any]:
        """从同花顺财务摘要API获取数据"""
        akshare_service = AkShareService()
        data = await akshare_service._get_financial_indicators(stock_code)
        return data
    
    async def _fetch_from_akshare_balance(self, stock_code: str, module_name: str) -> Dict[str, Any]:
        """从同花顺资产负债表API获取数据"""
        akshare_service = AkShareService()
        # 这里可以调用专门的资产负债表获取方法
        data = await akshare_service._get_financial_indicators(stock_code)
        return data
    
    async def _fetch_from_magic_sort_fetcher(self, stock_code: str, module_name: str) -> Dict[str, Any]:
        """从神奇排序专用获取器获取数据"""
        data = await magic_sort_data_fetcher.get_magic_sort_data(stock_code)
        # 确保数据源字段正确设置
        data['data_source'] = 'magic_sort_fetcher'
        data['module'] = module_name
        return data
    
    async def _fetch_from_historical_data(self, stock_code: str, module_name: str) -> Dict[str, Any]:
        """从历史数据获取数据"""
        # 这里可以实现从数据库获取历史数据的逻辑
        self.logger.warning(f"使用历史数据作为故障转移: {stock_code}")
        return {
            'stock_code': stock_code,
            'data_source': 'historical_data',
            'timestamp': datetime.now().isoformat(),
            'note': '使用历史数据，数据可能不是最新的'
        }
    
    async def _execute_fallback_strategy(self, strategy: str, stock_code: str, module_name: str, last_error: Exception) -> Dict[str, Any]:
        """执行故障转移策略"""
        self.logger.warning(f"执行故障转移策略: {strategy}")
        
        if strategy == "use_historical_data":
            return await self._fetch_from_historical_data(stock_code, module_name)
        elif strategy == "skip_module":
            raise DataSourceError("fallback", f"模块 {module_name} 数据获取失败，跳过处理")
        elif strategy == "partial_data":
            # 返回部分数据
            return {
                'stock_code': stock_code,
                'data_source': 'partial_fallback',
                'timestamp': datetime.now().isoformat(),
                'note': '部分数据获取失败，返回可用数据'
            }
        else:
            raise DataSourceError("fallback", f"未知的故障转移策略: {strategy}")
    
    def _record_success(self, source_name: str, response_time: float):
        """记录数据源成功"""
        if source_name in self.health_status:
            health = self.health_status[source_name]
            health.success_count += 1
            health.consecutive_failures = 0
            health.last_success = datetime.now()
            health.avg_response_time = (
                (health.avg_response_time * (health.success_count - 1) + response_time) / 
                health.success_count
            )
            
            # 更新成功率
            total_requests = health.success_count + health.error_count
            health.success_rate = health.success_count / total_requests if total_requests > 0 else 1.0
            
            # 更新状态
            if health.success_rate >= 0.9:
                health.status = DataSourceStatus.HEALTHY
            elif health.success_rate >= 0.7:
                health.status = DataSourceStatus.DEGRADED
            else:
                health.status = DataSourceStatus.UNHEALTHY
    
    def _record_failure(self, source_name: str, error_message: str):
        """记录数据源失败"""
        if source_name in self.health_status:
            health = self.health_status[source_name]
            health.error_count += 1
            health.consecutive_failures += 1
            health.last_failure = datetime.now()
            
            # 更新成功率
            total_requests = health.success_count + health.error_count
            health.success_rate = health.success_count / total_requests if total_requests > 0 else 0.0
            
            # 更新状态
            if health.success_rate >= 0.9:
                health.status = DataSourceStatus.HEALTHY
            elif health.success_rate >= 0.7:
                health.status = DataSourceStatus.DEGRADED
            else:
                health.status = DataSourceStatus.UNHEALTHY
    
    async def perform_health_check(self):
        """执行健康检查"""
        self.logger.info("开始执行数据源健康检查")
        
        for source_name, source_config in self.data_sources.items():
            if not source_config.get('enabled', False):
                continue
            
            try:
                # 使用测试股票代码进行健康检查
                test_stock_code = "000001"  # 平安银行作为测试
                start_time = time.time()
                
                await self._fetch_data_from_source(source_name, test_stock_code, "magic_sort")
                
                response_time = time.time() - start_time
                self._record_success(source_name, response_time)
                
            except Exception as e:
                self.logger.warning(f"健康检查失败: {source_name} - {e}")
                self._record_failure(source_name, str(e))
        
        self.last_health_check = datetime.now()
        self.logger.info("数据源健康检查完成")
    
    def get_health_report(self) -> Dict[str, Any]:
        """获取健康状态报告"""
        return {
            "timestamp": datetime.now().isoformat(),
            "last_health_check": self.last_health_check.isoformat() if self.last_health_check else None,
            "data_sources": {
                name: {
                    "status": health.status.value,
                    "success_rate": health.success_rate,
                    "avg_response_time": health.avg_response_time,
                    "success_count": health.success_count,
                    "error_count": health.error_count,
                    "consecutive_failures": health.consecutive_failures,
                    "last_success": health.last_success.isoformat() if health.last_success else None,
                    "last_failure": health.last_failure.isoformat() if health.last_failure else None
                }
                for name, health in self.health_status.items()
            }
        }
    
    def enable_source(self, source_name: str, enabled: bool = True):
        """启用或禁用数据源"""
        if source_name in self.data_sources:
            self.data_sources[source_name]['enabled'] = enabled
            self.logger.info(f"数据源 {source_name} {'启用' if enabled else '禁用'}")
        else:
            self.logger.error(f"数据源 {source_name} 不存在")
    
    def update_source_priority(self, source_name: str, priority: int):
        """更新数据源优先级"""
        if source_name in self.data_sources:
            self.data_sources[source_name]['priority'] = priority
            self.logger.info(f"数据源 {source_name} 优先级更新为 {priority}")
        else:
            self.logger.error(f"数据源 {source_name} 不存在")


# 创建全局实例
intelligent_data_router = IntelligentDataRouter()
