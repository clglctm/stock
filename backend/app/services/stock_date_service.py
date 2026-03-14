"""
股票数据时间段管理服务
用于管理 stock_date 表，提供时间段查询、缺失检测、合并等功能
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, text

from app.models.stock_date import StockDate
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)


class StockDateService:
    """股票数据时间段管理服务"""
    
    def __init__(self, db: Optional[Session] = None):
        """
        初始化服务
        
        Args:
            db: 数据库会话，如果为None则每次创建新会话
        """
        self.db = db
        self._use_external_db = db is not None
    
    def _get_db(self) -> Session:
        """获取数据库会话"""
        if self._use_external_db:
            return self.db
        return SessionLocal()
    
    def find_missing_ranges(
        self,
        stock_code: str,
        period: str,
        target_start: date,
        target_end: date
    ) -> List[Tuple[date, date]]:
        """
        查找缺失时间段
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            target_start: 目标开始日期
            target_end: 目标结束日期
            
        Returns:
            List[Tuple[date, date]]: 缺失时间段列表，每个元组为 (start_date, end_date)
        """
        db = self._get_db()
        try:
            # 查询该股票在目标范围内的所有时间段片段（按 start_date 排序）
            segments = db.query(StockDate).filter(
                and_(
                    StockDate.stock_code == stock_code,
                    StockDate.period == period,
                    StockDate.end_date >= target_start,
                    StockDate.start_date <= target_end
                )
            ).order_by(StockDate.start_date).all()
            
            # 如果没有任何片段，返回完整目标范围作为缺失
            if not segments:
                logger.info(f"[{stock_code}] 未找到任何时间段片段，返回完整范围作为缺失")
                return [(target_start, target_end)]
            
            missing_ranges = []
            
            # 检查第一个片段之前是否有缺失
            first_segment = segments[0]
            if first_segment.start_date > target_start:
                missing_end = first_segment.start_date - timedelta(days=1)
                missing_ranges.append((target_start, missing_end))
                logger.debug(f"[{stock_code}] 第一个片段之前缺失: {target_start} 到 {missing_end}")
            
            # 检查片段之间的gap
            for i in range(len(segments) - 1):
                segment1 = segments[i]
                segment2 = segments[i + 1]
                
                # 计算两个片段之间的间隔天数
                gap_start = segment1.end_date + timedelta(days=1)
                gap_end = segment2.start_date - timedelta(days=1)
                
                # 如果gap_start <= gap_end，说明有缺失
                if gap_start <= gap_end:
                    missing_ranges.append((gap_start, gap_end))
                    logger.debug(f"[{stock_code}] 片段之间缺失: {gap_start} 到 {gap_end}")
            
            # 检查最后一个片段之后是否有缺失
            last_segment = segments[-1]
            if last_segment.end_date < target_end:
                missing_start = last_segment.end_date + timedelta(days=1)
                missing_ranges.append((missing_start, target_end))
                logger.debug(f"[{stock_code}] 最后片段之后缺失: {missing_start} 到 {target_end}")
            
            logger.info(f"[{stock_code}] 找到 {len(missing_ranges)} 个缺失时间段")
            return missing_ranges
            
        except Exception as e:
            logger.error(f"查找缺失时间段失败: {stock_code}, 错误: {e}")
            # 出错时返回完整范围，确保不会跳过下载
            return [(target_start, target_end)]
        finally:
            if not self._use_external_db and db:
                db.close()
    
    def add_time_segment(
        self,
        stock_code: str,
        period: str,
        start_date: date,
        end_date: date,
        record_count: int = 0,
        db: Optional[Session] = None
    ) -> StockDate:
        """
        添加时间段片段
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            start_date: 开始日期
            end_date: 结束日期
            record_count: 记录数
            db: 数据库会话（如果提供则使用外部会话）
            
        Returns:
            StockDate: 创建的时间段片段
        """
        session = db if db else self._get_db()
        try:
            # 检查是否已存在重叠的时间段（通过应用层逻辑检查，而不是数据库约束）
            # 这里简化处理：如果存在重叠，先尝试合并，否则创建新片段
            existing = session.query(StockDate).filter(
                and_(
                    StockDate.stock_code == stock_code,
                    StockDate.period == period,
                    StockDate.start_date <= end_date,
                    StockDate.end_date >= start_date,
                    StockDate.status == 'active'
                )
            ).first()
            
            if existing:
                # 如果存在重叠，合并时间段
                new_start = min(existing.start_date, start_date)
                new_end = max(existing.end_date, end_date)
                new_count = existing.record_count + record_count
                
                existing.start_date = new_start
                existing.end_date = new_end
                existing.record_count = new_count
                existing.updated_at = datetime.now()
                
                session.commit()
                logger.info(f"[{stock_code}] 合并时间段片段: {new_start} 到 {new_end}")
                return existing
            else:
                # 创建新片段
                segment = StockDate(
                    stock_code=stock_code,
                    period=period,
                    start_date=start_date,
                    end_date=end_date,
                    record_count=record_count,
                    status='active'
                )
                session.add(segment)
                session.commit()
                logger.info(f"[{stock_code}] 创建新时间段片段: {start_date} 到 {end_date}, 记录数: {record_count}")
                return segment
                
        except Exception as e:
            session.rollback()
            logger.error(f"添加时间段片段失败: {stock_code}, 错误: {e}")
            raise
        finally:
            if not db and not self._use_external_db and session:
                session.close()
    
    def merge_adjacent_segments(
        self,
        stock_code: str,
        period: str,
        db: Optional[Session] = None
    ) -> int:
        """
        合并相邻的时间段片段
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            db: 数据库会话（如果提供则使用外部会话）
            
        Returns:
            int: 合并的片段数量
        """
        session = db if db else self._get_db()
        try:
            # 查询所有活跃片段，按开始日期排序
            segments = session.query(StockDate).filter(
                and_(
                    StockDate.stock_code == stock_code,
                    StockDate.period == period,
                    StockDate.status == 'active'
                )
            ).order_by(StockDate.start_date).all()
            
            if len(segments) <= 1:
                return 0
            
            merged_count = 0
            i = 0
            while i < len(segments) - 1:
                segment1 = segments[i]
                segment2 = segments[i + 1]
                
                # 检查是否相邻或重叠
                # 相邻：segment1.end_date + 1天 == segment2.start_date
                # 重叠：segment1.end_date >= segment2.start_date
                if segment1.end_date + timedelta(days=1) >= segment2.start_date:
                    # 合并片段
                    new_start = segment1.start_date
                    new_end = max(segment1.end_date, segment2.end_date)
                    new_count = segment1.record_count + segment2.record_count
                    
                    # 更新第一个片段
                    segment1.end_date = new_end
                    segment1.record_count = new_count
                    segment1.updated_at = datetime.now()
                    
                    # 标记第二个片段为已合并
                    segment2.status = 'merged'
                    segment2.updated_at = datetime.now()
                    
                    session.commit()
                    merged_count += 1
                    logger.debug(f"[{stock_code}] 合并时间段: {segment1.start_date}-{segment1.end_date} 和 {segment2.start_date}-{segment2.end_date}")
                    
                    # 移除已合并的片段，继续检查
                    segments.pop(i + 1)
                else:
                    i += 1
            
            if merged_count > 0:
                logger.info(f"[{stock_code}] 合并了 {merged_count} 对时间段片段")
            
            return merged_count
            
        except Exception as e:
            session.rollback()
            logger.error(f"合并时间段片段失败: {stock_code}, 错误: {e}")
            raise
        finally:
            if not db and not self._use_external_db and session:
                session.close()
    
    def get_segments(
        self,
        stock_code: str,
        period: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        db: Optional[Session] = None
    ) -> List[StockDate]:
        """
        获取时间段片段
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            start_date: 可选，过滤开始日期
            end_date: 可选，过滤结束日期
            db: 数据库会话（如果提供则使用外部会话）
            
        Returns:
            List[StockDate]: 时间段片段列表
        """
        session = db if db else self._get_db()
        try:
            query = session.query(StockDate).filter(
                and_(
                    StockDate.stock_code == stock_code,
                    StockDate.period == period,
                    StockDate.status == 'active'
                )
            )
            
            if start_date:
                query = query.filter(StockDate.end_date >= start_date)
            if end_date:
                query = query.filter(StockDate.start_date <= end_date)
            
            segments = query.order_by(StockDate.start_date).all()
            return segments
            
        except Exception as e:
            logger.error(f"获取时间段片段失败: {stock_code}, 错误: {e}")
            return []
        finally:
            if not db and not self._use_external_db and session:
                session.close()
    
    def calculate_completeness(
        self,
        stock_code: str,
        period: str,
        target_start: date,
        target_end: date,
        db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """
        计算完整度
        
        Args:
            stock_code: 股票代码
            period: 数据周期
            target_start: 目标开始日期
            target_end: 目标结束日期
            db: 数据库会话（如果提供则使用外部会话）
            
        Returns:
            Dict包含完整度信息:
            - time_coverage: 时间覆盖度
            - record_density: 记录密度
            - continuity_score: 连续性得分
            - final_score: 综合得分
            - segment_count: 片段数量
            - total_expected_days: 预期交易日数
            - total_actual_records: 实际记录数
        """
        session = db if db else self._get_db()
        try:
            # 获取时间段片段
            segments = self.get_segments(stock_code, period, target_start, target_end, session)
            
            # 计算预期交易日数（简化：排除周末，实际应排除节假日）
            total_days = (target_end - target_start).days + 1
            # 粗略估算交易日：排除周末（约30%），实际交易日约为70%
            total_expected_days = int(total_days * 0.7)
            
            # 计算实际覆盖的日期范围
            if not segments:
                return {
                    'time_coverage': 0.0,
                    'record_density': 0.0,
                    'continuity_score': 0.0,
                    'final_score': 0.0,
                    'segment_count': 0,
                    'total_expected_days': total_expected_days,
                    'total_actual_records': 0,
                    'covered_days': 0
                }
            
            # 计算已覆盖的天数（时间段并集的长度）
            # 简化处理：所有片段的天数之和（可能重复计算重叠部分，但作为近似）
            covered_days = 0
            total_actual_records = 0
            
            for segment in segments:
                segment_days = (segment.end_date - segment.start_date).days + 1
                covered_days += segment_days
                total_actual_records += segment.record_count
            
            # 计算各项指标
            time_coverage = min(1.0, covered_days / total_expected_days) if total_expected_days > 0 else 0.0
            record_density = min(1.0, total_actual_records / total_expected_days) if total_expected_days > 0 else 0.0
            
            # 连续性得分：片段数量越少越好
            # 理想情况下应该是1个片段，片段数量越多，连续性越差
            continuity_score = max(0.0, 1.0 - (len(segments) - 1) * 0.1)
            
            # 综合得分（加权）
            final_score = (
                time_coverage * 0.5 +
                record_density * 0.3 +
                continuity_score * 0.2
            )
            
            return {
                'time_coverage': time_coverage,
                'record_density': record_density,
                'continuity_score': continuity_score,
                'final_score': final_score,
                'segment_count': len(segments),
                'total_expected_days': total_expected_days,
                'total_actual_records': total_actual_records,
                'covered_days': covered_days
            }
            
        except Exception as e:
            logger.error(f"计算完整度失败: {stock_code}, 错误: {e}")
            return {
                'time_coverage': 0.0,
                'record_density': 0.0,
                'continuity_score': 0.0,
                'final_score': 0.0,
                'segment_count': 0,
                'total_expected_days': 0,
                'total_actual_records': 0,
                'covered_days': 0
            }
        finally:
            if not db and not self._use_external_db and session:
                session.close()


# 全局服务实例
stock_date_service = StockDateService()

