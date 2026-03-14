"""
数据验证器服务
==============

功能特性：
1. 异常数据检测
2. 数据合理性验证
3. 自动修复机制
4. 数据标记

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


class DataValidator:
    """数据验证器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 验证规则配置
        self.max_price_change = 0.2  # 最大价格变化率（20%）
        self.min_price = 0.01  # 最小价格
        self.max_price = 10000  # 最大价格
        self.max_volume = 10**12  # 最大成交量
    
    async def validate_stock_data(
        self,
        stock_code: str,
        period: str = 'daily',
        days: int = 90
    ) -> Dict[str, Any]:
        """
        验证股票数据
        
        Args:
            stock_code: 股票代码
            period: 周期
            days: 验证天数
        
        Returns:
            验证结果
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
                    'valid': False,
                    'issues': ['无数据'],
                    'anomalies': []
                }
            
            # 检测异常
            anomalies = self._detect_anomalies(records)
            
            # 分类问题
            issues = self._classify_issues(anomalies)
            
            is_valid = len(anomalies) == 0
            
            return {
                'stock_code': stock_code,
                'valid': is_valid,
                'total_records': len(records),
                'anomaly_count': len(anomalies),
                'anomalies': anomalies,
                'issues': issues
            }
            
        except Exception as e:
            self.logger.error(f"验证数据失败 {stock_code}: {e}")
            return {
                'stock_code': stock_code,
                'valid': False,
                'error': str(e)
            }
        finally:
            db.close()
    
    def _detect_anomalies(self, records: List[Tuple]) -> List[Dict[str, Any]]:
        """检测异常数据"""
        anomalies = []
        
        for i, record in enumerate(records):
            _, open_price, close_price, high_price, low_price, volume, turnover = record
            
            # 检查价格逻辑
            if high_price < low_price:
                anomalies.append({
                    'type': 'price_logic_error',
                    'message': '最高价低于最低价',
                    'index': i,
                    'date': record[0],
                    'data': {
                        'high_price': high_price,
                        'low_price': low_price
                    }
                })
            
            # 检查价格范围
            if high_price > open_price:
                anomalies.append({
                    'type': 'price_range_error',
                    'message': '最高价低于开盘价',
                    'index': i,
                    'date': record[0],
                    'data': {
                        'high_price': high_price,
                        'open_price': open_price
                    }
                })
            
            if high_price > close_price:
                anomalies.append({
                    'type': 'price_range_error',
                    'message': '最高价低于收盘价',
                    'index': i,
                    'date': record[0],
                    'data': {
                        'high_price': high_price,
                        'close_price': close_price
                    }
                })
            
            if low_price < open_price:
                anomalies.append({
                    'type': 'price_range_error',
                    'message': '最低价高于开盘价',
                    'index': i,
                    'date': record[0],
                    'data': {
                        'low_price': low_price,
                        'open_price': open_price
                    }
                })
            
            if low_price < close_price:
                anomalies.append({
                    'type': 'price_range_error',
                    'message': '最低价高于收盘价',
                    'index': i,
                    'date': record[0],
                    'data': {
                        'low_price': low_price,
                        'close_price': close_price
                    }
                })
            
            # 检查价格变化
            if i > 0:
                prev_close = records[i-1][2]
                if prev_close > 0:
                    price_change = abs(close_price - prev_close) / prev_close
                    if price_change > self.max_price_change:
                        anomalies.append({
                            'type': 'extreme_price_change',
                            'message': f'价格变化过大: {price_change*100:.1f}%',
                            'index': i,
                            'date': record[0],
                            'data': {
                                'prev_close': prev_close,
                                'current_close': close_price,
                                'change_rate': price_change
                            }
                        })
            
            # 检查异常值
            if open_price <= 0 or close_price <= 0 or high_price <= 0 or low_price <= 0:
                anomalies.append({
                    'type': 'zero_or_negative_price',
                    'message': '价格为零或负数',
                    'index': i,
                    'date': record[0],
                    'data': {
                        'open_price': open_price,
                        'close_price': close_price,
                        'high_price': high_price,
                        'low_price': low_price
                    }
                })
            
            if volume < 0 or turnover < 0:
                anomalies.append({
                    'type': 'negative_volume',
                    'message': '成交量为负数',
                    'index': i,
                    'date': record[0],
                    'data': {
                        'volume': volume,
                        'turnover': turnover
                    }
                })
        
        return anomalies
    
    def _classify_issues(self, anomalies: List[Dict[str, Any]]) -> List[str]:
        """分类问题"""
        issue_types = {}
        
        for anomaly in anomalies:
            issue_type = anomaly['type']
            if issue_type not in issue_types:
                issue_types[issue_type] = 0
            issue_types[issue_type] += 1
        
        issues = []
        for issue_type, count in issue_types.items():
            issues.append(f'{issue_type}: {count}条')
        
        return issues
    
    async def auto_fix_anomalies(
        self,
        stock_code: str,
        anomalies: List[Dict[str, Any]],
        period: str = 'daily'
    ) -> Dict[str, Any]:
        """
        自动修复异常数据
        
        Args:
            stock_code: 股票代码
            anomalies: 异常列表
            period: 周期
        
        Returns:
            修复结果
        """
        if not anomalies:
            return {
                'stock_code': stock_code,
                'fixed_count': 0,
                'skipped_count': 0
            }
        
        db = SessionLocal()
        fixed_count = 0
        skipped_count = 0
        
        try:
            for anomaly in anomalies:
                if anomaly['type'] == 'price_logic_error':
                    # 修复价格逻辑错误
                    fixed = await self._fix_price_logic(
                        db, stock_code, anomaly, period
                    )
                    if fixed:
                        fixed_count += 1
                    else:
                        skipped_count += 1
                elif anomaly['type'] in ['price_range_error', 'zero_or_negative_price']:
                    # 修复价格范围错误
                    fixed = await self._fix_price_range(
                        db, stock_code, anomaly, period
                    )
                    if fixed:
                        fixed_count += 1
                    else:
                        skipped_count += 1
                else:
                    # 其他异常暂时跳过
                    skipped_count += 1
            
            db.commit()
            
            return {
                'stock_code': stock_code,
                'fixed_count': fixed_count,
                'skipped_count': skipped_count,
                'total': len(anomalies)
            }
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"自动修复失败 {stock_code}: {e}")
            return {
                'stock_code': stock_code,
                'error': str(e)
            }
        finally:
            db.close()
    
    async def _fix_price_logic(
        self,
        db: Session,
        stock_code: str,
        anomaly: Dict[str, Any],
        period: str
    ) -> bool:
        """修复价格逻辑错误"""
        try:
            date = anomaly['date']
            high_price = anomaly['data']['high_price']
            low_price = anomaly['data']['low_price']
            
            # 简单修复：交换高低价
            if high_price < low_price:
                # 查询原始数据
                query = text("""
                    SELECT open_price, close_price, high_price, low_price
                    FROM stock_kline_data
                    WHERE stock_code = :stock_code
                      AND period = :period
                      AND trade_date = :date
                """)
                
                result = db.execute(query, {
                    'stock_code': stock_code,
                    'period': period,
                    'date': date
                })
                
                row = result.fetchone()
                if not row:
                    return False
                
                open_price, close_price, high, low = row
                
                # 修复：确保高价>=低价
                new_high = max(high, low, open_price, close_price)
                new_low = min(high, low, open_price, close_price)
                
                # 更新数据库
                update_query = text("""
                    UPDATE stock_kline_data
                    SET high_price = :high_price,
                        low_price = :low_price,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE stock_code = :stock_code
                      AND period = :period
                      AND trade_date = :date
                """)
                
                db.execute(update_query, {
                    'stock_code': stock_code,
                    'period': period,
                    'date': date,
                    'high_price': new_high,
                    'low_price': new_low
                })
                
                return True
        except Exception as e:
            self.logger.error(f"修复价格逻辑失败: {e}")
            return False
    
    async def _fix_price_range(
        self,
        db: Session,
        stock_code: str,
        anomaly: Dict[str, Any],
        period: str
    ) -> bool:
        """修复价格范围错误"""
        # 暂时不修复价格范围错误，仅记录
        return False


# 创建全局实例
data_validator = DataValidator()

# 创建严格验证器实例（别名）
strict_data_validator = data_validator
