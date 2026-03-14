/**
 * MACD历史回测验证器
 * ==================
 * 
 * 功能特性：
 * - MACD信号回测
 * - 性能指标计算
 * - 成功率统计
 * - 风险评估
 * - 回测报告生成
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-01-14
 */

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from enum import Enum

from ..core.database import get_db
from ..models.ai_macd_signals import AIMACDSignal
from ..models.macd_backtest_results import MACDBacktestResult

logger = logging.getLogger(__name__)

class BacktestPeriod(Enum):
    """回测周期枚举"""
    ONE_MONTH = "1m"
    THREE_MONTHS = "3m"
    SIX_MONTHS = "6m"
    ONE_YEAR = "1y"
    TWO_YEARS = "2y"
    FIVE_YEARS = "5y"

@dataclass
class BacktestSignal:
    """回测信号"""
    timestamp: datetime
    signal_type: str
    position: str  # bullish, bearish
    entry_price: float
    exit_price: Optional[float] = None
    exit_timestamp: Optional[datetime] = None
    profit_loss: Optional[float] = None
    profit_loss_percent: Optional[float] = None
    holding_period: Optional[int] = None  # 持有天数
    outcome: Optional[str] = None  # profitable, loss, breakeven

@dataclass
class PerformanceMetrics:
    """性能指标"""
    total_signals: int
    profitable_signals: int
    loss_signals: int
    breakeven_signals: int
    success_rate: float
    total_return: float
    average_return: float
    max_profit: float
    max_loss: float
    profit_factor: float
    sharpe_ratio: float
    max_drawdown: float
    average_holding_period: float
    win_rate: float
    loss_rate: float

@dataclass
class BacktestResult:
    """回测结果"""
    stock_code: str
    period: str
    start_date: datetime
    end_date: datetime
    signals: List[BacktestSignal]
    performance_metrics: PerformanceMetrics
    risk_metrics: Dict[str, float]
    summary: str
    recommendations: List[str]
    created_at: datetime

