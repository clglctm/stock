"""
动态字段发现服务
================

实现API响应字段的动态发现和映射候选生成：
1. 字段扫描器 - 提取API响应中的所有字段
2. 模式匹配器 - 基于关键词模式匹配字段
3. 映射生成器 - 生成字段映射候选
4. 版本演进支持 - 支持字段名称的版本演进

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-18
"""

import logging
import re
from typing import Dict, List, Optional, Set, Tuple, Any
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class FieldScanner:
    """字段扫描器 - 提取API响应中的所有字段"""
    
    def __init__(self):
        """初始化字段扫描器"""
        self.scan_patterns = {
            'chinese_fields': re.compile(r'[\u4e00-\u9fff]+'),  # 中文字段
            'english_fields': re.compile(r'[A-Z_]+'),           # 英文字段
            'mixed_fields': re.compile(r'[\u4e00-\u9fff\w_]+')  # 混合字段
        }
        
        logger.info("字段扫描器初始化完成")
    
    def scan_fields(self, api_response: Any) -> Dict[str, Any]:
        """
        扫描API响应中的所有字段
        
        Args:
            api_response: API响应数据（DataFrame或Dict）
            
        Returns:
            Dict[str, Any]: 扫描结果
        """
        try:
            fields_info = {
                'total_fields': 0,
                'chinese_fields': [],
                'english_fields': [],
                'mixed_fields': [],
                'field_values': {},
                'field_types': {},
                'scan_timestamp': datetime.now()
            }
            
            if isinstance(api_response, pd.DataFrame):
                fields_info = self._scan_dataframe(api_response, fields_info)
            elif isinstance(api_response, dict):
                fields_info = self._scan_dict(api_response, fields_info)
            elif hasattr(api_response, 'index'):  # pandas Series
                fields_info = self._scan_series(api_response, fields_info)
            else:
                logger.warning(f"不支持的API响应类型: {type(api_response)}")
                return fields_info
            
            fields_info['total_fields'] = len(fields_info['field_values'])
            logger.debug(f"[FieldScanner] 扫描完成: {fields_info['total_fields']}个字段")
            
            return fields_info
            
        except Exception as e:
            logger.error(f"[FieldScanner] 字段扫描异常: {e}")
            return {'total_fields': 0, 'error': str(e)}
    
    def _scan_dataframe(self, df: pd.DataFrame, fields_info: Dict[str, Any]) -> Dict[str, Any]:
        """扫描DataFrame字段"""
        if df.empty:
            return fields_info
        
        # 获取最新一行数据
        latest_row = df.iloc[-1] if len(df) > 0 else df.iloc[0]
        
        for field_name in df.columns:
            field_value = latest_row[field_name]
            
            # 分类字段
            if self.scan_patterns['chinese_fields'].search(field_name):
                fields_info['chinese_fields'].append(field_name)
            elif self.scan_patterns['english_fields'].match(field_name):
                fields_info['english_fields'].append(field_name)
            else:
                fields_info['mixed_fields'].append(field_name)
            
            # 记录字段值和类型
            fields_info['field_values'][field_name] = field_value
            fields_info['field_types'][field_name] = type(field_value).__name__
        
        return fields_info
    
    def _scan_dict(self, data_dict: Dict[str, Any], fields_info: Dict[str, Any]) -> Dict[str, Any]:
        """扫描字典字段"""
        for field_name, field_value in data_dict.items():
            # 分类字段
            if self.scan_patterns['chinese_fields'].search(field_name):
                fields_info['chinese_fields'].append(field_name)
            elif self.scan_patterns['english_fields'].match(field_name):
                fields_info['english_fields'].append(field_name)
            else:
                fields_info['mixed_fields'].append(field_name)
            
            # 记录字段值和类型
            fields_info['field_values'][field_name] = field_value
            fields_info['field_types'][field_name] = type(field_value).__name__
        
        return fields_info
    
    def _scan_series(self, series: pd.Series, fields_info: Dict[str, Any]) -> Dict[str, Any]:
        """扫描Series字段"""
        for field_name in series.index:
            field_value = series[field_name]
            
            # 分类字段
            if self.scan_patterns['chinese_fields'].search(field_name):
                fields_info['chinese_fields'].append(field_name)
            elif self.scan_patterns['english_fields'].match(field_name):
                fields_info['english_fields'].append(field_name)
            else:
                fields_info['mixed_fields'].append(field_name)
            
            # 记录字段值和类型
            fields_info['field_values'][field_name] = field_value
            fields_info['field_types'][field_name] = type(field_value).__name__
        
        return fields_info


