"""
智能字段映射器
==============

实现多层级字段映射策略：
1. 精确匹配（当前实现）
2. 模糊匹配（关键词组合）
3. 语义分析（理解字段含义）
4. 历史学习（记录成功映射）

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-18
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any
from difflib import SequenceMatcher
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class IntelligentFieldMapper:
    """智能字段映射器 - 四层映射策略"""
    
    def __init__(self):
        """初始化智能字段映射器"""
        # 精确映射表（第一层）
        self.precise_mappings = {
            'notes_payable': [
                'NOTE_PAYABLE',
                '应付票据',
                '应付票据及应付账款',
                '其中：应付票据',
                '应付票据净额',
                '应付票据合计'
            ],
            'accounts_receivable': [
                'ACCOUNTS_RECE',
                '应收账款',
                '应收款项',
                '应收账款净额'
            ],
            'other_receivables': [
                'OTHER_RECE',
                '其他应收款',
                '其他应收款项'
            ],
            'prepaid_expenses': [
                'PREPAYMENT',
                '预付账款',
                '预付款项',
                '预付费用'
            ],
            'inventory': [
                'INVENTORY',
                '存货',
                '库存商品',
                '存货净额'
            ],
            'fixed_assets': [
                'FIXED_ASSET',
                '固定资产',
                '固定资产净额',
                '固定资产及清理合计',
                '固定资产合计'
            ],
            'cash_and_equivalents': [
                'MONETARYFUNDS',
                '货币资金',
                '现金及存放中央银行款项',
                '现金及现金等价物'
            ],
            'trading_securities': [
                'TRADE_FINASSET',
                '交易性金融资产',
                '交易性金融工具'
            ],
            'short_term_debt': [
                'SHORT_LOAN',
                '短期借款',
                '短期债务'
            ],
            'long_term_debt': [
                'LONG_LOAN',
                '长期借款',
                '长期债务'
            ],
            'bonds_payable': [
                'BOND_PAYABLE',
                '应付债券',
                '应付债券净额'
            ],
            'current_liabilities': [
                'TOTAL_CURRENT_LIAB',
                '流动负债合计',
                '流动负债'
            ],
            'non_current_liabilities': [
                'NONCURRENT_LIAB_1YEAR',
                '一年内到期的非流动负债',
                '一年内到期非流动负债'
            ]
        }
        
        # 模糊匹配模式（第二层）
        self.fuzzy_patterns = {
            'notes_payable': {
                'keywords': ['应付', '票据', 'PAYABLE', 'NOTE'],
                'weight': {'应付': 0.4, '票据': 0.6, 'PAYABLE': 0.3, 'NOTE': 0.7},
                'exclude': ['应收账款', 'ACCOUNTS_RECE']
            },
            'accounts_receivable': {
                'keywords': ['应收', '账款', 'RECEIVABLE', 'RECE'],
                'weight': {'应收': 0.5, '账款': 0.5, 'RECEIVABLE': 0.4, 'RECE': 0.6},
                'exclude': ['应付', 'PAYABLE']
            }
        }
        
        # 语义规则（第三层）
        self.semantic_rules = {
            'notes_payable': {
                'category': 'liability',
                'subcategory': 'current_liability',
                'description': '短期应付票据',
                'related_fields': ['应付账款', '短期借款']
            }
        }
        
        # 历史学习数据
        self.historical_mappings = {}
        self.mapping_statistics = {}
        
        logger.info("智能字段映射器初始化完成")
    
    async def map_field(self, target_field: str, available_fields: Dict[str, Any]) -> Tuple[Optional[str], float, str]:
        """
        四层字段映射策略
        
        Args:
            target_field: 目标字段名
            available_fields: 可用字段字典
            
        Returns:
            Tuple[映射字段名, 置信度分数, 映射方法]
        """
        try:
            # 第一层：精确匹配
            result = self._precise_match(target_field, available_fields)
            if result[0]:
                logger.debug(f"[FieldMapper] 精确匹配成功: {target_field} -> {result[0]}")
                return result
            
            # 第二层：模糊匹配
            result = self._fuzzy_match(target_field, available_fields)
            if result[0]:
                logger.debug(f"[FieldMapper] 模糊匹配成功: {target_field} -> {result[0]}")
                return result
            
            # 第三层：语义分析
            result = self._semantic_analysis(target_field, available_fields)
            if result[0]:
                logger.debug(f"[FieldMapper] 语义分析成功: {target_field} -> {result[0]}")
                return result
            
            # 第四层：历史学习
            result = self._historical_learning(target_field, available_fields)
            if result[0]:
                logger.debug(f"[FieldMapper] 历史学习成功: {target_field} -> {result[0]}")
                return result
            
            logger.warning(f"[FieldMapper] 所有映射策略失败: {target_field}")
            return None, 0.0, "failed"
            
        except Exception as e:
            logger.error(f"[FieldMapper] 字段映射异常: {target_field}, 错误: {e}")
            return None, 0.0, "error"
    
    def _precise_match(self, target_field: str, available_fields: Dict[str, Any]) -> Tuple[Optional[str], float, str]:
        """第一层：精确匹配 - 优先选择有值的字段"""
        if target_field not in self.precise_mappings:
            return None, 0.0, "precise"
        
        candidate_fields = self.precise_mappings[target_field]
        
        # 收集所有有效的候选字段，优先选择有值的
        valid_candidates = []
        zero_value_candidates = []
        
        for candidate in candidate_fields:
            if candidate in available_fields:
                value = available_fields[candidate]
                if self._is_valid_value(value):
                    if value > 0:
                        valid_candidates.append((candidate, value))
                    else:
                        zero_value_candidates.append(candidate)
        
        # 优先返回有值的字段
        if valid_candidates:
            # 选择值最大的字段
            best_candidate = max(valid_candidates, key=lambda x: x[1])
            self._record_mapping(target_field, best_candidate[0], 1.0, "precise", True)
            return best_candidate[0], 1.0, "precise"
        
        # 如果没有有值的字段，返回第一个零值字段
        if zero_value_candidates:
            self._record_mapping(target_field, zero_value_candidates[0], 1.0, "precise", True)
            return zero_value_candidates[0], 1.0, "precise"
        
        return None, 0.0, "precise"
    
    def _fuzzy_match(self, target_field: str, available_fields: Dict[str, Any]) -> Tuple[Optional[str], float, str]:
        """第二层：模糊匹配"""
        if target_field not in self.fuzzy_patterns:
            return None, 0.0, "fuzzy"
        
        pattern = self.fuzzy_patterns[target_field]
        keywords = pattern['keywords']
        weights = pattern['weight']
        exclude = pattern.get('exclude', [])
        
        best_match = None
        best_score = 0.0
        
        for field_name in available_fields.keys():
            # 检查排除列表
            if any(exc in field_name for exc in exclude):
                continue
            
            # 计算相似度分数
            score = self._calculate_fuzzy_score(field_name, keywords, weights)
            
            if score > best_score and score >= 0.7:  # 阈值0.7
                best_match = field_name
                best_score = score
        
        if best_match:
            value = available_fields[best_match]
            if self._is_valid_value(value):
                # 记录成功映射
                self._record_mapping(target_field, best_match, best_score, "fuzzy", True)
                return best_match, best_score, "fuzzy"
        
        return None, 0.0, "fuzzy"
    
    def _semantic_analysis(self, target_field: str, available_fields: Dict[str, Any]) -> Tuple[Optional[str], float, str]:
        """第三层：语义分析"""
        if target_field not in self.semantic_rules:
            return None, 0.0, "semantic"
        
        rule = self.semantic_rules[target_field]
        category = rule['category']
        subcategory = rule['subcategory']
        
        # 基于业务逻辑的字段识别
        candidates = []
        
        for field_name in available_fields.keys():
            # 基于类别和子类别的语义分析
            if self._matches_semantic_category(field_name, category, subcategory):
                score = self._calculate_semantic_score(field_name, rule)
                candidates.append((field_name, score))
        
        if candidates:
            # 选择最高分的候选
            best_match, best_score = max(candidates, key=lambda x: x[1])
            if best_score >= 0.6:  # 语义分析阈值
                value = available_fields[best_match]
                if self._is_valid_value(value):
                    # 记录成功映射
                    self._record_mapping(target_field, best_match, best_score, "semantic", True)
                    return best_match, best_score, "semantic"
        
        return None, 0.0, "semantic"
    
    def _historical_learning(self, target_field: str, available_fields: Dict[str, Any]) -> Tuple[Optional[str], float, str]:
        """第四层：历史学习"""
        if target_field not in self.historical_mappings:
            return None, 0.0, "historical"
        
        historical_data = self.historical_mappings[target_field]
        
        # 基于历史成功映射进行学习
        for field_name in available_fields.keys():
            if field_name in historical_data:
                success_rate = historical_data[field_name]['success_rate']
                if success_rate >= 0.8:  # 历史成功率阈值
                    value = available_fields[field_name]
                    if self._is_valid_value(value):
                        # 记录成功映射
                        self._record_mapping(target_field, field_name, success_rate, "historical", True)
                        return field_name, success_rate, "historical"
        
        return None, 0.0, "historical"
    
    def _calculate_fuzzy_score(self, field_name: str, keywords: List[str], weights: Dict[str, float]) -> float:
        """计算模糊匹配分数"""
        score = 0.0
        field_name_upper = field_name.upper()
        
        for keyword in keywords:
            keyword_upper = keyword.upper()
            weight = weights.get(keyword, 0.5)
            
            if keyword_upper in field_name_upper:
                # 计算字符串相似度
                similarity = SequenceMatcher(None, keyword_upper, field_name_upper).ratio()
                score += weight * similarity
        
        return min(score, 1.0)  # 确保分数不超过1.0
    
    def _calculate_semantic_score(self, field_name: str, rule: Dict[str, Any]) -> float:
        """计算语义分析分数"""
        score = 0.0
        
        # 基于描述关键词匹配
        description = rule.get('description', '')
        if description:
            desc_keywords = re.findall(r'[\u4e00-\u9fff]+', description)  # 提取中文关键词
            for keyword in desc_keywords:
                if keyword in field_name:
                    score += 0.3
        
        # 基于相关字段匹配
        related_fields = rule.get('related_fields', [])
        for related_field in related_fields:
            if related_field in field_name:
                score += 0.2
        
        return min(score, 1.0)
    
    def _matches_semantic_category(self, field_name: str, category: str, subcategory: str) -> bool:
        """检查字段是否匹配语义类别"""
        field_lower = field_name.lower()
        
        if category == 'liability':
            liability_keywords = ['应付', '负债', 'payable', 'liability']
            return any(keyword in field_lower for keyword in liability_keywords)
        
        return False
    
    def _is_valid_value(self, value: Any) -> bool:
        """检查值是否有效"""
        if value is None:
            return False
        
        if isinstance(value, (int, float)):
            return not (pd.isna(value) if hasattr(pd, 'isna') else value != value)
        
        if isinstance(value, str):
            return value.strip() != '' and value.strip() != '--'
        
        return True
    
    def _record_mapping(self, target_field: str, mapped_field: str, confidence: float, method: str, success: bool):
        """记录映射结果用于历史学习"""
        if target_field not in self.historical_mappings:
            self.historical_mappings[target_field] = {}
        
        if mapped_field not in self.historical_mappings[target_field]:
            self.historical_mappings[target_field][mapped_field] = {
                'total_attempts': 0,
                'successful_attempts': 0,
                'success_rate': 0.0,
                'last_used': None
            }
        
        mapping_data = self.historical_mappings[target_field][mapped_field]
        mapping_data['total_attempts'] += 1
        if success:
            mapping_data['successful_attempts'] += 1
        mapping_data['success_rate'] = mapping_data['successful_attempts'] / mapping_data['total_attempts']
        mapping_data['last_used'] = datetime.now()
        
        logger.debug(f"[FieldMapper] 记录映射: {target_field} -> {mapped_field}, 成功率: {mapping_data['success_rate']:.2f}")
    
    def get_mapping_statistics(self) -> Dict[str, Any]:
        """获取映射统计信息"""
        stats = {
            'total_fields': len(self.precise_mappings),
            'historical_mappings': len(self.historical_mappings),
            'mapping_methods': ['precise', 'fuzzy', 'semantic', 'historical'],
            'field_coverage': {}
        }
        
        for target_field in self.precise_mappings.keys():
            stats['field_coverage'][target_field] = {
                'precise_candidates': len(self.precise_mappings[target_field]),
                'has_fuzzy_pattern': target_field in self.fuzzy_patterns,
                'has_semantic_rule': target_field in self.semantic_rules,
                'has_historical_data': target_field in self.historical_mappings
            }
        
        return stats


# 创建全局实例
intelligent_field_mapper = IntelligentFieldMapper()
