"""
ROE批量计算服务
==============

实现阶段3：ROE表批量更新
- 从stockdatadetail表批量读取数据
- 批量计算ROE值
- 批量更新ROE表并重新排序

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text, desc

from app.services.calculation_engine import calculation_engine, CalculationResult
from app.models.financial import StockDataDetail, ROE
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


class BatchROECalculationService:
    """ROE批量计算服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("ROE批量计算服务初始化完成")
    
    async def batch_update_roe_table(self, db: Session, task_id: str, 
                                   stock_codes: List[str]) -> Dict[str, Any]:
        """
        批量更新ROE表
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, Any]: 批量更新结果
        """
        try:
            self.logger.info(f"开始批量更新ROE表，股票数量: {len(stock_codes)}")
            
            total_stocks = len(stock_codes)
            success_count = 0
            error_count = 0
            failed_stocks = []
            
            # 分批处理ROE计算
            batch_size = 20  # 每批处理20个股票
            processed_count = 0
            
            for i in range(0, total_stocks, batch_size):
                batch_codes = stock_codes[i:i + batch_size]
                batch_num = i // batch_size + 1
                total_batches = (total_stocks + batch_size - 1) // batch_size
                
                self.logger.info(f"处理第 {batch_num}/{total_batches} 批ROE计算，数量: {len(batch_codes)}")
                
                # 处理当前批次的ROE计算
                batch_results = await self._process_roe_calculation_batch(
                    db, task_id, batch_codes
                )
                
                # 统计结果
                success_count += batch_results['success_count']
                error_count += batch_results['error_count']
                failed_stocks.extend(batch_results['failed_stocks'])
                processed_count += len(batch_codes)
                
                # 更新进度
                progress_percentage = (processed_count / total_stocks) * 100
                self.logger.info(f"ROE计算进度: {progress_percentage:.1f}% ({processed_count}/{total_stocks})")
                
                # 更新四阶段进度跟踪器
                from app.services.batch_processing.four_stage_progress_tracker import four_stage_progress_tracker
                four_stage_progress_tracker.update_stage_progress(
                    db, task_id, 'roe_table_update',
                    progress_percentage=progress_percentage,
                    processed_stocks=processed_count,
                    success_count=success_count,
                    error_count=error_count
                )
            
            # 批量重新排序ROE表
            self.logger.info("开始重新排序ROE表")
            sort_result = await self._batch_resort_roe_table(db)
            
            if not sort_result['success']:
                self.logger.error(f"ROE表排序失败: {sort_result['error']}")
            
            # 生成最终结果
            result = {
                'success': True,
                'stage': 'roe_table_update',
                'total_stocks': total_stocks,
                'processed_stocks': processed_count,
                'success_count': success_count,
                'error_count': error_count,
                'failed_stocks': failed_stocks,
                'success_rate': (success_count / total_stocks * 100) if total_stocks > 0 else 0,
                'sort_success': sort_result['success'],
                'message': f'ROE表批量更新完成，成功: {success_count}, 失败: {error_count}'
            }
            
            self.logger.info(f"ROE表批量更新完成: {result['message']}")
            return result
            
        except Exception as e:
            error_msg = self._generate_detailed_error_message("ROE表批量更新", e)
            self.logger.error(error_msg)
            return {
                'success': False,
                'stage': 'roe_table_update',
                'error': error_msg,
                'total_stocks': len(stock_codes),
                'processed_stocks': 0,
                'success_count': 0,
                'error_count': len(stock_codes),
                'failed_stocks': [{'stock_code': code, 'reason': error_msg} for code in stock_codes]
            }
    
    async def _process_roe_calculation_batch(self, db: Session, task_id: str, 
                                           batch_codes: List[str]) -> Dict[str, Any]:
        """
        处理一批ROE计算
        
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
        
        # 批量获取股票数据
        stock_data_records = db.query(StockDataDetail).filter(
            StockDataDetail.stock_code.in_(batch_codes)
        ).all()
        
        stock_data_map = {record.stock_code: record for record in stock_data_records}
        
        # 创建并发任务
        tasks = []
        for stock_code in batch_codes:
            if stock_code in stock_data_map:
                task = self._process_single_roe_calculation(
                    db, task_id, stock_code, stock_data_map[stock_code]
                )
                tasks.append(task)
            else:
                # 股票数据不存在
                error_count += 1
                failed_stocks.append({
                    'stock_code': stock_code,
                    'reason': '股票数据不存在'
                })
                self.logger.warning(f"股票 {stock_code} 的数据不存在，跳过ROE计算")
        
        if tasks:
            # 并发执行所有任务
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    error_count += 1
                    failed_stocks.append({
                        'stock_code': batch_codes[i],
                        'reason': str(result)
                    })
                    self.logger.error(f"股票 {batch_codes[i]} ROE计算失败: {str(result)}")
                elif result['success']:
                    success_count += 1
                    self.logger.debug(f"股票 {batch_codes[i]} ROE计算成功")
                else:
                    error_count += 1
                    failed_stocks.append({
                        'stock_code': batch_codes[i],
                        'reason': result.get('error', '未知错误')
                    })
                    self.logger.error(f"股票 {batch_codes[i]} ROE计算失败: {result.get('error', '未知错误')}")
        
        return {
            'success_count': success_count,
            'error_count': error_count,
            'failed_stocks': failed_stocks
        }
    
    async def _process_single_roe_calculation(self, db: Session, task_id: str, 
                                            stock_code: str, 
                                            stock_data: StockDataDetail) -> Dict[str, Any]:
        """
        处理单个股票ROE计算
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stock_code: 股票代码
            stock_data: 股票数据记录
            
        Returns:
            Dict[str, Any]: 处理结果
        """
        try:
            # 计算ROE值
            calc_result = calculation_engine.calculate_roe(stock_data)
            
            if not calc_result['valid']:
                return {
                    'success': False,
                    'stock_code': stock_code,
                    'error': f'ROE计算无效: {calc_result.get("error", "未知错误")}'
                }
            
            # 从stocks表获取正确的股票名称
            from app.models.stock import Stock
            stock_info = db.query(Stock).filter(Stock.code == stock_code).first()
            correct_stock_name = stock_info.name if stock_info else stock_data.stock_name
            if not stock_info:
                self.logger.warning(f"股票 {stock_code} 在stocks表中不存在，使用备选名称: {stock_data.stock_name}")
            
            # 更新或创建ROE记录
            roe_record = db.query(ROE).filter(ROE.stock_code == stock_code).first()
            
            if roe_record:
                # 更新现有记录
                roe_record.stock_name = correct_stock_name  # 使用正确的股票名称
                roe_record.roe_value = calc_result['value']
                roe_record.updated_at = datetime.now()
                self.logger.debug(f"更新股票 {stock_code} 的ROE记录")
            else:
                # 创建新记录
                roe_record = ROE(
                    stock_code=stock_code,
                    stock_name=correct_stock_name,
                    roe_value=calc_result['value'],
                    sequence_number=0,  # 稍后排序时更新
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
                db.add(roe_record)
                self.logger.debug(f"创建股票 {stock_code} 的ROE记录")
            
            # 提交到数据库
            db.commit()
            
            return {
                'success': True,
                'stock_code': stock_code,
                'roe_value': calc_result['value'],
                'message': 'ROE计算成功'
            }
            
        except Exception as e:
            db.rollback()
            return {
                'success': False,
                'stock_code': stock_code,
                'error': str(e)
            }
    
    async def _batch_resort_roe_table(self, db: Session) -> Dict[str, Any]:
        """
        批量重新排序ROE表
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 排序结果
        """
        try:
            # 获取所有ROE记录，按ROE值降序排列
            roe_records = db.query(ROE).order_by(desc(ROE.roe_value)).all()
            
            if not roe_records:
                return {
                    'success': True,
                    'message': 'ROE表为空，无需排序',
                    'total_records': 0
                }
            
            # 批量更新序号
            update_data = []
            for index, record in enumerate(roe_records):
                update_data.append({
                    'stock_code': record.stock_code,
                    'sequence_number': index + 1,
                    'updated_at': datetime.now()
                })
            
            # 执行批量更新
            if update_data:
                db.bulk_update_mappings(ROE, update_data)
                db.commit()
            
            self.logger.info(f"ROE表排序完成，共 {len(roe_records)} 条记录")
            
            return {
                'success': True,
                'message': 'ROE表排序完成',
                'total_records': len(roe_records)
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"ROE表排序失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg
            }
    
    def get_roe_ranking(self, db: Session, stock_code: str) -> Optional[int]:
        """
        获取股票在ROE表中的排名
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            
        Returns:
            Optional[int]: 排名（从1开始），如果不存在返回None
        """
        try:
            roe_record = db.query(ROE).filter(ROE.stock_code == stock_code).first()
            return roe_record.sequence_number if roe_record else None
        except Exception as e:
            self.logger.error(f"获取股票 {stock_code} ROE排名失败: {str(e)}")
            return None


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
            return f"ROE计算失败，财务数据不完整或无效"
        
        elif 'database' in error_str or '数据库' in error_str:
            return f"数据库操作失败，无法更新ROE表"
        
        elif 'missing' in error_str or '缺失' in error_str:
            return f"缺少必要的财务数据字段，无法计算ROE值"
        
        elif 'invalid' in error_str or '无效' in error_str:
            return f"财务数据无效，无法进行ROE计算"
        
        elif 'connection' in error_str or '连接' in error_str:
            return f"数据库连接失败，无法访问ROE表"
        
        elif 'permission' in error_str or '权限' in error_str:
            return f"权限不足，无法更新ROE表"
        
        elif 'timeout' in error_str or '超时' in error_str:
            return f"操作超时，ROE计算未完成"
        
        else:
            # 对于未知错误，返回原始错误信息
            return f"{operation}时发生未知错误: {str(error)}"


# 创建全局服务实例
batch_roe_calculation_service = BatchROECalculationService()
