"""
KNN批量统计数据模型
==================

定义KNN批量统计表的数据库模型：
- KNNTJ: KNN批量统计表

字段说明：
- total_count: 总数
- direction_total_count: 方向总数（整数型）
- direction_correct_count: 正确方向次数
- direction_percent: 正确方向百分比（存储为小数，如0.882表示88.2%）
- day1_correct_count: 1天正确次数
- day1_percent: 1天百分比（存储为小数，如0.882表示88.2%）
- day2_correct_count: 2天正确次数
- day2_percent: 2天百分比（存储为小数，如0.882表示88.2%）
- day3_correct_count: 3天正确次数
- day3_percent: 3天百分比（存储为小数，如0.882表示88.2%）

作者: 股票分析大师团队
版本: v1.1
创建时间: 2025-01-14
"""

from sqlalchemy import Column, Integer, DECIMAL, TIMESTAMP, CheckConstraint
from app.core.database import Base
from datetime import datetime
from typing import Optional
from decimal import Decimal


class KNNTJ(Base):
    """KNN批量统计表"""
    __tablename__ = "knn_tj"
    
    id = Column(Integer, primary_key=True, index=True, comment="自动生成的唯一序号")
    
    # 统计字段
    total_count = Column(Integer, nullable=False, default=0, comment="总数")
    direction_total_count = Column(Integer, nullable=False, default=0, comment="方向总数（整数型）")
    direction_correct_count = Column(Integer, nullable=False, default=0, comment="正确方向次数")
    direction_percent = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="正确方向百分比（存储为小数，如0.882表示88.2%）")
    day1_correct_count = Column(Integer, nullable=False, default=0, comment="1天正确次数")
    day1_percent = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="1天百分比（存储为小数，如0.882表示88.2%）")
    day2_correct_count = Column(Integer, nullable=False, default=0, comment="2天正确次数")
    day2_percent = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="2天百分比（存储为小数，如0.882表示88.2%）")
    day3_correct_count = Column(Integer, nullable=False, default=0, comment="3天正确次数")
    day3_percent = Column(DECIMAL(5, 3), nullable=False, default=0.000, comment="3天百分比（存储为小数，如0.882表示88.2%）")
    
    # 时间戳
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    
    # 约束：确保百分比在0-1之间，次数为非负整数
    __table_args__ = (
        CheckConstraint('direction_percent >= 0 AND direction_percent <= 1', name='chk_direction_percent'),
        CheckConstraint('day1_percent >= 0 AND day1_percent <= 1', name='chk_day1_percent'),
        CheckConstraint('day2_percent >= 0 AND day2_percent <= 1', name='chk_day2_percent'),
        CheckConstraint('day3_percent >= 0 AND day3_percent <= 1', name='chk_day3_percent'),
        CheckConstraint('total_count >= 0', name='chk_total_count'),
        CheckConstraint('direction_total_count >= 0', name='chk_direction_total_count'),
    )
    
    def __repr__(self):
        return f"<KNNTJ(id={self.id}, total_count={self.total_count}, direction_total_count={self.direction_total_count}, direction_percent={self.direction_percent})>"
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'total_count': self.total_count,
            'direction_total_count': self.direction_total_count,
            'direction_correct_count': self.direction_correct_count,
            'direction_percent': float(self.direction_percent) if self.direction_percent else 0.0,
            'day1_correct_count': self.day1_correct_count,
            'day1_percent': float(self.day1_percent) if self.day1_percent else 0.0,
            'day2_correct_count': self.day2_correct_count,
            'day2_percent': float(self.day2_percent) if self.day2_percent else 0.0,
            'day3_correct_count': self.day3_correct_count,
            'day3_percent': float(self.day3_percent) if self.day3_percent else 0.0,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

