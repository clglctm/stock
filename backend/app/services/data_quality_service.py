"""
数据质量检查服务
================

功能特性：
1. 数据完整性检查
2. 数据一致性检查
3. 数据准确性验证
4. 质量评分生成
5. 质量问题报告

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-20
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import SessionLocal

logger = logging.getLogger(__name__)


class DataQualityService:
    """数据质量检查服务"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def check_stock_data_quality(
        self,
        stock_code: str,
        period: str = 'daily',
        days: int = 365
    ) -> Dict[str, Any]:
        """
        检查单只股票的数据质量
        
        Args:
            stock_code: 股票代码
            period: 周期（daily/weekly/monthly）
            days: 检查天数
        
        Returns:
            质量检查结果
        """
        db = SessionLocal()
        try:
            # 计算日期范围
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)
            
            # 获取数据
            query = text("""
                SELECT trade_date, open_price, close_price, high_price, low_price, volume, turnover
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                  AND period = :period
                  AND trade_date >= :start_date
                  AND trade_date <= :end_date
                ORDER BY trade_date
            """)
            
            result = db.execute(query, {
                'stock_code': stock_code,
                'period': period,
                'start_date': start_date,
                'end_date': end_date
            })
            
            records = result.fetchall()
            
            if not records:
                return {
                    'stock_code': stock_code,
                    'quality_score': 0,
                    'coverage': 0,
                    'completeness': 0,
                    'consistency': 0,
                    'accuracy': 0,
                    'issues': ['无数据'],
                    'total_days': days,
                    'covered_days': 0
                }
            
            # 数据质量检查
            coverage = len(records) / days
            completeness = self._check_completeness(records)
            consistency = self._check_consistency(records)
            accuracy = self._check_accuracy(records)
            
            # 生成质量问题列表
            issues = self._identify_issues(records, coverage, completeness, consistency, accuracy)
            
            # 计算质量评分
            quality_score = (
                coverage * 0.25 +
                completeness * 0.25 +
                consistency * 0.25 +
                accuracy * 0.25
            ) * 100
            
            return {
                'stock_code': stock_code,
                'quality_score': round(quality_score, 2),
                'coverage': round(coverage * 100, 2),
                'completeness': round(completeness * 100, 2),
                'consistency': round(consistency * 100, 2),
                'accuracy': round(accuracy * 100, 2),
                'issues': issues,
                'total_days': days,
                'covered_days': len(records),
                'earliest_date': records[0][0].isoformat() if records else None,
                'latest_date': records[-1][0].isoformat() if records else None
            }
            
        except Exception as e:
            self.logger.error(f"检查数据质量失败 {stock_code}: {e}")
            return {
                'stock_code': stock_code,
                'quality_score': 0,
                'error': str(e)
            }
        finally:
            db.close()
    
    def _check_completeness(self, records: List[Tuple]) -> float:
        """检查数据完整性"""
        if not records:
            return 0.0
        
        # 检查每条记录的必填字段
        complete_count = 0
        for record in records:
            if all([record[i] is not None and record[i] > 0 for i in range(1, 7)]):
                complete_count += 1
        
        return complete_count / len(records) if records else 0.0
    
    def _check_consistency(self, records: List[Tuple]) -> float:
        """检查数据一致性"""
        if not records or len(records) < 2:
            return 1.0
        
        consistent_count = 0
        for i in range(len(records)):
            record = records[i]
            _, open_price, close_price, high_price, low_price, volume, turnover = record
            
            # 检查价格逻辑一致性
            if (high_price >= low_price and
                high_price >= open_price and
                high_price >= close_price and
                low_price <= open_price and
                low_price <= close_price):
                consistent_count += 1
        
        return consistent_count / len(records) if records else 0.0
    
    def _check_accuracy(self, records: List[Tuple]) -> float:
        """检查数据准确性"""
        if not records or len(records) < 2:
            return 1.0
        
        accurate_count = 0
        for i in range(len(records)):
            record = records[i]
            _, open_price, close_price, high_price, low_price, volume, turnover = record
            
            # 检查价格变化是否合理（涨跌幅不超过20%）
            if i > 0:
                prev_close = records[i-1][2]  # 前一日收盘价
                if prev_close > 0:
                    price_change = abs(close_price - prev_close) / prev_close
                    if price_change <= 0.2:  # 单日涨跌幅不超过20%
                        accurate_count += 1
                else:
                    accurate_count += 1
            else:
                accurate_count += 1
            
            # 检查成交量是否合理
            if volume >= 0 and turnover >= 0:
                accurate_count += 1
        
        return accurate_count / (len(records) * 2)  # 每记录2个检查点
    
    def _identify_issues(
        self,
        records: List[Tuple],
        coverage: float,
        completeness: float,
        consistency: float,
        accuracy: float
    ) -> List[str]:
        """识别质量问题"""
        issues = []
        
        # 覆盖率问题
        if coverage < 0.8:
            issues.append(f'数据覆盖率低 ({coverage*100:.1f}%)')
        
        # 完整性问题
        if completeness < 0.95:
            issues.append(f'数据完整性不足 ({completeness*100:.1f}%)')
        
        # 一致性问题
        if consistency < 0.95:
            issues.append(f'数据一致性问题 ({consistency*100:.1f}%)')
        
        # 准确性问题
        if accuracy < 0.9:
            issues.append(f'数据准确性待验证 ({accuracy*100:.1f}%)')
        
        # 详细问题检查
        for record in records[:10]:  # 检查前10条
            _, open_price, close_price, high_price, low_price, volume, turnover = record
            
            # 检查异常价格
            if high_price < low_price:
                issues.append(f'日期 {record[0]}: 最高价低于最低价')
            if high_price < open_price or high_price < close_price:
                issues.append(f'日期 {record[0]}: 最高价不合理')
            if low_price > open_price or low_price > close_price:
                issues.append(f'日期 {record[0]}: 最低价不合理')
        
        return issues
    
    async def batch_check_quality(
        self,
        stock_codes: Optional[List[str]] = None,
        period: str = 'daily'
    ) -> Dict[str, Any]:
        """
        批量检查股票数据质量
        
        Args:
            stock_codes: 股票代码列表，None表示检查所有股票
            period: 周期
        
        Returns:
            批量质量检查结果
        """
        db = SessionLocal()
        try:
            # 获取股票列表
            if stock_codes is None:
                query = text("SELECT DISTINCT code FROM stocks")
                result = db.execute(query)
                stock_codes = [row[0] for row in result.fetchall()]
            
            total_stocks = len(stock_codes)
            quality_results = []
            quality_scores = []
            
            for stock_code in stock_codes:
                quality = await self.check_stock_data_quality(stock_code, period)
                quality_results.append(quality)
                quality_scores.append(quality.get('quality_score', 0))
            
            # 计算统计信息
            avg_score = sum(quality_scores) / len(quality_scores) if quality_scores else 0
            min_score = min(quality_scores) if quality_scores else 0
            max_score = max(quality_scores) if quality_scores else 0
            
            return {
                'total_stocks': total_stocks,
                'average_score': round(avg_score, 2),
                'min_score': round(min_score, 2),
                'max_score': round(max_score, 2),
                'results': quality_results,
                'summary': {
                    'excellent': sum(1 for s in quality_scores if s >= 90),
                    'good': sum(1 for s in quality_scores if 70 <= s < 90),
                    'fair': sum(1 for s in quality_scores if 50 <= s < 70),
                    'poor': sum(1 for s in quality_scores if s < 50)
                }
            }
            
        except Exception as e:
            self.logger.error(f"批量检查失败: {e}")
            return {'error': str(e)}
        finally:
            db.close()
    
    async def generate_quality_report(
        self,
        stock_code: Optional[str] = None,
        period: str = 'daily'
    ) -> Dict[str, Any]:
        """
        生成数据质量报告
        
        Args:
            stock_code: 股票代码，None表示整体报告
            period: 周期
        
        Returns:
            质量报告
        """
        if stock_code:
            # 单个股票报告
            quality = await self.check_stock_data_quality(stock_code, period)
            return {
                'type': 'stock',
                'stock_code': stock_code,
                'quality': quality,
                'generated_at': datetime.now().isoformat()
            }
        else:
            # 整体报告
            batch_result = await self.batch_check_quality(period=period)
            return {
                'type': 'overall',
                'summary': batch_result.get('summary', {}),
                'statistics': {
                    'total_stocks': batch_result.get('total_stocks', 0),
                    'average_score': batch_result.get('average_score', 0),
                    'min_score': batch_result.get('min_score', 0),
                    'max_score': batch_result.get('max_score', 0)
                },
                'generated_at': datetime.now().isoformat()
            }


# 创建全局实例
data_quality_service = DataQualityService()
