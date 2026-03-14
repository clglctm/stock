"""
时间范围验证服务
================

提供智能时间范围验证和建议功能，解决用户选择未来日期导致的数据获取失败问题

主要功能：
1. 验证时间范围的有效性
2. 检查数据源可用时间范围
3. 提供时间范围调整建议
4. 记录验证结果和调整日志

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ValidationResult(Enum):
    """验证结果枚举"""
    VALID = "valid"
    INVALID = "invalid"
    ADJUSTED = "adjusted"


@dataclass
class TimeRangeValidationResult:
    """时间范围验证结果"""
    is_valid: bool
    message: str
    adjusted_range: Optional[Dict[str, str]] = None
    suggestions: Optional[List[Dict[str, str]]] = None
    validation_details: Optional[Dict[str, Any]] = None


@dataclass
class DataSourceTimeRange:
    """数据源时间范围"""
    earliest_date: str
    latest_date: str
    status: str
    last_check: str
    total_records: int = 0


class TimeRangeValidationService:
    """时间范围验证服务类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.max_days_default = 365 * 5  # 默认最大5年
        self.cache = {}  # 简单的内存缓存
        self.cache_timeout = 300  # 5分钟缓存超时
        
    async def validate_time_range(
        self,
        start_date: str,
        end_date: str,
        max_days: Optional[int] = None,
        allow_future_dates: bool = False,
        require_data_source_check: bool = True,
        data_source_info: Optional[DataSourceTimeRange] = None
    ) -> TimeRangeValidationResult:
        """
        验证时间范围
        
        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            max_days: 最大天数限制
            allow_future_dates: 是否允许未来日期
            require_data_source_check: 是否需要数据源检查
            data_source_info: 数据源信息
            
        Returns:
            TimeRangeValidationResult: 验证结果
        """
        try:
            self.logger.info(f"开始验证时间范围: {start_date} 至 {end_date}")
            
            # 基础验证
            basic_result = self._validate_basic_time_range(
                start_date, end_date, max_days, allow_future_dates
            )
            
            if not basic_result.is_valid:
                return basic_result
            
            # 数据源验证（如果需要）
            if require_data_source_check:
                if data_source_info:
                    data_source_result = self._validate_data_source_time_range(
                        start_date, end_date, data_source_info
                    )
                    if not data_source_result.is_valid:
                        return data_source_result
                else:
                    # 尝试获取数据源信息
                    data_source_info = await self._get_data_source_time_range()
                    if data_source_info:
                        data_source_result = self._validate_data_source_time_range(
                            start_date, end_date, data_source_info
                        )
                        if not data_source_result.is_valid:
                            return data_source_result
            
            # 生成建议
            suggestions = self._generate_time_range_suggestions()
            
            self.logger.info(f"时间范围验证通过: {start_date} 至 {end_date}")
            
            return TimeRangeValidationResult(
                is_valid=True,
                message="时间范围验证通过",
                suggestions=suggestions,
                validation_details={
                    "start_date": start_date,
                    "end_date": end_date,
                    "max_days": max_days or self.max_days_default,
                    "allow_future_dates": allow_future_dates,
                    "data_source_checked": require_data_source_check
                }
            )
            
        except Exception as e:
            self.logger.error(f"时间范围验证失败: {e}")
            return TimeRangeValidationResult(
                is_valid=False,
                message=f"验证失败: {str(e)}",
                suggestions=self._generate_time_range_suggestions()
            )
    
    def _validate_basic_time_range(
        self,
        start_date: str,
        end_date: str,
        max_days: Optional[int],
        allow_future_dates: bool
    ) -> TimeRangeValidationResult:
        """基础时间范围验证"""
        try:
            # 检查日期格式
            if not self._is_valid_date_format(start_date) or not self._is_valid_date_format(end_date):
                return TimeRangeValidationResult(
                    is_valid=False,
                    message="日期格式错误，请使用YYYY-MM-DD格式",
                    suggestions=self._generate_time_range_suggestions()
                )
            
            # 解析日期
            start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
            today = date.today()
            
            # 检查日期逻辑
            if start_dt > end_dt:
                return TimeRangeValidationResult(
                    is_valid=False,
                    message="开始日期不能晚于结束日期",
                    suggestions=self._generate_time_range_suggestions()
                )
            
            # 检查未来日期（包括今天，因为今天的数据可能还没有更新）
            if not allow_future_dates and end_dt >= today:
                # 调整结束日期为昨天
                yesterday = today - timedelta(days=1)
                adjusted_end = yesterday.strftime("%Y-%m-%d")
                return TimeRangeValidationResult(
                    is_valid=False,
                    message="结束日期不能是今天或未来日期，股票数据通常需要等待交易日结束后才能获取",
                    adjusted_range={
                        "start_date": start_date,
                        "end_date": adjusted_end
                    },
                    suggestions=self._generate_time_range_suggestions()
                )
            
            # 检查时间跨度
            days_diff = (end_dt - start_dt).days
            max_days_limit = max_days or self.max_days_default
            
            if days_diff > max_days_limit:
                return TimeRangeValidationResult(
                    is_valid=False,
                    message=f"时间跨度不能超过{max_days_limit // 365}年",
                    suggestions=self._generate_time_range_suggestions()
                )
            
            return TimeRangeValidationResult(
                is_valid=True,
                message="基础验证通过"
            )
            
        except ValueError as e:
            return TimeRangeValidationResult(
                is_valid=False,
                message=f"日期解析失败: {str(e)}",
                suggestions=self._generate_time_range_suggestions()
            )
    
    def _validate_data_source_time_range(
        self,
        start_date: str,
        end_date: str,
        data_source_info: DataSourceTimeRange
    ) -> TimeRangeValidationResult:
        """数据源时间范围验证"""
        try:
            if data_source_info.status == "offline":
                return TimeRangeValidationResult(
                    is_valid=False,
                    message="数据源当前不可用，请稍后重试",
                    suggestions=self._generate_time_range_suggestions()
                )
            
            start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
            earliest_dt = datetime.strptime(data_source_info.earliest_date, "%Y-%m-%d").date()
            latest_dt = datetime.strptime(data_source_info.latest_date, "%Y-%m-%d").date()
            
            # 检查是否超出数据源范围
            if start_dt < earliest_dt or end_dt > latest_dt:
                adjusted_start = max(start_dt, earliest_dt).strftime("%Y-%m-%d")
                adjusted_end = min(end_dt, latest_dt).strftime("%Y-%m-%d")
                
                return TimeRangeValidationResult(
                    is_valid=False,
                    message=f"时间范围超出数据源可用范围 ({data_source_info.earliest_date} 至 {data_source_info.latest_date})",
                    adjusted_range={
                        "start_date": adjusted_start,
                        "end_date": adjusted_end
                    },
                    suggestions=self._generate_time_range_suggestions()
                )
            
            return TimeRangeValidationResult(
                is_valid=True,
                message="数据源验证通过"
            )
            
        except Exception as e:
            self.logger.warning(f"数据源验证失败: {e}")
            return TimeRangeValidationResult(
                is_valid=True,
                message="数据源验证跳过，使用基础验证结果"
            )
    
    async def _get_data_source_time_range(self) -> Optional[DataSourceTimeRange]:
        """获取数据源时间范围"""
        try:
            # 检查缓存
            cache_key = "data_source_time_range"
            if cache_key in self.cache:
                cached_data, timestamp = self.cache[cache_key]
                if datetime.now().timestamp() - timestamp < self.cache_timeout:
                    return cached_data
            
            # 这里应该调用实际的数据源API或数据库查询
            # 暂时返回一个默认值
            today = date.today()
            earliest_date = (today - timedelta(days=365 * 3)).strftime("%Y-%m-%d")  # 3年前
            latest_date = today.strftime("%Y-%m-%d")
            
            data_source_range = DataSourceTimeRange(
                earliest_date=earliest_date,
                latest_date=latest_date,
                status="online",
                last_check=datetime.now().isoformat(),
                total_records=0
            )
            
            # 缓存结果
            self.cache[cache_key] = (data_source_range, datetime.now().timestamp())
            
            return data_source_range
            
        except Exception as e:
            self.logger.warning(f"获取数据源时间范围失败: {e}")
            return None
    
    def _generate_time_range_suggestions(self) -> List[Dict[str, str]]:
        """生成时间范围建议"""
        today = date.today()
        
        suggestions = [
            {
                "name": "最近一年",
                "startDate": (today - timedelta(days=365)).strftime("%Y-%m-%d"),
                "endDate": today.strftime("%Y-%m-%d"),
                "description": "获取最近一年的完整数据"
            },
            {
                "name": "最近半年",
                "startDate": (today - timedelta(days=180)).strftime("%Y-%m-%d"),
                "endDate": today.strftime("%Y-%m-%d"),
                "description": "获取最近半年的数据"
            },
            {
                "name": "最近三个月",
                "startDate": (today - timedelta(days=90)).strftime("%Y-%m-%d"),
                "endDate": today.strftime("%Y-%m-%d"),
                "description": "获取最近三个月的数据"
            },
            {
                "name": "最近一个月",
                "startDate": (today - timedelta(days=30)).strftime("%Y-%m-%d"),
                "endDate": today.strftime("%Y-%m-%d"),
                "description": "获取最近一个月的数据"
            }
        ]
        
        return suggestions
    
    def _is_valid_date_format(self, date_string: str) -> bool:
        """验证日期格式"""
        try:
            datetime.strptime(date_string, "%Y-%m-%d")
            return True
        except ValueError:
            return False
    
    def auto_adjust_time_range(
        self,
        start_date: str,
        end_date: str,
        max_days: Optional[int] = None
    ) -> Tuple[str, str]:
        """
        自动调整时间范围
        
        Args:
            start_date: 原始开始日期
            end_date: 原始结束日期
            max_days: 最大天数限制
            
        Returns:
            Tuple[str, str]: 调整后的开始日期和结束日期
        """
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
            today = date.today()
            
            # 如果结束日期是未来日期，调整为今天
            if end_dt > today:
                end_dt = today
            
            # 如果开始日期晚于结束日期，调整开始日期
            if start_dt > end_dt:
                max_days_limit = max_days or self.max_days_default
                start_dt = end_dt - timedelta(days=min(30, max_days_limit))
            
            return start_dt.strftime("%Y-%m-%d"), end_dt.strftime("%Y-%m-%d")
            
        except Exception as e:
            self.logger.error(f"自动调整时间范围失败: {e}")
            return start_date, end_date
    
    def get_data_source_status(self) -> Dict[str, Any]:
        """获取数据源状态"""
        try:
            # 这里应该调用实际的数据源状态检查
            return {
                "status": "online",
                "last_check": datetime.now().isoformat(),
                "available_range": {
                    "earliest_date": (date.today() - timedelta(days=365 * 3)).strftime("%Y-%m-%d"),
                    "latest_date": date.today().strftime("%Y-%m-%d")
                },
                "total_records": 0,
                "error_rate": 0.0
            }
        except Exception as e:
            self.logger.error(f"获取数据源状态失败: {e}")
            return {
                "status": "unknown",
                "last_check": datetime.now().isoformat(),
                "error": str(e)
            }
    
    def clear_cache(self):
        """清除缓存"""
        self.cache.clear()
        self.logger.info("时间范围验证服务缓存已清除")


# 创建单例实例
time_range_validation_service = TimeRangeValidationService()
