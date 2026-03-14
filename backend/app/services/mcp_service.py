"""
MCP (Model Context Protocol) 服务
===============================

集成MCP工具，提供实时网络信息搜索功能
主要用于行业分析时获取最新的市场信息

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-15
"""

import logging
import httpx
import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

class MCPService:
    """MCP服务类"""
    
    def __init__(self):
        self.tavily_api_key = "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"
        self.tavily_base_url = "https://api.tavily.com"
        self.timeout = 30
        self.max_results = 10
        
        logger.info("MCP服务初始化完成")
    
    async def search_industry_info(
        self, 
        industry_name: str, 
        search_depth: str = "basic",
        max_results: int = 10,
        include_domains: Optional[List[str]] = None,
        exclude_domains: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        搜索行业相关信息
        
        Args:
            industry_name: 行业名称
            search_depth: 搜索深度 (basic/advanced)
            max_results: 最大结果数量
            include_domains: 包含的域名列表
            exclude_domains: 排除的域名列表
            
        Returns:
            搜索结果字典
        """
        try:
            logger.info(f"开始搜索行业信息: {industry_name}")
            
            # 构建搜索查询 - 专注于龙头企业和投资价值
            search_queries = [
                f"{industry_name} 龙头企业 投资价值 目标价",
                f"{industry_name} 龙头股票 竞争优势 最新业绩",
                f"{industry_name} 行业估值 投资机会 机构评级",
                f"{industry_name} 龙头公司 财务分析 投资建议"
            ]
            search_query = " ".join(search_queries)
            
            # 构建请求参数
            search_params = {
                "query": search_query,
                "search_depth": search_depth,
                "max_results": min(max_results, 20),  # 限制最大结果数
                "include_answer": True,
                "include_raw_content": True,
                "include_images": False,
                "include_favicon": False
            }
            
            # 添加域名过滤
            if include_domains:
                search_params["include_domains"] = include_domains
            if exclude_domains:
                search_params["exclude_domains"] = exclude_domains
            
            # 执行搜索
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.tavily_base_url}/search",
                    headers={
                        "Authorization": f"Bearer {self.tavily_api_key}",
                        "Content-Type": "application/json"
                    },
                    json=search_params
                )
                
                if response.status_code == 200:
                    search_result = response.json()
                    logger.info(f"搜索完成，获得 {len(search_result.get('results', []))} 个结果")
                    
                    # 处理搜索结果
                    processed_result = self._process_search_results(search_result, industry_name)
                    return processed_result
                else:
                    error_msg = f"搜索请求失败: HTTP {response.status_code}"
                    logger.error(error_msg)
                    return {
                        "success": False,
                        "error": error_msg,
                        "industry_name": industry_name,
                        "timestamp": datetime.now().isoformat()
                    }
                    
        except Exception as e:
            error_msg = f"搜索行业信息失败: {str(e)}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "industry_name": industry_name,
                "timestamp": datetime.now().isoformat()
            }
    
    def _process_search_results(self, search_result: Dict[str, Any], industry_name: str) -> Dict[str, Any]:
        """处理搜索结果"""
        try:
            results = search_result.get("results", [])
            answer = search_result.get("answer", "")
            
            # 提取关键信息
            processed_results = []
            for result in results:
                processed_result = {
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                    "score": result.get("score", 0),
                    "published_date": result.get("published_date", ""),
                    "raw_content": result.get("raw_content", "")[:500] if result.get("raw_content") else ""  # 限制长度
                }
                processed_results.append(processed_result)
            
            # 构建综合信息
            comprehensive_info = {
                "industry_name": industry_name,
                "search_summary": answer,
                "key_findings": self._extract_key_findings(processed_results),
                "market_trends": self._extract_market_trends(processed_results),
                "investment_opportunities": self._extract_investment_opportunities(processed_results),
                "risk_factors": self._extract_risk_factors(processed_results),
                "recent_news": processed_results[:5],  # 最近5条新闻
                "search_timestamp": datetime.now().isoformat()
            }
            
            return {
                "success": True,
                "industry_name": industry_name,
                "comprehensive_info": comprehensive_info,
                "raw_results": processed_results,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"处理搜索结果失败: {e}")
            return {
                "success": False,
                "error": f"处理搜索结果失败: {str(e)}",
                "industry_name": industry_name,
                "timestamp": datetime.now().isoformat()
            }
    
    def _extract_key_findings(self, results: List[Dict[str, Any]]) -> List[str]:
        """提取关键发现"""
        findings = []
        keywords = ["增长", "发展", "趋势", "机会", "挑战", "政策", "技术", "市场"]
        
        for result in results[:3]:  # 只分析前3个结果
            content = result.get("content", "")
            for keyword in keywords:
                if keyword in content:
                    # 提取包含关键词的句子
                    sentences = content.split("。")
                    for sentence in sentences:
                        if keyword in sentence and len(sentence) > 10:
                            findings.append(sentence.strip())
                            break
                    if len(findings) >= 3:  # 最多3个发现
                        break
        
        return findings[:3]
    
    def _extract_market_trends(self, results: List[Dict[str, Any]]) -> List[str]:
        """提取市场趋势"""
        trends = []
        trend_keywords = ["上涨", "下跌", "增长", "下降", "复苏", "调整", "波动"]
        
        for result in results[:3]:
            content = result.get("content", "")
            for keyword in trend_keywords:
                if keyword in content:
                    sentences = content.split("。")
                    for sentence in sentences:
                        if keyword in sentence and len(sentence) > 10:
                            trends.append(sentence.strip())
                            break
                    if len(trends) >= 3:
                        break
        
        return trends[:3]
    
    def _extract_investment_opportunities(self, results: List[Dict[str, Any]]) -> List[str]:
        """提取投资机会"""
        opportunities = []
        opportunity_keywords = ["投资", "机会", "潜力", "前景", "推荐", "看好"]
        
        for result in results[:3]:
            content = result.get("content", "")
            for keyword in opportunity_keywords:
                if keyword in content:
                    sentences = content.split("。")
                    for sentence in sentences:
                        if keyword in sentence and len(sentence) > 10:
                            opportunities.append(sentence.strip())
                            break
                    if len(opportunities) >= 3:
                        break
        
        return opportunities[:3]
    
    def _extract_risk_factors(self, results: List[Dict[str, Any]]) -> List[str]:
        """提取风险因素"""
        risks = []
        risk_keywords = ["风险", "挑战", "困难", "问题", "不确定性", "波动"]
        
        for result in results[:3]:
            content = result.get("content", "")
            for keyword in risk_keywords:
                if keyword in content:
                    sentences = content.split("。")
                    for sentence in sentences:
                        if keyword in sentence and len(sentence) > 10:
                            risks.append(sentence.strip())
                            break
                    if len(risks) >= 3:
                        break
        
        return risks[:3]
    
    async def search_stock_specific_info(
        self, 
        stock_code: str, 
        stock_name: str,
        max_results: int = 5
    ) -> Dict[str, Any]:
        """
        搜索特定股票信息
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            max_results: 最大结果数量
            
        Returns:
            搜索结果字典
        """
        try:
            logger.info(f"开始搜索股票信息: {stock_code} ({stock_name})")
            
            # 构建搜索查询
            search_query = f"{stock_name} {stock_code} 最新消息 财务数据 投资分析 2024 2025"
            
            search_params = {
                "query": search_query,
                "search_depth": "basic",
                "max_results": min(max_results, 10),
                "include_answer": True,
                "include_raw_content": True,
                "include_images": False,
                "include_favicon": False
            }
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.tavily_base_url}/search",
                    headers={
                        "Authorization": f"Bearer {self.tavily_api_key}",
                        "Content-Type": "application/json"
                    },
                    json=search_params
                )
                
                if response.status_code == 200:
                    search_result = response.json()
                    logger.info(f"股票搜索完成，获得 {len(search_result.get('results', []))} 个结果")
                    
                    return {
                        "success": True,
                        "stock_code": stock_code,
                        "stock_name": stock_name,
                        "search_summary": search_result.get("answer", ""),
                        "recent_news": search_result.get("results", [])[:5],
                        "timestamp": datetime.now().isoformat()
                    }
                else:
                    error_msg = f"股票搜索请求失败: HTTP {response.status_code}"
                    logger.error(error_msg)
                    return {
                        "success": False,
                        "error": error_msg,
                        "stock_code": stock_code,
                        "stock_name": stock_name,
                        "timestamp": datetime.now().isoformat()
                    }
                    
        except Exception as e:
            error_msg = f"搜索股票信息失败: {str(e)}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "stock_code": stock_code,
                "stock_name": stock_name,
                "timestamp": datetime.now().isoformat()
            }
    
    async def test_connection(self) -> Dict[str, Any]:
        """测试MCP连接"""
        try:
            logger.info("测试MCP连接")
            
            # 执行简单搜索测试
            test_result = await self.search_industry_info("科技", max_results=1)
            
            if test_result.get("success"):
                return {
                    "success": True,
                    "message": "MCP连接测试成功",
                    "api_key": self.tavily_api_key[:10] + "...",
                    "base_url": self.tavily_base_url,
                    "test_result": test_result
                }
            else:
                return {
                    "success": False,
                    "message": f"MCP连接测试失败: {test_result.get('error')}",
                    "test_result": test_result
                }
                
        except Exception as e:
            logger.error(f"MCP连接测试失败: {e}")
            return {
                "success": False,
                "message": f"MCP连接测试异常: {str(e)}"
            }

# 全局MCP服务实例
mcp_service = MCPService()
