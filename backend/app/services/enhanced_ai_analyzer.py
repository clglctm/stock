"""
增强AI分析器
============

核心功能：
1. 在确定性信号基础上进行市场情绪分析
2. 处理异常情况和边缘案例
3. 提供智能化的风险提示
4. 结合AI智能与确定性算法

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass

from app.ai.unified_ai_service import unified_ai_service
from app.services.deterministic_signal_calculator import SignalScore

logger = logging.getLogger(__name__)

@dataclass
class MarketSentimentAnalysis:
    """市场情绪分析结果"""
    sentiment_score: float  # -1 到 1，负值为悲观，正值为乐观
    sentiment_level: str  # 'very_bearish', 'bearish', 'neutral', 'bullish', 'very_bullish'
    confidence: float  # 置信度 0-1
    key_factors: List[str]  # 关键影响因素
    risk_factors: List[str]  # 风险因素
    opportunities: List[str]  # 机会因素

@dataclass
class EdgeCaseAnalysis:
    """边缘案例分析结果"""
    case_type: str  # 边缘案例类型
    severity: float  # 严重程度 0-1
    description: str  # 描述
    recommendations: List[str]  # 建议
    adjusted_signals: Dict[str, Any]  # 调整后的信号

@dataclass
class RiskWarning:
    """风险警告"""
    warning_type: str  # 警告类型
    severity: str  # 严重程度 'low', 'medium', 'high', 'critical'
    message: str  # 警告消息
    affected_indicators: List[str]  # 受影响的指标
    mitigation_suggestions: List[str]  # 缓解建议

class EnhancedAIAnalyzer:
    """增强AI分析器"""
    
    def __init__(self):
        self.unified_ai_service = unified_ai_service
        self.sentiment_analysis_cache = {}
        self.edge_case_patterns = self._initialize_edge_case_patterns()
        self.risk_thresholds = self._initialize_risk_thresholds()
        
        logger.info("增强AI分析器初始化完成")
    
    async def analyze_market_sentiment(self, stock_data: Dict[str, Any]) -> MarketSentimentAnalysis:
        """
        分析市场情绪
        
        Args:
            stock_data: 股票数据，包含技术指标、价格等信息
            
        Returns:
            MarketSentimentAnalysis: 市场情绪分析结果
        """
        try:
            logger.info("开始市场情绪分析")
            
            # 构建情绪分析提示词
            sentiment_prompt = self._build_sentiment_analysis_prompt(stock_data)
            
            # 调用AI进行情绪分析
            ai_response = await self._call_ai_for_sentiment_analysis(sentiment_prompt)
            
            # 解析AI响应
            sentiment_analysis = self._parse_sentiment_analysis(ai_response, stock_data)
            
            logger.info(f"市场情绪分析完成，情绪得分: {sentiment_analysis.sentiment_score:.3f}")
            return sentiment_analysis
            
        except Exception as e:
            logger.error(f"市场情绪分析失败: {e}")
            return MarketSentimentAnalysis(
                sentiment_score=0.0,
                sentiment_level='neutral',
                confidence=0.0,
                key_factors=[],
                risk_factors=[f"分析失败: {str(e)}"],
                opportunities=[]
            )
    
    async def handle_edge_cases(self, signal_data: Dict[str, Any]) -> List[EdgeCaseAnalysis]:
        """
        处理边缘案例
        
        Args:
            signal_data: 信号数据
            
        Returns:
            List[EdgeCaseAnalysis]: 边缘案例分析结果列表
        """
        try:
            logger.info("开始边缘案例检测")
            
            edge_cases = []
            
            # 检测各种边缘案例
            edge_cases.extend(self._detect_extreme_values(signal_data))
            edge_cases.extend(self._detect_data_anomalies(signal_data))
            edge_cases.extend(self._detect_signal_conflicts(signal_data))
            edge_cases.extend(self._detect_timing_issues(signal_data))
            
            # 对每个边缘案例进行AI增强分析
            enhanced_edge_cases = []
            for edge_case in edge_cases:
                enhanced_case = await self._enhance_edge_case_analysis(edge_case, signal_data)
                enhanced_edge_cases.append(enhanced_case)
            
            logger.info(f"边缘案例检测完成，发现 {len(enhanced_edge_cases)} 个边缘案例")
            return enhanced_edge_cases
            
        except Exception as e:
            logger.error(f"边缘案例处理失败: {e}")
            return [EdgeCaseAnalysis(
                case_type='analysis_error',
                severity=1.0,
                description=f"边缘案例分析失败: {str(e)}",
                recommendations=["重新分析数据"],
                adjusted_signals={}
            )]
    
    async def generate_risk_warnings(self, analysis_result: Dict[str, Any]) -> List[RiskWarning]:
        """
        生成风险警告
        
        Args:
            analysis_result: 分析结果
            
        Returns:
            List[RiskWarning]: 风险警告列表
        """
        try:
            logger.info("开始生成风险警告")
            
            warnings = []
            
            # 基于确定性信号生成风险警告
            warnings.extend(self._generate_signal_based_warnings(analysis_result))
            
            # 基于市场情绪生成风险警告
            if 'sentiment_analysis' in analysis_result:
                warnings.extend(self._generate_sentiment_based_warnings(analysis_result))
            
            # 基于边缘案例生成风险警告
            if 'edge_cases' in analysis_result:
                warnings.extend(self._generate_edge_case_warnings(analysis_result))
            
            # 使用AI增强风险警告
            enhanced_warnings = []
            for warning in warnings:
                enhanced_warning = await self._enhance_risk_warning(warning, analysis_result)
                enhanced_warnings.append(enhanced_warning)
            
            logger.info(f"风险警告生成完成，共生成 {len(enhanced_warnings)} 个警告")
            return enhanced_warnings
            
        except Exception as e:
            logger.error(f"生成风险警告失败: {e}")
            return [RiskWarning(
                warning_type='system_error',
                severity='high',
                message=f"风险警告生成失败: {str(e)}",
                affected_indicators=[],
                mitigation_suggestions=["检查系统状态"]
            )]
    
    def _build_sentiment_analysis_prompt(self, stock_data: Dict[str, Any]) -> str:
        """构建情绪分析提示词"""
        try:
            prompt = f"""
