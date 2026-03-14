"""
字段映射日志模型
================

支持字段映射过程的完整日志记录：
1. 映射尝试记录
2. 成功/失败统计
3. 性能指标监控
4. 映射质量分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-18
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from typing import Optional, Dict, Any

Base = declarative_base()


class FieldMappingLog(Base):
    """字段映射日志模型"""
    
    __tablename__ = "field_mapping_logs"
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 基本信息
    stock_code = Column(String(6), nullable=False, comment="股票代码")
    target_field = Column(String(50), nullable=False, comment="目标字段名")
    source_field = Column(String(100), nullable=True, comment="源字段名")
    
    # 映射信息
    mapping_method = Column(String(20), nullable=False, comment="映射方法: precise/fuzzy/semantic/historical")
    confidence_score = Column(Float, nullable=False, comment="置信度分数 (0.0-1.0)")
    success = Column(Boolean, nullable=False, comment="映射是否成功")
    
    # 数据信息
    field_value = Column(Text, nullable=True, comment="字段值")
    field_type = Column(String(20), nullable=True, comment="字段类型")
    is_valid_value = Column(Boolean, nullable=True, comment="值是否有效")
    
    # 性能信息
    processing_time_ms = Column(Float, nullable=True, comment="处理时间(毫秒)")
    api_response_size = Column(Integer, nullable=True, comment="API响应大小")
    
    # 上下文信息
    api_source = Column(String(20), nullable=True, comment="API数据源")
    api_endpoint = Column(String(100), nullable=True, comment="API端点")
    request_timestamp = Column(DateTime, nullable=True, comment="请求时间戳")
    
    # 错误信息
    error_message = Column(Text, nullable=True, comment="错误消息")
    error_type = Column(String(50), nullable=True, comment="错误类型")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 索引
    __table_args__ = (
        Index('idx_stock_code', 'stock_code'),
        Index('idx_target_field', 'target_field'),
        Index('idx_mapping_method', 'mapping_method'),
        Index('idx_success', 'success'),
        Index('idx_created_at', 'created_at'),
        Index('idx_stock_target_method', 'stock_code', 'target_field', 'mapping_method'),
    )
    
    def __repr__(self):
        return f"<FieldMappingLog(id={self.id}, stock_code={self.stock_code}, target_field={self.target_field}, method={self.mapping_method}, success={self.success})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'stock_code': self.stock_code,
            'target_field': self.target_field,
            'source_field': self.source_field,
            'mapping_method': self.mapping_method,
            'confidence_score': self.confidence_score,
            'success': self.success,
            'field_value': self.field_value,
            'field_type': self.field_type,
            'is_valid_value': self.is_valid_value,
            'processing_time_ms': self.processing_time_ms,
            'api_response_size': self.api_response_size,
            'api_source': self.api_source,
            'api_endpoint': self.api_endpoint,
            'request_timestamp': self.request_timestamp.isoformat() if self.request_timestamp else None,
            'error_message': self.error_message,
            'error_type': self.error_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class FieldMappingStatistics(Base):
    """字段映射统计模型"""
    
    __tablename__ = "field_mapping_statistics"
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 统计维度
    stock_code = Column(String(6), nullable=True, comment="股票代码 (NULL表示全局统计)")
    target_field = Column(String(50), nullable=True, comment="目标字段 (NULL表示全局统计)")
    mapping_method = Column(String(20), nullable=True, comment="映射方法 (NULL表示全局统计)")
    
    # 统计周期
    stat_date = Column(DateTime, nullable=False, comment="统计日期")
    stat_period = Column(String(10), nullable=False, comment="统计周期: daily/weekly/monthly")
    
    # 统计数据
    total_attempts = Column(Integer, nullable=False, default=0, comment="总尝试次数")
    successful_attempts = Column(Integer, nullable=False, default=0, comment="成功次数")
    failed_attempts = Column(Integer, nullable=False, default=0, comment="失败次数")
    
    # 性能统计
    avg_processing_time_ms = Column(Float, nullable=True, comment="平均处理时间(毫秒)")
    min_processing_time_ms = Column(Float, nullable=True, comment="最小处理时间(毫秒)")
    max_processing_time_ms = Column(Float, nullable=True, comment="最大处理时间(毫秒)")
    
    # 质量统计
    avg_confidence_score = Column(Float, nullable=True, comment="平均置信度分数")
    min_confidence_score = Column(Float, nullable=True, comment="最小置信度分数")
    max_confidence_score = Column(Float, nullable=True, comment="最大置信度分数")
    
    # 成功率
    success_rate = Column(Float, nullable=True, comment="成功率")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 索引
    __table_args__ = (
        Index('idx_stat_date', 'stat_date'),
        Index('idx_stat_period', 'stat_period'),
        Index('idx_stock_field_method', 'stock_code', 'target_field', 'mapping_method'),
        Index('idx_stat_date_period', 'stat_date', 'stat_period'),
    )
    
    def __repr__(self):
        return f"<FieldMappingStatistics(id={self.id}, stat_date={self.stat_date}, stat_period={self.stat_period}, success_rate={self.success_rate})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'stock_code': self.stock_code,
            'target_field': self.target_field,
            'mapping_method': self.mapping_method,
            'stat_date': self.stat_date.isoformat() if self.stat_date else None,
            'stat_period': self.stat_period,
            'total_attempts': self.total_attempts,
            'successful_attempts': self.successful_attempts,
            'failed_attempts': self.failed_attempts,
            'avg_processing_time_ms': self.avg_processing_time_ms,
            'min_processing_time_ms': self.min_processing_time_ms,
            'max_processing_time_ms': self.max_processing_time_ms,
            'avg_confidence_score': self.avg_confidence_score,
            'min_confidence_score': self.min_confidence_score,
            'max_confidence_score': self.max_confidence_score,
            'success_rate': self.success_rate,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class FieldMappingQualityReport(Base):
    """字段映射质量报告模型"""
    
    __tablename__ = "field_mapping_quality_reports"
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 报告信息
    report_name = Column(String(100), nullable=False, comment="报告名称")
    report_type = Column(String(20), nullable=False, comment="报告类型: daily/weekly/monthly/custom")
    report_date = Column(DateTime, nullable=False, comment="报告日期")
    
    # 质量指标
    overall_success_rate = Column(Float, nullable=False, comment="整体成功率")
    avg_confidence_score = Column(Float, nullable=False, comment="平均置信度分数")
    total_mappings = Column(Integer, nullable=False, comment="总映射次数")
    
    # 方法统计
    precise_success_rate = Column(Float, nullable=True, comment="精确匹配成功率")
    fuzzy_success_rate = Column(Float, nullable=True, comment="模糊匹配成功率")
    semantic_success_rate = Column(Float, nullable=True, comment="语义分析成功率")
    historical_success_rate = Column(Float, nullable=True, comment="历史学习成功率")
    
    # 字段统计
    field_coverage = Column(Text, nullable=True, comment="字段覆盖率 (JSON格式)")
    problematic_fields = Column(Text, nullable=True, comment="问题字段列表 (JSON格式)")
    
    # 性能指标
    avg_processing_time_ms = Column(Float, nullable=True, comment="平均处理时间(毫秒)")
    slowest_mappings = Column(Text, nullable=True, comment="最慢映射 (JSON格式)")
    
    # 建议和改进
    recommendations = Column(Text, nullable=True, comment="改进建议")
    action_items = Column(Text, nullable=True, comment="行动计划")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 索引
    __table_args__ = (
        Index('idx_report_date', 'report_date'),
        Index('idx_report_type', 'report_type'),
        Index('idx_report_name', 'report_name'),
    )
    
    def __repr__(self):
        return f"<FieldMappingQualityReport(id={self.id}, report_name={self.report_name}, success_rate={self.overall_success_rate})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'report_name': self.report_name,
            'report_type': self.report_type,
            'report_date': self.report_date.isoformat() if self.report_date else None,
            'overall_success_rate': self.overall_success_rate,
            'avg_confidence_score': self.avg_confidence_score,
            'total_mappings': self.total_mappings,
            'precise_success_rate': self.precise_success_rate,
            'fuzzy_success_rate': self.fuzzy_success_rate,
            'semantic_success_rate': self.semantic_success_rate,
            'historical_success_rate': self.historical_success_rate,
            'field_coverage': self.field_coverage,
            'problematic_fields': self.problematic_fields,
            'avg_processing_time_ms': self.avg_processing_time_ms,
            'slowest_mappings': self.slowest_mappings,
            'recommendations': self.recommendations,
            'action_items': self.action_items,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
