"""
K线数据检查服务
================

负责检查Magic_sort股票的K线数据完整性，并批量下载缺失数据。

主要功能：
- 批量差异查询：一次性查出所有缺失K线数据的股票
- 批量下载：调用AkShare服务下载缺失的K线数据
- 错误处理：记录失败的股票，不影响整体流程

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-10-13
"""

import logging
from typing import List, Dict, Any, Tuple
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.services.akshare_service import AkShareService
from app.core.exceptions import DataSourceError
from app.models.stock import StockKlineData

logger = logging.getLogger(__name__)


class KlineDataChecker:
    """K线数据检查服务"""
    
    def __init__(self):
        self.akshare_service = AkShareService()
        logger.info("K线数据检查服务初始化完成")
    
    async def get_missing_stocks(
        self, 
        db: Session, 
        target_date: date
    ) -> List[str]:
        """
        批量差异查询：查找缺失K线数据的股票
        
        使用LEFT JOIN一次性查出所有Magic_sort中但stock_kline_data中没有当日数据的股票
        
        Args:
            db: 数据库会话
            target_date: 目标日期
            
        Returns:
            List[str]: 缺失K线数据的股票代码列表
        """
        try:
            logger.info(f"开始检查{target_date}的K线数据完整性")
            
            # 批量差异查询SQL
            query = text("""
                SELECT ms.stock_code 
                FROM magic_sort ms
                LEFT JOIN stock_kline_data skd 
                    ON ms.stock_code = skd.stock_code 
                    AND skd.trade_date = :target_date
                    AND skd.period = 'daily'
                WHERE skd.id IS NULL
                ORDER BY ms.sequence_number
            """)
            
            result = db.execute(query, {'target_date': target_date})
            missing_stocks = [row[0] for row in result.fetchall()]
            
            logger.info(f"发现{len(missing_stocks)}只股票缺失{target_date}的K线数据")
            
            return missing_stocks
            
        except Exception as e:
            logger.error(f"查询缺失K线数据失败: {e}")
            raise DataSourceError("kline_data_checker", f"查询缺失K线数据失败: {e}")
    
    async def download_kline_batch(
        self, 
        db: Session, 
        stock_codes: List[str], 
        target_date: date
    ) -> Dict[str, Any]:
        """
        批量下载K线数据
        
        Args:
            db: 数据库会话
            stock_codes: 股票代码列表
            target_date: 目标日期
            
        Returns:
            Dict[str, Any]: 下载统计信息
                - total: 总数
                - success: 成功数
                - failed: 失败数
                - failed_stocks: 失败的股票列表
        """
        if not stock_codes:
            logger.info("没有需要下载的K线数据")
            return {
                'total': 0,
                'success': 0,
                'failed': 0,
                'failed_stocks': []
            }
        
        logger.info(f"开始下载{len(stock_codes)}只股票的K线数据")
        
        success_count = 0
        failed_count = 0
        failed_stocks = []
        
        # 计算日期范围（下载最近60天的数据，确保有足够的历史数据）
        from datetime import timedelta
        start_date = (target_date - timedelta(days=60)).strftime('%Y-%m-%d')
        end_date = target_date.strftime('%Y-%m-%d')
        
        for stock_code in stock_codes:
            try:
                logger.debug(f"下载股票{stock_code}的K线数据")
                
                # 调用AkShare服务获取K线数据
                kline_result = await self.akshare_service.get_kline_data(
                    stock_code=stock_code,
                    period='daily',
                    limit=100,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if not kline_result.get('data'):
                    logger.warning(f"股票{stock_code}没有K线数据")
                    failed_count += 1
                    failed_stocks.append(stock_code)
                    continue
                
                # 标准化并保存到数据库（显式写库，避免“成功但不落库”）
                standardized = self._standardize_kline_payload(kline_result.get('data'))
                saved = self._save_kline_data(db, stock_code, standardized)
                if saved > 0:
                    success_count += 1
                else:
                    # 无新增亦视为成功，但记录提示
                    success_count += 1
                    logger.debug(f"股票{stock_code}本次无新增记录")
                logger.debug(f"股票{stock_code}的K线数据下载成功并保存: {saved} 条")
                
            except Exception as e:
                logger.error(f"下载股票{stock_code}的K线数据失败: {e}")
                failed_count += 1
                failed_stocks.append(stock_code)
        
        result = {
            'total': len(stock_codes),
            'success': success_count,
            'failed': failed_count,
            'failed_stocks': failed_stocks
        }
        
        logger.info(f"K线数据下载完成: 成功{success_count}/{len(stock_codes)}, 失败{failed_count}")
        
        return result

    def _standardize_kline_payload(self, source_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """将AkShare返回的数据转换为内部写库字段集合。"""
        data_list: List[Dict[str, Any]] = []
        for row in source_list or []:
            trade_date = row.get('trade_date') or row.get('date')
            if not trade_date:
                continue
            try:
                trade_date_str = trade_date if isinstance(trade_date, str) else trade_date.strftime('%Y-%m-%d')
            except Exception:
                trade_date_str = str(trade_date)
            def g(r, keys, default=0):
                for k in keys:
                    if k in r and r[k] is not None:
                        return r[k]
                return default
            data_list.append({
                'trade_date': trade_date_str,
                'open_price': float(g(row, ['open_price', 'open'], 0) or 0),
                'close_price': float(g(row, ['close_price', 'close'], 0) or 0),
                'high_price': float(g(row, ['high_price', 'high'], 0) or 0),
                'low_price': float(g(row, ['low_price', 'low'], 0) or 0),
                'volume': int(float(g(row, ['volume'], 0) or 0)),
                'turnover': float(g(row, ['turnover', 'amount'], 0) or 0)
            })
        return data_list

    def _save_kline_data(self, db: Session, stock_code: str, data_list: List[Dict[str, Any]]) -> int:
        """将标准化后的数据保存到数据库（UPSERT）。"""
        saved = 0
        for item in data_list:
            existing = db.query(StockKlineData).filter(
                StockKlineData.stock_code == stock_code,
                StockKlineData.period == 'daily',
                StockKlineData.trade_date == item['trade_date']
            ).first()
            if existing:
                existing.open_price = item['open_price']
                existing.close_price = item['close_price']
                existing.high_price = item['high_price']
                existing.low_price = item['low_price']
                existing.volume = item['volume']
                existing.turnover = item['turnover']
            else:
                rec = StockKlineData(
                    stock_code=stock_code,
                    period='daily',
                    trade_date=item['trade_date'],
                    open_price=item['open_price'],
                    close_price=item['close_price'],
                    high_price=item['high_price'],
                    low_price=item['low_price'],
                    volume=item['volume'],
                    turnover=item['turnover']
                )
                db.add(rec)
            saved += 1
        if saved:
            db.commit()
        return saved
    
    async def check_and_download_if_needed(
        self, 
        db: Session, 
        target_date: date
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        检查并按需下载K线数据
        
        Args:
            db: 数据库会话
            target_date: 目标日期
            
        Returns:
            Tuple[bool, Dict[str, Any]]: (是否需要下载, 下载结果)
        """
        try:
            # 查找缺失的股票
            missing_stocks = await self.get_missing_stocks(db, target_date)
            
            if not missing_stocks:
                logger.info("所有Magic_sort股票的K线数据都已存在")
                return False, {'total': 0, 'success': 0, 'failed': 0}
            
            # 批量下载
            download_result = await self.download_kline_batch(db, missing_stocks, target_date)
            
            return True, download_result
            
        except Exception as e:
            logger.error(f"检查并下载K线数据失败: {e}")
            raise


# 全局服务实例
kline_data_checker = KlineDataChecker()

