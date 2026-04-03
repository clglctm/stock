"""
市场情绪量化评分服务
==================
基于stock_kline_data表计算市场情绪量化评分
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, func, desc
import pandas as pd
import numpy as np

from app.models.stock import StockKlineData
from app.models.market_sentiment import MarketSentimentScore
from app.utils.helpers import calculate_change_rate

logger = logging.getLogger(__name__)

# 指数代码列表（需要排除）
INDEX_CODES = {'1A0001', '399001', '399006', '1B0300'}

# 权重组合方案
WEIGHT_SCHEMES = [
    {
        'name': '均衡型',
        'weights': {
            'limit_up_down_ratio': 0.20,
            'continuous_limit_up_avg_change': 0.20,
            'explode_rate': 0.20,
            'top_stocks_open_premium': 0.20,
            'yesterday_limit_up_premium': 0.20
        }
    },
    {
        'name': '涨停主导型',
        'weights': {
            'limit_up_down_ratio': 0.35,
            'continuous_limit_up_avg_change': 0.25,
            'explode_rate': 0.20,
            'top_stocks_open_premium': 0.12,
            'yesterday_limit_up_premium': 0.08
        }
    },
    {
        'name': '持续性主导型',
        'weights': {
            'limit_up_down_ratio': 0.15,
            'continuous_limit_up_avg_change': 0.20,
            'explode_rate': 0.15,
            'top_stocks_open_premium': 0.25,
            'yesterday_limit_up_premium': 0.25
        }
    }
]


class MarketSentimentService:
    """市场情绪量化评分服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self.index_codes = INDEX_CODES
        self.weight_schemes = WEIGHT_SCHEMES
        logger.info("市场情绪量化评分服务初始化完成")
    
    async def calculate_sentiment_score(self, target_date: Optional[date] = None) -> Dict[str, Any]:
        """
        计算市场情绪评分（主方法）
        
        Args:
            target_date: 目标日期，默认最新交易日
            
        Returns:
            包含所有指标和得分的字典
        """
        try:
            # 确定目标日期
            if target_date is None:
                target_date = await self._get_latest_trade_date()
            
            logger.info(f"开始计算市场情绪评分，目标日期: {target_date}")
            
            # 检查缓存
            cached_result = await self._get_cached_result(target_date)
            if cached_result:
                logger.info(f"从缓存获取结果: {target_date}")
                return cached_result
            
            # 获取市场数据（需要最近5天的数据用于计算连板股等）
            df = await self._get_market_data(target_date, days_back=5)

            if df.empty:
                # 尝试降级到最近可用的交易日
                logger.warning(f"未获取到{target_date}的市场数据，尝试降级到最近可用交易日")
                latest_trade_date = await self._get_latest_trade_date()
                if latest_trade_date != target_date:
                    target_date = latest_trade_date
                    df = await self._get_market_data(target_date, days_back=5)
                    logger.info(f"已降级到日期 {target_date}")

                if df.empty:
                    raise Exception(f"未获取到任何可用的市场数据")
            
            # 计算各项指标
            limit_up_down = await self._calculate_limit_up_down_ratio(df, target_date)
            continuous_limit_up = await self._calculate_continuous_limit_up(df, target_date)
            explode_rate = await self._calculate_explode_rate(df, target_date)
            top_stocks_premium = await self._calculate_top_stocks_premium(df, target_date)
            yesterday_premium = await self._calculate_yesterday_limit_up_premium(df, target_date)
            
            # 合并所有指标
            indicators = {
                'limit_up_count': limit_up_down['limit_up_count'],
                'limit_down_count': limit_up_down['limit_down_count'],
                'limit_up_down_ratio': limit_up_down['ratio'],
                'continuous_limit_up_avg_change': continuous_limit_up['avg_change'],
                'explode_rate': explode_rate['rate'],
                'top_stocks_open_premium': top_stocks_premium['avg_premium'],
                'yesterday_limit_up_open_premium': yesterday_premium['open_premium'],
                'yesterday_limit_up_close_premium': yesterday_premium['close_premium']
            }
            
            # 标准化指标
            normalized_indicators = await self._normalize_indicators(indicators)
            
            # 计算情绪得分（三种权重组合）
            scores = await self._calculate_sentiment_scores(normalized_indicators, self.weight_schemes)
            
            # 计算综合市场情绪评分（三种权重组合的平均值）
            overall_score = round(np.mean(scores), 2) if scores else 0.0
            
            # 计算历史分位数
            percentiles = await self._calculate_percentiles(scores, target_date)
            
            # 计算综合评分的历史分位数
            overall_percentile = await self._calculate_overall_percentile(overall_score, target_date)
            
            # 判断情绪周期（基于综合评分和历史分位数）
            overall_cycle = await self._determine_overall_sentiment_cycle(overall_score, overall_percentile)
            
            # 判断各权重组合的情绪周期
            cycles = await self._determine_sentiment_cycles(scores, percentiles)
            
            # 检测背离（基于综合评分）
            divergence = await self._check_divergence(overall_score, target_date)
            
            # 构建结果
            result = {
                'trade_date': target_date.strftime('%Y-%m-%d'),
                'overall_sentiment': {
                    'score': overall_score,
                    'percentile': overall_percentile,
                    'cycle': overall_cycle,
                    'description': await self._get_sentiment_description(overall_score, overall_percentile, overall_cycle)
                },
                'sentiment_scores': {
                    'scheme_1': {
                        'score': scores[0],
                        'percentile': percentiles[0],
                        'cycle': cycles[0],
                        'name': '均衡型'
                    },
                    'scheme_2': {
                        'score': scores[1],
                        'percentile': percentiles[1],
                        'cycle': cycles[1],
                        'name': '涨停主导型'
                    },
                    'scheme_3': {
                        'score': scores[2],
                        'percentile': percentiles[2],
                        'cycle': cycles[2],
                        'name': '持续性主导型'
                    }
                },
                'indicators': indicators,
                'divergence': divergence
            }
            
            # 转换所有numpy类型为Python原生类型
            result = self._convert_dict_to_python_types(result)
            
            # 保存到数据库
            await self._save_sentiment_score(result)
            
            logger.info(f"市场情绪评分计算完成: {target_date}, 得分: {scores}")
            return result
            
        except Exception as e:
            logger.error(f"计算市场情绪评分失败: {e}", exc_info=True)
            raise
    
    async def _get_latest_trade_date(self) -> date:
        """获取最新交易日"""
        try:
            result = self.db.query(func.max(StockKlineData.trade_date)).filter(
                StockKlineData.period == 'daily',
                ~StockKlineData.stock_code.in_(self.index_codes)
            ).scalar()
            
            if result:
                return result
            else:
                return date.today()
        except Exception as e:
            logger.warning(f"获取最新交易日失败: {e}，使用今天日期")
            return date.today()
    
    async def _get_market_data(self, target_date: date, days_back: int = 5) -> pd.DataFrame:
        """
        从数据库获取市场数据
        
        Args:
            target_date: 目标日期
            days_back: 回溯天数
            
        Returns:
            包含所有股票K线数据的DataFrame
        """
        try:
            start_date = target_date - timedelta(days=days_back)

            # 使用 SQLAlchemy ORM 查询数据
            query = self.db.query(
                StockKlineData.stock_code,
                StockKlineData.trade_date,
                StockKlineData.open_price,
                StockKlineData.close_price,
                StockKlineData.high_price,
                StockKlineData.low_price,
                StockKlineData.volume,
                StockKlineData.turnover
            ).filter(
                StockKlineData.period == 'daily',
                StockKlineData.trade_date >= start_date,
                StockKlineData.trade_date <= target_date,
                ~StockKlineData.stock_code.in_(self.index_codes)
            ).order_by(StockKlineData.stock_code, StockKlineData.trade_date)

            # 转换为DataFrame
            data = []
            for row in query.all():
                data.append({
                    'stock_code': row.stock_code,
                    'trade_date': row.trade_date,
                    'open_price': float(row.open_price) if row.open_price else 0,
                    'close_price': float(row.close_price) if row.close_price else 0,
                    'high_price': float(row.high_price) if row.high_price else 0,
                    'low_price': float(row.low_price) if row.low_price else 0,
                    'volume': int(row.volume) if row.volume else 0,
                    'turnover': float(row.turnover) if row.turnover else 0
                })
            
            df = pd.DataFrame(data)
            
            if not df.empty:
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                df = df.sort_values(['stock_code', 'trade_date'])
            
            logger.info(f"获取市场数据成功: {len(df)}条记录，日期范围: {start_date} 到 {target_date}")
            return df
            
        except Exception as e:
            logger.error(f"获取市场数据失败: {e}", exc_info=True)
            return pd.DataFrame()
    
    async def _calculate_limit_up_down_ratio(self, df: pd.DataFrame, target_date: date) -> Dict[str, Any]:
        """
        计算涨停跌停数及比值
        """
        try:
            # 筛选目标日期的数据
            target_df = df[df['trade_date'] == pd.Timestamp(target_date)].copy()
            
            if target_df.empty:
                return {'limit_up_count': 0, 'limit_down_count': 0, 'ratio': 0.0}
            
            # 按股票分组，计算涨幅
            limit_up_count = 0
            limit_down_count = 0
            
            for stock_code in target_df['stock_code'].unique():
                stock_data = df[df['stock_code'] == stock_code].sort_values('trade_date')
                target_row = stock_data[stock_data['trade_date'] == pd.Timestamp(target_date)]
                
                if target_row.empty:
                    continue
                
                # 获取前一日数据
                prev_row = stock_data[stock_data['trade_date'] < pd.Timestamp(target_date)]
                if prev_row.empty:
                    continue
                
                prev_close = prev_row.iloc[-1]['close_price']
                current_close = target_row.iloc[0]['close_price']
                
                if prev_close <= 0:
                    continue
                
                change_percent = (current_close - prev_close) / prev_close * 100
                
                # 判断涨停（>=9.5%）和跌停（<=-9.5%）
                if change_percent >= 9.5:
                    limit_up_count += 1
                elif change_percent <= -9.5:
                    limit_down_count += 1
            
            # 计算比值
            ratio = limit_up_count / limit_down_count if limit_down_count > 0 else (limit_up_count if limit_up_count > 0 else 0.0)
            
            logger.info(f"涨停数: {limit_up_count}, 跌停数: {limit_down_count}, 比值: {ratio:.4f}")
            
            return {
                'limit_up_count': limit_up_count,
                'limit_down_count': limit_down_count,
                'ratio': ratio
            }
            
        except Exception as e:
            logger.error(f"计算涨停跌停比失败: {e}", exc_info=True)
            return {'limit_up_count': 0, 'limit_down_count': 0, 'ratio': 0.0}
    
    async def _calculate_continuous_limit_up(self, df: pd.DataFrame, target_date: date) -> Dict[str, Any]:
        """
        计算连板股平均涨幅
        """
        try:
            # 找出连续涨停的股票
            continuous_limit_up_stocks = []
            
            for stock_code in df['stock_code'].unique():
                stock_data = df[df['stock_code'] == stock_code].sort_values('trade_date')
                
                # 检查最近几天的涨停情况
                continuous_days = 0
                max_continuous = 0
                
                for i in range(len(stock_data) - 1):
                    current = stock_data.iloc[i]
                    prev = stock_data.iloc[i + 1]
                    
                    if prev['close_price'] <= 0:
                        continue
                    
                    change_percent = (current['close_price'] - prev['close_price']) / prev['close_price'] * 100
                    
                    if change_percent >= 9.5:
                        continuous_days += 1
                        max_continuous = max(max_continuous, continuous_days)
                    else:
                        continuous_days = 0
                
                # 如果连续涨停天数>=2，则认为是连板股
                if max_continuous >= 2:
                    # 计算平均涨幅
                    target_row = stock_data[stock_data['trade_date'] == pd.Timestamp(target_date)]
                    if not target_row.empty:
                        prev_row = stock_data[stock_data['trade_date'] < pd.Timestamp(target_date)]
                        if not prev_row.empty:
                            prev_close = prev_row.iloc[-1]['close_price']
                            current_close = target_row.iloc[0]['close_price']
                            if prev_close > 0:
                                change_percent = (current_close - prev_close) / prev_close * 100
                                continuous_limit_up_stocks.append(change_percent)
            
            # 计算平均涨幅
            avg_change = np.mean(continuous_limit_up_stocks) if continuous_limit_up_stocks else 0.0
            
            logger.info(f"连板股数量: {len(continuous_limit_up_stocks)}, 平均涨幅: {avg_change:.4f}%")
            
            return {
                'stocks': continuous_limit_up_stocks,
                'avg_change': avg_change
            }
            
        except Exception as e:
            logger.error(f"计算连板股平均涨幅失败: {e}", exc_info=True)
            return {'stocks': [], 'avg_change': 0.0}
    
    async def _calculate_explode_rate(self, df: pd.DataFrame, target_date: date) -> Dict[str, Any]:
        """
        计算炸板率
        """
        try:
            # 筛选目标日期的数据
            target_df = df[df['trade_date'] == pd.Timestamp(target_date)].copy()
            
            if target_df.empty:
                return {'exploded_count': 0, 'limit_up_count': 0, 'rate': 0.0}
            
            limit_up_stocks = []
            exploded_stocks = []
            
            for stock_code in target_df['stock_code'].unique():
                stock_data = df[df['stock_code'] == stock_code].sort_values('trade_date')
                target_row = stock_data[stock_data['trade_date'] == pd.Timestamp(target_date)]
                
                if target_row.empty:
                    continue
                
                # 获取前一日数据
                prev_row = stock_data[stock_data['trade_date'] < pd.Timestamp(target_date)]
                if prev_row.empty:
                    continue
                
                prev_close = prev_row.iloc[-1]['close_price']
                current_close = target_row.iloc[0]['close_price']
                current_high = target_row.iloc[0]['high_price']
                
                if prev_close <= 0:
                    continue
                
                change_percent = (current_close - prev_close) / prev_close * 100
                limit_up_price = prev_close * 1.1  # 涨停价
                
                # 判断是否涨停
                if change_percent >= 9.5:
                    limit_up_stocks.append(stock_code)
                    # 判断是否炸板（最高价达到涨停价但收盘价未达到）
                    if current_high >= limit_up_price * 0.99 and current_close < limit_up_price * 0.99:
                        exploded_stocks.append(stock_code)
            
            # 计算炸板率
            rate = len(exploded_stocks) / len(limit_up_stocks) if limit_up_stocks else 0.0
            
            logger.info(f"涨停数: {len(limit_up_stocks)}, 炸板数: {len(exploded_stocks)}, 炸板率: {rate:.4f}")
            
            return {
                'exploded_count': len(exploded_stocks),
                'limit_up_count': len(limit_up_stocks),
                'rate': rate
            }
            
        except Exception as e:
            logger.error(f"计算炸板率失败: {e}", exc_info=True)
            return {'exploded_count': 0, 'limit_up_count': 0, 'rate': 0.0}
    
    async def _calculate_top_stocks_premium(self, df: pd.DataFrame, target_date: date) -> Dict[str, Any]:
        """
        计算高标股次日开盘溢价率
        """
        try:
            # 找出涨幅最大的前20只股票
            target_df = df[df['trade_date'] == pd.Timestamp(target_date)].copy()
            
            if target_df.empty:
                return {'stocks': [], 'avg_premium': 0.0}
            
            stock_changes = []
            
            for stock_code in target_df['stock_code'].unique():
                stock_data = df[df['stock_code'] == stock_code].sort_values('trade_date')
                target_row = stock_data[stock_data['trade_date'] == pd.Timestamp(target_date)]
                
                if target_row.empty:
                    continue
                
                # 获取前一日数据
                prev_row = stock_data[stock_data['trade_date'] < pd.Timestamp(target_date)]
                if prev_row.empty:
                    continue
                
                prev_close = prev_row.iloc[-1]['close_price']
                current_open = target_row.iloc[0]['open_price']
                current_close = target_row.iloc[0]['close_price']
                
                if prev_close <= 0:
                    continue
                
                change_percent = (current_close - prev_close) / prev_close * 100
                open_premium = (current_open - prev_close) / prev_close * 100
                
                stock_changes.append({
                    'stock_code': stock_code,
                    'change_percent': change_percent,
                    'open_premium': open_premium
                })
            
            # 按涨幅排序，取前20只
            stock_changes.sort(key=lambda x: x['change_percent'], reverse=True)
            top_stocks = stock_changes[:20]
            
            # 计算平均开盘溢价
            avg_premium = np.mean([s['open_premium'] for s in top_stocks]) if top_stocks else 0.0
            
            logger.info(f"高标股数量: {len(top_stocks)}, 平均开盘溢价: {avg_premium:.4f}%")
            
            return {
                'stocks': top_stocks,
                'avg_premium': avg_premium
            }
            
        except Exception as e:
            logger.error(f"计算高标股溢价失败: {e}", exc_info=True)
            return {'stocks': [], 'avg_premium': 0.0}
    
    async def _calculate_yesterday_limit_up_premium(self, df: pd.DataFrame, target_date: date) -> Dict[str, Any]:
        """
        计算昨日涨停今日溢价
        """
        try:
            yesterday_date = target_date - timedelta(days=1)
            
            # 找出昨日涨停的股票
            yesterday_limit_up_stocks = []
            
            for stock_code in df['stock_code'].unique():
                stock_data = df[df['stock_code'] == stock_code].sort_values('trade_date')
                
                # 检查昨日是否涨停
                yesterday_row = stock_data[stock_data['trade_date'] == pd.Timestamp(yesterday_date)]
                if yesterday_row.empty:
                    continue
                
                # 获取前一日数据
                prev_yesterday_row = stock_data[stock_data['trade_date'] < pd.Timestamp(yesterday_date)]
                if prev_yesterday_row.empty:
                    continue
                
                prev_close = prev_yesterday_row.iloc[-1]['close_price']
                yesterday_close = yesterday_row.iloc[0]['close_price']
                
                if prev_close <= 0:
                    continue
                
                change_percent = (yesterday_close - prev_close) / prev_close * 100
                
                # 如果昨日涨停，记录股票代码
                if change_percent >= 9.5:
                    yesterday_limit_up_stocks.append(stock_code)
            
            if not yesterday_limit_up_stocks:
                return {'open_premium': 0.0, 'close_premium': 0.0}
            
            # 计算这些股票今日的开盘和收盘溢价
            open_premiums = []
            close_premiums = []
            
            for stock_code in yesterday_limit_up_stocks:
                stock_data = df[df['stock_code'] == stock_code].sort_values('trade_date')
                today_row = stock_data[stock_data['trade_date'] == pd.Timestamp(target_date)]
                yesterday_row = stock_data[stock_data['trade_date'] == pd.Timestamp(yesterday_date)]
                
                if today_row.empty or yesterday_row.empty:
                    continue
                
                yesterday_close = yesterday_row.iloc[0]['close_price']
                today_open = today_row.iloc[0]['open_price']
                today_close = today_row.iloc[0]['close_price']
                
                if yesterday_close <= 0:
                    continue
                
                open_premium = (today_open - yesterday_close) / yesterday_close * 100
                close_premium = (today_close - yesterday_close) / yesterday_close * 100
                
                open_premiums.append(open_premium)
                close_premiums.append(close_premium)
            
            # 计算平均溢价
            avg_open_premium = np.mean(open_premiums) if open_premiums else 0.0
            avg_close_premium = np.mean(close_premiums) if close_premiums else 0.0
            
            logger.info(f"昨日涨停股票数: {len(yesterday_limit_up_stocks)}, 今日开盘溢价: {avg_open_premium:.4f}%, 收盘溢价: {avg_close_premium:.4f}%")
            
            return {
                'open_premium': avg_open_premium,
                'close_premium': avg_close_premium
            }
            
        except Exception as e:
            logger.error(f"计算昨日涨停溢价失败: {e}", exc_info=True)
            return {'open_premium': 0.0, 'close_premium': 0.0}
    
    async def _normalize_indicators(self, indicators: Dict[str, Any]) -> Dict[str, float]:
        """
        标准化各项指标到0-100分
        """
        try:
            normalized = {}
            
            # 涨停跌停比：使用对数标准化，范围0-100
            ratio = indicators.get('limit_up_down_ratio', 0.0)
            if ratio > 0:
                # 使用log10标准化，假设最大值为100
                normalized['limit_up_down_ratio'] = min(100, np.log10(ratio + 1) * 20)
            else:
                normalized['limit_up_down_ratio'] = 0.0
            
            # 连板股平均涨幅：直接映射，假设最大涨幅为20%
            avg_change = indicators.get('continuous_limit_up_avg_change', 0.0)
            normalized['continuous_limit_up_avg_change'] = min(100, max(0, (avg_change / 20) * 100))
            
            # 炸板率：反向指标，炸板率越低越好，所以用(1-rate)*100
            explode_rate = indicators.get('explode_rate', 0.0)
            normalized['explode_rate'] = (1 - explode_rate) * 100
            
            # 高标股开盘溢价：直接映射，假设最大溢价为10%
            top_premium = indicators.get('top_stocks_open_premium', 0.0)
            normalized['top_stocks_open_premium'] = min(100, max(0, (top_premium / 10) * 100))
            
            # 昨日涨停溢价：使用收盘溢价，直接映射
            yesterday_premium = indicators.get('yesterday_limit_up_close_premium', 0.0)
            normalized['yesterday_limit_up_premium'] = min(100, max(0, (yesterday_premium / 10) * 100))
            
            logger.debug(f"标准化指标: {normalized}")
            return normalized
            
        except Exception as e:
            logger.error(f"标准化指标失败: {e}", exc_info=True)
            return {
                'limit_up_down_ratio': 0.0,
                'continuous_limit_up_avg_change': 0.0,
                'explode_rate': 0.0,
                'top_stocks_open_premium': 0.0,
                'yesterday_limit_up_premium': 0.0
            }
    
    async def _calculate_sentiment_scores(self, normalized_indicators: Dict[str, float], weight_schemes: List[Dict[str, Any]]) -> List[float]:
        """
        根据权重组合计算情绪得分
        """
        try:
            scores = []
            
            for scheme in weight_schemes:
                weights = scheme['weights']
                score = (
                    normalized_indicators.get('limit_up_down_ratio', 0.0) * weights.get('limit_up_down_ratio', 0.0) +
                    normalized_indicators.get('continuous_limit_up_avg_change', 0.0) * weights.get('continuous_limit_up_avg_change', 0.0) +
                    normalized_indicators.get('explode_rate', 0.0) * weights.get('explode_rate', 0.0) +
                    normalized_indicators.get('top_stocks_open_premium', 0.0) * weights.get('top_stocks_open_premium', 0.0) +
                    normalized_indicators.get('yesterday_limit_up_premium', 0.0) * weights.get('yesterday_limit_up_premium', 0.0)
                )
                scores.append(round(score, 2))
            
            return scores
            
        except Exception as e:
            logger.error(f"计算情绪得分失败: {e}", exc_info=True)
            return [0.0, 0.0, 0.0]
    
    async def _calculate_percentiles(self, scores: List[float], target_date: date) -> List[float]:
        """
        计算历史分位数
        """
        try:
            # 查询历史得分（最近30天）
            start_date = target_date - timedelta(days=30)
            
            history_scores = self.db.query(
                MarketSentimentScore.sentiment_score_1,
                MarketSentimentScore.sentiment_score_2,
                MarketSentimentScore.sentiment_score_3
            ).filter(
                MarketSentimentScore.trade_date >= start_date,
                MarketSentimentScore.trade_date < target_date
            ).all()
            
            if not history_scores:
                # 如果没有历史数据，返回50分位数（中位数）
                return [50.0, 50.0, 50.0]
            
            # 提取各组合的历史得分
            scheme_1_scores = [float(s[0]) for s in history_scores if s[0] is not None]
            scheme_2_scores = [float(s[1]) for s in history_scores if s[1] is not None]
            scheme_3_scores = [float(s[2]) for s in history_scores if s[2] is not None]
            
            # 计算分位数
            percentiles = []
            for i, score in enumerate(scores):
                if i == 0:
                    hist_scores = scheme_1_scores
                elif i == 1:
                    hist_scores = scheme_2_scores
                else:
                    hist_scores = scheme_3_scores
                
                if hist_scores:
                    percentile = (sum(1 for s in hist_scores if s < score) / len(hist_scores)) * 100
                    percentiles.append(round(percentile, 2))
                else:
                    percentiles.append(50.0)
            
            return percentiles
            
        except Exception as e:
            logger.error(f"计算历史分位数失败: {e}", exc_info=True)
            return [50.0, 50.0, 50.0]
    
    async def _determine_sentiment_cycles(self, scores: List[float], percentiles: List[float]) -> List[str]:
        """
        判断情绪周期阶段（各权重组合）
        """
        try:
            cycles = []
            
            for score, percentile in zip(scores, percentiles):
                # 根据得分和分位数判断周期（更严格的判断标准）
                # 优先考虑得分，分位数作为辅助判断
                if score < 20:
                    cycles.append('冰点')
                elif score < 40:
                    cycles.append('复苏')
                elif score < 70:
                    cycles.append('高潮')
                else:
                    cycles.append('退潮')
            
            return cycles
            
        except Exception as e:
            logger.error(f"判断情绪周期失败: {e}", exc_info=True)
            return ['复苏', '复苏', '复苏']
    
    async def _determine_overall_sentiment_cycle(self, score: float, percentile: float) -> str:
        """
        判断综合市场情绪周期阶段
        
        Args:
            score: 综合情绪得分
            percentile: 历史分位数
            
        Returns:
            情绪周期：冰点、复苏、高潮、退潮
        """
        try:
            # 根据得分和历史分位数综合判断
            # 冰点：得分<25 或 (得分<30 且 分位数<25)
            if score < 25 or (score < 30 and percentile < 25):
                return '冰点'
            # 复苏：25<=得分<50
            elif score < 50:
                return '复苏'
            # 高潮：50<=得分<75
            elif score < 75:
                return '高潮'
            # 退潮：得分>=75
            else:
                return '退潮'
            
        except Exception as e:
            logger.error(f"判断综合情绪周期失败: {e}", exc_info=True)
            return '复苏'
    
    async def _calculate_overall_percentile(self, overall_score: float, target_date: date) -> float:
        """
        计算综合评分的历史分位数
        """
        try:
            # 查询历史综合得分（最近30天）
            start_date = target_date - timedelta(days=30)
            
            history_scores = self.db.query(
                MarketSentimentScore.sentiment_score_1,
                MarketSentimentScore.sentiment_score_2,
                MarketSentimentScore.sentiment_score_3
            ).filter(
                MarketSentimentScore.trade_date >= start_date,
                MarketSentimentScore.trade_date < target_date
            ).all()
            
            if not history_scores:
                return 50.0
            
            # 计算历史综合得分（三种权重组合的平均值）
            historical_overall_scores = []
            for s1, s2, s3 in history_scores:
                if s1 is not None and s2 is not None and s3 is not None:
                    avg_score = (float(s1) + float(s2) + float(s3)) / 3
                    historical_overall_scores.append(avg_score)
            
            if not historical_overall_scores:
                return 50.0
            
            # 计算分位数
            percentile = (sum(1 for s in historical_overall_scores if s < overall_score) / 
                         len(historical_overall_scores)) * 100
            return round(percentile, 2)
            
        except Exception as e:
            logger.error(f"计算综合评分历史分位数失败: {e}", exc_info=True)
            return 50.0
    
    async def _get_sentiment_description(self, score: float, percentile: float, cycle: str) -> str:
        """
        获取市场情绪描述
        
        Args:
            score: 综合情绪得分
            percentile: 历史分位数
            cycle: 情绪周期
            
        Returns:
            情绪描述文本
        """
        try:
            descriptions = {
                '冰点': f'市场情绪处于冰点期，得分{score:.2f}分，处于历史{percentile:.1f}%分位。市场情绪极度低迷，投资者风险偏好极低，建议保持谨慎，关注反弹机会。',
                '复苏': f'市场情绪处于复苏期，得分{score:.2f}分，处于历史{percentile:.1f}%分位。市场情绪逐步回暖，投资者风险偏好提升，可适当关注市场机会。',
                '高潮': f'市场情绪处于高潮期，得分{score:.2f}分，处于历史{percentile:.1f}%分位。市场情绪高涨，投资者风险偏好较高，需注意回调风险。',
                '退潮': f'市场情绪处于退潮期，得分{score:.2f}分，处于历史{percentile:.1f}%分位。市场情绪过热，投资者风险偏好极高，存在较大回调风险，建议谨慎操作。'
            }
            
            return descriptions.get(cycle, f'市场情绪得分{score:.2f}分，处于历史{percentile:.1f}%分位。')
            
        except Exception as e:
            logger.error(f"获取情绪描述失败: {e}", exc_info=True)
            return f'市场情绪得分{score:.2f}分。'
    
    async def _check_divergence(self, sentiment_score: float, target_date: date) -> Dict[str, Any]:
        """
        检测情绪与指数背离
        
        Args:
            sentiment_score: 综合情绪得分
            target_date: 目标日期
            
        Returns:
            背离检测结果
        """
        try:
            # 获取上证指数数据
            index_code = '1A0001'  # 上证指数
            
            # 查询指数数据
            index_data = self.db.query(StockKlineData).filter(
                StockKlineData.stock_code == index_code,
                StockKlineData.period == 'daily',
                StockKlineData.trade_date == target_date
            ).first()
            
            if not index_data:
                return {
                    'has_divergence': False,
                    'index_change_percent': 0.0,
                    'warning_message': '',
                    'risk_level': 'none'
                }
            
            # 获取前一日指数数据
            prev_index_data = self.db.query(StockKlineData).filter(
                StockKlineData.stock_code == index_code,
                StockKlineData.period == 'daily',
                StockKlineData.trade_date < target_date
            ).order_by(desc(StockKlineData.trade_date)).first()
            
            if not prev_index_data or not prev_index_data.close_price:
                return {
                    'has_divergence': False,
                    'index_change_percent': 0.0,
                    'warning_message': '',
                    'risk_level': 'none'
                }
            
            # 计算指数涨跌幅
            index_change = ((float(index_data.close_price) - float(prev_index_data.close_price)) / 
                          float(prev_index_data.close_price)) * 100
            
            # 判断背离：情绪高涨（>60分）但指数下跌（<0%）
            has_divergence = sentiment_score > 60 and index_change < 0
            
            warning_message = ''
            risk_level = 'none'
            
            if has_divergence:
                # 根据背离程度判断风险等级
                if sentiment_score > 75 and index_change < -1:
                    risk_level = 'high'
                    warning_message = f'⚠️ 高风险背离：市场情绪极度高涨({sentiment_score:.2f}分)，但指数大幅下跌({index_change:.2f}%)，存在较大回调风险，建议谨慎操作！'
                elif sentiment_score > 70 and index_change < -0.5:
                    risk_level = 'medium'
                    warning_message = f'⚠️ 中等风险背离：市场情绪高涨({sentiment_score:.2f}分)，但指数下跌({index_change:.2f}%)，存在背离风险，建议关注市场变化。'
                else:
                    risk_level = 'low'
                    warning_message = f'⚠️ 轻微背离：市场情绪较高({sentiment_score:.2f}分)，但指数小幅下跌({index_change:.2f}%)，需关注市场走势。'
            
            return {
                'has_divergence': has_divergence,
                'index_change_percent': round(index_change, 4),
                'warning_message': warning_message,
                'risk_level': risk_level
            }
            
        except Exception as e:
            logger.error(f"检测背离失败: {e}", exc_info=True)
            return {
                'has_divergence': False,
                'index_change_percent': 0.0,
                'warning_message': '',
                'risk_level': 'none'
            }
    
    def _convert_to_python_type(self, value):
        """将numpy类型转换为Python原生类型"""
        if value is None:
            return None
        # 处理numpy数值类型
        if isinstance(value, np.integer):
            return int(value)
        if isinstance(value, np.floating):
            return float(value)
        if isinstance(value, np.bool_):
            return bool(value)
        if isinstance(value, np.ndarray):
            return value.tolist()
        # 处理numpy标量类型
        if hasattr(value, 'item'):
            return value.item()
        return value
    
    def _convert_dict_to_python_types(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """递归转换字典中的所有numpy类型"""
        result = {}
        for key, value in data.items():
            if isinstance(value, dict):
                result[key] = self._convert_dict_to_python_types(value)
            elif isinstance(value, list):
                result[key] = [self._convert_to_python_type(item) for item in value]
            else:
                result[key] = self._convert_to_python_type(value)
        return result
    
    async def _save_sentiment_score(self, result: Dict[str, Any]) -> None:
        """
        保存情绪得分到数据库
        """
        try:
            trade_date = datetime.strptime(result['trade_date'], '%Y-%m-%d').date()
            
            # 检查是否已存在
            existing = self.db.query(MarketSentimentScore).filter(
                MarketSentimentScore.trade_date == trade_date
            ).first()
            
            sentiment_scores = result['sentiment_scores']
            indicators = result['indicators']
            divergence = result['divergence']
            
            # 转换所有numpy类型为Python原生类型
            data = {
                'trade_date': trade_date,
                'sentiment_score_1': self._convert_to_python_type(sentiment_scores['scheme_1']['score']),
                'sentiment_score_2': self._convert_to_python_type(sentiment_scores['scheme_2']['score']),
                'sentiment_score_3': self._convert_to_python_type(sentiment_scores['scheme_3']['score']),
                'limit_up_count': int(indicators['limit_up_count']),
                'limit_down_count': int(indicators['limit_down_count']),
                'limit_up_down_ratio': self._convert_to_python_type(indicators.get('limit_up_down_ratio')),
                'continuous_limit_up_avg_change': self._convert_to_python_type(indicators.get('continuous_limit_up_avg_change')),
                'explode_rate': self._convert_to_python_type(indicators.get('explode_rate')),
                'top_stocks_open_premium': self._convert_to_python_type(indicators.get('top_stocks_open_premium')),
                'yesterday_limit_up_open_premium': self._convert_to_python_type(indicators.get('yesterday_limit_up_open_premium')),
                'yesterday_limit_up_close_premium': self._convert_to_python_type(indicators.get('yesterday_limit_up_close_premium')),
                'sentiment_percentile_1': self._convert_to_python_type(sentiment_scores['scheme_1']['percentile']),
                'sentiment_percentile_2': self._convert_to_python_type(sentiment_scores['scheme_2']['percentile']),
                'sentiment_percentile_3': self._convert_to_python_type(sentiment_scores['scheme_3']['percentile']),
                'sentiment_cycle_1': sentiment_scores['scheme_1']['cycle'],
                'sentiment_cycle_2': sentiment_scores['scheme_2']['cycle'],
                'sentiment_cycle_3': sentiment_scores['scheme_3']['cycle'],
                'index_change_percent': self._convert_to_python_type(divergence.get('index_change_percent')),
                'divergence_warning': bool(divergence.get('has_divergence', False))
            }
            
            if existing:
                # 更新
                for key, value in data.items():
                    setattr(existing, key, value)
                self.db.commit()
                logger.info(f"更新市场情绪得分: {trade_date}")
            else:
                # 插入
                new_record = MarketSentimentScore(**data)
                self.db.add(new_record)
                self.db.commit()
                logger.info(f"保存市场情绪得分: {trade_date}")
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"保存情绪得分失败: {e}", exc_info=True)
            raise
    
    async def _get_cached_result(self, target_date: date) -> Optional[Dict[str, Any]]:
        """
        从缓存获取结果（暂时从数据库获取，后续可加入Redis缓存）
        """
        try:
            # 查询数据库中的记录
            record = self.db.query(MarketSentimentScore).filter(
                MarketSentimentScore.trade_date == target_date
            ).first()
            
            if not record:
                return None
            
            # 计算综合评分（三种权重组合的平均值）
            overall_score = (float(record.sentiment_score_1) + 
                           float(record.sentiment_score_2) + 
                           float(record.sentiment_score_3)) / 3
            
            # 计算综合评分的历史分位数
            overall_percentile = await self._calculate_overall_percentile(overall_score, target_date)
            
            # 判断综合情绪周期
            overall_cycle = await self._determine_overall_sentiment_cycle(overall_score, overall_percentile)
            
            # 获取情绪描述
            description = await self._get_sentiment_description(overall_score, overall_percentile, overall_cycle)
            
            # 检测背离
            divergence = await self._check_divergence(overall_score, target_date)
            
            # 转换为字典格式
            return {
                'trade_date': record.trade_date.strftime('%Y-%m-%d'),
                'overall_sentiment': {
                    'score': round(overall_score, 2),
                    'percentile': overall_percentile,
                    'cycle': overall_cycle,
                    'description': description
                },
                'sentiment_scores': {
                    'scheme_1': {
                        'score': float(record.sentiment_score_1),
                        'percentile': float(record.sentiment_percentile_1) if record.sentiment_percentile_1 else 50.0,
                        'cycle': record.sentiment_cycle_1 or '复苏',
                        'name': '均衡型'
                    },
                    'scheme_2': {
                        'score': float(record.sentiment_score_2),
                        'percentile': float(record.sentiment_percentile_2) if record.sentiment_percentile_2 else 50.0,
                        'cycle': record.sentiment_cycle_2 or '复苏',
                        'name': '涨停主导型'
                    },
                    'scheme_3': {
                        'score': float(record.sentiment_score_3),
                        'percentile': float(record.sentiment_percentile_3) if record.sentiment_percentile_3 else 50.0,
                        'cycle': record.sentiment_cycle_3 or '复苏',
                        'name': '持续性主导型'
                    }
                },
                'indicators': {
                    'limit_up_count': record.limit_up_count,
                    'limit_down_count': record.limit_down_count,
                    'limit_up_down_ratio': float(record.limit_up_down_ratio) if record.limit_up_down_ratio else 0.0,
                    'continuous_limit_up_avg_change': float(record.continuous_limit_up_avg_change) if record.continuous_limit_up_avg_change else 0.0,
                    'explode_rate': float(record.explode_rate) if record.explode_rate else 0.0,
                    'top_stocks_open_premium': float(record.top_stocks_open_premium) if record.top_stocks_open_premium else 0.0,
                    'yesterday_limit_up_open_premium': float(record.yesterday_limit_up_open_premium) if record.yesterday_limit_up_open_premium else 0.0,
                    'yesterday_limit_up_close_premium': float(record.yesterday_limit_up_close_premium) if record.yesterday_limit_up_close_premium else 0.0
                },
                'divergence': divergence
            }
            
        except Exception as e:
            logger.error(f"获取缓存结果失败: {e}", exc_info=True)
            return None

