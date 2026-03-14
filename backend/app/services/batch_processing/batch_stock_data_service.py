"""
股票数据批量更新服务
==================

实现阶段1：股票数据批量更新
- 批量获取股票数据
- 批量存储到stockdatadetail表
- 进度跟踪和错误处理

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.services.akshare_service import AkShareService
from app.services.magic_sort_data_fetcher import magic_sort_data_fetcher
from app.services.intelligent_data_router import intelligent_data_router
from app.services.optimized_batch_processor import optimized_batch_processor, BatchProcessingConfig
from app.core.data_requirements import data_requirements_manager
from app.services.data_validator import strict_data_validator
from app.services.batch_error_handler import batch_error_handler
from app.models.financial import StockDataDetail
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


class BatchStockDataService:
    """股票数据批量更新服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.akshare_service = AkShareService()
        self.magic_sort_fetcher = magic_sort_data_fetcher
        self.use_magic_sort_fetcher = True  # 默认使用神奇排序专用获取器
        self.logger.info("股票数据批量更新服务初始化完成")
    
    def set_data_fetcher_mode(self, use_magic_sort: bool):
        """设置数据获取器模式"""
        self.use_magic_sort_fetcher = use_magic_sort
        self.logger.info(f"数据获取器模式设置为: {'神奇排序专用' if use_magic_sort else '通用AkShare'}")
    
    async def batch_update_stock_data_optimized(self, db: Session, task_id: str, 
                                              stock_codes: List[str], 
                                              module_name: str = "magic_sort",
                                              force_refresh: bool = False) -> Dict[str, Any]:
        """
        优化的批量更新股票数据
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stock_codes: 股票代码列表
            module_name: 模块名称
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 批量更新结果
        """
        try:
            self.logger.info(f"开始优化批量更新股票数据，股票数量: {len(stock_codes)}, 模块: {module_name}")
            
            # 获取模块的性能配置
            performance_config = data_requirements_manager.get_performance_config(module_name)
            
            # 创建批量处理配置
            config = BatchProcessingConfig(
                max_concurrent=performance_config.get('max_concurrent', 5),
                batch_size=10,
                retry_attempts=performance_config.get('retry_attempts', 3),
                timeout=performance_config.get('timeout', 30),
                progress_callback=self._progress_callback
            )
            
            # 定义处理函数
            async def processing_func(stock_code: str, module: str):
                return await self._process_single_stock_data_optimized(db, task_id, stock_code, module, force_refresh)
            
            # 使用优化的批量处理器
            result = await optimized_batch_processor.process_batch_optimized(
                stock_codes, module_name, config, processing_func
            )
            
            # 更新四阶段进度跟踪器
            from app.services.batch_processing.four_stage_progress_tracker import four_stage_progress_tracker
            four_stage_progress_tracker.update_stage_progress(
                db, task_id, 'stock_data_update',
                status='completed',
                progress_percentage=100.0,
                processed_stocks=result['summary']['total_items'],
                success_count=result['summary']['successful_items'],
                error_count=result['summary']['failed_items']
            )
            
            self.logger.info(f"优化批量更新完成: {result['summary']}")
            return result
            
        except Exception as e:
            error_msg = self._generate_detailed_error_message("优化批量更新", e)
            self.logger.error(error_msg)
            
            # 更新四阶段进度跟踪器，标记为错误状态
            from app.services.batch_processing.four_stage_progress_tracker import four_stage_progress_tracker
            four_stage_progress_tracker.update_stage_progress(
                db, task_id, 'stock_data_update',
                status='error',
                error_message=error_msg
            )
            
            return {
                'success': False,
                'stage': 'stock_data_update',
                'error': error_msg,
                'total_items': len(stock_codes),
                'processed_items': 0,
                'successful_items': 0,
                'failed_items': len(stock_codes)
            }
    
    async def _process_single_stock_data_optimized(self, db: Session, task_id: str, 
                                                  stock_code: str, module_name: str,
                                                  force_refresh: bool) -> Dict[str, Any]:
        """优化的单股票数据处理"""
        try:
            # 检查是否需要更新数据
            if not force_refresh:
                existing_data = db.query(StockDataDetail).filter(
                    StockDataDetail.stock_code == stock_code
                ).first()
                
                if existing_data and existing_data.data_freshness:
                    # 检查数据新鲜度（24小时内）
                    if (datetime.now() - existing_data.data_freshness).total_seconds() < 86400:
                        return {
                            'success': True,
                            'stock_code': stock_code,
                            'message': '数据已是最新，跳过更新'
                        }
            
            # 使用智能数据路由器获取数据
            financial_data = await intelligent_data_router.get_data_with_fallback(
                stock_code, module_name
            )
            
            if not financial_data:
                return {
                    'success': False,
                    'stock_code': stock_code,
                    'error': f'无法获取股票 {stock_code} 的财务数据'
                }
            
            # 使用模块特定的验证
            validation_report = self._validate_data_for_module(financial_data, module_name)
            
            if not validation_report['overall_result']['passed']:
                return {
                    'success': False,
                    'stock_code': stock_code,
                    'error': f'数据验证失败: {validation_report["overall_result"]["summary"]}'
                }
            
            # 保存到数据库
            saved_data = await self._save_stock_data_to_db(db, stock_code, financial_data)
            
            if not saved_data:
                return {
                    'success': False,
                    'stock_code': stock_code,
                    'error': f'无法保存股票 {stock_code} 数据到数据库'
                }
            
            return {
                'success': True,
                'stock_code': stock_code,
                'message': '数据更新成功',
                'data_quality_score': validation_report['overall_result']['quality_score'],
                'validation_details': validation_report
            }
            
        except Exception as e:
            error_message = self._generate_detailed_error_message(stock_code, e)
            return {
                'success': False,
                'stock_code': stock_code,
                'error': error_message
            }
    
    def _validate_data_for_module(self, financial_data: Dict[str, Any], module_name: str) -> Dict[str, Any]:
        """根据模块验证数据"""
        if module_name == "magic_sort":
            return strict_data_validator.generate_magic_sort_validation_report(financial_data)
        else:
            return strict_data_validator.generate_validation_report(financial_data)
    
    def _progress_callback(self, progress_percentage: float, current_batch: int, total_batches: int):
        """进度回调函数"""
        self.logger.info(f"批量更新进度: {progress_percentage:.1f}% ({current_batch}/{total_batches})")
    
    async def batch_update_stock_data(self, db: Session, task_id: str, 
                                    stock_codes: List[str], 
                                    force_refresh: bool = False) -> Dict[str, Any]:
        """
        批量更新股票数据
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stock_codes: 股票代码列表
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 批量更新结果
        """
        try:
            self.logger.info(f"开始批量更新股票数据，股票数量: {len(stock_codes)}")
            
            total_stocks = len(stock_codes)
            success_count = 0
            error_count = 0
            failed_stocks = []
            
            # 分批处理股票数据获取
            batch_size = 10  # 每批处理10个股票
            processed_count = 0
            
            for i in range(0, total_stocks, batch_size):
                batch_codes = stock_codes[i:i + batch_size]
                batch_num = i // batch_size + 1
                total_batches = (total_stocks + batch_size - 1) // batch_size
                
                self.logger.info(f"处理第 {batch_num}/{total_batches} 批股票数据，数量: {len(batch_codes)}")
                
                # 并行获取当前批次的股票数据
                batch_results = await self._process_stock_data_batch(
                    db, task_id, batch_codes, force_refresh
                )
                
                # 统计结果
                success_count += batch_results['success_count']
                error_count += batch_results['error_count']
                failed_stocks.extend(batch_results['failed_stocks'])
                processed_count += len(batch_codes)
                
                # 更新进度
                progress_percentage = (processed_count / total_stocks) * 100
                self.logger.info(f"股票数据更新进度: {progress_percentage:.1f}% ({processed_count}/{total_stocks})")
                
                # 更新四阶段进度跟踪器
                from app.services.batch_processing.four_stage_progress_tracker import four_stage_progress_tracker
                four_stage_progress_tracker.update_stage_progress(
                    db, task_id, 'stock_data_update',
                    progress_percentage=progress_percentage,
                    processed_stocks=processed_count,
                    success_count=success_count,
                    error_count=error_count
                )
            
            # 生成最终结果
            result = {
                'success': True,
                'stage': 'stock_data_update',
                'total_stocks': total_stocks,
                'processed_stocks': processed_count,
                'success_count': success_count,
                'error_count': error_count,
                'failed_stocks': failed_stocks,
                'success_rate': (success_count / total_stocks * 100) if total_stocks > 0 else 0,
                'message': f'股票数据批量更新完成，成功: {success_count}, 失败: {error_count}'
            }
            
            # 更新四阶段进度跟踪器，包含错误信息
            from app.services.batch_processing.four_stage_progress_tracker import four_stage_progress_tracker
            error_message = None
            recent_errors = None
            
            if error_count > 0:
                error_message = f"批量更新过程中有 {error_count} 个股票处理失败"
                recent_errors = failed_stocks[:5]  # 只保留最近5个错误
            
            four_stage_progress_tracker.update_stage_progress(
                db, task_id, 'stock_data_update',
                status='completed' if error_count == 0 else 'error',
                progress_percentage=100.0,
                processed_stocks=processed_count,
                success_count=success_count,
                error_count=error_count,
                error_message=error_message,
                recent_errors=recent_errors
            )
            
            self.logger.info(f"股票数据批量更新完成: {result['message']}")
            return result
            
        except Exception as e:
            error_msg = self._generate_detailed_error_message("股票数据批量更新", e)
            self.logger.error(error_msg)
            
            # 更新四阶段进度跟踪器，标记为错误状态
            from app.services.batch_processing.four_stage_progress_tracker import four_stage_progress_tracker
            four_stage_progress_tracker.update_stage_progress(
                db, task_id, 'stock_data_update',
                status='error',
                error_message=error_msg,
                recent_errors=[{'stock_code': code, 'reason': error_msg} for code in stock_codes[:5]]
            )
            
            return {
                'success': False,
                'stage': 'stock_data_update',
                'error': error_msg,
                'total_stocks': len(stock_codes),
                'processed_stocks': 0,
                'success_count': 0,
                'error_count': len(stock_codes),
                'failed_stocks': [{'stock_code': code, 'reason': error_msg} for code in stock_codes]
            }
    
    async def _process_stock_data_batch(self, db: Session, task_id: str, 
                                      batch_codes: List[str], 
                                      force_refresh: bool) -> Dict[str, Any]:
        """
        处理一批股票数据
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            batch_codes: 当前批次的股票代码列表
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 批次处理结果
        """
        success_count = 0
        error_count = 0
        failed_stocks = []
        
        # 创建并发任务
        tasks = []
        for stock_code in batch_codes:
            task = self._process_single_stock_data(db, task_id, stock_code, force_refresh)
            tasks.append(task)
        
        # 并发执行所有任务
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        for i, result in enumerate(results):
            stock_code = batch_codes[i]
            
            if isinstance(result, Exception):
                error_count += 1
                failed_stocks.append({
                    'stock_code': stock_code,
                    'reason': str(result)
                })
                self.logger.error(f"股票 {stock_code} 数据处理失败: {str(result)}")
            elif result['success']:
                success_count += 1
                self.logger.debug(f"股票 {stock_code} 数据处理成功")
            else:
                error_count += 1
                failed_stocks.append({
                    'stock_code': stock_code,
                    'reason': result.get('error', '未知错误')
                })
                self.logger.error(f"股票 {stock_code} 数据处理失败: {result.get('error', '未知错误')}")
        
        return {
            'success_count': success_count,
            'error_count': error_count,
            'failed_stocks': failed_stocks
        }
    
    async def _process_single_stock_data(self, db: Session, task_id: str, 
                                       stock_code: str, 
                                       force_refresh: bool) -> Dict[str, Any]:
        """
        处理单个股票数据
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            stock_code: 股票代码
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 处理结果
        """
        try:
            # 检查是否需要更新数据
            if not force_refresh:
                existing_data = db.query(StockDataDetail).filter(
                    StockDataDetail.stock_code == stock_code
                ).first()
                
                if existing_data and existing_data.data_freshness:
                    # 检查数据新鲜度（24小时内）
                    if (datetime.now() - existing_data.data_freshness).total_seconds() < 86400:
                        return {
                            'success': True,
                            'stock_code': stock_code,
                            'message': '数据已是最新，跳过更新'
                        }
            
            # 获取股票数据（根据模式选择数据获取器）
            if self.use_magic_sort_fetcher:
                financial_data = await self.magic_sort_fetcher.get_magic_sort_data(stock_code)
                # 使用神奇排序专用验证
                validation_report = strict_data_validator.generate_magic_sort_validation_report(financial_data)
            else:
                financial_data = await self.akshare_service.get_financial_data(stock_code)
                # 使用通用验证
                validation_report = strict_data_validator.generate_validation_report(financial_data)
            
            if not financial_data:
                return {
                    'success': False,
                    'stock_code': stock_code,
                    'error': f'无法获取股票 {stock_code} 的财务数据'
                }
            
            if not validation_report['overall_result']['passed']:
                return {
                    'success': False,
                    'stock_code': stock_code,
                    'error': f'数据验证失败: {validation_report["overall_result"]["summary"]}'
                }
            
            # 保存到数据库
            saved_data = await self._save_stock_data_to_db(db, stock_code, financial_data)
            
            if not saved_data:
                return {
                    'success': False,
                    'stock_code': stock_code,
                    'error': f'无法保存股票 {stock_code} 数据到数据库'
                }
            
            return {
                'success': True,
                'stock_code': stock_code,
                'message': '数据更新成功',
                'data_quality_score': validation_report['overall_result']['quality_score']
            }
            
        except Exception as e:
            # 生成更具体的错误信息
            error_message = self._generate_detailed_error_message(stock_code, e)
            return {
                'success': False,
                'stock_code': stock_code,
                'error': error_message
            }
    
    async def _save_stock_data_to_db(self, db: Session, stock_code: str, 
                                   financial_data: Dict[str, Any]) -> Optional[StockDataDetail]:
        """
        保存股票数据到数据库
        
        Args:
            db: 数据库会话
            stock_code: 股票代码
            financial_data: 财务数据
            
        Returns:
            Optional[StockDataDetail]: 保存后的数据对象
        """
        try:
            # 检查现有记录
            existing_data = db.query(StockDataDetail).filter(
                StockDataDetail.stock_code == stock_code
            ).first()
            
            if existing_data:
                # 更新现有记录
                self._update_existing_record(existing_data, financial_data)
                self.logger.debug(f"更新股票 {stock_code} 的现有记录")
            else:
                # 创建新记录
                existing_data = self._create_new_record(stock_code, financial_data)
                db.add(existing_data)
                self.logger.debug(f"创建股票 {stock_code} 的新记录")
            
            # 提交到数据库
            db.commit()
            db.refresh(existing_data)
            
            return existing_data
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"保存股票 {stock_code} 数据失败: {str(e)}")
            return None
    
    def _update_existing_record(self, existing_data: StockDataDetail, 
                              financial_data: Dict[str, Any]):
        """更新现有记录"""
        # 更新财务数据字段
        if 'stock_name' in financial_data:
            existing_data.stock_name = financial_data['stock_name']
        if 'industry' in financial_data:
            existing_data.industry = financial_data['industry']
        if 'market_cap' in financial_data:
            existing_data.market_cap = financial_data['market_cap']
        if 'net_profit' in financial_data:
            existing_data.net_profit = financial_data['net_profit']
        if 'revenue' in financial_data:
            existing_data.revenue = financial_data['revenue']
        if 'fixed_assets' in financial_data:
            existing_data.fixed_assets = financial_data['fixed_assets']
        if 'accounts_receivable' in financial_data:
            existing_data.accounts_receivable = financial_data['accounts_receivable']
        if 'other_receivables' in financial_data:
            existing_data.other_receivables = financial_data['other_receivables']
        if 'prepaid_expenses' in financial_data:
            existing_data.prepaid_expenses = financial_data['prepaid_expenses']
        if 'inventory' in financial_data:
            existing_data.inventory = financial_data['inventory']
        if 'current_liabilities' in financial_data:
            existing_data.current_liabilities = financial_data['current_liabilities']
        if 'short_term_debt' in financial_data:
            existing_data.short_term_debt = financial_data['short_term_debt']
        if 'non_current_liabilities' in financial_data:
            existing_data.non_current_liabilities = financial_data['non_current_liabilities']
        if 'notes_payable' in financial_data:
            existing_data.notes_payable = financial_data['notes_payable']
        if 'long_term_debt' in financial_data:
            existing_data.long_term_debt = financial_data['long_term_debt']
        if 'bonds_payable' in financial_data:
            existing_data.bonds_payable = financial_data['bonds_payable']
        if 'cash_and_equivalents' in financial_data:
            existing_data.cash_and_equivalents = financial_data['cash_and_equivalents']
        if 'trading_securities' in financial_data:
            existing_data.trading_securities = financial_data['trading_securities']
        if 'closing_price' in financial_data:
            existing_data.closing_price = financial_data['closing_price']
        if 'trading_volume' in financial_data:
            existing_data.trading_volume = financial_data['trading_volume']
        
        # 更新元数据
        existing_data.data_source = 'akshare'
        existing_data.data_quality_score = financial_data.get('data_quality_score', 0.95)
        existing_data.data_freshness = datetime.now()
        existing_data.updated_at = datetime.now()
    
    def _create_new_record(self, stock_code: str, financial_data: Dict[str, Any]) -> StockDataDetail:
        """创建新记录"""
        return StockDataDetail(
            stock_code=stock_code,
            stock_name=financial_data.get('stock_name', f'股票{stock_code}'),
            industry=financial_data.get('industry'),
            market_cap=financial_data.get('market_cap'),
            net_profit=financial_data.get('net_profit'),
            revenue=financial_data.get('revenue'),
            fixed_assets=financial_data.get('fixed_assets'),
            accounts_receivable=financial_data.get('accounts_receivable'),
            other_receivables=financial_data.get('other_receivables'),
            prepaid_expenses=financial_data.get('prepaid_expenses'),
            inventory=financial_data.get('inventory'),
            current_liabilities=financial_data.get('current_liabilities'),
            short_term_debt=financial_data.get('short_term_debt'),
            non_current_liabilities=financial_data.get('non_current_liabilities'),
            notes_payable=financial_data.get('notes_payable'),
            long_term_debt=financial_data.get('long_term_debt'),
            bonds_payable=financial_data.get('bonds_payable'),
            cash_and_equivalents=financial_data.get('cash_and_equivalents'),
            trading_securities=financial_data.get('trading_securities'),
            closing_price=financial_data.get('closing_price'),
            trading_volume=financial_data.get('trading_volume'),
            data_source='akshare',
            data_quality_score=financial_data.get('data_quality_score', 0.95),
            data_freshness=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    def _generate_detailed_error_message(self, stock_code: str, error: Exception) -> str:
        """
        生成详细的错误信息
        
        Args:
            stock_code: 股票代码
            error: 异常对象
            
        Returns:
            str: 详细的错误信息
        """
        error_str = str(error).lower()
        
        # 根据错误类型生成具体的错误信息
        if 'akshare' in error_str or '数据获取失败' in error_str:
            if 'timeout' in error_str or '超时' in error_str:
                return f"无法连接AKShare数据源，请求超时"
            elif 'network' in error_str or '网络' in error_str:
                return f"网络连接失败，无法访问AKShare数据源"
            elif 'empty' in error_str or '空数据' in error_str:
                return f"AKShare返回空数据，股票代码可能无效"
            else:
                return f"无法从AKShare中获取股票 {stock_code} 的数据"
        
        elif 'validation' in error_str or '验证' in error_str:
            return f"数据验证失败，获取的数据质量不符合要求"
        
        elif 'database' in error_str or '数据库' in error_str:
            return f"数据库操作失败，无法保存股票 {stock_code} 的数据"
        
        elif 'connection' in error_str or '连接' in error_str:
            return f"无法连接到数据源，请检查网络连接"
        
        elif 'permission' in error_str or '权限' in error_str:
            return f"权限不足，无法访问数据源"
        
        elif 'rate limit' in error_str or '限流' in error_str:
            return f"请求频率过高，数据源暂时限制访问"
        
        elif 'invalid' in error_str or '无效' in error_str:
            return f"股票代码 {stock_code} 无效或不存在"
        
        elif 'freshness' in error_str or '新鲜度' in error_str:
            return f"stockdatadetail表中是最新数据，无需更新"
        
        else:
            # 对于未知错误，返回原始错误信息
            return f"处理股票 {stock_code} 时发生未知错误: {str(error)}"


# 创建全局服务实例
batch_stock_data_service = BatchStockDataService()
