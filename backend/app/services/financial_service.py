"""
财务数据服务（简化版）
=====================

核心功能：
- 获取股票财务数据
- 计算ROC和ROE指标
- 数据验证和格式化

作者: 股票分析大师团队
版本: v3.0 (简化版)
创建时间: 2025-09-13
"""

import asyncio
import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.financial import StockDataDetail, ROC, ROE, MagicSort
from app.core.exceptions import FinancialDataError

logger = logging.getLogger(__name__)


class FinancialDataService:
    """财务数据服务类（简化版）"""
    
    def __init__(self, db: Session = None):
        self.db = db
        # 数据源通过data_source_manager统一管理
        logger.info("财务数据服务初始化完成")
    
    async def get_financial_data_view_only(
        self, 
        stock_code: str, 
        stock_name: str = None
    ) -> Dict[str, Any]:
        """只读查询财务数据（不保存到数据库）"""
        try:
            logger.info(f"开始只读查询财务数据: {stock_code}")
            
            # 验证股票代码
            if not self.validate_stock_code(stock_code):
                raise FinancialDataError("无效的股票代码")
            
            # 使用AkShare获取真实数据
            from app.services.akshare_service import AkShareService
            akshare_service = AkShareService()
            
            # 获取真实财务数据
            formatted_data = await akshare_service.get_financial_data(stock_code)
            
            # 记录AkShare返回的关键数据
            logger.info(f"AkShare返回数据: stock_code={formatted_data.get('stock_code')}, stock_name={formatted_data.get('stock_name')}, closing_price={formatted_data.get('closing_price')}, trading_volume={formatted_data.get('trading_volume')}")
            
            # 修正股票名称：优先使用stocks表中的正确名称
            try:
                from app.models.stock import Stock
                stock_info = self.db.query(Stock).filter(Stock.code == stock_code).first()
                if stock_info and stock_info.name:
                    # 使用stocks表的正确名称覆盖AkShare可能错误的名称
                    akshare_stock_name = formatted_data.get('stock_name', '')
                    if akshare_stock_name != stock_info.name:
                        logger.warning(f"修正股票名称: {stock_code}, AkShare返回'{akshare_stock_name}' -> stocks表'{stock_info.name}'")
                        formatted_data['stock_name'] = stock_info.name
                    else:
                        logger.info(f"股票名称一致: {stock_code} - {stock_info.name}")
            except Exception as name_fix_error:
                logger.warning(f"修正股票名称失败，使用AkShare返回的名称: {name_fix_error}")
            
            # 添加消息
            formatted_data['message'] = f'✅ 成功获取{stock_code}的财务数据，数据来源：AkShare'
            
            logger.info(f"只读查询财务数据成功: {stock_code}, 最终数据: stock_name={formatted_data.get('stock_name')}, market_cap={formatted_data.get('market_cap')}, net_profit={formatted_data.get('net_profit')}")
            return {
                'success': True,
                'data': formatted_data,
                'data_source': 'akshare',
                'message': '财务数据查询成功'
            }
            
        except Exception as e:
            logger.error(f"只读查询财务数据失败: {e}")
            return {
                'success': False,
                'data': None,
                'message': f"查询财务数据失败: {str(e)}"
            }
    
    async def get_financial_data(
        self, 
        stock_code: str, 
        stock_name: str = None,
        force_refresh: bool = False
    ) -> Dict[str, Any]:
        """获取财务数据"""
        try:
            logger.info(f"开始获取财务数据: {stock_code}, force_refresh: {force_refresh}")
            
            # 验证股票代码
            if not self.validate_stock_code(stock_code):
                raise FinancialDataError("无效的股票代码")
            
            
            # 使用AkShare获取真实数据（集成防护机制）
            logger.info(f"开始从AkShare获取真实财务数据: {stock_code}")
            
            from app.services.akshare_service import AkShareService
            from app.core.exceptions import IPBannedException
            
            # 初始化AkShareService，传入db以启用缓存功能
            akshare_service = AkShareService(db=self.db)
            
            # 获取真实财务数据，如果IP被封禁则自动降级到TuShare
            try:
                formatted_data = await akshare_service.get_financial_data(stock_code)
            except IPBannedException as ban_error:
                logger.warning(f"AkShare IP被封禁，尝试使用TuShare作为备用数据源: {ban_error}")
                # 自动降级到TuShare
                try:
                    from app.services.tushare_service import TushareService, TushareTokenMissingError, TushareServiceError
                    tushare_service = TushareService()
                    # TuShare使用fetch_financials方法获取财务数据
                    tushare_data = await tushare_service.fetch_financials(stock_code)
                    if tushare_data:
                        # 转换为系统格式
                        formatted_data = {
                            'stock_code': stock_code,
                            'stock_name': None,  # TuShare不提供股票名称
                            **tushare_data,
                            'data_source': 'tushare',
                            'timestamp': datetime.now().isoformat()
                        }
                        logger.info(f"TuShare财务数据获取成功: {stock_code}, 数据项: {len(tushare_data)}")
                    else:
                        raise Exception("TuShare返回空数据")
                except TushareTokenMissingError:
                    logger.error(f"TuShare未配置Token，无法作为备用数据源")
                    raise Exception(f"财务数据获取失败：AkShare IP被封禁，TuShare未配置")
                except Exception as tushare_error:
                    logger.error(f"TuShare财务数据获取也失败: {tushare_error}")
                    raise Exception(f"财务数据获取失败：AkShare IP被封禁，TuShare也失败: {tushare_error}")
            
            # 修正股票名称：优先使用stocks表中的正确名称
            try:
                from app.models.stock import Stock
                stock_info = self.db.query(Stock).filter(Stock.code == stock_code).first()
                if stock_info and stock_info.name:
                    # 使用stocks表的正确名称覆盖AkShare可能错误的名称
                    akshare_stock_name = formatted_data.get('stock_name', '')
                    if akshare_stock_name != stock_info.name:
                        logger.warning(f"修正股票名称: {stock_code}, AkShare返回'{akshare_stock_name}' -> stocks表'{stock_info.name}'")
                        formatted_data['stock_name'] = stock_info.name
                    else:
                        logger.info(f"股票名称一致: {stock_code} - {stock_info.name}")
            except Exception as name_fix_error:
                logger.warning(f"修正股票名称失败，使用AkShare返回的名称: {name_fix_error}")
            
            # 计算ROC和ROE指标
            formatted_data = self._calculate_metrics(formatted_data)
            
            # 保存财务数据到数据库
            await self._save_financial_data(formatted_data)
            
            # 同时获取K线数据
            try:
                logger.info(f"开始获取K线数据: {stock_code}")
                kline_data = await akshare_service.get_kline_data(stock_code, period="daily", limit=100)
                
                # 保存K线数据到数据库
                if kline_data.get('data'):
                    await self._save_kline_data(stock_code, "daily", kline_data['data'])
                    logger.info(f"K线数据获取并保存成功: {stock_code}, 数据量: {len(kline_data['data'])}")
                else:
                    logger.warning(f"未获取到K线数据: {stock_code}")
                    
            except Exception as kline_error:
                logger.warning(f"获取K线数据失败: {stock_code}, 错误: {kline_error}")
                # K线数据获取失败不影响财务数据的主流程
            
            # 添加消息
            refresh_msg = "（强制刷新）" if force_refresh else ""
            formatted_data['message'] = f'✅ 成功获取{stock_code}的真实财务数据{refresh_msg}，数据来源：AkShare'
            
            logger.info(f"财务数据获取成功: {stock_code}")
            return {
                'success': True,
                'data': formatted_data,
                'message': '财务数据获取成功',
                'force_refresh': force_refresh
            }
            
        except Exception as e:
            logger.error(f"获取财务数据失败: {e}")
            return {
                'success': False,
                'data': None,
                'message': f"获取财务数据失败: {str(e)}"
            }
    
    def validate_stock_code(self, stock_code: str) -> bool:
        """验证股票代码格式"""
        if not stock_code or len(stock_code) < 6:
            return False
        
        # 简单验证：6位数字
        try:
            int(stock_code)
            return len(stock_code) == 6
        except ValueError:
            return False
    
    def _format_financial_data(self, data: Dict[str, Any], stock_code: str, stock_name: str = None) -> Dict[str, Any]:
        """格式化财务数据"""
        return {
            'stock_code': stock_code,
            'stock_name': stock_name or stock_code,
            'market_cap': data.get('market_cap', 0),
            'net_profit': data.get('net_profit', 0),
            'total_assets': data.get('total_assets', 0),
            'total_liabilities': data.get('total_liabilities', 0),
            'revenue': data.get('revenue', 0),
            'gross_profit': data.get('gross_profit', 0),
            'operating_profit': data.get('operating_profit', 0),
            'cash_flow': data.get('cash_flow', 0),
            'debt_ratio': data.get('debt_ratio', 0),
            'current_ratio': data.get('current_ratio', 0),
            'quick_ratio': data.get('quick_ratio', 0),
            'gross_margin': data.get('gross_margin', 0),
            'net_margin': data.get('net_margin', 0),
            'roe': data.get('roe', 0),
            'roa': data.get('roa', 0),
            'pe_ratio': data.get('pe_ratio', 0),
            'pb_ratio': data.get('pb_ratio', 0),
            'data_source': 'akshare',
            'updated_at': datetime.now().isoformat()
        }
    
    def _calculate_metrics(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """计算财务指标（已移除简化ROC/ROE计算，请使用神奇排序功能获取准确结果）"""
        # ROC和ROE计算已移至神奇排序系统，使用精确公式
        # 如需ROC/ROE计算结果，请使用"加入神奇排序"功能
        return data
    
    async def _save_financial_data(self, data: Dict[str, Any]):
        """保存财务数据到数据库"""
        try:
            # 保存基础财务数据
            stock_detail = StockDataDetail(
                stock_code=data['stock_code'],
                stock_name=data['stock_name'],
                market_cap=data.get('market_cap', 0),
                net_profit=data.get('net_profit', 0),
                revenue=data.get('revenue', 0),
                fixed_assets=data.get('fixed_assets', 0),
                accounts_receivable=data.get('accounts_receivable', 0),
                other_receivables=data.get('other_receivables', 0),
                prepaid_expenses=data.get('prepaid_expenses', 0),
                inventory=data.get('inventory', 0),
                current_liabilities=data.get('current_liabilities', 0),
                short_term_debt=data.get('short_term_debt', 0),
                non_current_liabilities=data.get('non_current_liabilities', 0),
                notes_payable=data.get('notes_payable', 0),
                long_term_debt=data.get('long_term_debt', 0),
                bonds_payable=data.get('bonds_payable', 0),
                cash_and_equivalents=data.get('cash_and_equivalents', 0),
                trading_securities=data.get('trading_securities', 0),
                closing_price=data.get('closing_price', 0),
                highest_price=data.get('highest_price', 0),
                lowest_price=data.get('lowest_price', 0),
                trading_volume=data.get('trading_volume', 0),
                turnover=data.get('turnover', 0),
                change_percent=data.get('change_percent', 0),
                industry=data.get('industry', '未知'),
                pe_ratio=data.get('pe_ratio', 0),
                pb_ratio=data.get('pb_ratio', 0),
                data_source=data.get('data_source', 'akshare'),
                data_quality_score=data.get('data_quality_score', 0.95),  # 改为0.95，符合DECIMAL(3,2)格式
                data_freshness=datetime.now()
            )
            
            # 检查是否已存在记录，如果存在则更新，否则插入
            existing_record = self.db.query(StockDataDetail).filter(
                StockDataDetail.stock_code == data['stock_code']
            ).first()
            
            if existing_record:
                # 更新现有记录
                for key, value in data.items():
                    if hasattr(existing_record, key):
                        setattr(existing_record, key, value)
                existing_record.data_freshness = datetime.now()
                self.db.commit()
                logger.info(f"财务数据更新成功: {data['stock_code']}")
            else:
                # 插入新记录
                self.db.add(stock_detail)
                self.db.commit()
                logger.info(f"财务数据保存成功: {data['stock_code']}")
            
            # ROC、ROE和神奇排序记录由神奇排序系统管理，财务服务不再创建这些记录
            # 财务服务只负责保存基础财务数据到StockDataDetail表
            logger.info(f"财务数据保存完成: {data['stock_code']}")
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"保存财务数据失败: {e}")
            raise
    
    async def _save_kline_data(self, stock_code: str, period: str, kline_data: List[Dict[str, Any]]):
        """保存K线数据到数据库"""
        try:
            from app.models.stock import StockKlineData
            from datetime import datetime
            
            saved_count = 0
            
            for data_item in kline_data:
                # 检查数据是否已存在
                existing_record = self.db.query(StockKlineData).filter(
                    StockKlineData.stock_code == stock_code,
                    StockKlineData.period == period,
                    StockKlineData.trade_date == data_item['trade_date']
                ).first()
                
                if existing_record:
                    # 更新现有记录
                    existing_record.open_price = data_item.get('open_price', 0)
                    existing_record.close_price = data_item.get('close_price', 0)
                    existing_record.high_price = data_item.get('high_price', 0)
                    existing_record.low_price = data_item.get('low_price', 0)
                    existing_record.volume = data_item.get('volume', 0)
                    existing_record.turnover = data_item.get('turnover', 0)
                    existing_record.updated_at = datetime.now()
                else:
                    # 创建新记录
                    new_record = StockKlineData(
                        stock_code=stock_code,
                        period=period,
                        trade_date=data_item['trade_date'],
                        open_price=data_item.get('open_price', 0),
                        close_price=data_item.get('close_price', 0),
                        high_price=data_item.get('high_price', 0),
                        low_price=data_item.get('low_price', 0),
                        volume=data_item.get('volume', 0),
                        turnover=data_item.get('turnover', 0),
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    self.db.add(new_record)
                
                saved_count += 1
            
            # 提交事务
            self.db.commit()
            logger.info(f"K线数据保存成功: {stock_code}, 保存数量: {saved_count}")
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"保存K线数据失败: {e}")
            raise Exception(f"保存K线数据失败: {str(e)}")
    
    async def get_magic_sort_results(
        self, 
        page: int = 1, 
        limit: int = 50,
        sort_type: str = 'magicSort'
    ) -> Dict[str, Any]:
        """获取神奇排序结果"""
        try:
            if not self.db:
                raise FinancialDataError("数据库连接不可用")
            
            offset = (page - 1) * limit
            
            # 查询神奇排序数据
            query = self.db.query(MagicSort)
            
            if sort_type == 'roc':
                query = query.order_by(MagicSort.roc_value.desc())
            elif sort_type == 'roe':
                query = query.order_by(MagicSort.roe_value.desc())
            else:
                query = query.order_by(MagicSort.magic_score.desc())
            
            total = query.count()
            results = query.offset(offset).limit(limit).all()
            
            # 格式化结果
            formatted_results = []
            for i, record in enumerate(results):
                formatted_results.append({
                    'rank': offset + i + 1,
                    'stock_code': record.stock_code,
                    'stock_name': record.stock_name,
                    'roc_value': record.roc_value,
                    'roe_value': record.roe_value,
                    'magic_score': record.magic_score,
                    'calculated_at': record.calculated_at.isoformat()
                })
            
            return {
                'success': True,
                'data': {
                    'results': formatted_results,
                    'pagination': {
                        'page': page,
                        'limit': limit,
                        'total': total,
                        'pages': (total + limit - 1) // limit
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"获取神奇排序结果失败: {e}")
            raise FinancialDataError(f"获取神奇排序结果失败: {str(e)}")
    
    async def search_stocks(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """
        搜索股票 - 已禁用
        
        此方法已禁用，因为akshare_adapter已被移除。
        请使用stock_search_service或stock_service.search_stocks替代。
        """
        # 已禁用：akshare_adapter已移除，此方法不再可用
        logger.warning("FinancialDataService.search_stocks已禁用，请使用stock_search_service替代")
        raise FinancialDataError(
            "search_stocks方法已禁用。"
            "请使用stock_search_service或通过unified_stock_api进行股票搜索。"
        )
        
        # 原实现代码（已禁用）
        # try:
        #     # 使用AkShare搜索
        #     results = await self.akshare_adapter.search_stocks(query, limit)
        #     return {'success': True, 'data': results}
        # except Exception as e:
        #     logger.error(f"搜索股票失败: {e}")
        #     raise FinancialDataError(f"搜索股票失败: {str(e)}")
    
    async def get_financial_data_by_code(self, db: Session, stock_code: str) -> Optional[Dict[str, Any]]:
        """根据股票代码获取19个核心财务指标"""
        try:
            logger.info(f"开始获取股票财务详细数据: {stock_code}")
            
            # 从数据库查询股票详细数据
            stock_detail = db.query(StockDataDetail).filter(
                StockDataDetail.stock_code == stock_code
            ).first()
            
            if not stock_detail:
                logger.warning(f"未找到股票 {stock_code} 的财务数据")
                return None
            
            # 构建19个核心指标数据
            financial_data = {
                'stock_code': stock_detail.stock_code,
                'stock_name': stock_detail.stock_name,
                'indicators': {
                    # 基础财务数据 (7个指标)
                    'net_profit': float(stock_detail.net_profit) if stock_detail.net_profit else None,
                    'net_assets': float(stock_detail.net_assets) if stock_detail.net_assets else None,
                    'revenue': float(stock_detail.revenue) if stock_detail.revenue else None,
                    'operating_cost': float(stock_detail.operating_cost) if stock_detail.operating_cost else None,
                    'operating_cash_flow': float(stock_detail.operating_cash_flow) if stock_detail.operating_cash_flow else None,
                    'goodwill': float(stock_detail.goodwill) if stock_detail.goodwill else None,
                    'fixed_assets': float(stock_detail.fixed_assets) if stock_detail.fixed_assets else None,
                    
                    # 流动资产 (4个指标)
                    'accounts_receivable': float(stock_detail.accounts_receivable) if stock_detail.accounts_receivable else None,
                    'other_receivables': float(stock_detail.other_receivables) if stock_detail.other_receivables else None,
                    'prepaid_expenses': float(stock_detail.prepaid_expenses) if stock_detail.prepaid_expenses else None,
                    'inventory': float(stock_detail.inventory) if stock_detail.inventory else None,
                    
                    # 流动负债 (3个指标)
                    'current_liabilities': float(stock_detail.current_liabilities) if stock_detail.current_liabilities else None,
                    'short_term_debt': float(stock_detail.short_term_debt) if stock_detail.short_term_debt else None,
                    'non_current_liabilities': float(stock_detail.non_current_liabilities) if stock_detail.non_current_liabilities else None,
                    
                    # 长期负债 (3个指标)
                    'notes_payable': float(stock_detail.notes_payable) if stock_detail.notes_payable else None,
                    'long_term_debt': float(stock_detail.long_term_debt) if stock_detail.long_term_debt else None,
                    'bonds_payable': float(stock_detail.bonds_payable) if stock_detail.bonds_payable else None,
                    
                    # 现金资产 (2个指标)
                    'cash_and_equivalents': float(stock_detail.cash_and_equivalents) if stock_detail.cash_and_equivalents else None,
                    'trading_securities': float(stock_detail.trading_securities) if stock_detail.trading_securities else None,
                },
                'data_source': stock_detail.data_source or 'database',
                'updated_at': stock_detail.updated_at.isoformat() if stock_detail.updated_at else None
            }
            
            logger.info(f"成功获取股票 {stock_code} 的财务详细数据")
            return financial_data
            
        except Exception as e:
            logger.error(f"获取股票财务详细数据失败 {stock_code}: {e}")
            raise FinancialDataError(f"获取股票财务详细数据失败: {str(e)}")


# 创建全局实例
financial_service = FinancialDataService()