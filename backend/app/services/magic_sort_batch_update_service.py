"""
神奇排序批量更新服务 - 多数据源版本
==================================

集成多数据源和渐进式更新的神奇排序批量更新服务：
1. 多数据源支持：AkShare + 东方财富 + 新浪财经
2. 渐进式更新：分层处理，优先重要股票
3. 智能故障切换：自动选择最佳数据源
4. 数据质量验证：多源数据对比和验证
5. 详细监控：实时进度跟踪和性能分析

作者: 股票分析大师团队
版本: v7.0
创建时间: 2025-01-25
多数据源集成: 2025-01-20
"""

import logging
import asyncio
import time
import uuid
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from dataclasses import dataclass
from enum import Enum
import heapq

from app.services.base_batch_update_service import BaseBatchUpdateService
from app.services.task_manager import task_manager, TaskStatus
from app.services.magic_sort_data_fetcher import magic_sort_data_fetcher
from app.services.magic_sort_progress_tracker import magic_sort_progress_tracker
from app.services.magic_sort_error_handler import magic_sort_error_handler
from app.services.calculation_engine import calculation_engine
from app.services.sorting_manager import sorting_manager
from app.services.smart_retry_manager import smart_retry_manager
from app.services.data_source_manager import data_source_manager, DataSourceType
from app.services.eastmoney_service import eastmoney_service
from app.services.sina_service import sina_service
from app.services.progressive_update_manager import progressive_update_manager, StockPriority
from app.models.financial import StockDataDetail, ROC, ROE, MagicSort
from app.models.batch_update import BatchUpdateTask, BatchUpdateTaskLog
from app.schemas.batch_update import BatchUpdateTaskStatus
from app.core.exceptions import DataSourceError
from app.core.database import get_db

logger = logging.getLogger(__name__)


class StockPriority(Enum):
    """股票优先级枚举"""
    HIGH = 3      # 高优先级：市值>1000亿，历史成功率>95%
    MEDIUM = 2    # 中优先级：市值>100亿，历史成功率>80%
    LOW = 1       # 低优先级：其他股票


@dataclass
class MicroBatchConfig:
    """微批次配置 - 高性能版本"""
    min_batch_size: int = 10     # 增加最小批处理大小
    max_batch_size: int = 50     # 增加最大批处理大小
    parallel_workers: int = 8    # 增加并行工作器数量
    batch_size_adjustment_factor: float = 0.1
    network_latency_threshold: int = 1000  # ms - 增加网络延迟阈值
    success_rate_threshold: float = 0.5   # 进一步降低成功率阈值
    priority_weight_market_cap: float = 0.4
    priority_weight_success_rate: float = 0.4
    priority_weight_freshness: float = 0.2


@dataclass
class StockInfo:
    """股票信息"""
    stock_code: str
    stock_name: str
    market_cap: float
    last_update_time: datetime
    historical_success_rate: float
    priority_score: float
    priority_level: StockPriority


