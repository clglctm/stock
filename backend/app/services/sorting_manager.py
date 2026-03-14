"""
动态排序和序号更新系统
====================

实现用户要求的完整排序逻辑：
1. ROC表按有形资本回报率降序排列，更新序号
2. ROE表按企业收益率降序排列，更新序号
3. MagicSort表按神奇得分升序排列，更新序号
4. 神奇得分 = ROC序号 + ROE序号

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text, desc, asc
from app.models.financial import ROC, ROE, MagicSort
from app.services.calculation_engine import calculation_engine, CalculationResult
from app.services.error_handler import magic_sort_error_handler, ErrorContext
from app.services.user_feedback import magic_sort_feedback_service

logger = logging.getLogger(__name__)


class SortingManager:
    """排序管理器 - 处理动态排序和序号更新"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("排序管理器初始化完成")
    
    def update_roc_rankings(self, db: Session) -> Dict[str, Any]:
        """
        更新ROC表排序 - 按有形资本回报率降序排列
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 更新结果统计
        """
        try:
            self.logger.info("开始更新ROC表排序")
            
            # 获取所有ROC记录，按roc_value降序排列
            roc_records = db.query(ROC).order_by(desc(ROC.roc_value)).all()
            
            if not roc_records:
                self.logger.warning("ROC表中没有数据")
                return {
                    'success': True,
                    'updated_count': 0,
                    'message': 'ROC表中没有数据'
                }
            
            # 更新序号
            updated_count = 0
            for index, record in enumerate(roc_records, 1):
                if record.sequence_number != index:
                    record.sequence_number = index
                    updated_count += 1
            
            # 提交更改
            db.commit()
            
            self.logger.info(f"ROC表排序更新完成，共更新 {updated_count} 条记录")
            
            return {
                'success': True,
                'updated_count': updated_count,
                'total_records': len(roc_records),
                'message': f'ROC表排序更新完成，共更新 {updated_count} 条记录'
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"ROC表排序更新失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'updated_count': 0
            }
    
    def update_roe_rankings(self, db: Session) -> Dict[str, Any]:
        """
        更新ROE表排序 - 按企业收益率降序排列
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 更新结果统计
        """
        try:
            self.logger.info("开始更新ROE表排序")
            
            # 获取所有ROE记录，按roe_value降序排列
            roe_records = db.query(ROE).order_by(desc(ROE.roe_value)).all()
            
            if not roe_records:
                self.logger.warning("ROE表中没有数据")
                return {
                    'success': True,
                    'updated_count': 0,
                    'message': 'ROE表中没有数据'
                }
            
            # 更新序号
            updated_count = 0
            for index, record in enumerate(roe_records, 1):
                if record.sequence_number != index:
                    record.sequence_number = index
                    updated_count += 1
            
            # 提交更改
            db.commit()
            
            self.logger.info(f"ROE表排序更新完成，共更新 {updated_count} 条记录")
            
            return {
                'success': True,
                'updated_count': updated_count,
                'total_records': len(roe_records),
                'message': f'ROE表排序更新完成，共更新 {updated_count} 条记录'
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"ROE表排序更新失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'updated_count': 0
            }
    
    def update_magic_sort_rankings(self, db: Session) -> Dict[str, Any]:
        """
        更新MagicSort表排序 - 按神奇得分升序排列
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 更新结果统计
        """
        try:
            self.logger.info("开始更新MagicSort表排序")
            
            # 获取所有MagicSort记录，按magic_score升序排列
            magic_records = db.query(MagicSort).order_by(asc(MagicSort.magic_score)).all()
            
            if not magic_records:
                self.logger.warning("MagicSort表中没有数据")
                return {
                    'success': True,
                    'updated_count': 0,
                    'message': 'MagicSort表中没有数据'
                }
            
            # 更新序号
            updated_count = 0
            for index, record in enumerate(magic_records, 1):
                if record.sequence_number != index:
                    record.sequence_number = index
                    updated_count += 1
            
            # 提交更改
            db.commit()
            
            self.logger.info(f"MagicSort表排序更新完成，共更新 {updated_count} 条记录")
            
            return {
                'success': True,
                'updated_count': updated_count,
                'total_records': len(magic_records),
                'message': f'MagicSort表排序更新完成，共更新 {updated_count} 条记录'
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"MagicSort表排序更新失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'updated_count': 0
            }
    
    def add_stock_to_roc(self, db: Session, stock_code: str, stock_name: str, roc_value: float) -> Dict[str, Any]:
        """
        添加股票到ROC表
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            stock_name: 股票名称
            roc_value: ROC值
            
        Returns:
            Dict[str, Any]: 操作结果
        """
        try:
            # 检查是否已存在
            existing_record = db.query(ROC).filter(ROC.stock_code == stock_code).first()
            
            if existing_record:
                # 更新现有记录
                existing_record.stock_name = stock_name
                existing_record.roc_value = roc_value
                self.logger.info(f"更新ROC记录: {stock_code}")
            else:
                # 创建新记录
                new_record = ROC(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    roc_value=roc_value,
                    sequence_number=0  # 临时序号，稍后会重新排序
                )
                db.add(new_record)
                self.logger.info(f"新增ROC记录: {stock_code}")
            
            db.commit()
            
            return {
                'success': True,
                'action': 'updated' if existing_record else 'created',
                'stock_code': stock_code,
                'roc_value': roc_value
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"添加股票到ROC表失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg
            }
    
    def add_stock_to_roe(self, db: Session, stock_code: str, stock_name: str, roe_value: float) -> Dict[str, Any]:
        """
        添加股票到ROE表
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            stock_name: 股票名称
            roe_value: ROE值
            
        Returns:
            Dict[str, Any]: 操作结果
        """
        try:
            # 检查是否已存在
            existing_record = db.query(ROE).filter(ROE.stock_code == stock_code).first()
            
            if existing_record:
                # 更新现有记录
                existing_record.stock_name = stock_name
                existing_record.roe_value = roe_value
                self.logger.info(f"更新ROE记录: {stock_code}")
            else:
                # 创建新记录
                new_record = ROE(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    roe_value=roe_value,
                    sequence_number=0  # 临时序号，稍后会重新排序
                )
                db.add(new_record)
                self.logger.info(f"新增ROE记录: {stock_code}")
            
            db.commit()
            
            return {
                'success': True,
                'action': 'updated' if existing_record else 'created',
                'stock_code': stock_code,
                'roe_value': roe_value
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"添加股票到ROE表失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg
            }
    
    def add_stock_to_magic_sort(self, db: Session, stock_code: str, stock_name: str, 
                               roc_rank: int, roe_rank: int, force_refresh: bool = False) -> Dict[str, Any]:
        """
        添加股票到MagicSort表
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            stock_name: 股票名称
            roc_rank: ROC排名
            roe_rank: ROE排名
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 操作结果
        """
        try:
            
            # 计算神奇得分 = ROC序号 + ROE序号
            magic_score = roc_rank + roe_rank
            
            # 检查是否已存在
            existing_record = db.query(MagicSort).filter(MagicSort.stock_code == stock_code).first()
            
            if existing_record:
                # 更新现有记录
                existing_record.stock_name = stock_name
                existing_record.magic_score = magic_score
                existing_record.roc_rank = roc_rank
                existing_record.roe_rank = roe_rank
                self.logger.info(f"更新MagicSort记录: {stock_code}, 神奇得分: {magic_score}")
            else:
                # 创建新记录
                new_record = MagicSort(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    magic_score=magic_score,
                    roc_rank=roc_rank,
                    roe_rank=roe_rank,
                    sequence_number=0  # 临时序号，稍后会重新排序
                )
                db.add(new_record)
                self.logger.info(f"新增MagicSort记录: {stock_code}, 神奇得分: {magic_score}")
            
            db.commit()
            
            return {
                'success': True,
                'action': 'updated' if existing_record else 'created',
                'stock_code': stock_code,
                'magic_score': magic_score,
                'roc_rank': roc_rank,
                'roe_rank': roe_rank
            }
            
        except Exception as e:
            db.rollback()
            error_msg = f"添加股票到MagicSort表失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg
            }
    
    def add_stock_to_magic_sort_complete(self, db: Session, stock_code: str, stock_name: str,
                                        roc_value: float, roe_value: float, 
                                        roc_valid: bool = True, roe_valid: bool = True) -> Dict[str, Any]:
        """
        将股票完整加入神奇排序系统
        
        执行步骤：
        1. 添加/更新ROC记录
        2. 添加/更新ROE记录
        3. 重新排序ROC表
        4. 重新排序ROE表
        5. 获取新的排名
        6. 添加/更新MagicSort记录
        7. 重新排序MagicSort表
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            stock_name: 股票名称
            roc_value: ROC值
            roe_value: ROE值
            
        Returns:
            Dict[str, Any]: 操作结果
        """
        try:
            self.logger.info(f"开始将股票 {stock_code} 完整加入神奇排序系统")
            
            # 步骤1: 添加/更新ROC记录（如果有效）
            if roc_valid:
                roc_result = self.add_stock_to_roc(db, stock_code, stock_name, roc_value)
                if not roc_result['success']:
                    return roc_result
            else:
                self.logger.info(f"跳过ROC记录添加，因为计算无效")
            
            # 步骤2: 添加/更新ROE记录（如果有效）
            if roe_valid:
                roe_result = self.add_stock_to_roe(db, stock_code, stock_name, roe_value)
                if not roe_result['success']:
                    return roe_result
            else:
                self.logger.info(f"跳过ROE记录添加，因为计算无效")
            
            # 步骤3: 重新排序ROC表
            roc_sort_result = self.update_roc_rankings(db)
            if not roc_sort_result['success']:
                return roc_sort_result
            
            # 步骤4: 重新排序ROE表
            roe_sort_result = self.update_roe_rankings(db)
            if not roe_sort_result['success']:
                return roe_sort_result
            
            # 步骤5: 获取新的排名
            roc_record = db.query(ROC).filter(ROC.stock_code == stock_code).first() if roc_valid else None
            roe_record = db.query(ROE).filter(ROE.stock_code == stock_code).first() if roe_valid else None
            
            # 检查是否至少有一个记录存在
            if not roc_record and not roe_record:
                error_msg = f"无法找到股票 {stock_code} 的任何ROC或ROE记录"
                self.logger.error(error_msg)
                return {
                    'success': False,
                    'error': error_msg
                }
            
            # 获取排名，只有计算有效的指标才有排名
            # ROC和ROE的排名必须基于实际计算值，不能有任何默认值
            roc_rank = roc_record.sequence_number if roc_record else 0
            roe_rank = roe_record.sequence_number if roe_record else 0
            
            # 步骤6: 添加/更新MagicSort记录
            magic_result = self.add_stock_to_magic_sort(db, stock_code, stock_name, roc_rank, roe_rank)
            if not magic_result['success']:
                return magic_result
            
            # 步骤7: 重新排序MagicSort表
            magic_sort_result = self.update_magic_sort_rankings(db)
            if not magic_sort_result['success']:
                return magic_sort_result
            
            # 获取最终排名
            final_magic_record = db.query(MagicSort).filter(MagicSort.stock_code == stock_code).first()
            final_rank = final_magic_record.sequence_number if final_magic_record else 0
            
            
            # 创建成功反馈
            magic_sort_feedback_service.stock_added_success(
                stock_code=stock_code,
                stock_name=stock_name,
                roc_value=roc_value,
                roe_value=roe_value,
                final_rank=final_rank
            )
            
            self.logger.info(f"股票 {stock_code} 成功加入神奇排序系统，最终排名: {final_rank}")
            
            return {
                'success': True,
                'stock_code': stock_code,
                'stock_name': stock_name,
                'roc_value': roc_value,
                'roe_value': roe_value,
                'roc_rank': roc_rank,
                'roe_rank': roe_rank,
                'magic_score': roc_rank + roe_rank,
                'final_rank': final_rank,
                'message': f'股票 {stock_code} 成功加入神奇排序系统，最终排名: {final_rank}'
            }
            
        except Exception as e:
            db.rollback()
            
            # 使用错误处理器处理异常
            context = ErrorContext(
                stock_code=stock_code,
                operation="add_stock_to_magic_sort_complete"
            )
            error_info = magic_sort_error_handler.handle_database_error(
                error=e,
                operation="add_stock_to_magic_sort",
                context=context
            )
            
            # 创建用户反馈
            magic_sort_feedback_service.create_error_feedback(
                title=f"股票 {stock_code} 加入神奇排序失败",
                content=f"将股票 {stock_code} 加入神奇排序系统时发生错误。\n\n" \
                       f"错误详情: {error_info.user_message}\n\n" \
                       f"请稍后重试或联系管理员。",
                error_code=error_info.error_code
            )
            
            self.logger.error(f"将股票加入神奇排序系统失败: {e}")
            return {
                'success': False,
                'error': error_info.user_message,
                'error_code': error_info.error_code
            }
    
    def batch_update_rankings(self, db: Session) -> Dict[str, Any]:
        """
        批量更新所有表的排序
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 批量更新结果
        """
        try:
            self.logger.info("开始批量更新所有表的排序")
            
            # 更新ROC表排序
            roc_result = self.update_roc_rankings(db)
            
            # 更新ROE表排序
            roe_result = self.update_roe_rankings(db)
            
            # 更新MagicSort表排序
            magic_result = self.update_magic_sort_rankings(db)
            
            total_updated = (roc_result.get('updated_count', 0) + 
                           roe_result.get('updated_count', 0) + 
                           magic_result.get('updated_count', 0))
            
            success = roc_result['success'] and roe_result['success'] and magic_result['success']
            
            result = {
                'success': success,
                'total_updated': total_updated,
                'roc_result': roc_result,
                'roe_result': roe_result,
                'magic_result': magic_result,
                'message': f'批量排序更新完成，共更新 {total_updated} 条记录'
            }
            
            if success:
                self.logger.info(f"批量排序更新成功，共更新 {total_updated} 条记录")
            else:
                self.logger.error("批量排序更新失败")
            
            return result
            
        except Exception as e:
            db.rollback()
            error_msg = f"批量排序更新失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'total_updated': 0
            }
    
    def get_sorting_statistics(self, db: Session) -> Dict[str, Any]:
        """
        获取排序统计信息
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            # 获取各表记录数
            roc_count = db.query(ROC).count()
            roe_count = db.query(ROE).count()
            magic_count = db.query(MagicSort).count()
            
            # 获取排名范围
            roc_min_max = db.query(ROC.sequence_number).order_by(ROC.sequence_number).all()
            roe_min_max = db.query(ROE.sequence_number).order_by(ROE.sequence_number).all()
            magic_min_max = db.query(MagicSort.sequence_number).order_by(MagicSort.sequence_number).all()
            
            return {
                'success': True,
                'statistics': {
                    'roc': {
                        'total_records': roc_count,
                        'min_rank': roc_min_max[0][0] if roc_min_max else 0,
                        'max_rank': roc_min_max[-1][0] if roc_min_max else 0
                    },
                    'roe': {
                        'total_records': roe_count,
                        'min_rank': roe_min_max[0][0] if roe_min_max else 0,
                        'max_rank': roe_min_max[-1][0] if roe_min_max else 0
                    },
                    'magic_sort': {
                        'total_records': magic_count,
                        'min_rank': magic_min_max[0][0] if magic_min_max else 0,
                        'max_rank': magic_min_max[-1][0] if magic_min_max else 0
                    }
                }
            }
            
        except Exception as e:
            error_msg = f"获取排序统计信息失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg
            }


# 创建全局排序管理器实例
sorting_manager = SortingManager()
