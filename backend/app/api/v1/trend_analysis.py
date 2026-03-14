"""
趋势分析API接口
提供大盘趋势和个股趋势分析功能
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime, date, timedelta

from app.core.deps import get_db
from app.services.akshare_service import AkShareService
from app.schemas.stock import ApiResponse, MetaInfo
from app.utils.helpers import build_api_response
import akshare as ak

logger = logging.getLogger(__name__)

router = APIRouter()

# 初始化服务实例
akshare_service = AkShareService()

# 大盘指数代码映射
MARKET_INDEX_MAP = {
    'shanghai': {
        'code': '1A0001',
        'name': '上证指数',
        'akshare_symbol': 'sh000001'
    },
    'shenzhen': {
        'code': '399001', 
        'name': '深证成指',
        'akshare_symbol': 'sz399001'
    },
    'csi300': {
        'code': '1B0300',
        'name': '沪深300',
        'akshare_symbol': 'sh000300'
    },
    'gem': {
        'code': '399006',
        'name': '创业板指',
        'akshare_symbol': 'sz399006'
    }
}

@router.get("/market-trend", response_model=ApiResponse)
async def get_market_trend_analysis(
    index_type: str = Query("shanghai", description="指数类型: shanghai, shenzhen, csi300, gem"),
    period: str = Query("daily", description="数据周期: daily, weekly, monthly"),
    limit: int = Query(100, ge=1, le=1000, description="数据条数限制")
):
    """
    获取大盘趋势分析数据
    
    Args:
        index_type: 指数类型
        period: 数据周期
        limit: 数据条数限制
        
    Returns:
        ApiResponse: 大盘趋势分析数据
    """
    try:
        logger.info(f"获取大盘趋势分析: {index_type}, 周期: {period}")
        
        # 验证指数类型
        if index_type not in MARKET_INDEX_MAP:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的指数类型: {index_type}"
            )
        
        index_info = MARKET_INDEX_MAP[index_type]
        
        # 获取指数历史数据
        try:
            # 使用AkShare获取指数数据
            hist_data = ak.stock_zh_index_daily_tx(
                symbol=index_info['akshare_symbol']
            )
            
            if hist_data.empty:
                raise Exception("获取指数数据为空")
                
            # 数据预处理
            hist_data = hist_data.sort_values('date')
            hist_data = hist_data.tail(limit)
            
            # 计算技术指标
            data_list = []
            for _, row in hist_data.iterrows():
                data_item = {
                    'date': row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date']),
                    'open': float(row['open']),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': float(row['amount']) if 'amount' in row else 0
                }
                data_list.append(data_item)
            
            # 计算移动平均线
            closes = [item['close'] for item in data_list]
            ma5 = calculate_moving_average(closes, 5)
            ma10 = calculate_moving_average(closes, 10)
            ma20 = calculate_moving_average(closes, 20)
            
            # 添加移动平均线到数据中
            for i, item in enumerate(data_list):
                if i >= 4:  # MA5
                    item['ma5'] = ma5[i-4]
                if i >= 9:  # MA10
                    item['ma10'] = ma10[i-9]
                if i >= 19:  # MA20
                    item['ma20'] = ma20[i-19]
            
            # 计算趋势分析
            trend_analysis = analyze_trend(data_list)
            
            # 构建响应数据
            response_data = {
                'index_info': index_info,
                'data': data_list,
                'trend_analysis': trend_analysis,
                'summary': {
                    'total_records': len(data_list),
                    'current_price': data_list[-1]['close'] if data_list else 0,
                    'price_change': data_list[-1]['close'] - data_list[-2]['close'] if len(data_list) >= 2 else 0,
                    'price_change_percent': ((data_list[-1]['close'] - data_list[-2]['close']) / data_list[-2]['close'] * 100) if len(data_list) >= 2 else 0
                }
            }
            
            meta = MetaInfo(
                execution_time="0ms",
                cache_hit=False,
                data_source="akshare_index"
            )
            
            return build_api_response(
                data=response_data,
                meta=meta.__dict__
            )
            
        except Exception as ak_error:
            logger.error(f"AkShare获取指数数据失败: {ak_error}")
            raise HTTPException(
                status_code=500,
                detail=f"获取指数数据失败: {str(ak_error)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"大盘趋势分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"大盘趋势分析失败: {str(e)}"
        )

@router.get("/stock-trend/{stock_code}", response_model=ApiResponse)
async def get_stock_trend_analysis(
    stock_code: str,
    period: str = Query("daily", description="数据周期: daily, weekly, monthly"),
    limit: int = Query(100, ge=1, le=1000, description="数据条数限制")
):
    """
    获取个股趋势分析数据
    
    Args:
        stock_code: 股票代码
        period: 数据周期
        limit: 数据条数限制
        
    Returns:
        ApiResponse: 个股趋势分析数据
    """
    try:
        logger.info(f"获取个股趋势分析: {stock_code}, 周期: {period}")
        
        # 获取股票历史数据
        kline_data = await akshare_service.get_kline_data(
            stock_code=stock_code,
            period=period,
            limit=limit
        )
        
        if not kline_data or not kline_data.get('data'):
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票 {stock_code} 的数据"
            )
        
        data_list = kline_data['data']
        
        # 计算技术指标
        closes = [item['close'] for item in data_list]
        ma5 = calculate_moving_average(closes, 5)
        ma10 = calculate_moving_average(closes, 10)
        ma20 = calculate_moving_average(closes, 20)
        
        # 添加移动平均线到数据中
        for i, item in enumerate(data_list):
            if i >= 4:  # MA5
                item['ma5'] = ma5[i-4]
            if i >= 9:  # MA10
                item['ma10'] = ma10[i-9]
            if i >= 19:  # MA20
                item['ma20'] = ma20[i-19]
        
        # 计算趋势分析
        trend_analysis = analyze_trend(data_list)
        
        # 构建响应数据
        response_data = {
            'stock_code': stock_code,
            'data': data_list,
            'trend_analysis': trend_analysis,
            'summary': {
                'total_records': len(data_list),
                'current_price': data_list[-1]['close'] if data_list else 0,
                'price_change': data_list[-1]['close'] - data_list[-2]['close'] if len(data_list) >= 2 else 0,
                'price_change_percent': ((data_list[-1]['close'] - data_list[-2]['close']) / data_list[-2]['close'] * 100) if len(data_list) >= 2 else 0
            }
        }
        
        meta = MetaInfo(
            execution_time="0ms",
            cache_hit=False,
            data_source="akshare_stock"
        )
        
        return build_api_response(
            data=response_data,
            meta=meta.__dict__
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"个股趋势分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"个股趋势分析失败: {str(e)}"
        )

def calculate_moving_average(data: List[float], period: int) -> List[float]:
    """计算移动平均线"""
    if len(data) < period:
        return []
    
    ma_values = []
    for i in range(period - 1, len(data)):
        ma_value = sum(data[i - period + 1:i + 1]) / period
        ma_values.append(ma_value)
    
    return ma_values

def analyze_trend(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """分析趋势"""
    if len(data) < 20:
        return {
            'trend_direction': 'unknown',
            'trend_strength': 'weak',
            'support_level': None,
            'resistance_level': None,
            'trend_duration': 0
        }
    
    # 获取最近20天的收盘价
    recent_closes = [item['close'] for item in data[-20:]]
    
    # 计算趋势方向
    first_half = sum(recent_closes[:10]) / 10
    second_half = sum(recent_closes[10:]) / 10
    
    if second_half > first_half * 1.02:
        trend_direction = 'upward'
    elif second_half < first_half * 0.98:
        trend_direction = 'downward'
    else:
        trend_direction = 'sideways'
    
    # 计算趋势强度
    price_range = max(recent_closes) - min(recent_closes)
    avg_price = sum(recent_closes) / len(recent_closes)
    volatility = price_range / avg_price
    
    if volatility > 0.1:
        trend_strength = 'strong'
    elif volatility > 0.05:
        trend_strength = 'medium'
    else:
        trend_strength = 'weak'
    
    # 计算支撑位和阻力位
    support_level = min(recent_closes)
    resistance_level = max(recent_closes)
    
    # 计算趋势持续时间（简化计算）
    trend_duration = 20  # 默认20天
    
    return {
        'trend_direction': trend_direction,
        'trend_strength': trend_strength,
        'support_level': support_level,
        'resistance_level': resistance_level,
        'trend_duration': trend_duration,
        'volatility': volatility
    }

@router.get("/available-indices")
async def get_available_indices():
    """获取可用的指数列表"""
    try:
        indices = []
        for key, value in MARKET_INDEX_MAP.items():
            indices.append({
                'id': key,
                'code': value['code'],
                'name': value['name']
            })
        
        return {
            'indices': indices,
            'message': '获取指数列表成功'
        }
        
    except Exception as e:
        logger.error(f"获取指数列表失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取指数列表失败: {str(e)}"
        )
