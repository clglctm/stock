/**
 * MACD回测结果数据库模型
 * =====================
 * 
 * 功能特性：
 * - MACD回测结果存储
 * - 性能指标记录
 * - 风险指标跟踪
 * - 回测历史管理
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, Boolean, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
from typing import Dict, Any, Optional

Base = declarative_base()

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
