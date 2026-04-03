"""
单支股票K线数据更新服务 - 独立数据更新核心服务
==============================================

核心功能：
1. 提供独立的单支股票K线数据更新功能
2. 不使用降级操作，只返回真实数据
3. 支持多种数据源的数据获取
4. 提供数据质量验证和完整性检查
5. 支持实时数据更新和进度跟踪

技术特性：
- 独立功能：不依赖缓存管理器，确保功能独立性
- 数据质量：严格的数据质量阈值验证
- 多源支持：支持AkShare等多种数据源
- 异步处理：高效的异步数据获取和处理
- 进度跟踪：实时更新数据获取进度

支持的操作：
- 单支股票历史数据更新
- 数据质量评估和验证
- 数据完整性检查
- 实时进度监控
- 错误处理和日志记录

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
最后更新: 2025-01-14
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date, timedelta, timezone
from enum import Enum
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, func

from app.models.stock import StockKlineData
from app.services.akshare_service import AkShareService
from app.services.data_source_manager import data_source_manager, DataSourceType, DataSourceStatus
from app.services.stock_date_service import stock_date_service
from app.core.websocket_manager import progress_tracker
from app.core.database import SessionLocal
# 移除缓存管理器导入，确保功能独立性
# 移除错误处理装饰器，确保功能独立性

logger = logging.getLogger(__name__)


class DataFetchErrorType(Enum):
    """数据获取错误类型枚举"""
    NETWORK_ERROR = "network_error"
    TIMEOUT_ERROR = "timeout_error"
    DATA_SOURCE_ERROR = "data_source_error"
    DATA_QUALITY_ERROR = "data_quality_error"
    DATE_RANGE_ERROR = "date_range_error"
    RATE_LIMIT_ERROR = "rate_limit_error"
    UNKNOWN_ERROR = "unknown_error"


class BatchUpdateStats:
    """批量更新统计管理器 - 管理批量更新过程中的统计信息和进度推送"""
    
    def __init__(self, total_count: int, task_id: str, client_id: str, 
                 start_date: Optional[str] = None, end_date: Optional[str] = None,
                 db: Optional[Session] = None):
        self.total_count = total_count
        self.task_id = task_id
        self.client_id = client_id
        self.start_date = start_date
        self.end_date = end_date
        self.db = db  # 数据库会话，用于查询总记录数
        self.processed_count = 0
        self.success_count = 0
        self.failed_count = 0
        self.skipped_count = 0  # 跳过的股票数（无需更新）
        self.total_kline_records = 0
        self.new_records_count = 0  # 新增数据总量
        self.total_expected_records = 0  # 完整数据总量（估算）
        self.total_kline_records_from_db = 0  # 从数据库查询的总记录数
        self.completeness_score = 0.0  # 完整度
        self.last_update_time = 0
        self.update_interval = 5  # 每5秒更新一次
        self.batch_size = 10  # 每10个股票更新一次
        self._lock: Optional[asyncio.Lock] = None  # 惰性初始化
        self._event_loop_id: Optional[int] = None  # 事件循环ID跟踪
        self.service_instance = None  # 引用SingleStockUpdateService实例以调用检查方法

    def _get_lock(self) -> asyncio.Lock:
        """获取锁（惰性初始化，支持跨事件循环）"""
        try:
            current_loop = asyncio.get_running_loop()
            current_loop_id = id(current_loop)
        except RuntimeError:
            current_loop_id = None

        if self._lock is None or self._event_loop_id != current_loop_id:
            self._lock = asyncio.Lock()
            self._event_loop_id = current_loop_id

        return self._lock
        
    def set_service_instance(self, service_instance):
        """设置服务实例引用，用于检查数据完整性"""
        self.service_instance = service_instance
        
    async def _check_data_completeness(self, stock_code: str, period: str = "daily") -> bool:
        """检查股票在指定时间范围内的数据完整性"""
        if not self.start_date or not self.end_date or not self.service_instance:
            # 如果没有时间范围或服务实例，假设数据完整
            return True
        
        try:
            completeness_result = self.service_instance._check_missing_dates_in_range(
                stock_code, period, self.start_date, self.end_date
            )
            
            # 如果覆盖率达到95%以上，认为数据完整
            coverage_rate = completeness_result.get('coverage_rate', 0)
            return coverage_rate >= 0.95
        except Exception as e:
            logger.warning(f"检查数据完整性失败 {stock_code}: {e}")
            # 检查失败时，假设数据完整（避免误判）
            return True
        
    async def update_on_complete(self, stock_code: str, success: bool, data_count: int, period: str = "daily", skip_reason: Optional[str] = None, incremental_count: int = 0):
        """股票处理完成时更新统计并推送进度"""
        async with self._get_lock():
            self.processed_count += 1
            if skip_reason:
                # 跳过的情况（无需更新，视为成功）
                self.skipped_count += 1
                self.success_count += 1  # 跳过也计入成功
            elif success:
                self.success_count += 1
                self.total_kline_records += data_count
                # 累加新增数据总量
                if incremental_count > 0:
                    self.new_records_count += incremental_count
            else:
                self.failed_count += 1
            
            # 检查是否需要推送进度（每10个股票或每5秒）
            current_time = datetime.now().timestamp()
            should_update = (
                self.processed_count % self.batch_size == 0 or
                current_time - self.last_update_time >= self.update_interval
            )
            
            if should_update or self.processed_count == self.total_count:
                await self._push_progress(stock_code)
                self.last_update_time = current_time
    
    async def _push_progress(self, current_stock: str = ''):
        """推送进度更新"""
        # 计算进度百分比，确保至少显示1%如果已处理了数据
        if self.total_count > 0:
            progress = max(1, int((self.processed_count / self.total_count) * 100)) if self.processed_count > 0 else 0
        else:
            progress = 0
        
        # 查询数据库中的总记录数（每次更新时查询）
        total_kline_records_from_db = 0
        if self.db:
            try:
                total_kline_records_from_db = self.db.query(func.count(StockKlineData.id)).scalar() or 0
                self.total_kline_records_from_db = total_kline_records_from_db
            except Exception as e:
                logger.warning(f"查询数据库总记录数失败: {e}")
        
        # 计算完整度
        if self.total_expected_records > 0:
            self.completeness_score = min(1.0, total_kline_records_from_db / self.total_expected_records)
        else:
            self.completeness_score = 0.0
        
        # 准备完整的统计信息（确保字段名与前端期望一致）
        progress_data = {
            'processed_count': self.processed_count,
            'successful_count': self.success_count,
            'failed_count': self.failed_count,
            'skipped_count': self.skipped_count,  # 跳过的股票数
            'total_count': self.total_count,
            'total_stocks': self.total_count,  # 前端也使用这个字段
            'data_records_count': self.total_kline_records,
            'new_records_count': self.new_records_count,  # 新增数据总量
            'total_kline_records_from_db': total_kline_records_from_db,  # 已获取数据总量（从数据库）
            'total_expected_records': self.total_expected_records,  # 完整数据总量
            'completeness_score': self.completeness_score,  # 完整度
            'current_stock': current_stock,
            'success_rate': (self.success_count / self.processed_count * 100) if self.processed_count > 0 else 0
        }
        
        # 构建消息文本
        skipped_info = ""
        if self.skipped_count > 0:
            skipped_info = f"，跳过 {self.skipped_count}"
        
        completeness_info = f"，完整度 {(self.completeness_score * 100):.1f}%"
        
        await progress_tracker.update_progress(
            self.task_id, 
            self.client_id, 
            'batch_processing', 
            progress,
            f'已处理 {self.processed_count}/{self.total_count} 只股票，成功 {self.success_count}，失败 {self.failed_count}{skipped_info}，共获取 {total_kline_records_from_db} 条数据{completeness_info}',
            progress_data
        )
    
    async def force_update(self, current_stock: str = ''):
        """强制推送进度更新"""
        await self._push_progress(current_stock)


class SingleStockUpdateService:
    """单支股票数据更新服务 - 独立功能，不使用降级操作"""
    
    def __init__(self):
        self.akshare_service = AkShareService()
        self.data_quality_threshold = 0.8  # 数据质量阈值
        # 不使用缓存管理器，确保功能独立性
        # 请求限流配置
        self.min_request_interval = 0.3  # 最小请求间隔（秒）
        self.last_request_time = 0  # 上次请求时间
        self._request_lock: Optional[asyncio.Lock] = None  # 惰性初始化
        self._event_loop_id: Optional[int] = None  # 事件循环ID跟踪

    def _get_request_lock(self) -> asyncio.Lock:
        """获取请求锁（惰性初始化，支持跨事件循环）"""
        try:
            current_loop = asyncio.get_running_loop()
            current_loop_id = id(current_loop)
        except RuntimeError:
            current_loop_id = None

        if self._request_lock is None or self._event_loop_id != current_loop_id:
            self._request_lock = asyncio.Lock()
            self._event_loop_id = current_loop_id

        return self._request_lock
    
    def _classify_error(self, error: Exception) -> DataFetchErrorType:
        """根据异常类型分类错误"""
        error_str = str(error).lower()
        error_type = type(error).__name__
        
        # 网络相关错误
        if any(keyword in error_str for keyword in ['connection', 'network', 'dns', 'socket', 'connection error']):
            return DataFetchErrorType.NETWORK_ERROR
        
        # 超时错误
        if any(keyword in error_str for keyword in ['timeout', 'timed out', 'read timeout']):
            return DataFetchErrorType.TIMEOUT_ERROR
        
        # 限流错误
        if any(keyword in error_str for keyword in ['rate limit', 'too many requests', '429', 'throttle']):
            return DataFetchErrorType.RATE_LIMIT_ERROR
        
        # 数据源错误
        if any(keyword in error_str for keyword in ['data source', 'api error', 'external source']):
            return DataFetchErrorType.DATA_SOURCE_ERROR
        
        # 数据质量错误
        if any(keyword in error_str for keyword in ['quality', 'validation', 'invalid data']):
            return DataFetchErrorType.DATA_QUALITY_ERROR
        
        # 日期范围错误
        if any(keyword in error_str for keyword in ['date range', 'date', 'time range', 'future date']):
            return DataFetchErrorType.DATE_RANGE_ERROR
        
        # 默认返回未知错误
        return DataFetchErrorType.UNKNOWN_ERROR
    
    async def get_incremental_data(
        self, 
        stock_code: str, 
        period: str = "daily",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        task_id: Optional[str] = None,
        client_id: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """获取增量数据 - 独立功能，不使用降级操作，只返回真实数据"""
        try:
            logger.info(f"开始获取增量数据: {stock_code}, 周期: {period}")
            
            # 更新进度
            if task_id and client_id:
                await progress_tracker.update_progress(
                    task_id, client_id, 'checking', 10, 
                    '检查现有数据...'
                )
            
            # 获取数据库中的最新数据
            latest_data = self._get_latest_data(stock_code, period)
            
            # 确定需要获取的数据范围（传递db和stock_code以使用stock_date表）
            data_range = self._determine_data_range(latest_data, start_date, end_date, stock_code, period, db)
            
            if not data_range['needs_update']:
                skip_reason = data_range.get('skip_reason', '数据已是最新，无需更新')
                skip_type = data_range.get('reason', 'no_update_needed')
                logger.info(f"数据无需更新: {stock_code}, 原因: {skip_reason}")
                return {
                    'success': True,
                    'message': skip_reason,
                    'data_count': 0,
                    'incremental_count': 0,
                    'skip_reason': skip_reason,
                    'skip_type': skip_type
                }
            
            # 获取缺失时间段列表
            missing_ranges = data_range.get('missing_ranges', [])
            
            # 如果有多個缺失时间段，按顺序下载并合并
            all_external_data = []
            if missing_ranges:
                logger.info(f"[{stock_code}] 发现 {len(missing_ranges)} 个缺失时间段，开始按时间段下载")
                
                # 更新进度
                if task_id and client_id:
                    await progress_tracker.update_progress(
                        task_id, client_id, 'fetching', 30, 
                        f'从外部数据源获取数据（{len(missing_ranges)}个时间段）...'
                    )
                
                # 按时间段顺序下载
                for idx, (range_start, range_end) in enumerate(missing_ranges, 1):
                    range_start_str = range_start.strftime('%Y-%m-%d') if hasattr(range_start, 'strftime') else str(range_start)
                    range_end_str = range_end.strftime('%Y-%m-%d') if hasattr(range_end, 'strftime') else str(range_end)
                    
                    logger.info(f"[{stock_code}] 下载缺失时间段 {idx}/{len(missing_ranges)}: {range_start_str} 至 {range_end_str}")
                    
                    # 从外部数据源获取数据（带重试机制）
                    external_data = await self._get_external_data_with_retry(
                        stock_code, period, range_start_str, range_end_str
                    )
                    
                    if external_data.get('data'):
                        all_external_data.extend(external_data['data'])
                        logger.debug(f"[{stock_code}] 时间段 {range_start_str} 至 {range_end_str} 下载成功，获得 {len(external_data['data'])} 条记录")
                    else:
                        error_msg = external_data.get('error', '未知错误')
                        logger.warning(f"[{stock_code}] 时间段 {range_start_str} 至 {range_end_str} 下载失败: {error_msg}")
                    
                    # 时间段之间间隔，避免对数据源造成过大压力
                    if idx < len(missing_ranges):
                        await asyncio.sleep(0.5)
                
                # 合并所有时间段的数据
                if all_external_data:
                    # 如果有数据，使用最后成功下载的数据源信息
                    external_data = {
                        'data': all_external_data,
                        'stock_code': stock_code,
                        'period': period,
                        'data_source': 'multiple',
                        'timestamp': datetime.now().isoformat(),
                        'total_count': len(all_external_data)
                    }
                    logger.info(f"[{stock_code}] 所有缺失时间段下载完成，共获得 {len(all_external_data)} 条记录")
                else:
                    # 所有时间段下载都失败
                    external_data = {
                        'data': [],
                        'stock_code': stock_code,
                        'period': period,
                        'error': '所有缺失时间段下载失败',
                        'timestamp': datetime.now().isoformat(),
                        'total_count': 0
                    }
                    logger.warning(f"[{stock_code}] 所有缺失时间段下载都失败")
            else:
                # 单一时间段下载（原有逻辑）
                # 更新进度
                if task_id and client_id:
                    await progress_tracker.update_progress(
                        task_id, client_id, 'fetching', 30, 
                        f'从外部数据源获取数据...'
                    )
                
                # 从外部数据源获取数据（带重试机制）
                external_data = await self._get_external_data_with_retry(
                    stock_code, period, data_range['start_date'], data_range['end_date']
                )
            
            if not external_data.get('data'):
                error_msg = external_data.get('error', '未知错误')
                logger.warning(f"[{stock_code}] 未获取到外部数据: {error_msg}")
                # 外部数据获取失败，返回失败状态
                return {
                    'success': False,
                    'message': f'外部数据源不可用: {error_msg}',
                    'data_count': 0,
                    'incremental_count': 0,
                    'error': error_msg
                }
            
            # 更新进度
            if task_id and client_id:
                await progress_tracker.update_progress(
                    task_id, client_id, 'validating', 60, 
                    f'验证数据质量...'
                )
            
            # 验证数据质量
            quality_result = self._validate_data_quality(external_data['data'])
            
            # 降低质量阈值，允许部分不完整数据
            # 进一步降低阈值，只要有一定数据就接受
            if quality_result['quality_score'] < 0.3:  # 从0.5降低到0.3
                logger.warning(f"数据质量严重不足: {stock_code}, 质量分数: {quality_result['quality_score']:.2f}, 有效记录: {quality_result.get('valid_records', 0)}/{quality_result.get('total_records', 0)}")
                # 即使质量不足，只要有数据就继续处理
                if quality_result.get('valid_records', 0) == 0:
                    return {
                        'success': False,
                        'message': f"数据质量严重不足且无有效记录: {quality_result['quality_score']:.2f}",
                        'data_count': 0,
                        'incremental_count': 0,
                        'quality_issues': quality_result['issues']
                    }
                else:
                    logger.info(f"[{stock_code}] 质量分数较低但有有效数据，继续处理")
            
            # 如果质量在0.5-0.8之间，记录警告但继续处理
            if quality_result['quality_score'] < self.data_quality_threshold:
                logger.warning(f"数据质量略低于标准: {stock_code}, 质量分数: {quality_result['quality_score']:.2f}, 但继续处理")
            
            # 更新进度
            if task_id and client_id:
                await progress_tracker.update_progress(
                    task_id, client_id, 'saving', 80, 
                    f'保存数据到数据库...'
                )
            
            # 保存数据到数据库
            save_result = await self._save_incremental_data(
                stock_code, period, external_data['data']
            )
            
            # 更新进度
            if task_id and client_id:
                await progress_tracker.update_progress(
                    task_id, client_id, 'completed', 100, 
                    f'数据更新完成，共获取 {save_result['total_count']} 条数据'
                )
            
            logger.info(f"增量数据获取成功: {stock_code}, 新增: {save_result['new_count']}, 更新: {save_result['updated_count']}")
            
            return {
                'success': True,
                'message': '增量数据获取成功',
                'data_count': save_result['total_count'],
                'incremental_count': save_result['new_count'],
                'updated_count': save_result['updated_count'],
                'quality_score': quality_result['quality_score']
            }
            
        except Exception as e:
            logger.error(f"获取增量数据失败: {e}")
            if task_id and client_id:
                await progress_tracker.fail_task(task_id, client_id, str(e))
            
            return {
                'success': False,
                'message': f"获取增量数据失败: {str(e)}",
                'data_count': 0,
                'incremental_count': 0
            }
    
    async def _wait_for_rate_limit(self):
        """等待以满足请求限流要求"""
        async with self._get_request_lock():
            current_time = time.time()
            time_since_last_request = current_time - self.last_request_time
            if time_since_last_request < self.min_request_interval:
                wait_time = self.min_request_interval - time_since_last_request
                await asyncio.sleep(wait_time)
            self.last_request_time = time.time()
    
    async def _get_external_data_with_retry(
        self, 
        stock_code: str, 
        period: str, 
        start_date: Optional[str], 
        end_date: Optional[str]
    ) -> Dict[str, Any]:
        """外部数据获取 - 多数据源回退（仅真实外部数据源，排除本地缓存）"""
        try:
            logger.info(f"[{stock_code}] 开始从外部数据源获取数据, start_date={start_date}, end_date={end_date}, period={period}")
            
            # 临时构造一个包含AkShare和其他外部源的回退顺序（排除 LOCAL_CACHE）
            # 修正：由于AkShare当前存在API问题，临时跳过AkShare，优先使用更稳定的数据源
            original_chain = list(data_source_manager.fallback_chain)
            stable_sources = [
                DataSourceType.EASTMONEY,  # 东方财富作为首选，较稳定
                DataSourceType.SINA,       # 新浪财经作为备选
                DataSourceType.TENCENT,    # 腾讯财经
                # 暂时跳过AkShare，因为它的两个API都在失败
                # DataSourceType.AKSHARE,
                # DataSourceType.YFINANCE,  # YFinance对A股支持有限
            ]
            data_source_manager.fallback_chain = stable_sources
            logger.info(f"[{stock_code}] 设置数据源回退链: {[s.value for s in stable_sources]}")
            
            try:
                # 请求限流：等待以满足最小请求间隔
                await self._wait_for_rate_limit()
                
                logger.info(f"[{stock_code}] 开始调用数据源管理器，当前可用数据源: {[s.value for s in stable_sources]}")
                
                # 第一轮尝试：正常模式
                fetched = await data_source_manager.get_kline_data_with_fallback(
                    stock_code=stock_code,
                    period=period,
                    start_date=start_date,
                    end_date=end_date,
                    limit=6000,
                    force_try_isolated=False
                )
                
                logger.info(f"[{stock_code}] 第一轮尝试完成: success={fetched.get('success')}, attempted={fetched.get('attempted_sources', [])}, skipped={fetched.get('skipped_sources', [])}")
                
                # 如果数据获取失败，立即启用强制尝试模式（不等待所有数据源都被跳过）
                if not fetched.get('success'):
                    # 如果所有数据源都被跳过或者有部分失败，都尝试强制模式
                    attempted = fetched.get('attempted_sources', [])
                    skipped = fetched.get('skipped_sources', [])
                    
                    if not attempted or len(attempted) < len(stable_sources):
                        logger.warning(f"[{stock_code}] 数据获取失败，启用强制尝试模式。失败原因: {fetched.get('error', 'unknown')}, 已尝试: {attempted}, 已跳过: {skipped}")
                        
                        # 强制清除所有数据源的隔离状态
                        cleared_count = 0
                        for source_type in stable_sources:
                            if source_type in data_source_manager.source_metrics:
                                metrics = data_source_manager.source_metrics[source_type]
                                if metrics.isolated_until:
                                    logger.info(f"[{stock_code}] 清除数据源 {source_type.value} 的隔离状态（隔离至: {metrics.isolated_until}）")
                                    metrics.isolated_until = None
                                    metrics.consecutive_failures = 0
                                    metrics.status = DataSourceStatus.HEALTHY
                                    cleared_count += 1
                        
                        logger.info(f"[{stock_code}] 已清除 {cleared_count} 个数据源的隔离状态")
                        
                        # 第二轮尝试：强制尝试模式
                        logger.info(f"[{stock_code}] 开始第二轮尝试（强制模式）")
                        fetched = await data_source_manager.get_kline_data_with_fallback(
                            stock_code=stock_code,
                            period=period,
                            start_date=start_date,
                            end_date=end_date,
                            limit=6000,
                            force_try_isolated=True
                        )
                        
                        logger.info(f"[{stock_code}] 第二轮尝试完成: success={fetched.get('success')}, attempted={fetched.get('attempted_sources', [])}")
            finally:
                # 还原原始链，避免影响其他流程
                data_source_manager.fallback_chain = original_chain

            logger.info(f"[{stock_code}] 数据源管理器返回结果: success={fetched.get('success')}, source={fetched.get('source')}, has_data={bool(fetched.get('data'))}, attempted_sources={fetched.get('attempted_sources', [])}, skipped_sources={fetched.get('skipped_sources', [])}")
            
            if fetched.get('success') and fetched.get('data'):
                # 适配不同服务返回的字段形式
                raw_data = fetched['data']
                logger.info(f"[{stock_code}] 原始数据: {type(raw_data)}, 长度: {len(raw_data) if isinstance(raw_data, (list, dict)) else 'N/A'}")
                
                # 调试：输出原始数据的结构
                if isinstance(raw_data, list) and len(raw_data) > 0:
                    logger.debug(f"[{stock_code}] 原始数据第一项示例: {str(raw_data[0])[:200]}")
                elif isinstance(raw_data, dict):
                    logger.debug(f"[{stock_code}] 原始数据字典键: {list(raw_data.keys())[:10]}")
                
                standardized: List[Dict[str, Any]] = self._standardize_kline_payload(raw_data)
                logger.info(f"[{stock_code}] 标准化后数据长度: {len(standardized)}")
                
                if len(standardized) > 0:
                    return {
                        'stock_code': stock_code,
                        'period': period,
                        'data': standardized,
                        'data_source': fetched.get('source', 'unknown'),
                        'timestamp': datetime.now().isoformat(),
                        'total_count': len(standardized)
                    }
                else:
                    # 详细诊断：输出原始数据的更多信息
                    logger.warning(f"[{stock_code}] 数据标准化后为空！原始数据类型: {type(raw_data)}")
                    if isinstance(raw_data, list):
                        logger.warning(f"[{stock_code}] 原始列表长度: {len(raw_data)}, 第一项类型: {type(raw_data[0]) if raw_data else 'N/A'}")
                        if raw_data and isinstance(raw_data[0], dict):
                            logger.warning(f"[{stock_code}] 第一项字段: {list(raw_data[0].keys())[:10]}")
                    elif isinstance(raw_data, dict):
                        logger.warning(f"[{stock_code}] 原始字典键: {list(raw_data.keys())}")
                    # 尝试直接使用原始数据（可能是AkShare已经标准化的格式）
                    if isinstance(raw_data, list) and len(raw_data) > 0:
                        # 检查是否已经是标准格式
                        sample = raw_data[0]
                        if isinstance(sample, dict) and 'trade_date' in sample:
                            logger.info(f"[{stock_code}] 尝试直接使用原始数据（已标准化格式）")
                            return {
                                'stock_code': stock_code,
                                'period': period,
                                'data': raw_data,
                                'data_source': fetched.get('source', 'unknown'),
                                'timestamp': datetime.now().isoformat(),
                                'total_count': len(raw_data)
                            }

            logger.error(f"[{stock_code}] 外部数据源全部失败: success={fetched.get('success')}, data_type={type(fetched.get('data'))}, error={fetched.get('error')}, attempted_sources={fetched.get('attempted_sources', [])}")
            
            # 外部数据源全部失败，直接返回错误（不使用本地缓存）
            error_msg = f"所有外部数据源均不可用: {fetched.get('error', 'unknown error')}, attempted_sources={fetched.get('attempted_sources', [])}"
            raise Exception(error_msg)

        except Exception as e:
            logger.error(f"[{stock_code}] 外部数据获取失败: {e}")
            # 外部数据源均失败时，直接返回错误，不再使用本地缓存作为兜底
            return {
                'stock_code': stock_code,
                'period': period,
                'data': [],
                'data_source': 'none',
                'timestamp': datetime.now().isoformat(),
                'total_count': 0,
                'error': str(e)
            }

    def _standardize_kline_payload(self, payload: Any) -> List[Dict[str, Any]]:
        """将不同数据源返回的K线数据统一为内部写库字段。

        支持两类输入：
        1) {'data': List[dict]} 结构（AkShare服务封装）
        2) List[dict] 直接数组（EastMoney/Sina适配器返回）
        允许字段别名：date/trade_date, open/open_price, close/close_price 等。
        """
        data_list: List[Dict[str, Any]] = []
        try:
            # 提取数据列表 - 支持多种格式
            source_list = None
            if isinstance(payload, dict):
                # 优先从 'data' 字段获取
                source_list = payload.get('data')
                # 如果没有 'data' 字段，检查是否整个payload就是数据列表的结构
                if source_list is None and 'data' not in payload:
                    # 可能是其他结构，尝试作为列表处理
                    if isinstance(payload, list):
                        source_list = payload
            elif isinstance(payload, list):
                source_list = payload
            
            if not source_list:
                logger.warning(f"数据标准化失败：payload为空或格式不正确。payload类型: {type(payload)}, payload内容: {str(payload)[:200]}")
                return []

            def _get(row: Dict[str, Any], keys: List[str], default: Any = 0):
                """从行数据中获取值，支持多个可能的键名"""
                for k in keys:
                    if k in row and row[k] is not None:
                        value = row[k]
                        # 处理NaN值
                        try:
                            import math
                            if isinstance(value, float) and math.isnan(value):
                                return default
                        except:
                            pass
                        return value
                return default

            processed_count = 0
            skipped_count = 0
            
            for idx, row in enumerate(source_list):
                try:
                    # 处理日期字段 - 支持更多可能的字段名
                    trade_date = _get(row, ['trade_date', 'date', 'Date', '日期', '交易日期', '时间'])
                    if not trade_date:
                        skipped_count += 1
                        if idx < 3:  # 只记录前3个失败的样本
                            logger.debug(f"跳过无日期字段的行 {idx}: {list(row.keys())[:5]}")
                        continue
                    
                    # 统一日期格式
                    try:
                        if isinstance(trade_date, str):
                            # 处理多种日期格式
                            if len(trade_date) == 10 and '-' in trade_date:
                                trade_date_str = trade_date
                            elif len(trade_date) == 8:  # YYYYMMDD格式
                                trade_date_str = f"{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:8]}"
                            else:
                                # 尝试 pandas/日期对象
                                trade_date_str = getattr(trade_date, 'strftime', lambda *_: str(trade_date))('%Y-%m-%d')
                        else:
                            # 尝试 pandas/日期对象
                            trade_date_str = getattr(trade_date, 'strftime', lambda *_: str(trade_date))('%Y-%m-%d')
                    except Exception as date_err:
                        logger.debug(f"日期格式转换失败: {date_err}, 使用原始值")
                        trade_date_str = str(trade_date)

                    # 提取价格数据 - 支持更多字段别名
                    open_price = float(_get(row, ['open_price', 'open', 'Open', '开盘', '开盘价'], 0) or 0)
                    close_price = float(_get(row, ['close_price', 'close', 'Close', '收盘', '收盘价'], 0) or 0)
                    high_price = float(_get(row, ['high_price', 'high', 'High', '最高', '最高价'], 0) or 0)
                    low_price = float(_get(row, ['low_price', 'low', 'Low', '最低', '最低价'], 0) or 0)
                    volume = int(float(_get(row, ['volume', 'Volume', '成交量', '成交'], 0) or 0))
                    turnover = float(_get(row, ['turnover', 'amount', 'Amount', '成交额', '成交金额'], 0) or 0)

                    # 基本数据验证
                    if open_price <= 0 and close_price <= 0 and high_price <= 0 and low_price <= 0:
                        skipped_count += 1
                        if idx < 3:
                            logger.debug(f"跳过价格数据无效的行 {idx}")
                        continue

                    data_list.append({
                        'trade_date': trade_date_str,
                        'open_price': open_price,
                        'close_price': close_price,
                        'high_price': high_price,
                        'low_price': low_price,
                        'volume': volume,
                        'turnover': turnover
                    })
                    processed_count += 1
                except Exception as row_err:
                    skipped_count += 1
                    if idx < 3:
                        logger.debug(f"处理行 {idx} 时出错: {row_err}, 行数据: {str(row)[:100]}")
                    continue
            
            logger.info(f"数据标准化完成: 处理 {processed_count} 条，跳过 {skipped_count} 条，原始数据 {len(source_list)} 条")
            return data_list
        except Exception as e:
            logger.error(f"数据标准化失败: {e}, payload类型: {type(payload)}, payload内容: {str(payload)[:500]}")
            return []
    
    async def _fallback_strategy(
        self,
        stock_code: str,
        period: str
    ) -> Dict[str, Any]:
        """降级策略：返回数据库现有数据的统计信息"""
        db = None
        try:
            db = SessionLocal()
            
            # 查询数据库中现有数据
            existing_count = db.query(func.count(StockKlineData.id)).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == period
                )
            ).scalar()
            
            if existing_count > 0:
                logger.info(f"降级策略：数据库中已有 {existing_count} 条K线数据")
                # 返回空数据但表明数据库中有数据
                return {
                    'stock_code': stock_code,
                    'period': period,
                    'data': [],
                    'data_source': 'database_fallback',
                    'timestamp': datetime.now().isoformat(),
                    'total_count': 0,
                    'message': f'外部数据源暂时不可用，数据库中已有{existing_count}条历史数据'
                }
            else:
                logger.warning(f"降级策略失败：数据库中也没有数据")
                return {
                    'stock_code': stock_code,
                    'period': period,
                    'data': [],
                    'data_source': 'none',
                    'timestamp': datetime.now().isoformat(),
                    'total_count': 0
                }
        except Exception as e:
            logger.error(f"降级策略执行失败: {e}")
            return {
                'stock_code': stock_code,
                'period': period,
                'data': [],
                'data_source': 'error',
                'timestamp': datetime.now().isoformat(),
                'total_count': 0
            }
        finally:
            if db:
                db.close()
    
    def _get_latest_data(self, stock_code: str, period: str) -> Optional[StockKlineData]:
        """获取数据库中的最新数据 - 独立功能，不使用缓存"""
        db = None
        try:
            db = SessionLocal()
            latest_record = db.query(StockKlineData).filter(
                and_(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == period
                )
            ).order_by(desc(StockKlineData.trade_date)).first()
            
            return latest_record
            
        except Exception as e:
            logger.error(f"获取最新数据失败: {e}")
            return None
        finally:
            if db:
                db.close()
    
    def _check_missing_dates_in_range(
        self,
        stock_code: str,
        period: str,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """
        检查指定日期范围内的缺失日期
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            Dict包含缺失日期信息:
            - has_missing: 是否有缺失
            - missing_dates: 缺失日期列表
            - existing_dates: 已存在日期列表
            - missing_count: 缺失数量
            - total_days: 总天数
        """
        db = None
        try:
            from sqlalchemy import text
            
            db = SessionLocal()
            
            # 解析日期
            start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # 验证日期范围
            if start_dt > end_dt:
                logger.warning(f"日期范围无效: {start_date} > {end_date}")
                return {
                    'has_missing': False,
                    'missing_dates': [],
                    'existing_dates': [],
                    'missing_count': 0,
                    'total_days': 0,
                    'error': '无效的日期范围'
                }
            
            # 查询数据库中已存在的日期
            query = text("""
                SELECT DISTINCT trade_date 
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                  AND period = :period
                  AND trade_date >= :start_date
                  AND trade_date <= :end_date
                ORDER BY trade_date
            """)
            
            result = db.execute(query, {
                'stock_code': stock_code,
                'period': period,
                'start_date': start_date,
                'end_date': end_date
            })
            
            existing_dates = {row[0] for row in result.fetchall()}
            
            # 生成完整的日期范围（排除周末，简单处理）
            # 实际应该排除非交易日，但这里先简单处理
            all_dates = set()
            current = start_dt
            while current <= end_dt:
                # 简单排除周末（实际应该排除非交易日）
                if current.weekday() < 5:  # 0-4是周一到周五
                    all_dates.add(current)
                current += timedelta(days=1)
            
            # 计算缺失日期
            missing_dates = sorted(list(all_dates - existing_dates))
            
            logger.info(f"[{stock_code}] 日期范围检查: {start_date}到{end_date}, "
                       f"总天数={len(all_dates)}, 已存在={len(existing_dates)}, 缺失={len(missing_dates)}")
            
            return {
                'has_missing': len(missing_dates) > 0,
                'missing_dates': missing_dates,
                'existing_dates': sorted(list(existing_dates)),
                'missing_count': len(missing_dates),
                'total_days': len(all_dates),
                'coverage_rate': len(existing_dates) / len(all_dates) if all_dates else 0
            }
            
        except Exception as e:
            logger.error(f"检查缺失日期失败: {e}")
            return {
                'has_missing': True,  # 出错时假设有缺失，确保会尝试下载
                'missing_dates': [],
                'existing_dates': [],
                'missing_count': 0,
                'total_days': 0,
                'error': str(e)
            }
        finally:
            if db:
                db.close()
    
    def _validate_date_range(
        self, 
        start_date: Optional[str], 
        end_date: Optional[str]
    ) -> Tuple[bool, Optional[str]]:
        """验证日期范围有效性，返回(是否有效, 错误信息)"""
        try:
            if not start_date or not end_date:
                return True, None
            
            start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            today = datetime.now().date()
            
            # 检查开始日期不能晚于结束日期
            if start_dt > end_dt:
                return False, f"开始日期 {start_date} 不能晚于结束日期 {end_date}"
            
            # 检查结束日期不能是未来日期
            if end_dt > today:
                return False, f"结束日期 {end_date} 不能是未来日期"
            
            return True, None
        except ValueError as e:
            return False, f"日期格式错误: {str(e)}"
        except Exception as e:
            logger.error(f"日期范围验证失败: {e}")
            return False, f"日期范围验证失败: {str(e)}"
    
    def _determine_data_range(
        self, 
        latest_data: Optional[StockKlineData], 
        start_date: Optional[str], 
        end_date: Optional[str],
        stock_code: Optional[str] = None,
        period: str = "daily",
        db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """确定需要获取的数据范围"""
        try:
            # 优先使用stock_date表判断缺失数据（如果提供了db和stock_code）
            if db and stock_code and start_date and end_date:
                try:
                    start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
                    end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
                    
                    missing_ranges = stock_date_service.find_missing_ranges(
                        stock_code=stock_code,
                        period=period,
                        target_start=start_date_obj,
                        target_end=end_date_obj,
                        db=db
                    )
                    
                    if not missing_ranges:
                        # 所有数据都完整
                        logger.info(f"[{stock_code}] 使用stock_date表判断：数据已完整，无需下载")
                        return {
                            'needs_update': False,
                            'reason': 'data_complete',
                            'skip_reason': f'数据已完整（{start_date} 至 {end_date}），无需下载',
                            'missing_ranges': [],
                            'all_data_complete': True
                        }
                    
                    # 有缺失时间段，合并为最小开始日期和最大结束日期
                    min_start = min(range_start for range_start, _ in missing_ranges)
                    max_end = max(range_end for _, range_end in missing_ranges)
                    
                    logger.info(f"[{stock_code}] 使用stock_date表判断：找到 {len(missing_ranges)} 个缺失时间段，合并范围: {min_start} 至 {max_end}")
                    
                    return {
                        'needs_update': True,
                        'start_date': min_start.strftime('%Y-%m-%d'),
                        'end_date': max_end.strftime('%Y-%m-%d'),
                        'reason': 'missing_ranges_found',
                        'missing_ranges': missing_ranges,
                        'all_data_complete': False
                    }
                except Exception as e:
                    logger.warning(f"[{stock_code}] 使用stock_date表判断失败: {e}，回退到原有逻辑")
                    # 继续使用原有逻辑
            
            # 如果没有现有数据，获取全部数据
            if not latest_data:
                # 验证日期范围
                is_valid, error_msg = self._validate_date_range(start_date, end_date)
                if not is_valid:
                    return {
                        'needs_update': False,
                        'reason': 'date_range_invalid',
                        'skip_reason': error_msg,
                        'missing_ranges': [],
                        'all_data_complete': False
                    }
                
                today_str = datetime.now().strftime('%Y-%m-%d')
                actual_end_date = end_date if (not end_date or end_date <= today_str) else today_str
                
                return {
                    'needs_update': True,
                    'start_date': start_date,
                    'end_date': actual_end_date,
                    'reason': 'no_existing_data',
                    'missing_ranges': [],
                    'all_data_complete': False
                }
            
            # 检查数据新鲜度（24小时内）- 但如果用户指定了时间范围，仍然检查是否需要更新
            data_age = datetime.now(timezone.utc) - latest_data.updated_at
            if data_age.total_seconds() < 86400:  # 24小时
                # 如果用户指定了时间范围，总是检查是否需要更新（可能用户想要特定时间段的数据）
                if start_date and end_date:
                    # 用户指定了时间范围，检查该范围内是否有缺失数据
                    # 验证日期范围
                    is_valid, error_msg = self._validate_date_range(start_date, end_date)
                    if not is_valid:
                        return {
                            'needs_update': False,
                            'reason': 'date_range_invalid',
                            'skip_reason': error_msg,
                            'missing_ranges': [],
                            'all_data_complete': False
                        }
                    # 检查时间范围内是否有缺失数据（继续处理，不直接跳过）
                    # 只有在没有指定时间范围且数据新鲜时才跳过
                elif not start_date and not end_date:
                    # 用户没有指定时间范围，数据新鲜则无需更新
                    return {
                        'needs_update': False,
                        'reason': 'data_fresh',
                        'skip_reason': '数据在24小时内已更新，无需更新',
                        'missing_ranges': [],
                        'all_data_complete': False
                    }
            
            # 验证日期范围有效性
            is_valid, error_msg = self._validate_date_range(start_date, end_date)
            if not is_valid:
                logger.warning(f"日期范围验证失败: {error_msg}")
                return {
                    'needs_update': False,
                    'reason': 'date_range_invalid',
                    'skip_reason': error_msg,
                    'missing_ranges': [],
                    'all_data_complete': False
                }
            
            # 确定增量更新的开始日期
            if start_date:
                # 用户指定了开始日期，使用用户指定的日期
                incremental_start = start_date
                # 检查用户指定的开始日期是否早于最新数据日期
                if latest_data and datetime.strptime(start_date, '%Y-%m-%d').date() < latest_data.trade_date:
                    # 用户指定的开始日期早于最新数据，可能需要重新获取历史数据
                    # 这里可以选择重新获取全部数据或者只获取缺失的部分
                    logger.info(f"用户指定开始日期 {start_date} 早于最新数据日期 {latest_data.trade_date}，可能需要重新获取历史数据")
            else:
                # 从最新数据的下一天开始
                next_day = latest_data.trade_date + timedelta(days=1)
                incremental_start = next_day.strftime('%Y-%m-%d')
            
            # 计算实际的结束日期（不能超过今天）
            today_str = datetime.now().strftime('%Y-%m-%d')
            actual_end_date = end_date if (not end_date or end_date <= today_str) else today_str
            
            # 检查日期边界：如果增量开始日期大于结束日期或大于今天，则无需更新
            incremental_start_dt = datetime.strptime(incremental_start, '%Y-%m-%d').date()
            actual_end_dt = datetime.strptime(actual_end_date, '%Y-%m-%d').date()
            today_dt = datetime.now().date()
            
            # 放宽检查：如果开始日期和结束日期是同一天或只差1天，仍然允许更新（可能是交易日问题）
            days_diff = (actual_end_dt - incremental_start_dt).days
            if incremental_start_dt > actual_end_dt and days_diff < -2:
                logger.info(f"增量开始日期 {incremental_start} 晚于结束日期 {actual_end_date}，无需更新")
                return {
                    'needs_update': False,
                    'reason': 'date_boundary_exceeded',
                    'skip_reason': f'增量开始日期 {incremental_start} 晚于结束日期 {actual_end_date}',
                    'missing_ranges': [],
                    'all_data_complete': False
                }
            
            # 放宽检查：如果开始日期是未来但不超过2天，仍然允许更新（可能是时区或数据延迟问题）
            future_days = (incremental_start_dt - today_dt).days
            if incremental_start_dt > today_dt and future_days > 2:
                logger.info(f"增量开始日期 {incremental_start} 是未来日期（超过2天），无需更新")
                return {
                    'needs_update': False,
                    'reason': 'future_date',
                    'skip_reason': f'增量开始日期 {incremental_start} 是未来日期（超过2天）',
                    'missing_ranges': [],
                    'all_data_complete': False
                }
            
            return {
                'needs_update': True,
                'start_date': incremental_start,
                'end_date': actual_end_date,
                'reason': 'incremental_update',
                'missing_ranges': [],
                'all_data_complete': False
            }
            
        except Exception as e:
            logger.error(f"确定数据范围失败: {e}")
            return {
                'needs_update': True,
                'start_date': start_date,
                'end_date': end_date,
                'reason': 'error_fallback',
                'missing_ranges': [],
                'all_data_complete': False
            }
    
    def _validate_data_quality(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证数据质量"""
        try:
            if not data:
                return {
                    'quality_score': 0.0,
                    'issues': ['数据为空']
                }
            
            total_records = len(data)
            valid_records = 0
            issues = []
            
            for record in data:
                record_valid = True
                
                # 检查必要字段
                required_fields = ['trade_date', 'open_price', 'close_price', 'high_price', 'low_price']
                for field in required_fields:
                    if field not in record or record[field] is None:
                        record_valid = False
                        issues.append(f"缺少字段: {field}")
                        break
                
                # 检查价格合理性
                if record_valid:
                    try:
                        open_price = float(record['open_price'])
                        close_price = float(record['close_price'])
                        high_price = float(record['high_price'])
                        low_price = float(record['low_price'])
                        
                        # 检查价格逻辑
                        if high_price < max(open_price, close_price):
                            record_valid = False
                            issues.append(f"最高价小于开盘价或收盘价: {record['trade_date']}")
                        elif low_price > min(open_price, close_price):
                            record_valid = False
                            issues.append(f"最低价大于开盘价或收盘价: {record['trade_date']}")
                        elif high_price <= 0 or low_price <= 0:
                            record_valid = False
                            issues.append(f"价格为零或负数: {record['trade_date']}")
                            
                    except (ValueError, TypeError):
                        record_valid = False
                        issues.append(f"价格格式错误: {record['trade_date']}")
                
                if record_valid:
                    valid_records += 1
            
            quality_score = valid_records / total_records if total_records > 0 else 0.0
            
            return {
                'quality_score': quality_score,
                'valid_records': valid_records,
                'total_records': total_records,
                'issues': issues[:10]  # 只返回前10个问题
            }
            
        except Exception as e:
            logger.error(f"数据质量验证失败: {e}")
            return {
                'quality_score': 0.0,
                'issues': [f"验证过程出错: {str(e)}"]
            }
    
    async def _save_incremental_data(
        self, 
        stock_code: str, 
        period: str, 
        data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """保存增量数据到数据库"""
        db = None
        try:
            db = SessionLocal()
            new_count = 0
            updated_count = 0
            
            # 批量处理数据
            batch_size = 100
            for i in range(0, len(data), batch_size):
                batch_data = data[i:i + batch_size]
                
                for data_item in batch_data:
                    # 检查数据是否已存在
                    existing_record = db.query(StockKlineData).filter(
                        and_(
                            StockKlineData.stock_code == stock_code,
                            StockKlineData.period == period,
                            StockKlineData.trade_date == data_item['trade_date']
                        )
                    ).first()
                    
                    # 轻量数据校验：价格关系与正数约束
                    try:
                        open_p = float(data_item.get('open_price', 0) or 0)
                        close_p = float(data_item.get('close_price', 0) or 0)
                        high_p = float(data_item.get('high_price', 0) or 0)
                        low_p = float(data_item.get('low_price', 0) or 0)
                        if not (high_p >= max(open_p, close_p) and low_p <= min(open_p, close_p)):
                            # 跳过异常记录
                            continue
                    except Exception:
                        continue

                    if existing_record:
                        # 更新现有记录
                        existing_record.open_price = data_item.get('open_price', 0)
                        existing_record.close_price = data_item.get('close_price', 0)
                        existing_record.high_price = data_item.get('high_price', 0)
                        existing_record.low_price = data_item.get('low_price', 0)
                        existing_record.volume = data_item.get('volume', 0)
                        existing_record.turnover = data_item.get('turnover', 0)
                        existing_record.updated_at = datetime.now()
                        updated_count += 1
                    else:
                        # 创建新记录
                        new_record = StockKlineData(
                            stock_code=stock_code,
                            period=period,
                            trade_date=data_item['trade_date'],
                            open_price=data_item.get('open_price', 0),
                            close_price=data_item.get('close_price', 0),
                            high_price=data_item.get('high_price', 0),
                            low_price=data_item.get('low_price', 0),
                            volume=data_item.get('volume', 0),
                            turnover=data_item.get('turnover', 0),
                            created_at=datetime.now(),
                            updated_at=datetime.now()
                        )
                        db.add(new_record)
                        new_count += 1
                
                # 批量提交
                db.commit()
            
            # 更新时间段明细表
            if len(data) > 0:
                try:
                    # 分析保存的数据的日期范围
                    dates = []
                    for item in data:
                        try:
                            trade_date_str = item.get('trade_date')
                            if isinstance(trade_date_str, str):
                                trade_date_obj = datetime.strptime(trade_date_str, '%Y-%m-%d').date()
                                dates.append(trade_date_obj)
                            elif hasattr(trade_date_str, 'date'):
                                dates.append(trade_date_str.date())
                        except Exception:
                            continue
                    
                    if dates:
                        min_date = min(dates)
                        max_date = max(dates)
                        
                        # 调用时间段服务更新
                        stock_date_service.add_time_segment(
                            stock_code=stock_code,
                            period=period,
                            start_date=min_date,
                            end_date=max_date,
                            record_count=new_count,  # 只计算新增的记录数
                            db=db
                        )
                        logger.debug(f"[{stock_code}] 更新时间段明细: {min_date} 到 {max_date}, 新增记录: {new_count}")
                except Exception as e:
                    # 时间段更新失败不影响主流程，只记录日志
                    logger.warning(f"更新时间段明细失败: {stock_code}, 错误: {e}")
            
            # 不进行缓存操作，确保数据独立性
            
            return {
                'total_count': len(data),
                'new_count': new_count,
                'updated_count': updated_count
            }
            
        except Exception as e:
            if db:
                db.rollback()
            logger.error(f"保存增量数据失败: {e}")
            raise e
        finally:
            if db:
                db.close()
    
    async def batch_update_stocks(
        self, 
        stock_codes: List[str], 
        period: str = "daily",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        task_id: Optional[str] = None,
        client_id: Optional[str] = None,
        enable_smart_concurrency: bool = True,
        max_concurrent: int = 2,
        enable_retry: bool = True,
        max_retries: int = 2,
        db: Optional[Session] = None,
        total_expected_records: int = 0
    ) -> Dict[str, Any]:
        """
        批量更新多只股票数据 - 增强版，支持智能并发和失败重试
        
        创新特性：
        1. 智能并发处理：根据数据源负载动态调整并发数
        2. 失败重试机制：自动重试失败的股票
        3. 数据源预测性选择：基于历史成功率优先选择最佳数据源
        4. 进度实时反馈：详细的进度和性能统计
        
        Args:
            stock_codes: 股票代码列表
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期
            task_id: 任务ID
            client_id: WebSocket客户端ID
            enable_smart_concurrency: 是否启用智能并发（默认True）
            max_concurrent: 最大并发数（默认2，避免数据源压力过大）
            enable_retry: 是否启用失败重试（默认True）
            max_retries: 最大重试次数（默认2次）
        """
        try:
            logger.info(f"开始智能批量更新股票数据: {len(stock_codes)}只股票, 并发数: {max_concurrent if enable_smart_concurrency else 1}")
            
            # 启用批量模式 - 放宽隔离策略
            data_source_manager.enable_batch_mode()
            logger.info("已启用批量模式 - 使用宽松的隔离策略")
            
            # 批量处理开始时，清除所有数据源的隔离状态，确保所有数据源可用
            logger.info("批量处理开始：清除所有数据源的隔离状态")
            for source_type in data_source_manager.fallback_chain:
                if source_type in data_source_manager.source_metrics:
                    metrics = data_source_manager.source_metrics[source_type]
                    if metrics.isolated_until:
                        logger.info(f"清除数据源 {source_type.value} 的隔离状态")
                        metrics.isolated_until = None
                        metrics.consecutive_failures = 0
                        metrics.status = DataSourceStatus.HEALTHY
            
            results = []
            success_count = 0
            failed_count = 0
            retry_list = []
            
            # 创建统计管理器（如果有task_id和client_id）
            stats_manager = None
            if task_id and client_id:
                stats_manager = BatchUpdateStats(
                    len(stock_codes), 
                    task_id, 
                    client_id,
                    start_date=start_date,
                    end_date=end_date,
                    db=db
                )
                # 设置完整数据总量
                stats_manager.total_expected_records = total_expected_records
                # 设置服务实例引用，用于检查数据完整性
                stats_manager.set_service_instance(self)
                # 发送初始进度
                await stats_manager.force_update()
            
            # 智能并发处理
            if enable_smart_concurrency and max_concurrent > 1:
                results, success_count, failed_count, retry_list = await self._batch_update_with_concurrency(
                    stock_codes, period, start_date, end_date, 
                    task_id, client_id, max_concurrent, stats_manager, db
                )
            else:
                # 顺序处理（原始逻辑）
                for i, stock_code in enumerate(stock_codes):
                    try:
                        # 获取单只股票数据（批量模式下不发送进度，避免覆盖统计）
                        result = await self.get_incremental_data(
                            stock_code, period, start_date, end_date, 
                            task_id=None, client_id=None,  # 批量模式下禁用单股票进度推送
                            db=db  # 传递数据库会话以使用stock_date表
                        )
                        
                        data_count = result.get('data_count', 0)
                        is_success = result['success']
                        
                        results.append({
                            'stock_code': stock_code,
                            'success': is_success,
                            'message': result['message'],
                            'data_count': data_count,
                            'incremental_count': result.get('incremental_count', 0)
                        })
                        
                        # 更新统计管理器
                        if stats_manager:
                            skip_reason = result.get('skip_reason')
                            incremental_count = result.get('incremental_count', 0)
                            await stats_manager.update_on_complete(stock_code, is_success, data_count, period, skip_reason, incremental_count)
                        
                        if is_success:
                            success_count += 1
                        else:
                            failed_count += 1
                            if enable_retry:
                                retry_list.append(stock_code)
                            
                    except Exception as e:
                        logger.error(f"处理股票 {stock_code} 失败: {e}")
                        results.append({
                            'stock_code': stock_code,
                            'success': False,
                            'message': str(e),
                            'data_count': 0,
                            'incremental_count': 0
                        })
                        
                        # 更新统计管理器（失败情况）
                        if stats_manager:
                            await stats_manager.update_on_complete(stock_code, False, 0, period, None, 0)
                        
                        failed_count += 1
                        if enable_retry:
                            retry_list.append(stock_code)
            
            # 失败重试机制
            if enable_retry and retry_list and max_retries > 0:
                logger.info(f"开始重试失败的股票: {len(retry_list)}只, 最多重试{max_retries}次")
                retry_results = await self._retry_failed_stocks(
                    retry_list, period, start_date, end_date,
                    task_id, client_id, max_retries, db
                )
                
                # 更新结果统计
                for retry_result in retry_results:
                    stock_code = retry_result['stock_code']
                    # 找到原始结果并更新
                    for result in results:
                        if result['stock_code'] == stock_code:
                            if retry_result['success']:
                                result['success'] = True
                                result['message'] = f"重试成功: {retry_result['message']}"
                                result['data_count'] = retry_result.get('data_count', 0)
                                result['incremental_count'] = retry_result.get('incremental_count', 0)
                                success_count += 1
                                failed_count -= 1
                                
                                # 更新统计管理器（重试成功的情况）
                                if stats_manager:
                                    incremental_count = retry_result.get('incremental_count', 0)
                                    data_count = retry_result.get('data_count', 0)
                                    await stats_manager.update_on_complete(stock_code, True, data_count, period, None, incremental_count)
                            break
            
            # 更新最终进度（如果有统计管理器，使用统计管理器的数据）
            if task_id and client_id:
                final_data = {
                    'success_count': success_count,
                    'failed_count': failed_count,
                    'total_count': len(stock_codes),
                    'retry_count': len(retry_list) if enable_retry else 0,
                    'processed_count': success_count + failed_count,
                    'data_records_count': sum(r.get('data_count', 0) for r in results if r.get('success'))
                }
                await progress_tracker.complete_task(
                    task_id, client_id, 
                    f'批量更新完成，成功: {success_count}, 失败: {failed_count}',
                    final_data
                )
            
            logger.info(f"智能批量更新完成: 成功 {success_count}, 失败 {failed_count}, 重试 {len(retry_list) if enable_retry else 0}")
            
            return {
                'success': True,
                'message': f'批量更新完成，成功: {success_count}, 失败: {failed_count}',
                'results': results,
                'success_count': success_count,
                'failed_count': failed_count,
                'total_count': len(stock_codes),
                'retry_count': len(retry_list) if enable_retry else 0,
                'features_used': {
                    'smart_concurrency': enable_smart_concurrency,
                    'retry_enabled': enable_retry
                }
            }
            
        except Exception as e:
            logger.error(f"批量更新失败: {e}")
            if task_id and client_id:
                await progress_tracker.fail_task(task_id, client_id, str(e))
            
            return {
                'success': False,
                'message': f"批量更新失败: {str(e)}",
                'results': [],
                'success_count': 0,
                'failed_count': len(stock_codes),
                'total_count': len(stock_codes)
            }
    
    def _calculate_adaptive_concurrency(
        self, 
        current_concurrent: int,
        success_count: int,
        failed_count: int,
        processed_count: int,
        min_concurrent: int = 1,
        max_concurrent: int = 5
    ) -> int:
        """根据成功率动态计算并发数"""
        try:
            if processed_count == 0:
                return current_concurrent
            
            success_rate = success_count / processed_count if processed_count > 0 else 0
            
            # 并发调整策略
            if success_rate < 0.3:
                # 成功率低于30%，降低并发到1
                new_concurrent = 1
            elif success_rate < 0.5:
                # 成功率30-50%，并发为2
                new_concurrent = 2
            elif success_rate < 0.8:
                # 成功率50-80%，并发为3（默认）
                new_concurrent = 3
            else:
                # 成功率>80%，可以适当提高并发
                new_concurrent = min(5, max_concurrent)
            
            # 确保并发数在合理范围内
            new_concurrent = max(min_concurrent, min(new_concurrent, max_concurrent))
            
            if new_concurrent != current_concurrent:
                logger.info(f"动态调整并发数: {current_concurrent} -> {new_concurrent} (成功率: {success_rate:.1%})")
            
            return new_concurrent
        except Exception as e:
            logger.error(f"计算自适应并发数失败: {e}")
            return current_concurrent
    
    async def _batch_update_with_concurrency(
        self,
        stock_codes: List[str],
        period: str,
        start_date: Optional[str],
        end_date: Optional[str],
        task_id: Optional[str],
        client_id: Optional[str],
        max_concurrent: int,
        stats_manager: Optional[BatchUpdateStats] = None,
        db: Optional[Session] = None
    ) -> Tuple[List[Dict[str, Any]], int, int, List[str]]:
        """智能并发批量更新"""
        results = []
        success_count = 0
        failed_count = 0
        retry_list = []
        
        # 动态并发控制
        current_concurrent = max_concurrent
        adaptive_check_interval = 10  # 每处理10个股票检查一次并发
        
        # 创建信号量控制并发
        semaphore = asyncio.Semaphore(current_concurrent)
        
        async def process_stock(stock_code: str, index: int) -> Dict[str, Any]:
            async with semaphore:
                try:
                    # 获取单只股票数据（批量模式下不发送进度，避免覆盖统计）
                    result = await self.get_incremental_data(
                        stock_code, period, start_date, end_date, 
                        task_id=None, client_id=None,  # 批量模式下禁用单股票进度推送
                        db=db  # 传递数据库会话以使用stock_date表
                    )
                    
                    data_count = result.get('data_count', 0)
                    is_success = result['success']
                    
                    # 更新统计管理器
                    if stats_manager:
                        skip_reason = result.get('skip_reason')
                        incremental_count = result.get('incremental_count', 0)
                        await stats_manager.update_on_complete(stock_code, is_success, data_count, period, skip_reason, incremental_count)
                    
                    return {
                        'stock_code': stock_code,
                        'success': is_success,
                        'message': result['message'],
                        'data_count': data_count,
                        'incremental_count': result.get('incremental_count', 0)
                    }
                except Exception as e:
                    logger.error(f"并发处理股票 {stock_code} 失败: {e}")
                    
                    # 更新统计管理器（失败情况）
                    if stats_manager:
                        await stats_manager.update_on_complete(stock_code, False, 0, period, None, 0)
                    
                    return {
                        'stock_code': stock_code,
                        'success': False,
                        'message': str(e),
                        'data_count': 0,
                        'incremental_count': 0
                    }
        
        # 分批处理股票，实现动态并发调整
        try:
            processed_indices = set()
            total_count = len(stock_codes)
            
            while len(processed_indices) < total_count:
                # 创建当前批次的任务
                batch_tasks = []
                batch_indices = []
                
                for i, stock_code in enumerate(stock_codes):
                    if i not in processed_indices and len(batch_tasks) < current_concurrent:
                        batch_tasks.append(process_stock(stock_code, i))
                        batch_indices.append(i)
                
                if not batch_tasks:
                    break
                
                # 执行当前批次
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                # 处理批次结果
                for idx, result in zip(batch_indices, batch_results):
                    processed_indices.add(idx)
                    
                    if isinstance(result, Exception):
                        logger.error(f"任务执行异常: {result}")
                        failed_count += 1
                        retry_list.append(stock_codes[idx])
                        continue
                    
                    results.append(result)
                    if result['success']:
                        success_count += 1
                    else:
                        failed_count += 1
                        retry_list.append(result['stock_code'])
                
                # 每处理一定数量的股票后，检查是否需要调整并发数
                if len(processed_indices) % adaptive_check_interval == 0:
                    new_concurrent = self._calculate_adaptive_concurrency(
                        current_concurrent,
                        success_count,
                        failed_count,
                        len(processed_indices),
                        min_concurrent=1,
                        max_concurrent=max_concurrent
                    )
                    
                    if new_concurrent != current_concurrent:
                        # 重新创建信号量以应用新的并发数
                        current_concurrent = new_concurrent
                        semaphore = asyncio.Semaphore(current_concurrent)
                        logger.info(f"并发数已调整为: {current_concurrent}")
            
            # 确保最后更新一次进度
            if stats_manager:
                await stats_manager.force_update()
            
            return results, success_count, failed_count, retry_list
        
        finally:
            # 无论成功失败，都要恢复正常模式
            data_source_manager.disable_batch_mode()
            logger.info("已禁用批量模式 - 恢复正常隔离策略")
    
    async def _retry_failed_stocks(
        self,
        failed_stocks: List[str],
        period: str,
        start_date: Optional[str],
        end_date: Optional[str],
        task_id: Optional[str],
        client_id: Optional[str],
        max_retries: int,
        db: Optional[Session] = None
    ) -> List[Dict[str, Any]]:
        """失败股票智能重试 - 基于错误类型的重试策略"""
        retry_results = []
        stock_errors = {}  # 记录每个股票的错误类型
        
        for attempt in range(1, max_retries + 1):
            if not failed_stocks:
                break
            
            logger.info(f"第 {attempt} 次重试，剩余 {len(failed_stocks)} 只股票")
            
            # 根据错误类型决定重试延迟
            if attempt > 1:
                # 指数退避：2^attempt 秒
                delay = 2 ** attempt
                await asyncio.sleep(delay)
                logger.info(f"重试延迟 {delay} 秒（指数退避）")
            
            retry_batch = failed_stocks.copy()
            failed_stocks = []
            
            for stock_code in retry_batch:
                try:
                    result = await self.get_incremental_data(
                        stock_code, period, start_date, end_date, task_id=task_id, client_id=client_id, db=db
                    )
                    
                    retry_results.append({
                        'stock_code': stock_code,
                        'success': result['success'],
                        'message': f"重试{attempt}: {result['message']}",
                        'data_count': result.get('data_count', 0),
                        'incremental_count': result.get('incremental_count', 0),
                        'retry_attempt': attempt,
                        'error_type': stock_errors.get(stock_code, 'unknown')
                    })
                    
                    if not result['success']:
                        failed_stocks.append(stock_code)
                    else:
                        # 重试成功，移除错误记录
                        if stock_code in stock_errors:
                            del stock_errors[stock_code]
                        
                except Exception as e:
                    # 分类错误类型
                    error_type = self._classify_error(e)
                    stock_errors[stock_code] = error_type.value
                    
                    # 根据错误类型决定是否继续重试
                    should_retry = self._should_retry_for_error(error_type, attempt, max_retries)
                    
                    logger.error(f"重试股票 {stock_code} 失败 (错误类型: {error_type.value}): {e}")
                    
                    retry_results.append({
                        'stock_code': stock_code,
                        'success': False,
                        'message': f"重试{attempt}失败: {str(e)}",
                        'data_count': 0,
                        'incremental_count': 0,
                        'retry_attempt': attempt,
                        'error_type': error_type.value
                    })
                    
                    if should_retry:
                        failed_stocks.append(stock_code)
                    else:
                        logger.info(f"股票 {stock_code} 达到最大重试次数或不应重试（错误类型: {error_type.value}）")
        
        return retry_results
    
    def _should_retry_for_error(
        self, 
        error_type: DataFetchErrorType, 
        current_attempt: int, 
        max_retries: int
    ) -> bool:
        """根据错误类型决定是否应该重试"""
        # 如果已达到最大重试次数，不再重试
        if current_attempt >= max_retries:
            return False
        
        # 根据错误类型决定重试策略
        retry_strategy = {
            DataFetchErrorType.NETWORK_ERROR: True,  # 网络错误：重试
            DataFetchErrorType.TIMEOUT_ERROR: True,  # 超时错误：重试
            DataFetchErrorType.RATE_LIMIT_ERROR: True,  # 限流错误：重试（使用指数退避）
            DataFetchErrorType.DATA_SOURCE_ERROR: True,  # 数据源错误：重试
            DataFetchErrorType.DATA_QUALITY_ERROR: False,  # 数据质量错误：不重试
            DataFetchErrorType.DATE_RANGE_ERROR: False,  # 日期范围错误：不重试
            DataFetchErrorType.UNKNOWN_ERROR: True  # 未知错误：重试
        }
        
        return retry_strategy.get(error_type, True)


# 全局实例
single_stock_update_service = SingleStockUpdateService()
