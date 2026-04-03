"""
交易日历工具模块
==================

提供交易日历相关的工具函数，包括：
- 获取交易日历（带缓存机制）
- 判断是否为交易日
- 获取最新交易日和前一个交易日

作者: 股票分析系统
版本: v1.0
创建时间: 2025-11-04
"""

import logging
from datetime import date, timedelta
from typing import Optional, Tuple
import pandas as pd

logger = logging.getLogger(__name__)

# 交易日历缓存
_trading_calendar_cache: Optional[pd.DataFrame] = None
_cache_date: Optional[date] = None


def get_trading_calendar(force_refresh: bool = False) -> Optional[pd.DataFrame]:
    """
    获取交易日历，带缓存机制
    
    Args:
        force_refresh: 是否强制刷新缓存
        
    Returns:
        pd.DataFrame: 交易日历DataFrame，包含trade_date列，如果获取失败返回None
    """
    global _trading_calendar_cache, _cache_date
    
    today = date.today()
    
    # 检查缓存是否有效（每日刷新一次）
    if (
        not force_refresh
        and _trading_calendar_cache is not None
        and _cache_date == today
    ):
        logger.debug("使用缓存的交易日历")
        return _trading_calendar_cache
    
    try:
        import akshare as ak
        from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

        logger.info("正在获取交易日历（超时15秒）...")

        # 使用线程池实现跨平台超时
        def fetch_calendar():
            return ak.tool_trade_date_hist_sina()

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(fetch_calendar)
            try:
                df = future.result(timeout=15)  # 15秒超时
            except FuturesTimeoutError:
                logger.error("获取交易日历超时（15秒），跳过交易日历功能")
                return None

        if df is None or df.empty:
            logger.error("获取交易日历失败：返回数据为空")
            return None
        
        # 确保trade_date列是date类型
        if 'trade_date' in df.columns:
            df['trade_date'] = pd.to_datetime(df['trade_date']).dt.date
        else:
            logger.error("交易日历数据格式异常：缺少trade_date列")
            return None
        
        # 更新缓存
        _trading_calendar_cache = df
        _cache_date = today
        
        logger.info(f"交易日历获取成功，共{len(df)}个交易日，日期范围: {df['trade_date'].min()} 至 {df['trade_date'].max()}")
        
        return df
        
    except ImportError:
        logger.error("akshare库未安装，无法获取交易日历")
        return None
    except Exception as e:
        logger.error(f"获取交易日历失败: {e}")
        return None


def is_trading_day(target_date: date, today: Optional[date] = None) -> bool:
    """
    判断指定日期是否为交易日
    
    Args:
        target_date: 要判断的日期
        today: 今天日期（用于测试，默认为date.today()）
        
    Returns:
        bool: 如果是交易日返回True，否则返回False
    """
    if today is None:
        today = date.today()
    
    calendar = get_trading_calendar()
    if calendar is None:
        logger.warning("无法获取交易日历，无法判断是否为交易日")
        return False
    
    # 检查日期是否在交易日历中
    is_trading = target_date in calendar['trade_date'].values
    
    return is_trading


def get_latest_trading_day(today: Optional[date] = None) -> Optional[date]:
    """
    获取最新交易日（今天或之前最近的交易日）
    
    Args:
        today: 今天日期（用于测试，默认为date.today()）
        
    Returns:
        date: 最新交易日，如果获取失败返回None
    """
    if today is None:
        today = date.today()
    
    calendar = get_trading_calendar()
    if calendar is None:
        logger.warning("无法获取交易日历，无法获取最新交易日")
        return None
    
    # 筛选出今天或之前的所有交易日
    valid_days = calendar[calendar['trade_date'] <= today]['trade_date']
    
    if valid_days.empty:
        logger.warning(f"交易日历中没有今天({today})或之前的交易日数据")
        return None
    
    # 返回最新的交易日
    latest = valid_days.max()
    
    return latest


def get_previous_trading_day(today: Optional[date] = None) -> Optional[date]:
    """
    获取前一个交易日（不包括今天）
    
    Args:
        today: 今天日期（用于测试，默认为date.today()）
        
    Returns:
        date: 前一个交易日，如果获取失败返回None
    """
    if today is None:
        today = date.today()
    
    calendar = get_trading_calendar()
    if calendar is None:
        logger.warning("无法获取交易日历，无法获取前一个交易日")
        return None
    
    # 筛选出今天之前的所有交易日
    previous_days = calendar[calendar['trade_date'] < today]['trade_date']
    
    if previous_days.empty:
        logger.warning(f"交易日历中没有今天({today})之前的交易日数据")
        return None
    
    # 返回前一个交易日
    previous = previous_days.max()
    
    return previous


def get_valid_trading_days(today: Optional[date] = None) -> Tuple[Optional[date], Optional[date]]:
    """
    获取有效交易日：返回(最新交易日, 前一个交易日)的元组
    
    用于检查股票数据是否满足要求：股票的最新交易日期必须是最新交易日或前一个交易日
    
    Args:
        today: 今天日期（用于测试，默认为date.today()）
        
    Returns:
        Tuple[Optional[date], Optional[date]]: (最新交易日, 前一个交易日)的元组
        如果获取失败，返回(None, None)
    """
    latest = get_latest_trading_day(today)
    previous = get_previous_trading_day(today)
    
    if latest is None or previous is None:
        logger.warning(f"无法获取有效交易日: 最新交易日={latest}, 前一个交易日={previous}")
    
    return (latest, previous)


def get_nth_trading_day_after(base_date: date, n: int, today: Optional[date] = None) -> Optional[date]:
    """
    获取指定日期之后第N个交易日
    
    Args:
        base_date: 基准日期
        n: 交易日数量（n=1表示下一个交易日，n=2表示下下个交易日）
        today: 今天日期（用于测试，默认为date.today()）
    
    Returns:
        date: 第N个交易日，如果获取失败返回None
    """
    if today is None:
        today = date.today()
    
    if n <= 0:
        return base_date
    
    calendar = get_trading_calendar()
    if calendar is None:
        logger.warning("无法获取交易日历，无法计算第N个交易日")
        return None
    
    # 筛选出base_date之后的所有交易日
    future_days = calendar[calendar['trade_date'] > base_date]['trade_date']
    
    if future_days.empty:
        logger.warning(f"交易日历中没有{base_date}之后的交易日数据")
        return None
    
    # 排序并获取第n个交易日
    future_days_sorted = future_days.sort_values()
    
    if len(future_days_sorted) < n:
        logger.warning(f"交易日历中{base_date}之后的交易日数量({len(future_days_sorted)})不足{n}个")
        return None
    
    nth_day = future_days_sorted.iloc[n - 1]
    
    return nth_day


def count_trading_days_between(start_date: date, end_date: date, today: Optional[date] = None) -> int:
    """
    计算两个日期之间的交易日数量（不包括end_date）
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        today: 今天日期（用于测试，默认为date.today()）
    
    Returns:
        int: 交易日数量，如果获取失败返回-1
    """
    if today is None:
        today = date.today()
    
    if start_date >= end_date:
        return 0
    
    calendar = get_trading_calendar()
    if calendar is None:
        logger.warning("无法获取交易日历，无法计算交易日差")
        return -1
    
    # 筛选出start_date和end_date之间的交易日（不包括end_date）
    trading_days = calendar[
        (calendar['trade_date'] > start_date) & 
        (calendar['trade_date'] < end_date)
    ]['trade_date']
    
    return len(trading_days)














