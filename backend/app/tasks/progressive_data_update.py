"""
渐进式数据更新任务
==================

功能特性：
1. 每小时更新少量股票数据（避免触发反爬虫）
2. 随机延迟机制
3. 错误重试机制
4. 优先更新老旧数据

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import asyncio
import logging
import random
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import SessionLocal
from app.services.akshare_service import AkShareService
from app.utils.delay_strategy import delay_strategy
from app.services.monitor_service import monitor_service

logger = logging.getLogger(__name__)


class ProgressiveDataUpdateTask:
    """渐进式数据更新任务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.akshare_service = AkShareService()
        
        # 配置参数
        self.stocks_per_hour = 10  # 每小时更新10只股票
        self.max_retries = 3  # 最大重试次数
        
        # 使用延迟策略
        self.delay_strategy = delay_strategy
        
        self.logger.info("渐进式数据更新任务初始化完成")
    
    async def run_hourly_update(self) -> Dict[str, Any]:
        """执行每小时的数据更新任务"""
        self.logger.info("=" * 80)
        self.logger.info(f"开始执行渐进式数据更新任务: {datetime.now()}")
        self.logger.info("=" * 80)
        
        start_time = datetime.now()
        
        try:
            # 获取需要更新的股票列表
            stocks_to_update = await self._get_stocks_to_update()
            
            if not stocks_to_update:
                self.logger.info("没有需要更新的股票")
                return {
                    'success': True,
                    'message': '没有需要更新的股票',
                    'updated_count': 0
                }
            
            self.logger.info(f"准备更新 {len(stocks_to_update)} 只股票")
            
            # 更新股票数据
            success_count = 0
            failed_count = 0
            
            for i, stock_code in enumerate(stocks_to_update, 1):
                self.logger.info(f"[{i}/{len(stocks_to_update)}] 更新股票: {stock_code}")
                
                try:
                    # 使用延迟策略（随机延迟避免反爬虫）
                    if i < len(stocks_to_update):
                        delay = await self.delay_strategy.random_delay(
                            min_seconds=5.0,
                            max_seconds=15.0
                        )
                        self.logger.debug(f"等待 {delay:.2f} 秒...")
                    
                    # 更新股票数据（带重试机制）
                    result = await self._update_single_stock_with_retry(stock_code)
                    
                    if result['success']:
                        success_count += 1
                        self.logger.info(f"✅ {stock_code} 更新成功: {result.get('message', '')}")
                    else:
                        failed_count += 1
                        self.logger.error(f"❌ {stock_code} 更新失败: {result.get('error', '')}")
                        
                except Exception as e:
                    failed_count += 1
                    self.logger.error(f"❌ {stock_code} 更新异常: {e}")
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # 记录监控信息
            status = 'success' if failed_count == 0 else ('failed' if success_count == 0 else 'partial')
            monitor_service.record_execution(
                task_name='progressive_data_update',
                status=status,
                execution_time=execution_time,
                success_count=success_count,
                failed_count=failed_count,
                error_message=f'失败{failed_count}只' if failed_count > 0 else None
            )
            
            result = {
                'success': True,
                'total_stocks': len(stocks_to_update),
                'success_count': success_count,
                'failed_count': failed_count,
                'execution_time': execution_time,
                'message': f'更新完成: 成功{success_count}只, 失败{failed_count}只'
            }
            
            self.logger.info("=" * 80)
            self.logger.info(f"渐进式数据更新任务完成: {result['message']}")
            self.logger.info("=" * 80)
            
            return result
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # 记录失败监控信息
            monitor_service.record_execution(
                task_name='progressive_data_update',
                status='failed',
                execution_time=execution_time,
                success_count=0,
                failed_count=0,
                error_message=str(e)
            )
            
            self.logger.error(f"渐进式数据更新任务失败: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _get_stocks_to_update(self, limit: Optional[int] = None) -> List[str]:
        """获取需要更新的股票列表"""
        if limit is None:
            limit = self.stocks_per_hour
        
        db = SessionLocal()
        try:
            # 查询需要更新的股票（优先更新最久未更新的股票）
            query = text("""
                SELECT DISTINCT s.code as stock_code
                FROM stocks s
                LEFT JOIN stock_data_coverage sdc ON s.code = sdc.stock_code
                WHERE sdc.last_update_date IS NULL 
                   OR sdc.last_update_date < :update_threshold
                ORDER BY COALESCE(sdc.last_update_date, '1970-01-01'::date) ASC
                LIMIT :limit
            """)
            
            # 更新时间阈值：7天前
            update_threshold = (datetime.now() - timedelta(days=7)).date()
            
            result = db.execute(query, {
                'limit': limit,
                'update_threshold': update_threshold
            })
            
            stock_codes = [row[0] for row in result.fetchall()]
            
            self.logger.info(f"找到 {len(stock_codes)} 只需要更新的股票")
            
            return stock_codes
            
        except Exception as e:
            self.logger.error(f"获取待更新股票列表失败: {e}")
            return []
        finally:
            db.close()
    
    async def _update_single_stock_with_retry(self, stock_code: str) -> Dict[str, Any]:
        """更新单只股票的数据（带重试机制）"""
        max_retries = self.max_retries
        
        for attempt in range(max_retries):
            try:
                # 如果不是第一次尝试，使用指数退避延迟
                if attempt > 0:
                    backoff_delay = await self.delay_strategy.exponential_backoff(
                        attempt=attempt - 1,
                        base_delay=3.0,
                        max_delay=30.0,
                        multiplier=2.0,
                        jitter=True
                    )
                    self.logger.debug(f"第{attempt + 1}次尝试，退避延迟: {backoff_delay:.2f}s")
                
                self.logger.debug(f"尝试更新 {stock_code} (第{attempt + 1}次)")
                
                # 获取最近一年的数据
                end_date = datetime.now().strftime('%Y-%m-%d')
                start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
                
                # 调用AkShare获取数据
                kline_data = await self.akshare_service.get_kline_data(
                    stock_code=stock_code,
                    period='daily',
                    start_date=start_date,
                    end_date=end_date,
                    limit=6000
                )
                
                if kline_data and kline_data.get('data'):
                    # 保存到数据库
                    await self._save_kline_data(stock_code, kline_data['data'])
                    
                    # 更新数据覆盖统计
                    await self._update_coverage_stat(stock_code)
                    
                    return {
                        'success': True,
                        'message': f'成功获取并保存 {len(kline_data["data"])} 条数据',
                        'attempt': attempt + 1
                    }
                else:
                    # 如果这是最后一次尝试，返回失败
                    if attempt == max_retries - 1:
                        return {
                            'success': False,
                            'error': '未获取到数据',
                            'attempt': attempt + 1
                        }
                    # 否则继续重试
                    self.logger.warning(f"未获取到数据，准备重试...")
                    continue
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    self.logger.warning(f"第{attempt + 1}次尝试失败: {e}")
                    continue
                else:
                    return {
                        'success': False,
                        'error': f'所有重试均失败: {str(e)}',
                        'attempt': attempt + 1
                    }
        
        return {
            'success': False,
            'error': '更新失败'
        }
    
    async def _save_kline_data(self, stock_code: str, kline_data: List[Dict[str, Any]]):
        """保存K线数据到数据库"""
        db = SessionLocal()
        try:
            for item in kline_data:
                query = text("""
                    INSERT INTO stock_kline_data (
                        stock_code, period, trade_date,
                        open_price, close_price, high_price, low_price,
                        volume, turnover, data_source, import_time,
                        is_validated, data_completeness, quality_score,
                        created_at, updated_at
                    ) VALUES (
                        :stock_code, 'daily', :trade_date,
                        :open_price, :close_price, :high_price, :low_price,
                        :volume, :turnover, 'akshare', :import_time,
                        true, 100, 85,
                        :now, :now
                    )
                    ON CONFLICT (stock_code, period, trade_date)
                    DO UPDATE SET
                        open_price = EXCLUDED.open_price,
                        close_price = EXCLUDED.close_price,
                        high_price = EXCLUDED.high_price,
                        low_price = EXCLUDED.low_price,
                        volume = EXCLUDED.volume,
                        turnover = EXCLUDED.turnover,
                        updated_at = EXCLUDED.updated_at
                """)
                
                db.execute(query, {
                    'stock_code': stock_code,
                    'trade_date': item.get('trade_date') or item.get('date'),
                    'open_price': item.get('open_price', 0),
                    'close_price': item.get('close_price', 0),
                    'high_price': item.get('high_price', 0),
                    'low_price': item.get('low_price', 0),
                    'volume': item.get('volume', 0),
                    'turnover': item.get('turnover', 0),
                    'import_time': datetime.now(),
                    'now': datetime.now()
                })
            
            db.commit()
            
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    async def _update_coverage_stat(self, stock_code: str):
        """更新数据覆盖统计"""
        db = SessionLocal()
        try:
            # 计算数据覆盖率
            query = text("""
                INSERT INTO stock_data_coverage (
                    stock_code, period,
                    total_days, covered_days, coverage_rate,
                    earliest_date, latest_date, last_update_date,
                    quality_score, updated_at
                )
                SELECT 
                    stock_code,
                    period,
                    365 as total_days,
                    COUNT(DISTINCT trade_date) as covered_days,
                    COUNT(DISTINCT trade_date)::DECIMAL / 365 * 100 as coverage_rate,
                    MIN(trade_date) as earliest_date,
                    MAX(trade_date) as latest_date,
                    CURRENT_DATE as last_update_date,
                    85 as quality_score,
                    CURRENT_TIMESTAMP as updated_at
                FROM stock_kline_data
                WHERE stock_code = :stock_code 
                  AND period = 'daily'
                  AND trade_date >= CURRENT_DATE - INTERVAL '1 year'
                GROUP BY stock_code, period
                ON CONFLICT (stock_code, period)
                DO UPDATE SET
                    covered_days = EXCLUDED.covered_days,
                    coverage_rate = EXCLUDED.coverage_rate,
                    earliest_date = EXCLUDED.earliest_date,
                    latest_date = EXCLUDED.latest_date,
                    last_update_date = EXCLUDED.last_update_date,
                    updated_at = EXCLUDED.updated_at
            """)
            
            db.execute(query, {'stock_code': stock_code})
            db.commit()
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"更新数据覆盖统计失败 {stock_code}: {e}")
        finally:
            db.close()


# 创建全局实例
progressive_update_task = ProgressiveDataUpdateTask()


# 定时任务入口
async def run_progressive_update():
    """运行渐进式更新任务（供定时任务调用）"""
    result = await progressive_update_task.run_hourly_update()
    return result


# 同步包装函数（供APScheduler调用）
def run_progressive_update_sync():
    """同步版本的任务入口"""
    import asyncio
    return asyncio.run(run_progressive_update())


if __name__ == "__main__":
    # 测试运行
    result = asyncio.run(run_progressive_update())
    print(result)
