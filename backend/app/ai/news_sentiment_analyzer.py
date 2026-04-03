"""
新闻情感分析器
==============

使用 LLM 进行深度金融新闻情感分析

功能：
1. 多维度情感分析（情感倾向、影响程度、影响时长）
2. 关键因素提取
3. 支持 DeepSeek/QWEN 模型
4. 降级到关键词分析

作者: 股票分析大师团队
版本: v1.0
创建时间: 2026-03-28
"""

import logging
import json
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


class NewsSentimentAnalyzer:
    """新闻情感分析器"""

    # 金融情感分析提示词模板
    SENTIMENT_PROMPT = """你是一位专业的财经新闻情感分析师。请分析以下股票新闻的情感倾向。

## 新闻内容
标题: {title}
内容: {content}
股票: {stock_code} {stock_name}

## 分析要求
请严格按照以下JSON格式输出分析结果，不要包含其他任何内容:
{{
    "sentiment_score": <float, -1.0到1.0, 负面到正面>,
    "sentiment_label": "<positive|negative|neutral>",
    "confidence": <float, 0.0到1.0, 置信度>,
    "impact_level": "<high|medium|low, 对股价影响程度>",
    "impact_duration": "<short|medium|long, 影响持续时间>",
    "key_factors": ["<关键因素1>", "<关键因素2>"],
    "reasoning": "<简短的情感判断理由>"
}}

## 评分标准

### sentiment_score (情感分数):
- 0.8~1.0: 重大利好 (业绩暴增、重大合同、政策支持、并购重组)
- 0.3~0.8: 一般利好 (营收增长、市场份额提升、获得订单)
- -0.3~0.3: 中性 (常规公告、人事变动、日常经营)
- -0.8~-0.3: 一般利空 (业绩下滑、监管问询、减持公告)
- -1.0~-0.8: 重大利空 (财务造假、重大诉讼、退市风险、立案调查)

### impact_level (影响程度):
- high: 直接影响股价 >5%
- medium: 可能影响股价 2-5%
- low: 影响股价 <2%

### impact_duration (影响时长):
- short: 1-3个交易日
- medium: 1-4周
- long: 超过1个月

### confidence (置信度):
- 0.8-1.0: 新闻内容明确，情感判断非常确定
- 0.5-0.8: 新闻内容较为明确，情感判断较为确定
- 0.3-0.5: 新闻内容模糊或存在多种解读可能
- 0.0-0.3: 新闻内容极不明确，情感判断不确定

请直接输出JSON，不要有任何其他文字或解释。"""

    def __init__(self):
        """初始化分析器"""
        self.max_content_length = 2000  # 限制内容长度
        self._services = {}  # 延迟加载服务
        logger.info("新闻情感分析器初始化完成")

    def _get_deepseek_service(self):
        """延迟获取 DeepSeek 服务"""
        if 'deepseek' not in self._services:
            from app.ai.deepseek_service import deepseek_service
            self._services['deepseek'] = deepseek_service
        return self._services['deepseek']

    def _get_qwen_service(self):
        """延迟获取 QWEN 服务"""
        if 'qwen' not in self._services:
            from app.ai.qwen_service import qwen_service
            self._services['qwen'] = qwen_service
        return self._services['qwen']

    async def analyze(
        self,
        title: str,
        content: str,
        stock_code: str = "",
        stock_name: str = "",
        model: str = "deepseek"
    ) -> Dict[str, Any]:
        """
        使用 LLM 分析新闻情感

        Args:
            title: 新闻标题
            content: 新闻内容
            stock_code: 股票代码
            stock_name: 股票名称
            model: 使用的模型 (deepseek/qwen)

        Returns:
            分析结果字典
        """
        try:
            # 截断过长的内容
            truncated_content = content[:self.max_content_length] if content else ""

            # 构建提示词
            prompt = self.SENTIMENT_PROMPT.format(
                title=title or "无标题",
                content=truncated_content or "无内容",
                stock_code=stock_code,
                stock_name=stock_name or stock_code
            )

            # 选择服务
            if model == "qwen":
                service = self._get_qwen_service()
            else:
                service = self._get_deepseek_service()

            # 调用 LLM API
            response = await service._call_deepseek_api(prompt) if model == "deepseek" else await service._call_qwen_api(prompt)

            # 解析结果
            result = self._parse_response(response)

            # 添加元数据
            result['analyzed_by'] = 'llm'
            result['model'] = model
            result['timestamp'] = datetime.now().isoformat()

            logger.info(f"LLM情感分析完成: {stock_code} - {result['sentiment_label']}")
            return result

        except Exception as e:
            logger.error(f"LLM情感分析失败: {e}")
            # 返回默认值
            return self._get_default_result()

    async def analyze_batch(
        self,
        news_list: List[Dict[str, Any]],
        model: str = "deepseek",
        use_fallback: bool = True
    ) -> List[Dict[str, Any]]:
        """
        批量分析新闻情感

        Args:
            news_list: 新闻列表，每项包含 title, content, stock_code, stock_name
            model: 使用的模型
            use_fallback: 是否在 LLM 失败时使用关键词分析

        Returns:
            分析结果列表
        """
        results = []

        for news in news_list:
            try:
                result = await self.analyze(
                    title=news.get('title', ''),
                    content=news.get('content', ''),
                    stock_code=news.get('stock_code', ''),
                    stock_name=news.get('stock_name', ''),
                    model=model
                )

                # 如果 LLM 失败且允许降级
                if use_fallback and result.get('analyzed_by') == 'fallback':
                    result = await self._keyword_fallback(
                        title=news.get('title', ''),
                        content=news.get('content', '')
                    )

                results.append(result)

            except Exception as e:
                logger.error(f"批量分析失败: {e}")
                results.append(self._get_default_result())

        return results

    async def analyze_with_fallback(
        self,
        title: str,
        content: str,
        stock_code: str = "",
        stock_name: str = "",
        model: str = "deepseek"
    ) -> Dict[str, Any]:
        """
        带降级策略的情感分析

        先尝试 LLM 分析，失败则降级到关键词分析

        Args:
            title: 新闻标题
            content: 新闻内容
            stock_code: 股票代码
            stock_name: 股票名称
            model: 使用的模型

        Returns:
            分析结果
        """
        try:
            # 尝试 LLM 分析
            result = await self.analyze(
                title=title,
                content=content,
                stock_code=stock_code,
                stock_name=stock_name,
                model=model
            )

            # 如果成功，返回结果
            if result.get('analyzed_by') != 'fallback':
                return result

            # 降级到关键词分析
            logger.info(f"LLM 分析失败，降级到关键词分析: {stock_code}")
            return await self._keyword_fallback(title=title, content=content)

        except Exception as e:
            logger.error(f"情感分析完全失败: {e}")
            return self._get_default_result()

    async def _keyword_fallback(self, title: str, content: str) -> Dict[str, Any]:
        """
        关键词分析降级方案

        Args:
            title: 新闻标题
            content: 新闻内容

        Returns:
            分析结果
        """
        # 积极关键词
        positive_keywords = [
            '利好', '上涨', '增长', '突破', '创新高', '盈利', '业绩优异',
            '营收增长', '订单增加', '市场份额提升', '超预期', '大幅增长',
            '积极', '强势', '看涨', '牛市', '复苏', '景气', '繁荣', '领先',
            '优势', '机遇', '成功', '分红', '回购', '增持'
        ]

        # 消极关键词
        negative_keywords = [
            '利空', '下跌', '亏损', '暴跌', '业绩下滑', '营收下降',
            '订单减少', '市场份额下降', '低于预期', '大幅下跌',
            '消极', '弱势', '看跌', '创新低', '熊市', '衰退',
            '萧条', '低迷', '落后', '劣势', '风险', '失败', '危机',
            '调查', '处罚', '诉讼', '违规', '丑闻', '警告', '下调', '减持'
        ]

        # 合并标题和内容
        text = f"{title} {content}"

        # 统计关键词
        positive_count = sum(1 for kw in positive_keywords if kw in text)
        negative_count = sum(1 for kw in negative_keywords if kw in text)

        # 计算情感分数
        total_keywords = positive_count + negative_count
        if total_keywords == 0:
            sentiment_score = 0.0
            sentiment_label = 'neutral'
            confidence = 0.3
        else:
            sentiment_score = (positive_count - negative_count) / total_keywords
            confidence = min(0.7, 0.3 + (total_keywords / 20))

            if sentiment_score > 0.2:
                sentiment_label = 'positive'
            elif sentiment_score < -0.2:
                sentiment_label = 'negative'
            else:
                sentiment_label = 'neutral'

        # 提取匹配的关键词
        matched_keywords = []
        for kw in positive_keywords + negative_keywords:
            if kw in text:
                matched_keywords.append(kw)

        # 根据情感强度判断影响程度
        if abs(sentiment_score) > 0.5:
            impact_level = 'high'
        elif abs(sentiment_score) > 0.3:
            impact_level = 'medium'
        else:
            impact_level = 'low'

        return {
            'sentiment_score': round(sentiment_score, 2),
            'sentiment_label': sentiment_label,
            'confidence': round(confidence, 2),
            'impact_level': impact_level,
            'impact_duration': 'short',  # 关键词分析无法判断时长
            'key_factors': matched_keywords[:5],
            'reasoning': f"基于关键词分析，匹配到 {total_keywords} 个情感关键词",
            'analyzed_by': 'keyword',
            'timestamp': datetime.now().isoformat()
        }

    def _parse_response(self, response: str) -> Dict[str, Any]:
        """
        解析 LLM 响应

        Args:
            response: LLM 返回的原始响应

        Returns:
            解析后的结果字典
        """
        try:
            # 尝试提取 JSON
            cleaned = response.strip()

            # 移除可能的 markdown 代码块标记
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            elif cleaned.startswith("```"):
                cleaned = cleaned[3:]

            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]

            cleaned = cleaned.strip()

            # 尝试解析 JSON
            result = json.loads(cleaned)

            # 验证和规范化结果
            return {
                'sentiment_score': self._validate_score(result.get('sentiment_score', 0)),
                'sentiment_label': self._normalize_label(result.get('sentiment_label', 'neutral')),
                'confidence': self._validate_confidence(result.get('confidence', 0.5)),
                'impact_level': self._validate_impact_level(result.get('impact_level', 'medium')),
                'impact_duration': self._validate_impact_duration(result.get('impact_duration', 'short')),
                'key_factors': self._validate_key_factors(result.get('key_factors', [])),
                'reasoning': self._validate_reasoning(result.get('reasoning', ''))
            }

        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析失败: {e}, 响应: {response[:200]}")
            return self._get_default_result()

        except Exception as e:
            logger.error(f"解析 LLM 响应失败: {e}")
            return self._get_default_result()

    def _validate_score(self, score: Any) -> float:
        """验证情感分数"""
        try:
            score = float(score)
            return max(-1.0, min(1.0, score))
        except:
            return 0.0

    def _validate_confidence(self, confidence: Any) -> float:
        """验证置信度"""
        try:
            confidence = float(confidence)
            return max(0.0, min(1.0, confidence))
        except:
            return 0.5

    def _normalize_label(self, label: Any) -> str:
        """标准化情感标签"""
        if not label:
            return 'neutral'

        label = str(label).lower().strip()

        if label in ['positive', '利好', '正面', 'bullish']:
            return 'positive'
        elif label in ['negative', '利空', '负面', 'bearish']:
            return 'negative'

        return 'neutral'

    def _validate_impact_level(self, level: Any) -> str:
        """验证影响程度"""
        if not level:
            return 'medium'

        level = str(level).lower().strip()

        if level in ['high', '高', '重大']:
            return 'high'
        elif level in ['low', '低', '轻微']:
            return 'low'

        return 'medium'

    def _validate_impact_duration(self, duration: Any) -> str:
        """验证影响时长"""
        if not duration:
            return 'short'

        duration = str(duration).lower().strip()

        if duration in ['long', '长', '长期']:
            return 'long'
        elif duration in ['medium', '中', '中期']:
            return 'medium'

        return 'short'

    def _validate_key_factors(self, factors: Any) -> List[str]:
        """验证关键因素"""
        if not factors:
            return []

        if isinstance(factors, list):
            return [str(f)[:50] for f in factors[:5]]

        if isinstance(factors, str):
            return [factors[:50]]

        return []

    def _validate_reasoning(self, reasoning: Any) -> str:
        """验证分析理由"""
        if not reasoning:
            return ''

        return str(reasoning)[:500]

    def _get_default_result(self) -> Dict[str, Any]:
        """获取默认结果"""
        return {
            'sentiment_score': 0.0,
            'sentiment_label': 'neutral',
            'confidence': 0.3,
            'impact_level': 'low',
            'impact_duration': 'short',
            'key_factors': [],
            'reasoning': '分析失败，使用默认值',
            'analyzed_by': 'fallback',
            'timestamp': datetime.now().isoformat()
        }


# 全局实例
news_sentiment_analyzer = NewsSentimentAnalyzer()