class PatternMatcher:
    """模式匹配器 - 基于关键词模式匹配字段"""
    
    def __init__(self):
        """初始化模式匹配器"""
        self.keyword_patterns = {
            'notes_payable': {
                'primary': ['应付', '票据', 'PAYABLE', 'NOTE'],
                'secondary': ['短期', 'SHORT', 'CURRENT'],
                'exclude': ['应收', 'RECEIVABLE', 'RECE']
            },
            'accounts_receivable': {
                'primary': ['应收', '账款', 'RECEIVABLE', 'RECE'],
                'secondary': ['客户', 'CUSTOMER', 'CLIENT'],
                'exclude': ['应付', 'PAYABLE']
            },
            'other_receivables': {
                'primary': ['其他', '应收', 'OTHER', 'RECE'],
                'secondary': ['其他应收', 'OTHER_RECE'],
                'exclude': ['应付', 'PAYABLE']
            },
            'prepaid_expenses': {
                'primary': ['预付', 'PREPAY', 'PREPAYMENT'],
                'secondary': ['账款', '费用', 'EXPENSE'],
                'exclude': ['应收', 'RECEIVABLE']
            },
            'inventory': {
                'primary': ['存货', '库存', 'INVENTORY', 'STOCK'],
                'secondary': ['商品', 'GOODS', 'PRODUCT'],
                'exclude': ['固定资产', 'FIXED_ASSET']
            },
            'fixed_assets': {
                'primary': ['固定资产', 'FIXED', 'ASSET'],
                'secondary': ['设备', 'EQUIPMENT', 'MACHINERY'],
                'exclude': ['存货', 'INVENTORY']
            },
            'cash_and_equivalents': {
                'primary': ['货币', '现金', 'CASH', 'MONETARY'],
                'secondary': ['资金', 'FUND', 'EQUIVALENT'],
                'exclude': ['应收', 'RECEIVABLE']
            },
            'trading_securities': {
                'primary': ['交易', '金融', 'TRADING', 'SECURITY'],
                'secondary': ['资产', 'ASSET', 'FINANCIAL'],
                'exclude': ['固定资产', 'FIXED_ASSET']
            },
            'short_term_debt': {
                'primary': ['短期', '借款', 'SHORT', 'LOAN'],
                'secondary': ['债务', 'DEBT', 'BORROWING'],
                'exclude': ['长期', 'LONG_TERM']
            },
            'long_term_debt': {
                'primary': ['长期', '借款', 'LONG', 'LOAN'],
                'secondary': ['债务', 'DEBT', 'BORROWING'],
                'exclude': ['短期', 'SHORT_TERM']
            },
            'bonds_payable': {
                'primary': ['债券', '应付', 'BOND', 'PAYABLE'],
                'secondary': ['债务', 'DEBT', 'LIABILITY'],
                'exclude': ['应收', 'RECEIVABLE']
            },
            'current_liabilities': {
                'primary': ['流动', '负债', 'CURRENT', 'LIABILITY'],
                'secondary': ['合计', 'TOTAL', 'SUM'],
                'exclude': ['非流动', 'NON_CURRENT']
            },
            'non_current_liabilities': {
                'primary': ['非流动', '负债', 'NON_CURRENT', 'LIABILITY'],
                'secondary': ['一年内', '到期', '1YEAR'],
                'exclude': ['流动', 'CURRENT']
            }
        }
        
        logger.info("模式匹配器初始化完成")
    
    def match_fields(self, target_field: str, scanned_fields: Dict[str, Any]) -> List[Tuple[str, float]]:
        """
        基于模式匹配字段
        
        Args:
            target_field: 目标字段名
            scanned_fields: 扫描的字段信息
            
        Returns:
            List[Tuple[str, float]]: 匹配结果列表 (字段名, 匹配分数)
        """
        if target_field not in self.keyword_patterns:
            return []
        
        pattern = self.keyword_patterns[target_field]
        primary_keywords = pattern['primary']
        secondary_keywords = pattern['secondary']
        exclude_keywords = pattern['exclude']
        
        matches = []
        field_values = scanned_fields.get('field_values', {})
        
        for field_name in field_values.keys():
            # 检查排除关键词
            if any(exc.lower() in field_name.lower() for exc in exclude_keywords):
                continue
            
            # 计算匹配分数
            score = self._calculate_pattern_score(
                field_name, primary_keywords, secondary_keywords
            )
            
            if score > 0.3:  # 最低匹配阈值
                matches.append((field_name, score))
        
        # 按分数降序排列
        matches.sort(key=lambda x: x[1], reverse=True)
        
        logger.debug(f"[PatternMatcher] {target_field} 匹配到 {len(matches)} 个字段")
        return matches
    
    def _calculate_pattern_score(self, field_name: str, primary_keywords: List[str], secondary_keywords: List[str]) -> float:
        """计算模式匹配分数"""
        score = 0.0
        field_name_lower = field_name.lower()
        
        # 主要关键词匹配（权重0.7）
        for keyword in primary_keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in field_name_lower:
                # 计算匹配强度
                match_strength = len(keyword_lower) / len(field_name_lower)
                score += 0.7 * match_strength
        
        # 次要关键词匹配（权重0.3）
        for keyword in secondary_keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in field_name_lower:
                match_strength = len(keyword_lower) / len(field_name_lower)
                score += 0.3 * match_strength
        
        return min(score, 1.0)  # 确保分数不超过1.0


