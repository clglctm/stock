"""
批量统计服务模块
================

提供CSV文件批量统计计算功能：
- 从CSV文件解析预测结果
- 获取实际价格数据（数据库优先，外部数据源回退）
- 计算方向正确性和天数正确性
- 更新KNN_TJ表统计结果

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, date, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.knn_tj import KNNTJ
from app.models.stock import StockKlineData
from app.services.akshare_service import AkShareService

logger = logging.getLogger(__name__)


class BatchStatisticsService:
    """批量统计服务"""
    
    def __init__(self):
        self.akshare_service = AkShareService()
    
    async def get_stock_price_data(
        self,
        stock_code: str,
        target_date: date,
        db: Session
    ) -> Optional[Dict[str, float]]:
        """
        获取指定日期的股票价格数据（收盘价和最高价）
        仅从本地数据库查询记录
        
        Args:
            stock_code: 股票代码
            target_date: 目标日期
            db: 数据库会话
            
        Returns:
            包含close_price和high_price的字典，如果获取失败返回None
        """
        try:
            # 首先尝试从数据库查询（允许前后3天的容差）
            start_date = target_date - timedelta(days=3)
            end_date = target_date + timedelta(days=3)
            
            query = text("""
                SELECT close_price, high_price, trade_date
                FROM stock_kline_data
                WHERE stock_code = :stock_code
                AND period = 'daily'
                AND trade_date >= :start_date
                AND trade_date <= :end_date
                ORDER BY ABS(EXTRACT(EPOCH FROM (trade_date - :target_date)))
                LIMIT 1
            """)
            
            # 使用savepoint来隔离查询，避免影响主事务
            try:
                result = db.execute(query, {
                    'stock_code': stock_code,
                    'start_date': start_date,
                    'end_date': end_date,
                    'target_date': target_date
                })
                
                row = result.fetchone()
                if row and row[0] and row[1]:
                    close_price = float(row[0])
                    high_price = float(row[1])
                    actual_date = row[2]
                    logger.debug(f"从数据库获取价格: {stock_code} at {actual_date} = close:{close_price}, high:{high_price}")
                    return {
                        'close_price': close_price,
                        'high_price': high_price
                    }
            except Exception as db_error:
                # 数据库查询失败，回滚到保存点（如果有），或只记录错误
                logger.warning(f"数据库查询失败 {stock_code} at {target_date}: {db_error}")
                # 确保事务状态正常，如果事务已失败则回滚
                try:
                    db.rollback()
                except:
                    pass
            
            # 数据库未命中时不再访问外部数据源
            logger.info(f"数据库未找到价格数据，跳过外部数据源: {stock_code} at {target_date}")
            return None
            
        except Exception as e:
            logger.error(f"获取股票价格数据失败 {stock_code} at {target_date}: {e}")
            # 确保事务状态正常
            try:
                db.rollback()
            except:
                pass
            return None
    
    async def _fetch_price_from_external(
        self,
        stock_code: str,
        target_date: date
    ) -> Optional[Dict[str, float]]:
        """
        从外部数据源获取价格数据
        
        Args:
            stock_code: 股票代码
            target_date: 目标日期
            
        Returns:
            包含close_price和high_price的字典，如果获取失败返回None
        """
        try:
            # 使用AkShare获取历史数据
            start_date_str = target_date.strftime('%Y%m%d')
            end_date_str = (target_date + timedelta(days=7)).strftime('%Y%m%d')  # 向后扩展7天
            
            import akshare as ak
            
            hist_data = await self.akshare_service._make_robust_request(
                ak.stock_zh_a_hist,
                symbol=stock_code,
                period="daily",
                start_date=start_date_str,
                end_date=end_date_str,
                adjust="qfq"
            )
            
            if hist_data is None or hist_data.empty:
                logger.warning(f"AkShare未返回数据: {stock_code} at {target_date}")
                return None
            
            # 查找最接近目标日期的数据
            target_date_str = target_date.strftime('%Y-%m-%d')
            closest_row = None
            min_diff = float('inf')
            
            for _, row in hist_data.iterrows():
                # 获取日期
                row_date = None
                for date_col in ['日期', 'date', 'Date', '交易日期']:
                    if date_col in row:
                        row_date = row[date_col]
                        break
                
                if row_date is None:
                    continue
                
                # 转换为日期字符串
                if hasattr(row_date, 'strftime'):
                    row_date_str = row_date.strftime('%Y-%m-%d')
                elif hasattr(row_date, 'date'):
                    row_date_str = row_date.date().strftime('%Y-%m-%d')
                else:
                    row_date_str = str(row_date)
                
                # 计算日期差
                try:
                    row_date_obj = datetime.strptime(row_date_str, '%Y-%m-%d').date()
                    diff = abs((row_date_obj - target_date).days)
                    if diff < min_diff:
                        min_diff = diff
                        closest_row = row
                except:
                    continue
            
            if closest_row is None or min_diff > 3:
                logger.warning(f"未找到接近目标日期的数据: {stock_code} at {target_date}")
                return None
            
            # 提取价格数据
            close_price = None
            high_price = None
            
            for close_col in ['收盘', 'close', 'Close', '收盘价']:
                if close_col in closest_row:
                    close_price = self.akshare_service._parse_number(closest_row[close_col])
                    break
            
            for high_col in ['最高', 'high', 'High', '最高价']:
                if high_col in closest_row:
                    high_price = self.akshare_service._parse_number(closest_row[high_col])
                    break
            
            if close_price and high_price:
                logger.info(f"从外部数据源获取价格: {stock_code} at {target_date} = close:{close_price}, high:{high_price}")
                return {
                    'close_price': close_price,
                    'high_price': high_price
                }
            
            return None
            
        except Exception as e:
            logger.error(f"从外部数据源获取价格失败 {stock_code} at {target_date}: {e}")
            return None
    
    def check_direction_correct(
        self,
        predicted_change: float,  # 预测涨跌幅（百分比，如5.2表示5.2%）
        current_price: float,
        actual_close_price: float
    ) -> bool:
        """
        检查方向是否正确
        
        Args:
            predicted_change: 预测涨跌幅（百分比）
            current_price: 当前价格
            actual_close_price: 实际收盘价
            
        Returns:
            方向是否正确
        """
        try:
            # 如果涨跌幅为0，不计算方向
            if abs(predicted_change) < 0.01:
                return False
            
            # 判断预测方向
            predicted_up = predicted_change > 0
            
            # 判断实际方向
            actual_up = actual_close_price > current_price
            
            # 方向一致则为正确
            return predicted_up == actual_up
            
        except Exception as e:
            logger.error(f"检查方向正确性失败: {e}")
            return False
    
    def check_day_accuracy(
        self,
        current_price: float,
        predicted_change: float,  # 预测涨跌幅（百分比）
        actual_high_price: float
    ) -> bool:
        """
        检查是否达到预测价格（使用最高价判断）
        
        Args:
            current_price: 当前价格
            predicted_change: 预测涨跌幅（百分比）
            actual_high_price: 实际最高价
            
        Returns:
            是否达到预测价格
        """
        try:
            # 计算预测价格
            predicted_price = current_price * (1 + predicted_change / 100)
            
            # 如果实际最高价 >= 预测价格，则认为达到预测价格
            return actual_high_price >= predicted_price
            
        except Exception as e:
            logger.error(f"检查天数正确性失败: {e}")
            return False
    
    def get_or_create_knn_tj(self, db: Session) -> KNNTJ:
        """
        获取或创建KNN_TJ记录
        如果存在多条记录，返回最新的一条；如果不存在，创建新记录
        
        Args:
            db: 数据库会话
            
        Returns:
            KNNTJ记录
        """
        try:
            # 查询最新的一条记录
            latest_record = db.query(KNNTJ).order_by(KNNTJ.created_at.desc()).first()
            
            if latest_record:
                return latest_record
            
            # 如果不存在，创建新记录
            new_record = KNNTJ(
                total_count=0,
                direction_total_count=0,
                direction_correct_count=0,
                direction_percent=Decimal('0.000'),
                day1_correct_count=0,
                day1_percent=Decimal('0.000'),
                day2_correct_count=0,
                day2_percent=Decimal('0.000'),
                day3_correct_count=0,
                day3_percent=Decimal('0.000')
            )
            db.add(new_record)
            db.commit()
            db.refresh(new_record)
            
            logger.info("创建新的KNN_TJ记录")
            return new_record
            
        except Exception as e:
            logger.error(f"获取或创建KNN_TJ记录失败: {e}")
            db.rollback()
            raise
    
    async def process_csv_batch_statistics(
        self,
        csv_records: List[Dict[str, Any]],
        db: Session
    ) -> Dict[str, Any]:
        """
        处理CSV记录并计算批量统计
        
        Args:
            csv_records: CSV记录列表，每个记录包含：
                - stock_code: 股票代码
                - stock_name: 股票名称
                - current_price: 当前价格
                - current_date: 当前日期（YYYY-MM-DD格式）
                - day1_change: 1天涨跌幅（百分比）
                - day2_change: 2天涨跌幅（百分比）
                - day3_change: 3天涨跌幅（百分比）
                - recommendation: 操作建议
                - confidence: 置信度
            db: 数据库会话
            
        Returns:
            处理结果字典，包含：
                - success: 是否成功
                - total_records: 总记录数
                - processed_records: 成功处理的记录数
                - failed_records: 失败的记录数
                - statistics: 更新后的统计结果
        """
        # 确保事务状态正常
        try:
            db.execute(text("SELECT 1"))
        except Exception:
            db.rollback()
        
        try:
            # 获取或创建统计记录
            statistics = self.get_or_create_knn_tj(db)
            
            # 初始化统计计数器
            total_count = statistics.total_count
            direction_total_count = statistics.direction_total_count
            direction_correct_count = statistics.direction_correct_count
            day1_correct_count = statistics.day1_correct_count
            day2_correct_count = statistics.day2_correct_count
            day3_correct_count = statistics.day3_correct_count
            
            processed_count = 0
            failed_count = 0
            failed_details = []
            
            # 处理每条CSV记录
            for record in csv_records:
                try:
                    # 在处理每条记录前，确保事务状态正常
                    try:
                        db.execute(text("SELECT 1"))
                    except Exception:
                        db.rollback()
                    
                    stock_code = record.get('stock_code', '').strip()
                    current_price = float(record.get('current_price', 0))
                    current_date_str = record.get('current_date', '').strip()
                    day1_change = float(record.get('day1_change', 0))
                    day2_change = float(record.get('day2_change', 0))
                    day3_change = float(record.get('day3_change', 0))
                    
                    # 验证必要字段
                    if not stock_code or not current_date_str or current_price <= 0:
                        logger.warning(f"记录缺少必要字段，跳过: {record}")
                        failed_count += 1
                        failed_details.append(f"股票代码:{stock_code}, 缺少必要字段")
                        continue
                    
                    # 解析日期
                    try:
                        current_date = datetime.strptime(current_date_str, '%Y-%m-%d').date()
                    except:
                        logger.warning(f"日期格式错误: {current_date_str}")
                        failed_count += 1
                        failed_details.append(f"股票代码:{stock_code}, 日期格式错误:{current_date_str}")
                        continue
                    
                    # 总数+1
                    total_count += 1
                    
                    # 计算1天后、2天后、3天后的日期
                    day1_date = current_date + timedelta(days=1)
                    day2_date = current_date + timedelta(days=2)
                    day3_date = current_date + timedelta(days=3)
                    
                    # 获取各日期的价格数据
                    day1_price = await self.get_stock_price_data(stock_code, day1_date, db)
                    day2_price = await self.get_stock_price_data(stock_code, day2_date, db)
                    day3_price = await self.get_stock_price_data(stock_code, day3_date, db)
                    
                    # 处理1天方向正确性
                    if day1_price and abs(day1_change) >= 0.01:
                        direction_total_count += 1
                        if self.check_direction_correct(day1_change, current_price, day1_price['close_price']):
                            direction_correct_count += 1
                    
                    # 处理2天方向正确性
                    if day2_price and abs(day2_change) >= 0.01:
                        direction_total_count += 1
                        if self.check_direction_correct(day2_change, current_price, day2_price['close_price']):
                            direction_correct_count += 1
                    
                    # 处理3天方向正确性
                    if day3_price and abs(day3_change) >= 0.01:
                        direction_total_count += 1
                        if self.check_direction_correct(day3_change, current_price, day3_price['close_price']):
                            direction_correct_count += 1
                    
                    # 处理1天正确性（使用最高价判断）
                    if day1_price:
                        if self.check_day_accuracy(current_price, day1_change, day1_price['high_price']):
                            day1_correct_count += 1
                    
                    # 处理2天正确性
                    if day2_price:
                        if self.check_day_accuracy(current_price, day2_change, day2_price['high_price']):
                            day2_correct_count += 1
                    
                    # 处理3天正确性
                    if day3_price:
                        if self.check_day_accuracy(current_price, day3_change, day3_price['high_price']):
                            day3_correct_count += 1
                    
                    processed_count += 1
                    
                except Exception as e:
                    logger.error(f"处理记录失败: {e}", exc_info=True)
                    failed_count += 1
                    failed_details.append(f"股票代码:{record.get('stock_code', 'unknown')}, 错误:{str(e)}")
                    # 确保事务状态正常后再继续
                    try:
                        db.rollback()
                    except:
                        pass
                    continue
            
            # 在提交前再次确保事务状态正常
            try:
                db.execute(text("SELECT 1"))
            except Exception:
                db.rollback()
            
            # 计算百分比
            direction_percent = Decimal('0.000')
            if direction_total_count > 0:
                direction_percent = Decimal(str(round(direction_correct_count / direction_total_count, 3)))
            
            day1_percent = Decimal('0.000')
            if total_count > 0:
                day1_percent = Decimal(str(round(day1_correct_count / total_count, 3)))
            
            day2_percent = Decimal('0.000')
            if total_count > 0:
                day2_percent = Decimal(str(round(day2_correct_count / total_count, 3)))
            
            day3_percent = Decimal('0.000')
            if total_count > 0:
                day3_percent = Decimal(str(round(day3_correct_count / total_count, 3)))
            
            # 更新统计记录
            statistics.total_count = total_count
            statistics.direction_total_count = direction_total_count
            statistics.direction_correct_count = direction_correct_count
            statistics.direction_percent = direction_percent
            statistics.day1_correct_count = day1_correct_count
            statistics.day1_percent = day1_percent
            statistics.day2_correct_count = day2_correct_count
            statistics.day2_percent = day2_percent
            statistics.day3_correct_count = day3_correct_count
            statistics.day3_percent = day3_percent
            
            db.commit()
            db.refresh(statistics)
            
            logger.info(f"批量统计处理完成: 总数={total_count}, 方向总数={direction_total_count}, 方向正确={direction_correct_count}")
            
            return {
                'success': True,
                'total_records': len(csv_records),
                'processed_records': processed_count,
                'failed_records': failed_count,
                'failed_details': failed_details[:10],  # 只返回前10个失败详情
                'statistics': statistics.to_dict()
            }
            
        except Exception as e:
            logger.error(f"批量统计处理失败: {e}", exc_info=True)
            try:
                db.rollback()
            except:
                pass
            raise


# 创建服务实例
batch_statistics_service = BatchStatisticsService()