class MicroBatchManager:
    """微批次管理器"""
    
    def __init__(self, config: Optional[MicroBatchConfig] = None):
        self.config = config or MicroBatchConfig()
        self.logger = logging.getLogger(__name__)
        self.priority_queue = []  # 优先级队列
        self.network_health_score = 1.0
        self.current_batch_size = self.config.min_batch_size
        
        self.logger.info("微批次管理器初始化完成")
    
    def calculate_priority_score(self, stock_info: StockInfo) -> float:
        """计算股票优先级分数"""
        # 市值权重 (0-1)
        market_cap_score = min(1.0, stock_info.market_cap / 100000000000)  # 1000亿为满分
        
        # 历史成功率权重 (0-1)
        success_rate_score = stock_info.historical_success_rate
        
        # 数据新鲜度权重 (0-1)
        days_since_update = (datetime.now() - stock_info.last_update_time).days
        freshness_score = max(0.0, 1.0 - days_since_update / 30)  # 30天为满分
        
        # 综合评分
        priority_score = (
            market_cap_score * self.config.priority_weight_market_cap +
            success_rate_score * self.config.priority_weight_success_rate +
            freshness_score * self.config.priority_weight_freshness
        )
        
        return priority_score
    
    def determine_priority_level(self, priority_score: float) -> StockPriority:
        """确定优先级等级"""
        if priority_score >= 0.8:
            return StockPriority.HIGH
        elif priority_score >= 0.5:
            return StockPriority.MEDIUM
        else:
            return StockPriority.LOW
    
    def add_stocks_to_queue(self, stocks: List[Dict[str, Any]]):
        """添加股票到优先级队列"""
        for stock_data in stocks:
            stock_info = StockInfo(
                stock_code=stock_data['stock_code'],
                stock_name=stock_data.get('stock_name', f"股票{stock_data['stock_code']}"),
                market_cap=stock_data.get('market_cap', 0),
                last_update_time=stock_data.get('last_update_time', datetime.now()),
                historical_success_rate=stock_data.get('historical_success_rate', 0.8),
                priority_score=0.0,  # 稍后计算
                priority_level=StockPriority.LOW
            )
            
            # 计算优先级分数和等级
            stock_info.priority_score = self.calculate_priority_score(stock_info)
            stock_info.priority_level = self.determine_priority_level(stock_info.priority_score)
            
            # 添加到优先级队列（使用负数因为heapq是最小堆）
            heapq.heappush(self.priority_queue, (-stock_info.priority_score, stock_info))
        
        self.logger.info(f"添加 {len(stocks)} 只股票到优先级队列")
    
    def get_next_micro_batch(self) -> List[StockInfo]:
        """获取下一个微批次"""
        batch_size = self._calculate_dynamic_batch_size()
        micro_batch = []
        
        for _ in range(min(batch_size, len(self.priority_queue))):
            if self.priority_queue:
                _, stock_info = heapq.heappop(self.priority_queue)
                micro_batch.append(stock_info)
        
        if micro_batch:
            self.logger.info(f"获取微批次: {len(micro_batch)} 只股票，动态批次大小: {batch_size}")
        
        return micro_batch
    
    def _calculate_dynamic_batch_size(self) -> int:
        """计算动态批次大小"""
        # 基于网络健康度调整
        network_factor = self.network_health_score
        
        # 基于队列长度调整
        queue_length = len(self.priority_queue)
        if queue_length < 10:
            queue_factor = 0.5
        elif queue_length < 50:
            queue_factor = 0.8
        else:
            queue_factor = 1.0
        
        # 计算调整后的批次大小
        adjusted_size = int(self.current_batch_size * network_factor * queue_factor)
        
        # 限制在配置范围内
        adjusted_size = max(self.config.min_batch_size, 
                           min(adjusted_size, self.config.max_batch_size))
        
        return adjusted_size
    
    def update_network_health(self, success_rate: float, avg_response_time: float):
        """更新网络健康度"""
        # 基于成功率调整
        if success_rate >= self.config.success_rate_threshold:
            self.network_health_score = min(1.0, self.network_health_score + 0.05)
        else:
            self.network_health_score = max(0.1, self.network_health_score - 0.1)
        
        # 基于响应时间调整
        if avg_response_time < self.config.network_latency_threshold:
            self.network_health_score = min(1.0, self.network_health_score + 0.02)
        else:
            self.network_health_score = max(0.1, self.network_health_score - 0.05)
        
        # 调整批次大小
        if self.network_health_score > 0.8:
            self.current_batch_size = min(self.config.max_batch_size, 
                                        self.current_batch_size + 1)
        elif self.network_health_score < 0.5:
            self.current_batch_size = max(self.config.min_batch_size, 
                                        self.current_batch_size - 1)
        
        self.logger.debug(f"网络健康度: {self.network_health_score:.2f}, 批次大小: {self.current_batch_size}")
    
    def has_more_batches(self) -> bool:
        """检查是否还有更多批次"""
        return len(self.priority_queue) > 0
    
    def get_queue_status(self) -> Dict[str, Any]:
        """获取队列状态"""
        return {
            'queue_length': len(self.priority_queue),
            'current_batch_size': self.current_batch_size,
            'network_health_score': self.network_health_score,
            'has_more_batches': self.has_more_batches()
        }