class HistoricalBacktester:
    """历史回测验证器"""
    
    def __init__(self):
        self.backtest_cache = {}  # 回测结果缓存
        logger.info("历史回测验证器初始化完成")
    
    async def backtest_macd_signals(
        self, 
        stock_code: str, 
        period: str = "1y",
        macd_params: Optional[Dict[str, int]] = None
    ) -> BacktestResult:
        """回测MACD信号"""
        try:
            logger.info(f"开始回测MACD信号: {stock_code}, 周期: {period}")
            
            # 1. 获取历史数据
            historical_data = await self._get_historical_data(stock_code, period)
            
            if len(historical_data) < 50:
                raise ValueError(f"历史数据不足，无法进行回测: {len(historical_data)} 条")
            
            # 2. 计算MACD指标
            macd_data = await self._calculate_macd_data(historical_data, macd_params)
            
            # 3. 检测信号
            signals = self._detect_backtest_signals(macd_data, historical_data)
            
            # 4. 模拟交易
            backtest_signals = await self._simulate_trading(signals, historical_data)
            
            # 5. 计算性能指标
            performance_metrics = self._calculate_performance_metrics(backtest_signals)
            
            # 6. 计算风险指标
            risk_metrics = self._calculate_risk_metrics(backtest_signals)
            
            # 7. 生成回测报告
            summary = self._generate_backtest_summary(performance_metrics, risk_metrics)
            recommendations = self._generate_recommendations(performance_metrics, risk_metrics)
            
            result = BacktestResult(
                stock_code=stock_code,
                period=period,
                start_date=datetime.fromisoformat(historical_data[0]['trade_date']),
                end_date=datetime.fromisoformat(historical_data[-1]['trade_date']),
                signals=backtest_signals,
                performance_metrics=performance_metrics,
                risk_metrics=risk_metrics,
                summary=summary,
                recommendations=recommendations,
                created_at=datetime.now()
            )
            
            # 8. 缓存结果
            cache_key = f"{stock_code}_{period}"
            self.backtest_cache[cache_key] = result
            
            logger.info(f"MACD信号回测完成: {stock_code}, 成功率: {performance_metrics.success_rate:.2%}")
            return result
            
        except Exception as e:
            logger.error(f"回测MACD信号失败: {e}")
            raise
    
    async def _get_historical_data(self, stock_code: str, period: str) -> List[Dict[str, Any]]:
        """获取历史数据"""
        try:
            # 根据周期确定数据量
            period_days = {
                "1m": 30,
                "3m": 90,
                "6m": 180,
                "1y": 365,
                "2y": 730,
                "5y": 1825
            }
            
            days = period_days.get(period, 365)
            
            # 调用K线数据服务
            from ..services.kline_service import klineService
            response = await klineService.getKlineDataByCode(
                stock_code, 'daily', days, False
            )
            
            if response.success and response.data:
                return response.data.data
            else:
                logger.warning(f"获取历史数据失败: {stock_code}")
                return []
                
        except Exception as e:
            logger.error(f"获取历史数据异常: {e}")
            return []
    
    async def _calculate_macd_data(
        self, 
        historical_data: List[Dict[str, Any]], 
        macd_params: Optional[Dict[str, int]] = None
    ) -> Dict[str, Any]:
        """计算MACD数据"""
        try:
            if not macd_params:
                macd_params = {'fast': 12, 'slow': 26, 'signal': 9}
            
            close_prices = [float(item['close_price']) for item in historical_data]
            
            # 计算EMA
            def calculate_ema(prices, period):
                ema = np.zeros_like(prices)
                alpha = 2 / (period + 1)
                
                if len(prices) >= period:
                    ema[period-1] = np.mean(prices[:period])
                    for i in range(period, len(prices)):
                        ema[i] = alpha * prices[i] + (1 - alpha) * ema[i-1]
                
                return ema
            
            # 计算MACD
            ema_fast = calculate_ema(close_prices, macd_params['fast'])
            ema_slow = calculate_ema(close_prices, macd_params['slow'])
            dif = ema_fast - ema_slow
            dea = calculate_ema(dif, macd_params['signal'])
            histogram = (dif - dea) * 2
            
            return {
                'dif': dif.tolist(),
                'dea': dea.tolist(),
                'histogram': histogram.tolist(),
                'params': macd_params,
                'dates': [item['trade_date'] for item in historical_data],
                'prices': close_prices
            }
            
        except Exception as e:
            logger.error(f"计算MACD数据失败: {e}")
            raise
    
    def _detect_backtest_signals(
        self, 
        macd_data: Dict[str, Any], 
        historical_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """检测回测信号"""
        try:
            signals = []
            
            dif = macd_data['dif']
            dea = macd_data['dea']
            dates = macd_data['dates']
            prices = macd_data['prices']
            
            if len(dif) < 2:
                return signals
            
            # 检测金叉和死叉
            for i in range(1, len(dif)):
                # 金叉
                if dif[i] > dea[i] and dif[i-1] <= dea[i-1]:
                    signals.append({
                        'timestamp': datetime.fromisoformat(dates[i]),
                        'type': 'golden_cross',
                        'position': 'bullish',
                        'index': i,
                        'price': prices[i],
                        'dif_value': dif[i],
                        'dea_value': dea[i]
                    })
                
                # 死叉
                elif dif[i] < dea[i] and dif[i-1] >= dea[i-1]:
                    signals.append({
                        'timestamp': datetime.fromisoformat(dates[i]),
                        'type': 'death_cross',
                        'position': 'bearish',
                        'index': i,
                        'price': prices[i],
                        'dif_value': dif[i],
                        'dea_value': dea[i]
                    })
            
            logger.info(f"检测到 {len(signals)} 个回测信号")
            return signals
            
        except Exception as e:
            logger.error(f"检测回测信号失败: {e}")
            return []
    
    async def _simulate_trading(
        self, 
        signals: List[Dict[str, Any]], 
        historical_data: List[Dict[str, Any]]
    ) -> List[BacktestSignal]:
        """模拟交易"""
        try:
            backtest_signals = []
            
            for signal in signals:
                try:
                    # 创建回测信号
                    backtest_signal = BacktestSignal(
                        timestamp=signal['timestamp'],
                        signal_type=signal['type'],
                        position=signal['position'],
                        entry_price=signal['price']
                    )
                    
                    # 寻找退出点
                    exit_info = self._find_exit_point(signal, historical_data)
                    
                    if exit_info:
                        backtest_signal.exit_price = exit_info['exit_price']
                        backtest_signal.exit_timestamp = exit_info['exit_timestamp']
                        backtest_signal.holding_period = exit_info['holding_period']
                        
                        # 计算盈亏
                        if signal['position'] == 'bullish':
                            profit_loss = exit_info['exit_price'] - signal['price']
                        else:
                            profit_loss = signal['price'] - exit_info['exit_price']
                        
                        backtest_signal.profit_loss = profit_loss
                        backtest_signal.profit_loss_percent = (profit_loss / signal['price']) * 100
                        
                        # 确定结果
                        if profit_loss > 0.01:  # 考虑交易成本
                            backtest_signal.outcome = 'profitable'
                        elif profit_loss < -0.01:
                            backtest_signal.outcome = 'loss'
                        else:
                            backtest_signal.outcome = 'breakeven'
                    
                    backtest_signals.append(backtest_signal)
                    
                except Exception as e:
                    logger.warning(f"处理信号失败: {signal}, {e}")
                    continue
            
            logger.info(f"模拟交易完成，处理了 {len(backtest_signals)} 个信号")
            return backtest_signals
            
        except Exception as e:
            logger.error(f"模拟交易失败: {e}")
            return []
    
    def _find_exit_point(
        self, 
        signal: Dict[str, Any], 
        historical_data: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """寻找退出点"""
        try:
            signal_index = signal['index']
            signal_position = signal['position']
            
            # 限制最大持有期（30天）
            max_holding_days = 30
            max_index = min(len(historical_data), signal_index + max_holding_days)
            
            # 寻找退出信号
            for i in range(signal_index + 1, max_index):
                current_price = float(historical_data[i]['close_price'])
                current_date = datetime.fromisoformat(historical_data[i]['trade_date'])
                
                # 计算持有天数
                holding_period = (current_date - signal['timestamp']).days
                
                # 根据信号类型寻找退出点
                if signal_position == 'bullish':
                    # 看涨信号：寻找死叉或止损
                    if self._check_death_cross_at_index(i, historical_data):
                        return {
                            'exit_price': current_price,
                            'exit_timestamp': current_date,
                            'holding_period': holding_period
                        }
                    
                    # 止损：价格下跌超过5%
                    if current_price < signal['price'] * 0.95:
                        return {
                            'exit_price': current_price,
                            'exit_timestamp': current_date,
                            'holding_period': holding_period
                        }
                    
                    # 止盈：价格上涨超过10%
                    if current_price > signal['price'] * 1.10:
                        return {
                            'exit_price': current_price,
                            'exit_timestamp': current_date,
                            'holding_period': holding_period
                        }
                
                elif signal_position == 'bearish':
                    # 看跌信号：寻找金叉或止损
                    if self._check_golden_cross_at_index(i, historical_data):
                        return {
                            'exit_price': current_price,
                            'exit_timestamp': current_date,
                            'holding_period': holding_period
                        }
                    
                    # 止损：价格上涨超过5%
                    if current_price > signal['price'] * 1.05:
                        return {
                            'exit_price': current_price,
                            'exit_timestamp': current_date,
                            'holding_period': holding_period
                        }
                    
                    # 止盈：价格下跌超过10%
                    if current_price < signal['price'] * 0.90:
                        return {
                            'exit_price': current_price,
                            'exit_timestamp': current_date,
                            'holding_period': holding_period
                        }
            
            # 如果没有找到退出点，使用最大持有期
            if max_index < len(historical_data):
                final_price = float(historical_data[max_index - 1]['close_price'])
                final_date = datetime.fromisoformat(historical_data[max_index - 1]['trade_date'])
                holding_period = (final_date - signal['timestamp']).days
                
                return {
                    'exit_price': final_price,
                    'exit_timestamp': final_date,
                    'holding_period': holding_period
                }
            
            return None
            
        except Exception as e:
            logger.error(f"寻找退出点失败: {e}")
            return None
    
    def _check_golden_cross_at_index(self, index: int, historical_data: List[Dict[str, Any]]) -> bool:
        """检查指定位置是否有金叉"""
        try:
            if index < 1 or index >= len(historical_data):
                return False
            
            # 这里需要重新计算MACD来检测金叉
            # 简化实现：检查价格趋势
            current_price = float(historical_data[index]['close_price'])
            prev_price = float(historical_data[index - 1]['close_price'])
            
            return current_price > prev_price * 1.02  # 价格上涨超过2%
            
        except Exception as e:
            logger.error(f"检查金叉失败: {e}")
            return False
    
    def _check_death_cross_at_index(self, index: int, historical_data: List[Dict[str, Any]]) -> bool:
        """检查指定位置是否有死叉"""
        try:
            if index < 1 or index >= len(historical_data):
                return False
            
            # 简化实现：检查价格趋势
            current_price = float(historical_data[index]['close_price'])
            prev_price = float(historical_data[index - 1]['close_price'])
            
            return current_price < prev_price * 0.98  # 价格下跌超过2%
            
        except Exception as e:
            logger.error(f"检查死叉失败: {e}")
            return False
    
    def _calculate_performance_metrics(self, signals: List[BacktestSignal]) -> PerformanceMetrics:
        """计算性能指标"""
        try:
            if not signals:
                return PerformanceMetrics(
                    total_signals=0, profitable_signals=0, loss_signals=0, breakeven_signals=0,
                    success_rate=0, total_return=0, average_return=0, max_profit=0, max_loss=0,
                    profit_factor=0, sharpe_ratio=0, max_drawdown=0, average_holding_period=0,
                    win_rate=0, loss_rate=0
                )
            
            # 基础统计
            total_signals = len(signals)
            profitable_signals = len([s for s in signals if s.outcome == 'profitable'])
            loss_signals = len([s for s in signals if s.outcome == 'loss'])
            breakeven_signals = len([s for s in signals if s.outcome == 'breakeven'])
            
            # 成功率
            success_rate = profitable_signals / total_signals if total_signals > 0 else 0
            
            # 收益率统计
            returns = [s.profit_loss_percent for s in signals if s.profit_loss_percent is not None]
            total_return = sum(returns) if returns else 0
            average_return = np.mean(returns) if returns else 0
            
            # 最大盈利和亏损
            profits = [s.profit_loss_percent for s in signals if s.profit_loss_percent and s.profit_loss_percent > 0]
            losses = [s.profit_loss_percent for s in signals if s.profit_loss_percent and s.profit_loss_percent < 0]
            
            max_profit = max(profits) if profits else 0
            max_loss = min(losses) if losses else 0
            
            # 盈利因子
            total_profit = sum(profits) if profits else 0
            total_loss = abs(sum(losses)) if losses else 0
            profit_factor = total_profit / total_loss if total_loss > 0 else float('inf') if total_profit > 0 else 0
            
            # 夏普比率（简化计算）
            sharpe_ratio = average_return / np.std(returns) if returns and np.std(returns) > 0 else 0
            
            # 最大回撤
            max_drawdown = self._calculate_max_drawdown(returns)
            
            # 平均持有期
            holding_periods = [s.holding_period for s in signals if s.holding_period is not None]
            average_holding_period = np.mean(holding_periods) if holding_periods else 0
            
            # 胜率和败率
            win_rate = profitable_signals / total_signals if total_signals > 0 else 0
            loss_rate = loss_signals / total_signals if total_signals > 0 else 0
            
            return PerformanceMetrics(
                total_signals=total_signals,
                profitable_signals=profitable_signals,
                loss_signals=loss_signals,
                breakeven_signals=breakeven_signals,
                success_rate=success_rate,
                total_return=total_return,
                average_return=average_return,
                max_profit=max_profit,
                max_loss=max_loss,
                profit_factor=profit_factor,
                sharpe_ratio=sharpe_ratio,
                max_drawdown=max_drawdown,
                average_holding_period=average_holding_period,
                win_rate=win_rate,
                loss_rate=loss_rate
            )
            
        except Exception as e:
            logger.error(f"计算性能指标失败: {e}")
            return PerformanceMetrics(
                total_signals=0, profitable_signals=0, loss_signals=0, breakeven_signals=0,
                success_rate=0, total_return=0, average_return=0, max_profit=0, max_loss=0,
                profit_factor=0, sharpe_ratio=0, max_drawdown=0, average_holding_period=0,
                win_rate=0, loss_rate=0
            )
    
    def _calculate_max_drawdown(self, returns: List[float]) -> float:
        """计算最大回撤"""
        try:
            if not returns:
                return 0
            
            # 计算累积收益
            cumulative_returns = np.cumsum(returns)
            
            # 计算最大回撤
            peak = np.maximum.accumulate(cumulative_returns)
            drawdown = (cumulative_returns - peak) / (peak + 1e-10)  # 避免除零
            max_drawdown = np.min(drawdown)
            
            return abs(max_drawdown) * 100  # 转换为百分比
            
        except Exception as e:
            logger.error(f"计算最大回撤失败: {e}")
            return 0
    
    def _calculate_risk_metrics(self, signals: List[BacktestSignal]) -> Dict[str, float]:
        """计算风险指标"""
        try:
            if not signals:
                return {
                    'volatility': 0,
                    'var_95': 0,
                    'cvar_95': 0,
                    'downside_deviation': 0,
                    'sortino_ratio': 0,
                    'calmar_ratio': 0
                }
            
            # 收益率
            returns = [s.profit_loss_percent for s in signals if s.profit_loss_percent is not None]
            
            if not returns:
                return {
                    'volatility': 0,
                    'var_95': 0,
                    'cvar_95': 0,
                    'downside_deviation': 0,
                    'sortino_ratio': 0,
                    'calmar_ratio': 0
                }
            
            returns_array = np.array(returns)
            
            # 波动率
            volatility = np.std(returns_array) * np.sqrt(252)  # 年化波动率
            
            # VaR (95%置信度)
            var_95 = np.percentile(returns_array, 5)
            
            # CVaR (95%置信度)
            cvar_95 = np.mean(returns_array[returns_array <= var_95])
            
            # 下行偏差
            downside_returns = returns_array[returns_array < 0]
            downside_deviation = np.std(downside_returns) if len(downside_returns) > 0 else 0
            
            # Sortino比率
            average_return = np.mean(returns_array)
            sortino_ratio = average_return / downside_deviation if downside_deviation > 0 else 0
            
            # Calmar比率
            max_drawdown = self._calculate_max_drawdown(returns)
            calmar_ratio = average_return / max_drawdown if max_drawdown > 0 else 0
            
            return {
                'volatility': volatility,
                'var_95': var_95,
                'cvar_95': cvar_95,
                'downside_deviation': downside_deviation,
                'sortino_ratio': sortino_ratio,
                'calmar_ratio': calmar_ratio
            }
            
        except Exception as e:
            logger.error(f"计算风险指标失败: {e}")
            return {
                'volatility': 0,
                'var_95': 0,
                'cvar_95': 0,
                'downside_deviation': 0,
                'sortino_ratio': 0,
                'calmar_ratio': 0
            }
    
    def _generate_backtest_summary(self, performance_metrics: PerformanceMetrics, risk_metrics: Dict[str, float]) -> str:
        """生成回测摘要"""
        try:
            summary_parts = []
            
            # 基础统计
            summary_parts.append(f"总信号数: {performance_metrics.total_signals}")
            summary_parts.append(f"盈利信号: {performance_metrics.profitable_signals}")
            summary_parts.append(f"亏损信号: {performance_metrics.loss_signals}")
            summary_parts.append(f"成功率: {performance_metrics.success_rate:.2%}")
            
            # 收益统计
            summary_parts.append(f"总收益率: {performance_metrics.total_return:.2f}%")
            summary_parts.append(f"平均收益率: {performance_metrics.average_return:.2f}%")
            summary_parts.append(f"最大盈利: {performance_metrics.max_profit:.2f}%")
            summary_parts.append(f"最大亏损: {performance_metrics.max_loss:.2f}%")
            
            # 风险统计
            summary_parts.append(f"最大回撤: {performance_metrics.max_drawdown:.2f}%")
            summary_parts.append(f"夏普比率: {performance_metrics.sharpe_ratio:.2f}")
            summary_parts.append(f"盈利因子: {performance_metrics.profit_factor:.2f}")
            
            return " | ".join(summary_parts)
            
        except Exception as e:
            logger.error(f"生成回测摘要失败: {e}")
            return "回测摘要生成失败"
    
    def _generate_recommendations(self, performance_metrics: PerformanceMetrics, risk_metrics: Dict[str, float]) -> List[str]:
        """生成建议"""
        try:
            recommendations = []
            
            # 成功率建议
            if performance_metrics.success_rate > 0.6:
                recommendations.append("MACD信号成功率较高，建议重点关注")
            elif performance_metrics.success_rate < 0.4:
                recommendations.append("MACD信号成功率较低，建议谨慎使用")
            else:
                recommendations.append("MACD信号成功率中等，建议结合其他指标使用")
            
            # 收益建议
            if performance_metrics.average_return > 2:
                recommendations.append("平均收益率良好，适合中长期投资")
            elif performance_metrics.average_return < -1:
                recommendations.append("平均收益率较差，建议优化策略")
            
            # 风险建议
            if performance_metrics.max_drawdown > 20:
                recommendations.append("最大回撤较大，建议加强风险控制")
            
            if risk_metrics.get('volatility', 0) > 30:
                recommendations.append("波动率较高，建议降低仓位")
            
            # 夏普比率建议
            if performance_metrics.sharpe_ratio > 1:
                recommendations.append("夏普比率良好，风险调整后收益优秀")
            elif performance_metrics.sharpe_ratio < 0.5:
                recommendations.append("夏普比率较低，建议优化风险收益比")
            
            # 盈利因子建议
            if performance_metrics.profit_factor > 1.5:
                recommendations.append("盈利因子良好，策略有效性较高")
            elif performance_metrics.profit_factor < 1:
                recommendations.append("盈利因子较低，建议调整策略")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"生成建议失败: {e}")
            return ["建议生成失败"]
    
    async def calculate_success_rate(self, signals: List[BacktestSignal]) -> float:
        """计算成功率"""
        try:
            if not signals:
                return 0.0
            
            profitable_count = len([s for s in signals if s.outcome == 'profitable'])
            return profitable_count / len(signals)
            
        except Exception as e:
            logger.error(f"计算成功率失败: {e}")
            return 0.0
    
    async def generate_performance_metrics(self, backtest_result: BacktestResult) -> PerformanceMetrics:
        """生成性能指标"""
        try:
            return backtest_result.performance_metrics
            
        except Exception as e:
            logger.error(f"生成性能指标失败: {e}")
            return PerformanceMetrics(
                total_signals=0, profitable_signals=0, loss_signals=0, breakeven_signals=0,
                success_rate=0, total_return=0, average_return=0, max_profit=0, max_loss=0,
                profit_factor=0, sharpe_ratio=0, max_drawdown=0, average_holding_period=0,
                win_rate=0, loss_rate=0
            )
    
    async def compare_backtest_results(
        self, 
        results: List[BacktestResult]
    ) -> Dict[str, Any]:
        """比较回测结果"""
        try:
            if not results:
                return {}
            
            comparison = {
                'best_performer': None,
                'worst_performer': None,
                'average_metrics': {},
                'rankings': []
            }
            
            # 按成功率排序
            sorted_results = sorted(results, key=lambda x: x.performance_metrics.success_rate, reverse=True)
            
            comparison['best_performer'] = {
                'stock_code': sorted_results[0].stock_code,
                'success_rate': sorted_results[0].performance_metrics.success_rate,
                'total_return': sorted_results[0].performance_metrics.total_return
            }
            
            comparison['worst_performer'] = {
                'stock_code': sorted_results[-1].stock_code,
                'success_rate': sorted_results[-1].performance_metrics.success_rate,
                'total_return': sorted_results[-1].performance_metrics.total_return
            }
            
            # 计算平均指标
            avg_success_rate = np.mean([r.performance_metrics.success_rate for r in results])
            avg_total_return = np.mean([r.performance_metrics.total_return for r in results])
            avg_sharpe_ratio = np.mean([r.performance_metrics.sharpe_ratio for r in results])
            
            comparison['average_metrics'] = {
                'success_rate': avg_success_rate,
                'total_return': avg_total_return,
                'sharpe_ratio': avg_sharpe_ratio
            }
            
            # 生成排名
            for i, result in enumerate(sorted_results):
                comparison['rankings'].append({
                    'rank': i + 1,
                    'stock_code': result.stock_code,
                    'success_rate': result.performance_metrics.success_rate,
                    'total_return': result.performance_metrics.total_return
                })
            
            return comparison
            
        except Exception as e:
            logger.error(f"比较回测结果失败: {e}")
            return {}

# 创建服务实例
historical_backtester = HistoricalBacktester()