class MappingGenerator:
    """映射生成器 - 生成字段映射候选"""
    
    def __init__(self):
        """初始化映射生成器"""
        self.version_patterns = {
            'chinese_to_english': {
                '应付票据': ['NOTE_PAYABLE', 'PAYABLE_NOTE'],
                '应收账款': ['ACCOUNTS_RECEIVABLE', 'RECEIVABLE'],
                '其他应收款': ['OTHER_RECEIVABLE', 'OTHER_RECE'],
                '预付账款': ['PREPAYMENT', 'PREPAID'],
                '存货': ['INVENTORY', 'STOCK'],
                '固定资产': ['FIXED_ASSET', 'FIXED_ASSETS'],
                '货币资金': ['MONETARY_FUND', 'CASH'],
                '交易性金融资产': ['TRADING_SECURITY', 'TRADE_ASSET'],
                '短期借款': ['SHORT_LOAN', 'SHORT_TERM_LOAN'],
                '长期借款': ['LONG_LOAN', 'LONG_TERM_LOAN'],
                '应付债券': ['BOND_PAYABLE', 'PAYABLE_BOND'],
                '流动负债合计': ['CURRENT_LIABILITY', 'TOTAL_CURRENT_LIAB'],
                '一年内到期的非流动负债': ['NON_CURRENT_LIAB_1YEAR', 'NON_CURRENT_LIABILITY']
            }
        }
        
        logger.info("映射生成器初始化完成")
    
    def generate_candidates(self, target_field: str, pattern_matches: List[Tuple[str, float]]) -> List[Dict[str, Any]]:
        """
        生成字段映射候选
        
        Args:
            target_field: 目标字段名
            pattern_matches: 模式匹配结果
            
        Returns:
            List[Dict[str, Any]]: 映射候选列表
        """
        candidates = []
        
        for field_name, pattern_score in pattern_matches:
            candidate = {
                'target_field': target_field,
                'source_field': field_name,
                'pattern_score': pattern_score,
                'version_score': self._calculate_version_score(target_field, field_name),
                'confidence': 0.0,
                'mapping_method': 'discovered',
                'discovery_timestamp': datetime.now()
            }
            
            # 计算综合置信度
            candidate['confidence'] = self._calculate_confidence(candidate)
            candidates.append(candidate)
        
        # 按置信度降序排列
        candidates.sort(key=lambda x: x['confidence'], reverse=True)
        
        logger.debug(f"[MappingGenerator] 为 {target_field} 生成 {len(candidates)} 个候选")
        return candidates
    
    def _calculate_version_score(self, target_field: str, field_name: str) -> float:
        """计算版本演进分数"""
        # 检查是否在版本模式中
        for chinese_name, english_variants in self.version_patterns['chinese_to_english'].items():
            if chinese_name in field_name:
                for variant in english_variants:
                    if variant.lower() in field_name.lower():
                        return 0.9  # 高版本匹配分数
        
        return 0.0
    
    def _calculate_confidence(self, candidate: Dict[str, Any]) -> float:
        """计算综合置信度"""
        pattern_score = candidate['pattern_score']
        version_score = candidate['version_score']
        
        # 综合评分公式
        confidence = (pattern_score * 0.7) + (version_score * 0.3)
        return min(confidence, 1.0)


