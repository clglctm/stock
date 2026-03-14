"""
AI MACD信号数据库模型
====================

功能特性：
- AI MACD信号存储
- 信号回测结果存储
- 参数优化历史记录
- 性能指标跟踪
作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, Boolean, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
from typing import Dict, Any, Optional

Base = declarative_base()

class AIMACDSignal(Base):
    """AI MACD信号模型"""
    __tablename__ = 'ai_macd_signals'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 基本信息
    stock_code = Column(String(10), nullable=False, comment='股票代码')
    stock_name = Column(String(50), nullable=True, comment='股票名称')
    
    # 信号信息
    signal_type = Column(String(50), nullable=False, comment='信号类型')
    signal_position = Column(String(20), nullable=False, comment='信号方向')
    timeframe = Column(String(10), nullable=False, comment='时间框架')
    
    # 信号强度和质量
    signal_strength = Column(Float, nullable=False, comment='信号强度 0-100')
    confidence_score = Column(Float, nullable=False, comment='置信度 0-1')
    quality_score = Column(Float, nullable=False, comment='质量得分 0-1')
    reliability = Column(Float, nullable=False, comment='可靠性 0-1')
    
    # 风险信息
    risk_level = Column(String(20), nullable=False, comment='风险等级')
    risk_score = Column(Float, nullable=True, comment='风险得分 0-1')
    
    # MACD数值
    dif_value = Column(Float, nullable=True, comment='DIF值')
    dea_value = Column(Float, nullable=True, comment='DEA值')
    histogram_value = Column(Float, nullable=True, comment='MACD柱状图值')
    
    # 技术因子
    technical_factors = Column(JSON, nullable=True, comment='技术因子分析结果')
    
    # AI分析
    ai_analysis = Column(JSON, nullable=True, comment='AI分析结果')
    ai_advice = Column(Text, nullable=True, comment='AI建议')
    market_context = Column(String(200), nullable=True, comment='市场环境')
    
    # 时间信息
    signal_timestamp = Column(DateTime, nullable=False, comment='信号时间')
    created_at = Column(DateTime, default=func.now(), comment='创建时间')
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment='更新时间')
    
    # 状态信息
    is_active = Column(Boolean, default=True, comment='是否有效')
    is_verified = Column(Boolean, default=False, comment='是否已验证')
    
    # 索引
    __table_args__ = (
        Index('idx_stock_code', 'stock_code'),
        Index('idx_signal_type', 'signal_type'),
        Index('idx_timeframe', 'timeframe'),
        Index('idx_signal_timestamp', 'signal_timestamp'),
        Index('idx_stock_timeframe', 'stock_code', 'timeframe'),
        Index('idx_created_at', 'created_at'),
    )

class MACDBacktestResult(Base):
    """MACD回测结果模型"""
    __tablename__ = 'macd_backtest_results'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 基本信息
    stock_code = Column(String(10), nullable=False, comment='股票代码')
    stock_name = Column(String(50), nullable=True, comment='股票名称')
    
    # 回测配置
    period = Column(String(20), nullable=False, comment='回测周期')
    start_date = Column(DateTime, nullable=False, comment='开始日期')
    end_date = Column(DateTime, nullable=False, comment='结束日期')
    
    # MACD参数
    macd_params = Column(JSON, nullable=True, comment='MACD参数配置')
    
    # 信号统计
    total_signals = Column(Integer, nullable=False, comment='总信号数')
    profitable_signals = Column(Integer, nullable=False, comment='盈利信号数')
    loss_signals = Column(Integer, nullable=False, comment='亏损信号数')
    breakeven_signals = Column(Integer, nullable=False, comment='持平信号数')
    
    # 性能指标
    success_rate = Column(Float, nullable=False, comment='成功率')
    total_return = Column(Float, nullable=False, comment='总收益率')
    average_return = Column(Float, nullable=False, comment='平均收益率')
    max_profit = Column(Float, nullable=False, comment='最大盈利')
    max_loss = Column(Float, nullable=False, comment='最大亏损')
    profit_factor = Column(Float, nullable=False, comment='盈利因子')
    sharpe_ratio = Column(Float, nullable=False, comment='夏普比率')
    max_drawdown = Column(Float, nullable=False, comment='最大回撤')
    
    # 风险指标
    risk_metrics = Column(JSON, nullable=True, comment='风险指标')
    
    # 其他指标
    average_holding_period = Column(Float, nullable=True, comment='平均持有期')
    win_rate = Column(Float, nullable=False, comment='胜率')
    loss_rate = Column(Float, nullable=False, comment='败率')
    
    # 回测结果
    backtest_summary = Column(Text, nullable=True, comment='回测摘要')
    recommendations = Column(JSON, nullable=True, comment='建议')
    
    # 时间信息
    created_at = Column(DateTime, default=func.now(), comment='创建时间')
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment='更新时间')
    
    # 索引
    __table_args__ = (
        Index('idx_backtest_stock_code', 'stock_code'),
        Index('idx_backtest_period', 'period'),
        Index('idx_backtest_dates', 'start_date', 'end_date'),
        Index('idx_backtest_success_rate', 'success_rate'),
        Index('idx_backtest_created_at', 'created_at'),
    )

class MACDParameterOptimization(Base):
    """MACD参数优化历史记录"""
    __tablename__ = 'macd_parameter_optimization'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 基本信息
    stock_code = Column(String(10), nullable=False, comment='股票代码')
    stock_name = Column(String(50), nullable=True, comment='股票名称')
    
    # 优化配置
    optimization_type = Column(String(50), nullable=False, comment='优化类型')
    market_condition = Column(String(50), nullable=True, comment='市场环境')
    
    # 参数配置
    original_params = Column(JSON, nullable=True, comment='原始参数')
    optimized_params = Column(JSON, nullable=False, comment='优化后参数')
    
    # 优化结果
    optimization_score = Column(Float, nullable=False, comment='优化得分')
    confidence = Column(Float, nullable=False, comment='置信度')
    expected_performance = Column(Float, nullable=False, comment='预期表现')
    
    # 股票特性
    stock_characteristics = Column(JSON, nullable=True, comment='股票特性')
    volatility_level = Column(String(20), nullable=True, comment='波动性水平')
    trend_strength = Column(Float, nullable=True, comment='趋势强度')
    noise_level = Column(Float, nullable=True, comment='噪音水平')
    
    # 优化方法
    optimization_method = Column(String(50), nullable=True, comment='优化方法')
    optimization_iterations = Column(Integer, nullable=True, comment='优化迭代次数')
    
    # 时间信息
    optimization_date = Column(DateTime, nullable=False, comment='优化日期')
    created_at = Column(DateTime, default=func.now(), comment='创建时间')
    
    # 索引
    __table_args__ = (
        Index('idx_opt_stock_code', 'stock_code'),
        Index('idx_opt_type', 'optimization_type'),
        Index('idx_opt_date', 'optimization_date'),
        Index('idx_opt_score', 'optimization_score'),
    )

class MACDSignalPerformance(Base):
    """MACD信号表现跟踪"""
    __tablename__ = 'macd_signal_performance'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 关联信号
    signal_id = Column(Integer, nullable=False, comment='信号ID')
    stock_code = Column(String(10), nullable=False, comment='股票代码')
    
    # 信号信息
    signal_type = Column(String(50), nullable=False, comment='信号类型')
    signal_timestamp = Column(DateTime, nullable=False, comment='信号时间')
    
    # 交易信息
    entry_price = Column(Float, nullable=False, comment='入场价格')
    exit_price = Column(Float, nullable=True, comment='出场价格')
    exit_timestamp = Column(DateTime, nullable=True, comment='出场时间')
    
    # 收益信息
    profit_loss = Column(Float, nullable=True, comment='盈亏金额')
    profit_loss_percent = Column(Float, nullable=True, comment='盈亏百分比')
    holding_period = Column(Integer, nullable=True, comment='持有天数')
    
    # 结果分类
    outcome = Column(String(20), nullable=True, comment='交易结果')
    outcome_category = Column(String(20), nullable=True, comment='结果分类')
    
    # 验证信息
    is_verified = Column(Boolean, default=False, comment='是否已验证')
    verification_date = Column(DateTime, nullable=True, comment='验证日期')
    verification_notes = Column(Text, nullable=True, comment='验证备注')
    
    # 时间信息
    created_at = Column(DateTime, default=func.now(), comment='创建时间')
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment='更新时间')
    
    # 索引
    __table_args__ = (
        Index('idx_perf_signal_id', 'signal_id'),
        Index('idx_perf_stock_code', 'stock_code'),
        Index('idx_perf_signal_type', 'signal_type'),
        Index('idx_perf_outcome', 'outcome'),
        Index('idx_perf_timestamp', 'signal_timestamp'),
    )

class MACDMarketEnvironment(Base):
    """MACD市场环境记录"""
    __tablename__ = 'macd_market_environment'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 时间信息
    record_date = Column(DateTime, nullable=False, comment='记录日期')
    
    # 市场环境
    volatility_regime = Column(String(20), nullable=False, comment='波动性环境')
    trend_regime = Column(String(20), nullable=False, comment='趋势环境')
    market_stress = Column(Float, nullable=False, comment='市场压力 0-1')
    liquidity_level = Column(String(20), nullable=False, comment='流动性水平')
    
    # 市场指标
    market_indicators = Column(JSON, nullable=True, comment='市场指标')
    sector_performance = Column(JSON, nullable=True, comment='板块表现')
    
    # 环境评分
    environment_score = Column(Float, nullable=False, comment='环境评分 0-1')
    risk_level = Column(String(20), nullable=False, comment='风险等级')
    
    # 建议
    trading_recommendations = Column(JSON, nullable=True, comment='交易建议')
    
    # 时间信息
    created_at = Column(DateTime, default=func.now(), comment='创建时间')
    
    # 索引
    __table_args__ = (
        Index('idx_env_date', 'record_date'),
        Index('idx_env_volatility', 'volatility_regime'),
        Index('idx_env_trend', 'trend_regime'),
        Index('idx_env_score', 'environment_score'),
    )

class MACDAnalysisSession(Base):
    """MACD分析会话记录"""
    __tablename__ = 'macd_analysis_sessions'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 会话信息
    session_id = Column(String(50), nullable=False, comment='会话ID')
    user_id = Column(String(50), nullable=True, comment='用户ID')
    
    # 分析配置
    stock_code = Column(String(10), nullable=False, comment='股票代码')
    analysis_type = Column(String(50), nullable=False, comment='分析类型')
    timeframes = Column(JSON, nullable=True, comment='时间框架列表')
    
    # 分析结果
    analysis_result = Column(JSON, nullable=True, comment='分析结果')
    signals_count = Column(Integer, nullable=True, comment='信号数量')
    overall_recommendation = Column(String(50), nullable=True, comment='整体推荐')
    overall_confidence = Column(Float, nullable=True, comment='整体置信度')
    
    # 会话状态
    status = Column(String(20), nullable=False, comment='会话状态')
    error_message = Column(Text, nullable=True, comment='错误信息')
    
    # 时间信息
    started_at = Column(DateTime, nullable=False, comment='开始时间')
    completed_at = Column(DateTime, nullable=True, comment='完成时间')
    created_at = Column(DateTime, default=func.now(), comment='创建时间')
    
    # 索引
    __table_args__ = (
        Index('idx_session_id', 'session_id'),
        Index('idx_session_user', 'user_id'),
        Index('idx_session_stock', 'stock_code'),
        Index('idx_session_status', 'status'),
        Index('idx_session_started', 'started_at'),
    )

# 数据库模型工具函数
class MACDModelUtils:
    """MACD模型工具类"""
    
    @staticmethod
    def create_signal_from_dict(data: Dict[str, Any]) -> AIMACDSignal:
        """从字典创建信号模型"""
        return AIMACDSignal(
            stock_code=data.get('stock_code', ''),
            stock_name=data.get('stock_name', ''),
            signal_type=data.get('signal_type', ''),
            signal_position=data.get('signal_position', ''),
            timeframe=data.get('timeframe', '1d'),
            signal_strength=data.get('signal_strength', 0),
            confidence_score=data.get('confidence_score', 0),
            quality_score=data.get('quality_score', 0),
            reliability=data.get('reliability', 0),
            risk_level=data.get('risk_level', 'medium'),
            risk_score=data.get('risk_score'),
            dif_value=data.get('dif_value'),
            dea_value=data.get('dea_value'),
            histogram_value=data.get('histogram_value'),
            technical_factors=data.get('technical_factors'),
            ai_analysis=data.get('ai_analysis'),
            ai_advice=data.get('ai_advice'),
            market_context=data.get('market_context'),
            signal_timestamp=data.get('signal_timestamp', datetime.now()),
            is_active=data.get('is_active', True),
            is_verified=data.get('is_verified', False)
        )
    
    @staticmethod
    def create_backtest_result_from_dict(data: Dict[str, Any]) -> MACDBacktestResult:
        """从字典创建回测结果模型"""
        return MACDBacktestResult(
            stock_code=data.get('stock_code', ''),
            stock_name=data.get('stock_name', ''),
            period=data.get('period', '1y'),
            start_date=data.get('start_date', datetime.now()),
            end_date=data.get('end_date', datetime.now()),
            macd_params=data.get('macd_params'),
            total_signals=data.get('total_signals', 0),
            profitable_signals=data.get('profitable_signals', 0),
            loss_signals=data.get('loss_signals', 0),
            breakeven_signals=data.get('breakeven_signals', 0),
            success_rate=data.get('success_rate', 0),
            total_return=data.get('total_return', 0),
            average_return=data.get('average_return', 0),
            max_profit=data.get('max_profit', 0),
            max_loss=data.get('max_loss', 0),
            profit_factor=data.get('profit_factor', 0),
            sharpe_ratio=data.get('sharpe_ratio', 0),
            max_drawdown=data.get('max_drawdown', 0),
            risk_metrics=data.get('risk_metrics'),
            average_holding_period=data.get('average_holding_period'),
            win_rate=data.get('win_rate', 0),
            loss_rate=data.get('loss_rate', 0),
            backtest_summary=data.get('backtest_summary'),
            recommendations=data.get('recommendations')
        )
    
    @staticmethod
    def signal_to_dict(signal: AIMACDSignal) -> Dict[str, Any]:
        """将信号模型转换为字典"""
        return {
            'id': signal.id,
            'stock_code': signal.stock_code,
            'stock_name': signal.stock_name,
            'signal_type': signal.signal_type,
            'signal_position': signal.signal_position,
            'timeframe': signal.timeframe,
            'signal_strength': signal.signal_strength,
            'confidence_score': signal.confidence_score,
            'quality_score': signal.quality_score,
            'reliability': signal.reliability,
            'risk_level': signal.risk_level,
            'risk_score': signal.risk_score,
            'dif_value': signal.dif_value,
            'dea_value': signal.dea_value,
            'histogram_value': signal.histogram_value,
            'technical_factors': signal.technical_factors,
            'ai_analysis': signal.ai_analysis,
            'ai_advice': signal.ai_advice,
            'market_context': signal.market_context,
            'signal_timestamp': signal.signal_timestamp.isoformat() if signal.signal_timestamp else None,
            'is_active': signal.is_active,
            'is_verified': signal.is_verified,
            'created_at': signal.created_at.isoformat() if signal.created_at else None,
            'updated_at': signal.updated_at.isoformat() if signal.updated_at else None
        }
    
    @staticmethod
    def backtest_result_to_dict(result: MACDBacktestResult) -> Dict[str, Any]:
        """将回测结果模型转换为字典"""
        return {
            'id': result.id,
            'stock_code': result.stock_code,
            'stock_name': result.stock_name,
            'period': result.period,
            'start_date': result.start_date.isoformat() if result.start_date else None,
            'end_date': result.end_date.isoformat() if result.end_date else None,
            'macd_params': result.macd_params,
            'total_signals': result.total_signals,
            'profitable_signals': result.profitable_signals,
            'loss_signals': result.loss_signals,
            'breakeven_signals': result.breakeven_signals,
            'success_rate': result.success_rate,
            'total_return': result.total_return,
            'average_return': result.average_return,
            'max_profit': result.max_profit,
            'max_loss': result.max_loss,
            'profit_factor': result.profit_factor,
            'sharpe_ratio': result.sharpe_ratio,
            'max_drawdown': result.max_drawdown,
            'risk_metrics': result.risk_metrics,
            'average_holding_period': result.average_holding_period,
            'win_rate': result.win_rate,
            'loss_rate': result.loss_rate,
            'backtest_summary': result.backtest_summary,
            'recommendations': result.recommendations,
            'created_at': result.created_at.isoformat() if result.created_at else None,
            'updated_at': result.updated_at.isoformat() if result.updated_at else None
        }
