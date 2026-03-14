"""
神奇排序批量更新服务
==================

实现阶段4：神奇排序表批量更新
- 批量读取ROC和ROE表的排序值
- 批量计算神奇得分（ROC排序值 + ROE排序值）
- 批量更新magic_sort表并重新排序

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text, asc

from app.models.financial import ROC, ROE, MagicSort
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


class BatchMagicSortService:
    """神奇排序批量更新服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("神奇排序批量更新服务初始化完成")
    
    async def batch_update_magic_sort_table(self, db: Session, task_id: str, 
                                          stock_codes: List[str]) -> Dict[str, Any]:
        """
        批量更新神奇排序表
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, Any]: 批量更新结果
        """
        try:
            self.logger.info(f"开始批量更新神奇排序表，股票数量: {len(stock_codes)}")
            
            total_stocks = len(stock_codes)
            success_count = 0
            error_count = 0
            failed_stocks = []
            
            # 分批处理神奇排序计算
            batch_size = 50  # 每批处理50个股票
            processed_count = 0
            
            for i in range(0, total_stocks, batch_size):
                batch_codes = stock_codes[i:i + batch_size]
                batch_num = i // batch_size + 1
                total_batches = (total_stocks + batch_size - 1) // batch_size
                
                self.logger.info(f"处理第 {batch_num}/{total_batches} 批神奇排序计算，数量: {len(batch_codes)}")
                
                # 处理当前批次的神奇排序计算
                batch_results = await self._process_magic_sort_calculation_batch(
                    db, task_id, batch_codes
                )
                
                # 统计结果
                success_count += batch_results['success_count']
                error_count += batch_results['error_count']
                failed_stocks.extend(batch_results['failed_stocks'])
                processed_count += len(batch_codes)
                
                # 更新进度
                progress_percentage = (processed_count / total_stocks) * 100
                self.logger.info(f"神奇排序计算进度: {progress_percentage:.1f}% ({processed_count}/{total_stocks})")
                
                # 更新四阶段进度跟踪器
                from app.services.batch_processing.four_stage_progress_tracker import four_stage_progress_tracker
                four_stage_progress_tracker.update_stage_progress(
                    db, task_id, 'magic_sort_update',
                    progress_percentage=progress_percentage,
                    processed_stocks=processed_count,
                    success_count=success_count,
                    error_count=error_count
                )
            
            # 批量重新排序神奇排序表
            self.logger.info("开始重新排序神奇排序表")
            sort_result = await self._batch_resort_magic_sort_table(db)
            
            if not sort_result['success']:
                self.logger.error(f"神奇排序表排序失败: {sort_result['error']}")
            
            # 生成最终结果
            result = {
                'success': True,
                'stage': 'magic_sort_update',
                'total_stocks': total_stocks,
                'processed_stocks': processed_count,
                'success_count': success_count,
                'error_count': error_count,
                'failed_stocks': failed_stocks,
                'success_rate': (success_count / total_stocks * 100) if total_stocks > 0 else 0,
                'sort_success': sort_result['success'],
                'message': f'神奇排序表批量更新完成，成功: {success_count}, 失败: {error_count}'
            }
            
            self.logger.info(f"神奇排序表批量更新完成: {result['message']}")
            return result
            
        except Exception as e:
            error_msg = self._generate_detailed_error_message("神奇排序表批量更新", e)
            self.logger.error(error_msg)
            return {
                'success': False,
                'stage': 'magic_sort_update',
                'error': error_msg,
                'total_stocks': len(stock_codes),
                'processed_stocks': 0,
                'success_count': 0,
                'error_count': len(stock_codes),
                'failed_stocks': [{'stock_code': code, 'reason': error_msg} for code in stock_codes]
            }
    
    async def _process_magic_sort_calculation_batch(self, db: Session, task_id: str, 
                                                  batch_codes: List[str]) -> Dict[str, Any]:
        """
        处理一批神奇排序计算
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            batch_codes: 当前批次的股票代码列表
            
        Returns:
            Dict[str, Any]: 批次处理结果
        """
        success_count = 0
        error_count = 0
        failed_stocks = []
        
        # 批量获取ROC和ROE记录
        roc_records = db.query(ROC).filter(ROC.stock_code.in_(batch_codes)).all()
        roe_records = db.query(ROE).filter(ROE.stock_code.in_(batch_codes)).all()
        
        # 创建映射表
        roc_map = {record.stock_code: record for record in roc_records}
        roe_map = {record.stock_code: record for record in roe_records}
        
        # 处理每个股票
        for stock_code in batch_codes:
            try:
                roc_record = roc_map.get(stock_code)
                roe_record = roe_map.get(stock_code)
                
                # 检查是否至少有ROC或ROE记录
                if not roc_record and not roe_record:
                    error_count += 1
                    failed_stocks.append({
                        'stock_code': stock_code,
                        'reason': 'ROC和ROE记录都不存在'
                    })
                    self.logger.warning(f"股票 {stock_code} 的ROC和ROE记录都不存在，跳过神奇排序计算")
                    continue
                
                # 计算神奇得分（ROC排序值 + ROE排序值）
                roc_rank = roc_record.sequence_number if roc_record else 0
                roe_rank = roe_record.sequence_number if roe_record else 0
                magic_score = roc_rank + roe_rank
                
                # 获取股票名称
                stock_name = (roc_record.stock_name if roc_record 
                            else roe_record.stock_name if roe_record 
                            else f'股票{stock_code}')
                
                # 更新或创建神奇排序记录
                magic_sort_record = db.query(MagicSort).filter(
                    MagicSort.stock_code == stock_code
                ).first()
                
                if magic_sort_record:
                    # 更新现有记录
                    magic_sort_record.roc_rank = roc_rank
                    magic_sort_record.roe_rank = roe_rank
                    magic_sort_record.magic_score = magic_score
                    magic_sort_record.updated_at = datetime.now()
                    self.logger.debug(f"更新股票 {stock_code} 的神奇排序记录")
                else:
                    # 创建新记录
                    magic_sort_record = MagicSort(
                        stock_code=stock_code,
                        stock_name=stock_name,
                        roc_rank=roc_rank,
                        roe_rank=roe_rank,
                        magic_score=magic_score,
                        sequence_number=0,  # 稍后排序时更新
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    db.add(magic_sort_record)
                    self.logger.debug(f"创建股票 {stock_code} 的神奇排序记录")
                
                success_count += 1
                
            except Exception as e:
                error_count += 1
                failed_stocks.append({
                    'stock_code': stock_code,
                    'reason': str(e)
                })
                self.logger.error(f"股票 {stock_code} 神奇排序计算失败: {str(e)}")
        
        # 提交当前批次的所有更改
        try:
            db.commit()
        except Exception as e:
            db.rollback()
            self.logger.error(f"批次提交失败: {str(e)}")
            # 重新计算失败数量
            error_count = len(batch_codes)
            success_count = 0
            failed_stocks = [{'stock_code': code, 'reason': '批次提交失败'} for code in batch_codes]
        
        return {
            'success_count': success_count,
            'error_count': error_count,
            'failed_stocks': failed_stocks
        }
    
    async def _batch_resort_magic_sort_table(self, db: Session) -> Dict[str, Any]:
        """
        批量重新排序神奇排序表
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 排序结果
        """
        try:
            # 获取所有神奇排序记录，按神奇得分升序排列（得分越小排名越靠前）
            magic_sort_records = db.query(MagicSort).order_by(asc(MagicSort.magic_score)).all()
            
            if not magic_sort_records:
                return {
                    'success': True,
                    'message': '神奇排序表为空，无需排序',
                    'total_records': 0
                }
            
            # 批量更新序号
            update_data = []
            for index, record in enumerate(magic_sort_records):
                update_data.append({
                    'stock_code': record.stock_code,
                    'sequence_number': index + 1,
                    'updated_at': datetime.now()
                })
            
            # 执行批量更新
            if update_data:
                db.bulk_update_mappings(MagicSort, update_data)
                db.commit()
            
            self.logger.info(f"神奇排序表排序完成，共 {len(magic_sort_records)} 条记录")
            
            return {
                'success': True,
                'message': '神奇排序表排序完成',
                'total_records': len(magic_sort_records)
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"神奇排序表排序失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg
            }
    
    def get_magic_sort_ranking(self, db: Session, stock_code: str) -> Optional[int]:
        """
        获取股票在神奇排序表中的排名
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            
        Returns:
            Optional[int]: 排名（从1开始），如果不存在返回None
        """
        try:
            magic_sort_record = db.query(MagicSort).filter(
                MagicSort.stock_code == stock_code
            ).first()
            return magic_sort_record.sequence_number if magic_sort_record else None
        except Exception as e:
            self.logger.error(f"获取股票 {stock_code} 神奇排序排名失败: {str(e)}")
            return None
    
    def get_top_magic_sort_stocks(self, db: Session, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取神奇排序前N名股票
        
        Args:
            db: 数据库会话
            limit: 返回数量限制
            
        Returns:
            List[Dict[str, Any]]: 前N名股票信息
        """
        try:
            top_stocks = db.query(MagicSort).order_by(asc(MagicSort.magic_score)).limit(limit).all()
            
            result = []
            for stock in top_stocks:
                result.append({
                    'stock_code': stock.stock_code,
                    'stock_name': stock.stock_name,
                    'roc_rank': stock.roc_rank,
                    'roe_rank': stock.roe_rank,
                    'magic_score': stock.magic_score,
                    'sequence_number': stock.sequence_number
                })
            
            return result
            
        except Exception as e:
            self.logger.error(f"获取神奇排序前{limit}名股票失败: {str(e)}")
            return []


    def _generate_detailed_error_message(self, operation: str, error: Exception) -> str:
        """
        生成详细的错误信息
        
        Args:
            operation: 操作名称
            error: 异常对象
            
        Returns:
            str: 详细的错误信息
        """
        error_str = str(error).lower()
        
        # 根据错误类型生成具体的错误信息
        if 'calculation' in error_str or '计算' in error_str:
            return f"神奇排序计算失败，ROC/ROE数据不完整"
        
        elif 'database' in error_str or '数据库' in error_str:
            return f"数据库操作失败，无法更新神奇排序表"
        
        elif 'missing' in error_str or '缺失' in error_str:
            return f"缺少ROC或ROE数据，无法计算神奇得分"
        
        elif 'invalid' in error_str or '无效' in error_str:
            return f"ROC/ROE数据无效，无法进行神奇排序计算"
        
        elif 'connection' in error_str or '连接' in error_str:
            return f"数据库连接失败，无法访问神奇排序表"
        
        elif 'permission' in error_str or '权限' in error_str:
            return f"权限不足，无法更新神奇排序表"
        
        elif 'timeout' in error_str or '超时' in error_str:
            return f"操作超时，神奇排序计算未完成"
        
        else:
            # 对于未知错误，返回原始错误信息
            return f"{operation}时发生未知错误: {str(error)}"


# 创建全局服务实例
batch_magic_sort_service = BatchMagicSortService()
