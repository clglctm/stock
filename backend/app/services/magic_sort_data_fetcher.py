"""
神奇排序数据获取服务
==================

专门用于神奇排序批量更新的数据获取服务：
1. 从外部数据源获取19项核心指标的最新数据
2. 数据质量验证和清洗
3. 智能重试机制
4. 数据源状态监控

特点：
- 只获取最新数据，不需要历史数据
- 优先使用AkShare数据源
- 数据质量评估
- 批量处理优化

作者: 股票分析大师团队
版本: v4.0
创建时间: 2025-01-25
"""

import logging
import asyncio
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from app.services.akshare_service import AkShareService
from app.services.data_validator import strict_data_validator
from app.services.magic_sort_progress_tracker import magic_sort_progress_tracker
from app.services.magic_sort_error_handler import magic_sort_error_handler
from app.models.financial import StockDataDetail
from app.core.exceptions import DataSourceError

logger = logging.getLogger(__name__)


class MagicSortDataFetcher:
    """
    神奇排序数据获取服务
    
    专门用于获取19项核心财务指标的最新数据
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.akshare_service = AkShareService()
        self.data_validator = strict_data_validator
        self.batch_size = 10  # 每批处理10个股票
        self.max_retries = 3  # 最大重试次数
        self.retry_delay = 1  # 重试延迟（秒）
        
        self.logger.info("神奇排序数据获取服务初始化完成")

    async def fetch_and_update_stock_data(
        self, 
        task_id: str, 
        stock_codes: List[str], 
        force_refresh: bool = False
    ) -> Dict[str, Any]:
        """
        批量获取并更新股票数据
        
        Args:
            task_id: 任务ID
            stock_codes: 股票代码列表
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 执行结果
        """
        try:
            self.logger.info(f"开始批量获取股票数据，股票数量: {len(stock_codes)}")
            
            total_stocks = len(stock_codes)
            success_count = 0
            error_count = 0
            failed_stocks = []
            processed_count = 0
            
            # 分批处理股票
            for i in range(0, total_stocks, self.batch_size):
                batch_codes = stock_codes[i:i + self.batch_size]
                batch_num = i // self.batch_size + 1
                total_batches = (total_stocks + self.batch_size - 1) // self.batch_size
                
                self.logger.info(f"处理第 {batch_num}/{total_batches} 批股票数据，数量: {len(batch_codes)}")
                
                # 并行获取当前批次的股票数据
                batch_results = await self._process_stock_data_batch(
                    task_id, batch_codes, force_refresh
                )
                
                # 统计结果
                success_count += batch_results['success_count']
                error_count += batch_results['error_count']
                failed_stocks.extend(batch_results['failed_stocks'])
                processed_count += len(batch_codes)
                
                # 更新进度
                progress_percentage = (processed_count / total_stocks) * 100
                magic_sort_progress_tracker.update_stage_progress(
                    task_id, 'stock_data_update',
                    progress_percentage=progress_percentage,
                    processed_stocks=processed_count,
                    success_count=success_count,
                    error_count=error_count
                )
                
                # 批次间延迟，避免API限制
                if batch_num < total_batches:
                    await asyncio.sleep(0.5)
            
            # 生成最终结果
            result = {
                'success': True,
                'message': f'股票数据更新完成，成功 {success_count} 个，失败 {error_count} 个',
                'processed_stocks': processed_count,
                'success_count': success_count,
                'error_count': error_count,
                'failed_stocks': failed_stocks
            }
            
            self.logger.info(f"股票数据批量更新完成: {result['message']}")
            return result
            
        except Exception as e:
            self.logger.error(f"批量获取股票数据失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'processed_stocks': 0,
                'success_count': 0,
                'error_count': len(stock_codes),
                'failed_stocks': [{'stock_code': code, 'reason': str(e)} for code in stock_codes]
            }

    async def _process_stock_data_batch(
        self, 
        task_id: str, 
        batch_codes: List[str], 
        force_refresh: bool
    ) -> Dict[str, Any]:
        """
        处理一批股票数据 - 增强错误处理
        
        Args:
            task_id: 任务ID
            batch_codes: 股票代码列表
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 批次处理结果
        """
        try:
            # 导入智能重试管理器
            from app.services.smart_retry_manager import smart_retry_manager, RetryErrorType
            
            # 创建并发任务
            tasks = []
            for stock_code in batch_codes:
                task = self._fetch_single_stock_data_with_retry(task_id, stock_code, force_refresh)
                tasks.append(task)
            
            # 并发执行
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 统计结果
            success_count = 0
            error_count = 0
            failed_stocks = []
            error_type_counts = {}
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    error_count += 1
                    error_type = smart_retry_manager.classify_error(result)
                    error_type_counts[error_type.value] = error_type_counts.get(error_type.value, 0) + 1
                    
                    failed_stocks.append({
                        'stock_code': batch_codes[i],
                        'reason': str(result),
                        'error_type': error_type.value,
                        'retry_count': 0  # 智能重试管理器内部处理重试
                    })
                    
                    magic_sort_error_handler.record_error(
                        task_id, batch_codes[i], 'data_fetch',
                        str(result), error_type.value
                    )
                elif result['success']:
                    success_count += 1
                else:
                    error_count += 1
                    error_type = result.get('error_type', 'unknown_error')
                    error_type_counts[error_type] = error_type_counts.get(error_type, 0) + 1
                    
                    failed_stocks.append({
                        'stock_code': batch_codes[i],
                        'reason': result.get('error', '未知错误'),
                        'error_type': error_type,
                        'retry_count': result.get('retry_count', 0)
                    })
                    
                    magic_sort_error_handler.record_error(
                        task_id, batch_codes[i], 'data_fetch',
                        result.get('error', '未知错误'), error_type
                    )
            
            # 计算成功率
            success_rate = success_count / len(batch_codes) if batch_codes else 0
            
            return {
                'success_count': success_count,
                'error_count': error_count,
                'failed_stocks': failed_stocks,
                'success_rate': success_rate,
                'error_type_distribution': error_type_counts,
                'batch_size': len(batch_codes)
            }
            
        except Exception as e:
            self.logger.error(f"批次处理失败: {e}")
            return {
                'success_count': 0,
                'error_count': len(batch_codes),
                'failed_stocks': [{'stock_code': code, 'reason': str(e), 'error_type': 'batch_error'} for code in batch_codes],
                'success_rate': 0.0,
                'error_type_distribution': {'batch_error': len(batch_codes)},
                'batch_size': len(batch_codes)
            }

    async def _fetch_single_stock_data_with_retry(
        self, 
        task_id: str, 
        stock_code: str, 
        force_refresh: bool
    ) -> Dict[str, Any]:
        """获取单个股票的数据 - 带智能重试"""
        try:
            from app.services.smart_retry_manager import smart_retry_manager
            
            # 使用智能重试管理器执行数据获取
            result = await smart_retry_manager.execute_with_retry(
                self._fetch_single_stock_data_internal, task_id, stock_code, force_refresh
            )
            
            return {
                'success': True,
                'message': f'股票 {stock_code} 数据更新成功',
                'error_type': 'success',
                'retry_count': 0
            }
            
        except Exception as e:
            error_type = smart_retry_manager.classify_error(e)
            return {
                'success': False,
                'error': str(e),
                'error_type': error_type.value,
                'retry_count': smart_retry_manager.config.max_retries
            }
    
    async def _fetch_single_stock_data_internal(
        self, 
        task_id: str, 
        stock_code: str, 
        force_refresh: bool
    ) -> Dict[str, Any]:
        """
        获取单个股票的数据 - 内部实现
        
        Args:
            task_id: 任务ID
            stock_code: 股票代码
            force_refresh: 是否强制刷新
            
        Returns:
            Dict[str, Any]: 获取结果
        """
        try:
            # 更新当前处理股票
            magic_sort_progress_tracker.update_stage_progress(
                task_id, 'stock_data_update',
                current_stock=stock_code
            )
            
            # 从AkShare获取财务数据
            financial_data = await self.akshare_service.get_financial_data(stock_code)
            
            if not financial_data:
                raise Exception(f"获取股票 {stock_code} 财务数据失败")
            
            # 验证数据质量
            validation_result = self.data_validator.validate_financial_data_completeness(financial_data)
            
            if not validation_result[0]:  # 第一个返回值是布尔值
                raise Exception(f"股票 {stock_code} 数据验证失败: {validation_result[1]}")
            
            # 保存到数据库
            await self._save_stock_data_to_db(stock_code, financial_data)
            
            self.logger.info(f"股票 {stock_code} 数据获取成功")
            return {'success': True, 'message': f'股票 {stock_code} 数据更新成功'}
            
        except Exception as e:
            self.logger.error(f"获取股票 {stock_code} 数据失败: {e}")
            raise  # 重新抛出异常，让智能重试管理器处理

    async def _save_stock_data_to_db(
        self, 
        stock_code: str, 
        financial_data: Dict[str, Any]
    ) -> None:
        """
        保存股票数据到数据库
        
        Args:
            stock_code: 股票代码
            financial_data: 财务数据
        """
        try:
            from app.core.database import get_db
            from app.models.stock import Stock
            
            db = next(get_db())
            
            # 从stocks表获取正确的股票名称
            stock_info = db.query(Stock).filter(Stock.code == stock_code).first()
            correct_stock_name = stock_info.name if stock_info else None
            
            # 查找现有记录
            stock_record = db.query(StockDataDetail).filter(
                StockDataDetail.stock_code == stock_code
            ).first()
            
            # 提取19项核心指标数据
            core_data = self._extract_core_financial_indicators(financial_data)
            
            # 使用正确的股票名称，优先使用stocks表的名称
            final_stock_name = correct_stock_name or core_data.get('stock_name', f'股票{stock_code}')
            if not correct_stock_name:
                self.logger.warning(f"股票 {stock_code} 在stocks表中不存在，使用备选名称: {final_stock_name}")
            
            if stock_record:
                # 更新现有记录
                for key, value in core_data.items():
                    if hasattr(stock_record, key):
                        setattr(stock_record, key, value)
                
                stock_record.stock_name = final_stock_name  # 更新为正确的股票名称
                stock_record.data_source = 'akshare'
                stock_record.data_quality_score = 0.95  # 假设AkShare数据质量较高
                stock_record.data_freshness = datetime.utcnow()
                stock_record.updated_at = datetime.utcnow()
            else:
                # 创建新记录
                stock_record = StockDataDetail(
                    stock_code=stock_code,
                    stock_name=final_stock_name,
                    data_source='akshare',
                    data_quality_score=0.95,
                    data_freshness=datetime.utcnow(),
                    **core_data
                )
                db.add(stock_record)
            
            db.commit()
            
        except Exception as e:
            self.logger.error(f"保存股票 {stock_code} 数据到数据库失败: {e}")
            raise

    def _extract_core_financial_indicators(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        提取19项核心财务指标
        
        Args:
            financial_data: 原始财务数据
            
        Returns:
            Dict[str, Any]: 核心指标数据
        """
        try:
            # 定义19项核心指标的字段映射
            field_mapping = {
                # 基础财务数据 (7个指标)
                'net_profit': ['净利润', 'net_profit', 'netProfit'],
                'net_assets': ['净资产', 'net_assets', 'netAssets'],
                'revenue': ['营业收入', 'revenue', 'total_revenue'],
                'operating_cost': ['营业成本', 'operating_cost', 'operatingCost'],
                'operating_cash_flow': ['经营现金流', 'operating_cash_flow', 'operatingCashFlow'],
                'goodwill': ['商誉', 'goodwill'],
                'fixed_assets': ['固定资产', 'fixed_assets', 'fixedAssets'],
                
                # 流动资产 (4个指标)
                'accounts_receivable': ['应收账款', 'accounts_receivable', 'accountsReceivable'],
                'other_receivables': ['其他应收款', 'other_receivables', 'otherReceivables'],
                'prepaid_expenses': ['预付账款', 'prepaid_expenses', 'prepaidExpenses'],
                'inventory': ['存货', 'inventory'],
                
                # 流动负债 (3个指标)
                'current_liabilities': ['流动负债', 'current_liabilities', 'currentLiabilities'],
                'short_term_debt': ['短期借债', 'short_term_debt', 'shortTermDebt'],
                'non_current_liabilities': ['一年内到期的非流动负债', 'non_current_liabilities', 'nonCurrentLiabilities'],
                
                # 长期负债 (3个指标)
                'notes_payable': ['应付票据', 'notes_payable', 'notesPayable'],
                'long_term_debt': ['长期借款', 'long_term_debt', 'longTermDebt'],
                'bonds_payable': ['应付债券', 'bonds_payable', 'bondsPayable'],
                
                # 现金资产 (2个指标)
                'cash_and_equivalents': ['货币资金', 'cash_and_equivalents', 'cashAndEquivalents'],
                'trading_securities': ['交易性金融资产', 'trading_securities', 'tradingSecurities'],
                
                # 其他数据
                'market_cap': ['总市值', 'market_cap', 'marketCap'],
                'stock_name': ['股票名称', 'stock_name', 'name', '证券名称']
            }
            
            extracted_data = {}
            
            # 提取数据
            for field, possible_keys in field_mapping.items():
                value = None
                for key in possible_keys:
                    if key in financial_data:
                        value = financial_data[key]
                        break
                
                # 数据清洗和转换
                if value is not None:
                    if field in ['net_profit', 'net_assets', 'revenue', 'operating_cost', 
                               'operating_cash_flow', 'goodwill', 'fixed_assets',
                               'accounts_receivable', 'other_receivables', 'prepaid_expenses', 
                               'inventory', 'current_liabilities', 'short_term_debt',
                               'non_current_liabilities', 'notes_payable', 'long_term_debt',
                               'bonds_payable', 'cash_and_equivalents', 'trading_securities',
                               'market_cap']:
                        # 数值类型，转换为元为单位
                        try:
                            if isinstance(value, str):
                                # 移除逗号和单位
                                value = value.replace(',', '').replace('万', '').replace('亿', '')
                                # 处理亿和万的单位
                                if '亿' in str(financial_data.get(key, '')):
                                    value = float(value) * 100000000  # 转换为元
                                elif '万' in str(financial_data.get(key, '')):
                                    value = float(value) * 10000  # 转换为元
                                else:
                                    value = float(value)
                            else:
                                value = float(value)
                        except (ValueError, TypeError):
                            value = 0.0
                    elif field == 'stock_name':
                        # 字符串类型
                        value = str(value) if value else f'股票{financial_data.get("stock_code", "unknown")}'
                
                extracted_data[field] = value
            
            # 设置默认值
            for field in field_mapping.keys():
                if field not in extracted_data or extracted_data[field] is None:
                    if field == 'stock_name':
                        extracted_data[field] = f'股票{financial_data.get("stock_code", "unknown")}'
                    else:
                        extracted_data[field] = 0.0
            
            return extracted_data
            
        except Exception as e:
            self.logger.error(f"提取核心财务指标失败: {e}")
            # 返回默认值
            default_data = {
                'net_profit': 0.0, 'net_assets': 0.0, 'revenue': 0.0,
                'operating_cost': 0.0, 'operating_cash_flow': 0.0, 'goodwill': 0.0,
                'fixed_assets': 0.0, 'accounts_receivable': 0.0, 'other_receivables': 0.0,
                'prepaid_expenses': 0.0, 'inventory': 0.0, 'current_liabilities': 0.0,
                'short_term_debt': 0.0, 'non_current_liabilities': 0.0, 'notes_payable': 0.0,
                'long_term_debt': 0.0, 'bonds_payable': 0.0, 'cash_and_equivalents': 0.0,
                'trading_securities': 0.0, 'market_cap': 0.0,
                'stock_name': f'股票{financial_data.get("stock_code", "unknown")}'
            }
            return default_data

    async def get_data_source_status(self) -> Dict[str, Any]:
        """
        获取数据源状态
        
        Returns:
            Dict[str, Any]: 数据源状态信息
        """
        try:
            # 测试AkShare连接
            test_result = await self.akshare_service.test_connection()
            
            return {
                'akshare': {
                    'status': 'online' if test_result['success'] else 'offline',
                    'response_time': test_result.get('response_time', 0),
                    'last_check': datetime.utcnow().isoformat(),
                    'error': test_result.get('error')
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取数据源状态失败: {e}")
            return {
                'akshare': {
                    'status': 'unknown',
                    'error': str(e),
                    'last_check': datetime.utcnow().isoformat()
                }
            }

    def get_supported_indicators(self) -> List[str]:
        """
        获取支持的19项核心指标列表
        
        Returns:
            List[str]: 指标名称列表
        """
        return [
            'net_profit', 'net_assets', 'revenue', 'operating_cost', 'operating_cash_flow',
            'goodwill', 'fixed_assets', 'accounts_receivable', 'other_receivables',
            'prepaid_expenses', 'inventory', 'current_liabilities', 'short_term_debt',
            'non_current_liabilities', 'notes_payable', 'long_term_debt', 'bonds_payable',
            'cash_and_equivalents', 'trading_securities'
        ]


# 创建单例实例
magic_sort_data_fetcher = MagicSortDataFetcher()