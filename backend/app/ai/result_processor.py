"""
AI分析结果处理器
解析AI输出，提取结构化数据
"""

import json
import re
import logging
from typing import Dict, Any, Optional, Union
from datetime import datetime

logger = logging.getLogger(__name__)

class AnalysisResultProcessor:
    """AI分析结果处理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def process_analysis_result(self, raw_result: str) -> Dict[str, Any]:
        """处理AI分析结果，提取结构化数据"""
        try:
            # 尝试提取JSON部分
            json_data = self._extract_json_from_result(raw_result)
            
            # 验证和清理数据
            cleaned_data = self._clean_and_validate_data(json_data)
            
            # 增强数据结构
            enhanced_data = self._enhance_data_structure(cleaned_data)
            
            return {
                "success": True,
                "structured_data": enhanced_data,
                "raw_markdown": raw_result,
                "format": "hybrid",
                "processed_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"结果处理失败: {e}")
            return {
                "success": False,
                "structured_data": None,
                "raw_markdown": raw_result,
                "format": "legacy",
                "error": str(e),
                "processed_at": datetime.now().isoformat()
            }
    
    def _extract_json_from_result(self, result: str) -> Dict[str, Any]:
        """从结果中提取JSON数据"""
        # 查找JSON代码块
        json_match = re.search(r'```json\s*(.*?)\s*```', result, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
            return json.loads(json_str)
        
        # 查找行内JSON（更宽松的匹配）
        json_match = re.search(r'\{.*\}', result, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass
        
        raise ValueError("未找到有效的JSON数据")
    
    def _clean_and_validate_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """清理和验证数据结构"""
        # 定义必需字段
        required_fields = {
            "summary": ["investment_recommendation", "target_price_range"],
            "financial_metrics": [],
            "risk_assessment": ["overall_risk"],
            "investment_strategy": [],
            "sections": []
        }
        
        # 验证必需字段
        for field, required_keys in required_fields.items():
            if field not in data:
                data[field] = {}
            if isinstance(data[field], dict):
                for key in required_keys:
                    if key not in data[field]:
                        data[field][key] = "N/A"
        
        # 清理数值字段
        if "financial_metrics" in data:
            data["financial_metrics"] = self._clean_numeric_data(data["financial_metrics"])
        
        # 清理风险评分
        if "risk_assessment" in data:
            data["risk_assessment"] = self._clean_risk_assessment(data["risk_assessment"])
        
        # 清理章节数据
        if "sections" in data and isinstance(data["sections"], list):
            data["sections"] = self._clean_sections_data(data["sections"])
        
        return data
    
    def _clean_numeric_data(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """清理数值型数据"""
        cleaned = {}
        numeric_fields = [
            "roe", "roa", "debt_ratio", "current_ratio", 
            "gross_margin", "net_margin", "revenue_growth", "profit_growth"
        ]
        
        for field in numeric_fields:
            if field in metrics:
                value = metrics[field]
                if isinstance(value, (int, float)):
                    cleaned[field] = round(float(value), 2)
                elif isinstance(value, str):
                    # 尝试从字符串中提取数字
                    num_match = re.search(r'(\d+\.?\d*)', value)
                    if num_match:
                        cleaned[field] = round(float(num_match.group(1)), 2)
                    else:
                        cleaned[field] = None
                else:
                    cleaned[field] = None
            else:
                cleaned[field] = None
        
        return cleaned
    
    def _clean_risk_assessment(self, assessment: Dict[str, Any]) -> Dict[str, Any]:
        """清理风险评估数据"""
        cleaned = assessment.copy()
        
        # 标准化风险等级
        risk_levels = {"低": "low", "中": "medium", "高": "high"}
        if "overall_risk" in cleaned:
            risk_text = cleaned["overall_risk"]
            for chinese, english in risk_levels.items():
                if chinese in risk_text:
                    cleaned["overall_risk"] = english
                    break
        
        # 清理风险因素
        if "risk_factors" in cleaned and isinstance(cleaned["risk_factors"], list):
            cleaned_factors = []
            for factor in cleaned["risk_factors"]:
                if isinstance(factor, dict):
                    cleaned_factor = factor.copy()
                    # 标准化风险等级
                    if "level" in cleaned_factor:
                        level_text = cleaned_factor["level"]
                        for chinese, english in risk_levels.items():
                            if chinese in level_text:
                                cleaned_factor["level"] = english
                                break
                    # 确保数值型字段
                    if "score" in cleaned_factor:
                        try:
                            cleaned_factor["score"] = float(cleaned_factor["score"])
                        except (ValueError, TypeError):
                            cleaned_factor["score"] = 1.0
                    cleaned_factors.append(cleaned_factor)
            cleaned["risk_factors"] = cleaned_factors
        
        # 计算总体风险评分
        if "risk_score" not in cleaned:
            cleaned["risk_score"] = self._calculate_overall_risk_score(cleaned.get("risk_factors", []))
        
        return cleaned
    
    def _calculate_overall_risk_score(self, risk_factors: list) -> float:
        """计算总体风险评分"""
        if not risk_factors:
            return 2.0  # 默认中等风险
        
        total_score = 0
        valid_factors = 0
        
        for factor in risk_factors:
            if isinstance(factor, dict) and "score" in factor:
                try:
                    total_score += float(factor["score"])
                    valid_factors += 1
                except (ValueError, TypeError):
                    continue
        
        if valid_factors == 0:
            return 2.0
        
        return round(total_score / valid_factors, 1)
    
    def _clean_sections_data(self, sections: list) -> list:
        """清理章节数据"""
        cleaned_sections = []
        
        for section in sections:
            if isinstance(section, dict):
                cleaned_section = section.copy()
                
                # 确保必需字段
                if "id" not in cleaned_section:
                    cleaned_section["id"] = self._generate_section_id(cleaned_section.get("title", ""))
                
                if "priority" not in cleaned_section:
                    cleaned_section["priority"] = "中"
                
                # 标准化优先级
                priority_map = {"高": "high", "中": "medium", "低": "low"}
                if "priority" in cleaned_section:
                    priority_text = cleaned_section["priority"]
                    for chinese, english in priority_map.items():
                        if chinese in priority_text:
                            cleaned_section["priority"] = english
                            break
                
                cleaned_sections.append(cleaned_section)
        
        return cleaned_sections
    
    def _generate_section_id(self, title: str) -> str:
        """生成章节ID"""
        if not title:
            return "unknown"
        
        # 简单的ID生成逻辑
        id_mapping = {
            "执行摘要": "executive_summary",
            "财务健康度分析": "financial_analysis", 
            "估值水平评估": "valuation",
            "技术面分析": "technical_analysis",
            "行业与宏观环境": "industry_analysis",
            "风险因素识别": "risk_analysis",
            "投资策略建议": "investment_strategy",
            "情景分析": "scenario_analysis",
            "关键监控指标": "monitoring_indicators",
            "投资适合性评估": "suitability_assessment"
        }
        
        for chinese, english in id_mapping.items():
            if chinese in title:
                return english
        
        # 如果没有匹配，使用拼音或简单的转换
        return title.lower().replace(" ", "_").replace("，", "").replace("。", "")
    
    def _enhance_data_structure(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """增强数据结构"""
        enhanced = data.copy()
        
        # 添加元数据
        enhanced["metadata"] = {
            "version": "1.0",
            "processed_at": datetime.now().isoformat(),
            "format_type": "structured_analysis"
        }
        
        # 增强摘要数据
        if "summary" in enhanced:
            summary = enhanced["summary"]
            
            # 标准化投资建议
            if "investment_recommendation" in summary:
                rec_text = summary["investment_recommendation"]
                if "买入" in rec_text:
                    summary["investment_recommendation"] = "buy"
                elif "卖出" in rec_text:
                    summary["investment_recommendation"] = "sell"
                else:
                    summary["investment_recommendation"] = "hold"
            
            # 标准化置信度
            if "confidence_level" in summary:
                conf_text = summary["confidence_level"]
                if "高" in conf_text:
                    summary["confidence_level"] = "high"
                elif "低" in conf_text:
                    summary["confidence_level"] = "low"
                else:
                    summary["confidence_level"] = "medium"
        
        # 增强投资策略数据
        if "investment_strategy" in enhanced:
            strategy = enhanced["investment_strategy"]
            
            # 提取价格数字
            if "buy_price_range" in strategy:
                strategy["buy_price_range"] = self._extract_price_range(strategy["buy_price_range"])
            
            if "sell_price_target" in strategy:
                strategy["sell_price_target"] = self._extract_single_price(strategy["sell_price_target"])
            
            if "stop_loss_price" in strategy:
                strategy["stop_loss_price"] = self._extract_single_price(strategy["stop_loss_price"])
        
        return enhanced
    
    def _extract_price_range(self, price_text: str) -> Dict[str, float]:
        """提取价格区间"""
        if not isinstance(price_text, str):
            return {"min": None, "max": None}
        
        # 查找价格区间模式
        range_match = re.search(r'(\d+\.?\d*)\s*[-~至]\s*(\d+\.?\d*)', price_text)
        if range_match:
            return {
                "min": float(range_match.group(1)),
                "max": float(range_match.group(2))
            }
        
        return {"min": None, "max": None}
    
    def _extract_single_price(self, price_text: str) -> float:
        """提取单个价格"""
        if not isinstance(price_text, str):
            return None
        
        # 查找价格数字
        price_match = re.search(r'(\d+\.?\d*)', price_text)
        if price_match:
            return float(price_match.group(1))
        
        return None
    
    def is_structured_result(self, raw_result: str) -> bool:
        """判断是否为结构化结果"""
        try:
            self._extract_json_from_result(raw_result)
            return True
        except:
            return False
    
    def get_legacy_result(self, raw_result: str) -> str:
        """获取传统格式结果（移除JSON部分）"""
        try:
            # 移除JSON代码块
            cleaned = re.sub(r'```json\s*.*?\s*```', '', raw_result, flags=re.DOTALL)
            # 移除可能的JSON行
            lines = cleaned.split('\n')
            filtered_lines = []
            skip_json = False
            
            for line in lines:
                if line.strip().startswith('{') and '"summary"' in line:
                    skip_json = True
                    continue
                if skip_json and line.strip().startswith('}'):
                    skip_json = False
                    continue
                if not skip_json:
                    filtered_lines.append(line)
            
            return '\n'.join(filtered_lines).strip()
        except:
            return raw_result

# 全局结果处理器实例
result_processor = AnalysisResultProcessor()