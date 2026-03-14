"""
技术分析API接口
提供技术指标计算、多周期数据获取等功能
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime, date

from app.core.deps import get_db
from app.services.akshare_service import AkShareService
from app.services.data_aggregation_service import DataAggregationService
from app.services.technical_service import TechnicalIndicatorService
from app.services.technical_indicator_engine import TechnicalIndicatorEngine
from app.services.ai_macd_service import get_ai_macd_service
from app.services.macd_signal_processor import get_macd_signal_processor
from app.models.stock import StockKlineData
from sqlalchemy.orm import Session
from app.schemas.technical_analysis import (
    TechnicalAnalysisRequest,
    TechnicalAnalysisResponse,
    MultiPeriodDataRequest,
    MultiPeriodDataResponse,
    IndicatorCalculationRequest,
    IndicatorCalculationResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()

# 初始化服务实例
akshare_service = AkShareService()
data_aggregation_service = DataAggregationService()
technical_indicator_service = TechnicalIndicatorService()
technical_indicator_engine = TechnicalIndicatorEngine()
ai_macd_service = get_ai_macd_service()
macd_signal_processor = get_macd_signal_processor()


def convert_db_data_to_macd_format(db_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """将数据库K线数据格式转换为MACD分析需要的格式"""
    macd_data = []
    for item in db_data:
        macd_data.append({
            'date': item['trade_date'],
            'open': float(item['open_price']) if item['open_price'] else 0,
            'close': float(item['close_price']) if item['close_price'] else 0,
            'high': float(item['high_price']) if item['high_price'] else 0,
            'low': float(item['low_price']) if item['low_price'] else 0,
            'volume': int(item['volume']) if item['volume'] else 0
        })
    return macd_data


async def get_kline_data_from_db(
    db: Session, 
    stock_code: str, 
    period: str, 
    limit: int = 6000
) -> Optional[List[Dict[str, Any]]]:
    """从数据库获取K线数据"""
    try:
        # 构建查询条件
        query = db.query(StockKlineData).filter(
            StockKlineData.stock_code == stock_code,
            StockKlineData.period == period
        )
        
        # 获取总数
        total_count = query.count()
        
        if total_count == 0:
            return None
        
        # 添加排序和限制
        query = query.order_by(StockKlineData.trade_date.desc())
        kline_records = query.limit(limit).all()
        
        if not kline_records:
            return None
        
        # 转换数据格式
        kline_data = []
        for record in reversed(kline_records):  # 按时间正序排列
            kline_data.append({
                'trade_date': record.trade_date.strftime('%Y-%m-%d'),
                'open_price': float(record.open_price) if record.open_price else 0,
                'close_price': float(record.close_price) if record.close_price else 0,
                'high_price': float(record.high_price) if record.high_price else 0,
                'low_price': float(record.low_price) if record.low_price else 0,
                'volume': int(record.volume) if record.volume else 0,
                'turnover': float(record.turnover) if record.turnover else 0
            })
        
        logger.info(f"从数据库获取K线数据成功: {stock_code}, 数据量: {len(kline_data)}")
        return kline_data
        
    except Exception as e:
        logger.error(f"从数据库获取K线数据失败: {e}")
        return None


@router.post("/multi-period-data", response_model=MultiPeriodDataResponse)
async def get_multi_period_data(
    request: MultiPeriodDataRequest,
    db=Depends(get_db)
):
    """
    获取股票多周期K线数据
    
    Args:
        request: 包含股票代码和周期的请求
        db: 数据库连接
        
    Returns:
        MultiPeriodDataResponse: 多周期数据响应
    """
    try:
        logger.info(f"获取多周期数据请求: {request.stock_code}, 周期: {request.periods}")
        
        # 获取多周期数据
        result = await akshare_service.get_multi_period_data(
            stock_code=request.stock_code,
            periods=request.periods
        )
        
        if not result or not result.get('multi_period_data'):
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票 {request.stock_code} 的数据"
            )
        
        # 数据质量验证
        validated_data = {}
        for period, data in result['multi_period_data'].items():
            if data:
                validation_result = akshare_service.validate_data_quality(data)
                validated_data[period] = {
                    'data': validation_result['cleaned_data'],
                    'quality_score': validation_result['quality_score'],
                    'issues': validation_result['issues']
                }
        
        return MultiPeriodDataResponse(
            stock_code=request.stock_code,
            multi_period_data=validated_data,
            data_source=result.get('data_source', 'akshare'),
            message=result.get('message', '数据获取成功'),
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"获取多周期数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取多周期数据失败: {str(e)}"
        )


@router.post("/calculate-indicators", response_model=IndicatorCalculationResponse)
async def calculate_indicators(
    request: IndicatorCalculationRequest,
    db=Depends(get_db)
):
    """
    计算技术指标
    
    Args:
        request: 包含股票代码、周期和指标的请求
        db: 数据库连接
        
    Returns:
        IndicatorCalculationResponse: 技术指标计算结果
    """
    try:
        logger.info(f"计算技术指标请求: {request.stock_code}, 周期: {request.periods}, 指标: {request.indicators}")
        
        # 获取并计算技术指标
        results = await technical_indicator_engine.get_and_calculate_indicators(
            stock_code=request.stock_code,
            periods=request.periods,
            indicators=request.indicators,
            force_recalculate=request.force_recalculate
        )
        
        if not results:
            raise HTTPException(
                status_code=404,
                detail=f"无法计算股票 {request.stock_code} 的技术指标"
            )
        
        # 生成分析报告
        analysis_reports = {}
        for period, indicators in results.items():
            if indicators:
                report = technical_indicator_service.generate_analysis_report(indicators)
                analysis_reports[period] = report
        
        return IndicatorCalculationResponse(
            stock_code=request.stock_code,
            indicators=results,
            analysis_reports=analysis_reports,
            message="技术指标计算完成",
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"计算技术指标失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"计算技术指标失败: {str(e)}"
        )


@router.post("/technical-analysis", response_model=TechnicalAnalysisResponse)
async def get_technical_analysis(
    request: TechnicalAnalysisRequest,
    db=Depends(get_db)
):
    """
    获取完整的技术分析报告
    
    Args:
        request: 技术分析请求
        db: 数据库连接
        
    Returns:
        TechnicalAnalysisResponse: 技术分析报告
    """
    try:
        logger.info(f"技术分析请求: {request.stock_code}, 周期: {request.periods}, 指标: {request.indicators}")
        
        # 获取多周期数据
        data_result = await akshare_service.get_multi_period_data(
            stock_code=request.stock_code,
            periods=request.periods
        )
        
        if not data_result or not data_result.get('multi_period_data'):
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票 {request.stock_code} 的数据"
            )
        
        # 计算技术指标
        indicator_results = await technical_indicator_engine.get_and_calculate_indicators(
            stock_code=request.stock_code,
            periods=request.periods,
            indicators=request.indicators,
            force_recalculate=request.force_recalculate
        )
        
        # 生成综合分析报告
        comprehensive_report = {}
        for period in request.periods:
            period_data = data_result['multi_period_data'].get(period, [])
            period_indicators = indicator_results.get(period, {})
            
            if period_data and period_indicators:
                # 数据质量验证
                validation_result = akshare_service.validate_data_quality(period_data)
                
                # 生成分析报告
                analysis_report = technical_indicator_service.generate_analysis_report(period_indicators)
                
                comprehensive_report[period] = {
                    'data_quality': {
                        'score': validation_result['quality_score'],
                        'issues': validation_result['issues'],
                        'summary': validation_result['validation_summary']
                    },
                    'indicators': period_indicators,
                    'analysis': analysis_report,
                    'data_count': len(validation_result['cleaned_data'])
                }
        
        return TechnicalAnalysisResponse(
            stock_code=request.stock_code,
            periods=request.periods,
            indicators=request.indicators,
            comprehensive_report=comprehensive_report,
            data_source=data_result.get('data_source', 'akshare'),
            message="技术分析完成",
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"技术分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"技术分析失败: {str(e)}"
        )


@router.get("/available-indicators")
async def get_available_indicators():
    """
    获取可用的技术指标列表
    
    Returns:
        Dict: 可用指标列表
    """
    try:
        indicators = [
            {
                "name": "MA",
                "display_name": "移动平均线",
                "description": "Moving Average - 平滑价格波动",
                "parameters": ["period"],
                "default_periods": [5, 10, 20, 30, 60]
            },
            {
                "name": "EMA",
                "display_name": "指数移动平均线",
                "description": "Exponential Moving Average - 对近期价格给予更高权重",
                "parameters": ["period"],
                "default_periods": [12, 26]
            },
            {
                "name": "MACD",
                "display_name": "平滑异同移动平均线",
                "description": "Moving Average Convergence Divergence - 趋势跟踪指标",
                "parameters": ["fast", "slow", "signal"],
                "default_periods": [12, 26, 9]
            },
            {
                "name": "RSI",
                "display_name": "相对强弱指数",
                "description": "Relative Strength Index - 动量振荡器",
                "parameters": ["period"],
                "default_periods": [14]
            },
            {
                "name": "KDJ",
                "display_name": "随机指标",
                "description": "Stochastic Oscillator - 超买超卖指标",
                "parameters": ["k_period", "d_period", "j_period"],
                "default_periods": [9, 3, 3]
            },
            {
                "name": "BOLL",
                "display_name": "布林带",
                "description": "Bollinger Bands - 价格通道指标",
                "parameters": ["period", "std_dev"],
                "default_periods": [20, 2]
            },
            {
                "name": "CCI",
                "display_name": "顺势指标",
                "description": "Commodity Channel Index - 超买超卖指标",
                "parameters": ["period"],
                "default_periods": [14]
            },
            {
                "name": "ROC",
                "display_name": "变动率指标",
                "description": "Rate of Change - 价格变化率",
                "parameters": ["period"],
                "default_periods": [12]
            },
            {
                "name": "WILLR",
                "display_name": "威廉指标",
                "description": "Williams %R - 动量指标",
                "parameters": ["period"],
                "default_periods": [14]
            },
            {
                "name": "OBV",
                "display_name": "能量潮",
                "description": "On-Balance Volume - 成交量指标",
                "parameters": [],
                "default_periods": []
            },
            {
                "name": "VRSI",
                "display_name": "成交量RSI",
                "description": "Volume Relative Strength Index - 成交量动量指标",
                "parameters": ["period"],
                "default_periods": [14]
            },
            {
                "name": "EMV",
                "display_name": "简易波动指标",
                "description": "Ease of Movement - 价格与成交量关系指标",
                "parameters": ["period"],
                "default_periods": [14]
            }
        ]
        
        return {
            "indicators": indicators,
            "total_count": len(indicators),
            "message": "获取可用指标列表成功"
        }
        
    except Exception as e:
        logger.error(f"获取可用指标列表失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取可用指标列表失败: {str(e)}"
        )


@router.get("/available-periods")
async def get_available_periods():
    """
    获取可用的时间周期列表
    
    Returns:
        Dict: 可用周期列表
    """
    try:
        periods = [
            {
                "value": "daily",
                "display_name": "日K",
                "description": "日线数据",
                "aggregation": False
            },
            {
                "value": "weekly",
                "display_name": "周K",
                "description": "周线数据",
                "aggregation": True
            },
            {
                "value": "monthly",
                "display_name": "月K",
                "description": "月线数据",
                "aggregation": True
            },
            {
                "value": "quarterly",
                "display_name": "季K",
                "description": "季线数据",
                "aggregation": True
            },
            {
                "value": "yearly",
                "display_name": "年K",
                "description": "年线数据",
                "aggregation": True
            }
        ]
        
        return {
            "periods": periods,
            "total_count": len(periods),
            "message": "获取可用周期列表成功"
        }
        
    except Exception as e:
        logger.error(f"获取可用周期列表失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取可用周期列表失败: {str(e)}"
        )


@router.get("/stock-code-by-name/{stock_name}")
async def get_stock_code_by_name(stock_name: str, db: Session = Depends(get_db)):
    """
    通过股票名称查询股票代码
    
    Args:
        stock_name: 股票名称
        db: 数据库会话
        
    Returns:
        Dict: 包含股票代码和名称的信息
    """
    try:
        logger.info(f"通过名称查询股票代码: {stock_name}")
        
        from app.models.stock import Stock
        
        # 精确匹配查询
        stock_record = db.query(Stock).filter(Stock.name == stock_name).first()
        
        if not stock_record:
            # 如果精确匹配失败，尝试模糊匹配
            stock_record = db.query(Stock).filter(Stock.name.like(f"%{stock_name}%")).first()
        
        if stock_record:
            logger.info(f"找到股票: {stock_record.code} - {stock_record.name}")
            return {
                "success": True,
                "stock_code": stock_record.code,
                "stock_name": stock_record.name,
                "message": "查询成功"
            }
        else:
            logger.warning(f"未找到股票名称: {stock_name}")
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票名称: {stock_name}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询股票代码失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"查询股票代码失败: {str(e)}"
        )


@router.get("/check-magic-sort/{stock_code}")
async def check_stock_in_magic_sort(stock_code: str, db: Session = Depends(get_db)):
    """
    检查股票是否在Magic_sort表中
    
    Args:
        stock_code: 股票代码
        db: 数据库会话
        
    Returns:
        Dict: 包含是否存在的状态信息
    """
    try:
        logger.info(f"检查股票是否在Magic_sort表: {stock_code}")
        
        from sqlalchemy import text
        
        # 查询Magic_sort表
        query = text("""
            SELECT stock_code, stock_name 
            FROM magic_sort 
            WHERE stock_code = :stock_code
            LIMIT 1
        """)
        
        result = db.execute(query, {'stock_code': stock_code}).fetchone()
        
        if result:
            stock_name = result[1] if len(result) > 1 else None
            logger.info(f"股票 {stock_code} 存在于Magic_sort表")
            return {
                "exists": True,
                "stock_code": stock_code,
                "stock_name": stock_name,
                "message": "该股票已在神奇排序中"
            }
        else:
            logger.warning(f"股票 {stock_code} 不在Magic_sort表中")
            return {
                "exists": False,
                "stock_code": stock_code,
                "stock_name": None,
                "message": "该股票未加入神奇排序"
            }
        
    except Exception as e:
        logger.error(f"检查Magic_sort表失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"检查失败: {str(e)}"
        )


@router.get("/stock-info/{stock_code}")
async def get_stock_info(stock_code: str, db: Session = Depends(get_db)):
    """
    获取股票基本信息
    
    Args:
        stock_code: 股票代码
        db: 数据库会话
        
    Returns:
        Dict: 股票基本信息
    """
    try:
        logger.info(f"获取股票信息: {stock_code}")
        
        # 从stocks表查询真实的股票名称
        stock_name = f"股票{stock_code}"  # 默认值
        try:
            from app.models.stock import Stock
            stock_record = db.query(Stock).filter(Stock.code == stock_code).first()
            if stock_record and stock_record.name:
                stock_name = stock_record.name
                logger.info(f"从stocks表获取股票名称: {stock_name}")
            else:
                logger.warning(f"stocks表中未找到股票 {stock_code}，使用默认名称")
        except Exception as e:
            logger.warning(f"查询stocks表失败: {e}，使用默认名称")
        
        # 返回股票基本信息
        stock_info = {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "market": "深圳证券交易所" if stock_code.startswith(('000', '002', '003')) else "上海证券交易所",
            "industry": "信息技术",
            "listing_date": "2020-01-01",
            "total_shares": 1000000000,
            "circulating_shares": 800000000,
            "pe_ratio": 25.5,
            "pb_ratio": 3.2,
            "market_cap": 50000000000
        }
        
        return {
            "stock_info": stock_info,
            "message": "获取股票信息成功"
        }
        
    except Exception as e:
        logger.error(f"获取股票信息失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取股票信息失败: {str(e)}"
        )


@router.post("/ai-macd-analysis")
async def get_ai_macd_analysis(
    stock_code: str,
    stock_name: str = None,
    period: str = "daily",
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    db=Depends(get_db)
):
    """
    AI增强MACD分析
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        period: 时间周期
        macd_params: MACD参数 {fast: 12, slow: 26, signal: 9}
        db: 数据库连接
        
    Returns:
        Dict: AI MACD分析结果
    """
    try:
        logger.info(f"AI MACD分析请求: {stock_code}, 周期: {period}")
        
        # 如果没有提供股票名称，从数据库获取
        if not stock_name:
            from app.models.stock import Stock
            stock_record = db.query(Stock).filter(Stock.code == stock_code).first()
            if stock_record:
                stock_name = stock_record.name
                logger.info(f"从数据库获取股票名称: {stock_code} -> {stock_name}")
            else:
                stock_name = stock_code  # 如果数据库中没有，使用股票代码
                logger.warning(f"数据库中未找到股票 {stock_code}，使用股票代码作为名称")
        
        # 优先从数据库获取K线数据
        db_kline_data = await get_kline_data_from_db(db, stock_code, period)
        
        if db_kline_data and len(db_kline_data) >= 26:  # MACD需要至少26个数据点
            logger.info(f"使用数据库K线数据进行MACD分析: {stock_code}, 数据量: {len(db_kline_data)}")
            # 转换数据格式
            kline_data = convert_db_data_to_macd_format(db_kline_data)
            data_source = "database"
            data_quality_score = 0.95
        else:
            logger.info(f"数据库数据不足，从AkShare获取: {stock_code}")
            # 从AkShare获取新数据
            data_result = await akshare_service.get_multi_period_data(
                stock_code=stock_code,
                periods=[period]
            )
            
            if not data_result or not data_result.get('multi_period_data'):
                raise HTTPException(
                    status_code=404,
                    detail=f"未找到股票 {stock_code} 的数据"
                )
            
            kline_data = data_result['multi_period_data'].get(period, [])
            if not kline_data:
                raise HTTPException(
                    status_code=404,
                    detail=f"未找到股票 {stock_code} 的 {period} 周期数据"
                )
            
            # 数据质量验证
            validation_result = akshare_service.validate_data_quality(kline_data)
            kline_data = validation_result['cleaned_data']
            data_source = data_result.get('data_source', 'akshare')
            data_quality_score = validation_result['quality_score']
            
            if validation_result['quality_score'] < 0.5:
                logger.warning(f"数据质量较低: {validation_result['quality_score']}")
        
        # AI MACD分析
        macd_params = {"fast": fast, "slow": slow, "signal": signal}
        analysis_result = await ai_macd_service.analyze_macd_with_ai(
            stock_code=stock_code,
            stock_name=stock_name,
            kline_data=kline_data,
            macd_params=macd_params
        )
        
        return {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "period": period,
            "macd_data": analysis_result.macd_data,
            "signals": [
                {
                    "timestamp": signal.timestamp,
                    "signal_type": signal.signal_type,
                    "strength": signal.strength,
                    "confidence": signal.confidence,
                    "position": signal.position,
                    "description": signal.description,
                    "ai_advice": signal.ai_advice
                }
                for signal in analysis_result.signals
            ],
            "ai_analysis": {
                "pattern_analysis": analysis_result.pattern_analysis,
                "market_environment": analysis_result.market_environment,
                "overall_recommendation": analysis_result.overall_recommendation,
                "confidence_score": analysis_result.confidence_score,
                "risk_assessment": analysis_result.risk_assessment
            },
            "data_quality": {
                "score": data_quality_score,
                "issues": []
            },
            "data_source": data_source,
            "message": "AI MACD分析完成",
            "timestamp": datetime.now()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI MACD分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"AI MACD分析失败: {str(e)}"
        )


@router.post("/macd-signal-processing")
async def process_macd_signals(
    stock_code: str,
    period: str = "daily",
    signal_filter: bool = True,
    confidence_threshold: float = 0.5,
    db=Depends(get_db)
):
    """
    MACD信号智能处理
    
    Args:
        stock_code: 股票代码
        period: 时间周期
        signal_filter: 是否启用信号过滤
        confidence_threshold: 置信度阈值
        db: 数据库连接
        
    Returns:
        Dict: 处理后的MACD信号
    """
    try:
        logger.info(f"MACD信号处理请求: {stock_code}, 周期: {period}")
        
        # 获取K线数据
        data_result = await akshare_service.get_multi_period_data(
            stock_code=stock_code,
            periods=[period]
        )
        
        if not data_result or not data_result.get('multi_period_data'):
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票 {stock_code} 的数据"
            )
        
        kline_data = data_result['multi_period_data'].get(period, [])
        if not kline_data:
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票 {stock_code} 的 {period} 周期数据"
            )
        
        # 计算MACD数据
        close_prices = [float(item['close']) for item in kline_data]
        
        # 使用现有的技术指标引擎计算MACD
        indicator_results = await technical_indicator_engine.get_and_calculate_indicators(
            stock_code=stock_code,
            periods=[period],
            indicators=['MACD'],
            force_recalculate=True
        )
        
        macd_data = indicator_results.get(period, {}).get('MACD', {})
        if not macd_data:
            raise HTTPException(
                status_code=500,
                detail="MACD计算失败"
            )
        
        # 提取成交量数据
        volume_data = [float(item['volume']) for item in kline_data]
        
        # 检测高级信号
        advanced_signals = macd_signal_processor.detect_advanced_signals(
            macd_data, kline_data, volume_data
        )
        
        # 信号过滤
        if signal_filter:
            filtered_signals = macd_signal_processor.filter_noise_signals(
                advanced_signals, macd_data
            )
        else:
            filtered_signals = advanced_signals
        
        # 计算信号置信度
        for signal in filtered_signals:
            signal['confidence'] = macd_signal_processor.calculate_signal_confidence(
                signal, macd_data
            )
        
        # 按置信度过滤
        high_confidence_signals = [
            s for s in filtered_signals 
            if s.get('confidence', 0) >= confidence_threshold
        ]
        
        # 生成交易建议
        trading_advice = macd_signal_processor.generate_trading_advice(
            high_confidence_signals, macd_data
        )
        
        return {
            "stock_code": stock_code,
            "period": period,
            "macd_data": macd_data,
            "raw_signals": advanced_signals,
            "filtered_signals": filtered_signals,
            "high_confidence_signals": high_confidence_signals,
            "trading_advice": trading_advice,
            "processing_stats": {
                "total_signals": len(advanced_signals),
                "filtered_signals": len(filtered_signals),
                "high_confidence_signals": len(high_confidence_signals),
                "filter_enabled": signal_filter,
                "confidence_threshold": confidence_threshold
            },
            "message": "MACD信号处理完成",
            "timestamp": datetime.now()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"MACD信号处理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"MACD信号处理失败: {str(e)}"
        )