class MagicSortBatchUpdateService(BaseBatchUpdateService):
    """
    神奇排序批量更新服务 - 继承基础服务，消除重复代码
    
    实现四阶段批量更新流程：
    1. 股票数据更新：从外部数据源获取19项核心指标的最新数据
    2. ROC计算：重新计算所有股票的ROC值并更新排序
    3. ROE计算：重新计算所有股票的ROE值并更新排序
    4. 神奇排序更新：计算神奇得分并更新综合排序
    
    新增微批次处理架构：
    - 动态批次大小调整
    - 优先级队列管理
    - 并行处理管道
    - 失败隔离机制
    """

    def __init__(self):
        super().__init__("magic_sort")
        self.micro_batch_manager = MicroBatchManager()
        self.parallel_workers = 8
        
        # 初始化多数据源管理器
        self._initialize_data_sources()
        
        # 设置渐进式更新回调
        progressive_update_manager.set_progress_callback(self._on_progress_update)
        progressive_update_manager.set_completion_callback(self._on_completion_update)
    
    def _initialize_data_sources(self):
        """初始化数据源"""
        try:
            # 注册所有数据源（外部源 + 本地缓存）
            from app.services.akshare_service import AkShareService
            from app.services.eastmoney_service import eastmoney_service
            from app.services.sina_service import sina_service
            from app.services.local_cache_service import local_cache_service
            
            # 创建 AkShare 实例并注册
            akshare_service = AkShareService()
            data_source_manager.register_data_source(akshare_service)
            data_source_manager.register_data_source(eastmoney_service)
            data_source_manager.register_data_source(sina_service)
            data_source_manager.register_data_source(local_cache_service)
            
            self.logger.info("多数据源初始化完成（AkShare + EastMoney + Sina + LocalCache）")
        except Exception as e:
            self.logger.error(f"多数据源初始化失败: {e}")
    
    async def _on_progress_update(self, progress_info: Dict[str, Any]):
        """渐进式更新进度回调"""
        self.logger.info(f"渐进式更新进度: {progress_info['progress_percentage']:.1f}% "
                        f"(成功: {progress_info['success_rate']:.1f}%)")
        
        # 通过WebSocket发送进度更新
        try:
            from app.core.websocket_manager import websocket_manager
            if hasattr(self, 'client_id') and self.client_id:
                await websocket_manager.send_progress_update(
                    client_id=self.client_id,
                    task_id=getattr(self, 'task_id', ''),
                    progress_info=progress_info
                )
        except Exception as e:
            self.logger.error(f"发送WebSocket进度更新失败: {e}")
    
    async def _on_completion_update(self, report: Dict[str, Any]):
        """渐进式更新完成回调"""
        self.logger.info(f"渐进式更新完成: 成功率 {report['success_rate']:.1f}%, "
                        f"耗时 {report['processing_time']:.1f}秒")
    
    async def get_stock_codes(self, db: Session) -> List[str]:
        """获取神奇排序股票代码"""
        return await self.get_magic_sort_stocks_from_db(db)
    
    async def _update_single_stock_with_multi_source(self, stock_info) -> Dict[str, Any]:
        """使用多数据源更新单个股票"""
        try:
            stock_code = stock_info.stock_code
            self.logger.info(f"开始多数据源更新股票: {stock_code}")
            # 优先使用稳定的外部数据源回退（完全排除AkShare和LOCAL_CACHE）
            from app.services.data_source_manager import data_source_manager, DataSourceType
            original_chain = list(data_source_manager.fallback_chain)
            data_source_manager.fallback_chain = [
                DataSourceType.EASTMONEY,
                DataSourceType.SINA,
                DataSourceType.TENCENT
            ]
            fetched_count = 0
            saved_count = 0
            already_covered = False
            data_source = 'unknown'
            try:
                fetched = await data_source_manager.get_kline_data_with_fallback(
                    stock_code=stock_code,
                    period='daily',
                    start_date=getattr(self, 'start_date', None),
                    end_date=getattr(self, 'end_date', None),
                    limit=6000
                )
                if fetched.get('success') and fetched.get('data'):
                    data_source = fetched.get('source', 'unknown')
                    kline_data = fetched['data']
                else:
                    # 外部数据全失败，回退本地缓存
                    from app.services.local_cache_service import local_cache_service
                    lc = await local_cache_service.get_kline_data(
                        stock_code=stock_code,
                        period='daily',
                        limit=1000
                    )
                    if not lc.get('success'):
                        return {
                            'success': False,
                            'error': lc.get('error', '获取K线数据失败'),
                            'data_count': 0,
                            'fetched_count': 0,
                            'saved_count': 0,
                            'data_source': 'local_cache'
                        }
                    kline_data = lc.get('data')
                    data_source = 'local_cache'
            finally:
                data_source_manager.fallback_chain = original_chain
            
            fetched_count = len(kline_data or [])
            
            self.logger.info(f"股票 {stock_code} 获取到K线数据: {len(kline_data) if kline_data else 0} 条")
            
            # 数据质量验证（优化：即使质量较低也继续处理）
            validated_data = await self._validate_kline_data(kline_data, stock_code)
            
            # 按时间范围过滤数据
            if validated_data and getattr(self, 'start_date', None) and getattr(self, 'end_date', None):
                filtered_data = self._filter_data_by_time_range(validated_data, getattr(self, 'start_date'), getattr(self, 'end_date'))
                if filtered_data:
                    validated_data = filtered_data
                    self.logger.info(f"股票 {stock_code} 时间范围过滤后剩余 {len(validated_data)} 条数据")
                else:
                    self.logger.warning(f"股票 {stock_code} 时间范围过滤后无数据")
            
            if not validated_data:
                # 无有效数据时，若数据库在目标区间已有数据，则视为已覆盖
                if await self._has_any_data_in_range(self.db, stock_code, getattr(self, 'start_date', None), getattr(self, 'end_date', None)):
                    # 获取数据库中已有的数据条数
                    existing_count = await self._count_existing_data_in_range(self.db, stock_code, getattr(self, 'start_date', None), getattr(self, 'end_date', None))
                    self.logger.info(f"股票 {stock_code} 在目标区间数据库已有数据，跳过写入，视为已覆盖，数据条数: {existing_count}")
                    already_covered = True
                    return {
                        'success': True,
                        'data_count': existing_count,
                        'data_source': data_source,
                        'response_time': kline_result.get('response_time', 0),
                        'message': 'already_covered',
                        'fetched_count': fetched_count,
                        'saved_count': 0,
                        'already_covered': True
                    }
                else:
                    return {
                        'success': False,
                        'error': '数据质量验证失败：无有效数据',
                        'data_count': 0,
                        'fetched_count': fetched_count,
                        'saved_count': 0,
                        'data_source': data_source
                    }
            
            # 保存K线数据（UPSERT）
            saved_count = await self._save_kline_data(self.db, validated_data, period="daily", source=data_source)

            if saved_count > 0:
                self.logger.info(
                    f"股票 {stock_code} 写库成功 (数据源: {data_source}, 写入记录数: {saved_count})"
                )
                return {
                    'success': True,
                    'data_count': saved_count,
                    'data_source': data_source,
                    'response_time': 0,
                    'fetched_count': fetched_count,
                    'saved_count': saved_count,
                    'already_covered': False
                }
            else:
                # 未写入但若数据库已覆盖，也计成功
                if await self._has_any_data_in_range(self.db, stock_code, getattr(self, 'start_date', None), getattr(self, 'end_date', None)):
                    self.logger.info(f"股票 {stock_code} 在数据库已覆盖目标区间，无需更新，计为成功")
                    return {
                        'success': True,
                        'data_count': 0,
                        'data_source': data_source,
                        'response_time': 0,
                        'message': 'already_covered',
                        'fetched_count': fetched_count,
                        'saved_count': 0,
                        'already_covered': True
                    }
                else:
                    self.logger.warning(
                        f"股票 {stock_code} 校验后无可写入记录且数据库无覆盖，记为失败 (数据源: {data_source})"
                    )
                    return {
                        'success': False,
                        'error': '无可写入记录',
                        'data_count': 0,
                        'fetched_count': fetched_count,
                        'saved_count': 0,
                        'data_source': data_source
                    }
            
        except Exception as e:
            self.logger.error(f"多数据源更新股票失败 {stock_code}: {e}")
            return {
                'success': False,
                'error': str(e),
                'data_count': 0
            }
    
    async def _validate_kline_data(self, kline_data: List[Dict[str, Any]], 
                                 stock_code: str) -> Optional[List[Dict[str, Any]]]:
        """验证K线数据质量"""
        try:
            if not kline_data:
                self.logger.warning(f"股票 {stock_code} 没有K线数据")
                return None
            
            self.logger.info(f"开始验证股票 {stock_code} 数据，原始数据条数: {len(kline_data)}")
            
            validated_data = []
            for record in kline_data:
                # 检查记录类型
                if not isinstance(record, dict):
                    self.logger.warning(f"记录类型错误: {type(record)}, 内容: {record}")
                    continue
                
                # 兼容不同数据源的字段名
                date_field = record.get('date') or record.get('trade_date') or record.get('day')
                open_field = record.get('open') or record.get('open_price')
                close_field = record.get('close') or record.get('close_price')
                high_field = record.get('high') or record.get('high_price')
                low_field = record.get('low') or record.get('low_price')
                
                # 添加调试日志
                self.logger.info(f"记录字段: date={date_field}, open={open_field}, close={close_field}, high={high_field}, low={low_field}")
                
                # 基本字段验证 - 简化验证逻辑
                if not date_field:
                    self.logger.debug(f"日期字段缺失: {record}")
                    continue
                
                # 检查价格字段是否存在
                if open_field is None or close_field is None or high_field is None or low_field is None:
                    self.logger.debug(f"价格字段缺失: {record}")
                    continue
                
                # 数值合理性验证
                try:
                    open_val = float(open_field) if open_field else 0
                    close_val = float(close_field) if close_field else 0
                    high_val = float(high_field) if high_field else 0
                    low_val = float(low_field) if low_field else 0
                    
                    if (open_val <= 0 or close_val <= 0 or high_val <= 0 or low_val <= 0):
                        continue
                    
                    # 价格逻辑验证
                    if (high_val < max(open_val, close_val) or low_val > min(open_val, close_val)):
                        continue
                    
                    # 标准化字段名
                    validated_record = {
                        'date': date_field,
                        'open': open_val,
                        'close': close_val,
                        'high': high_val,
                        'low': low_val,
                        'volume': record.get('volume', 0),
                        'stock_code': stock_code
                    }
                    validated_data.append(validated_record)
                    
                except (ValueError, TypeError):
                    continue
            
            if len(validated_data) < len(kline_data) * 0.3:  # 降低要求：至少30%的数据有效
                self.logger.warning(f"股票 {stock_code} 数据质量较低: "
                                  f"{len(validated_data)}/{len(kline_data)} 条有效")
                # 即使质量较低，也返回已验证的数据
                return validated_data
            
            # 数据质量良好，返回验证后的数据
            return validated_data
            
        except Exception as e:
            self.logger.error(f"K线数据验证失败 {stock_code}: {e}")
            return None
    
    async def _save_kline_data(self, db: Session, kline_data: List[Dict[str, Any]], 
                             period: str = "daily", source: str = "local_cache") -> int:
        """保存K线数据（UPSERT 到 stock_kline_data）

        入参kline_data字段：date, open, close, high, low, volume, stock_code
        """
        try:
            if not kline_data:
                return 0

            from sqlalchemy import text

            sql = text(
                """
                INSERT INTO stock_kline_data (
                    stock_code, trade_date, period,
                    open_price, close_price, high_price, low_price,
                    volume, turnover, source, updated_at
                ) VALUES (
                    :stock_code, :trade_date, :period,
                    :open_price, :close_price, :high_price, :low_price,
                    :volume, :turnover, :source, NOW()
                )
                ON CONFLICT (stock_code, trade_date, period)
                DO UPDATE SET
                    open_price = EXCLUDED.open_price,
                    close_price = EXCLUDED.close_price,
                    high_price = EXCLUDED.high_price,
                    low_price = EXCLUDED.low_price,
                    volume = EXCLUDED.volume,
                    turnover = EXCLUDED.turnover,
                    source = EXCLUDED.source,
                    updated_at = NOW()
                """
            )

            # 分片批量执行，避免一次参数过大
            CHUNK_SIZE = 500
            total_saved = 0
            params_list: List[Dict[str, Any]] = []

            for rec in kline_data:
                params_list.append({
                    'stock_code': rec['stock_code'],
                    'trade_date': rec['date'],
                    'period': period,
                    'open_price': rec['open'],
                    'close_price': rec['close'],
                    'high_price': rec['high'],
                    'low_price': rec['low'],
                    'volume': int(rec.get('volume', 0) or 0),
                    'turnover': float(rec.get('turnover', 0) or 0.0),
                    'source': source
                })

            try:
                for i in range(0, len(params_list), CHUNK_SIZE):
                    chunk = params_list[i:i + CHUNK_SIZE]
                    db.execute(sql, chunk)
                    total_saved += len(chunk)
                db.commit()
            except Exception as e:
                db.rollback()
                raise e

            return total_saved
        except Exception as e:
            self.logger.error(f"保存K线数据失败: {e}")
            return 0

    def _filter_data_by_time_range(self, data: List[Dict[str, Any]], start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """按时间范围过滤数据"""
        try:
            from datetime import datetime
            
            start_datetime = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_datetime = datetime.strptime(end_date, "%Y-%m-%d").date()
            
            filtered_data = []
            for data_point in data:
                try:
                    trade_date = datetime.strptime(data_point['date'], '%Y-%m-%d').date()
                    
                    # 检查日期范围
                    if start_datetime <= trade_date <= end_datetime:
                        filtered_data.append(data_point)
                        
                except ValueError:
                    self.logger.warning(f"日期格式错误，跳过数据点: {data_point.get('date', 'unknown')}")
                    continue
            
            return filtered_data
            
        except Exception as e:
            self.logger.error(f"时间范围过滤失败: {e}")
            return data  # 返回原始数据
    
    async def _count_existing_data_in_range(self, db: Session, stock_code: str, start_date: Optional[str], end_date: Optional[str], period: str = 'daily') -> int:
        """统计目标区间数据库中已有的K线记录数"""
        try:
            if not start_date or not end_date:
                return 0
            from sqlalchemy import text
            sql = text("""
                SELECT COUNT(*) FROM stock_kline_data
                WHERE stock_code=:stock_code AND period=:period
                AND trade_date BETWEEN :start_date AND :end_date
            """)
            result = db.execute(sql, {
                'stock_code': stock_code,
                'period': period,
                'start_date': start_date,
                'end_date': end_date
            })
            count = result.scalar()
            return count or 0
        except Exception as e:
            self.logger.error(f"统计已有数据条数失败 {stock_code}: {e}")
            return 0

    async def _has_any_data_in_range(self, db: Session, stock_code: str, start_date: Optional[str], end_date: Optional[str], period: str = 'daily') -> bool:
        """检查目标区间数据库是否已有任意K线记录（用于判定已覆盖）"""
        try:
            if not start_date or not end_date:
                return False
            from sqlalchemy import text
            sql = text("""
                SELECT COUNT(*) FROM stock_kline_data
                WHERE stock_code=:stock_code AND period=:period
                AND trade_date BETWEEN :start_date AND :end_date
            """)
            cnt = db.execute(sql, {
                'stock_code': stock_code,
                'period': period,
                'start_date': start_date,
                'end_date': end_date
            }).scalar()
            return (cnt or 0) > 0
        except Exception as e:
            self.logger.error(f"检查库覆盖失败 {stock_code}: {e}")
            return False
    
    async def process_stock_batch(self, db: Session, stock_codes: List[str], 
                                batch_id: str, client_id: str = None,
                                start_date: str = None, end_date: str = None, 
                                period: str = "daily") -> Dict[str, Any]:
        """处理神奇排序批次 - 多数据源渐进式更新"""
        try:
            # 设置WebSocket客户端ID和任务ID
            self.client_id = client_id
            self.task_id = batch_id
            # 保存数据库会话以便子流程使用
            self.db = db
            
            # 设置时间范围参数
            self.start_date = start_date
            self.end_date = end_date
            self.period = period
            
            self.logger.info(f"开始多数据源渐进式处理: {len(stock_codes)}个股票")
            self.logger.info(f"时间范围: {start_date} 至 {end_date}, 周期: {period}")
            
            # 获取股票详细信息
            stock_details = await self._get_stock_details_for_priority(db, stock_codes)
            
            # 使用渐进式更新管理器
            progressive_update_manager.reset()
            progressive_update_manager.add_stocks(stock_details)
            
            # 开始渐进式更新
            update_result = await progressive_update_manager.start_progressive_update(
                self._update_single_stock_with_multi_source
            )
            
            # 处理结果
            total_success = update_result['successful_tasks']
            total_errors = update_result['failed_tasks']
            success_rate = update_result['success_rate']
            
            self.logger.info(f"多数据源渐进式更新完成: 成功{total_success}个, "
                           f"失败{total_errors}个, 成功率{success_rate:.1f}%")
            
            return {
                'success': True,
                'total_stocks': len(stock_codes),
                'successful_stocks': total_success,
                'failed_stocks': total_errors,
                'success_rate': success_rate,
                'processing_time': update_result['processing_time'],
                'data_source_status': data_source_manager.get_source_status(),
                'progressive_report': update_result
            }
            
        except Exception as e:
            self.logger.error(f"多数据源渐进式处理失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'total_stocks': len(stock_codes),
                'successful_stocks': 0,
                'failed_stocks': len(stock_codes),
                'success_rate': 0.0
            }
    
    async def _get_stock_details_for_priority(self, db: Session, stock_codes: List[str]) -> List[Dict[str, Any]]:
        """获取股票详细信息用于优先级计算"""
        try:
            stock_details = []
            
            for stock_code in stock_codes:
                # 从数据库获取股票信息
                stock_record = db.query(StockDataDetail).filter(
                    StockDataDetail.stock_code == stock_code
                ).first()
                
                if stock_record:
                    stock_details.append({
                        'stock_code': stock_code,
                        'stock_name': stock_record.stock_name,
                        'market_cap': stock_record.market_cap or 0,
                        'last_update_time': stock_record.updated_at or datetime.now(),
                        'historical_success_rate': 0.8  # 默认成功率，后续可以从历史记录计算
                    })
                else:
                    # 如果数据库中没有记录，使用默认值
                    stock_details.append({
                        'stock_code': stock_code,
                        'stock_name': f'股票{stock_code}',
                        'market_cap': 0,
                        'last_update_time': datetime.now(),
                        'historical_success_rate': 0.5  # 新股票默认较低成功率
                    })
            
            return stock_details
            
        except Exception as e:
            self.logger.error(f"获取股票详细信息失败: {e}")
            # 返回基本信息的默认值
            return [{
                'stock_code': code,
                'stock_name': f'股票{code}',
                'market_cap': 0,
                'last_update_time': datetime.now(),
                'historical_success_rate': 0.5
            } for code in stock_codes]
    
    async def _process_micro_batch(self, db: Session, micro_batch: List[StockInfo], batch_id: str) -> Dict[str, Any]:
        """处理单个微批次"""
        try:
            start_time = time.time()
            stock_codes = [stock.stock_code for stock in micro_batch]
            
            self.logger.info(f"处理微批次: {len(micro_batch)}只股票")
            
            # 四阶段处理流程
            stage_results = []
            
            # 阶段1：股票数据更新
            stage1_result = await self._stage1_stock_data_update(db, stock_codes, batch_id)
            stage_results.append(stage1_result)
            
            if not stage1_result['success']:
                return {
                    'success': False,
                    'error': f"阶段1失败: {stage1_result['error']}",
                    'stage_results': stage_results,
                    'avg_response_time': (time.time() - start_time) * 1000
                }
            
            # 阶段2：ROC计算
            stage2_result = await self._stage2_roc_calculation(db, stock_codes, batch_id)
            stage_results.append(stage2_result)
            
            # 阶段3：ROE计算
            stage3_result = await self._stage3_roe_calculation(db, stock_codes, batch_id)
            stage_results.append(stage3_result)
            
            # 阶段4：神奇排序更新
            stage4_result = await self._stage4_magic_sort_update(db, stock_codes, batch_id)
            stage_results.append(stage4_result)
            
            # 计算总体结果
            total_success = sum(r.get('success_count', 0) for r in stage_results)
            total_errors = sum(r.get('error_count', 0) for r in stage_results)
            avg_response_time = (time.time() - start_time) * 1000
            
            return {
                'success': True,
                'processed': len(micro_batch),
                'success_count': total_success,
                'error_count': total_errors,
                'stage_results': stage_results,
                'avg_response_time': avg_response_time,
                'micro_batch_size': len(micro_batch)
            }
            
        except Exception as e:
            self.logger.error(f"处理微批次失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'processed': 0,
                'success_count': 0,
                'error_count': len(micro_batch),
                'avg_response_time': (time.time() - start_time) * 1000
            }
    
    async def get_magic_sort_stocks_from_db(self, db: Session) -> List[str]:
        """从数据库获取需要更新的股票代码"""
        try:
            stocks = db.query(StockDataDetail.stock_code).all()
            return [stock.stock_code for stock in stocks]
        except Exception as e:
            self.logger.error(f"获取股票代码失败: {e}")
            return []
    
    async def _stage1_stock_data_update(self, db: Session, stock_codes: List[str], batch_id: str) -> Dict[str, Any]:
        """阶段1：股票数据更新"""
        try:
            self.logger.info("=== 阶段1：开始股票数据更新 ===")
            result = await magic_sort_data_fetcher.batch_fetch_stock_data(db, stock_codes)
            return result
        except Exception as e:
            self.logger.error(f"阶段1失败: {e}")
            return {'success': False, 'error': str(e), 'success_count': 0, 'error_count': len(stock_codes)}
    
    async def _stage2_roc_calculation(self, db: Session, stock_codes: List[str], batch_id: str) -> Dict[str, Any]:
        """阶段2：ROC计算"""
        try:
            self.logger.info("=== 阶段2：开始ROC计算 ===")
            result = await calculation_engine.batch_calculate_roc(db, stock_codes)
            return result
        except Exception as e:
            self.logger.error(f"阶段2失败: {e}")
            return {'success': False, 'error': str(e), 'success_count': 0, 'error_count': len(stock_codes)}
    
    async def _stage3_roe_calculation(self, db: Session, stock_codes: List[str], batch_id: str) -> Dict[str, Any]:
        """阶段3：ROE计算"""
        try:
            self.logger.info("=== 阶段3：开始ROE计算 ===")
            result = await calculation_engine.batch_calculate_roe(db, stock_codes)
            return result
        except Exception as e:
            self.logger.error(f"阶段3失败: {e}")
            return {'success': False, 'error': str(e), 'success_count': 0, 'error_count': len(stock_codes)}
    
    async def _stage4_magic_sort_update(self, db: Session, stock_codes: List[str], batch_id: str) -> Dict[str, Any]:
        """阶段4：神奇排序更新"""
        try:
            self.logger.info("=== 阶段4：开始神奇排序更新 ===")
            result = await sorting_manager.batch_update_magic_sort(db, stock_codes)
            return result
        except Exception as e:
            self.logger.error(f"阶段4失败: {e}")
            return {'success': False, 'error': str(e), 'success_count': 0, 'error_count': len(stock_codes)}
    
    # 保持原有接口的向后兼容性
    async def start_magic_sort_batch_update(
        self, 
        db: Session, 
        force_refresh: bool = False
    ) -> Dict[str, Any]:
        """启动神奇排序批量更新任务 - 保持原有接口"""
        result = await super().start_batch_update(db, force_refresh)
        return result


# 创建全局实例
magic_sort_batch_update_service = MagicSortBatchUpdateService()