请基于以下股票技术指标数据，分析当前的市场情绪和投资氛围：

股票代码: {stock_data.get('stock_code', 'N/A')}
股票名称: {stock_data.get('stock_name', 'N/A')}
当前价格: {stock_data.get('current_price', 0):.2f}

技术指标数据:
"""
            
            # 添加技术指标信息
            indicators = stock_data.get('indicators', {})
            for indicator, data in indicators.items():
                prompt += f"\n{indicator}指标: {data}"
            
            prompt += """

请从以下几个维度分析市场情绪：
1. 技术面情绪（基于指标信号）
2. 价格趋势情绪
3. 成交量情绪
4. 波动性情绪
5. 整体市场氛围

请给出：
- 情绪得分（-1到1，负值表示悲观，正值表示乐观）
- 情绪级别（very_bearish, bearish, neutral, bullish, very_bullish）
- 置信度（0-1）
- 关键影响因素（3-5个）
- 主要风险因素（2-4个）
- 潜在机会因素（2-4个）

请以JSON格式返回结果。
"""
            
            return prompt
            
        except Exception as e:
            logger.error(f"构建情绪分析提示词失败: {e}")
            return "情绪分析提示词构建失败"
    
    async def _call_ai_for_sentiment_analysis(self, prompt: str) -> str:
        """调用AI进行情绪分析"""
        try:
            # 使用AI服务进行情绪分析
            response = await self.unified_ai_service.analyze_stock_with_prompt(prompt, model="deepseek")
            
            if isinstance(response, dict) and 'analysis' in response:
                return response['analysis']
            else:
                return str(response)
                
        except Exception as e:
            logger.error(f"AI情绪分析调用失败: {e}")
            return f"AI分析失败: {str(e)}"
    
    def _parse_sentiment_analysis(self, ai_response: str, stock_data: Dict[str, Any]) -> MarketSentimentAnalysis:
        """解析AI情绪分析响应"""
        try:
            # 这里应该解析AI的JSON响应
            # 由于AI响应可能不是标准JSON，我们使用启发式解析
            
            # 默认值
            sentiment_score = 0.0
            sentiment_level = 'neutral'
            confidence = 0.5
            key_factors = []
            risk_factors = []
            opportunities = []
            
            # 简单的关键词分析
            response_lower = ai_response.lower()
            
            # 分析情绪得分
            if 'bullish' in response_lower or '乐观' in ai_response or '看涨' in ai_response:
                sentiment_score = 0.3
                sentiment_level = 'bullish'
            elif 'very bullish' in response_lower or '非常乐观' in ai_response:
                sentiment_score = 0.7
                sentiment_level = 'very_bullish'
            elif 'bearish' in response_lower or '悲观' in ai_response or '看跌' in ai_response:
                sentiment_score = -0.3
                sentiment_level = 'bearish'
            elif 'very bearish' in response_lower or '非常悲观' in ai_response:
                sentiment_score = -0.7
                sentiment_level = 'very_bearish'
            
            # 分析置信度
            if 'high confidence' in response_lower or '高置信度' in ai_response:
                confidence = 0.8
            elif 'low confidence' in response_lower or '低置信度' in ai_response:
                confidence = 0.3
            
            # 提取关键因素（简化实现）
            key_factors = [
                f"技术指标{list(stock_data.get('indicators', {}).keys())}",
                f"当前价格{stock_data.get('current_price', 0):.2f}"
            ]
            
            return MarketSentimentAnalysis(
                sentiment_score=sentiment_score,
                sentiment_level=sentiment_level,
                confidence=confidence,
                key_factors=key_factors,
                risk_factors=risk_factors,
                opportunities=opportunities
            )
            
        except Exception as e:
            logger.error(f"解析情绪分析响应失败: {e}")
            return MarketSentimentAnalysis(
                sentiment_score=0.0,
                sentiment_level='neutral',
                confidence=0.0,
                key_factors=[],
                risk_factors=[f"解析失败: {str(e)}"],
                opportunities=[]
            )
    
    def _detect_extreme_values(self, signal_data: Dict[str, Any]) -> List[EdgeCaseAnalysis]:
        """检测极值"""
        edge_cases = []
        
        try:
            indicators = signal_data.get('indicators', {})
            
            for indicator, data in indicators.items():
                if 'score' in data:
                    score = data['score']
                    
                    # 检测极端分数
                    if score >= 95:
                        edge_cases.append(EdgeCaseAnalysis(
                            case_type='extreme_high_score',
                            severity=0.8,
                            description=f"{indicator}指标得分极高({score:.1f})，可能存在过度乐观",
                            recommendations=["谨慎操作", "关注回调风险"],
                            adjusted_signals={indicator: {**data, 'score': score * 0.9}}
                        ))
                    elif score <= 5:
                        edge_cases.append(EdgeCaseAnalysis(
                            case_type='extreme_low_score',
                            severity=0.8,
                            description=f"{indicator}指标得分极低({score:.1f})，可能存在过度悲观",
                            recommendations=["关注反弹机会", "控制风险"],
                            adjusted_signals={indicator: {**data, 'score': score + 10}}
                        ))
            
            return edge_cases
            
        except Exception as e:
            logger.error(f"检测极值失败: {e}")
            return []
    
    def _detect_data_anomalies(self, signal_data: Dict[str, Any]) -> List[EdgeCaseAnalysis]:
        """检测数据异常"""
        edge_cases = []
        
        try:
            # 检测缺失数据
            indicators = signal_data.get('indicators', {})
            if not indicators:
                edge_cases.append(EdgeCaseAnalysis(
                    case_type='missing_data',
                    severity=1.0,
                    description="缺少技术指标数据",
                    recommendations=["重新获取数据", "检查数据源"],
                    adjusted_signals={}
                ))
            
            # 检测数据质量问题
            for indicator, data in indicators.items():
                if 'confidence' in data and data['confidence'] < 0.3:
                    edge_cases.append(EdgeCaseAnalysis(
                        case_type='low_confidence',
                        severity=0.6,
                        description=f"{indicator}指标置信度过低({data['confidence']:.2f})",
                        recommendations=["重新计算指标", "检查数据质量"],
                        adjusted_signals={indicator: {**data, 'confidence': 0.3}}
                    ))
            
            return edge_cases
            
        except Exception as e:
            logger.error(f"检测数据异常失败: {e}")
            return []
    
    def _detect_signal_conflicts(self, signal_data: Dict[str, Any]) -> List[EdgeCaseAnalysis]:
        """检测信号冲突"""
        edge_cases = []
        
        try:
            indicators = signal_data.get('indicators', {})
            directions = []
            
            for indicator, data in indicators.items():
                if 'direction' in data:
                    directions.append(data['direction'])
            
            # 检测方向冲突
            unique_directions = list(set(directions))
            if len(unique_directions) > 2:  # 有多个不同方向
                edge_cases.append(EdgeCaseAnalysis(
                    case_type='direction_conflict',
                    severity=0.7,
                    description=f"检测到方向冲突: {unique_directions}",
                    recommendations=["等待更明确信号", "降低仓位"],
                    adjusted_signals={}
                ))
            
            return edge_cases
            
        except Exception as e:
            logger.error(f"检测信号冲突失败: {e}")
            return []
    
    def _detect_timing_issues(self, signal_data: Dict[str, Any]) -> List[EdgeCaseAnalysis]:
        """检测时间问题"""
        edge_cases = []
        
        try:
            # 检测数据时效性
            current_time = datetime.now()
            
            # 这里可以检查数据的更新时间
            # 由于当前数据结构可能没有时间戳，我们跳过这个检查
            
            return edge_cases
            
        except Exception as e:
            logger.error(f"检测时间问题失败: {e}")
            return []
    
    async def _enhance_edge_case_analysis(self, edge_case: EdgeCaseAnalysis, signal_data: Dict[str, Any]) -> EdgeCaseAnalysis:
        """使用AI增强边缘案例分析"""
        try:
            # 构建边缘案例分析提示词
            prompt = f"""
