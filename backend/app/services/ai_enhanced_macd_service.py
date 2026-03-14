"""
AI增强MACD信号识别服务
======================

功能特性：
- 多时间框架融合分析
- 动态参数优化
- 信号强度量化
- 历史回测验证
- AI智能分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models.ai_macd_signals import AIMACDSignal
from app.ai.unified_ai_service import unified_ai_service
from ..services.technical_service import TechnicalIndicatorService

logger = logging.getLogger(__name__)

@dataclass
class SignalStrength:
    """信号强度数据类"""
    strength: float  # 0-100
    confidence: float  # 0-1
    risk_level: str  # low, medium, high
    ai_advice: str
    market_context: str

@dataclass
class MultiTimeframeData:
    """多时间框架数据"""
    timeframe: str
    macd_data: Dict[str, Any]
    signals: List[Dict[str, Any]]
    strength: SignalStrength

@dataclass
class AIEnhancedMACDResult:
    """AI增强MACD分析结果"""
    stock_code: str
    stock_name: str
    analysis_timestamp: datetime
    multi_timeframe_data: List[MultiTimeframeData]
    fused_signals: List[Dict[str, Any]]
    overall_recommendation: str
    overall_confidence: float
    risk_assessment: str
    ai_insights: str
    backtest_summary: Dict[str, Any]

class MultiTimeframeAnalyzer:
    """多时间框架分析器"""
    
    def __init__(self):
        self.technical_service = TechnicalIndicatorService()
        logger.info("多时间框架分析器初始化完成")
    
    async def analyze_multiple_timeframes(
        self, 
        stock_code: str, 
        timeframes: List[str] = ['1m', '5m', '15m', '1h', '1d']
    ) -> List[MultiTimeframeData]:
        """分析多个时间框架的MACD数据"""
        try:
            results = []
            
            for timeframe in timeframes:
                logger.info(f"分析时间框架: {timeframe}, 股票: {stock_code}")
                
                # 获取对应时间框架的K线数据
                kline_data = await self._get_kline_data_by_timeframe(stock_code, timeframe)
                
                if not kline_data or len(kline_data) < 26:
                    logger.warning(f"时间框架 {timeframe} 数据不足，跳过")
                    continue
                
                # 计算MACD指标
                macd_data = await self._calculate_macd_for_timeframe(kline_data, timeframe)
                
                # 检测信号
                signals = self._detect_signals_for_timeframe(macd_data, kline_data)
                
                # 计算信号强度
                strength = await self._calculate_signal_strength(signals, macd_data, timeframe)
                
                results.append(MultiTimeframeData(
                    timeframe=timeframe,
                    macd_data=macd_data,
                    signals=signals,
                    strength=strength
                ))
            
            logger.info(f"多时间框架分析完成，共分析 {len(results)} 个时间框架")
            return results
            
        except Exception as e:
            logger.error(f"多时间框架分析失败: {e}")
            raise
    
    async def _get_kline_data_by_timeframe(self, stock_code: str, timeframe: str) -> List[Dict[str, Any]]:
        """根据时间框架获取K线数据"""
        try:
            # 根据时间框架确定数据量
            timeframe_limits = {
                '1m': 1440,   # 1天
                '5m': 288,    # 1天
                '15m': 96,    # 1天
                '1h': 24,     # 1天
                '1d': 250     # 1年
            }
            
            limit = timeframe_limits.get(timeframe, 250)
            
            # 调用K线数据服务
            from ..services.kline_service import klineService
            response = await klineService.getKlineDataByCode(
                stock_code, 
                timeframe, 
                limit, 
                False
            )
            
            if response.success and response.data:
                return response.data.data
            else:
                logger.warning(f"获取时间框架 {timeframe} 数据失败")
                return []
                
        except Exception as e:
            logger.error(f"获取时间框架数据失败: {e}")
            return []
    
    async def _calculate_macd_for_timeframe(
        self, 
        kline_data: List[Dict[str, Any]], 
        timeframe: str
    ) -> Dict[str, Any]:
        """为特定时间框架计算MACD指标"""
        try:
            # 提取收盘价
            close_prices = [float(item['close_price']) for item in kline_data]
            
            # 根据时间框架调整MACD参数
            params = self._get_optimized_params_for_timeframe(timeframe)
            
            # 计算EMA
            def calculate_ema(prices, period):
                ema = np.zeros_like(prices)
                alpha = 2 / (period + 1)
                
                # 第一个值使用SMA
                if len(prices) >= period:
                    ema[period-1] = np.mean(prices[:period])
                    
                    # 计算后续EMA值
                    for i in range(period, len(prices)):
                        ema[i] = alpha * prices[i] + (1 - alpha) * ema[i-1]
                
                return ema
            
            # 计算快线和慢线EMA
            ema_fast = calculate_ema(close_prices, params['fast'])
            ema_slow = calculate_ema(close_prices, params['slow'])
            
            # 计算DIF（MACD线）
            dif = ema_fast - ema_slow
            
            # 计算DEA（信号线）
            dea = calculate_ema(dif, params['signal'])
            
            # 计算MACD柱状图
            histogram = (dif - dea) * 2
            
            return {
                'dif': dif.tolist(),
                'dea': dea.tolist(),
                'histogram': histogram.tolist(),
                'params': params,
                'dates': [item['trade_date'] for item in kline_data]
            }
            
        except Exception as e:
            logger.error(f"计算时间框架 {timeframe} MACD失败: {e}")
            raise
    
    def _get_optimized_params_for_timeframe(self, timeframe: str) -> Dict[str, int]:
        """根据时间框架获取优化的MACD参数"""
        # 不同时间框架使用不同的参数
        params_map = {
            '1m': {'fast': 8, 'slow': 17, 'signal': 6},    # 更敏感
            '5m': {'fast': 10, 'slow': 21, 'signal': 7},    # 中等敏感
            '15m': {'fast': 12, 'slow': 26, 'signal': 9},   # 标准参数
            '1h': {'fast': 12, 'slow': 26, 'signal': 9},    # 标准参数
            '1d': {'fast': 12, 'slow': 26, 'signal': 9}     # 标准参数
        }
        
        return params_map.get(timeframe, {'fast': 12, 'slow': 26, 'signal': 9})
    
    def _detect_signals_for_timeframe(
        self, 
        macd_data: Dict[str, Any], 
        kline_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """检测特定时间框架的信号"""
        signals = []
        
        dif = macd_data['dif']
        dea = macd_data['dea']
        histogram = macd_data['histogram']
        dates = macd_data['dates']
        
        if len(dif) < 2:
            return signals
        
        # 检测金叉和死叉
        for i in range(1, len(dif)):
            # 金叉
            if dif[i] > dea[i] and dif[i-1] <= dea[i-1]:
                signal_strength = 0.8 if dif[i] > 0 else 0.6
                signals.append({
                    'type': 'golden_cross',
                    'timestamp': dates[i] if i < len(dates) else str(i),
                    'index': i,
                    'strength': signal_strength,
                    'description': f"MACD金叉 ({'零轴上方' if dif[i] > 0 else '零轴下方'})",
                    'position': 'bullish',
                    'dif_value': dif[i],
                    'dea_value': dea[i],
                    'histogram_value': histogram[i] if i < len(histogram) else 0
                })
            
            # 死叉
            elif dif[i] < dea[i] and dif[i-1] >= dea[i-1]:
                signal_strength = 0.8 if dif[i] < 0 else 0.6
                signals.append({
                    'type': 'death_cross',
                    'timestamp': dates[i] if i < len(dates) else str(i),
                    'index': i,
                    'strength': signal_strength,
                    'description': f"MACD死叉 ({'零轴下方' if dif[i] < 0 else '零轴上方'})",
                    'position': 'bearish',
                    'dif_value': dif[i],
                    'dea_value': dea[i],
                    'histogram_value': histogram[i] if i < len(histogram) else 0
                })
        
        # 检测零轴穿越
        for i in range(1, len(dif)):
            # DIF上穿零轴
            if dif[i] > 0 and dif[i-1] <= 0:
                signals.append({
                    'type': 'zero_line_cross_up',
                    'timestamp': dates[i] if i < len(dates) else str(i),
                    'index': i,
                    'strength': 0.7,
                    'description': "DIF上穿零轴",
                    'position': 'bullish',
                    'dif_value': dif[i],
                    'dea_value': dea[i],
                    'histogram_value': histogram[i] if i < len(histogram) else 0
                })
            
            # DIF下穿零轴
            elif dif[i] < 0 and dif[i-1] >= 0:
                signals.append({
                    'type': 'zero_line_cross_down',
                    'timestamp': dates[i] if i < len(dates) else str(i),
                    'index': i,
                    'strength': 0.7,
                    'description': "DIF下穿零轴",
                    'position': 'bearish',
                    'dif_value': dif[i],
                    'dea_value': dea[i],
                    'histogram_value': histogram[i] if i < len(histogram) else 0
                })
        
        return signals
    
    async def _calculate_signal_strength(
        self, 
        signals: List[Dict[str, Any]], 
        macd_data: Dict[str, Any], 
        timeframe: str
    ) -> SignalStrength:
        """计算信号强度"""
        try:
            if not signals:
                return SignalStrength(
                    strength=0,
                    confidence=0,
                    risk_level='unknown',
                    ai_advice='暂无信号',
                    market_context='无数据'
                )
            
            # 计算基础强度
            total_strength = sum(signal['strength'] for signal in signals)
            avg_strength = total_strength / len(signals)
            
            # 根据时间框架调整强度
            timeframe_multiplier = {
                '1m': 0.3,   # 短期信号权重较低
                '5m': 0.5,   # 短期信号权重中等
                '15m': 0.7,  # 中期信号权重较高
                '1h': 0.8,   # 中期信号权重高
                '1d': 1.0    # 长期信号权重最高
            }
            
            adjusted_strength = avg_strength * timeframe_multiplier.get(timeframe, 0.7)
            
            # 计算置信度
            confidence = min(0.95, adjusted_strength * 0.8)
            
            # 评估风险等级
            risk_level = 'low' if adjusted_strength > 0.7 else 'medium' if adjusted_strength > 0.4 else 'high'
            
            # 生成AI建议
            ai_advice = await self._generate_ai_advice(signals, macd_data, timeframe)
            
            # 分析市场环境
            market_context = self._analyze_market_context(macd_data, timeframe)
            
            return SignalStrength(
                strength=adjusted_strength * 100,  # 转换为0-100
                confidence=confidence,
                risk_level=risk_level,
                ai_advice=ai_advice,
                market_context=market_context
            )
            
        except Exception as e:
            logger.error(f"计算信号强度失败: {e}")
            return SignalStrength(
                strength=0,
                confidence=0,
                risk_level='unknown',
                ai_advice='计算失败',
                market_context='未知'
            )
    
    async def _generate_ai_advice(
        self, 
        signals: List[Dict[str, Any]], 
        macd_data: Dict[str, Any], 
        timeframe: str
    ) -> str:
        """生成AI建议"""
        try:
            if not signals:
                return "暂无MACD信号，建议观望"
            
            # 构建AI分析提示
            signal_summary = []
            for signal in signals[-3:]:  # 只分析最近3个信号
                signal_summary.append(f"{signal['type']}: {signal['description']}")
            
            prompt = f"""
            基于以下MACD信号分析，请提供投资建议：
            时间框架: {timeframe}
            最近信号: {', '.join(signal_summary)}
            
            请提供简洁的投资建议（不超过50字）。
            """
            
            # 调用AI服务
            ai_response = await unified_ai_service.generate_analysis(prompt)
            return ai_response.get('advice', '建议关注MACD信号变化')
            
        except Exception as e:
            logger.error(f"生成AI建议失败: {e}")
            return "AI分析暂时不可用"
    
    def _analyze_market_context(self, macd_data: Dict[str, Any], timeframe: str) -> str:
        """分析市场环境"""
        try:
            dif = macd_data['dif']
            dea = macd_data['dea']
            
            if len(dif) < 10:
                return "数据不足"
            
            # 分析最近10个数据点的趋势
            recent_dif = dif[-10:]
            recent_dea = dea[-10:]
            
            # 判断趋势方向
            dif_trend = 'up' if recent_dif[-1] > recent_dif[0] else 'down'
            dea_trend = 'up' if recent_dea[-1] > recent_dea[0] else 'down'
            
            # 判断零轴位置
            above_zero = recent_dif[-1] > 0 and recent_dea[-1] > 0
            below_zero = recent_dif[-1] < 0 and recent_dea[-1] < 0
            
            if above_zero and dif_trend == 'up':
                return "多头强势"
            elif above_zero and dif_trend == 'down':
                return "多头回调"
            elif below_zero and dif_trend == 'down':
                return "空头强势"
            elif below_zero and dif_trend == 'up':
                return "空头反弹"
            else:
                return "震荡整理"
                
        except Exception as e:
            logger.error(f"分析市场环境失败: {e}")
            return "分析失败"
    
    def fuse_timeframe_signals(self, timeframe_data: List[MultiTimeframeData]) -> List[Dict[str, Any]]:
        """融合多时间框架信号"""
        try:
            fused_signals = []
            
            # 按时间戳分组信号
            signal_groups = {}
            for data in timeframe_data:
                for signal in data.signals:
                    timestamp = signal['timestamp']
                    if timestamp not in signal_groups:
                        signal_groups[timestamp] = []
                    signal_groups[timestamp].append({
                        **signal,
                        'timeframe': data.timeframe,
                        'strength': data.strength.strength
                    })
            
            # 融合同时间戳的信号
            for timestamp, signals in signal_groups.items():
                if len(signals) >= 2:  # 至少2个时间框架确认
                    # 计算融合强度
                    total_strength = sum(s['strength'] for s in signals)
                    avg_strength = total_strength / len(signals)
                    
                    # 确定主要信号类型
                    signal_types = [s['type'] for s in signals]
                    main_type = max(set(signal_types), key=signal_types.count)
                    
                    # 确定主要方向
                    positions = [s['position'] for s in signals]
                    main_position = max(set(positions), key=positions.count)
                    
                    fused_signals.append({
                        'timestamp': timestamp,
                        'type': main_type,
                        'position': main_position,
                        'strength': avg_strength,
                        'timeframes': [s['timeframe'] for s in signals],
                        'description': f"多时间框架确认的{main_type}信号",
                        'confidence': min(0.95, avg_strength / 100 * 1.2)
                    })
            
            # 按时间戳排序
            fused_signals.sort(key=lambda x: x['timestamp'])
            
            logger.info(f"融合信号完成，共生成 {len(fused_signals)} 个融合信号")
            return fused_signals
            
        except Exception as e:
            logger.error(f"融合时间框架信号失败: {e}")
            return []

class AIEnhancedMACDService:
    """AI增强MACD信号识别服务"""
    
    def __init__(self):
        self.multi_timeframe_analyzer = MultiTimeframeAnalyzer()
        logger.info("AI增强MACD服务初始化完成")
    
    async def analyze_macd_with_ai_enhancement(
        self,
        stock_code: str,
        stock_name: str,
        timeframes: List[str] = ['1m', '5m', '15m', '1h', '1d']
    ) -> AIEnhancedMACDResult:
        """AI增强MACD分析主入口"""
        try:
            logger.info(f"开始AI增强MACD分析: {stock_code}")
            
            # 1. 多时间框架分析
            multi_timeframe_data = await self.multi_timeframe_analyzer.analyze_multiple_timeframes(
                stock_code, timeframes
            )
            
            # 2. 融合多时间框架信号
            fused_signals = self.multi_timeframe_analyzer.fuse_timeframe_signals(multi_timeframe_data)
            
            # 3. 生成整体推荐
            overall_recommendation = self._generate_overall_recommendation(fused_signals, multi_timeframe_data)
            
            # 4. 计算整体置信度
            overall_confidence = self._calculate_overall_confidence(multi_timeframe_data)
            
            # 5. 风险评估
            risk_assessment = self._assess_overall_risk(fused_signals, multi_timeframe_data)
            
            # 6. AI洞察
            ai_insights = await self._generate_ai_insights(stock_code, stock_name, fused_signals, multi_timeframe_data)
            
            # 7. 回测摘要
            backtest_summary = await self._generate_backtest_summary(stock_code, fused_signals)
            
            result = AIEnhancedMACDResult(
                stock_code=stock_code,
                stock_name=stock_name,
                analysis_timestamp=datetime.now(),
                multi_timeframe_data=multi_timeframe_data,
                fused_signals=fused_signals,
                overall_recommendation=overall_recommendation,
                overall_confidence=overall_confidence,
                risk_assessment=risk_assessment,
                ai_insights=ai_insights,
                backtest_summary=backtest_summary
            )
            
            logger.info(f"AI增强MACD分析完成: {stock_code}")
            return result
            
        except Exception as e:
            logger.error(f"AI增强MACD分析失败: {e}")
            raise
    
    def _generate_overall_recommendation(
        self, 
        fused_signals: List[Dict[str, Any]], 
        multi_timeframe_data: List[MultiTimeframeData]
    ) -> str:
        """生成整体推荐"""
        try:
            if not fused_signals:
                return "观望"
            
            # 分析最近信号
            recent_signals = fused_signals[-3:] if len(fused_signals) >= 3 else fused_signals
            
            bullish_count = sum(1 for s in recent_signals if s['position'] == 'bullish')
            bearish_count = sum(1 for s in recent_signals if s['position'] == 'bearish')
            
            if bullish_count > bearish_count:
                return "偏多"
            elif bearish_count > bullish_count:
                return "偏空"
            else:
                return "中性"
                
        except Exception as e:
            logger.error(f"生成整体推荐失败: {e}")
            return "未知"
    
    def _calculate_overall_confidence(self, multi_timeframe_data: List[MultiTimeframeData]) -> float:
        """计算整体置信度"""
        try:
            if not multi_timeframe_data:
                return 0.0
            
            total_confidence = sum(data.strength.confidence for data in multi_timeframe_data)
            avg_confidence = total_confidence / len(multi_timeframe_data)
            
            return min(0.95, avg_confidence)
            
        except Exception as e:
            logger.error(f"计算整体置信度失败: {e}")
            return 0.0
    
    def _assess_overall_risk(
        self, 
        fused_signals: List[Dict[str, Any]], 
        multi_timeframe_data: List[MultiTimeframeData]
    ) -> str:
        """评估整体风险"""
        try:
            if not multi_timeframe_data:
                return "未知"
            
            # 统计风险等级
            risk_levels = [data.strength.risk_level for data in multi_timeframe_data]
            high_risk_count = risk_levels.count('high')
            medium_risk_count = risk_levels.count('medium')
            low_risk_count = risk_levels.count('low')
            
            if high_risk_count > medium_risk_count + low_risk_count:
                return "高风险"
            elif low_risk_count > medium_risk_count + high_risk_count:
                return "低风险"
            else:
                return "中等风险"
                
        except Exception as e:
            logger.error(f"评估整体风险失败: {e}")
            return "未知"
    
    async def _generate_ai_insights(
        self, 
        stock_code: str, 
        stock_name: str, 
        fused_signals: List[Dict[str, Any]], 
        multi_timeframe_data: List[MultiTimeframeData]
    ) -> str:
        """生成AI洞察"""
        try:
            # 构建分析提示
            signal_summary = []
            for signal in fused_signals[-5:]:  # 最近5个信号
                signal_summary.append(f"{signal['type']}: {signal['description']}")
            
            timeframe_summary = []
            for data in multi_timeframe_data:
                timeframe_summary.append(f"{data.timeframe}: {data.strength.market_context}")
            
            prompt = f"""
            股票: {stock_name} ({stock_code})
            
            最近MACD信号:
            {', '.join(signal_summary) if signal_summary else '暂无信号'}
            
            各时间框架市场环境:
            {', '.join(timeframe_summary) if timeframe_summary else '暂无数据'}
            
            请提供专业的MACD技术分析洞察（不超过100字）。
            """
            
            # 调用AI服务
            ai_response = await unified_ai_service.generate_analysis(prompt)
            return ai_response.get('insights', 'AI分析暂时不可用')
            
        except Exception as e:
            logger.error(f"生成AI洞察失败: {e}")
            return "AI分析暂时不可用"
    
    async def _generate_backtest_summary(
        self, 
        stock_code: str, 
        fused_signals: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """生成回测摘要"""
        try:
            # 这里可以调用历史回测服务
            # 暂时返回基础统计信息
            return {
                'total_signals': len(fused_signals),
                'bullish_signals': len([s for s in fused_signals if s['position'] == 'bullish']),
                'bearish_signals': len([s for s in fused_signals if s['position'] == 'bearish']),
                'avg_strength': sum(s['strength'] for s in fused_signals) / len(fused_signals) if fused_signals else 0,
                'last_signal_time': fused_signals[-1]['timestamp'] if fused_signals else None
            }
            
        except Exception as e:
            logger.error(f"生成回测摘要失败: {e}")
            return {
                'total_signals': 0,
                'bullish_signals': 0,
                'bearish_signals': 0,
                'avg_strength': 0,
                'last_signal_time': None
            }

# 创建服务实例
ai_enhanced_macd_service = AIEnhancedMACDService()
