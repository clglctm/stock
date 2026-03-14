"""
数据聚合服务
=============

核心功能：
- 实现不同周期数据聚合算法
- 处理数据缺失和异常值
- 建立数据血缘关系

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class KlineData:
    """K线数据结构"""
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    turnover: float
    period: str = 'daily'


@dataclass
class AggregationResult:
    """聚合结果"""
    success: bool
    data: List[KlineData]
    period: str
    source_period: str
    data_count: int
    quality_score: float
    issues: List[str]
    aggregation_time: datetime


class DataAggregationService:
    """数据聚合服务类"""
    
    def __init__(self):
        self.supported_periods = ['daily', 'weekly', 'monthly', 'quarterly', 'yearly']
        self.aggregation_rules = {
            'weekly': self._aggregate_to_weekly,
            'monthly': self._aggregate_to_monthly,
            'quarterly': self._aggregate_to_quarterly,
            'yearly': self._aggregate_to_yearly
        }
        logger.info("数据聚合服务初始化完成")
    
    def aggregate_data(self, 
                      source_data: List[Dict[str, Any]], 
                      target_period: str,
                      source_period: str = 'daily') -> AggregationResult:
        """数据聚合主方法"""
        try:
            logger.info(f"开始数据聚合: {source_period} -> {target_period}")
            
            # 验证输入参数
            if not self._validate_input(source_data, target_period, source_period):
                return AggregationResult(
                    success=False,
                    data=[],
                    period=target_period,
                    source_period=source_period,
                    data_count=0,
                    quality_score=0.0,
                    issues=["输入参数验证失败"],
                    aggregation_time=datetime.now()
                )
            
            # 数据预处理
            processed_data = self._preprocess_data(source_data)
            if not processed_data:
                return AggregationResult(
                    success=False,
                    data=[],
                    period=target_period,
                    source_period=source_period,
                    data_count=0,
                    quality_score=0.0,
                    issues=["数据预处理失败"],
                    aggregation_time=datetime.now()
                )
            
            # 执行聚合
            aggregated_data = self.aggregation_rules[target_period](processed_data)
            
            # 数据后处理
            final_data = self._postprocess_data(aggregated_data, target_period)
            
            # 计算质量评分
            quality_score = self._calculate_quality_score(source_data, final_data)
            
            # 生成问题报告
            issues = self._generate_issues_report(source_data, final_data)
            
            logger.info(f"数据聚合完成: {len(source_data)} -> {len(final_data)} 条数据")
            
            return AggregationResult(
                success=True,
                data=final_data,
                period=target_period,
                source_period=source_period,
                data_count=len(final_data),
                quality_score=quality_score,
                issues=issues,
                aggregation_time=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"数据聚合失败: {e}")
            return AggregationResult(
                success=False,
                data=[],
                period=target_period,
                source_period=source_period,
                data_count=0,
                quality_score=0.0,
                issues=[f"聚合过程出错: {str(e)}"],
                aggregation_time=datetime.now()
            )
    
    def _validate_input(self, source_data: List[Dict], target_period: str, source_period: str) -> bool:
        """验证输入参数"""
        try:
            # 检查数据是否为空
            if not source_data:
                logger.warning("源数据为空")
                return False
            
            # 检查目标周期是否支持
            if target_period not in self.aggregation_rules:
                logger.warning(f"不支持的目标周期: {target_period}")
                return False
            
            # 检查源周期是否支持
            if source_period not in self.supported_periods:
                logger.warning(f"不支持的源周期: {source_period}")
                return False
            
            # 检查数据格式
            required_fields = ['date', 'open', 'high', 'low', 'close', 'volume']
            for i, item in enumerate(source_data[:5]):  # 只检查前5条数据
                for field in required_fields:
                    if field not in item:
                        logger.warning(f"数据项{i}缺少字段: {field}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"输入验证失败: {e}")
            return False
    
    def _preprocess_data(self, source_data: List[Dict]) -> pd.DataFrame:
        """数据预处理"""
        try:
            # 转换为DataFrame
            df = pd.DataFrame(source_data)
            
            # 数据类型转换
            df['date'] = pd.to_datetime(df['date'])
            df['open'] = pd.to_numeric(df['open'], errors='coerce')
            df['high'] = pd.to_numeric(df['high'], errors='coerce')
            df['low'] = pd.to_numeric(df['low'], errors='coerce')
            df['close'] = pd.to_numeric(df['close'], errors='coerce')
            df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
            df['turnover'] = pd.to_numeric(df.get('turnover', 0), errors='coerce')
            
            # 处理缺失值
            df = df.dropna(subset=['date', 'open', 'high', 'low', 'close', 'volume'])
            
            # 数据排序
            df = df.sort_values('date')
            
            # 数据验证
            df = df[df['high'] >= df['low']]
            df = df[df['open'] >= df['low']]
            df = df[df['open'] <= df['high']]
            df = df[df['close'] >= df['low']]
            df = df[df['close'] <= df['high']]
            df = df[df['volume'] >= 0]
            
            logger.info(f"数据预处理完成: {len(df)} 条有效数据")
            return df
            
        except Exception as e:
            logger.error(f"数据预处理失败: {e}")
            return pd.DataFrame()
    
    def _aggregate_to_weekly(self, df: pd.DataFrame) -> List[KlineData]:
        """聚合为周K数据"""
        try:
            # 按周分组
            df['week'] = df['date'].dt.to_period('W')
            weekly_data = []
            
            for week, group in df.groupby('week'):
                if len(group) == 0:
                    continue
                
                # 计算周K数据
                weekly_kline = KlineData(
                    date=week.start_time.strftime('%Y-%m-%d'),
                    open=float(group.iloc[0]['open']),
                    high=float(group['high'].max()),
                    low=float(group['low'].min()),
                    close=float(group.iloc[-1]['close']),
                    volume=int(group['volume'].sum()),
                    turnover=float(group['turnover'].sum()),
                    period='weekly'
                )
                
                weekly_data.append(weekly_kline)
            
            logger.info(f"周K数据聚合完成: {len(weekly_data)} 条")
            return weekly_data
            
        except Exception as e:
            logger.error(f"周K数据聚合失败: {e}")
            return []
    
    def _aggregate_to_monthly(self, df: pd.DataFrame) -> List[KlineData]:
        """聚合为月K数据"""
        try:
            # 按月分组
            df['month'] = df['date'].dt.to_period('M')
            monthly_data = []
            
            for month, group in df.groupby('month'):
                if len(group) == 0:
                    continue
                
                # 计算月K数据
                monthly_kline = KlineData(
                    date=month.start_time.strftime('%Y-%m-%d'),
                    open=float(group.iloc[0]['open']),
                    high=float(group['high'].max()),
                    low=float(group['low'].min()),
                    close=float(group.iloc[-1]['close']),
                    volume=int(group['volume'].sum()),
                    turnover=float(group['turnover'].sum()),
                    period='monthly'
                )
                
                monthly_data.append(monthly_kline)
            
            logger.info(f"月K数据聚合完成: {len(monthly_data)} 条")
            return monthly_data
            
        except Exception as e:
            logger.error(f"月K数据聚合失败: {e}")
            return []
    
    def _aggregate_to_quarterly(self, df: pd.DataFrame) -> List[KlineData]:
        """聚合为季K数据"""
        try:
            # 按季度分组
            df['quarter'] = df['date'].dt.to_period('Q')
            quarterly_data = []
            
            for quarter, group in df.groupby('quarter'):
                if len(group) == 0:
                    continue
                
                # 计算季K数据
                quarterly_kline = KlineData(
                    date=quarter.start_time.strftime('%Y-%m-%d'),
                    open=float(group.iloc[0]['open']),
                    high=float(group['high'].max()),
                    low=float(group['low'].min()),
                    close=float(group.iloc[-1]['close']),
                    volume=int(group['volume'].sum()),
                    turnover=float(group['turnover'].sum()),
                    period='quarterly'
                )
                
                quarterly_data.append(quarterly_kline)
            
            logger.info(f"季K数据聚合完成: {len(quarterly_data)} 条")
            return quarterly_data
            
        except Exception as e:
            logger.error(f"季K数据聚合失败: {e}")
            return []
    
    def _aggregate_to_yearly(self, df: pd.DataFrame) -> List[KlineData]:
        """聚合为年K数据"""
        try:
            # 按年分组
            df['year'] = df['date'].dt.to_period('Y')
            yearly_data = []
            
            for year, group in df.groupby('year'):
                if len(group) == 0:
                    continue
                
                # 计算年K数据
                yearly_kline = KlineData(
                    date=year.start_time.strftime('%Y-%m-%d'),
                    open=float(group.iloc[0]['open']),
                    high=float(group['high'].max()),
                    low=float(group['low'].min()),
                    close=float(group.iloc[-1]['close']),
                    volume=int(group['volume'].sum()),
                    turnover=float(group['turnover'].sum()),
                    period='yearly'
                )
                
                yearly_data.append(yearly_kline)
            
            logger.info(f"年K数据聚合完成: {len(yearly_data)} 条")
            return yearly_data
            
        except Exception as e:
            logger.error(f"年K数据聚合失败: {e}")
            return []
    
    def _postprocess_data(self, data: List[KlineData], period: str) -> List[KlineData]:
        """数据后处理"""
        try:
            # 数据排序
            data.sort(key=lambda x: x.date)
            
            # 数据验证
            valid_data = []
            for item in data:
                if (item.high >= item.low and 
                    item.open >= item.low and 
                    item.open <= item.high and
                    item.close >= item.low and 
                    item.close <= item.high and
                    item.volume >= 0):
                    valid_data.append(item)
            
            logger.info(f"数据后处理完成: {len(valid_data)} 条有效数据")
            return valid_data
            
        except Exception as e:
            logger.error(f"数据后处理失败: {e}")
            return data
    
    def _calculate_quality_score(self, source_data: List[Dict], aggregated_data: List[KlineData]) -> float:
        """计算数据质量评分"""
        try:
            if not source_data or not aggregated_data:
                return 0.0
            
            # 基础质量评分
            base_score = len(aggregated_data) / len(source_data)
            
            # 数据完整性评分
            completeness_score = 1.0 if len(aggregated_data) > 0 else 0.0
            
            # 数据一致性评分
            consistency_score = 1.0
            for item in aggregated_data:
                if item.high < item.low or item.volume < 0:
                    consistency_score -= 0.1
            
            consistency_score = max(0.0, consistency_score)
            
            # 综合评分
            quality_score = (base_score * 0.4 + completeness_score * 0.3 + consistency_score * 0.3)
            
            return min(1.0, max(0.0, quality_score))
            
        except Exception as e:
            logger.error(f"质量评分计算失败: {e}")
            return 0.0
    
    def _generate_issues_report(self, source_data: List[Dict], aggregated_data: List[KlineData]) -> List[str]:
        """生成问题报告"""
        issues = []
        
        try:
            # 数据量问题
            if len(source_data) == 0:
                issues.append("源数据为空")
            elif len(aggregated_data) == 0:
                issues.append("聚合后数据为空")
            elif len(aggregated_data) < len(source_data) * 0.1:
                issues.append("聚合后数据量过少")
            
            # 数据质量问题
            invalid_count = 0
            for item in aggregated_data:
                if item.high < item.low or item.volume < 0:
                    invalid_count += 1
            
            if invalid_count > 0:
                issues.append(f"发现{invalid_count}条无效数据")
            
            # 时间跨度问题
            if aggregated_data:
                dates = [datetime.strptime(item.date, '%Y-%m-%d') for item in aggregated_data]
                date_range = max(dates) - min(dates)
                if date_range.days < 7:
                    issues.append("数据时间跨度过短")
            
        except Exception as e:
            issues.append(f"问题报告生成失败: {str(e)}")
        
        return issues
    
    def batch_aggregate(self, 
                       requests: List[Dict[str, Any]]) -> List[AggregationResult]:
        """批量数据聚合"""
        try:
            logger.info(f"开始批量数据聚合: {len(requests)} 个请求")
            
            results = []
            for i, request in enumerate(requests):
                try:
                    result = self.aggregate_data(
                        source_data=request.get('source_data', []),
                        target_period=request.get('target_period', 'weekly'),
                        source_period=request.get('source_period', 'daily')
                    )
                    results.append(result)
                    logger.info(f"批量聚合进度: {i+1}/{len(requests)}")
                    
                except Exception as e:
                    logger.error(f"批量聚合第{i+1}个请求失败: {e}")
                    results.append(AggregationResult(
                        success=False,
                        data=[],
                        period=request.get('target_period', 'weekly'),
                        source_period=request.get('source_period', 'daily'),
                        data_count=0,
                        quality_score=0.0,
                        issues=[f"批量聚合失败: {str(e)}"],
                        aggregation_time=datetime.now()
                    ))
            
            logger.info(f"批量数据聚合完成: {len(results)} 个结果")
            return results
            
        except Exception as e:
            logger.error(f"批量数据聚合失败: {e}")
            return []
    
    def get_aggregation_statistics(self, results: List[AggregationResult]) -> Dict[str, Any]:
        """获取聚合统计信息"""
        try:
            if not results:
                return {
                    'total_requests': 0,
                    'successful_requests': 0,
                    'failed_requests': 0,
                    'total_data_points': 0,
                    'average_quality_score': 0.0,
                    'common_issues': []
                }
            
            successful_results = [r for r in results if r.success]
            failed_results = [r for r in results if not r.success]
            
            total_data_points = sum(r.data_count for r in successful_results)
            average_quality_score = np.mean([r.quality_score for r in successful_results]) if successful_results else 0.0
            
            # 统计常见问题
            all_issues = []
            for result in results:
                all_issues.extend(result.issues)
            
            issue_counts = {}
            for issue in all_issues:
                issue_counts[issue] = issue_counts.get(issue, 0) + 1
            
            common_issues = sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            
            return {
                'total_requests': len(results),
                'successful_requests': len(successful_results),
                'failed_requests': len(failed_results),
                'total_data_points': total_data_points,
                'average_quality_score': average_quality_score,
                'common_issues': common_issues
            }
            
        except Exception as e:
            logger.error(f"统计信息生成失败: {e}")
            return {
                'total_requests': 0,
                'successful_requests': 0,
                'failed_requests': 0,
                'total_data_points': 0,
                'average_quality_score': 0.0,
                'common_issues': []
            }
