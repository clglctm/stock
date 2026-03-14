"""
数据源管理器
=============

统一管理多个股票数据源，提供智能选择、健康监控和故障切换功能。

功能特性：
1. 多数据源统一接口
2. 智能数据源选择算法
3. 实时健康度监控
4. 自动故障切换
5. 数据质量验证
6. 性能统计和分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Union
from collections import deque, defaultdict
import random

logger = logging.getLogger(__name__)


class DataSourceType(Enum):
    """数据源类型枚举"""
    AKSHARE = "akshare"
    EASTMONEY = "eastmoney"
    SINA = "sina"
    YFINANCE = "yfinance"
    TENCENT = "tencent"
    LOCAL_CACHE = "local_cache"


class DataSourceStatus(Enum):
    """数据源状态枚举"""
    HEALTHY = "healthy"          # 健康
    DEGRADED = "degraded"        # 降级
    UNHEALTHY = "unhealthy"      # 不健康
    OFFLINE = "offline"          # 离线


@dataclass
class DataSourceMetrics:
    """数据源性能指标"""
    source_type: DataSourceType
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    avg_response_time: float = 0.0
    last_success_time: Optional[datetime] = None
    last_failure_time: Optional[datetime] = None
    consecutive_failures: int = 0
    health_score: float = 1.0
    status: DataSourceStatus = DataSourceStatus.HEALTHY
    error_counts: Dict[str, int] = field(default_factory=dict)
    recent_response_times: deque = field(default_factory=lambda: deque(maxlen=100))
    # 新增字段
    isolated_until: Optional[datetime] = None  # 隔离截止时间
    recovery_attempts: int = 0  # 恢复尝试次数


@dataclass
class DataSourceConfig:
    """数据源配置"""
    source_type: DataSourceType
    priority: int = 1  # 优先级，数字越小优先级越高
    enabled: bool = True
    max_retries: int = 3
    timeout: float = 10.0
    weight: float = 1.0  # 权重，用于负载均衡
    fallback_enabled: bool = True
    # 新增配置
    max_consecutive_failures: int = 5  # 最大连续失败次数
    isolation_duration: int = 300  # 隔离时长（秒）
    recovery_threshold: float = 0.8  # 恢复阈值（健康评分）
    # 批量模式配置
    batch_mode_enabled: bool = False  # 批量模式标志
    batch_max_consecutive_failures: int = 20  # 批量模式下的失败阈值
    batch_isolation_duration: int = 120  # 批量模式下的隔离时长（秒）


class DataSourceInterface(ABC):
    """数据源接口抽象类"""
    
    @abstractmethod
    async def get_kline_data(self, stock_code: str, period: str = "daily", 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: int = 1000) -> Dict[str, Any]:
        """获取K线数据"""
        pass
    
    @abstractmethod
    async def get_stock_basic_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        pass
    
    @abstractmethod
    def get_source_type(self) -> DataSourceType:
        """获取数据源类型"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        pass


