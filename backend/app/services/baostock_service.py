"""
Baostock数据服务
支持从Baostock获取指数数据和股票数据
注意：基金数据使用AkShare获取，因为Baostock不支持基金数据
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, date, timedelta
import baostock as bs
import akshare as ak
import pandas as pd

logger = logging.getLogger(__name__)

# 指数代码映射：系统内部代码 -> Baostock代码
INDEX_CODE_MAPPING = {
    '1A0001': 'sh.000001',  # 上证指数
    '399001': 'sz.399001',  # 深证成指
    '1B0300': 'sh.000300',  # 沪深300
    '399006': 'sz.399006'   # 创业板指
}

# 反向映射：Baostock代码 -> 系统内部代码（备用）
BAOSTOCK_TO_SYSTEM_CODE = {v: k for k, v in INDEX_CODE_MAPPING.items()}

class BaostockService:
    """Baostock数据服务类（支持指数和股票数据）"""
    
    def __init__(self):
        self._logged_in = False
        self._login()
        logger.info("Baostock服务初始化完成")
    
    def _login(self):
        """登录Baostock系统"""
        try:
            if not self._logged_in:
                result = bs.login()
                if result.error_code == '0':
                    self._logged_in = True
                    logger.info("Baostock登录成功")
                else:
                    logger.error(f"Baostock登录失败: {result.error_msg}")
                    raise Exception(f"Baostock登录失败: {result.error_msg}")
        except Exception as e:
            logger.error(f"Baostock登录异常: {e}")
            raise
    
    def logout(self):
        """登出Baostock系统"""
        try:
            if self._logged_in:
                bs.logout()
                self._logged_in = False
                logger.info("Baostock已登出")
        except Exception as e:
            logger.warning(f"Baostock登出异常: {e}")
    
    def _get_baostock_code(self, system_code: str) -> str:
        """
        将系统内部指数代码转换为Baostock代码
        
        Args:
            system_code: 系统内部指数代码 (如: 1A0001, 399001)
            
        Returns:
            str: Baostock代码 (如: sh.000001, sz.399001)
        """
        baostock_code = INDEX_CODE_MAPPING.get(system_code)
        if not baostock_code:
            logger.warning(f"未找到指数代码映射: {system_code}，使用原代码")
            return system_code
        return baostock_code
    
    def _convert_stock_code(self, stock_code: str) -> str:
        """
        将系统股票代码转换为Baostock格式
        
        Args:
            stock_code: 系统股票代码（6位数字，如: "000001", "600000"）
            
        Returns:
            str: Baostock代码格式（如: "sz.000001", "sh.600000"）
            
        规则:
        - 6开头：上海交易所 → "sh.600000"
        - 0/3开头：深圳交易所 → "sz.000001"
        """
        if not stock_code or len(stock_code) != 6:
            logger.warning(f"股票代码格式不正确: {stock_code}")
            return stock_code
        
        # 判断交易所
        if stock_code.startswith('6'):
            return f"sh.{stock_code}"
        elif stock_code.startswith(('0', '3')):
            return f"sz.{stock_code}"
        else:
            logger.warning(f"无法识别股票代码所属交易所: {stock_code}")
            return stock_code
    
    def _convert_fund_code(self, fund_code: str) -> str:
        """
        将系统基金代码转换为Baostock格式
        
        Args:
            fund_code: 系统基金代码（6位数字，如: "000001", "510300"）
            
        Returns:
            str: Baostock代码格式（如: "sz.000001", "sh.510300", "sz.159001"）
            
        规则:
        - 5开头：ETF，上海 → "sh.5xxxxx"
        - 159开头：深圳ETF → "sz.159xxx"
        - 0开头：普通基金，大部分是深圳基金 → "sz.0xxxxx"
        - 其他：尝试 "sz." 前缀（深圳）
        
        注意：Baostock不支持"of."前缀，必须使用"sh."或"sz."前缀
        """
        if not fund_code or len(fund_code) != 6:
            logger.warning(f"基金代码格式不正确: {fund_code}")
            return fund_code
        
        # 判断类型和交易所
        if fund_code.startswith('5'):
            # ETF基金，5开头通常是上海ETF
            return f"sh.{fund_code}"
        elif fund_code.startswith('159'):
            # 深圳ETF
            return f"sz.{fund_code}"
        elif fund_code.startswith('0'):
            # 普通基金，大部分0开头的基金是深圳基金，使用sz.前缀
            return f"sz.{fund_code}"
        else:
            # 其他情况，默认使用sz.前缀（深圳）
            logger.debug(f"无法识别基金代码类型: {fund_code}，使用 sz. 前缀")
            return f"sz.{fund_code}"
    
    async def get_index_data(
        self, 
        index_code: str, 
        start_date: str, 
        end_date: str
    ) -> List[Dict[str, Any]]:
        """
        获取指数数据
        
        Args:
            index_code: 系统内部指数代码 (如: 1A0001, 399001)
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            List[Dict[str, Any]]: 指数数据列表
        """
        try:
            # 转换指数代码格式
            baostock_code = self._get_baostock_code(index_code)
            logger.info(f"获取指数数据: {index_code} (Baostock代码: {baostock_code}), 时间区间: {start_date} 至 {end_date}")
            
            # 确保已登录
            if not self._logged_in:
                self._login()
            
            # 查询历史K线数据
            rs = bs.query_history_k_data_plus(
                baostock_code,
                "date,code,open,high,low,close,volume,amount",
                start_date=start_date,
                end_date=end_date,
                frequency="d",  # 日线数据
                adjustflag="3"  # 不复权
            )
            
            if rs.error_code != '0':
                error_msg = f"Baostock查询失败: {rs.error_msg}"
                logger.error(f"{index_code} {error_msg}")
                raise Exception(error_msg)
            
            # 解析数据
            data_list = []
            while (rs.error_code == '0') & rs.next():
                row_data = rs.get_row_data()
                try:
                    trade_date = row_data[0]  # date
                    code = row_data[1]  # code
                    open_price = float(row_data[2]) if row_data[2] else 0.0  # open
                    high_price = float(row_data[3]) if row_data[3] else 0.0  # high
                    low_price = float(row_data[4]) if row_data[4] else 0.0  # low
                    close_price = float(row_data[5]) if row_data[5] else 0.0  # close
                    volume = int(float(row_data[6])) if row_data[6] else 0  # volume
                    turnover = float(row_data[7]) if row_data[7] else 0.0  # amount
                    
                    # 跳过无效数据
                    if close_price <= 0:
                        continue
                    
                    data_list.append({
                        'trade_date': trade_date,
                        'open_price': open_price,
                        'close_price': close_price,
                        'high_price': high_price,
                        'low_price': low_price,
                        'volume': volume,
                        'turnover': turnover
                    })
                except (ValueError, IndexError) as e:
                    logger.warning(f"解析数据行失败: {index_code}, 错误: {e}")
                    continue
            
            logger.info(f"成功获取指数数据: {index_code}, 数据量: {len(data_list)}条")
            return data_list
            
        except Exception as e:
            logger.error(f"获取指数数据失败: {index_code}, 错误: {e}")
            raise
    
    async def get_stock_trading_data(self, stock_code: str) -> Dict[str, Any]:
        """
        获取股票交易数据（最新交易日）
        
        Args:
            stock_code: 股票代码（6位数字，如: "000001", "600000"）
            
        Returns:
            Dict[str, Any]: 包含交易数据的字典，格式：
            {
                'closing_price': float,  # 收盘价
                'highest_price': float,   # 最高价
                'lowest_price': float,    # 最低价
                'trading_volume': int      # 成交量（手）
            }
            失败时返回空字典
        """
        try:
            # 转换股票代码格式
            baostock_code = self._convert_stock_code(stock_code)
            logger.debug(f"[Baostock] 获取股票交易数据: {stock_code} (Baostock代码: {baostock_code})")
            
            # 确保已登录
            if not self._logged_in:
                self._login()
            
            # 获取最近30天的数据，取最新一条
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            
            # 查询历史K线数据
            rs = bs.query_history_k_data_plus(
                baostock_code,
                "date,code,open,high,low,close,volume,amount",
                start_date=start_date,
                end_date=end_date,
                frequency="d",  # 日线数据
                adjustflag="3"  # 不复权
            )
            
            if rs.error_code != '0':
                logger.warning(f"[Baostock] 查询股票交易数据失败: {stock_code}, 错误: {rs.error_msg}")
                return {}
            
            # 解析数据，获取最新一条
            latest_data = None
            while (rs.error_code == '0') & rs.next():
                row_data = rs.get_row_data()
                try:
                    close_price = float(row_data[5]) if row_data[5] else 0.0
                    if close_price > 0:  # 只保存有效数据
                        latest_data = row_data
                except (ValueError, IndexError):
                    continue
            
            if not latest_data:
                logger.warning(f"[Baostock] 未找到有效的股票交易数据: {stock_code}")
                return {}
            
            # 解析最新数据
            try:
                close_price = float(latest_data[5]) if latest_data[5] else 0.0
                high_price = float(latest_data[3]) if latest_data[3] else 0.0
                low_price = float(latest_data[4]) if latest_data[4] else 0.0
                volume = int(float(latest_data[6])) if latest_data[6] else 0
                
                result = {
                    'closing_price': close_price,
                    'highest_price': high_price,
                    'lowest_price': low_price,
                    'trading_volume': volume
                }
                
                logger.info(f"[Baostock] 成功获取股票交易数据: {stock_code}, 收盘价: {close_price}")
                return result
                
            except (ValueError, IndexError) as e:
                logger.warning(f"[Baostock] 解析股票交易数据失败: {stock_code}, 错误: {e}")
                return {}
                
        except Exception as e:
            logger.error(f"[Baostock] 获取股票交易数据异常: {stock_code}, 错误: {e}")
            return {}
    
    async def get_stock_market_cap(self, stock_code: str) -> Optional[float]:
        """
        获取股票总市值
        
        注意：Baostock可能不直接提供总市值数据，此方法尝试从其他接口获取
        如果Baostock不支持，返回None，让调用方使用其他数据源
        
        Args:
            stock_code: 股票代码（6位数字）
            
        Returns:
            Optional[float]: 总市值（元），如果不支持则返回None
        """
        # Baostock 主要通过 query_stock_basic 获取基本信息，但不包含总市值
        # 总市值需要根据当前价格和总股本计算，或者从其他接口获取
        # 目前Baostock不直接提供总市值，返回None让调用方使用其他数据源
        logger.debug(f"[Baostock] 总市值获取：Baostock不直接提供总市值数据，返回None: {stock_code}")
        return None
    
    def _get_latest_quarter(self) -> tuple:
        """
        获取最新季度（年份和季度）
        
        Returns:
            tuple: (year, quarter) 如 (2024, 3)
        """
        now = datetime.now()
        year = now.year
        # 计算当前季度（1-4）
        quarter = (now.month - 1) // 3 + 1
        return (year, quarter)
    
    async def get_stock_balance_sheet(self, stock_code: str) -> Dict[str, Any]:
        """
        获取股票资产负债表数据（最新一期）
        
        Args:
            stock_code: 股票代码（6位数字，如: "000001", "600000"）
            
        Returns:
            Dict[str, Any]: 包含资产负债表数据的字典，字段映射到系统标准字段
            失败时返回空字典
        """
        try:
            # 转换股票代码格式
            baostock_code = self._convert_stock_code(stock_code)
            logger.debug(f"[Baostock] 获取资产负债表: {stock_code} (Baostock代码: {baostock_code})")
            
            # 确保已登录
            if not self._logged_in:
                self._login()
            
            # 获取最新季度和最近几个季度的数据，取最新一期
            year, quarter = self._get_latest_quarter()
            result = {}
            
            # 尝试获取最近4个季度的数据，找到最新有数据的一期
            for attempt in range(4):
                try:
                    # 查询资产负债表数据
                    rs = bs.query_balance_data(
                        code=baostock_code,
                        year=year,
                        quarter=quarter
                    )
                    
                    if rs.error_code == '0':
                        # 解析数据
                        data_list = []
                        while (rs.error_code == '0') & rs.next():
                            data_list.append(rs.get_row_data())
                        
                        if data_list:
                            # 获取最新一条数据
                            latest = data_list[0]
                            fields = rs.fields
                            
                            # 调试：打印所有字段名
                            logger.info(f"[Baostock] 资产负债表字段列表: {fields}")
                            logger.info(f"[Baostock] 资产负债表数据示例（前10个字段）: {dict(zip(fields[:10], latest[:10]))}")
                            
                            # 转换为字典
                            balance_dict = {}
                            for i, field in enumerate(fields):
                                if i < len(latest):
                                    balance_dict[field] = latest[i]
                            
                            # 字段映射：Baostock字段 -> 系统字段
                            # Baostock的字段名可能是中文或英文，需要尝试多种可能的字段名
                            # 使用关键词匹配作为备用方案
                            field_mappings = {
                                # 现金资产
                                ('货币资金', 'monetaryFunds', 'monetary_funds', 'monetaryFunds'): 'cash_and_equivalents',
                                ('交易性金融资产', 'tradableFinAssets', 'tradable_fin_assets', 'tradableFinAssets'): 'trading_securities',
                                # 流动资产
                                ('应收账款', 'accountsRece', 'accounts_rece', 'accountsReceivable', 'accounts_receivable'): 'accounts_receivable',
                                ('其他应收款', 'otherRece', 'other_rece', 'otherReceivables', 'other_receivables'): 'other_receivables',
                                ('预付款项', '预付账款', 'prepayment', 'prepaid_expenses', 'prepaidExpenses'): 'prepaid_expenses',
                                ('存货', 'inventory'): 'inventory',
                                # 固定资产
                                ('固定资产', 'fixedAssets', 'fixed_assets', 'fixedAssets'): 'fixed_assets',
                                # 流动负债
                                ('流动负债合计', 'totalCurrentLiab', 'total_current_liab', 'currentLiabilities', 'totalCurrentLiabilities'): 'current_liabilities',
                                ('短期借款', 'shortLoan', 'short_term_loan', 'shortTermLoan'): 'short_term_debt',
                                ('一年内到期的非流动负债', 'nonCurrentLiab1Year', 'non_current_liab_1year', 'nonCurrentLiab1Year'): 'non_current_liabilities',
                                # 长期负债
                                ('应付票据', 'notePayable', 'note_payable', 'notesPayable', 'notes_payable'): 'notes_payable',
                                ('长期借款', 'longLoan', 'long_term_loan', 'longTermLoan'): 'long_term_debt',
                                ('应付债券', 'bondPayable', 'bond_payable', 'bondsPayable', 'bonds_payable'): 'bonds_payable',
                            }
                            
                            # 关键词匹配映射（用于模糊匹配）- 根据正确数据优化
                            keyword_mappings = {
                                'cash_and_equivalents': ['货币资金', 'monetary', 'cash', '资金'],
                                'trading_securities': ['交易性金融资产', 'tradable', 'trading', '交易性'],
                                'accounts_receivable': ['应收账款', 'accounts_rece', 'receivable', '应收'],
                                'other_receivables': ['其他应收款', 'other_rece', 'otherReceivables', '其他应收'],
                                'prepaid_expenses': ['预付款项', '预付账款', 'prepayment', 'prepaid', '预付'],
                                'inventory': ['存货', 'inventory'],
                                'fixed_assets': ['固定资产', 'fixed', 'asset', '固定'],
                                'current_liabilities': ['流动负债合计', 'current_liab', 'currentLiabilities', '流动负债'],
                                'short_term_debt': ['短期借款', 'short_loan', 'shortLoan', '短期'],
                                'non_current_liabilities': ['一年内到期的非流动负债', 'nonCurrentLiab1Year', 'non_current_liab', '一年内到期', '到期'],
                                'notes_payable': ['应付票据', 'note_payable', 'notesPayable', '票据'],
                                'long_term_debt': ['长期借款', 'long_loan', 'longLoan', '长期'],
                                'bonds_payable': ['应付债券', 'bond_payable', 'bondPayable', '债券'],
                            }
                            
                            # 提取并转换数据 - 方法1：精确匹配
                            for possible_fields, our_field in field_mappings.items():
                                value = None
                                matched_field = None
                                
                                # 尝试所有可能的字段名
                                for bs_field in possible_fields:
                                    if bs_field in balance_dict:
                                        field_value = balance_dict[bs_field]
                                        # 更宽松的检查：允许空字符串、None、0等，但需要是有效数字
                                        if field_value is not None:
                                            field_str = str(field_value).strip()
                                            # 跳过空字符串、'None'、'nan'等
                                            if field_str and field_str.lower() not in ('none', 'nan', '', 'null'):
                                                try:
                                                    value = float(field_value)
                                                    # 即使值为0也接受（0是有效值）
                                                    matched_field = bs_field
                                                    break
                                                except (ValueError, TypeError) as e:
                                                    logger.debug(f"  字段 {bs_field} 值转换失败: {field_value}, 错误: {e}")
                                                    continue
                                
                                if value is not None and matched_field:
                                    result[our_field] = value
                                    if value > 0:
                                        logger.info(f"  {matched_field} → {our_field}: {value/100000000:.2f}亿")
                                    else:
                                        logger.debug(f"  {matched_field} → {our_field}: 0（零值）")
                            
                            # 方法2：如果精确匹配失败或部分字段未匹配，尝试关键词模糊匹配
                            # 对每个未匹配的字段，尝试关键词匹配
                            for our_field, keywords in keyword_mappings.items():
                                if our_field not in result:  # 如果已经匹配过，跳过
                                    best_match = None
                                    best_value = None
                                    
                                    for bs_field_name, bs_field_value in balance_dict.items():
                                        # 检查字段名是否包含关键词
                                        field_name_lower = str(bs_field_name).lower()
                                        field_name_original = str(bs_field_name)
                                        
                                        for keyword in keywords:
                                            keyword_lower = keyword.lower()
                                            # 检查关键词是否在字段名中（支持中英文）
                                            if keyword_lower in field_name_lower or keyword in field_name_original:
                                                if bs_field_value is not None:
                                                    field_str = str(bs_field_value).strip()
                                                    if field_str and field_str.lower() not in ('none', 'nan', '', 'null'):
                                                        try:
                                                            value = float(bs_field_value)
                                                            # 记录最佳匹配（优先选择非零值，如果都是零则选择第一个）
                                                            if best_match is None or (value != 0 and best_value == 0):
                                                                best_match = bs_field_name
                                                                best_value = value
                                                        except (ValueError, TypeError):
                                                            continue
                                    
                                    # 使用最佳匹配
                                    if best_match is not None and best_value is not None:
                                        result[our_field] = best_value
                                        if best_value > 0:
                                            logger.info(f"  模糊匹配: {best_match} → {our_field}: {best_value/100000000:.2f}亿")
                                        else:
                                            logger.debug(f"  模糊匹配: {best_match} → {our_field}: 0（零值）")
                            
                            # 调试：打印所有可用的字段和值（前30个）
                            if not result:
                                logger.warning(f"[Baostock] 未找到任何匹配的字段")
                                logger.warning(f"[Baostock] 可用字段列表: {list(balance_dict.keys())}")
                                # 打印前30个字段的值
                                sample_fields = list(balance_dict.items())[:30]
                                logger.warning(f"[Baostock] 前30个字段的值: {sample_fields}")
                            else:
                                logger.info(f"[Baostock] 成功匹配 {len(result)} 个字段")
                            
                            if result:
                                logger.info(f"[Baostock] 资产负债表获取成功: {stock_code}, 数据项: {len(result)}, 季度: {year}Q{quarter}")
                                return result
                    
                    # 如果当前季度没有数据，尝试上一个季度
                    quarter -= 1
                    if quarter < 1:
                        quarter = 4
                        year -= 1
                        
                except Exception as e:
                    logger.warning(f"[Baostock] 获取{year}Q{quarter}资产负债表失败: {e}")
                    # 尝试上一个季度
                    quarter -= 1
                    if quarter < 1:
                        quarter = 4
                        year -= 1
                    continue
            
            logger.warning(f"[Baostock] 未找到有效的资产负债表数据: {stock_code}")
            return {}
                
        except Exception as e:
            logger.error(f"[Baostock] 获取资产负债表异常: {stock_code}, 错误: {e}")
            return {}
    
    async def get_stock_profit_sheet(self, stock_code: str) -> Dict[str, Any]:
        """
        获取股票利润表数据（最新一期，净利润）
        
        Args:
            stock_code: 股票代码（6位数字，如: "000001", "600000"）
            
        Returns:
            Dict[str, Any]: 包含净利润的字典 {'net_profit': float}
            失败时返回空字典
        """
        try:
            # 转换股票代码格式
            baostock_code = self._convert_stock_code(stock_code)
            logger.debug(f"[Baostock] 获取利润表: {stock_code} (Baostock代码: {baostock_code})")
            
            # 确保已登录
            if not self._logged_in:
                self._login()
            
            # 获取最新季度和最近几个季度的数据，取最新一期
            year, quarter = self._get_latest_quarter()
            result = {}
            
            # 尝试获取最近4个季度的数据，找到最新有数据的一期
            for attempt in range(4):
                try:
                    # 查询利润表数据
                    rs = bs.query_profit_data(
                        code=baostock_code,
                        year=year,
                        quarter=quarter
                    )
                    
                    if rs.error_code == '0':
                        # 解析数据
                        data_list = []
                        while (rs.error_code == '0') & rs.next():
                            data_list.append(rs.get_row_data())
                        
                        if data_list:
                            # 获取最新一条数据
                            latest = data_list[0]
                            fields = rs.fields
                            
                            # 调试：打印所有字段名
                            logger.info(f"[Baostock] 利润表字段列表: {fields}")
                            logger.info(f"[Baostock] 利润表数据示例（前10个字段）: {dict(zip(fields[:10], latest[:10]))}")
                            
                            # 转换为字典
                            profit_dict = {}
                            for i, field in enumerate(fields):
                                if i < len(latest):
                                    profit_dict[field] = latest[i]
                            
                            # 提取净利润（优先使用归属于母公司所有者的净利润）
                            # Baostock的字段名可能是中文或英文
                            profit_fields = [
                                '归属于母公司所有者的净利润',  # 中文
                                'parentNetProfit',  # 英文
                                '净利润',  # 中文
                                'netProfit',  # 英文
                                'net_profit',
                                'parent_net_profit'
                            ]
                            
                            for field in profit_fields:
                                if field in profit_dict:
                                    field_value = profit_dict[field]
                                    if field_value and str(field_value).strip() and str(field_value) != 'None':
                                        try:
                                            net_profit = float(field_value)
                                            result['net_profit'] = net_profit
                                            if net_profit != 0:
                                                logger.info(f"  {field} → net_profit: {net_profit/100000000:.2f}亿")
                                            else:
                                                logger.debug(f"  {field} → net_profit: 0（零值）")
                                            break
                                        except (ValueError, TypeError) as e:
                                            logger.debug(f"  {field} 值转换失败: {field_value}, 错误: {e}")
                                            continue
                            
                            if result:
                                logger.info(f"[Baostock] 利润表获取成功: {stock_code}, 季度: {year}Q{quarter}")
                                return result
                            else:
                                logger.warning(f"[Baostock] 未找到净利润字段，可用字段: {list(profit_dict.keys())[:20]}")
                    
                    # 如果当前季度没有数据，尝试上一个季度
                    quarter -= 1
                    if quarter < 1:
                        quarter = 4
                        year -= 1
                        
                except Exception as e:
                    logger.warning(f"[Baostock] 获取{year}Q{quarter}利润表失败: {e}")
                    # 尝试上一个季度
                    quarter -= 1
                    if quarter < 1:
                        quarter = 4
                        year -= 1
                    continue
            
            logger.warning(f"[Baostock] 未找到有效的利润表数据: {stock_code}")
            return {}
                
        except Exception as e:
            logger.error(f"[Baostock] 获取利润表异常: {stock_code}, 错误: {e}")
            return {}
    
    async def get_all_stocks_basic_info(self) -> List[Dict[str, Any]]:
        """
        获取所有A股股票基本信息
        
        Returns:
            List[Dict[str, Any]]: 股票列表，格式：
            [
                {
                    'code': '600000',      # 6位数字代码
                    'name': '股票名称',     # 股票名称
                    'market': 'SH'         # 市场代码：SH或SZ
                },
                ...
            ]
        """
        try:
            logger.info("开始从Baostock获取所有A股股票基本信息")
            
            # 确保已登录
            if not self._logged_in:
                self._login()
            
            # 调用Baostock API获取所有股票基本信息
            # query_stock_basic() 不需要日期参数，直接获取所有股票
            rs = bs.query_stock_basic()
            
            if rs.error_code != '0':
                error_msg = f"Baostock查询股票基本信息失败: {rs.error_msg}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            # 解析数据
            stocks_data = []
            while (rs.error_code == '0') & rs.next():
                row_data = rs.get_row_data()
                try:
                    # Baostock返回格式：code, code_name, ipoDate, outDate, type, status
                    # 我们主要需要 code 和 code_name
                    baostock_code = row_data[0]  # code，格式如 "sh.600000" 或 "sz.000001"
                    code_name = row_data[1] if len(row_data) > 1 else ""  # code_name，股票名称
                    
                    # 跳过无效数据
                    if not baostock_code or not code_name:
                        continue
                    
                    # 转换数据格式：从 "sh.600000" 提取 "600000" 和 "SH"
                    if baostock_code.startswith('sh.'):
                        code = baostock_code[3:]  # 提取 "600000"
                        market = 'SH'
                    elif baostock_code.startswith('sz.'):
                        code = baostock_code[3:]  # 提取 "000001"
                        market = 'SZ'
                    else:
                        # 如果格式不符合预期，跳过
                        logger.warning(f"无法识别的股票代码格式: {baostock_code}")
                        continue
                    
                    # 验证代码格式（6位数字）
                    if not (code.isdigit() and len(code) == 6):
                        logger.warning(f"股票代码格式不正确: {code}")
                        continue
                    
                    # 验证名称
                    name = str(code_name).strip()
                    if len(name) < 2:
                        logger.warning(f"股票名称无效: {code}, {name}")
                        continue
                    
                    # 添加到结果列表
                    stocks_data.append({
                        'code': code,
                        'name': name,
                        'market': market
                    })
                    
                except (ValueError, IndexError) as e:
                    logger.warning(f"解析股票数据行失败: {row_data}, 错误: {e}")
                    continue
            
            logger.info(f"从Baostock成功获取 {len(stocks_data)} 只股票基本信息")
            return stocks_data
            
        except Exception as e:
            logger.error(f"从Baostock获取所有股票基本信息失败: {e}")
            raise Exception(f"Baostock数据获取失败: {str(e)}")
    
    async def get_all_funds_basic_info(self) -> List[Dict[str, Any]]:
        """
        获取所有基金和ETF基本信息
        
        Returns:
            List[Dict[str, Any]]: 基金列表，格式：
            [
                {
                    'fund_code': '000001',      # 基金代码
                    'fund_name': '基金名称',    # 基金名称
                    'type': 'fund' or 'etf'     # 类型：基金或ETF
                },
                ...
            ]
        """
        try:
            logger.info("开始从Baostock获取所有基金和ETF基本信息")
            
            # 确保已登录
            if not self._logged_in:
                self._login()
            
            # 调用Baostock API获取所有基金（包括ETF）
            # 注意：Baostock可能不支持基金数据，如果失败则抛出异常，由调用方使用其他数据源
            try:
                # 尝试使用 query_all_fund() 获取所有基金和ETF
                rs = bs.query_all_fund()
            except AttributeError:
                # 如果 Baostock 不支持此方法，抛出异常
                logger.warning("Baostock不支持基金数据查询，请使用其他数据源（如AkShare）")
                raise Exception("Baostock不支持基金数据查询，请使用AkShare数据源")
            
            if rs.error_code != '0':
                error_msg = f"Baostock查询基金基本信息失败: {rs.error_msg}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            # 解析数据
            funds_data = []
            while (rs.error_code == '0') & rs.next():
                row_data = rs.get_row_data()
                try:
                    # Baostock返回格式：code, code_name, ipoDate, outDate, type, status
                    # 我们主要需要 code 和 code_name
                    baostock_code = row_data[0] if len(row_data) > 0 else ""  # code，格式如 "of.000001" 或 "sh.510300"
                    code_name = row_data[1] if len(row_data) > 1 else ""  # code_name，基金名称
                    fund_type = row_data[4] if len(row_data) > 4 else ""  # type，基金类型
                    
                    # 跳过无效数据
                    if not baostock_code or not code_name:
                        continue
                    
                    # 提取基金代码：从 "of.000001" 或 "sh.510300" 提取 "000001" 或 "510300"
                    if '.' in baostock_code:
                        fund_code = baostock_code.split('.')[1]  # 提取代码部分
                    else:
                        fund_code = baostock_code
                    
                    # 验证代码格式（通常是6位数字）
                    if not (fund_code.isdigit() and len(fund_code) == 6):
                        logger.warning(f"基金代码格式不正确: {fund_code}")
                        continue
                    
                    # 验证名称
                    name = str(code_name).strip()
                    if len(name) < 2:
                        logger.warning(f"基金名称无效: {fund_code}, {name}")
                        continue
                    
                    # 判断类型：根据type字段或代码前缀判断
                    # Baostock的type字段可能包含：1=股票型基金, 2=混合型基金, 3=债券型基金, 4=指数型基金, 5=ETF等
                    fund_type_str = str(fund_type).strip() if fund_type else ""
                    if 'ETF' in name.upper() or 'etf' in fund_type_str.lower() or '5' in fund_type_str:
                        type_category = 'etf'
                    else:
                        type_category = 'fund'
                    
                    # 添加到结果列表
                    funds_data.append({
                        'fund_code': fund_code,
                        'fund_name': name,
                        'type': type_category
                    })
                    
                except (ValueError, IndexError) as e:
                    logger.warning(f"解析基金数据行失败: {row_data}, 错误: {e}")
                    continue
            
            logger.info(f"从Baostock成功获取 {len(funds_data)} 只基金和ETF基本信息")
            return funds_data
            
        except Exception as e:
            logger.error(f"从Baostock获取所有基金和ETF基本信息失败: {e}")
            raise Exception(f"Baostock基金数据获取失败: {str(e)}")
    
    async def get_fund_kline_data(self, fund_code: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        获取基金K线数据（使用AkShare数据源）
        
        注意：Baostock不支持基金数据，因此使用AkShare获取
        
        Args:
            fund_code: 基金代码（6位数字，如: "000001", "510300"）
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            List[Dict[str, Any]]: 基金K线数据列表，格式：
            [
                {
                    'trade_date': '2025-01-15',
                    'open_price': 1.234,
                    'high_price': 1.250,
                    'low_price': 1.230,
                    'close_price': 1.245,
                    'volume': 1000000,
                    'turnover': 1245000.00,
                    'turnover_rate': 0.50,
                    'change_percent': 0.89
                },
                ...
            ]
        """
        try:
            logger.debug(f"[AkShare] 获取基金K线数据: {fund_code}, 时间区间: {start_date} 至 {end_date}")
            
            # 转换日期格式：YYYY-MM-DD -> YYYYMMDD
            start_date_str = start_date.replace('-', '')
            end_date_str = end_date.replace('-', '')
            
            data_list = []
            
            # 判断基金类型：ETF（5开头或159开头）使用fund_etf_hist_em，其他使用fund_open_fund_info_em
            if fund_code.startswith('5') or fund_code.startswith('159'):
                # ETF基金：使用fund_etf_hist_em获取K线数据
                try:
                    df = ak.fund_etf_hist_em(
                        symbol=fund_code,
                        period="daily",
                        start_date=start_date_str,
                        end_date=end_date_str,
                        adjust=""
                    )
                    
                    if df is not None and not df.empty:
                        # 解析ETF数据：列名 ['日期', '开盘', '收盘', '最高', '最低', '成交量', '成交额', '振幅', '涨跌幅', '涨跌额', '换手率']
                        for _, row in df.iterrows():
                            try:
                                trade_date = str(row['日期']).split(' ')[0] if '日期' in row.index else None
                                if not trade_date:
                                    continue
                                
                                # 转换日期格式
                                if 'T' in trade_date:
                                    trade_date = trade_date.split('T')[0]
                                
                                # 确保日期在范围内
                                if trade_date < start_date or trade_date > end_date:
                                    continue
                                
                                open_price = float(row['开盘']) if '开盘' in row.index and pd.notna(row['开盘']) else 0.0
                                close_price = float(row['收盘']) if '收盘' in row.index and pd.notna(row['收盘']) else 0.0
                                high_price = float(row['最高']) if '最高' in row.index and pd.notna(row['最高']) else 0.0
                                low_price = float(row['最低']) if '最低' in row.index and pd.notna(row['最低']) else 0.0
                                volume = int(float(row['成交量'])) if '成交量' in row.index and pd.notna(row['成交量']) else 0
                                turnover = float(row['成交额']) if '成交额' in row.index and pd.notna(row['成交额']) else 0.0
                                change_percent = float(row['涨跌幅']) if '涨跌幅' in row.index and pd.notna(row['涨跌幅']) else 0.0
                                turnover_rate = float(row['换手率']) if '换手率' in row.index and pd.notna(row['换手率']) else 0.0
                                
                                # 跳过无效数据
                                if close_price <= 0:
                                    continue
                                
                                data_list.append({
                                    'trade_date': trade_date,
                                    'open_price': open_price,
                                    'high_price': high_price,
                                    'low_price': low_price,
                                    'close_price': close_price,
                                    'volume': volume,
                                    'turnover': turnover,
                                    'turnover_rate': turnover_rate,
                                    'change_percent': change_percent
                                })
                            except Exception as e:
                                logger.warning(f"[AkShare] 解析ETF数据行失败: {fund_code}, 错误: {e}")
                                continue
                except Exception as e:
                    logger.warning(f"[AkShare] 获取ETF数据失败: {fund_code}, 错误: {e}")
            else:
                # 普通基金：使用fund_open_fund_info_em获取净值数据
                try:
                    df = ak.fund_open_fund_info_em(
                        symbol=fund_code,
                        indicator="单位净值走势",
                        period="成立来"
                    )
                    
                    if df is not None and not df.empty:
                        # 解析普通基金数据：列名 ['净值日期', '单位净值', '日增长率']
                        prev_close = None
                        for _, row in df.iterrows():
                            try:
                                trade_date_obj = row['净值日期']
                                if isinstance(trade_date_obj, str):
                                    trade_date = trade_date_obj.split(' ')[0]
                                elif hasattr(trade_date_obj, 'date'):
                                    trade_date = trade_date_obj.date().isoformat()
                                else:
                                    trade_date = str(trade_date_obj).split(' ')[0]
                                
                                # 过滤日期范围
                                if trade_date < start_date or trade_date > end_date:
                                    continue
                                
                                # 普通基金只有净值数据，没有开盘、最高、最低价，使用净值作为收盘价
                                close_price = float(row['单位净值']) if pd.notna(row['单位净值']) else 0.0
                                change_percent = float(row['日增长率']) if '日增长率' in row.index and pd.notna(row['日增长率']) else 0.0
                                
                                # 跳过无效数据
                                if close_price <= 0:
                                    continue
                                
                                # 对于普通基金，开盘、最高、最低价都使用收盘价（净值）
                                open_price = close_price
                                high_price = close_price
                                low_price = close_price
                                
                                # 计算涨跌幅（如果没有提供）
                                if change_percent == 0.0 and prev_close and prev_close > 0:
                                    change_percent = ((close_price - prev_close) / prev_close) * 100
                                
                                data_list.append({
                                    'trade_date': trade_date,
                                    'open_price': open_price,
                                    'high_price': high_price,
                                    'low_price': low_price,
                                    'close_price': close_price,
                                    'volume': 0,  # 普通基金没有成交量数据
                                    'turnover': 0.0,  # 普通基金没有成交额数据
                                    'turnover_rate': 0.0,  # 普通基金没有换手率数据
                                    'change_percent': change_percent
                                })
                                
                                prev_close = close_price
                                
                            except Exception as e:
                                logger.warning(f"[AkShare] 解析普通基金数据行失败: {fund_code}, 错误: {e}")
                                continue
                except Exception as e:
                    logger.warning(f"[AkShare] 获取普通基金数据失败: {fund_code}, 错误: {e}")
            
            logger.info(f"[AkShare] 成功获取基金K线数据: {fund_code}, 数据量: {len(data_list)}条")
            return data_list
            
        except Exception as e:
            logger.error(f"[AkShare] 获取基金K线数据失败: {fund_code}, 错误: {e}", exc_info=True)
            return []  # 失败时返回空列表，不抛出异常
    
    def __del__(self):
        """析构函数，确保登出"""
        try:
            self.logout()
        except:
            pass

