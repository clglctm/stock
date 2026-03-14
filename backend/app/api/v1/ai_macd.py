/**
 * AI MACD API接口
 * ===============
 * 
 * 功能特性：
 * - AI增强MACD分析接口
 * - 信号查询和管理
 * - 回测结果获取
 * - 参数优化接口
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

from ..core.database import get_db
from ..core.exceptions import StockAnalysisException
from ..services.ai_enhanced_macd_service import ai_enhanced_macd_service, AIEnhancedMACDResult
from ..services.dynamic_param_optimizer import dynamic_param_optimizer, OptimizedParams
from ..services.macd_signal_strength_calculator import macd_signal_strength_calculator, SignalStrength
from ..services.historical_backtester import historical_backtester, BacktestResult
from ..models.ai_macd_signals import AIMACDSignal, MACDModelUtils
from ..models.macd_backtest_results import MACDBacktestResult
from ..schemas.ai_macd import (
    AIMACDAnalysisRequest,
    AIMACDAnalysisResponse,
    MACDSignalResponse,
    BacktestResultResponse,
    ParameterOptimizationRequest,
    ParameterOptimizationResponse,
    SignalStrengthRequest,
    SignalStrengthResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai-macd", tags=["AI MACD"])

@router.post("/analyze", response_model=AIMACDAnalysisResponse)
async def analyze_macd_with_ai(
    request: AIMACDAnalysisRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    AI增强MACD分析接口
    
    - **stock_code**: 股票代码
    - **stock_name**: 股票名称（可选）
    - **timeframes**: 时间框架列表
    - **macd_params**: MACD参数（可选）
    - **include_backtest**: 是否包含回测
    - **save_results**: 是否保存结果
    """
    try:
        logger.info(f"开始AI MACD分析: {request.stock_code}")
        
        # 1. 执行AI增强MACD分析
        analysis_result = await ai_enhanced_macd_service.analyze_macd_with_ai_enhancement(
            stock_code=request.stock_code,
            stock_name=request.stock_name or f"股票{request.stock_code}",
            timeframes=request.timeframes or ['1m', '5m', '15m', '1h', '1d']
        )
        
        # 2. 如果需要回测，执行回测
        backtest_result = None
        if request.include_backtest:
            try:
                backtest_result = await historical_backtester.backtest_macd_signals(
                    stock_code=request.stock_code,
                    period=request.backtest_period or "1y",
                    macd_params=request.macd_params
                )
            except Exception as e:
                logger.warning(f"回测失败: {e}")
        
        # 3. 如果需要保存结果，添加到后台任务
        if request.save_results:
            background_tasks.add_task(
                _save_analysis_results,
                analysis_result,
                backtest_result,
                db
            )
        
        # 4. 构建响应
        response = AIMACDAnalysisResponse(
            success=True,
            message="AI MACD分析完成",
            data={
                "analysis_result": _convert_analysis_result_to_dict(analysis_result),
                "backtest_result": _convert_backtest_result_to_dict(backtest_result) if backtest_result else None,
                "analysis_timestamp": analysis_result.analysis_timestamp.isoformat(),
                "processing_time": (datetime.now() - analysis_result.analysis_timestamp).total_seconds()
            }
        )
        
        logger.info(f"AI MACD分析完成: {request.stock_code}")
        return response
        
    except Exception as e:
        logger.error(f"AI MACD分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"AI MACD分析失败: {str(e)}"
        )

@router.get("/signals/{stock_code}", response_model=List[MACDSignalResponse])
async def get_ai_macd_signals(
    stock_code: str,
    timeframe: str = "1d",
    limit: int = 50,
    signal_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取AI MACD信号列表
    
    - **stock_code**: 股票代码
    - **timeframe**: 时间框架
    - **limit**: 返回数量限制
    - **signal_type**: 信号类型过滤
    - **risk_level**: 风险等级过滤
    """
    try:
        logger.info(f"获取AI MACD信号: {stock_code}, 时间框架: {timeframe}")
        
        # 构建查询条件
        query = db.query(AIMACDSignal).filter(
            AIMACDSignal.stock_code == stock_code,
            AIMACDSignal.timeframe == timeframe,
            AIMACDSignal.is_active == True
        )
        
        # 添加过滤条件
        if signal_type:
            query = query.filter(AIMACDSignal.signal_type == signal_type)
        
        if risk_level:
            query = query.filter(AIMACDSignal.risk_level == risk_level)
        
        # 排序和限制
        signals = query.order_by(AIMACDSignal.signal_timestamp.desc()).limit(limit).all()
        
        # 转换为响应格式
        signal_responses = []
        for signal in signals:
            signal_responses.append(MACDSignalResponse(
                id=signal.id,
                stock_code=signal.stock_code,
                stock_name=signal.stock_name,
                signal_type=signal.signal_type,
                signal_position=signal.signal_position,
                timeframe=signal.timeframe,
                signal_strength=signal.signal_strength,
                confidence_score=signal.confidence_score,
                quality_score=signal.quality_score,
                reliability=signal.reliability,
                risk_level=signal.risk_level,
                risk_score=signal.risk_score,
                dif_value=signal.dif_value,
                dea_value=signal.dea_value,
                histogram_value=signal.histogram_value,
                technical_factors=signal.technical_factors,
                ai_analysis=signal.ai_analysis,
                ai_advice=signal.ai_advice,
                market_context=signal.market_context,
                signal_timestamp=signal.signal_timestamp.isoformat(),
                is_verified=signal.is_verified,
                created_at=signal.created_at.isoformat()
            ))
        
        logger.info(f"获取到 {len(signal_responses)} 个AI MACD信号")
        return signal_responses
        
    except Exception as e:
        logger.error(f"获取AI MACD信号失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取AI MACD信号失败: {str(e)}"
        )

@router.get("/backtest/{stock_code}", response_model=BacktestResultResponse)
async def get_backtest_results(
    stock_code: str,
    period: str = "1y",
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    获取MACD信号回测结果
    
    - **stock_code**: 股票代码
    - **period**: 回测周期
    - **limit**: 返回数量限制
    """
    try:
        logger.info(f"获取回测结果: {stock_code}, 周期: {period}")
        
        # 查询回测结果
        results = db.query(MACDBacktestResult).filter(
            MACDBacktestResult.stock_code == stock_code,
            MACDBacktestResult.period == period
        ).order_by(MACDBacktestResult.created_at.desc()).limit(limit).all()
        
        # 转换为响应格式
        result_responses = []
        for result in results:
            result_responses.append(BacktestResultResponse(
                id=result.id,
                stock_code=result.stock_code,
                stock_name=result.stock_name,
                period=result.period,
                start_date=result.start_date.isoformat(),
                end_date=result.end_date.isoformat(),
                macd_params=result.macd_params,
                total_signals=result.total_signals,
                profitable_signals=result.profitable_signals,
                loss_signals=result.loss_signals,
                breakeven_signals=result.breakeven_signals,
                success_rate=result.success_rate,
                total_return=result.total_return,
                average_return=result.average_return,
                max_profit=result.max_profit,
                max_loss=result.max_loss,
                profit_factor=result.profit_factor,
                sharpe_ratio=result.sharpe_ratio,
                max_drawdown=result.max_drawdown,
                risk_metrics=result.risk_metrics,
                average_holding_period=result.average_holding_period,
                win_rate=result.win_rate,
                loss_rate=result.loss_rate,
                backtest_summary=result.backtest_summary,
                recommendations=result.recommendations,
                created_at=result.created_at.isoformat()
            ))
        
        logger.info(f"获取到 {len(result_responses)} 个回测结果")
        return result_responses
        
    except Exception as e:
        logger.error(f"获取回测结果失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取回测结果失败: {str(e)}"
        )

@router.post("/optimize-params", response_model=ParameterOptimizationResponse)
async def optimize_macd_parameters(
    request: ParameterOptimizationRequest,
    db: Session = Depends(get_db)
):
    """
    优化MACD参数
    
    - **stock_code**: 股票代码
    - **market_condition**: 市场环境（可选）
    - **optimization_type**: 优化类型
    - **historical_data**: 历史数据（可选）
    """
    try:
        logger.info(f"开始优化MACD参数: {request.stock_code}")
        
        # 执行参数优化
        optimized_params = await dynamic_param_optimizer.optimize_macd_params(
            stock_code=request.stock_code,
            market_condition=request.market_condition,
            historical_data=request.historical_data
        )
        
        # 构建响应
        response = ParameterOptimizationResponse(
            success=True,
            message="MACD参数优化完成",
            data={
                "stock_code": request.stock_code,
                "original_params": request.original_params,
                "optimized_params": {
                    "fast": optimized_params.fast,
                    "slow": optimized_params.slow,
                    "signal": optimized_params.signal
                },
                "confidence": optimized_params.confidence,
                "expected_performance": optimized_params.expected_performance,
                "volatility_adjustment": optimized_params.volatility_adjustment,
                "stock_characteristics": optimized_params.stock_characteristics,
                "optimization_timestamp": datetime.now().isoformat()
            }
        )
        
        logger.info(f"MACD参数优化完成: {request.stock_code}")
        return response
        
    except Exception as e:
        logger.error(f"MACD参数优化失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"MACD参数优化失败: {str(e)}"
        )

@router.post("/calculate-strength", response_model=SignalStrengthResponse)
async def calculate_signal_strength(
    request: SignalStrengthRequest,
    db: Session = Depends(get_db)
):
    """
    计算信号强度
    
    - **signal**: 信号数据
    - **macd_data**: MACD数据
    - **kline_data**: K线数据
    - **market_context**: 市场环境（可选）
    """
    try:
        logger.info(f"开始计算信号强度: {request.signal.get('type', 'unknown')}")
        
        # 计算信号强度
        signal_strength = await macd_signal_strength_calculator.calculate_signal_strength(
            signal=request.signal,
            macd_data=request.macd_data,
            kline_data=request.kline_data,
            market_context=request.market_context
        )
        
        # 构建响应
        response = SignalStrengthResponse(
            success=True,
            message="信号强度计算完成",
            data={
                "strength": signal_strength.strength,
                "confidence": signal_strength.confidence,
                "risk_level": signal_strength.risk_level.value,
                "quality_score": signal_strength.quality_score,
                "reliability": signal_strength.reliability,
                "market_context": signal_strength.market_context,
                "ai_advice": signal_strength.ai_advice,
                "technical_factors": signal_strength.technical_factors,
                "fundamental_factors": signal_strength.fundamental_factors,
                "calculation_timestamp": datetime.now().isoformat()
            }
        )
        
        logger.info(f"信号强度计算完成: {signal_strength.strength:.2f}")
        return response
        
    except Exception as e:
        logger.error(f"计算信号强度失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"计算信号强度失败: {str(e)}"
        )

@router.get("/market-environment")
async def get_market_environment():
    """
    获取当前市场环境
    """
    try:
        logger.info("获取市场环境")
        
        # 这里可以调用市场环境分析服务
        # 暂时返回模拟数据
        market_environment = {
            "volatility_regime": "medium",
            "trend_regime": "sideways",
            "market_stress": 0.5,
            "liquidity_level": "medium",
            "sector_performance": "neutral",
            "environment_score": 0.6,
            "risk_level": "medium",
            "trading_recommendations": [
                "建议关注MACD信号质量",
                "注意控制仓位风险",
                "结合其他指标确认信号"
            ],
            "timestamp": datetime.now().isoformat()
        }
        
        return {
            "success": True,
            "message": "市场环境获取成功",
            "data": market_environment
        }
        
    except Exception as e:
        logger.error(f"获取市场环境失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取市场环境失败: {str(e)}"
        )

@router.get("/performance-summary/{stock_code}")
async def get_performance_summary(
    stock_code: str,
    period: str = "1y",
    db: Session = Depends(get_db)
):
    """
    获取股票MACD表现摘要
    
    - **stock_code**: 股票代码
    - **period**: 统计周期
    """
    try:
        logger.info(f"获取表现摘要: {stock_code}, 周期: {period}")
        
        # 查询信号统计
        signals_query = db.query(AIMACDSignal).filter(
            AIMACDSignal.stock_code == stock_code,
            AIMACDSignal.is_active == True
        )
        
        # 根据周期过滤
        if period == "1m":
            start_date = datetime.now() - timedelta(days=30)
        elif period == "3m":
            start_date = datetime.now() - timedelta(days=90)
        elif period == "6m":
            start_date = datetime.now() - timedelta(days=180)
        elif period == "1y":
            start_date = datetime.now() - timedelta(days=365)
        else:
            start_date = datetime.now() - timedelta(days=365)
        
        signals_query = signals_query.filter(
            AIMACDSignal.signal_timestamp >= start_date
        )
        
        signals = signals_query.all()
        
        # 统计信息
        total_signals = len(signals)
        signal_types = {}
        risk_levels = {}
        avg_strength = 0
        avg_confidence = 0
        
        for signal in signals:
            # 信号类型统计
            signal_type = signal.signal_type
            signal_types[signal_type] = signal_types.get(signal_type, 0) + 1
            
            # 风险等级统计
            risk_level = signal.risk_level
            risk_levels[risk_level] = risk_levels.get(risk_level, 0) + 1
            
            # 平均值计算
            avg_strength += signal.signal_strength
            avg_confidence += signal.confidence_score
        
        if total_signals > 0:
            avg_strength /= total_signals
            avg_confidence /= total_signals
        
        # 查询回测结果
        backtest_results = db.query(MACDBacktestResult).filter(
            MACDBacktestResult.stock_code == stock_code,
            MACDBacktestResult.period == period
        ).order_by(MACDBacktestResult.created_at.desc()).first()
        
        summary = {
            "stock_code": stock_code,
            "period": period,
            "total_signals": total_signals,
            "signal_types": signal_types,
            "risk_levels": risk_levels,
            "average_strength": round(avg_strength, 2),
            "average_confidence": round(avg_confidence, 2),
            "latest_backtest": {
                "success_rate": backtest_results.success_rate if backtest_results else 0,
                "total_return": backtest_results.total_return if backtest_results else 0,
                "sharpe_ratio": backtest_results.sharpe_ratio if backtest_results else 0,
                "max_drawdown": backtest_results.max_drawdown if backtest_results else 0
            } if backtest_results else None,
            "summary_timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"表现摘要获取完成: {stock_code}")
        return {
            "success": True,
            "message": "表现摘要获取成功",
            "data": summary
        }
        
    except Exception as e:
        logger.error(f"获取表现摘要失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取表现摘要失败: {str(e)}"
        )

# 后台任务函数
async def _save_analysis_results(
    analysis_result: AIEnhancedMACDResult,
    backtest_result: Optional[BacktestResult],
    db: Session
):
    """保存分析结果到数据库"""
    try:
        logger.info(f"开始保存分析结果: {analysis_result.stock_code}")
        
        # 保存信号
        for timeframe_data in analysis_result.multi_timeframe_data:
            for signal in timeframe_data.signals:
                signal_model = MACDModelUtils.create_signal_from_dict({
                    'stock_code': analysis_result.stock_code,
                    'stock_name': analysis_result.stock_name,
                    'signal_type': signal['type'],
                    'signal_position': signal['position'],
                    'timeframe': timeframe_data.timeframe,
                    'signal_strength': signal['strength'] * 100,
                    'confidence_score': timeframe_data.strength.confidence,
                    'quality_score': timeframe_data.strength.confidence,
                    'reliability': timeframe_data.strength.confidence,
                    'risk_level': timeframe_data.strength.risk_level,
                    'dif_value': signal.get('dif_value'),
                    'dea_value': signal.get('dea_value'),
                    'histogram_value': signal.get('histogram_value'),
                    'ai_advice': timeframe_data.strength.ai_advice,
                    'market_context': timeframe_data.strength.market_context,
                    'signal_timestamp': datetime.fromisoformat(signal['timestamp']) if isinstance(signal['timestamp'], str) else signal['timestamp']
                })
                
                db.add(signal_model)
        
        # 保存回测结果
        if backtest_result:
            backtest_model = MACDModelUtils.create_backtest_result_from_dict({
                'stock_code': backtest_result.stock_code,
                'period': backtest_result.period,
                'start_date': backtest_result.start_date,
                'end_date': backtest_result.end_date,
                'total_signals': backtest_result.performance_metrics.total_signals,
                'profitable_signals': backtest_result.performance_metrics.profitable_signals,
                'loss_signals': backtest_result.performance_metrics.loss_signals,
                'breakeven_signals': backtest_result.performance_metrics.breakeven_signals,
                'success_rate': backtest_result.performance_metrics.success_rate,
                'total_return': backtest_result.performance_metrics.total_return,
                'average_return': backtest_result.performance_metrics.average_return,
                'max_profit': backtest_result.performance_metrics.max_profit,
                'max_loss': backtest_result.performance_metrics.max_loss,
                'profit_factor': backtest_result.performance_metrics.profit_factor,
                'sharpe_ratio': backtest_result.performance_metrics.sharpe_ratio,
                'max_drawdown': backtest_result.performance_metrics.max_drawdown,
                'risk_metrics': backtest_result.risk_metrics,
                'average_holding_period': backtest_result.performance_metrics.average_holding_period,
                'win_rate': backtest_result.performance_metrics.win_rate,
                'loss_rate': backtest_result.performance_metrics.loss_rate,
                'backtest_summary': backtest_result.summary,
                'recommendations': backtest_result.recommendations
            })
            
            db.add(backtest_model)
        
        # 提交事务
        db.commit()
        
        logger.info(f"分析结果保存完成: {analysis_result.stock_code}")
        
    except Exception as e:
        logger.error(f"保存分析结果失败: {e}")
        db.rollback()
        raise

# 辅助函数
def _convert_analysis_result_to_dict(analysis_result: AIEnhancedMACDResult) -> Dict[str, Any]:
    """将分析结果转换为字典"""
    return {
        "stock_code": analysis_result.stock_code,
        "stock_name": analysis_result.stock_name,
        "analysis_timestamp": analysis_result.analysis_timestamp.isoformat(),
        "multi_timeframe_data": [
            {
                "timeframe": data.timeframe,
                "signals_count": len(data.signals),
                "strength": {
                    "strength": data.strength.strength,
                    "confidence": data.strength.confidence,
                    "risk_level": data.strength.risk_level,
                    "ai_advice": data.strength.ai_advice,
                    "market_context": data.strength.market_context
                },
                "signals": data.signals
            }
            for data in analysis_result.multi_timeframe_data
        ],
        "fused_signals": analysis_result.fused_signals,
        "overall_recommendation": analysis_result.overall_recommendation,
        "overall_confidence": analysis_result.overall_confidence,
        "risk_assessment": analysis_result.risk_assessment,
        "ai_insights": analysis_result.ai_insights,
        "backtest_summary": analysis_result.backtest_summary
    }

def _convert_backtest_result_to_dict(backtest_result: BacktestResult) -> Dict[str, Any]:
    """将回测结果转换为字典"""
    return {
        "stock_code": backtest_result.stock_code,
        "period": backtest_result.period,
        "start_date": backtest_result.start_date.isoformat(),
        "end_date": backtest_result.end_date.isoformat(),
        "signals_count": len(backtest_result.signals),
        "performance_metrics": {
            "total_signals": backtest_result.performance_metrics.total_signals,
            "profitable_signals": backtest_result.performance_metrics.profitable_signals,
            "loss_signals": backtest_result.performance_metrics.loss_signals,
            "breakeven_signals": backtest_result.performance_metrics.breakeven_signals,
            "success_rate": backtest_result.performance_metrics.success_rate,
            "total_return": backtest_result.performance_metrics.total_return,
            "average_return": backtest_result.performance_metrics.average_return,
            "max_profit": backtest_result.performance_metrics.max_profit,
            "max_loss": backtest_result.performance_metrics.max_loss,
            "profit_factor": backtest_result.performance_metrics.profit_factor,
            "sharpe_ratio": backtest_result.performance_metrics.sharpe_ratio,
            "max_drawdown": backtest_result.performance_metrics.max_drawdown,
            "average_holding_period": backtest_result.performance_metrics.average_holding_period,
            "win_rate": backtest_result.performance_metrics.win_rate,
            "loss_rate": backtest_result.performance_metrics.loss_rate
        },
        "risk_metrics": backtest_result.risk_metrics,
        "summary": backtest_result.summary,
        "recommendations": backtest_result.recommendations,
        "created_at": backtest_result.created_at.isoformat()
    }