class DataSourceManager:
    """数据源管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.data_sources: Dict[DataSourceType, DataSourceInterface] = {}
        self.source_configs: Dict[DataSourceType, DataSourceConfig] = {}
        self.source_metrics: Dict[DataSourceType, DataSourceMetrics] = {}
        self.fallback_chain: List[DataSourceType] = []
        
        # 初始化默认配置
        self._initialize_default_configs()
        
        # 健康检查任务
        self._health_check_task: Optional[asyncio.Task] = None
        self._is_running = False
        
        self.logger.info("数据源管理器初始化完成")
    
    def _initialize_default_configs(self):
        """初始化默认配置"""
        default_configs = {
            DataSourceType.AKSHARE: DataSourceConfig(
                source_type=DataSourceType.AKSHARE,
                priority=1,  # 最高优先级，作为主力数据源
                enabled=True,  # 启用AkShare作为主力数据源
                max_retries=3,  # 标准重试次数
                timeout=30.0,   # 增加超时时间以适应AkShare的响应特点
                weight=1.0,    # 最高权重
                fallback_enabled=True,  # 启用回退
                max_consecutive_failures=5,
                isolation_duration=300,
                recovery_threshold=0.8,
                batch_max_consecutive_failures=20,
                batch_isolation_duration=120
            ),
            DataSourceType.EASTMONEY: DataSourceConfig(
                source_type=DataSourceType.EASTMONEY,
                priority=1,  # 提高优先级
                enabled=True,
                max_retries=3,
                timeout=8.0,
                weight=1.0,   # 提高权重
                fallback_enabled=True,
                max_consecutive_failures=5,
                isolation_duration=300,
                recovery_threshold=0.8,
                batch_max_consecutive_failures=20,
                batch_isolation_duration=120
            ),
            DataSourceType.SINA: DataSourceConfig(
                source_type=DataSourceType.SINA,
                priority=2,  # 提高优先级
                enabled=True,
                max_retries=3,
                timeout=5.0,
                weight=0.8,   # 提高权重
                fallback_enabled=True,
                max_consecutive_failures=5,
                isolation_duration=300,
                recovery_threshold=0.8,
                batch_max_consecutive_failures=20,
                batch_isolation_duration=120
            ),
            DataSourceType.YFINANCE: DataSourceConfig(
                source_type=DataSourceType.YFINANCE,
                priority=3,
                enabled=True,
                max_retries=3,
                timeout=15.0,
                weight=0.8,
                fallback_enabled=True,
                max_consecutive_failures=5,
                isolation_duration=300,
                recovery_threshold=0.8,
                batch_max_consecutive_failures=15,
                batch_isolation_duration=120
            ),
            DataSourceType.TENCENT: DataSourceConfig(
                source_type=DataSourceType.TENCENT,
                priority=4,
                enabled=True,
                max_retries=3,
                timeout=5.0,
                weight=0.6,
                fallback_enabled=True,
                max_consecutive_failures=5,
                isolation_duration=300,
                recovery_threshold=0.8,
                batch_max_consecutive_failures=15,
                batch_isolation_duration=120
            ),
            DataSourceType.LOCAL_CACHE: DataSourceConfig(
                source_type=DataSourceType.LOCAL_CACHE,
                priority=5,
                enabled=True,
                max_retries=1,
                timeout=1.0,
                weight=0.3,
                fallback_enabled=False,
                max_consecutive_failures=3,  # 本地缓存失败阈值较低
                isolation_duration=180,  # 3分钟隔离期
                recovery_threshold=0.9
            )
        }
        
        for source_type, config in default_configs.items():
            self.source_configs[source_type] = config
            self.source_metrics[source_type] = DataSourceMetrics(source_type=source_type)
        
        # 设置故障切换链 - AkShare作为主力，其他数据源作为备选
        self.fallback_chain = [
            DataSourceType.AKSHARE,  # 主力数据源
            DataSourceType.EASTMONEY,
            DataSourceType.SINA,
            DataSourceType.YFINANCE,  # 新增YFinance数据源
            DataSourceType.TENCENT,
            DataSourceType.LOCAL_CACHE
        ]
    
    def register_data_source(self, source: DataSourceInterface, config: Optional[DataSourceConfig] = None):
        """注册数据源"""
        source_type = source.get_source_type()
        self.data_sources[source_type] = source
        
        if config:
            self.source_configs[source_type] = config
        
        self.logger.info(f"数据源 {source_type.value} 注册成功")
    
    def enable_batch_mode(self):
        """启用批量模式 - 放宽隔离策略"""
        for source_type, config in self.source_configs.items():
            config.batch_mode_enabled = True
        self.logger.info("已启用批量模式 - 使用宽松的隔离策略")
    
    def disable_batch_mode(self):
        """禁用批量模式 - 恢复正常隔离策略"""
        for source_type, config in self.source_configs.items():
            config.batch_mode_enabled = False
        self.logger.info("已禁用批量模式 - 恢复正常隔离策略")
    
    def is_batch_mode_enabled(self) -> bool:
        """检查是否处于批量模式"""
        # 检查任一数据源是否启用批量模式
        for config in self.source_configs.values():
            if config.batch_mode_enabled:
                return True
        return False
    
    def unregister_data_source(self, source_type: DataSourceType):
        """注销数据源"""
        if source_type in self.data_sources:
            del self.data_sources[source_type]
            self.logger.info(f"数据源 {source_type.value} 注销成功")
    
    async def start_health_monitoring(self):
        """启动健康监控"""
        if self._is_running:
            return
        
        self._is_running = True
        self._health_check_task = asyncio.create_task(self._health_monitoring_loop())
        self.logger.info("数据源健康监控已启动")
    
    async def stop_health_monitoring(self):
        """停止健康监控"""
        self._is_running = False
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
        self.logger.info("数据源健康监控已停止")
    
    async def _health_monitoring_loop(self):
        """健康监控循环"""
        while self._is_running:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(30)  # 每30秒检查一次
            except Exception as e:
                self.logger.error(f"健康监控循环异常: {e}")
                await asyncio.sleep(60)  # 异常时延长检查间隔
    
    async def _perform_health_checks(self):
        """执行健康检查"""
        for source_type, source in self.data_sources.items():
            if not self.source_configs[source_type].enabled:
                continue
            
            metrics = self.source_metrics[source_type]
            config = self.source_configs[source_type]
            
            # 检查是否处于隔离期
            if metrics.isolated_until and datetime.now() < metrics.isolated_until:
                self.logger.debug(f"数据源 {source_type.value} 处于隔离期，跳过健康检查")
                continue
            
            # 如果被隔离但隔离期已过，尝试恢复
            if metrics.isolated_until and datetime.now() >= metrics.isolated_until:
                self.logger.info(f"数据源 {source_type.value} 隔离期结束，尝试恢复")
                metrics.isolated_until = None
                metrics.recovery_attempts += 1
            
            try:
                start_time = time.time()
                is_healthy = await source.health_check()
                response_time = (time.time() - start_time) * 1000  # 转换为毫秒
                
                metrics.total_requests += 1
                
                if is_healthy:
                    # 如果从隔离状态恢复，记录日志
                    was_isolated = metrics.isolated_until is not None
                    
                    metrics.successful_requests += 1
                    metrics.last_success_time = datetime.now()
                    metrics.consecutive_failures = 0
                    metrics.status = DataSourceStatus.HEALTHY
                    metrics.recovery_attempts = 0  # 恢复成功，重置尝试次数
                    metrics.isolated_until = None  # 清除隔离状态
                    
                    if was_isolated:
                        self.logger.info(f"数据源 {source_type.value} 已成功恢复")
                    
                else:
                    metrics.failed_requests += 1
                    metrics.last_failure_time = datetime.now()
                    metrics.consecutive_failures += 1
                    metrics.status = DataSourceStatus.UNHEALTHY
                    
                    # 根据批量模式使用不同的隔离阈值
                    max_failures = (config.batch_max_consecutive_failures 
                                   if config.batch_mode_enabled 
                                   else config.max_consecutive_failures)
                    isolation_duration = (config.batch_isolation_duration 
                                         if config.batch_mode_enabled 
                                         else config.isolation_duration)
                    
                    # 检查是否需要隔离
                    if metrics.consecutive_failures >= max_failures:
                        isolation_end = datetime.now() + timedelta(seconds=isolation_duration)
                        metrics.isolated_until = isolation_end
                        mode_str = "批量模式" if config.batch_mode_enabled else "正常模式"
                        self.logger.warning(
                            f"数据源 {source_type.value} 连续失败 {metrics.consecutive_failures} 次（{mode_str}），"
                            f"将隔离至 {isolation_end.isoformat()}"
                        )
                
                # 更新响应时间
                metrics.recent_response_times.append(response_time)
                metrics.avg_response_time = sum(metrics.recent_response_times) / len(metrics.recent_response_times)
                
                # 更新健康度评分
                self._update_health_score(metrics)
                
            except Exception as e:
                metrics.total_requests += 1
                metrics.failed_requests += 1
                metrics.last_failure_time = datetime.now()
                metrics.consecutive_failures += 1
                metrics.status = DataSourceStatus.OFFLINE
                
                error_type = type(e).__name__
                metrics.error_counts[error_type] = metrics.error_counts.get(error_type, 0) + 1
                
                # 根据批量模式使用不同的隔离阈值
                max_failures = (config.batch_max_consecutive_failures 
                               if config.batch_mode_enabled 
                               else config.max_consecutive_failures)
                isolation_duration = (config.batch_isolation_duration 
                                     if config.batch_mode_enabled 
                                     else config.isolation_duration)
                
                # 检查是否需要隔离
                if metrics.consecutive_failures >= max_failures:
                    isolation_end = datetime.now() + timedelta(seconds=isolation_duration)
                    metrics.isolated_until = isolation_end
                    mode_str = "批量模式" if config.batch_mode_enabled else "正常模式"
                    self.logger.error(
                        f"数据源 {source_type.value} 连续失败 {metrics.consecutive_failures} 次（{mode_str}），"
                        f"将隔离至 {isolation_end.isoformat()}"
                    )
                else:
                    self.logger.warning(f"数据源 {source_type.value} 健康检查失败: {e}")
    
    def _update_health_score(self, metrics: DataSourceMetrics):
        """更新健康度评分"""
        if metrics.total_requests == 0:
            metrics.health_score = 1.0
            return
        
        # 基础成功率
        success_rate = metrics.successful_requests / metrics.total_requests
        
        # 响应时间因子（响应时间越短，评分越高）
        response_time_factor = max(0, 1 - (metrics.avg_response_time / 10000))  # 10秒为基准
        
        # 连续失败惩罚
        failure_penalty = max(0, 1 - (metrics.consecutive_failures * 0.1))
        
        # 综合评分
        metrics.health_score = (success_rate * 0.6 + response_time_factor * 0.3 + failure_penalty * 0.1)
        metrics.health_score = max(0, min(1, metrics.health_score))
        
        # 根据健康度评分更新状态
        if metrics.health_score >= 0.8:
            metrics.status = DataSourceStatus.HEALTHY
        elif metrics.health_score >= 0.5:
            metrics.status = DataSourceStatus.DEGRADED
        elif metrics.health_score >= 0.2:
            metrics.status = DataSourceStatus.UNHEALTHY
        else:
            metrics.status = DataSourceStatus.OFFLINE
    
    def get_best_data_source(self, stock_code: Optional[str] = None) -> Optional[DataSourceType]:
        """获取最佳数据源"""
        available_sources = []
        
        for source_type in self.fallback_chain:
            if source_type not in self.data_sources:
                continue
            
            config = self.source_configs[source_type]
            if not config.enabled:
                continue
            
            metrics = self.source_metrics[source_type]
            
            # 跳过离线或隔离的数据源
            if metrics.status == DataSourceStatus.OFFLINE:
                continue
            
            # 跳过隔离中的数据源
            if metrics.isolated_until and datetime.now() < metrics.isolated_until:
                continue
            
            # 计算综合评分（改进版）
            # 1. 健康度评分（40%）
            health_score_component = metrics.health_score * 0.4
            
            # 2. 优先级评分（30%）
            priority_score_component = (1.0 / config.priority) * 0.3
            
            # 3. 权重评分（20%）
            weight_score_component = config.weight * 0.2
            
            # 4. 连续性评分（10%）
            # 连续失败次数越少，评分越高
            continuity_score = max(0, 1 - metrics.consecutive_failures * 0.1) * 0.1
            
            # 5. 隔离状态惩罚（额外）
            # 如果隔离期刚过，给予一定的惩罚
            isolation_penalty = 0
            if metrics.isolated_until and datetime.now() >= metrics.isolated_until:
                # 隔离期刚过，给予较小惩罚
                isolation_penalty = 0.05
            
            total_score = (
                health_score_component +
                priority_score_component +
                weight_score_component +
                continuity_score -
                isolation_penalty
            )
            
            available_sources.append((source_type, total_score))
        
        if not available_sources:
            return None
        
        # 按评分排序，选择最高分的
        available_sources.sort(key=lambda x: x[1], reverse=True)
        return available_sources[0][0]
    
    async def get_kline_data_with_fallback(self, stock_code: str, period: str = "daily",
                                         start_date: Optional[str] = None,
                                         end_date: Optional[str] = None,
                                         limit: int = 1000,
                                         force_try_isolated: bool = False) -> Dict[str, Any]:
        """使用故障切换获取K线数据（增强版，支持快速恢复和强制尝试）"""
        last_error = None
        attempted_sources = []
        skipped_sources = []  # 记录跳过的数据源及原因
        
        for source_type in self.fallback_chain:
            skip_reason = None
            
            if source_type not in self.data_sources:
                skip_reason = "未注册"
                skipped_sources.append(f"{source_type.value}: {skip_reason}")
                continue
            
            config = self.source_configs[source_type]
            if not config.enabled:
                skip_reason = "已禁用"
                skipped_sources.append(f"{source_type.value}: {skip_reason}")
                continue
            
            metrics = self.source_metrics[source_type]
            
            # 跳过离线或隔离的数据源（除非强制尝试）
            if metrics.status == DataSourceStatus.OFFLINE:
                if not force_try_isolated:
                    skip_reason = "离线状态"
                    skipped_sources.append(f"{source_type.value}: {skip_reason}")
                    continue
            
            # 跳过隔离中的数据源（除非是最后一个备选或强制尝试）
            if metrics.isolated_until and datetime.now() < metrics.isolated_until:
                if force_try_isolated:
                    # 强制尝试模式下，清除隔离状态
                    self.logger.info(f"强制尝试模式：清除数据源 {source_type.value} 的隔离状态")
                    metrics.isolated_until = None
                    metrics.consecutive_failures = 0
                elif source_type != self.fallback_chain[-1]:
                    skip_reason = f"隔离中（至{metrics.isolated_until.isoformat()}）"
                    skipped_sources.append(f"{source_type.value}: {skip_reason}")
                    self.logger.debug(f"数据源 {source_type.value} 处于隔离期，跳过")
                    continue
            
            source = self.data_sources[source_type]
            attempted_sources.append(source_type.value)
            
            try:
                start_time = time.time()
                result = await asyncio.wait_for(
                    source.get_kline_data(stock_code, period, start_date, end_date, limit),
                    timeout=config.timeout
                )
                
                response_time = (time.time() - start_time) * 1000
                
                # 更新指标
                was_isolated = metrics.isolated_until is not None
                metrics.total_requests += 1
                metrics.successful_requests += 1
                metrics.last_success_time = datetime.now()
                metrics.consecutive_failures = 0
                metrics.recent_response_times.append(response_time)
                metrics.avg_response_time = sum(metrics.recent_response_times) / len(metrics.recent_response_times)
                
                # 快速恢复：清除隔离状态
                if was_isolated:
                    metrics.isolated_until = None
                    metrics.recovery_attempts = 0
                    self.logger.info(f"数据源 {source_type.value} 快速恢复成功")
                
                self._update_health_score(metrics)
                
                self.logger.info(f"数据源 {source_type.value} 成功获取 {stock_code} 的K线数据")
                
                # 提取实际的数据内容
                actual_data = result
                if isinstance(result, dict) and 'data' in result:
                    actual_data = result['data']
                
                # 验证数据是否为空
                if not actual_data or (isinstance(actual_data, list) and len(actual_data) == 0):
                    raise Exception(f"数据源返回空数据")
                
                return {
                    'success': True,
                    'data': actual_data,
                    'source': source_type.value,
                    'response_time': response_time
                }
                
            except Exception as e:
                last_error = e
                metrics.total_requests += 1
                metrics.failed_requests += 1
                metrics.last_failure_time = datetime.now()
                metrics.consecutive_failures += 1
                
                error_type = type(e).__name__
                metrics.error_counts[error_type] = metrics.error_counts.get(error_type, 0) + 1
                
                # 检查是否是IP封禁异常
                try:
                    from app.core.exceptions import IPBannedException
                    if isinstance(e, IPBannedException):
                        # IP被封禁，立即隔离并切换到备用源
                        self.logger.warning(f"检测到IP封禁: {source_type.value}，立即隔离并切换到备用源")
                        await self.handle_ip_ban(source_type)
                        # 继续尝试下一个数据源
                        continue
                except ImportError:
                    pass
                
                self._update_health_score(metrics)
                
                self.logger.warning(f"数据源 {source_type.value} 获取 {stock_code} K线数据失败: {e}")
                
                # 根据批量模式使用不同的隔离阈值
                max_failures = (config.batch_max_consecutive_failures 
                               if config.batch_mode_enabled 
                               else config.max_consecutive_failures)
                isolation_duration = (config.batch_isolation_duration 
                                     if config.batch_mode_enabled 
                                     else config.isolation_duration)
                
                # 检查是否需要隔离
                if metrics.consecutive_failures >= max_failures:
                    isolation_end = datetime.now() + timedelta(seconds=isolation_duration)
                    metrics.isolated_until = isolation_end
                    mode_str = "批量模式" if config.batch_mode_enabled else "正常模式"
                    self.logger.warning(
                        f"数据源 {source_type.value} 连续失败 {metrics.consecutive_failures} 次（{mode_str}），"
                        f"将隔离至 {isolation_end.isoformat()}"
                    )
                
                # 如果连续失败次数过多且达到最大重试次数，暂时禁用该数据源
                if metrics.consecutive_failures >= config.max_retries:
                    metrics.status = DataSourceStatus.OFFLINE
                    self.logger.error(f"数据源 {source_type.value} 连续失败次数过多，暂时禁用")
        
        # 所有数据源都失败
        error_msg = str(last_error) if last_error else "所有数据源都不可用"
    
    async def handle_ip_ban(self, source_type: DataSourceType) -> None:
        """
        处理IP封禁：立即隔离数据源并记录
        
        Args:
            source_type: 被封禁的数据源类型
        """
        try:
            if source_type not in self.source_metrics:
                return
            
            metrics = self.source_metrics[source_type]
            
            # 立即隔离（隔离时间较长，因为IP封禁通常需要较长时间恢复）
            isolation_duration = 3600  # 1小时
            isolation_end = datetime.now() + timedelta(seconds=isolation_duration)
            metrics.isolated_until = isolation_end
            metrics.status = DataSourceStatus.OFFLINE
            metrics.consecutive_failures = 999  # 标记为严重失败
            
            self.logger.error(
                f"数据源 {source_type.value} IP被封禁，已隔离至 {isolation_end.isoformat()}，"
                f"系统将自动使用备用数据源"
            )
            
            # 记录到错误统计
            metrics.error_counts['IP_BANNED'] = metrics.error_counts.get('IP_BANNED', 0) + 1
            
        except Exception as e:
            self.logger.error(f"处理IP封禁异常: {e}")
        if skipped_sources:
            error_msg += f"，跳过的数据源: {', '.join(skipped_sources)}"
        
        # 如果attempted_sources为空，记录详细日志
        if not attempted_sources:
            self.logger.error(
                f"所有数据源都被跳过！股票: {stock_code}, "
                f"跳过的原因: {', '.join(skipped_sources) if skipped_sources else '未知'}"
            )
        
        return {
            'success': False,
            'error': error_msg,
            'source': None,
            'response_time': 0,
            'attempted_sources': attempted_sources,
            'skipped_sources': skipped_sources
        }
    
    def get_source_status(self) -> Dict[str, Any]:
        """获取所有数据源状态"""
        status = {}
        
        for source_type, metrics in self.source_metrics.items():
            config = self.source_configs[source_type]
            
            status[source_type.value] = {
                'enabled': config.enabled,
                'status': metrics.status.value,
                'health_score': round(metrics.health_score, 3),
                'priority': config.priority,
                'weight': config.weight,
                'total_requests': metrics.total_requests,
                'successful_requests': metrics.successful_requests,
                'failed_requests': metrics.failed_requests,
                'success_rate': round(metrics.successful_requests / max(metrics.total_requests, 1), 3),
                'avg_response_time': round(metrics.avg_response_time, 2),
                'consecutive_failures': metrics.consecutive_failures,
                'last_success_time': metrics.last_success_time.isoformat() if metrics.last_success_time else None,
                'last_failure_time': metrics.last_failure_time.isoformat() if metrics.last_failure_time else None,
                'error_counts': dict(metrics.error_counts)
            }
        
        return status
    
    def get_recommended_source(self) -> Optional[DataSourceType]:
        """获取推荐的数据源"""
        return self.get_best_data_source()
    
    def reset_source_metrics(self, source_type: Optional[DataSourceType] = None):
        """重置数据源指标"""
        if source_type:
            if source_type in self.source_metrics:
                self.source_metrics[source_type] = DataSourceMetrics(source_type=source_type)
                self.logger.info(f"数据源 {source_type.value} 指标已重置")
        else:
            for st in self.source_metrics:
                self.source_metrics[st] = DataSourceMetrics(source_type=st)
            self.logger.info("所有数据源指标已重置")
    
    def _get_source_type_by_name(self, source_name: str) -> Optional[DataSourceType]:
        """通过名称获取数据源类型"""
        name_map = {
            'akshare': DataSourceType.AKSHARE,
            'eastmoney': DataSourceType.EASTMONEY,
            'sina': DataSourceType.SINA,
            'yfinance': DataSourceType.YFINANCE,
            'tencent': DataSourceType.TENCENT,
            'local_cache': DataSourceType.LOCAL_CACHE
        }
        
        return name_map.get(source_name.lower(), None)


# 全局数据源管理器实例
data_source_manager = DataSourceManager()
