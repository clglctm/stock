"""
神奇排序计算引擎
================

实现用户要求的精确ROC/ROE计算公式：
- ROC = 净利润/(固定资产+应收账款+其他应收款+预付账款+存货-流动负债)
- ROE = 净利润/(股票总市值+短期借款+一年内到期的非流动负债+应付票据+长期借款+应付债券-货币资金-交易性金融资产)

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import logging
import time
from typing import Dict, Any, Optional, Tuple
from decimal import Decimal, DivisionByZero
from dataclasses import dataclass
from app.models.financial import StockDataDetail
from app.services.error_handler import magic_sort_error_handler, ErrorContext
from app.services.user_feedback import magic_sort_feedback_service

logger = logging.getLogger(__name__)


@dataclass
class CalculationResult:
    """计算结果数据类"""
    roc_value: float
    roe_value: float
    roc_valid: bool
    roe_valid: bool
    roc_error: Optional[str] = None
    roe_error: Optional[str] = None
    calculation_details: Dict[str, Any] = None


class FormulaEngine:
    """公式计算引擎"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("公式计算引擎初始化完成")
    
    def calculate_roc(self, stock_data: StockDataDetail) -> Tuple[float, bool, Optional[str]]:
        """
        计算有形资本回报率 (ROC) - 使用完整公式
        
        公式: ROC = 净利润/(固定资产+应收账款+其他应收款+预付账款+存货-流动负债)
        
        Args:
            stock_data: 股票财务数据
            
        Returns:
            Tuple[float, bool, Optional[str]]: (ROC值, 是否有效, 错误信息)
        """
        try:
            # 获取所需字段值，转换为Decimal确保精度
            net_profit = self._safe_decimal(stock_data.net_profit, "净利润")
            fixed_assets = self._safe_decimal(stock_data.fixed_assets, "固定资产")
            accounts_receivable = self._safe_decimal(stock_data.accounts_receivable, "应收账款")
            other_receivables = self._safe_decimal(stock_data.other_receivables, "其他应收款")
            prepaid_expenses = self._safe_decimal(stock_data.prepaid_expenses, "预付账款")
            inventory = self._safe_decimal(stock_data.inventory, "存货")
            current_liabilities = self._safe_decimal(stock_data.current_liabilities, "流动负债")
            
            # 计算分母: 固定资产+应收账款+其他应收款+预付账款+存货-流动负债
            denominator = (
                fixed_assets + 
                accounts_receivable + 
                other_receivables + 
                prepaid_expenses + 
                inventory - 
                current_liabilities
            )
            
            # 检查分母是否为零（允许负数）
            if denominator == 0:
                error_msg = (
                    f"ROC计算失败: 分母为0，无法计算 "
                    f"(固定资产:{fixed_assets}, 应收账款:{accounts_receivable}, "
                    f"其他应收款:{other_receivables}, 预付账款:{prepaid_expenses}, "
                    f"存货:{inventory}, 流动负债:{current_liabilities})"
                )
                self.logger.warning(f"股票 {stock_data.stock_code}: {error_msg}")
                return 0.0, False, error_msg
            
            # 计算ROC值
            roc_value = Decimal(str(net_profit / denominator)).quantize(Decimal('0.000001'))
            
            self.logger.info(
                f"股票 {stock_data.stock_code} ROC计算成功: {roc_value:.6f} "
                f"(净利润:{net_profit}, 分母:{denominator})"
            )
            return float(roc_value), True, None
            
        except Exception as e:
            error_msg = f"ROC计算异常: {str(e)}"
            self.logger.error(f"股票 {stock_data.stock_code}: {error_msg}")
            return 0.0, False, error_msg
    
    def calculate_roe(self, stock_data: StockDataDetail) -> Tuple[float, bool, Optional[str]]:
        """
        计算企业收益率 (ROE)
        
        公式: ROE = 净利润/(股票总市值+短期借款+一年内到期的非流动负债+应付票据+长期借款+应付债券-货币资金-交易性金融资产)
        
        Args:
            stock_data: 股票财务数据
            
        Returns:
            Tuple[float, bool, Optional[str]]: (ROE值, 是否有效, 错误信息)
        """
        try:
            # 获取所需字段值，转换为Decimal确保精度
            net_profit = self._safe_decimal(stock_data.net_profit, "净利润")
            market_cap = self._safe_decimal(stock_data.market_cap, "股票总市值")
            short_term_debt = self._safe_decimal(stock_data.short_term_debt, "短期借款")
            non_current_liabilities = self._safe_decimal(stock_data.non_current_liabilities, "一年内到期的非流动负债")
            notes_payable = self._safe_decimal(stock_data.notes_payable, "应付票据")
            long_term_debt = self._safe_decimal(stock_data.long_term_debt, "长期借款")
            bonds_payable = self._safe_decimal(stock_data.bonds_payable, "应付债券")
            cash_and_equivalents = self._safe_decimal(stock_data.cash_and_equivalents, "货币资金")
            trading_securities = self._safe_decimal(stock_data.trading_securities, "交易性金融资产")
            
            # 计算分母: 股票总市值+短期借款+一年内到期的非流动负债+应付票据+长期借款+应付债券-货币资金-交易性金融资产
            denominator = (market_cap + short_term_debt + non_current_liabilities + 
                          notes_payable + long_term_debt + bonds_payable - 
                          cash_and_equivalents - trading_securities)
            
            # 检查分母是否为零（允许负数）
            if denominator == 0:
                error_msg = f"ROE计算失败: 分母为0，无法计算"
                self.logger.warning(f"股票 {stock_data.stock_code}: {error_msg}")
                return 0.0, False, error_msg
            
            # 计算ROE值
            roe_value = Decimal(str(net_profit / denominator)).quantize(Decimal('0.000001'))
            
            self.logger.info(f"股票 {stock_data.stock_code} ROE计算成功: {roe_value:.6f}")
            return float(roe_value), True, None
            
        except Exception as e:
            error_msg = f"ROE计算异常: {str(e)}"
            self.logger.error(f"股票 {stock_data.stock_code}: {error_msg}")
            return 0.0, False, error_msg
    
    def _safe_decimal(self, value: Any, field_name: str) -> Decimal:
        """
        安全转换为Decimal类型
        
        Args:
            value: 原始值
            field_name: 字段名称（用于日志）
            
        Returns:
            Decimal: 转换后的Decimal值
        """
        if value is None:
            self.logger.debug(f"{field_name} 为空，使用默认值0")
            return Decimal('0')
        
        # 处理datetime对象
        if hasattr(value, 'year'):  # 检查是否是datetime对象
            self.logger.debug(f"{field_name} 是datetime对象，使用默认值0")
            return Decimal('0')
        
        try:
            if isinstance(value, Decimal):
                return value
            elif isinstance(value, (int, float)):
                return Decimal(str(value))
            else:
                return Decimal(str(value))
        except Exception as e:
            self.logger.warning(f"{field_name} 转换失败: {value}, 使用默认值0, 错误: {e}")
            return Decimal('0')
    
    def validate_formula_inputs(self, stock_data: StockDataDetail) -> Tuple[bool, Dict[str, Any]]:
        """
        验证公式输入数据的完整性 - 适配AkShare数据源
        
        Args:
            stock_data: 股票财务数据
            
        Returns:
            Tuple[bool, Dict[str, Any]]: (是否有效, 验证详情)
        """
        validation_result = {
            'stock_code': stock_data.stock_code,
            'stock_name': stock_data.stock_name,
            'missing_fields': [],
            'zero_fields': [],
            'negative_fields': [],
            'validation_passed': True
        }
        
        # ROC计算所需字段（适配AkShare）
        roc_required_fields = {
            'net_profit': stock_data.net_profit,
            'fixed_assets': stock_data.fixed_assets,
            'accounts_receivable': stock_data.accounts_receivable,
            'notes_payable': stock_data.notes_payable
        }
        
        # ROE计算所需字段（保持原有映射关系）
        roe_required_fields = {
            'net_profit': stock_data.net_profit,
            'market_cap': stock_data.market_cap,
            'short_term_debt': stock_data.short_term_debt,
            'non_current_liabilities': stock_data.non_current_liabilities,
            'notes_payable': stock_data.notes_payable,
            'long_term_debt': stock_data.long_term_debt,
            'bonds_payable': stock_data.bonds_payable,
            'cash_and_equivalents': stock_data.cash_and_equivalents,
            'trading_securities': stock_data.trading_securities
        }
        
        # 检查ROC必需字段
        roc_valid = True
        for field_name, value in roc_required_fields.items():
            if value is None:
                validation_result['missing_fields'].append(field_name)
                roc_valid = False
            elif hasattr(value, 'year'):  # 跳过datetime对象
                continue
            elif value == 0:
                validation_result['zero_fields'].append(field_name)
            elif isinstance(value, (int, float)) and value < 0:
                validation_result['negative_fields'].append(field_name)
        
        # 检查ROE必需字段（允许某些字段缺失）
        roe_valid = True
        missing_critical_fields = []
        
        for field_name, value in roe_required_fields.items():
            if value is None:
                validation_result['missing_fields'].append(field_name)
                # 只有关键字段缺失时才标记ROE无效
                if field_name in ['net_profit', 'market_cap']:
                    missing_critical_fields.append(field_name)
                    roe_valid = False
            elif hasattr(value, 'year'):  # 跳过datetime对象
                continue
            elif value == 0:
                validation_result['zero_fields'].append(field_name)
            elif isinstance(value, (int, float)) and value < 0:
                validation_result['negative_fields'].append(field_name)
        
        # 如果关键字段缺失，ROE无效
        if missing_critical_fields:
            roe_valid = False
        
        # 特殊检查：净利润不能为None（允许负数）
        if stock_data.net_profit is None:
            validation_result['missing_fields'].append('net_profit')
            roc_valid = False
            roe_valid = False
        
        # 只要ROC或ROE中有一个有效，就认为验证通过
        validation_result['validation_passed'] = roc_valid or roe_valid
        validation_result['roc_valid'] = roc_valid
        validation_result['roe_valid'] = roe_valid
        
        return validation_result['validation_passed'], validation_result


