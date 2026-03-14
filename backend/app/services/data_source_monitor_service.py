"""
数据源监控服务
==============

提供数据源状态监控和健康检查功能，确保数据获取的可靠性

主要功能：
1. 监控AkShare数据源状态
2. 检测数据源可用时间范围
3. 记录数据源性能指标
4. 提供数据源健康报告
5. 自动故障检测和恢复

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
import asyncio
import time
from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
import akshare as ak
import pandas as pd

logger = logging.getLogger(__name__)


class DataSourceStatus(Enum):
    """数据源状态枚举"""
    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


@dataclass
class DataSourceMetrics:
    """数据源性能指标"""
    response_time: float = 0.0
    success_rate: float = 0.0
    error_rate: float = 0.0
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    last_check: Optional[datetime] = None
    last_error: Optional[str] = None


@dataclass
class DataSourceInfo:
    """数据源信息"""
    name: str
    status: DataSourceStatus
    earliest_date: str
    latest_date: str
    total_records: int = 0
    last_updated: Optional[datetime] = None
    metrics: DataSourceMetrics = field(default_factory=DataSourceMetrics)
    error_history: List[str] = field(default_factory=list)


class DataSourceMonitorService:
    """数据源监控服务类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.data_sources = {}
        self.monitoring_active = False
        self.check_interval = 300  # 5分钟检查间隔
        self.timeout = 30  # 请求超时时间
        
        # 初始化数据源
        self._initialize_data_sources()
        
        self.logger.info("数据源监控服务初始化完成")
    
    def _initialize_data_sources(self):
        """初始化数据源"""
        self.data_sources = {
            "akshare": DataSourceInfo(
                name="AkShare",
                status=DataSourceStatus.UNKNOWN,
                earliest_date="2020-01-01",
                latest_date=date.today().strftime("%Y-%m-%d"),
                total_records=0
            )
        }
    
    async def start_monitoring(self):
        """开始监控数据源"""
        if self.monitoring_active:
            self.logger.warning("数据源监控已在运行中")
            return
        
        self.monitoring_active = True
        self.logger.info("开始数据源监控")
        
        # 立即执行一次检查
        await self._perform_health_check()
        
        # 启动定期检查任务
        asyncio.create_task(self._monitoring_loop())
    
    async def stop_monitoring(self):
        """停止监控数据源"""
        self.monitoring_active = False
        self.logger.info("数据源监控已停止")
    
    async def _monitoring_loop(self):
        """监控循环"""
        while self.monitoring_active:
            try:
                await asyncio.sleep(self.check_interval)
                if self.monitoring_active:
                    await self._perform_health_check()
            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(60)  # 异常时等待1分钟再继续
    
    async def _perform_health_check(self):
        """执行健康检查"""
        self.logger.info("开始数据源健康检查")
        
        for source_name, source_info in self.data_sources.items():
            try:
                await self._check_data_source_health(source_name, source_info)
            except Exception as e:
                self.logger.error(f"检查数据源 {source_name} 健康状态失败: {e}")
                source_info.status = DataSourceStatus.OFFLINE
                source_info.metrics.failed_requests += 1
                source_info.metrics.last_error = str(e)
        
        self.logger.info("数据源健康检查完成")
    
    async def _check_data_source_health(self, source_name: str, source_info: DataSourceInfo):
        """检查单个数据源健康状态"""
        start_time = time.time()
        
        try:
            if source_name == "akshare":
                await self._check_akshare_health(source_info)
            else:
                self.logger.warning(f"未知的数据源: {source_name}")
                return
            
            # 更新性能指标
            response_time = time.time() - start_time
            source_info.metrics.response_time = response_time
            source_info.metrics.successful_requests += 1
            source_info.metrics.last_check = datetime.now()
            source_info.status = DataSourceStatus.ONLINE
            
            self.logger.info(f"数据源 {source_name} 健康检查通过，响应时间: {response_time:.2f}秒")
            
        except Exception as e:
            # 更新错误指标
            response_time = time.time() - start_time
            source_info.metrics.response_time = response_time
            source_info.metrics.failed_requests += 1
            source_info.metrics.last_error = str(e)
            source_info.metrics.last_check = datetime.now()
            source_info.status = DataSourceStatus.OFFLINE
            
            # 记录错误历史
            error_msg = f"{datetime.now().isoformat()}: {str(e)}"
            source_info.error_history.append(error_msg)
            if len(source_info.error_history) > 10:  # 只保留最近10个错误
                source_info.error_history.pop(0)
            
            self.logger.error(f"数据源 {source_name} 健康检查失败: {e}")
        
        # 更新总体指标
        source_info.metrics.total_requests += 1
        source_info.metrics.success_rate = (
            source_info.metrics.successful_requests / source_info.metrics.total_requests
            if source_info.metrics.total_requests > 0 else 0
        )
        source_info.metrics.error_rate = (
            source_info.metrics.failed_requests / source_info.metrics.total_requests
            if source_info.metrics.total_requests > 0 else 0
        )
    
    async def _check_akshare_health(self, source_info: DataSourceInfo):
        """检查AkShare数据源健康状态"""
        try:
            # 测试获取股票列表
            stock_list = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(
                    None, 
                    lambda: ak.stock_zh_a_spot_em()
                ),
                timeout=self.timeout
            )
            
            if stock_list is None or stock_list.empty:
                raise Exception("AkShare返回空股票列表")
            
            # 测试获取K线数据（使用一个常见的股票代码）
            test_stock = "000001"  # 平安银行
            kline_data = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: ak.stock_zh_a_hist(
                        symbol=test_stock,
                        period="daily",
                        adjust="qfq"
                    )
                ),
                timeout=self.timeout
            )
            
            if kline_data is None or kline_data.empty:
                raise Exception(f"AkShare无法获取股票 {test_stock} 的K线数据")
            
            # 更新数据源信息
            source_info.total_records = len(stock_list)
            source_info.last_updated = datetime.now()
            
            # 检测时间范围
            if not kline_data.empty:
                dates = kline_data['日期'] if '日期' in kline_data.columns else kline_data.iloc[:, 0]
                if len(dates) > 0:
                    earliest_date = min(dates).strftime("%Y-%m-%d") if hasattr(min(dates), 'strftime') else str(min(dates))
                    latest_date = max(dates).strftime("%Y-%m-%d") if hasattr(max(dates), 'strftime') else str(max(dates))
                    source_info.earliest_date = earliest_date
                    source_info.latest_date = latest_date
            
            self.logger.info(f"AkShare健康检查通过: 股票数量={len(stock_list)}, K线数据量={len(kline_data)}")
            
        except asyncio.TimeoutError:
            raise Exception(f"AkShare请求超时（{self.timeout}秒）")
        except Exception as e:
            raise Exception(f"AkShare健康检查失败: {str(e)}")
    
    def get_data_source_status(self, source_name: str = None) -> Dict[str, Any]:
        """获取数据源状态"""
        if source_name:
            if source_name not in self.data_sources:
                return {"error": f"数据源 {source_name} 不存在"}
            
            source_info = self.data_sources[source_name]
            return self._format_source_info(source_info)
        
        # 返回所有数据源状态
        return {
            "monitoring_active": self.monitoring_active,
            "check_interval": self.check_interval,
            "data_sources": {
                name: self._format_source_info(info) 
                for name, info in self.data_sources.items()
            }
        }
    
    def _format_source_info(self, source_info: DataSourceInfo) -> Dict[str, Any]:
        """格式化数据源信息"""
        return {
            "name": source_info.name,
            "status": source_info.status.value,
            "earliest_date": source_info.earliest_date,
            "latest_date": source_info.latest_date,
            "total_records": source_info.total_records,
            "last_updated": source_info.last_updated.isoformat() if source_info.last_updated else None,
            "metrics": {
                "response_time": source_info.metrics.response_time,
                "success_rate": source_info.metrics.success_rate,
                "error_rate": source_info.metrics.error_rate,
                "total_requests": source_info.metrics.total_requests,
                "successful_requests": source_info.metrics.successful_requests,
                "failed_requests": source_info.metrics.failed_requests,
                "last_check": source_info.metrics.last_check.isoformat() if source_info.metrics.last_check else None,
                "last_error": source_info.metrics.last_error
            },
            "error_history": source_info.error_history[-5:]  # 只返回最近5个错误
        }
    
    async def test_data_source(self, source_name: str, test_params: Dict[str, Any] = None) -> Dict[str, Any]:
        """测试数据源"""
        if source_name not in self.data_sources:
            return {"success": False, "error": f"数据源 {source_name} 不存在"}
        
        source_info = self.data_sources[source_name]
        start_time = time.time()
        
        try:
            if source_name == "akshare":
                result = await self._test_akshare(test_params or {})
            else:
                return {"success": False, "error": f"不支持的数据源: {source_name}"}
            
            response_time = time.time() - start_time
            
            return {
                "success": True,
                "response_time": response_time,
                "result": result,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            response_time = time.time() - start_time
            return {
                "success": False,
                "error": str(e),
                "response_time": response_time,
                "timestamp": datetime.now().isoformat()
            }
    
    async def _test_akshare(self, test_params: Dict[str, Any]) -> Dict[str, Any]:
        """测试AkShare数据源"""
        try:
            # 默认测试参数
            stock_code = test_params.get("stock_code", "000001")
            period = test_params.get("period", "daily")
            
            # 测试获取K线数据
            kline_data = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: ak.stock_zh_a_hist(
                        symbol=stock_code,
                        period=period,
                        adjust="qfq"
                    )
                ),
                timeout=self.timeout
            )
            
            if kline_data is None or kline_data.empty:
                raise Exception(f"无法获取股票 {stock_code} 的K线数据")
            
            return {
                "stock_code": stock_code,
                "period": period,
                "data_count": len(kline_data),
                "columns": list(kline_data.columns),
                "sample_data": kline_data.head(3).to_dict() if len(kline_data) > 0 else {}
            }
            
        except Exception as e:
            raise Exception(f"AkShare测试失败: {str(e)}")
    
    def get_health_report(self) -> Dict[str, Any]:
        """获取健康报告"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "monitoring_active": self.monitoring_active,
            "overall_status": "healthy",
            "data_sources": {},
            "summary": {
                "total_sources": len(self.data_sources),
                "online_sources": 0,
                "offline_sources": 0,
                "degraded_sources": 0
            }
        }
        
        for name, info in self.data_sources.items():
            source_report = self._format_source_info(info)
            report["data_sources"][name] = source_report
            
            # 统计状态
            if info.status == DataSourceStatus.ONLINE:
                report["summary"]["online_sources"] += 1
            elif info.status == DataSourceStatus.OFFLINE:
                report["summary"]["offline_sources"] += 1
            elif info.status == DataSourceStatus.DEGRADED:
                report["summary"]["degraded_sources"] += 1
        
        # 确定整体状态
        if report["summary"]["offline_sources"] > 0:
            report["overall_status"] = "unhealthy"
        elif report["summary"]["degraded_sources"] > 0:
            report["overall_status"] = "degraded"
        
        return report
    
    def clear_error_history(self, source_name: str = None):
        """清除错误历史"""
        if source_name:
            if source_name in self.data_sources:
                self.data_sources[source_name].error_history.clear()
                self.data_sources[source_name].metrics.last_error = None
                self.logger.info(f"已清除数据源 {source_name} 的错误历史")
        else:
            for name, info in self.data_sources.items():
                info.error_history.clear()
                info.metrics.last_error = None
            self.logger.info("已清除所有数据源的错误历史")


# 创建单例实例
data_source_monitor_service = DataSourceMonitorService()