检测到以下边缘案例：
类型: {edge_case.case_type}
严重程度: {edge_case.severity}
描述: {edge_case.description}

请提供专业的分析和建议：
1. 该案例的可能原因
2. 对投资决策的影响
3. 具体的操作建议
4. 风险控制措施

请以简洁明了的方式回答。
"""
            
            # 调用AI进行分析
            ai_response = await self._call_ai_for_sentiment_analysis(prompt)
            
            # 增强建议
            enhanced_recommendations = edge_case.recommendations.copy()
            enhanced_recommendations.append(f"AI建议: {ai_response[:200]}...")
            
            return EdgeCaseAnalysis(
                case_type=edge_case.case_type,
                severity=edge_case.severity,
                description=edge_case.description,
                recommendations=enhanced_recommendations,
                adjusted_signals=edge_case.adjusted_signals
            )
            
        except Exception as e:
            logger.error(f"增强边缘案例分析失败: {e}")
            return edge_case
    
    def _generate_signal_based_warnings(self, analysis_result: Dict[str, Any]) -> List[RiskWarning]:
        """基于信号生成风险警告"""
        warnings = []
        
        try:
            composite_score = analysis_result.get('composite_score', 50.0)
            confidence = analysis_result.get('confidence', 0.5)
            
            # 极端分数警告
            if composite_score >= 90:
                warnings.append(RiskWarning(
                    warning_type='extreme_optimism',
                    severity='high',
                    message=f"信号得分极高({composite_score:.1f})，可能存在过度乐观",
                    affected_indicators=list(analysis_result.get('indicators', {}).keys()),
                    mitigation_suggestions=["谨慎操作", "设置止损", "关注回调风险"]
                ))
            elif composite_score <= 10:
                warnings.append(RiskWarning(
                    warning_type='extreme_pessimism',
                    severity='high',
                    message=f"信号得分极低({composite_score:.1f})，可能存在过度悲观",
                    affected_indicators=list(analysis_result.get('indicators', {}).keys()),
                    mitigation_suggestions=["关注反弹机会", "分批建仓", "控制风险"]
                ))
            
            # 低置信度警告
            if confidence < 0.3:
                warnings.append(RiskWarning(
                    warning_type='low_confidence',
                    severity='medium',
                    message=f"信号置信度过低({confidence:.2f})，建议谨慎操作",
                    affected_indicators=list(analysis_result.get('indicators', {}).keys()),
                    mitigation_suggestions=["等待更明确信号", "降低仓位", "重新评估"]
                ))
            
            return warnings
            
        except Exception as e:
            logger.error(f"生成基于信号的风险警告失败: {e}")
            return []
    
    def _generate_sentiment_based_warnings(self, analysis_result: Dict[str, Any]) -> List[RiskWarning]:
        """基于市场情绪生成风险警告"""
        warnings = []
        
        try:
            sentiment_analysis = analysis_result.get('sentiment_analysis')
            if not sentiment_analysis:
                return warnings
            
            sentiment_score = sentiment_analysis.sentiment_score
            
            # 极端情绪警告
            if sentiment_score >= 0.8:
                warnings.append(RiskWarning(
                    warning_type='extreme_bullish_sentiment',
                    severity='high',
                    message=f"市场情绪极度乐观({sentiment_score:.2f})，注意回调风险",
                    affected_indicators=[],
                    mitigation_suggestions=["关注市场反转信号", "控制仓位", "设置止盈"]
                ))
            elif sentiment_score <= -0.8:
                warnings.append(RiskWarning(
                    warning_type='extreme_bearish_sentiment',
                    severity='high',
                    message=f"市场情绪极度悲观({sentiment_score:.2f})，关注反弹机会",
                    affected_indicators=[],
                    mitigation_suggestions=["寻找超跌机会", "分批建仓", "关注反转信号"]
                ))
            
            return warnings
            
        except Exception as e:
            logger.error(f"生成基于情绪的风险警告失败: {e}")
            return []
    
    def _generate_edge_case_warnings(self, analysis_result: Dict[str, Any]) -> List[RiskWarning]:
        """基于边缘案例生成风险警告"""
        warnings = []
        
        try:
            edge_cases = analysis_result.get('edge_cases', [])
            
            for edge_case in edge_cases:
                if edge_case.severity >= 0.8:
                    warnings.append(RiskWarning(
                        warning_type='severe_edge_case',
                        severity='high',
                        message=f"检测到严重边缘案例: {edge_case.description}",
                        affected_indicators=list(edge_case.adjusted_signals.keys()),
                        mitigation_suggestions=edge_case.recommendations
                    ))
            
            return warnings
            
        except Exception as e:
            logger.error(f"生成基于边缘案例的风险警告失败: {e}")
            return []
    
    async def _enhance_risk_warning(self, warning: RiskWarning, analysis_result: Dict[str, Any]) -> RiskWarning:
        """使用AI增强风险警告"""
        try:
            # 构建风险警告增强提示词
            prompt = f"""