class FieldDiscoveryService:
    """动态字段发现服务 - 主服务类"""
    
    def __init__(self):
        """初始化动态字段发现服务"""
        self.field_scanner = FieldScanner()
        self.pattern_matcher = PatternMatcher()
        self.mapping_generator = MappingGenerator()
        
        # 发现历史记录
        self.discovery_history = {}
        
        logger.info("动态字段发现服务初始化完成")
    
    async def discover_fields(self, api_response: Any, target_fields: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """
        发现字段映射
        
        Args:
            api_response: API响应数据
            target_fields: 目标字段列表
            
        Returns:
            Dict[str, List[Dict[str, Any]]]: 发现结果
        """
        try:
            # 扫描字段
            scanned_fields = self.field_scanner.scan_fields(api_response)
            
            if scanned_fields.get('total_fields', 0) == 0:
                logger.warning("[FieldDiscovery] 未发现任何字段")
                return {}
            
            discovery_results = {}
            
            # 为每个目标字段进行发现
            for target_field in target_fields:
                # 模式匹配
                pattern_matches = self.pattern_matcher.match_fields(target_field, scanned_fields)
                
                # 生成映射候选
                candidates = self.mapping_generator.generate_candidates(target_field, pattern_matches)
                
                discovery_results[target_field] = candidates
                
                # 记录发现历史
                self._record_discovery(target_field, candidates)
            
            logger.info(f"[FieldDiscovery] 发现完成: {len(target_fields)}个目标字段")
            return discovery_results
            
        except Exception as e:
            logger.error(f"[FieldDiscovery] 字段发现异常: {e}")
            return {}
    
    def _record_discovery(self, target_field: str, candidates: List[Dict[str, Any]]):
        """记录发现历史"""
        if target_field not in self.discovery_history:
            self.discovery_history[target_field] = []
        
        discovery_record = {
            'timestamp': datetime.now(),
            'candidates_count': len(candidates),
            'top_candidate': candidates[0] if candidates else None,
            'candidates': candidates
        }
        
        self.discovery_history[target_field].append(discovery_record)
        
        # 保持最近10次发现记录
        if len(self.discovery_history[target_field]) > 10:
            self.discovery_history[target_field] = self.discovery_history[target_field][-10:]
    
    def get_discovery_statistics(self) -> Dict[str, Any]:
        """获取发现统计信息"""
        stats = {
            'total_target_fields': len(self.discovery_history),
            'discovery_history': {},
            'average_candidates_per_field': 0,
            'most_discovered_field': None
        }
        
        total_candidates = 0
        max_candidates = 0
        most_discovered_field = None
        
        for target_field, history in self.discovery_history.items():
            field_stats = {
                'discovery_count': len(history),
                'total_candidates': sum(record['candidates_count'] for record in history),
                'latest_discovery': history[-1]['timestamp'] if history else None,
                'top_candidate_confidence': history[-1]['top_candidate']['confidence'] if history and history[-1]['top_candidate'] else 0
            }
            
            stats['discovery_history'][target_field] = field_stats
            
            total_candidates += field_stats['total_candidates']
            if field_stats['total_candidates'] > max_candidates:
                max_candidates = field_stats['total_candidates']
                most_discovered_field = target_field
        
        if stats['total_target_fields'] > 0:
            stats['average_candidates_per_field'] = total_candidates / stats['total_target_fields']
        
        stats['most_discovered_field'] = most_discovered_field
        
        return stats


# 创建全局实例
field_discovery_service = FieldDiscoveryService()
