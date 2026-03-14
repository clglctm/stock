"""
AI分析提示词管理
统一管理所有AI分析相关的提示词生成
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

class PromptManager:
    """统一的提示词管理器"""
    
    def __init__(self):
        # 行业ID到中文名称的映射（反向映射）
        self.industry_id_to_name_map = {
            'technology': '科技',
            'military': '军工',
            'energy': '能源',
            'securities': '证券',
            'tourism': '旅游及酒店',
            'banking': '银行',
            'semiconductor': '半导体',
            'battery': '电池',
            'real_estate': '房地产',
            'liquor': '白酒',
            'auto_parts': '汽车零部件',
            'auto_service': '汽车服务',
            'retail': '零售',
            'pharmaceutical': '医药',
            'communication': '通信设备',
            'entertainment': '影视院线',
            'gaming': '游戏',
            'motor': '电机',
            'consumer_electronics': '消费电子',
            'photovoltaic': '光伏设备',
            'insurance': '保险',
            'nonferrous_metals': '有色金属',
            'media': '文化传媒'
        }
        logger.info("提示词管理器初始化完成")
    
    # ==================== 基础模板 ====================
    
    def _get_base_analyst_role(self) -> str:
        """获取基础分析师角色定义"""
        return "你是一位专业的股票分析师，具有丰富的A股市场分析经验，擅长基本面分析、技术面分析和风险评估。"
    
    def _get_industry_analyst_role(self) -> str:
        """获取行业分析师角色定义"""
        return "你是一位专业的中国A股龙头股票投资顾问，专门研究中国A股市场各行业真正的龙头企业，擅长基于基本面分析为中国投资者提供具体的投资建议。"
    
    def _get_output_format_requirements(self) -> str:
        """获取输出格式要求"""
        return """**重要提示：请严格按照Markdown格式输出，确保标题层级正确，内容结构清晰。**
        
**输出格式要求：**
1. 必须包含龙头股票推荐表格
2. 每只股票需要详细的基本面分析
3. 必须提供具体的目标价位和操作建议
4. 风险提示要具体实用"""
    
    def _get_analysis_date(self) -> str:
        """获取分析日期"""
        return datetime.now().strftime('%Y-%m-%d')
    
    def _ensure_chinese_industry_name(self, industry_name: str) -> str:
        """确保行业名称是中文的，如果不是则尝试从映射中获取"""
        # 如果已经是中文，直接返回
        if self._is_chinese_text(industry_name):
            return industry_name
        
        # 尝试从映射中获取中文名称
        chinese_name = self.industry_id_to_name_map.get(industry_name.lower())
        if chinese_name:
            logger.info(f"行业名称映射: {industry_name} -> {chinese_name}")
            return chinese_name
        
        # 如果找不到映射，返回原名称（可能是用户自定义的中文名称）
        logger.warning(f"未找到行业名称映射: {industry_name}")
        return industry_name
    
    def _is_chinese_text(self, text: str) -> bool:
        """检查文本是否包含中文字符"""
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                return True
        return False
    
    def _add_no_think_suffix(self, prompt: str) -> str:
        """在所有提示词末尾添加 /no_think 来关闭大模型的思考功能"""
        return f"{prompt}\n\n/no_think"
    
    # ==================== 股票分析提示词 ====================
    
    def generate_stock_analysis_prompt(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        financial_data: Optional[Dict[str, Any]] = None,
        analysis_type: str = "comprehensive",
        db: Optional[Session] = None,
        thinking_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """生成基础股票分析提示词"""
        
        # 构建深度思考上下文部分（安全版本）
        thinking_section = ""
        try:
            if thinking_context and thinking_context.get("thinking_result"):
                thinking_result = thinking_context["thinking_result"]
                
                thinking_section = f"""
## 🧠 深度思考分析结果

基于Sequential Thinking深度思考框架，已完成以下分析任务：
{thinking_result}

请基于以上深度思考结果，结合实时信息进行最终的AI分析。
"""
            else:
                # 当thinking_context为None时，提供默认的深度分析指导
                thinking_section = """
