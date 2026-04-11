"""
KNN 批量预测数据模型
==================

定义 KNN 批量预测结果缓存表的数据库模型：
- KNNBatchPrediction: 批量预测记录表，用于系统启动时的自动预测和前端快速加载

作者：股票分析大师团队
版本：v1.0
创建时间：2025-10-13
"""

from sqlalchemy import Column, Integer, String, Date, DECIMAL, JSON, TIMESTAMP, Text, CheckConstraint, UniqueConstraint, Boolean
from app.core.database import Base
from datetime import datetime, date
from typing import Dict, Any, Optional
import json as json_lib
import math
import logging

logger = logging.getLogger(__name__)


class KNNBatchPrediction(Base):
    """KNN 批量预测记录表"""
    __tablename__ = "knn_batch_predict"

    id = Column(Integer, primary_key=True, index=True)
    batch_date = Column(Date, nullable=False, index=True, comment="批量预测日期")
    stock_code = Column(String(10), nullable=False, index=True, comment="股票代码")
    stock_name = Column(String(100), nullable=False, comment="股票名称")

    # 当前价格
    current_price = Column(DECIMAL(10, 3), nullable=False, comment="预测时的当前价格")
    current_trade_date = Column(Date, nullable=True, comment="当前价格所在的交易日期")

    # 预测价格（1 天、2 天、3 天）
    prediction_1day = Column(DECIMAL(10, 3), comment="1 天后预测价格")
    prediction_2day = Column(DECIMAL(10, 3), comment="2 天后预测价格")
    prediction_3day = Column(DECIMAL(10, 3), comment="3 天后预测价格")

    # 预测涨跌幅
    change_percent_1day = Column(DECIMAL(10, 4), comment="1 天预测涨跌幅")
    change_percent_2day = Column(DECIMAL(10, 4), comment="2 天预测涨跌幅")
    change_percent_3day = Column(DECIMAL(10, 4), comment="3 天预测涨跌幅")

    # 置信度和建议
    confidence_3day = Column(DECIMAL(5, 4), comment="3 天预测的置信度（0-1）")
    recommendation = Column(String(50), comment="操作建议")
    recommendation_color = Column(String(20), comment="建议颜色标识")

    # 状态信息
    status = Column(String(20), nullable=False, default='success', comment="预测状态")
    error_message = Column(Text, comment="失败时的错误信息")

    # 关联的详细预测记录
    prediction_ids = Column(JSON, comment="关联的 knn_enhanced_predictions 表记录 ID")

    # KNN-UI-001: 优化模式相关字段
    optimization_enabled = Column(Boolean, default=False, comment="是否启用算法优化")
    feature_dim = Column(Integer, comment="特征维度")
    attention_weights = Column(JSON, comment="注意力权重")
    selected_k = Column(Integer, comment="自适应 K 值")
    sample_quality = Column(DECIMAL(5, 4), comment="样本质量评分")
    time_decay_applied = Column(Boolean, default=False, comment="是否应用时间衰减")

    # 已移除回测与验证字段（实际价格/涨跌幅、验证状态/时间）

    # 时间戳
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.now, comment="创建时间")
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    # 表级约束
    __table_args__ = (
        UniqueConstraint('batch_date', 'stock_code', name='uq_batch_date_stock'),
        CheckConstraint(
            "status IN ('success', 'failed', 'pending')",
            name='chk_status'
        ),
        # 已移除验证状态约束
    )

    @staticmethod
    def safe_float(value):
        """
        安全转换为 float，处理无穷大和 NaN

        Args:
            value: 待转换的数值

        Returns:
            float: 转换后的数值，无效值返回 0
        """
        if value is None:
            return 0
        try:
            val = float(value)
            # 检查是否为无穷大或 NaN
            if not math.isfinite(val):
                logger.warning(f"检测到无效数值：{val}，替换为 0")
                return 0
            # 检查是否超出合理范围（股票价格和涨跌幅的合理范围）
            if abs(val) > 1e10:  # 大于万亿
                logger.warning(f"检测到超大数值：{val}，替换为 0")
                return 0
            return val
        except (ValueError, TypeError, OverflowError) as e:
            logger.error(f"数值转换失败：{value}, 错误：{e}")
            return 0

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式，完整映射到前端 BatchPredictionResult 接口

        Returns:
            Dict[str, Any]: 符合前端接口的字典
        """
        # 将数据库中存储的小数（如 0.05）转换为前端期望的百分数（5.0）
        def to_percent(value: Optional[float]) -> float:
            try:
                v = float(value) if value is not None else 0.0
                return v  # 不转换，直接返回小数格式
            except Exception:
                return 0.0

        return {
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'current_price': self.safe_float(self.current_price),
            'current_trade_date': self.current_trade_date.isoformat() if self.current_trade_date else None,

            # 三个时间维度的预测
            'prediction_1day': self.safe_float(self.prediction_1day),
            'prediction_2day': self.safe_float(self.prediction_2day),
            'prediction_3day': self.safe_float(self.prediction_3day),

            # 三个时间维度的涨跌幅
            'change_percent_1day': to_percent(self.change_percent_1day),
            'change_percent_2day': to_percent(self.change_percent_2day),
            'change_percent_3day': to_percent(self.change_percent_3day),

            # 3 天预测的置信度（作为主要参考）
            'confidence_3day': self.safe_float(self.confidence_3day),

            # 操作建议
            'recommendation': self.recommendation or '数据不足',
            'recommendation_color': self.recommendation_color or '#9e9e9e',

            # 状态
            'status': self.status,
            'error_message': self.error_message,

            # 预测 ID（用于查看详情）
            'prediction_ids': self.prediction_ids if self.prediction_ids else {},

            # KNN-UI-001: 优化模式字段
            'optimization_enabled': self.optimization_enabled or False,
            'feature_dim': self.feature_dim,
            'attention_weights': self.attention_weights,
            'selected_k': self.selected_k,
            'sample_quality': self.safe_float(self.sample_quality) if self.sample_quality else None,
            'time_decay_applied': self.time_decay_applied or False,
        }

    @staticmethod
    def from_prediction_result(
        batch_date: date,
        stock_code: str,
        stock_name: str,
        prediction_result: Dict[str, Any],

    ) -> 'KNNBatchPrediction':
        """
        从预测结果创建 KNNBatchPrediction 记录

        Args:
            batch_date: 批次日期
            stock_code: 股票代码
            stock_name: 股票名称
            prediction_result: 预测结果字典（来自前端 BatchPredictionResult）

        Returns:
            KNNBatchPrediction: 新的批量预测记录
        """
        return KNNBatchPrediction(
            batch_date=batch_date,
            stock_code=stock_code,
            stock_name=stock_name,
            current_price=prediction_result.get('current_price', 0),
            current_trade_date=prediction_result.get('current_trade_date'),
            prediction_1day=prediction_result.get('prediction_1day'),
            prediction_2day=prediction_result.get('prediction_2day'),
            prediction_3day=prediction_result.get('prediction_3day'),
            change_percent_1day=prediction_result.get('change_percent_1day'),
            change_percent_2day=prediction_result.get('change_percent_2day'),
            change_percent_3day=prediction_result.get('change_percent_3day'),
            confidence_3day=prediction_result.get('confidence_3day'),
            recommendation=prediction_result.get('recommendation'),
            recommendation_color=prediction_result.get('recommendation_color'),
            status=prediction_result.get('status', 'success'),
            error_message=prediction_result.get('error_message'),
            prediction_ids=prediction_result.get('prediction_ids'),
            # KNN-UI-001: 优化模式字段
            optimization_enabled=prediction_result.get('optimization_enabled', False),
            feature_dim=prediction_result.get('feature_dim'),
            attention_weights=prediction_result.get('attention_weights'),
            selected_k=prediction_result.get('selected_k'),
            sample_quality=prediction_result.get('sample_quality'),
            time_decay_applied=prediction_result.get('time_decay_applied', False)
        )

    # 回测功能已禁用，不再维护验证数据

    def __repr__(self):
        return f"<KNNBatchPrediction(batch_date='{self.batch_date}', stock_code='{self.stock_code}', status='{self.status}')>"