检测到以下风险警告：
类型: {warning.warning_type}
严重程度: {warning.severity}
消息: {warning.message}

请提供专业的风险分析和缓解建议：
1. 该风险的具体影响
2. 可能的后果
3. 具体的缓解措施
4. 监控要点

请以简洁专业的方式回答。
"""
            
            # 调用AI进行增强
            ai_response = await self._call_ai_for_sentiment_analysis(prompt)
            
            # 增强缓解建议
            enhanced_suggestions = warning.mitigation_suggestions.copy()
            enhanced_suggestions.append(f"AI专业建议: {ai_response[:150]}...")
            
            return RiskWarning(
                warning_type=warning.warning_type,
                severity=warning.severity,
                message=warning.message,
                affected_indicators=warning.affected_indicators,
                mitigation_suggestions=enhanced_suggestions
            )
            
        except Exception as e:
            logger.error(f"增强风险警告失败: {e}")
            return warning
    
    def _initialize_edge_case_patterns(self) -> Dict[str, Any]:
        """初始化边缘案例模式"""
        return {
            'extreme_values': {
                'high_threshold': 95,
                'low_threshold': 5
            },
            'confidence_threshold': 0.3,
            'direction_conflict_threshold': 2
        }
    
    def _initialize_risk_thresholds(self) -> Dict[str, float]:
        """初始化风险阈值"""
        return {
            'extreme_score_threshold': 90,
            'low_confidence_threshold': 0.3,
            'sentiment_extreme_threshold': 0.8
        }


# 全局实例
enhanced_ai_analyzer = EnhancedAIAnalyzer()