## 🧠 深度思考分析框架

请采用深度思考的方式进行分析，包括：
1. 多维度分析：从基本面、技术面、市场面等多个角度进行综合分析
2. 风险收益评估：全面评估投资风险和潜在收益
3. 市场环境考量：考虑当前市场环境和宏观经济因素
4. 投资建议：基于分析结果提供具体的投资建议

请确保分析深度和专业性。
"""
        except Exception as e:
            logger.warning(f"处理深度思考上下文时出错: {e}")
            thinking_section = ""
        
        prompt = f"""{self._get_base_analyst_role()}

请对股票代码 {stock_code} 进行全面的投资分析，包括：
1. 基本面分析
2. 技术面分析  
3. 风险评估
4. 投资建议

股票名称: {stock_name or stock_code}
分析类型: {analysis_type}
分析日期: {self._get_analysis_date()}

{thinking_section}

{self._get_output_format_requirements()}"""
        
        return self._add_no_think_suffix(prompt)
    
    def generate_structured_analysis_prompt(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        financial_data: Optional[Dict[str, Any]] = None,
        analysis_type: str = "comprehensive",
        db: Optional[Session] = None
    ) -> str:
        """生成结构化AI股票分析洞察报告提示词"""
        
        prompt = f"""{self._get_base_analyst_role()}

请严格按照以下要求生成一份结构完整、格式规范的《AI股票分析洞察报告》。

{self._get_output_format_requirements()}

**股票基本信息：**
- 股票代码：{stock_code}
- 公司名称：{stock_name or '未知'}
- 分析日期：{self._get_analysis_date()}

## 输出格式要求
请严格按照以下Markdown格式输出，确保结构清晰、内容完整：

### 1. 执行摘要
- 投资建议总结（买入/持有/卖出）
- 目标价位区间
- 投资理由概述
- 主要风险提示

### 2. 基本面分析
- 财务指标分析
- 盈利能力评估
- 成长性分析
- 估值水平评估

### 3. 技术面分析
- 价格趋势分析
- 技术指标解读
- 支撑阻力位分析
- 交易量分析

### 4. 风险评估
- 市场风险
- 行业风险
- 公司特定风险
- 风险控制建议

### 5. 投资建议
- 投资评级
- 目标价位
- 投资时机
- 操作策略"""
        
        return self._add_no_think_suffix(prompt)
    
    def generate_industry_analysis_prompt(
        self,
        industry_name: str,
        analysis_type: str = "comprehensive",
        realtime_info: Optional[Dict[str, Any]] = None,
        thinking_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """生成行业分析专用提示词"""
        
        # 确保行业名称是中文的
        chinese_industry_name = self._ensure_chinese_industry_name(industry_name)
        
        # 构建深度思考上下文部分（完全简化版本，避免递归）
        thinking_section = ""
        if thinking_context is None:
            # 当thinking_context为None时，提供默认的深度思考说明
            thinking_section = f"""
## 🧠 深度思考分析

基于Sequential Thinking深度思考框架，请对{chinese_industry_name}行业进行深度分析：

### 分析要点
- **行业概况分析**：市场规模、主要企业、产业链结构
- **市场环境评估**：政策环境、经济环境、技术环境  
- **发展趋势预测**：短期、中期、长期发展趋势
- **投资机会识别**：细分领域、优质企业、投资时机
- **风险评估**：市场风险、政策风险、技术风险

---
"""
        else:
            # 如果传入了thinking_context，使用简化的处理方式
            try:
                if thinking_context and thinking_context.get("thinking_result"):
                    thinking_result = thinking_context["thinking_result"]
                    
                    # 新的简化数据结构：只包含基本类型
                    if isinstance(thinking_result, dict):
                        task_count = thinking_result.get("task_count", 0)
                        execution_count = thinking_result.get("execution_count", 0)
                        key_findings = thinking_result.get("key_findings", [])
                        
                        thinking_section = f"""
## 🧠 深度思考分析结果

基于Sequential Thinking深度思考框架，已完成{task_count}个分析任务。

