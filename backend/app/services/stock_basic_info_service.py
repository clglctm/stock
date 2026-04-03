"""
股票基本信息批量获取服务
使用AkShare数据源获取全市场股票基本信息
"""

import akshare as ak
import logging
import asyncio
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, date
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.stock import Stock
from app.core.database import get_db
from app.services.baostock_service import BaostockService

logger = logging.getLogger(__name__)


class StockBasicInfoService:
    """股票基本信息批量获取服务类"""
    
    def __init__(self):
        self.name = "stock_basic_info_service"
        self.max_retries = 3
        self.retry_delay = 1  # 秒
        self.batch_size = 1000  # 批量处理大小
        logger.info("股票基本信息服务初始化完成")
    
    async def get_all_stocks_basic_info(self) -> Dict[str, Any]:
        """
        获取全市场股票基本信息
        
        Returns:
            Dict[str, Any]: 包含股票列表和统计信息的字典
        """
        try:
            logger.info("开始获取全市场股票基本信息")
            start_time = time.time()
            
            # 获取全市场股票列表（使用 AkShare 获取真实数据）
            all_stocks_data = await self._get_stock_list_from_akshare()
            
            # 处理股票数据
            processed_data = await self._process_stock_data(all_stocks_data)
            
            # 统计信息
            stats = {
                'total_count': len(processed_data),
                'shanghai_count': len([s for s in processed_data if s['market'] == 'SH']),
                'shenzhen_count': len([s for s in processed_data if s['market'] == 'SZ']),
                'processing_time': time.time() - start_time,
                'data_source': 'baostock',
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info(f"成功获取股票基本信息: 总计 {stats['total_count']} 只股票")
            return {
                'stocks': processed_data,
                'stats': stats
            }
            
        except Exception as e:
            logger.error(f"获取股票基本信息失败: {e}")
            raise Exception(f"股票基本信息获取失败: {str(e)}")
    
    async def _get_stock_list_from_akshare(self) -> List[Dict[str, Any]]:
        """
        从AkShare获取股票列表
        
        Returns:
            List[Dict[str, Any]]: 股票列表数据
        """
        try:
            logger.info("开始从AkShare获取股票列表")
            
            # 使用AkShare获取股票基本信息
            # ak.stock_info_a_code_name() 获取A股股票代码和名称
            stock_info_df = ak.stock_info_a_code_name()
            
            if stock_info_df.empty:
                raise Exception("AkShare返回空数据")
            
            # 转换为字典列表
            stocks_data = []
            for _, row in stock_info_df.iterrows():
                stock_data = {
                    'code': str(row['code']).strip(),
                    'name': str(row['name']).strip(),
                    'market': self._determine_market(str(row['code']).strip())
                }
                
                # 验证数据有效性
                if self._validate_stock_data(stock_data):
                    stocks_data.append(stock_data)
            
            logger.info(f"从AkShare获取到 {len(stocks_data)} 只股票")
            return stocks_data
            
        except Exception as e:
            logger.error(f"从AkShare获取股票列表失败: {e}")
            raise Exception(f"AkShare数据获取失败: {str(e)}")
    
    async def _get_stock_list_from_baostock(self) -> List[Dict[str, Any]]:
        """
        从Baostock获取股票列表
        
        Returns:
            List[Dict[str, Any]]: 股票列表数据
        """
        try:
            logger.info("开始从Baostock获取股票列表")
            
            # 创建BaostockService实例
            baostock_service = BaostockService()
            
            # 调用Baostock服务获取所有股票基本信息
            stocks_data = await baostock_service.get_all_stocks_basic_info()
            
            if not stocks_data:
                raise Exception("Baostock返回空数据")
            
            # 验证数据有效性
            validated_data = []
            for stock_data in stocks_data:
                # 使用现有的验证方法
                if self._validate_stock_data(stock_data):
                    validated_data.append(stock_data)
                else:
                    logger.warning(f"股票数据验证失败，跳过: {stock_data}")
            
            logger.info(f"从Baostock获取到 {len(validated_data)} 只有效股票")
            return validated_data
            
        except Exception as e:
            logger.error(f"从Baostock获取股票列表失败: {e}")
            raise Exception(f"Baostock数据获取失败: {str(e)}")
    
    def _determine_market(self, stock_code: str) -> str:
        """
        根据股票代码确定所属市场
        
        Args:
            stock_code: 股票代码
            
        Returns:
            str: 市场代码 ('SH' 或 'SZ')
        """
        # 上海证券交易所
        if stock_code.startswith(('600', '601', '603', '605', '688', '689')):
            return 'SH'
        # 深圳证券交易所
        elif stock_code.startswith(('000', '001', '002', '003', '300', '301')):
            return 'SZ'
        else:
            # 默认根据代码长度判断
            if len(stock_code) == 6:
                return 'SH' if stock_code[0] in '6' else 'SZ'
            return 'SH'  # 默认上海
    
    def _validate_stock_data(self, stock_data: Dict[str, Any]) -> bool:
        """
        验证股票数据有效性

        Args:
            stock_data: 股票数据

        Returns:
            bool: 数据是否有效
        """
        # 检查必要字段
        if not stock_data.get('code') or not stock_data.get('name'):
            return False

        # 检查股票代码格式
        code = stock_data['code']
        if not (code.isdigit() and len(code) == 6):
            return False

        # 检查股票名称
        name = stock_data['name']
        if len(name.strip()) < 2:
            return False

        # 过滤非 A 股（排除北交所、B 股等）
        # A 股代码规则：
        # 上海：600, 601, 603, 605, 688, 689 开头
        # 深圳：000, 001, 002, 003, 300, 301 开头
        if not (code.startswith(('600', '601', '603', '605', '688', '689')) or
                code.startswith(('000', '001', '002', '003', '300', '301'))):
            return False

        return True
    
    async def _process_stock_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        处理股票数据，添加额外信息
        
        Args:
            raw_data: 原始股票数据
            
        Returns:
            List[Dict[str, Any]]: 处理后的股票数据
        """
        try:
            logger.info(f"开始处理 {len(raw_data)} 条股票数据")
            
            processed_data = []
            current_time = datetime.now()
            
            # 批量获取行业信息以提高性能
            industry_info = await self._batch_get_industry_info([stock['code'] for stock in raw_data])
            
            for stock in raw_data:
                # 添加额外字段
                processed_stock = {
                    'code': stock['code'],
                    'name': stock['name'],
                    'market': stock['market'],
                    'industry': industry_info.get(stock['code'], '未知'),
                    'created_at': current_time,
                    'updated_at': current_time
                }
                
                processed_data.append(processed_stock)
            
            logger.info(f"股票数据处理完成: {len(processed_data)} 条")
            return processed_data
            
        except Exception as e:
            logger.error(f"处理股票数据失败: {e}")
            raise Exception(f"股票数据处理失败: {str(e)}")
    
    async def _batch_get_industry_info(self, stock_codes: List[str]) -> Dict[str, str]:
        """
        批量获取股票行业信息
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, str]: 股票代码到行业名称的映射
        """
        industry_info = {}
        
        try:
            logger.info(f"开始批量获取 {len(stock_codes)} 只股票的行业信息")
            
            # 为了性能考虑，先尝试使用AkShare的行业分类API
            try:
                # 获取行业分类数据
                industry_data = ak.stock_board_industry_name_em()
                if not industry_data.empty:
                    # 构建行业映射（这里需要根据实际API返回格式调整）
                    logger.info("使用行业分类API获取行业信息")
                    # 暂时返回空字典，后续可以根据实际API格式完善
                    pass
            except Exception as e:
                logger.warning(f"行业分类API获取失败: {e}")
            
            # 如果行业分类API失败，则跳过行业信息获取以提高性能
            # 在实际应用中，可以考虑：
            # 1. 使用缓存存储行业信息
            # 2. 分批获取行业信息
            # 3. 使用异步并发获取
            
            logger.info("为性能考虑，跳过详细行业信息获取，使用默认值")
            
            # 为所有股票设置默认行业
            for code in stock_codes:
                # 根据股票代码前缀判断大概行业
                if code.startswith(('600', '601', '603', '605')):
                    industry_info[code] = '主板'
                elif code.startswith('688'):
                    industry_info[code] = '科创板'
                elif code.startswith(('000', '001', '002')):
                    industry_info[code] = '主板'
                elif code.startswith('003'):
                    industry_info[code] = '主板'
                elif code.startswith(('300', '301')):
                    industry_info[code] = '创业板'
                else:
                    industry_info[code] = '未知'
            
            logger.info(f"批量行业信息获取完成: {len(industry_info)} 只股票")
            return industry_info
            
        except Exception as e:
            logger.error(f"批量获取行业信息失败: {e}")
            # 返回默认行业信息
            return {code: '未知' for code in stock_codes}
    
    async def _get_stock_industry(self, stock_code: str) -> Optional[str]:
        """
        获取股票所属行业（已弃用，请使用批量方法）
        
        Args:
            stock_code: 股票代码
            
        Returns:
            Optional[str]: 行业名称
        """
        try:
            # 使用AkShare获取股票行业信息
            stock_individual_info = ak.stock_individual_info_em(symbol=stock_code)
            
            if not stock_individual_info.empty:
                # 查找行业信息
                for _, row in stock_individual_info.iterrows():
                    if row['item'] == '行业':
                        return str(row['value']).strip()
            
            return None
            
        except Exception as e:
            logger.warning(f"获取股票 {stock_code} 行业信息失败: {e}")
            return None
    
    async def save_to_database(self, db: Session, stocks_data: List[Dict[str, Any]], task_id: str = None) -> Dict[str, Any]:
        """
        批量保存股票数据到数据库
        
        Args:
            db: 数据库会话
            stocks_data: 股票数据列表
            task_id: 任务ID（用于进度跟踪）
            
        Returns:
            Dict[str, Any]: 保存结果统计
        """
        try:
            logger.info(f"开始批量保存 {len(stocks_data)} 条股票数据到数据库")
            start_time = time.time()
            
            # 统计信息
            stats = {
                'total': len(stocks_data),
                'inserted': 0,
                'updated': 0,
                'errors': 0,
                'error_details': []
            }
            
            # 计算批次数量
            total_batches = (len(stocks_data) + self.batch_size - 1) // self.batch_size
            
            # 批量处理
            batch_count = 0
            for i in range(0, len(stocks_data), self.batch_size):
                batch = stocks_data[i:i + self.batch_size]
                batch_count += 1
                
                logger.info(f"处理第 {batch_count}/{total_batches} 批数据: {len(batch)} 条")
                
                try:
                    # 使用UPSERT操作
                    batch_stats = await self._upsert_batch(db, batch)
                    
                    stats['inserted'] += batch_stats['inserted']
                    stats['updated'] += batch_stats['updated']
                    stats['errors'] += batch_stats['errors']
                    stats['error_details'].extend(batch_stats['error_details'])
                    
                    # 每处理一批就提交一次，避免内存占用过大
                    db.commit()
                    logger.debug(f"第 {batch_count} 批数据已提交到数据库")
                    
                    # 更新任务进度（如果有任务ID）
                    if task_id:
                        await self._update_task_progress(task_id, batch_count, total_batches, stats)
                    
                except Exception as e:
                    logger.error(f"第 {batch_count} 批数据处理失败: {e}")
                    db.rollback()  # 回滚当前批次
                    stats['errors'] += len(batch)
                    stats['error_details'].append(f"批次 {batch_count}: {str(e)}")
                    
                    # 继续处理下一批，不中断整个流程
                    continue
            
            stats['processing_time'] = time.time() - start_time
            logger.info(f"批量保存完成: 插入 {stats['inserted']} 条, 更新 {stats['updated']} 条, 错误 {stats['errors']} 条")
            
            return stats
            
        except Exception as e:
            db.rollback()
            logger.error(f"批量保存失败: {e}")
            raise Exception(f"数据库保存失败: {str(e)}")
    
    async def _update_task_progress(self, task_id: str, current_batch: int, total_batches: int, stats: Dict[str, Any]):
        """
        更新任务进度
        
        Args:
            task_id: 任务ID
            current_batch: 当前批次
            total_batches: 总批次
            stats: 统计信息
        """
        try:
            # 导入任务状态存储
            from app.api.v1.stock_basic_info import task_status
            
            if task_id in task_status:
                percentage = int((current_batch / total_batches) * 100)
                task_status[task_id].update({
                    'processed': stats['inserted'] + stats['updated'] + stats['errors'],
                    'success': stats['inserted'] + stats['updated'],
                    'errors': stats['errors'],
                    'percentage': percentage,
                    'message': f'正在保存到数据库... ({current_batch}/{total_batches} 批, {percentage}%)'
                })
                
        except Exception as e:
            logger.debug(f"更新任务进度失败: {e}")
    
    async def _upsert_batch(self, db: Session, batch: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量UPSERT操作
        
        Args:
            db: 数据库会话
            batch: 批次数据
            
        Returns:
            Dict[str, Any]: 批次处理结果
        """
        stats = {
            'inserted': 0,
            'updated': 0,
            'errors': 0,
            'error_details': []
        }
        
        for stock_data in batch:
            try:
                # 查找现有记录
                existing_stock = db.query(Stock).filter(Stock.code == stock_data['code']).first()
                
                if existing_stock:
                    # 更新现有记录
                    existing_stock.name = stock_data['name']
                    existing_stock.market = stock_data['market']
                    existing_stock.industry = stock_data['industry']
                    existing_stock.updated_at = stock_data['updated_at']
                    stats['updated'] += 1
                else:
                    # 插入新记录
                    new_stock = Stock(
                        code=stock_data['code'],
                        name=stock_data['name'],
                        market=stock_data['market'],
                        industry=stock_data['industry'],
                        created_at=stock_data['created_at'],
                        updated_at=stock_data['updated_at']
                    )
                    db.add(new_stock)
                    stats['inserted'] += 1
                    
            except Exception as e:
                stats['errors'] += 1
                stats['error_details'].append(f"股票 {stock_data['code']}: {str(e)}")
                logger.warning(f"处理股票 {stock_data['code']} 失败: {e}")
        
        return stats
    
    async def get_stock_count(self, db: Session) -> int:
        """
        获取数据库中股票总数
        
        Args:
            db: 数据库会话
            
        Returns:
            int: 股票总数
        """
        try:
            count = db.query(Stock).count()
            return count
        except Exception as e:
            logger.error(f"获取股票总数失败: {e}")
            return 0
    
    async def get_last_update_time(self, db: Session) -> Optional[datetime]:
        """
        获取最后更新时间
        
        Args:
            db: 数据库会话
            
        Returns:
            Optional[datetime]: 最后更新时间
        """
        try:
            latest_stock = db.query(Stock).order_by(Stock.updated_at.desc()).first()
            return latest_stock.updated_at if latest_stock else None
        except Exception as e:
            logger.error(f"获取最后更新时间失败: {e}")
            return None
