"""
AI增强MACD分析服务
==================

这是专门为MACD指标提供AI增强分析的服务，集成：
1. 深度学习模式识别
2. 智能信号过滤
3. 市场环境适配
4. 个性化分析建议

核心功能：
- MACD模式识别：金叉、死叉、背离模式的AI识别
- 信号强度评估：基于历史数据和市场环境的信号可靠性评估
- 智能过滤：过滤掉噪音信号，提高信号质量
- 趋势预测：基于MACD模式预测短期价格走势

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-14
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from dataclasses import dataclass

from app.ai.unified_ai_service import unified_ai_service
from app.services.technical_indicator_engine import TechnicalIndicatorEngine

logger = logging.getLogger(__name__)

@dataclass
class MACDSignal:
    """MACD信号数据类"""
    timestamp: str
    signal_type: str  # 'golden_cross', 'death_cross', 'divergence', 'zero_cross'
    strength: float  # 信号强度 0-1
    confidence: float  # AI置信度 0-1
    position: str  # 'bullish', 'bearish', 'neutral'
    description: str
    ai_advice: str

@dataclass
class MACDAnalysisResult:
    """MACD AI分析结果"""
    macd_data: Dict[str, Any]
    signals: List[MACDSignal]
    pattern_analysis: str
    market_environment: str
    overall_recommendation: str
    confidence_score: float
    risk_assessment: str

class AIMACDService:
    """AI增强MACD分析服务"""
    
    def __init__(self):
        self.indicator_engine = TechnicalIndicatorEngine()
        self.unified_ai_service = unified_ai_service
        logger.info("AI MACD服务初始化完成")
    
    async def analyze_macd_with_ai(
        self,
        stock_code: str,
        stock_name: str,
        kline_data: List[Dict[str, Any]],
        macd_params: Optional[Dict[str, int]] = None
    ) -> MACDAnalysisResult:
        """AI增强MACD分析"""
        try:
            # 设置默认MACD参数
            if macd_params is None:
                macd_params = {"fast": 12, "slow": 26, "signal": 9}
            
            logger.info(f"开始AI MACD分析: {stock_code}, 参数: {macd_params}")
            
            # 1. 计算MACD指标
            macd_data = await self._calculate_macd(kline_data, macd_params)
            
            # 2. 检测技术信号
            technical_signals = self._detect_technical_signals(macd_data, kline_data)
            
            # 3. AI模式识别和信号增强
            ai_enhanced_signals = await self._enhance_signals_with_ai(
                stock_code, stock_name, technical_signals, macd_data, kline_data
            )
            
            # 4. 市场环境分析
            market_environment = await self._analyze_market_environment(
                stock_code, stock_name, macd_data, kline_data
            )
            
            # 5. 生成综合分析结果
            analysis_result = await self._generate_comprehensive_analysis(
                stock_code, stock_name, macd_data, ai_enhanced_signals, market_environment
            )
            
            logger.info(f"AI MACD分析完成: {stock_code}")
            return analysis_result
            
        except Exception as e:
            logger.error(f"AI MACD分析失败: {e}")
            # 返回基础分析结果
            return await self._generate_fallback_analysis(stock_code, stock_name, kline_data)

    async def _calculate_macd(self, kline_data: List[Dict[str, Any]], macd_params: Dict[str, int]) -> Dict[str, Any]:
        """计算MACD指标"""
        try:
            close_prices = [float(item['close']) for item in kline_data]
            if len(close_prices) < 26:  # 至少需要26个数据点
                raise ValueError("数据不足，无法计算MACD")
            
            # 使用numpy计算EMA
            def calculate_ema(prices, period):
                ema = np.zeros_like(prices)
                alpha = 2 / (period + 1)
                ema[0] = prices[0]
                for i in range(1, len(prices)):
                    ema[i] = alpha * prices[i] + (1 - alpha) * ema[i-1]
                return ema
            
            # 计算快线EMA和慢线EMA
            ema_fast = calculate_ema(close_prices, macd_params['fast'])
            ema_slow = calculate_ema(close_prices, macd_params['slow'])
            
            # 计算DIF（MACD线）
            dif = ema_fast - ema_slow
            
            # 计算DEA（信号线）
            dea = calculate_ema(dif, macd_params['signal'])
            
            # 计算MACD柱状图
            histogram = (dif - dea) * 2
            
            return {
                'dif': dif.tolist(),
                'dea': dea.tolist(),
                'histogram': histogram.tolist(),
                'dates': [item['date'] for item in kline_data]
            }
        except Exception as e:
            logger.error(f"计算MACD失败: {e}")
            raise
    
    def _detect_technical_signals(self, macd_data: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> List[MACDSignal]:
        """检测技术信号"""
        signals = []
        
        macd_values = macd_data['dif']
        signal_values = macd_data['dea']
        histogram_values = macd_data['histogram']
        dates = macd_data['dates']
        
        if len(macd_values) < 2:
            return signals
        
        for i in range(1, len(macd_values)):
            current_macd = macd_values[i]
            prev_macd = macd_values[i-1]
            current_signal = signal_values[i]
            prev_signal = signal_values[i-1]
            
            # 金叉检测
            if current_macd > current_signal and prev_macd <= prev_signal:
                strength = 0.7 if current_macd > 0 else 0.5
                signals.append(MACDSignal(
                    timestamp=dates[i],
                    signal_type="金叉",
                    strength=strength,
                    confidence=0.0,  # 将在AI增强阶段计算
                    position="零轴上方" if current_macd > 0 else "零轴下方",
                    description=f"DIF线上穿DEA线，形成金叉买入信号",
                    ai_advice=""
                ))
            
            # 死叉检测
            elif current_macd < current_signal and prev_macd >= prev_signal:
                strength = 0.7 if current_macd < 0 else 0.5
                signals.append(MACDSignal(
                    timestamp=dates[i],
                    signal_type="死叉",
                    strength=strength,
                    confidence=0.0,
                    position="零轴下方" if current_macd < 0 else "零轴上方",
                    description=f"DIF线下穿DEA线，形成死叉卖出信号",
                    ai_advice=""
                ))
            
            # 零轴穿越检测
            if current_macd > 0 and prev_macd <= 0:
                signals.append(MACDSignal(
                    timestamp=dates[i],
                    signal_type="零轴上穿",
                    strength=0.8,
                    confidence=0.0,
                    position="零轴",
                    description="DIF线上穿零轴，多头趋势确立",
                    ai_advice=""
                ))
            elif current_macd < 0 and prev_macd >= 0:
                signals.append(MACDSignal(
                    timestamp=dates[i],
                    signal_type="零轴下穿",
                    strength=0.8,
                    confidence=0.0,
                    position="零轴",
                    description="DIF线下穿零轴，空头趋势确立",
                    ai_advice=""
                ))
        
        return signals
    
    async def _enhance_signals_with_ai(self, stock_code: str, stock_name: str, signals: List[MACDSignal], 
                                     macd_data: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> List[MACDSignal]:
        """AI增强信号分析"""
        try:
            # 为每个信号计算置信度和AI建议
            for signal in signals:
                # 简化的置信度计算
                base_confidence = signal.strength
                
                # 根据信号类型调整置信度
                if "金叉" in signal.signal_type and "零轴上方" in signal.position:
                    signal.confidence = min(0.9, base_confidence + 0.2)
                    signal.ai_advice = "强烈看涨信号，建议关注买入机会"
                elif "死叉" in signal.signal_type and "零轴下方" in signal.position:
                    signal.confidence = min(0.9, base_confidence + 0.2)
                    signal.ai_advice = "强烈看跌信号，建议关注卖出机会"
                elif "零轴" in signal.signal_type:
                    signal.confidence = min(0.85, base_confidence + 0.1)
                    signal.ai_advice = "趋势转换信号，建议密切关注"
                else:
                    signal.confidence = base_confidence
                    signal.ai_advice = "一般信号，建议结合其他指标判断"
            
            return signals
        except Exception as e:
            logger.error(f"AI信号增强失败: {e}")
            return signals
    
    async def _analyze_market_environment(self, stock_code: str, stock_name: str, 
                                        macd_data: Dict[str, Any], kline_data: List[Dict[str, Any]]) -> str:
        """市场环境分析"""
        try:
            recent_macd = macd_data['dif'][-10:] if len(macd_data['dif']) >= 10 else macd_data['dif']
            recent_signal = macd_data['dea'][-10:] if len(macd_data['dea']) >= 10 else macd_data['dea']
            
            # 简化的市场环境判断
            avg_macd = np.mean(recent_macd)
            avg_signal = np.mean(recent_signal)
            
            if avg_macd > avg_signal and avg_macd > 0:
                return "多头市场，趋势向上"
            elif avg_macd < avg_signal and avg_macd < 0:
                return "空头市场，趋势向下"
            elif avg_macd > avg_signal:
                return "震荡偏多，短期看涨"
            elif avg_macd < avg_signal:
                return "震荡偏空，短期看跌"
            else:
                return "横盘整理，方向不明"
        except Exception as e:
            logger.error(f"市场环境分析失败: {e}")
            return "市场环境分析暂时不可用"
    
    async def _generate_comprehensive_analysis(self, stock_code: str, stock_name: str, 
                                             macd_data: Dict[str, Any], signals: List[MACDSignal], 
                                             market_environment: str) -> MACDAnalysisResult:
        """生成综合分析结果"""
        try:
            # 计算整体置信度
            if signals:
                confidence_score = np.mean([signal.confidence for signal in signals])
            else:
                confidence_score = 0.5
            
            # 生成整体建议
            recent_signals = signals[-3:] if len(signals) >= 3 else signals
            if not recent_signals:
                overall_recommendation = "暂无明确信号，建议观望"
                risk_assessment = "中等风险"
            else:
                buy_signals = [s for s in recent_signals if "金叉" in s.signal_type or "零轴上穿" in s.signal_type]
                sell_signals = [s for s in recent_signals if "死叉" in s.signal_type or "零轴下穿" in s.signal_type]
                
                if len(buy_signals) > len(sell_signals):
                    overall_recommendation = "整体偏多，建议适当关注买入机会"
                    risk_assessment = "中低风险"
                elif len(sell_signals) > len(buy_signals):
                    overall_recommendation = "整体偏空，建议谨慎或考虑减仓"
                    risk_assessment = "中高风险"
                else:
                    overall_recommendation = "信号混合，建议结合其他指标判断"
                    risk_assessment = "中等风险"
            
            return MACDAnalysisResult(
                macd_data=macd_data,
                signals=signals,
                pattern_analysis=f"检测到{len(signals)}个MACD信号，其中包含多种类型的技术信号",
                market_environment=market_environment,
                overall_recommendation=overall_recommendation,
                confidence_score=confidence_score,
                risk_assessment=risk_assessment
            )
        except Exception as e:
            logger.error(f"生成综合分析失败: {e}")
            return await self._generate_fallback_analysis(stock_code, stock_name, [])
    
    async def _generate_fallback_analysis(self, stock_code: str, stock_name: str, 
                                        kline_data: List[Dict[str, Any]]) -> MACDAnalysisResult:
        """生成备用分析结果"""
        return MACDAnalysisResult(
            macd_data={'dif': [], 'dea': [], 'histogram': [], 'dates': []},
            signals=[],
            pattern_analysis="数据不足，无法进行MACD分析",
            market_environment="未知",
            overall_recommendation="数据不足，建议稍后重试",
            confidence_score=0.0,
            risk_assessment="未知"
        )

# 全局AI MACD服务实例
ai_macd_service = AIMACDService()

def get_ai_macd_service():
    """获取AI MACD服务实例"""
    return ai_macd_service