### 关键发现
"""
                        
                        # 添加关键发现（已经是简化的字符串列表）
                        if key_findings and isinstance(key_findings, list):
                            for i, finding in enumerate(key_findings[:3], 1):
                                try:
                                    finding_text = str(finding)[:200]  # 再次确保长度限制
                                    if finding_text.strip():
                                        thinking_section += f"{i}. {finding_text}\n"
                                except:
                                    continue
                        else:
                            thinking_section += "- 深度思考分析已完成，为后续分析提供全面洞察\n"
                        
                        thinking_section += "\n---\n"
            except Exception as e:
                logger.error(f"处理深度思考上下文时出错: {e}", exc_info=True)
                thinking_section = ""  # 出错时直接跳过这部分
        
        # 构建实时信息部分（安全版本）
        realtime_section = ""
        try:
            if realtime_info and isinstance(realtime_info, dict) and realtime_info.get("success"):
                comprehensive_info = realtime_info.get("comprehensive_info", {})
                if comprehensive_info and isinstance(comprehensive_info, dict):
                    # 安全获取市场概况
                    search_summary = str(comprehensive_info.get('search_summary', '暂无最新信息'))[:500]
                    
                    realtime_section = f"""
## 📊 最新市场信息背景

### 市场概况
{search_summary}

### 🔍 关键发现
{self._format_list_items(comprehensive_info.get('key_findings', []))}

### 📈 市场趋势
{self._format_list_items(comprehensive_info.get('market_trends', []))}

### 💡 投资机会
{self._format_list_items(comprehensive_info.get('investment_opportunities', []))}

### ⚠️ 风险因素
{self._format_list_items(comprehensive_info.get('risk_factors', []))}

---
"""
        except Exception as e:
            logger.warning(f"处理实时信息时出错: {e}")
            realtime_section = ""
        
        prompt = f"""{self._get_industry_analyst_role()}

{thinking_section}

{realtime_section}

请针对 **{chinese_industry_name}** 行业进行中国A股龙头股票投资分析，识别该行业在中国A股市场中的真正龙头企业，并给出具体的投资建议。

{self._get_output_format_requirements()}

## 分析要求

### 1. 中国A股行业龙头识别
- 在中国A股市场市值排名前5的企业
- 营收规模和市场份额分析（重点关注中国市场）
- 盈利能力和财务稳健性评估
- 技术壁垒和品牌护城河分析
- 符合中国A股上市标准和要求

### 2. 中国A股龙头股票推荐（3-5只）
**筛选标准：**
- 在中国A股市场真正的行业龙头地位（不仅仅是市值最大）
- 核心竞争优势明显，在中国市场具有领导地位
- 财务指标优秀（ROE、净利润率、负债率等）
- 估值水平合理或偏低（基于A股市场估值体系）
- 成长性和发展潜力（重点关注中国市场需求）

**每只股票分析内容：**
- 在中国A股市场的龙头地位具体体现
- 核心竞争优势分析（重点关注在中国市场的竞争优势）
- 财务指标评估（营收、净利润、ROE、负债率等）
- 估值水平分析（PE、PB、PEG等，基于A股市场估值标准）

### 3. 投资建议
- 基于A股市场特点的目标价位计算依据和方法
- 具体操作建议（买入/持有/观望）
- 介入时机和分批建仓策略
- 止损和止盈设置

### 4. 风险控制
- 个股特定风险分析
- 中国A股市场特有的行业周期风险
- 中国政策变化对行业的影响风险
- A股市场情绪和流动性风险

**重要提示：**
1. **专注于中国A股市场**：所有分析必须基于中国A股市场的股票，不包含港股、美股或其他海外市场
2. 重点关注真正的行业龙头，而非仅仅是市值最大的公司
3. 必须提供具体的目标价位和操作建议（基于A股市场特点）
4. 基于基本面分析，结合A股市场估值水平给出投资判断
5. 风险提示要具体、实用，重点关注中国A股市场特有风险
6. 输出格式要规范，包含推荐表格和详细分析
7. 在分析中适当引用上述深度思考的关键发现和市场趋势

