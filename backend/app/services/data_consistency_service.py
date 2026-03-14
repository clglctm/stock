"""
多源数据一致性检查服务
====================

功能特性：
1. 多源数据对比校验
2. 数据冲突检测
3. 数据质量评分
4. 数据合并策略

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)


class DataConsistencyService:
    """多源数据一致性检查服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 一致性阈值配置
        self.price_tolerance = 0.01  # 价格容差1%
        self.volume_tolerance = 0.05  # 成交量容差5%
        self.date_tolerance = 1  # 日期容差1天
        
        # 数据源权重
        self.source_weights = {
            'eastmoney': 1.0,
            'sina': 0.9,
            'tencent': 0.8,
            'akshare': 0.7,
            'local_cache': 0.5
        }
    
    def compare_data_sources(
        self,
        data_from_multiple_sources: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """
        对比多个数据源的数据
        
        Args:
            data_from_multiple_sources: 各数据源的数据
                格式: {'source1': [data1, data2, ...], 'source2': [data1, data2, ...]}
        
        Returns:
            对比结果
        """
        try:
            if not data_from_multiple_sources or len(data_from_multiple_sources) < 2:
                return {
                    'consistent': True,
                    'message': '数据源数量不足，无法对比'
                }
            
            # 按日期组织数据
            date_map = self._organize_by_date(data_from_multiple_sources)
            
            # 对比数据
            comparison_results = []
            total_comparisons = 0
            consistent_count = 0
            
            for date, sources_data in date_map.items():
                if len(sources_data) < 2:
                    continue
                
                total_comparisons += 1
                comparison = self._compare_single_date(date, sources_data)
                comparison_results.append(comparison)
                
                if comparison['consistent']:
                    consistent_count += 1
            
            # 计算一致性比例
            consistency_rate = consistent_count / total_comparisons if total_comparisons > 0 else 1.0
            
            # 检测数据冲突
            conflicts = self._detect_conflicts(comparison_results)
            
            return {
                'consistent': consistency_rate >= 0.95,
                'consistency_rate': round(consistency_rate * 100, 2),
                'total_comparisons': total_comparisons,
                'consistent_count': consistent_count,
                'conflicts': conflicts,
                'details': comparison_results
            }
            
        except Exception as e:
            self.logger.error(f"多源数据对比失败: {e}")
            return {
                'consistent': False,
                'error': str(e)
            }
    
    def _organize_by_date(
        self,
        data_from_multiple_sources: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, List[Tuple[str, Dict[str, Any]]]]:
        """按日期组织数据"""
        date_map = defaultdict(list)
        
        for source, data_list in data_from_multiple_sources.items():
            for data in data_list:
                date = data.get('date') or data.get('trade_date')
                if date:
                    date_map[date].append((source, data))
        
        return date_map
    
    def _compare_single_date(
        self,
        date: str,
        sources_data: List[Tuple[str, Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """对比单个日期的数据"""
        try:
            # 提取价格和成交量
            prices = {'open': [], 'high': [], 'low': [], 'close': []}
            volumes = []
            sources = []
            
            for source, data in sources_data:
                sources.append(source)
                prices['open'].append(data.get('open', data.get('open_price', 0)))
                prices['high'].append(data.get('high', data.get('high_price', 0)))
                prices['low'].append(data.get('low', data.get('low_price', 0)))
                prices['close'].append(data.get('close', data.get('close_price', 0)))
                volumes.append(data.get('volume', 0))
            
            # 检查价格一致性
            price_variations = {}
            for price_type, price_list in prices.items():
                if price_list:
                    avg_price = statistics.mean(price_list)
                    max_diff = max(abs(p - avg_price) for p in price_list)
                    price_variations[price_type] = {
                        'average': round(avg_price, 2),
                        'max_difference': round(max_diff, 2),
                        'tolerance': self.price_tolerance * avg_price
                    }
            
            # 检查成交量一致性
            volume_avg = statistics.mean(volumes) if volumes else 0
            volume_variations = [
                abs(v - volume_avg) for v in volumes
            ]
            max_volume_diff = max(volume_variations) if volume_variations else 0
            
            # 判断一致性
            is_consistent = True
            issues = []
            
            for price_type, variation in price_variations.items():
                if variation['max_difference'] > variation['tolerance']:
                    is_consistent = False
                    issues.append(f'{price_type}价格差异过大: {variation["max_difference"]:.2f}')
            
            volume_tolerance = self.volume_tolerance * volume_avg
            if max_volume_diff > volume_tolerance:
                is_consistent = False
                issues.append(f'成交量差异过大: {max_volume_diff:.2f}')
            
            return {
                'date': date,
                'consistent': is_consistent,
                'sources': sources,
                'price_variations': price_variations,
                'volume_variation': {
                    'average': round(volume_avg, 2),
                    'max_difference': round(max_volume_diff, 2),
                    'tolerance': round(volume_tolerance, 2)
                },
                'issues': issues
            }
            
        except Exception as e:
            self.logger.error(f"单日期数据对比失败: {e}")
            return {
                'date': date,
                'consistent': False,
                'error': str(e)
            }
    
    def _detect_conflicts(self, comparison_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测数据冲突"""
        conflicts = []
        
        for result in comparison_results:
            if not result.get('consistent', False):
                conflicts.append({
                    'date': result.get('date'),
                    'issues': result.get('issues', []),
                    'sources': result.get('sources', [])
                })
        
        return conflicts
    
    def merge_data_from_sources(
        self,
        data_from_multiple_sources: Dict[str, List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """
        合并多个数据源的数据
        
        Args:
            data_from_multiple_sources: 各数据源的数据
        
        Returns:
            合并后的数据
        """
        try:
            # 按日期组织数据
            date_map = self._organize_by_date(data_from_multiple_sources)
            
            merged_data = []
            
            for date in sorted(date_map.keys()):
                sources_data = date_map[date]
                merged_record = self._merge_single_date(date, sources_data)
                if merged_record:
                    merged_data.append(merged_record)
            
            return merged_data
            
        except Exception as e:
            self.logger.error(f"数据合并失败: {e}")
            return []
    
    def _merge_single_date(
        self,
        date: str,
        sources_data: List[Tuple[str, Dict[str, Any]]]
    ) -> Optional[Dict[str, Any]]:
        """合并单个日期的数据"""
        try:
            if not sources_data:
                return None
            
            # 如果有多个数据源，使用加权平均
            if len(sources_data) > 1:
                return self._weighted_average_merge(date, sources_data)
            
            # 单个数据源，直接返回
            source, data = sources_data[0]
            merged = data.copy()
            merged['data_source'] = source
            return merged
            
        except Exception as e:
            self.logger.error(f"单日期数据合并失败: {e}")
            return None
    
    def _weighted_average_merge(
        self,
        date: str,
        sources_data: List[Tuple[str, Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """加权平均合并"""
        # 提取数据
        prices = {'open': [], 'high': [], 'low': [], 'close': []}
        volumes = []
        amounts = []
        weights = []
        sources = []
        
        for source, data in sources_data:
            weight = self.source_weights.get(source, 0.5)
            weights.append(weight)
            sources.append(source)
            
            prices['open'].append(data.get('open', data.get('open_price', 0)))
            prices['high'].append(data.get('high', data.get('high_price', 0)))
            prices['low'].append(data.get('low', data.get('low_price', 0)))
            prices['close'].append(data.get('close', data.get('close_price', 0)))
            volumes.append(data.get('volume', 0))
            amounts.append(data.get('amount', data.get('turnover', 0)))
        
        # 加权平均
        total_weight = sum(weights)
        
        merged = {
            'date': date,
            'open': sum(p * w for p, w in zip(prices['open'], weights)) / total_weight if total_weight > 0 else 0,
            'high': max(prices['high']) if prices['high'] else 0,  # 最高价取最大值
            'low': min(prices['low']) if prices['low'] else 0,  # 最低价取最小值
            'close': sum(p * w for p, w in zip(prices['close'], weights)) / total_weight if total_weight > 0 else 0,
            'volume': sum(v * w for v, w in zip(volumes, weights)) / total_weight if total_weight > 0 else 0,
            'amount': sum(a * w for a, w in zip(amounts, weights)) / total_weight if total_weight > 0 else 0,
            'data_source': ','.join(sources) if sources else 'merged',
            'source_count': len(sources)
        }
        
        return merged
    
    def calculate_source_quality_score(
        self,
        source_data: List[Dict[str, Any]],
        comparison_results: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        计算各数据源的质量评分
        
        Args:
            source_data: 各数据源的数据
            comparison_results: 对比结果
        
        Returns:
            数据源质量评分
        """
        try:
            source_scores = {}
            
            for comparison in comparison_results:
                sources = comparison.get('sources', [])
                is_consistent = comparison.get('consistent', False)
                
                for source in sources:
                    if source not in source_scores:
                        source_scores[source] = {
                            'consistent_count': 0,
                            'total_count': 0
                        }
                    
                    source_scores[source]['total_count'] += 1
                    if is_consistent:
                        source_scores[source]['consistent_count'] += 1
            
            # 计算质量评分
            quality_scores = {}
            for source, stats in source_scores.items():
                consistency_rate = stats['consistent_count'] / stats['total_count'] if stats['total_count'] > 0 else 0
                quality_scores[source] = round(consistency_rate * 100, 2)
            
            return quality_scores
            
        except Exception as e:
            self.logger.error(f"质量评分计算失败: {e}")
            return {}


# 创建全局实例
data_consistency_service = DataConsistencyService()
