"""
指数数据服务
专门用于处理上证指数、深证成指、沪深300、创业板指的数据更新
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import desc

from app.core.database import get_db
from app.models.stock import StockKlineData
from app.services.baostock_service import BaostockService

logger = logging.getLogger(__name__)

# 指数代码映射 - 使用正确的akshare格式
MARKET_INDICES = {
    'shanghai': {'code': '1A0001', 'name': '上证指数'},
    'shenzhen': {'code': '399001', 'name': '深证成指'},
    'csi300': {'code': '1B0300', 'name': '沪深300'},
    'gem': {'code': '399006', 'name': '创业板指'}
}

class MarketDataService:
    """指数数据服务类"""
    
    def __init__(self):
        self.baostock_service = BaostockService()
        logger.info("指数数据服务初始化完成")
    
    async def update_market_data(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        更新指数数据
        
        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            Dict[str, Any]: 更新结果
        """
        try:
            logger.info(f"开始更新指数数据: {start_date} 至 {end_date}")
            
            # 验证时间区间
            self._validate_date_range(start_date, end_date)
            
            # 获取数据库连接
            db = next(get_db())
            
            total_records = 0
            updated_indices = []
            errors = []
            
            # 遍历所有指数
            for index_key, index_info in MARKET_INDICES.items():
                try:
                    logger.info(f"开始更新 {index_info['name']} 数据")
                    
                    # 获取指数数据（使用Baostock）
                    index_data = await self.baostock_service.get_index_data(
                        index_code=index_info['code'],
                        start_date=start_date,
                        end_date=end_date
                    )
                    
                    if not index_data:
                        logger.warning(f"未获取到 {index_info['name']} 数据")
                        continue
                    
                    # 存储数据到数据库
                    saved_count = await self._save_index_data(
                        db=db,
                        index_code=index_info['code'],
                        index_name=index_info['name'],
                        data_list=index_data
                    )
                    
                    total_records += saved_count
                    updated_indices.append(index_info['name'])
                    
                    logger.info(f"{index_info['name']} 数据更新完成: {saved_count} 条记录")
                    
                except Exception as index_error:
                    error_msg = f"更新 {index_info['name']} 数据失败: {str(index_error)}"
                    logger.error(error_msg)
                    errors.append(error_msg)
                    continue
            
            # 提交事务
            db.commit()
            
            result = {
                'success': len(errors) == 0,
                'total_records': total_records,
                'updated_indices': updated_indices,
                'errors': errors,
                'message': f"指数数据更新完成，共更新 {total_records} 条记录"
            }
            
            if errors:
                result['message'] += f"，{len(errors)} 个指数更新失败"
            
            logger.info(f"指数数据更新完成: {result}")
            return result
            
        except Exception as e:
            logger.error(f"指数数据更新失败: {e}")
            return {
                'success': False,
                'total_records': 0,
                'updated_indices': [],
                'errors': [str(e)],
                'message': f"指数数据更新失败: {str(e)}"
            }
        finally:
            if 'db' in locals():
                db.close()
    
    def _validate_date_range(self, start_date: str, end_date: str):
        """验证时间区间"""
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if start > end:
                raise ValueError("开始日期不能晚于结束日期")
            
            if start > date.today():
                raise ValueError("开始日期不能是未来日期")
            
            # 检查时间跨度（不超过5年）
            if (end - start).days > 365 * 5:
                raise ValueError("时间跨度不能超过5年")
                
        except ValueError as e:
            raise ValueError(f"时间区间验证失败: {str(e)}")
    
    async def _save_index_data(self, db: Session, index_code: str, index_name: str, data_list: List[Dict[str, Any]]) -> int:
        """
        保存指数数据到数据库
        
        Args:
            db: 数据库会话
            index_code: 指数代码
            index_name: 指数名称
            data_list: 数据列表
            
        Returns:
            int: 保存的记录数
        """
        saved_count = 0
        
        for data_item in data_list:
            try:
                # 检查是否已存在
                existing = db.query(StockKlineData).filter(
                    StockKlineData.stock_code == index_code,
                    StockKlineData.period == 'daily',
                    StockKlineData.trade_date == data_item['trade_date']
                ).first()
                
                if existing:
                    # 更新现有记录
                    existing.open_price = data_item['open_price']
                    existing.close_price = data_item['close_price']
                    existing.high_price = data_item['high_price']
                    existing.low_price = data_item['low_price']
                    existing.volume = data_item['volume']
                    existing.turnover = data_item['turnover']
                    existing.updated_at = datetime.now()
                else:
                    # 创建新记录
                    kline_data = StockKlineData(
                        stock_code=index_code,
                        period='daily',
                        trade_date=data_item['trade_date'],
                        open_price=data_item['open_price'],
                        close_price=data_item['close_price'],
                        high_price=data_item['high_price'],
                        low_price=data_item['low_price'],
                        volume=data_item['volume'],
                        turnover=data_item['turnover'],
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    db.add(kline_data)
                
                saved_count += 1
                
            except IntegrityError as e:
                logger.warning(f"数据完整性错误: {index_code} {data_item['trade_date']}, 错误: {e}")
                continue
            except Exception as e:
                logger.warning(f"保存数据失败: {index_code} {data_item['trade_date']}, 错误: {e}")
                continue
        
        return saved_count
    
    async def get_market_data_summary(self) -> Dict[str, Any]:
        """
        获取指数数据摘要
        
        Returns:
            Dict[str, Any]: 数据摘要
        """
        try:
            db = next(get_db())
            
            summary = {}
            for index_key, index_info in MARKET_INDICES.items():
                count = db.query(StockKlineData).filter(
                    StockKlineData.stock_code == index_info['code'],
                    StockKlineData.period == 'daily'
                ).count()
                
                latest_date = db.query(StockKlineData.trade_date).filter(
                    StockKlineData.stock_code == index_info['code'],
                    StockKlineData.period == 'daily'
                ).order_by(StockKlineData.trade_date.desc()).first()
                
                summary[index_info['name']] = {
                    'code': index_info['code'],
                    'total_records': count,
                    'latest_date': latest_date[0] if latest_date else None
                }
            
            db.close()
            return summary
            
        except Exception as e:
            logger.error(f"获取数据摘要失败: {e}")
            return {}
    
    async def get_market_data_by_index(
        self, 
        index_code: str, 
        start_date: Optional[str] = None, 
        end_date: Optional[str] = None, 
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        根据指数代码获取市场数据
        
        Args:
            index_code: 指数代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            limit: 数据条数限制
            
        Returns:
            List[Dict[str, Any]]: 市场数据列表
        """
        try:
            db = next(get_db())
            
            # 构建查询
            query = db.query(StockKlineData).filter(
                StockKlineData.stock_code == index_code,
                StockKlineData.period == 'daily'
            )
            
            # 添加日期过滤
            if start_date:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
                query = query.filter(StockKlineData.trade_date >= start_dt)
            
            if end_date:
                end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
                query = query.filter(StockKlineData.trade_date <= end_dt)
            
            # 按日期降序排列，限制条数
            query = query.order_by(desc(StockKlineData.trade_date)).limit(limit)
            
            # 执行查询
            results = query.all()
            
            # 转换为字典格式
            data_list = []
            for result in results:
                data_item = {
                    'date': result.trade_date.strftime('%Y-%m-%d'),
                    'open': float(result.open_price) if result.open_price else 0,
                    'high': float(result.high_price) if result.high_price else 0,
                    'low': float(result.low_price) if result.low_price else 0,
                    'close': float(result.close_price) if result.close_price else 0,
                    'volume': int(result.volume) if result.volume else 0,
                    'turnover': float(result.turnover) if result.turnover else 0
                }
                data_list.append(data_item)
            
            # 按日期升序排列（用于图表显示）
            data_list.reverse()
            
            db.close()
            logger.info(f"获取指数数据成功: {index_code}, 条数: {len(data_list)}")
            return data_list
            
        except Exception as e:
            logger.error(f"获取指数数据失败: {index_code}, 错误: {e}")
            return []
    
    def calculate_market_indicators(self, data: List[Dict[str, Any]], indicators: List[str]) -> Dict[str, Any]:
        """
        计算市场技术指标（增强版，带数据一致性验证）
        
        Args:
            data: 市场数据列表
            indicators: 需要计算的指标列表
            
        Returns:
            Dict[str, Any]: 技术指标数据
        """
        try:
            # 数据质量验证
            validation_result = self._validate_market_data_quality(data)
            if not validation_result['is_valid']:
                logger.error(f"市场数据质量验证失败: {validation_result['error']}")
                return {}
            
            if len(data) < 20:
                logger.warning("数据不足，无法计算技术指标")
                return {}
            
            # 提取价格数据
            closes = [item['close'] for item in data]
            highs = [item['high'] for item in data]
            lows = [item['low'] for item in data]
            volumes = [item['volume'] for item in data]
            
            result = {}
            
            # 计算MACD
            if 'MACD' in indicators:
                macd_result = self._calculate_macd(closes)
                if self._validate_indicator_data(macd_result, 'MACD'):
                    result['macd'] = macd_result
                else:
                    logger.warning("MACD指标计算失败或数据异常")
            
            # 计算RSI
            if 'RSI' in indicators:
                rsi_result = self._calculate_rsi(closes)
                if self._validate_indicator_data(rsi_result, 'RSI'):
                    result['rsi'] = rsi_result
                else:
                    logger.warning("RSI指标计算失败或数据异常")
            
            # 计算KDJ
            if 'KDJ' in indicators:
                kdj_result = self._calculate_kdj(highs, lows, closes)
                if self._validate_indicator_data(kdj_result, 'KDJ'):
                    result['kdj'] = kdj_result
                else:
                    logger.warning("KDJ指标计算失败或数据异常")
            
            # 计算BOLL
            if 'BOLL' in indicators:
                boll_result = self._calculate_boll(closes)
                if self._validate_indicator_data(boll_result, 'BOLL'):
                    result['bollinger'] = boll_result  # 注意：这里使用bollinger作为键名
                else:
                    logger.warning("BOLL指标计算失败或数据异常")
            
            # 计算移动平均线
            if 'MA' in indicators:
                ma_result = self._calculate_ma(closes)
                if self._validate_indicator_data(ma_result, 'MA'):
                    result['movingAverages'] = ma_result  # 注意：这里使用movingAverages作为键名
                else:
                    logger.warning("MA指标计算失败或数据异常")
            
            # 数据一致性验证
            consistency_result = self._validate_indicators_consistency(result, len(data))
            if not consistency_result['is_valid']:
                logger.warning(f"技术指标数据一致性警告: {consistency_result['warning']}")
            
            logger.info(f"技术指标计算完成: {list(result.keys())}")
            return result
            
        except Exception as e:
            logger.error(f"计算技术指标失败: {e}")
            return {}
    
    def _validate_market_data_quality(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        验证市场数据质量
        
        Args:
            data: 市场数据列表
            
        Returns:
            Dict[str, Any]: 验证结果
        """
        try:
            if not data or len(data) == 0:
                return {'is_valid': False, 'error': '数据为空'}
            
            # 检查数据完整性
            required_fields = ['date', 'open', 'high', 'low', 'close', 'volume']
            for i, item in enumerate(data):
                for field in required_fields:
                    if field not in item or item[field] is None:
                        return {'is_valid': False, 'error': f'第{i+1}条数据缺少{field}字段'}
                
                # 检查价格逻辑性
                if item['high'] < item['low'] or item['high'] < item['open'] or item['high'] < item['close']:
                    return {'is_valid': False, 'error': f'第{i+1}条数据价格逻辑错误'}
                
                if item['low'] > item['open'] or item['low'] > item['close']:
                    return {'is_valid': False, 'error': f'第{i+1}条数据价格逻辑错误'}
                
                # 检查价格合理性
                if item['open'] <= 0 or item['close'] <= 0 or item['high'] <= 0 or item['low'] <= 0:
                    return {'is_valid': False, 'error': f'第{i+1}条数据价格异常（非正数）'}
                
                if item['volume'] < 0:
                    return {'is_valid': False, 'error': f'第{i+1}条数据成交量异常（负数）'}
            
            # 检查数据连续性
            for i in range(1, len(data)):
                prev_date = datetime.strptime(data[i-1]['date'], '%Y-%m-%d').date()
                curr_date = datetime.strptime(data[i]['date'], '%Y-%m-%d').date()
                if curr_date <= prev_date:
                    logger.warning(f"数据日期不连续: {data[i-1]['date']} -> {data[i]['date']}")
            
            return {'is_valid': True}
            
        except Exception as e:
            return {'is_valid': False, 'error': f'数据验证过程出错: {str(e)}'}
    
    def _validate_indicator_data(self, indicator_data: Dict[str, Any], indicator_name: str) -> bool:
        """
        验证技术指标数据质量
        
        Args:
            indicator_data: 技术指标数据
            indicator_name: 指标名称
            
        Returns:
            bool: 是否有效
        """
        try:
            if not indicator_data:
                return False
            
            if indicator_name == 'MACD':
                required_keys = ['dif', 'dea', 'macdHist']
                for key in required_keys:
                    if key not in indicator_data or not indicator_data[key] or len(indicator_data[key]) == 0:
                        return False
            
            elif indicator_name == 'RSI':
                if 'values' not in indicator_data or not indicator_data['values'] or len(indicator_data['values']) == 0:
                    return False
            
            elif indicator_name == 'KDJ':
                required_keys = ['k', 'd', 'j']
                for key in required_keys:
                    if key not in indicator_data or not indicator_data[key] or len(indicator_data[key]) == 0:
                        return False
            
            elif indicator_name == 'BOLL':
                required_keys = ['upper', 'middle', 'lower']
                for key in required_keys:
                    if key not in indicator_data or not indicator_data[key] or len(indicator_data[key]) == 0:
                        return False
            
            elif indicator_name == 'MA':
                if not indicator_data or len(indicator_data) == 0:
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"验证{indicator_name}指标数据失败: {e}")
            return False
    
    def _validate_indicators_consistency(self, indicators: Dict[str, Any], data_length: int) -> Dict[str, Any]:
        """
        验证技术指标数据一致性
        
        Args:
            indicators: 技术指标数据
            data_length: 原始数据长度
            
        Returns:
            Dict[str, Any]: 一致性验证结果
        """
        try:
            warnings = []
            
            # 检查各指标数据长度一致性
            for indicator_name, indicator_data in indicators.items():
                if indicator_name == 'macd':
                    for key in ['dif', 'dea', 'macdHist']:
                        if key in indicator_data and len(indicator_data[key]) != data_length:
                            warnings.append(f"MACD.{key}长度不匹配: {len(indicator_data[key])} vs {data_length}")
                
                elif indicator_name == 'rsi':
                    if 'values' in indicator_data and len(indicator_data['values']) != data_length:
                        warnings.append(f"RSI长度不匹配: {len(indicator_data['values'])} vs {data_length}")
                
                elif indicator_name == 'kdj':
                    for key in ['k', 'd', 'j']:
                        if key in indicator_data and len(indicator_data[key]) != data_length:
                            warnings.append(f"KDJ.{key}长度不匹配: {len(indicator_data[key])} vs {data_length}")
                
                elif indicator_name == 'bollinger':
                    for key in ['upper', 'middle', 'lower']:
                        if key in indicator_data and len(indicator_data[key]) != data_length:
                            warnings.append(f"BOLL.{key}长度不匹配: {len(indicator_data[key])} vs {data_length}")
                
                elif indicator_name == 'movingAverages':
                    for ma_key, ma_values in indicator_data.items():
                        if len(ma_values) != data_length:
                            warnings.append(f"MA.{ma_key}长度不匹配: {len(ma_values)} vs {data_length}")
            
            return {
                'is_valid': len(warnings) == 0,
                'warning': '; '.join(warnings) if warnings else None
            }
            
        except Exception as e:
            return {'is_valid': False, 'warning': f'一致性验证过程出错: {str(e)}'}
    
    def _calculate_macd(self, closes: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, List[float]]:
        """计算MACD指标"""
        try:
            if len(closes) < slow:
                return {'dif': [], 'dea': [], 'macdHist': []}
            
            # 计算EMA
            def calculate_ema(data: List[float], period: int) -> List[float]:
                ema = [data[0]]
                multiplier = 2 / (period + 1)
                
                for i in range(1, len(data)):
                    ema.append((data[i] * multiplier) + (ema[i-1] * (1 - multiplier)))
                
                return ema
            
            ema_fast = calculate_ema(closes, fast)
            ema_slow = calculate_ema(closes, slow)
            
            # 计算DIF
            dif = []
            for i in range(len(closes)):
                if i >= slow - 1:
                    dif.append(ema_fast[i] - ema_slow[i])
                else:
                    dif.append(0)
            
            # 计算DEA
            dea = []
            for i in range(len(dif)):
                if i < signal - 1:
                    dea.append(0)
                else:
                    dea_slice = dif[max(0, i - signal + 1):i + 1]
                    dea.append(sum(dea_slice) / len(dea_slice))
            
            # 计算MACD柱
            macd_hist = []
            for i in range(len(dif)):
                if i < signal - 1:
                    macd_hist.append(0)
                else:
                    macd_hist.append((dif[i] - dea[i]) * 2)
            
            return {
                'dif': dif,
                'dea': dea,
                'macdHist': macd_hist
            }
            
        except Exception as e:
            logger.error(f"计算MACD失败: {e}")
            return {'dif': [], 'dea': [], 'macdHist': []}
    
    def _calculate_rsi(self, closes: List[float], period: int = 14) -> Dict[str, Any]:
        """计算RSI指标"""
        try:
            if len(closes) < period + 1:
                return {'values': [], 'period': period}
            
            gains = []
            losses = []
            
            # 计算价格变化
            for i in range(1, len(closes)):
                change = closes[i] - closes[i-1]
                gains.append(max(change, 0))
                losses.append(max(-change, 0))
            
            # 计算RSI
            rsi_values = [0] * (period)  # 前period个值设为0
            
            for i in range(period, len(gains)):
                avg_gain = sum(gains[i-period:i]) / period
                avg_loss = sum(losses[i-period:i]) / period
                
                if avg_loss == 0:
                    rsi = 100
                else:
                    rs = avg_gain / avg_loss
                    rsi = 100 - (100 / (1 + rs))
                
                rsi_values.append(rsi)
            
            return {
                'values': rsi_values,
                'period': period
            }
            
        except Exception as e:
            logger.error(f"计算RSI失败: {e}")
            return {'values': [], 'period': period}
    
    def _calculate_kdj(self, highs: List[float], lows: List[float], closes: List[float], 
                      k_period: int = 9, d_period: int = 3) -> Dict[str, List[float]]:
        """计算KDJ指标"""
        try:
            if len(closes) < k_period:
                return {'k': [], 'd': [], 'j': []}
            
            k_values = []
            d_values = []
            j_values = []
            
            for i in range(len(closes)):
                if i < k_period - 1:
                    k_values.append(50)
                    d_values.append(50)
                    j_values.append(50)
                else:
                    # 计算RSV
                    period_highs = highs[i-k_period+1:i+1]
                    period_lows = lows[i-k_period+1:i+1]
                    current_close = closes[i]
                    
                    highest_high = max(period_highs)
                    lowest_low = min(period_lows)
                    
                    if highest_high == lowest_low:
                        rsv = 50
                    else:
                        rsv = ((current_close - lowest_low) / (highest_high - lowest_low)) * 100
                    
                    # 计算K值
                    if i == k_period - 1:
                        k = rsv
                    else:
                        k = (2 * k_values[i-1] + rsv) / 3
                    
                    k_values.append(k)
                    
                    # 计算D值
                    if i == k_period - 1:
                        d = k
                    else:
                        d = (2 * d_values[i-1] + k) / 3
                    
                    d_values.append(d)
                    
                    # 计算J值
                    j = 3 * k - 2 * d
                    j_values.append(j)
            
            return {
                'k': k_values,
                'd': d_values,
                'j': j_values
            }
            
        except Exception as e:
            logger.error(f"计算KDJ失败: {e}")
            return {'k': [], 'd': [], 'j': []}
    
    def _calculate_boll(self, closes: List[float], period: int = 20, std_dev: float = 2) -> Dict[str, List[float]]:
        """计算布林带指标"""
        try:
            if len(closes) < period:
                return {'upper': [], 'middle': [], 'lower': []}
            
            import statistics
            
            upper_band = []
            middle_band = []
            lower_band = []
            
            for i in range(len(closes)):
                if i < period - 1:
                    upper_band.append(closes[i])
                    middle_band.append(closes[i])
                    lower_band.append(closes[i])
                else:
                    # 计算移动平均线（中轨）
                    ma = sum(closes[i-period+1:i+1]) / period
                    middle_band.append(ma)
                    
                    # 计算标准差
                    period_closes = closes[i-period+1:i+1]
                    std = statistics.stdev(period_closes)
                    
                    # 计算上下轨
                    upper = ma + (std_dev * std)
                    lower = ma - (std_dev * std)
                    
                    upper_band.append(upper)
                    lower_band.append(lower)
            
            return {
                'upper': upper_band,
                'middle': middle_band,
                'lower': lower_band
            }
            
        except Exception as e:
            logger.error(f"计算布林带失败: {e}")
            return {'upper': [], 'middle': [], 'lower': []}
    
    def _calculate_ma(self, closes: List[float], periods: List[int] = [5, 10, 20, 30]) -> Dict[str, List[float]]:
        """计算移动平均线"""
        try:
            result = {}
            
            for period in periods:
                ma_values = []
                for i in range(len(closes)):
                    if i < period - 1:
                        ma_values.append(closes[i])
                    else:
                        ma = sum(closes[i-period+1:i+1]) / period
                        ma_values.append(ma)
                
                result[f'ma{period}'] = ma_values
            
            return result
            
        except Exception as e:
            logger.error(f"计算移动平均线失败: {e}")
            return {}
    
    async def get_market_data_with_indicators(
        self, 
        index_code: str, 
        indicators: List[str] = ['MACD', 'RSI', 'KDJ', 'BOLL', 'MA'],
        limit: int = 1000
    ) -> Dict[str, Any]:
        """
        获取包含技术指标的市场数据
        
        Args:
            index_code: 指数代码
            indicators: 技术指标列表
            limit: 数据条数限制
            
        Returns:
            Dict[str, Any]: 包含市场数据和技术指标的完整数据
        """
        try:
            # 获取市场数据
            market_data = await self.get_market_data_by_index(index_code, limit=limit)
            
            if not market_data:
                logger.warning(f"未获取到指数数据: {index_code}")
                return {}
            
            # 计算技术指标
            indicator_data = self.calculate_market_indicators(market_data, indicators)
            
            # 获取指数信息
            index_info = None
            for key, info in MARKET_INDICES.items():
                if info['code'] == index_code:
                    index_info = {
                        'id': key,
                        'code': index_code,
                        'name': info['name']
                    }
                    break
            
            result = {
                'index_info': index_info,
                'market_data': market_data,
                'indicators': indicator_data,
                'summary': {
                    'total_records': len(market_data),
                    'current_price': market_data[-1]['close'] if market_data else 0,
                    'price_change': market_data[-1]['close'] - market_data[-2]['close'] if len(market_data) >= 2 else 0,
                    'price_change_percent': ((market_data[-1]['close'] - market_data[-2]['close']) / market_data[-2]['close'] * 100) if len(market_data) >= 2 else 0
                }
            }
            
            logger.info(f"获取完整市场分析数据成功: {index_code}")
            return result
            
        except Exception as e:
            logger.error(f"获取市场分析数据失败: {index_code}, 错误: {e}")
            return {}