**输出格式要求：**
请按照以下格式输出分析结果：

## 🏆 中国A股行业龙头股票推荐

| 排名 | 股票代码 | 名称 | 龙头地位 | 竞争优势 | 当前价 | 目标价 | 操作建议 | 风险等级 | 推荐理由 |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|

### 📊 详细分析
（为每只推荐股票提供详细的基本面分析、竞争优势、目标价位计算依据等）

请开始分析 {chinese_industry_name} 行业板块的中国A股龙头企业。"""
        
        return self._add_no_think_suffix(prompt)
    
    def _format_list_items(self, items: List[str]) -> str:
        """格式化列表项（安全版本）"""
        try:
            if not items or not isinstance(items, list):
                return "- 暂无相关信息"
            # 限制数量和长度，避免数据过大
            formatted_items = []
            for item in items[:3]:  # 最多3条，进一步减少
                try:
                    # 确保item是基本类型，避免循环引用
                    if hasattr(item, '__dict__'):
                        item_text = str(item)[:100]  # 进一步减少长度
                    else:
                        item_text = str(item)[:100]
                    formatted_items.append(f"- {item_text}")
                except Exception:
                    continue
            return "\n".join(formatted_items) if formatted_items else "- 暂无相关信息"
        except Exception as e:
            logger.warning(f"格式化列表项时出错: {e}")
            return "- 暂无相关信息"
    
    def _format_news_items(self, news_items: List[Dict[str, Any]]) -> str:
        """格式化新闻项"""
        if not news_items:
            return "- 暂无最新资讯"
        
        formatted_news = []
        for i, news in enumerate(news_items[:3], 1):  # 只显示前3条
            title = news.get("title", "无标题")
            url = news.get("url", "")
            content = news.get("content", "")[:100] + "..." if news.get("content") else ""
            
            formatted_news.append(f"{i}. **{title}**\n   - {content}\n   - 来源: {url}")
        
        return "\n\n".join(formatted_news)
    
    # ==================== 技术分析提示词 ====================
    
    def generate_technical_analysis_prompt(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        technical_data: Optional[Dict[str, Any]] = None
    ) -> str:
        """生成技术分析提示词"""
        
        prompt = f"""{self._get_base_analyst_role()}

请对股票 {stock_code} ({stock_name or '未知'}) 进行专业的技术分析。

{self._get_output_format_requirements()}

## 技术分析要求

### 1. 价格趋势分析
- 短期、中期、长期趋势判断
- 支撑位和阻力位识别
- 趋势线分析

### 2. 技术指标分析
- 移动平均线系统
- MACD指标分析
- RSI相对强弱指标
- 布林带分析
- 成交量分析

### 3. 形态分析
- K线形态识别
- 反转形态分析
- 持续形态分析

### 4. 技术面结论
- 技术面评级
- 买卖时机建议
- 止损止盈位设置
- 风险控制建议

分析日期: {self._get_analysis_date()}"""
        
        return self._add_no_think_suffix(prompt)

    # ==================== 风险评估提示词 ====================
    
    def generate_risk_assessment_prompt(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        risk_factors: Optional[List[str]] = None
    ) -> str:
        """生成风险评估提示词"""
        
        prompt = f"""{self._get_base_analyst_role()}

请对股票 {stock_code} ({stock_name or '未知'}) 进行全面的风险评估。

{self._get_output_format_requirements()}

## 风险评估要求

### 1. 市场风险
- 系统性风险分析
- 市场波动风险
- 流动性风险

### 2. 行业风险
- 行业周期性风险
- 政策风险
- 技术变革风险
- 竞争风险

### 3. 公司特定风险
- 经营风险
- 财务风险
- 管理风险
- 业务风险

### 4. 风险控制建议
- 风险等级评估
- 风险控制措施
- 投资组合建议
- 监控指标设置

分析日期: {self._get_analysis_date()}"""
        
        return self._add_no_think_suffix(prompt)
    
# 全局提示词管理器实例
prompt_manager = PromptManager()
