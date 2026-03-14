"""
智能时间范围适配服务
==================

实现智能时间范围检测、调整和管理功能，解决数据源时间范围与用户需求不匹配的问题。

主要功能：
1. 数据源时间范围检测
2. 智能时间范围调整
3. 时间范围建议生成
4. 多数据源时间范围管理

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, date, timedelta
from dataclasses import dataclass
from enum import Enum

from app.services.akshare_service import AkShareService

logger = logging.getLogger(__name__)


class TimeRangeAdjustmentReason(Enum):
    """时间范围调整原因"""
    USER_RANGE_AVAILABLE = "用户时间范围在数据源可用范围内"
    USER_RANGE_TOO_EARLY = "用户开始时间早于数据源最早时间，已调整到数据源最早时间"
    USER_RANGE_TOO_LATE = "用户结束时间晚于数据源最晚时间，已调整到数据源最晚时间"
    USER_RANGE_OUT_OF_BOUNDS = "用户时间范围完全超出数据源范围，已调整到数据源可用范围"
    NO_DATA_AVAILABLE = "数据源无可用数据"


@dataclass
class TimeRangeInfo:
    """时间范围信息"""
    user_start_date: str
    user_end_date: str
    adjusted_start_date: str
    adjusted_end_date: str
    available_start_date: str
    available_end_date: str
    adjustment_reason: str
    data_count: int
    is_adjusted: bool = False


@dataclass
class DataSourceTimeRange:
    """数据源时间范围"""
    stock_code: str
    data_source: str
    earliest_date: str
    latest_date: str
    total_records: int
    last_updated: datetime


class SmartTimeRangeService:
    """智能时间范围适配服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.akshare_service = AkShareService()
        self._time_range_cache: Dict[str, DataSourceTimeRange] = {}
        
        self.logger.info("智能时间范围适配服务初始化完成")
    
    async def detect_data_source_range(self, stock_code: str, 
                                     data_source: str = "akshare") -> DataSourceTimeRange:
        """
        检测数据源可用时间范围
        
        Args:
            stock_code: 股票代码
            data_source: 数据源名称
            
        Returns:
            DataSourceTimeRange: 数据源时间范围信息
        """
        try:
            # 检查缓存
            cache_key = f"{stock_code}_{data_source}"
            if cache_key in self._time_range_cache:
                cached_range = self._time_range_cache[cache_key]
                # 检查缓存是否过期（1小时）
                if (datetime.now() - cached_range.last_updated).seconds < 3600:
                    self.logger.info(f"使用缓存的时间范围数据: {stock_code}")
                    return cached_range
            
            self.logger.info(f"开始检测数据源时间范围: {stock_code} ({data_source})")
            
            if data_source == "akshare":
                time_range = await self._detect_akshare_range(stock_code)
            else:
                raise ValueError(f"不支持的数据源: {data_source}")
            
            # 缓存结果
            self._time_range_cache[cache_key] = time_range
            
            self.logger.info(f"数据源时间范围检测完成: {stock_code}, "
                           f"范围: {time_range.earliest_date} 到 {time_range.latest_date}")
            
            return time_range
            
        except Exception as e:
            self.logger.error(f"检测数据源时间范围失败: {stock_code} - {str(e)}")
            # 返回默认范围
            return DataSourceTimeRange(
                stock_code=stock_code,
                data_source=data_source,
                earliest_date="2020-01-01",
                latest_date=datetime.now().strftime("%Y-%m-%d"),
                total_records=0,
                last_updated=datetime.now()
            )
    
    async def _detect_akshare_range(self, stock_code: str) -> DataSourceTimeRange:
        """检测AkShare数据源时间范围"""
        try:
            # 获取少量数据来检测时间范围
            kline_data_result = await self.akshare_service.get_kline_data(
                stock_code=stock_code,
                period="daily",
                limit=10  # 只获取少量数据来检测范围
            )
            
            if not kline_data_result.get('data'):
                raise Exception("无法获取数据源时间范围信息")
            
            data = kline_data_result['data']
            dates = [item['trade_date'] for item in data if 'trade_date' in item]
            
            if not dates:
                raise Exception("数据中没有找到日期信息")
            
            # 排序日期
            dates.sort()
            earliest_date = dates[0]
            latest_date = dates[-1]
            
            # 获取总记录数
            total_result = await self.akshare_service.get_kline_data(
                stock_code=stock_code,
                period="daily",
                limit=10000  # 获取更多数据来估算总数
            )
            
            total_records = len(total_result.get('data', []))
            
            return DataSourceTimeRange(
                stock_code=stock_code,
                data_source="akshare",
                earliest_date=earliest_date,
                latest_date=latest_date,
                total_records=total_records,
                last_updated=datetime.now()
            )
            
        except Exception as e:
            self.logger.error(f"AkShare时间范围检测失败: {stock_code} - {str(e)}")
            raise
    
    async def adjust_user_time_range(self, user_start: str, user_end: str,
                                   available_start: str, available_end: str) -> TimeRangeInfo:
        """
        智能调整用户时间范围
        
        Args:
            user_start: 用户选择的开始日期
            user_end: 用户选择的结束日期
            available_start: 数据源可用开始日期
            available_end: 数据源可用结束日期
            
        Returns:
            TimeRangeInfo: 调整后的时间范围信息
        """
        try:
            self.logger.info(f"开始调整时间范围: 用户范围 {user_start} 到 {user_end}, "
                           f"数据源范围 {available_start} 到 {available_end}")
            
            # 统一日期格式并转换为日期对象
            def normalize_date_format(date_str: str) -> str:
                """统一日期格式为 YYYY-MM-DD"""
                if ' ' in date_str:
                    return date_str.split(' ')[0]
                return date_str
            
            user_start_date = datetime.strptime(normalize_date_format(user_start), "%Y-%m-%d").date()
            user_end_date = datetime.strptime(normalize_date_format(user_end), "%Y-%m-%d").date()
            available_start_date = datetime.strptime(normalize_date_format(available_start), "%Y-%m-%d").date()
            available_end_date = datetime.strptime(normalize_date_format(available_end), "%Y-%m-%d").date()
            
            # 初始化调整后的范围
            adjusted_start = user_start_date
            adjusted_end = user_end_date
            adjustment_reason = TimeRangeAdjustmentReason.USER_RANGE_AVAILABLE.value
            is_adjusted = False
            
            # 检查并调整开始日期
            if user_start_date < available_start_date:
                adjusted_start = available_start_date
                adjustment_reason = TimeRangeAdjustmentReason.USER_RANGE_TOO_EARLY.value
                is_adjusted = True
                self.logger.info(f"开始日期调整: {user_start} -> {adjusted_start}")
            
            # 检查并调整结束日期
            if user_end_date > available_end_date:
                adjusted_end = available_end_date
                if adjustment_reason == TimeRangeAdjustmentReason.USER_RANGE_TOO_EARLY.value:
                    adjustment_reason = TimeRangeAdjustmentReason.USER_RANGE_OUT_OF_BOUNDS.value
                else:
                    adjustment_reason = TimeRangeAdjustmentReason.USER_RANGE_TOO_LATE.value
                is_adjusted = True
                self.logger.info(f"结束日期调整: {user_end} -> {adjusted_end}")
            
            # 检查调整后的范围是否有效
            if adjusted_start > adjusted_end:
                # 如果调整后范围无效，使用数据源的全部范围
                adjusted_start = available_start_date
                adjusted_end = available_end_date
                adjustment_reason = TimeRangeAdjustmentReason.USER_RANGE_OUT_OF_BOUNDS.value
                is_adjusted = True
                self.logger.warning(f"调整后范围无效，使用数据源全部范围: {adjusted_start} 到 {adjusted_end}")
            
            # 计算数据量估算
            data_count = (adjusted_end - adjusted_start).days + 1
            
            time_range_info = TimeRangeInfo(
                user_start_date=user_start,
                user_end_date=user_end,
                adjusted_start_date=adjusted_start.strftime("%Y-%m-%d"),
                adjusted_end_date=adjusted_end.strftime("%Y-%m-%d"),
                available_start_date=available_start,
                available_end_date=available_end,
                adjustment_reason=adjustment_reason,
                data_count=data_count,
                is_adjusted=is_adjusted
            )
            
            self.logger.info(f"时间范围调整完成: {adjustment_reason}")
            
            return time_range_info
            
        except Exception as e:
            self.logger.error(f"时间范围调整失败: {str(e)}")
            # 返回默认范围
            return TimeRangeInfo(
                user_start_date=user_start,
                user_end_date=user_end,
                adjusted_start_date=available_start,
                adjusted_end_date=available_end,
                available_start_date=available_start,
                available_end_date=available_end,
                adjustment_reason=TimeRangeAdjustmentReason.NO_DATA_AVAILABLE.value,
                data_count=0,
                is_adjusted=True
            )
    
    async def get_time_range_suggestions(self, stock_code: str, 
                                       data_source: str = "akshare") -> List[Dict[str, str]]:
        """
        获取时间范围建议
        
        Args:
            stock_code: 股票代码
            data_source: 数据源名称
            
        Returns:
            List[Dict[str, str]]: 时间范围建议列表
        """
        try:
            # 获取数据源时间范围
            data_source_range = await self.detect_data_source_range(stock_code, data_source)
            
            suggestions = []
            
            # 建议1: 最近一年
            latest_date = datetime.strptime(data_source_range.latest_date, "%Y-%m-%d").date()
            one_year_ago = latest_date - timedelta(days=365)
            suggestions.append({
                "name": "最近一年",
                "start_date": one_year_ago.strftime("%Y-%m-%d"),
                "end_date": data_source_range.latest_date,
                "description": "适合短期分析"
            })
            
            # 建议2: 最近三年
            three_years_ago = latest_date - timedelta(days=365 * 3)
            suggestions.append({
                "name": "最近三年",
                "start_date": three_years_ago.strftime("%Y-%m-%d"),
                "end_date": data_source_range.latest_date,
                "description": "适合中期分析"
            })
            
            # 建议3: 全部可用数据
            suggestions.append({
                "name": "全部可用数据",
                "start_date": data_source_range.earliest_date,
                "end_date": data_source_range.latest_date,
                "description": f"共{data_source_range.total_records}条记录"
            })
            
            # 建议4: 最近一个月
            one_month_ago = latest_date - timedelta(days=30)
            suggestions.append({
                "name": "最近一个月",
                "start_date": one_month_ago.strftime("%Y-%m-%d"),
                "end_date": data_source_range.latest_date,
                "description": "适合实时分析"
            })
            
            # 建议5: 当天
            suggestions.append({
                "name": "当天",
                "start_date": data_source_range.latest_date,
                "end_date": data_source_range.latest_date,
                "description": "适合日内分析"
            })
            
            self.logger.info(f"为股票 {stock_code} 生成了 {len(suggestions)} 个时间范围建议")
            
            return suggestions
            
        except Exception as e:
            self.logger.error(f"生成时间范围建议失败: {stock_code} - {str(e)}")
            return []
    
    def clear_cache(self, stock_code: Optional[str] = None):
        """清除时间范围缓存"""
        if stock_code:
            # 清除特定股票的缓存
            keys_to_remove = [key for key in self._time_range_cache.keys() 
                            if key.startswith(f"{stock_code}_")]
            for key in keys_to_remove:
                del self._time_range_cache[key]
            self.logger.info(f"已清除股票 {stock_code} 的时间范围缓存")
        else:
            # 清除所有缓存
            self._time_range_cache.clear()
            self.logger.info("已清除所有时间范围缓存")


# 创建全局服务实例
smart_time_range_service = SmartTimeRangeService()