class CalculationEngine:
    """计算引擎主类"""
    
    def __init__(self):
        self.formula_engine = FormulaEngine()
        self.logger = logging.getLogger(__name__)
        self.logger.info("计算引擎初始化完成")
    
    def calculate_roc(self, stock_data: StockDataDetail) -> Dict[str, Any]:
        """
        计算ROC值 - 适配批量更新服务调用
        
        Args:
            stock_data: 股票财务数据
            
        Returns:
            Dict[str, Any]: 包含value和valid键的字典
        """
        try:
            roc_value, roc_valid, roc_error = self.formula_engine.calculate_roc(stock_data)
            return {
                'value': roc_value,
                'valid': roc_valid,
                'error': roc_error
            }
        except Exception as e:
            self.logger.error(f"ROC计算异常: {e}")
            return {
                'value': 0.0,
                'valid': False,
                'error': str(e)
            }
    
    def calculate_roe(self, stock_data: StockDataDetail) -> Dict[str, Any]:
        """
        计算ROE值 - 适配批量更新服务调用
        
        Args:
            stock_data: 股票财务数据
            
        Returns:
            Dict[str, Any]: 包含value和valid键的字典
        """
        try:
            roe_value, roe_valid, roe_error = self.formula_engine.calculate_roe(stock_data)
            return {
                'value': roe_value,
                'valid': roe_valid,
                'error': roe_error
            }
        except Exception as e:
            self.logger.error(f"ROE计算异常: {e}")
            return {
                'value': 0.0,
                'valid': False,
                'error': str(e)
            }
    
    
    def calculate_both_metrics(self, stock_data: StockDataDetail) -> CalculationResult:
        """
        同时计算ROC和ROE指标
        
        Args:
            stock_data: 股票财务数据
            
        Returns:
            CalculationResult: 计算结果
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"开始计算股票 {stock_data.stock_code} 的ROC和ROE指标")
            
            # 验证输入数据
            is_valid, validation_details = self.formula_engine.validate_formula_inputs(stock_data)
            
            if not is_valid:
                error_msg = f"数据验证失败: {validation_details}"
                self.logger.error(f"股票 {stock_data.stock_code}: {error_msg}")
                return CalculationResult(
                    roc_value=0.0,
                    roe_value=0.0,
                    roc_valid=False,
                    roe_valid=False,
                    roc_error=error_msg,
                    roe_error=error_msg,
                    calculation_details=validation_details
                )
            
            # 计算ROC
            roc_value, roc_valid, roc_error = self.formula_engine.calculate_roc(stock_data)
            
            # 计算ROE
            roe_value, roe_valid, roe_error = self.formula_engine.calculate_roe(stock_data)
            
            # 构建计算详情
            calculation_details = {
                'stock_code': stock_data.stock_code,
                'stock_name': stock_data.stock_name,
                'validation': validation_details,
                'roc_calculation': {
                    'value': roc_value,
                    'valid': roc_valid,
                    'error': roc_error
                },
                'roe_calculation': {
                    'value': roe_value,
                    'valid': roe_valid,
                    'error': roe_error
                },
                'execution_time': time.time() - start_time
            }
            
            # 构建计算结果
            result = CalculationResult(
                roc_value=roc_value,
                roe_value=roe_value,
                roc_valid=roc_valid,
                roe_valid=roe_valid,
                roc_error=roc_error,
                roe_error=roe_error,
                calculation_details=calculation_details
            )
            
            # 记录计算结果
            if roc_valid and roe_valid:
                self.logger.info(f"股票 {stock_data.stock_code} 计算完成: ROC={roc_value:.6f}, ROE={roe_value:.6f}")
            else:
                self.logger.warning(f"股票 {stock_data.stock_code} 计算部分失败: ROC有效={roc_valid}, ROE有效={roe_valid}")
            
            return result
            
        except Exception as e:
            # 使用错误处理器处理异常
            context = ErrorContext(
                stock_code=stock_data.stock_code,
                operation="calculate_both_metrics"
            )
            error_info = magic_sort_error_handler.handle_calculation_error(
                stock_code=stock_data.stock_code,
                error=e,
                context=context
            )
            
            # 创建用户反馈
            missing_fields = []
            if hasattr(e, 'missing_fields'):
                missing_fields = e.missing_fields
            elif 'missing' in str(e).lower():
                missing_fields = ['财务数据字段']
            
            magic_sort_feedback_service.calculation_error(
                stock_code=stock_data.stock_code,
                missing_fields=missing_fields
            )
            
            self.logger.error(f"计算失败: {e}")
            return CalculationResult(
                roc_value=0.0,
                roe_value=0.0,
                roc_valid=False,
                roe_valid=False,
                roc_error=error_info.user_message,
                roe_error=error_info.user_message,
                calculation_details={
                    'error': str(e),
                    'error_code': error_info.error_code,
                    'execution_time': time.time() - start_time,
                    'user_message': error_info.user_message
                }
            )
    
    def batch_calculate(self, stock_data_list: list[StockDataDetail]) -> Dict[str, CalculationResult]:
        """
        批量计算多个股票的ROC和ROE指标
        
        Args:
            stock_data_list: 股票财务数据列表
            
        Returns:
            Dict[str, CalculationResult]: 股票代码到计算结果的映射
        """
        results = {}
        
        self.logger.info(f"开始批量计算 {len(stock_data_list)} 个股票的指标")
        
        for stock_data in stock_data_list:
            try:
                result = self.calculate_both_metrics(stock_data)
                results[stock_data.stock_code] = result
            except Exception as e:
                self.logger.error(f"批量计算股票 {stock_data.stock_code} 失败: {e}")
                results[stock_data.stock_code] = CalculationResult(
                    roc_value=0.0,
                    roe_value=0.0,
                    roc_valid=False,
                    roe_valid=False,
                    roc_error=f"批量计算异常: {str(e)}",
                    roe_error=f"批量计算异常: {str(e)}"
                )
        
        success_count = sum(1 for r in results.values() if r.roc_valid and r.roe_valid)
        self.logger.info(f"批量计算完成: 成功 {success_count}/{len(stock_data_list)}")
        
        return results


# 创建全局计算引擎实例
calculation_engine = CalculationEngine()
