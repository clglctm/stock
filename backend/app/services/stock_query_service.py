"""
股票查询服务 - 轻量级只读查询
职责：并行获取股票数据，不保存不缓存
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
import pandas as pd
import akshare as ak

from app.services.akshare_service import AkShareService
from app.services.trading_data_cache_service import TradingDataCacheService
from app.services.tushare_service import TushareService, TushareTokenMissingError, TushareServiceError
from app.services.baostock_service import BaostockService

logger = logging.getLogger(__name__)


class StockQueryService:
    """
    轻量级股票查询服务
    - 职责：只读查询，不保存数据，不缓存
    - 特性：并行获取4个数据源，快速返回
    """
    
    CORE_FIELDS = [
        'closing_price', 'highest_price', 'lowest_price', 'trading_volume',
        'market_cap', 'net_profit', 'fixed_assets',
        'accounts_receivable', 'other_receivables', 'prepaid_expenses', 'inventory',
        'current_liabilities', 'short_term_debt', 'non_current_liabilities',
        'notes_payable', 'long_term_debt', 'bonds_payable',
        'cash_and_equivalents', 'trading_securities'
    ]

    # 类常量 - 资产负债表字段映射（19项核心数据）
    BALANCE_SHEET_FIELD_MAPPINGS = [
        # 现金资产（银行股用"现金及存放中央银行款项"，普通股用"货币资金"）
        (['现金及存放中央银行款项', '货币资金'], 'cash_and_equivalents'),
        (['交易性金融资产'], 'trading_securities'),
        # 流动资产
        (['应收账款'], 'accounts_receivable'),
        (['其他应收款'], 'other_receivables'),
        (['预付账款', '预付款项'], 'prepaid_expenses'),
        (['存货'], 'inventory'),
        # 固定资产
        (['固定资产净额', '固定资产及清理合计', '固定资产合计'], 'fixed_assets'),
        # 流动负债
        (['流动负债合计'], 'current_liabilities'),
        (['短期借款'], 'short_term_debt'),
        (['一年内到期的非流动负债'], 'non_current_liabilities'),
        # 长期负债
        (['应付票据'], 'notes_payable'),
        (['长期借款'], 'long_term_debt'),
        (['应付债券'], 'bonds_payable'),
    ]
    
    # 类常量 - 净利润字段候选列表
    PROFIT_FIELDS = ['净利润', '归属于母公司所有者的净利润', '归属于母公司股东的净利润', '归母净利润']
    
    # 类常量 - 并行任务名称
    TASK_NAMES = ['实时行情', '总市值', '资产负债表', '利润表']
    
    def __init__(self, db: Session):
        """
        初始化服务
        
        Args:
            db: 数据库会话，用于查询stocks表获取股票名称
        """
        self.db = db
        self.akshare_service = AkShareService()  # 保留作为备用（总市值等）
        self.cache_service = TradingDataCacheService(db)
        self.baostock_service = BaostockService()
        self.tushare_service: Optional[TushareService] = None
        self.tushare_unavailable_reason: Optional[str] = None
        self.source_priority: List[str] = ["akshare", "tushare"]  # 财务数据源：AkShare优先，TuShare备用
        self.trading_data_source: List[str] = ["baostock"]  # 交易数据源：Baostock
        self.timeout = 8  # 每个接口超时时间（秒）
        
        # 为查询服务配置优化的重试策略
        self.akshare_service.timeout = 10  # 10秒超时
        self.akshare_service.max_retries = 2  # 重试2次
        self.akshare_service.retry_delay = 0.5  # 0.5秒重试延迟
        
    async def query_stock_data(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        查询股票数据（主入口）
        
        Args:
            stock_code: 股票代码（6位数字）
            force_refresh: 是否强制从外部数据源获取（忽略缓存），默认False
            
        Returns:
            {
                'success': bool,
                'data': { ... 19项数据 ... },
                'message': str,
                'execution_time_ms': float
            }
        """
        start_time = time.time()
        
        try:
            refresh_mode = "强制刷新" if force_refresh else "正常模式"
            logger.info(f"[StockQuery] 开始查询股票数据: {stock_code} ({refresh_mode})")
            
            data_bundle = await self._parallel_fetch_data(stock_code, force_refresh)

            stock_name = await self._get_stock_name(stock_code, {})

            merged_data = self._merge_results(stock_code, stock_name, data_bundle)

            if force_refresh:
                details = merged_data.get('data_source_detail', [])
                if not any(detail.get('status') == 'success' for detail in details):
                    error_msg = "强制刷新模式：外部数据源获取失败，资产负债表和利润表数据均为空"
                    logger.error(f"[StockQuery] {error_msg}: {stock_code}")
                    execution_time_ms = (time.time() - start_time) * 1000
                    return {
                        'success': False,
                        'data': None,
                        'message': error_msg,
                        'execution_time_ms': execution_time_ms
                    }
            
            # 计算执行时间
            execution_time_ms = (time.time() - start_time) * 1000
            
            logger.info(f"[StockQuery] 查询完成: {stock_code} | {stock_name} | {execution_time_ms:.2f}ms")
            
            return {
                'success': True,
                'data': merged_data,
                'message': '数据获取成功',
                'execution_time_ms': execution_time_ms
            }
            
        except Exception as e:
            execution_time_ms = (time.time() - start_time) * 1000
            logger.error(f"[StockQuery] 查询失败: {stock_code} | {e} | {execution_time_ms:.2f}ms")
            
            return {
                'success': False,
                'data': None,
                'message': f'数据获取失败: {str(e)}',
                'execution_time_ms': execution_time_ms
            }
    
    async def _get_stock_name(self, stock_code: str, realtime_data: Dict) -> str:
        """
        获取股票名称（优先级策略）
        1. 从stocks表查询
        2. 从实时行情数据提取
        3. 使用默认格式
        
        Args:
            stock_code: 股票代码
            realtime_data: 实时行情数据（可能包含股票名称）
            
        Returns:
            股票名称字符串
        """
        try:
            # 策略1: 从stocks表查询
            from app.models.stock import Stock
            stock_info = self.db.query(Stock).filter(Stock.code == stock_code).first()
            if stock_info and stock_info.name:
                logger.info(f"[StockQuery] 从stocks表获取股票名称: {stock_info.name}")
                return stock_info.name
        except Exception as e:
            logger.warning(f"[StockQuery] 从stocks表查询失败: {e}")
        
        # 策略2: 从实时行情数据提取
        if realtime_data and realtime_data.get('stock_name'):
            logger.info(f"[StockQuery] 从实时行情获取股票名称: {realtime_data['stock_name']}")
            return realtime_data['stock_name']
        
        # 策略3: 使用默认格式
        default_name = f"股票{stock_code}"
        logger.warning(f"[StockQuery] 使用默认股票名称: {default_name}")
        return default_name
    
    async def _parallel_fetch_data(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        获取多数据源数据，优先使用TuShare，必要时回退AkShare
        
        Args:
            stock_code: 股票代码
            force_refresh: 是否强制从外部数据源获取（忽略缓存）
        
        Returns:
            Dict[str, Any]
        """
        refresh_mode = "强制刷新" if force_refresh else "正常模式"
        logger.info(f"[StockQuery] 获取股票数据: {stock_code} ({refresh_mode})")

        merged_data = {field: None for field in self.CORE_FIELDS}
        source_details: List[Dict[str, Any]] = []
        field_sources: Dict[str, str] = {}

        # 步骤1：获取交易数据（从Baostock）
        trading_fields = ['closing_price', 'highest_price', 'lowest_price', 'trading_volume']
        for source in self.trading_data_source:
            detail = {
                "source": source,
                "status": "skipped",
                "reason": None,
                "fields": []
            }
            try:
                if source == "baostock":
                    # 添加超时保护
                    data = await asyncio.wait_for(
                        self._fetch_from_baostock(stock_code, force_refresh),
                        timeout=self.timeout
                    )
                    if not data:
                        detail["status"] = "empty"
                    else:
                        filled_fields = self._fill_fields_from_source(merged_data, data, field_sources, source)
                        detail["status"] = "success" if filled_fields else "empty"
                        detail["fields"] = filled_fields
                else:
                    continue
            except asyncio.TimeoutError:
                detail["status"] = "failed"
                detail["reason"] = f"超时（{self.timeout}秒）"
                logger.warning(f"[StockQuery] Baostock交易数据获取超时: {stock_code}")
            except Exception as exc:
                detail["status"] = "failed"
                detail["reason"] = str(exc)
                logger.warning(f"[StockQuery] Baostock交易数据获取异常: {exc}")
            source_details.append(detail)

        # 步骤2：获取财务数据（从AkShare或TuShare）
        for source in self.source_priority:
            detail = {
                "source": source,
                "status": "skipped",
                "reason": None,
                "fields": []
            }
            try:
                # 添加超时保护，避免无限等待
                if source == "akshare":
                    data = await asyncio.wait_for(
                        self._fetch_from_akshare(stock_code, force_refresh),
                        timeout=self.timeout * 3  # 财务数据可能需要更长时间，给3倍超时
                    )
                elif source == "tushare":
                    data = await asyncio.wait_for(
                        self._fetch_from_tushare(stock_code),
                        timeout=self.timeout * 2
                    )
                else:
                    continue

                if not data:
                    detail["status"] = "empty"
                else:
                    filled_fields = self._fill_fields_from_source(merged_data, data, field_sources, source)
                    detail["status"] = "success" if filled_fields else "empty"
                    detail["fields"] = filled_fields
                    
                    # 如果已经获取到足够的数据，可以提前结束
                    if detail["status"] == "success" and len(filled_fields) > 5:
                        logger.info(f"[StockQuery] {source}已获取足够数据，跳过后续数据源")
                        break

            except asyncio.TimeoutError:
                detail["status"] = "failed"
                detail["reason"] = f"超时（{self.timeout * 3 if source == 'akshare' else self.timeout * 2}秒）"
                logger.warning(f"[StockQuery] {source}数据获取超时: {stock_code}")
            except TushareTokenMissingError as exc:
                detail["status"] = "failed"
                detail["reason"] = str(exc)
                self.tushare_unavailable_reason = str(exc)
                self.tushare_service = None
            except TushareServiceError as exc:
                detail["status"] = "failed"
                detail["reason"] = str(exc)
            except Exception as exc:
                detail["status"] = "failed"
                detail["reason"] = str(exc)
                logger.warning(f"[StockQuery] {source}数据获取异常: {exc}")

            source_details.append(detail)

        return {
            "merged": merged_data,
            "details": source_details,
            "field_sources": field_sources
        }
    
    async def _fetch_realtime_quote(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        获取实时行情（交易数据4项 + 可能的股票名称）
        
        Args:
            stock_code: 股票代码
            force_refresh: 是否强制从外部数据源获取（忽略缓存）
                - True: 只从外部数据源获取，失败时直接返回空字典，不尝试缓存
                - False: 优先从外部数据源获取，失败时尝试从缓存获取
        
        Returns:
            Dict: 包含交易数据的字典，失败时返回空字典
        """
        try:
            refresh_mode = "强制刷新" if force_refresh else "正常模式"
            logger.debug(f"[StockQuery] 获取实时行情: {stock_code} ({refresh_mode})")
            
            # 日交易数据仅从Baostock获取（不回退到AkShare）
            try:
                baostock_data = await self.baostock_service.get_stock_trading_data(stock_code)
                if baostock_data:
                    logger.info(f"[StockQuery] Baostock实时行情获取成功: {len(baostock_data)}项数据")
                    # 存储到缓存（只存储从Baostock获取的真实数据）
                    if not force_refresh:  # 强制刷新模式下不存储缓存
                        await self._store_to_cache(stock_code, baostock_data, datetime.now().strftime('%Y-%m-%d'))
                    return baostock_data
                else:
                    logger.warning(f"[StockQuery] Baostock返回空数据: {stock_code}")
            except Exception as bs_error:
                logger.warning(f"[StockQuery] Baostock API调用失败: {bs_error}")
            
            # Baostock失败时，如果强制刷新模式，直接返回空字典
            if force_refresh:
                logger.error(f"[StockQuery] 强制刷新模式：Baostock失败，直接返回空数据: {stock_code}")
                return {}
            
            # 非强制刷新模式：Baostock失败，尝试从缓存获取
            logger.info(f"[StockQuery] Baostock失败，尝试从缓存获取: {stock_code}")
            cached_data = await self._get_from_cache(stock_code)
            
            if cached_data:
                logger.info(f"[StockQuery] 缓存数据获取成功: {len(cached_data)}项数据")
                return cached_data
            
            logger.warning(f"[StockQuery] Baostock失败且缓存无数据，返回空数据")
            return {}
                
        except Exception as e:
            logger.error(f"[StockQuery] 实时行情获取异常: {e}")
            return {}
    
    async def _fetch_market_cap(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        获取总市值
        使用多种方法尝试获取，确保数据准确性
        
        Args:
            stock_code: 股票代码
            force_refresh: 是否强制从外部数据源获取（忽略缓存），此方法始终从外部获取
        """
        try:
            logger.debug(f"[StockQuery] 获取总市值: {stock_code}")
            
            # 方法1：使用实时行情API获取总市值（更准确）
            try:
                import akshare as ak
                spot_data = await self.akshare_service._make_robust_request(ak.stock_zh_a_spot_em)
                
                if not spot_data.empty:
                    stock_row = spot_data[spot_data['代码'] == stock_code]
                    if not stock_row.empty:
                        data = stock_row.iloc[0]
                        if '总市值' in data and pd.notna(data['总市值']):
                            raw_market_cap = data['总市值']
                            market_cap = self.akshare_service._parse_number(raw_market_cap)
                            if market_cap and market_cap > 0:
                                logger.info(f"[StockQuery] 实时行情API总市值获取成功: {market_cap/100000000:.2f}亿 (原始值: {raw_market_cap})")
                                return {'market_cap': market_cap}
            except Exception as e:
                logger.warning(f"[StockQuery] 实时行情API获取总市值失败: {e}")
            
            # 方法2：使用AkShareService的_fetch_market_cap方法（备用）
            try:
                market_cap = await self.akshare_service._fetch_market_cap(stock_code)
                if market_cap and market_cap > 0:
                    logger.info(f"[StockQuery] AkShareService总市值获取成功: {market_cap/100000000:.2f}亿")
                    return {'market_cap': market_cap}
            except Exception as e:
                logger.warning(f"[StockQuery] AkShareService总市值获取失败: {e}")
            
            # 所有方法都失败
            if force_refresh:
                logger.error(f"[StockQuery] 强制刷新模式：总市值获取失败: {stock_code}")
            else:
                logger.warning(f"[StockQuery] 总市值返回空: {stock_code}")
            return {}
                
        except Exception as e:
            if force_refresh:
                logger.error(f"[StockQuery] 强制刷新模式：总市值获取异常: {stock_code}, {e}")
            else:
                logger.warning(f"[StockQuery] 总市值获取失败: {e}")
            return {}  # 失败时返回空字典，不抛出异常
    
    async def _fetch_financial_abstract(self, stock_code: str) -> Dict[str, Any]:
        """
        获取财务摘要数据（使用财务摘要API替代资产负债表和利润表）
        
        Args:
            stock_code: 股票代码
            
        Returns:
            包含财务数据的字典
        """
        result = {}
        try:
            logger.debug(f"[StockQuery] 获取财务摘要: {stock_code}")
            
            # 使用财务摘要API（stock_financial_abstract_ths）
            financial_abstract = await self.akshare_service._make_robust_request(
                ak.stock_financial_abstract_ths,
                symbol=stock_code
            )
            
            if financial_abstract is None or financial_abstract.empty:
                logger.warning(f"[StockQuery] 财务摘要API返回空数据: {stock_code}")
                return result
            
            # 获取最新一期数据（按报告期排序）
            if '报告期' in financial_abstract.columns:
                financial_abstract['报告期'] = pd.to_datetime(financial_abstract['报告期'])
                financial_abstract_sorted = financial_abstract.sort_values('报告期', ascending=False)
                latest = financial_abstract_sorted.iloc[0]
            else:
                latest = financial_abstract.iloc[0]
            
            logger.debug(f"[StockQuery] 财务摘要数据日期: {latest.get('报告期', 'N/A')}")
            
            # 提取净利润
            if '净利润' in latest and pd.notna(latest['净利润']):
                value = self.akshare_service._parse_number(latest['净利润'])
                result['net_profit'] = value
                if value != 0:
                    logger.debug(f"  净利润: {value/100000000:.2f}亿")
            
            # 提取营业收入（可作为参考）
            if '营业总收入' in latest and pd.notna(latest['营业总收入']):
                value = self.akshare_service._parse_number(latest['营业总收入'])
                result['revenue'] = value
                if value != 0:
                    logger.debug(f"  营业收入: {value/100000000:.2f}亿")
            
            # 提取其他财务指标
            if '总资产' in latest and pd.notna(latest['总资产']):
                value = self.akshare_service._parse_number(latest['总资产'])
                result['total_assets'] = value
            
            if '净资产收益率' in latest and pd.notna(latest['净资产收益率']):
                roe_str = str(latest['净资产收益率'])
                if '%' in roe_str:
                    roe_value = float(roe_str.replace('%', '')) / 100
                    result['roe'] = roe_value
            
            if result:
                logger.info(f"[StockQuery] 财务摘要获取成功: {stock_code}, 数据项: {len(result)}")
            
        except Exception as e:
            logger.warning(f"[StockQuery] 财务摘要获取失败: {e}")
        
        return result
    
    async def _fetch_balance_sheet(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        获取资产负债表（14项财务数据）
        优先使用财务摘要API，如果失败则尝试原始API，最后使用TuShare
        
        Args:
            stock_code: 股票代码
            force_refresh: 是否强制从外部数据源获取（忽略缓存），此方法始终从外部获取
        """
        try:
            logger.debug(f"[StockQuery] 获取资产负债表: {stock_code}")
            
            # 方法1：优先使用财务摘要API（推荐，因为更稳定）
            try:
                abstract_data = await self._fetch_financial_abstract(stock_code)
                if abstract_data:
                    # 财务摘要API主要提供净利润等数据，资产负债表字段较少
                    # 但可以作为部分数据的来源
                    logger.info(f"[StockQuery] 财务摘要API获取到部分数据: {stock_code}")
                    # 注意：财务摘要API不包含完整的资产负债表字段，所以继续尝试其他方法
            except Exception as e:
                logger.debug(f"[StockQuery] 财务摘要API获取失败: {e}")
            
            # 方法2：尝试使用原始资产负债表API（可能失败）
            try:
                balance_sheet = await self.akshare_service._make_robust_request(
                    ak.stock_balance_sheet_by_report_em,
                    symbol=stock_code
                )
                
                if balance_sheet is None or balance_sheet.empty:
                    if force_refresh:
                        logger.error(f"[StockQuery] 强制刷新模式：AkShare资产负债表返回空: {stock_code}")
                    else:
                        logger.warning(f"[StockQuery] AkShare资产负债表返回空: {stock_code}")
                    return {}
                
                # 获取最新一期数据
                latest = balance_sheet.iloc[0]
                logger.debug(f"[StockQuery] AkShare资产负债表数据日期: {latest.get('REPORT_DATE', 'N/A')}")
                
                result = {}
                
                # 字段映射：AkShare字段 -> 系统字段
                field_mappings = {
                    'MONETARYFUNDS': 'cash_and_equivalents',
                    'TRADE_FINASSET': 'trading_securities',
                    'ACCOUNTS_RECE': 'accounts_receivable',
                    'OTHER_RECE': 'other_receivables',
                    'PREPAYMENT': 'prepaid_expenses',
                    'INVENTORY': 'inventory',
                    'FIXED_ASSET': 'fixed_assets',
                    'TOTAL_CURRENT_LIAB': 'current_liabilities',
                    'SHORT_LOAN': 'short_term_debt',
                    'NONCURRENT_LIAB_1YEAR': 'non_current_liabilities',
                    'NOTE_PAYABLE': 'notes_payable',
                    'LONG_LOAN': 'long_term_debt',
                    'BOND_PAYABLE': 'bonds_payable',
                }
                
                # 提取数据
                for api_field, our_field in field_mappings.items():
                    if api_field in latest and pd.notna(latest[api_field]):
                        value = self.akshare_service._parse_number(latest[api_field])
                        result[our_field] = value
                        if value > 0:
                            logger.debug(f"  {api_field} → {our_field}: {value/100000000:.2f}亿")
                
                if result:
                    logger.info(f"[StockQuery] AkShare资产负债表获取成功: {stock_code}, 数据项: {len(result)}")
                    return result
                else:
                    logger.warning(f"[StockQuery] AkShare资产负债表数据为空: {stock_code}")
            except Exception as e:
                logger.warning(f"[StockQuery] AkShare资产负债表获取失败: {e}")
            
            # 方法2：使用TuShare（备用）
            try:
                service = self._ensure_tushare_service()
                if service:
                    financials = await service.fetch_financials(stock_code)
                    if financials:
                        # 从TuShare的财务数据中提取资产负债表字段
                        balance_sheet_data = {}
                        balance_fields = [
                            'fixed_assets', 'accounts_receivable', 'other_receivables',
                            'prepaid_expenses', 'inventory', 'current_liabilities',
                            'short_term_debt', 'non_current_liabilities', 'notes_payable',
                            'long_term_debt', 'bonds_payable', 'cash_and_equivalents',
                            'trading_securities'
                        ]
                        for field in balance_fields:
                            if field in financials and financials[field] is not None:
                                balance_sheet_data[field] = financials[field]
                        
                        if balance_sheet_data:
                            logger.info(f"[StockQuery] TuShare资产负债表获取成功: {stock_code}, 数据项: {len(balance_sheet_data)}")
                            return balance_sheet_data
            except (TushareTokenMissingError, TushareServiceError):
                logger.debug(f"[StockQuery] TuShare不可用: {stock_code}")
            except Exception as e:
                logger.warning(f"[StockQuery] TuShare资产负债表获取失败: {e}")
            
            # 所有方法都失败
            if force_refresh:
                logger.error(f"[StockQuery] 强制刷新模式：资产负债表获取失败: {stock_code}")
            else:
                logger.warning(f"[StockQuery] 资产负债表获取失败: {stock_code}")
            return {}
                
        except Exception as e:
            if force_refresh:
                logger.error(f"[StockQuery] 强制刷新模式：资产负债表获取异常: {stock_code}, {e}")
            else:
                logger.warning(f"[StockQuery] 资产负债表获取失败: {e}")
            return {}  # 失败时返回空字典，不抛出异常
    
    async def _fetch_profit_sheet(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        获取利润表（净利润）
        优先使用财务摘要API，如果失败则尝试原始API，最后使用TuShare
        
        Args:
            stock_code: 股票代码
            force_refresh: 是否强制从外部数据源获取（忽略缓存），此方法始终从外部获取
        """
        try:
            logger.debug(f"[StockQuery] 获取利润表: {stock_code}")
            
            # 方法1：优先使用财务摘要API（推荐，因为更稳定）
            try:
                abstract_data = await self._fetch_financial_abstract(stock_code)
                if abstract_data and abstract_data.get('net_profit') is not None:
                    logger.info(f"[StockQuery] 财务摘要API获取净利润成功: {stock_code}")
                    return {'net_profit': abstract_data['net_profit']}
            except Exception as e:
                logger.debug(f"[StockQuery] 财务摘要API获取失败: {e}")
            
            # 方法2：尝试使用原始利润表API（可能失败）
            try:
                profit_sheet = await self.akshare_service._make_robust_request(
                    ak.stock_profit_sheet_by_report_em,
                    symbol=stock_code
                )
                
                if profit_sheet is None or profit_sheet.empty:
                    if force_refresh:
                        logger.error(f"[StockQuery] 强制刷新模式：AkShare利润表返回空: {stock_code}")
                    else:
                        logger.warning(f"[StockQuery] AkShare利润表返回空: {stock_code}")
                    return {}
                
                # 获取最新一期数据
                latest = profit_sheet.iloc[0]
                logger.debug(f"[StockQuery] AkShare利润表数据日期: {latest.get('REPORT_DATE', 'N/A')}")
                
                result = {}
                
                # 优先使用 PARENT_NETPROFIT（归属于母公司所有者的净利润）
                if 'PARENT_NETPROFIT' in latest and pd.notna(latest['PARENT_NETPROFIT']):
                    value = self.akshare_service._parse_number(latest['PARENT_NETPROFIT'])
                    result['net_profit'] = value
                    if value != 0:
                        logger.info(f"  PARENT_NETPROFIT → net_profit: {value/100000000:.2f}亿")
                    else:
                        logger.debug(f"  PARENT_NETPROFIT → net_profit: 0（零值）")
                # 备用：使用 NET_PROFIT（净利润）
                elif 'NET_PROFIT' in latest and pd.notna(latest['NET_PROFIT']):
                    value = self.akshare_service._parse_number(latest['NET_PROFIT'])
                    result['net_profit'] = value
                    if value != 0:
                        logger.info(f"  NET_PROFIT → net_profit: {value/100000000:.2f}亿")
                    else:
                        logger.debug(f"  NET_PROFIT → net_profit: 0（零值）")
                else:
                    result['net_profit'] = None
                    logger.debug("  未找到净利润数据，设置为None")
                
                if result.get('net_profit') is not None:
                    logger.info(f"[StockQuery] AkShare利润表获取成功: {stock_code}")
                    return result
                else:
                    logger.warning(f"[StockQuery] AkShare利润表数据为空: {stock_code}")
            except Exception as e:
                logger.warning(f"[StockQuery] AkShare利润表获取失败: {e}")
            
            # 方法2：使用TuShare（备用）
            try:
                service = self._ensure_tushare_service()
                if service:
                    financials = await service.fetch_financials(stock_code)
                    if financials and financials.get('net_profit') is not None:
                        logger.info(f"[StockQuery] TuShare利润表获取成功: {stock_code}")
                        return {'net_profit': financials['net_profit']}
            except (TushareTokenMissingError, TushareServiceError):
                logger.debug(f"[StockQuery] TuShare不可用: {stock_code}")
            except Exception as e:
                logger.warning(f"[StockQuery] TuShare利润表获取失败: {e}")
            
            # 所有方法都失败
            if force_refresh:
                logger.error(f"[StockQuery] 强制刷新模式：利润表获取失败: {stock_code}")
            else:
                logger.warning(f"[StockQuery] 利润表获取失败: {stock_code}")
            return {}
                
        except Exception as e:
            if force_refresh:
                logger.error(f"[StockQuery] 强制刷新模式：利润表获取异常: {stock_code}, {e}")
            else:
                logger.warning(f"[StockQuery] 利润表获取失败: {e}")
            return {}  # 失败时返回空字典，不抛出异常
    
    def _merge_results(
        self,
        stock_code: str,
        stock_name: str,
        bundle: Dict[str, Any]
    ) -> Dict[str, Any]:
        merged_fields = bundle.get("merged", {})
        field_sources = bundle.get("field_sources", {})
        details = bundle.get("details", [])

        merged_data = {
            'stock_code': stock_code,
            'stock_name': stock_name,
            'timestamp': datetime.now().isoformat(),
            'data_source': self._summarize_sources(field_sources),
            'data_source_detail': details,
            'field_sources': field_sources
        }

        for field in self.CORE_FIELDS:
            merged_data[field] = merged_fields.get(field)

        data_fields = [field for field in self.CORE_FIELDS]
        available_count = sum(1 for field in data_fields if merged_data[field] not in (None,))
        logger.info(f"[StockQuery] 数据合并完成: {stock_code} | {available_count}/{len(data_fields)} 项")

        return merged_data

    async def _store_to_cache(self, stock_code: str, trading_data: Dict[str, Any], date_str: str = None) -> bool:
        """
        将交易数据存储到缓存
        
        Args:
            stock_code: 股票代码
            trading_data: 交易数据
            date_str: 日期字符串
            
        Returns:
            bool: 存储是否成功
        """
        try:
            # 如果没有提供日期，使用今天
            if not date_str:
                date_str = datetime.now().strftime('%Y-%m-%d')
            
            # 准备缓存数据
            cache_data = {
                'date': datetime.strptime(date_str, '%Y-%m-%d').date(),
                'closing_price': trading_data.get('closing_price'),
                'highest_price': trading_data.get('highest_price'),
                'lowest_price': trading_data.get('lowest_price'),
                'trading_volume': trading_data.get('trading_volume'),
                'opening_price': trading_data.get('opening_price')
            }
            
            # 存储到缓存
            success = await self.cache_service.store_trading_data(
                stock_code=stock_code,
                trading_data=cache_data,
                data_source="baostock",  # 使用Baostock作为数据源
                confidence_score=1.0
            )
            
            if success:
                logger.debug(f"[StockQuery] 交易数据已缓存: {stock_code}")
            else:
                logger.warning(f"[StockQuery] 交易数据缓存失败: {stock_code}")
                
            return success
            
        except Exception as e:
            logger.error(f"[StockQuery] 存储到缓存异常: {stock_code}, 错误: {e}")
            return False
    
    async def _get_from_cache(self, stock_code: str) -> Dict[str, Any]:
        """
        从缓存获取交易数据
        
        Args:
            stock_code: 股票代码
            
        Returns:
            Dict: 交易数据，如果没有则返回空字典
        """
        try:
            cached_data = await self.cache_service.get_latest_trading_data(stock_code, days_back=30)
            
            if cached_data:
                # 转换为StockQueryService期望的格式
                result = {}
                if cached_data.get('closing_price'):
                    result['closing_price'] = cached_data['closing_price']
                if cached_data.get('highest_price'):
                    result['highest_price'] = cached_data['highest_price']
                if cached_data.get('lowest_price'):
                    result['lowest_price'] = cached_data['lowest_price']
                if cached_data.get('trading_volume'):
                    result['trading_volume'] = cached_data['trading_volume']
                
                logger.debug(f"[StockQuery] 从缓存获取数据: {stock_code}, 日期: {cached_data.get('date')}")
                return result
            else:
                logger.debug(f"[StockQuery] 缓存中无数据: {stock_code}")
                return {}
                
        except Exception as e:
            logger.error(f"[StockQuery] 从缓存获取数据异常: {stock_code}, 错误: {e}")
            return {}

    async def _fetch_from_baostock(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        从Baostock获取股票交易数据（仅交易数据，不包含财务数据）
        
        Baostock提供：
        - 交易数据（4项）：收盘价、最高价、最低价、成交量
        
        注意：财务数据从TuShare或AkShare获取，Baostock仅用于交易数据
        
        Args:
            stock_code: 股票代码
            force_refresh: 是否强制刷新（Baostock始终从外部获取，此参数暂不使用）
            
        Returns:
            Dict[str, Any]: 包含交易数据的字典
        """
        try:
            logger.debug(f"[StockQuery] 从Baostock获取交易数据: {stock_code}")
            
            # 仅获取交易数据
            trading_data = await self.baostock_service.get_stock_trading_data(stock_code)
            
            if trading_data:
                logger.info(f"[StockQuery] Baostock交易数据获取成功: {stock_code}, 数据项: {len(trading_data)}")
                return trading_data
            else:
                logger.warning(f"[StockQuery] Baostock交易数据为空: {stock_code}")
                return {}
                
        except Exception as e:
            logger.warning(f"[StockQuery] Baostock交易数据获取失败: {stock_code}, 错误: {e}")
            return {}  # 失败时返回空字典，不抛出异常，让其他数据源继续尝试
    
    async def _fetch_from_tushare(self, stock_code: str) -> Dict[str, Any]:
        """优先使用 TuShare 获取完整数据。"""

        try:
            service = self._ensure_tushare_service()
            if service is None:
                return {}

            trade = await service.fetch_realtime_trade(stock_code)
            market_cap = await service.fetch_market_cap(stock_code)
            financials = await service.fetch_financials(stock_code)

            merged: Dict[str, Any] = {**trade, **financials}
            if market_cap is not None:
                merged['market_cap'] = market_cap

            if any(value not in (None, 0) for value in merged.values()):
                logger.info(f"[StockQuery] TuShare 数据获取成功: {stock_code}")
                self.tushare_unavailable_reason = None
                return merged

            logger.warning(f"[StockQuery] TuShare 数据为空: {stock_code}")
            return {}
        except TushareTokenMissingError:
            raise
        except TushareServiceError:
            raise
        except Exception as exc:
            raise TushareServiceError(str(exc))

    async def _fetch_from_akshare(self, stock_code: str, force_refresh: bool) -> Dict[str, Any]:
        """
        从AkShare获取财务数据（总市值、财务摘要、资产负债表、利润表）
        
        注意：优先使用财务摘要API（更稳定），如果失败则尝试原始API
        交易数据由Baostock提供
        """
        try:
            logger.debug(f"[StockQuery] 从AkShare获取财务数据: {stock_code}")
            
            # 并行获取总市值、财务摘要、资产负债表、利润表
            tasks = [
                asyncio.wait_for(self._fetch_market_cap(stock_code, force_refresh), timeout=self.timeout),
                asyncio.wait_for(self._fetch_financial_abstract(stock_code), timeout=self.timeout),
                asyncio.wait_for(self._fetch_balance_sheet_akshare(stock_code, force_refresh), timeout=self.timeout),
                asyncio.wait_for(self._fetch_profit_sheet_akshare(stock_code, force_refresh), timeout=self.timeout),
            ]

            results = await asyncio.gather(*tasks, return_exceptions=True)

            market_cap_data = results[0] if not isinstance(results[0], Exception) else {}
            financial_abstract = results[1] if not isinstance(results[1], Exception) else {}
            balance_sheet = results[2] if not isinstance(results[2], Exception) else {}
            profit = results[3] if not isinstance(results[3], Exception) else {}

            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    task_names = ['总市值', '财务摘要', '资产负债表', '利润表']
                    logger.warning(f"[StockQuery] {task_names[i]}获取失败: {result}")

            data: Dict[str, Any] = {}

            # 总市值
            if market_cap_data and market_cap_data.get('market_cap'):
                data['market_cap'] = market_cap_data.get('market_cap')

            # 财务摘要数据（优先使用，包含净利润等关键数据）
            if financial_abstract:
                # 净利润（财务摘要API的主要数据）
                if financial_abstract.get('net_profit') is not None:
                    data['net_profit'] = financial_abstract.get('net_profit')
                # 营业收入
                if financial_abstract.get('revenue') is not None:
                    data['revenue'] = financial_abstract.get('revenue')
                # ROE
                if financial_abstract.get('roe') is not None:
                    data['roe'] = financial_abstract.get('roe')
                # 总资产
                if financial_abstract.get('total_assets') is not None:
                    data['total_assets'] = financial_abstract.get('total_assets')
                logger.info(f"[StockQuery] 财务摘要数据已合并: {stock_code}")

            # 资产负债表数据（如果财务摘要API没有提供，尝试原始API）
            if balance_sheet:
                for field in [
                    'fixed_assets', 'accounts_receivable', 'other_receivables',
                    'prepaid_expenses', 'inventory', 'current_liabilities',
                    'short_term_debt', 'non_current_liabilities', 'notes_payable',
                    'long_term_debt', 'bonds_payable', 'cash_and_equivalents',
                    'trading_securities'
                ]:
                    # 如果财务摘要已提供该字段，则不覆盖
                    if field not in data:
                        value = balance_sheet.get(field)
                        if value is not None:
                            data[field] = value

            # 利润表数据（如果财务摘要API没有提供净利润，尝试原始API）
            if profit and profit.get('net_profit') is not None:
                # 如果财务摘要已提供净利润，则不覆盖
                if 'net_profit' not in data:
                    data['net_profit'] = profit.get('net_profit')

            logger.info(f"[StockQuery] AkShare财务数据获取完成: {stock_code}, 数据项: {len(data)}")
            return data
        except Exception as e:
            logger.warning(f"[StockQuery] AkShare财务数据获取失败: {stock_code}, 错误: {e}")
            return {}
    
    async def _fetch_balance_sheet_akshare(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        直接从AkShare获取资产负债表（不尝试TuShare，避免递归）
        """
        try:
            logger.debug(f"[StockQuery] 从AkShare获取资产负债表: {stock_code}")
            balance_sheet = await self.akshare_service._make_robust_request(
                ak.stock_balance_sheet_by_report_em,
                symbol=stock_code
            )
            
            if balance_sheet is None or balance_sheet.empty:
                logger.warning(f"[StockQuery] AkShare资产负债表返回空: {stock_code}")
                return {}
            
            # 获取最新一期数据
            latest = balance_sheet.iloc[0]
            
            # 调试：打印所有字段名
            logger.info(f"[StockQuery] AkShare资产负债表字段列表: {list(latest.index)[:20]}")
            logger.info(f"[StockQuery] AkShare资产负债表数据示例: {dict(list(latest.items())[:10])}")
            
            result = {}
            
            # 字段映射：AkShare字段 -> 系统字段
            field_mappings = {
                'MONETARYFUNDS': 'cash_and_equivalents',
                'TRADE_FINASSET': 'trading_securities',
                'ACCOUNTS_RECE': 'accounts_receivable',
                'OTHER_RECE': 'other_receivables',
                'PREPAYMENT': 'prepaid_expenses',
                'INVENTORY': 'inventory',
                'FIXED_ASSET': 'fixed_assets',
                'TOTAL_CURRENT_LIAB': 'current_liabilities',
                'SHORT_LOAN': 'short_term_debt',
                'NONCURRENT_LIAB_1YEAR': 'non_current_liabilities',
                'NOTE_PAYABLE': 'notes_payable',
                'LONG_LOAN': 'long_term_debt',
                'BOND_PAYABLE': 'bonds_payable',
            }
            
            # 提取数据
            matched_count = 0
            for api_field, our_field in field_mappings.items():
                if api_field in latest:
                    raw_value = latest[api_field]
                    if pd.notna(raw_value):
                        try:
                            value = self.akshare_service._parse_number(raw_value)
                            result[our_field] = value
                            matched_count += 1
                            if value > 0:
                                logger.info(f"  {api_field} → {our_field}: {value/100000000:.2f}亿")
                            else:
                                logger.debug(f"  {api_field} → {our_field}: 0（零值）")
                        except Exception as e:
                            logger.warning(f"  字段 {api_field} 解析失败: {raw_value}, 错误: {e}")
                    else:
                        logger.debug(f"  字段 {api_field} 值为空")
                else:
                    logger.debug(f"  字段 {api_field} 不存在")
            
            if matched_count > 0:
                logger.info(f"[StockQuery] AkShare资产负债表获取成功: {stock_code}, 匹配字段: {matched_count}/{len(field_mappings)}")
            else:
                logger.warning(f"[StockQuery] AkShare资产负债表未匹配到任何字段: {stock_code}")
                # 打印所有可用字段供调试
                logger.warning(f"[StockQuery] 所有可用字段: {list(latest.index)}")
            
            return result
        except Exception as e:
            logger.error(f"[StockQuery] AkShare资产负债表获取失败: {stock_code}, 错误: {e}")
            import traceback
            logger.error(f"[StockQuery] 错误堆栈: {traceback.format_exc()}")
            return {}
    
    async def _fetch_profit_sheet_akshare(self, stock_code: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        直接从AkShare获取利润表
        优先使用财务摘要API，如果失败则尝试原始API
        """
        try:
            logger.debug(f"[StockQuery] 从AkShare获取利润表: {stock_code}")
            
            # 方法1：优先使用财务摘要API（更稳定）
            try:
                abstract_data = await self._fetch_financial_abstract(stock_code)
                if abstract_data and abstract_data.get('net_profit') is not None:
                    logger.info(f"[StockQuery] 财务摘要API获取净利润成功: {stock_code}")
                    return {'net_profit': abstract_data['net_profit']}
            except Exception as e:
                logger.debug(f"[StockQuery] 财务摘要API获取失败，尝试原始API: {e}")
            
            # 方法2：尝试使用原始利润表API（可能失败）
            from app.core.exceptions import IPBannedException
            
            try:
                profit_sheet = await self.akshare_service._make_robust_request(
                    ak.stock_profit_sheet_by_report_em,
                    symbol=stock_code
                )
            except IPBannedException as ban_error:
                logger.warning(f"[StockQuery] AkShare IP被封禁，利润表获取失败: {ban_error}")
                # 自动降级到TuShare
                if self.tushare_service:
                    try:
                        logger.info(f"[StockQuery] 尝试使用TuShare获取利润表: {stock_code}")
                        # TuShare使用_fetch_income内部方法获取净利润
                        tushare_data = await self.tushare_service._fetch_income(stock_code)
                        if tushare_data:
                            logger.info(f"[StockQuery] TuShare利润表获取成功: {stock_code}")
                            return tushare_data
                    except Exception as ts_error:
                        logger.warning(f"[StockQuery] TuShare利润表获取失败: {ts_error}")
                raise ban_error  # 如果TuShare也失败，抛出原始异常
            
            if profit_sheet is None or profit_sheet.empty:
                logger.warning(f"[StockQuery] AkShare利润表返回空: {stock_code}")
                return {}
            
            # 获取最新一期数据
            latest = profit_sheet.iloc[0]
            
            # 调试：打印所有字段名
            logger.info(f"[StockQuery] AkShare利润表字段列表: {list(latest.index)[:20]}")
            logger.info(f"[StockQuery] AkShare利润表数据示例: {dict(list(latest.items())[:10])}")
            
            result = {}
            
            # 优先使用 PARENT_NETPROFIT（归属于母公司所有者的净利润）
            if 'PARENT_NETPROFIT' in latest and pd.notna(latest['PARENT_NETPROFIT']):
                raw_value = latest['PARENT_NETPROFIT']
                value = self.akshare_service._parse_number(raw_value)
                result['net_profit'] = value
                logger.info(f"  PARENT_NETPROFIT → net_profit: {value/100000000:.2f}亿 (原始值: {raw_value})")
            # 备用：使用 NET_PROFIT（净利润）
            elif 'NET_PROFIT' in latest and pd.notna(latest['NET_PROFIT']):
                raw_value = latest['NET_PROFIT']
                value = self.akshare_service._parse_number(raw_value)
                result['net_profit'] = value
                logger.info(f"  NET_PROFIT → net_profit: {value/100000000:.2f}亿 (原始值: {raw_value})")
            else:
                logger.warning(f"[StockQuery] 未找到净利润字段，可用字段: {list(latest.index)[:30]}")
            
            if result:
                logger.info(f"[StockQuery] AkShare利润表获取成功: {stock_code}")
            else:
                logger.warning(f"[StockQuery] AkShare利润表未获取到净利润: {stock_code}")
            
            return result
        except Exception as e:
            logger.error(f"[StockQuery] AkShare利润表获取失败: {stock_code}, 错误: {e}")
            import traceback
            logger.error(f"[StockQuery] 错误堆栈: {traceback.format_exc()}")
            return {}

    def _ensure_tushare_service(self) -> Optional[TushareService]:
        if self.tushare_service is not None:
            return self.tushare_service

        if self.tushare_unavailable_reason:
            raise TushareTokenMissingError(self.tushare_unavailable_reason)

        try:
            self.tushare_service = TushareService()
            self.tushare_unavailable_reason = None
            return self.tushare_service
        except TushareTokenMissingError as exc:
            self.tushare_unavailable_reason = str(exc)
            raise
        except Exception as exc:
            raise TushareServiceError(str(exc))

    def _fill_fields_from_source(
        self,
        merged_data: Dict[str, Any],
        source_data: Dict[str, Any],
        field_sources: Dict[str, str],
        source: str
    ) -> List[str]:
        filled_fields: List[str] = []
        for field, value in source_data.items():
            if field not in merged_data or value in (None, ''):
                continue
            if merged_data[field] is None:
                merged_data[field] = value
                field_sources[field] = source
                filled_fields.append(field)
        return filled_fields

    def _summarize_sources(self, field_sources: Dict[str, str]) -> str:
        if not field_sources:
            if self.tushare_unavailable_reason:
                return "unknown (tushare_unavailable)"
            return "unknown"
        unique_sources = sorted(set(field_sources.values()))
        return "+".join(unique_sources)

