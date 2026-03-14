"""
AI智能分析服务
===============

这是股票分析大师系统的AI分析核心服务，负责：
1. 集成多种AI模型（DeepSeek、QWEN等）
2. 提供统一的股票分析接口
3. 智能提示词生成和优化
4. 流式分析结果处理
5. 分析结果后处理和增强

核心功能：
- 多模型支持：DeepSeek（主要）、QWEN（备用）
- 智能分析：基于财务数据和技术指标的综合分析
- 流式输出：实时显示分析过程，类似主流AI网站
- 无条件分析：无论数据是否可用都能进行分析
- 结果增强：情感分析、风险评估、技术验证

分析类型：
- comprehensive: 综合分析（技术面+基本面）
- technical: 技术分析（MA、RSI、MACD等）
- fundamental: 基本面分析（财务指标分析）
- sentiment: 市场情绪分析

作者: 股票分析大师团队
版本: v3.0
创建时间: 2025-01-14
"""
import logging
import asyncio
from typing import Dict, Any, Optional, AsyncGenerator
from datetime import datetime
from sqlalchemy.orm import Session

from app.ai.deepseek_service import deepseek_service
from app.core.config_manager import ConfigManager

logger = logging.getLogger(__name__)

class AIService:
    """AI服务"""
    
    def __init__(self):
        # 使用全局配置管理器实例，确保配置一致性
        from app.core.config_manager import config_manager
        self.config_manager = config_manager
        # 从配置管理器获取选择的模型，默认为deepseek
        ai_config = self.config_manager.get_ai_config()
        self.selected_model = ai_config.get('selected_model', 'deepseek')
        self.deepseek_service = deepseek_service
        logger.info(f"AI服务初始化完成，当前模型: {self.selected_model}")
    
    async def analyze_stock(
        self,
        stock_code: str,
        stock_data: Optional[Dict[str, Any]] = None,
        stock_name: Optional[str] = None,
        analysis_type: str = "comprehensive",
        model: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """分析股票"""
        try:
            # 使用指定的模型或默认模型
            target_model = model or self.selected_model
            
            logger.info(f"开始AI分析: {stock_code}, 模型: {target_model}")
            
            # 根据模型选择服务
            if target_model == "deepseek":
                result = await self.deepseek_service.analyze_stock(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    financial_data=stock_data,
                    analysis_type=analysis_type,
                    db=db
                )
            else:
                # 其他模型的处理（如qwen）
                result = await self._analyze_with_other_model(
                    stock_code=stock_code,
                    stock_data=stock_data,
                    stock_name=stock_name,
                    analysis_type=analysis_type,
                    model=target_model
                )
            
            logger.info(f"AI分析完成: {stock_code}")
            return result
            
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            return {
                "stock_code": stock_code,
                "stock_name": stock_name or stock_code,
                "error": str(e),
                "summary": "分析失败",
                "recommendation": "请重试或联系技术支持",
                "confidence": 0.0,
                "risk_level": "未知",
                "model": target_model,
                "timestamp": datetime.now().isoformat(),
                "data_available": stock_data is not None
            }
    
    async def analyze_stock_stream(
        self,
        stock_code: str,
        stock_data: Optional[Dict[str, Any]] = None,
        stock_name: Optional[str] = None,
        analysis_type: str = "comprehensive",
        model: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """流式分析股票"""
        try:
            # 使用指定的模型或默认模型
            target_model = model or self.selected_model
            
            logger.info(f"开始流式AI分析: {stock_code}, 模型: {target_model}")
            
            # 根据模型选择服务
            if target_model == "deepseek":
                async for chunk in self.deepseek_service.analyze_stock_stream(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    financial_data=stock_data,
                    analysis_type=analysis_type
                ):
                    yield chunk
            else:
                # 其他模型的流式处理
                async for chunk in self._analyze_stream_with_other_model(
                    stock_code=stock_code,
                    stock_data=stock_data,
                    stock_name=stock_name,
                    analysis_type=analysis_type,
                    model=target_model
                ):
                    yield chunk
                    
        except Exception as e:
            logger.error(f"流式AI分析失败: {e}")
            yield f"流式分析失败: {str(e)}"
    
    async def analyze_stock_with_prompt(
        self,
        prompt: str,
        model: str = "deepseek"
    ) -> Dict[str, Any]:
        """使用自定义提示词进行股票分析"""
        try:
            logger.info(f"使用自定义提示词进行分析 - 模型: {model}")
            
            # 根据模型选择服务
            if model == "deepseek":
                result = await self.deepseek_service.analyze_with_prompt(prompt)
                return result
            else:
                # 其他模型的处理
                logger.warning(f"模型 {model} 暂不支持自定义提示词，使用DeepSeek")
                result = await self.deepseek_service.analyze_with_prompt(prompt)
                return result
                
        except Exception as e:
            logger.error(f"自定义提示词分析失败: {e}")
            return {
                "success": False,
                "content": f"分析失败: {str(e)}",
                "model": model,
                "timestamp": datetime.now().isoformat()
            }
    
    async def analyze_stock_stream_with_prompt(
        self,
        prompt: str,
        model: str = "deepseek"
    ) -> AsyncGenerator[str, None]:
        """使用自定义提示词进行流式股票分析"""
        try:
            logger.info(f"使用自定义提示词进行流式分析 - 模型: {model}")
            
            # 根据模型选择服务
            service_type = self._get_model_service(model)
            
            if service_type == "deepseek":
                async for chunk in self.deepseek_service.analyze_with_prompt_stream(prompt):
                    yield chunk
            elif service_type == "qwen":
                # 使用Qwen模型进行流式分析
                from app.ai.qwen_service import qwen_service
                async for chunk in qwen_service.stream_analysis(prompt):
                    yield chunk
            else:
                logger.warning(f"模型 {model} 暂不支持自定义提示词流式分析，使用DeepSeek")
                async for chunk in self.deepseek_service.analyze_with_prompt_stream(prompt):
                    yield chunk
                    
        except Exception as e:
            logger.error(f"自定义提示词流式分析失败: {e}")
            yield f"流式分析失败: {str(e)}"
    
    
    async def _analyze_with_other_model(
        self,
        stock_code: str,
        stock_data: Optional[Dict[str, Any]] = None,
        stock_name: Optional[str] = None,
        analysis_type: str = "comprehensive",
        model: str = "qwen"
    ) -> Dict[str, Any]:
        """使用其他模型进行分析（如qwen）"""
        logger.info(f"使用{model}模型进行分析")
        
        try:
            if model == "qwen":
                # 使用Qwen模型
                from app.ai.qwen_service import qwen_service
                
                result = await qwen_service.analyze_stock(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    financial_data=stock_data,
                    analysis_type=analysis_type
                )
                return result
            else:
                # 其他模型的处理
                return {
                    "stock_code": stock_code,
                    "stock_name": stock_name or stock_code,
                    "analysis_type": analysis_type,
                    "model": model,
                    "result": f"基于{model}模型的分析结果（待实现）",
                    "summary": f"使用{model}模型对{stock_code}进行分析",
                    "recommendation": "建议使用Deepseek模型获得更详细的分析",
                    "confidence": 0.5,
                    "risk_level": "中等",
                    "timestamp": datetime.now().isoformat(),
                    "data_available": stock_data is not None
                }
                
        except Exception as e:
            logger.error(f"{model}模型分析失败: {e}")
            return {
                "stock_code": stock_code,
                "stock_name": stock_name or stock_code,
                "analysis_type": analysis_type,
                "model": model,
                "result": f"{model}模型分析失败",
                "summary": f"{model}模型分析失败: {str(e)}",
                "recommendation": "请重试或使用其他模型",
                "confidence": 0.0,
                "risk_level": "未知",
                "timestamp": datetime.now().isoformat(),
                "data_available": stock_data is not None,
                "error": str(e)
            }
    
    async def _analyze_stream_with_other_model(
        self,
        stock_code: str,
        stock_data: Optional[Dict[str, Any]] = None,
        stock_name: Optional[str] = None,
        analysis_type: str = "comprehensive",
        model: str = "qwen"
    ) -> AsyncGenerator[str, None]:
        """使用其他模型进行流式分析"""
        logger.info(f"使用{model}模型进行流式分析")
        
        # 使用真实的AI模型进行流式分析
        try:
            if model == "qwen":
                # 使用Qwen模型
                from app.ai.qwen_service import qwen_service
                
                # 使用统一的提示词管理器
                from app.ai.prompts import prompt_manager
                prompt = prompt_manager.generate_stock_analysis_prompt(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    analysis_type=analysis_type
                )
                
                async for chunk in qwen_service.stream_analysis(prompt):
                    yield chunk
            else:
                # 默认使用DeepSeek
                yield f"# {model}模型分析报告\n\n"
                yield f"## 股票信息\n- 股票代码: {stock_code}\n- 股票名称: {stock_name or stock_code}\n\n"
                yield "## 分析结果\n"
                yield f"当前{model}模型暂不可用，建议使用Deepseek模型获得详细分析结果。\n"
                
        except Exception as e:
            logger.error(f"AI模型分析失败: {e}")
            yield f"AI分析失败: {str(e)}\n"
    
    def get_available_models(self) -> list:
        """获取可用模型"""
        return ["deepseek", "qwen"]
    
    def set_model(self, model: str):
        """设置模型"""
        if model in self.get_available_models():
            self.selected_model = model
            logger.info(f"AI模型切换为: {model}")
        else:
            logger.warning(f"不支持的模型: {model}")
    
    def reload_config(self):
        """重新加载配置"""
        try:
            ai_config = self.config_manager.get_ai_config()
            old_model = self.selected_model
            self.selected_model = ai_config.get('selected_model', 'deepseek')
            
            # 重新加载DeepSeek服务配置
            if hasattr(self, 'deepseek_service'):
                self.deepseek_service.reload_config()
                logger.info("DeepSeek服务配置已重新加载")
            
            # 重新加载QWEN服务配置
            if hasattr(self, 'qwen_service'):
                self.qwen_service.reload_config()
                logger.info("QWEN服务配置已重新加载")
            
            logger.info(f"AI服务配置已重载，模型从 {old_model} 切换到 {self.selected_model}")
        except Exception as e:
            logger.error(f"AI服务配置重载失败: {e}")
            raise
    
    def _get_model_service(self, model: str):
        """根据模型名称获取对应的服务"""
        # 处理模型名称映射
        if model in ['qwen', 'qwen3', 'qwen-3']:
            return 'qwen'
        elif model in ['deepseek', 'deepseek-chat']:
            return 'deepseek'
        else:
            logger.warning(f"未知的模型名称: {model}，默认使用deepseek")
            return 'deepseek'
    
    def get_model_config(self) -> Dict[str, Any]:
        """获取模型配置"""
        try:
            ai_config = self.config_manager.get_ai_config()
            return {
                "selected_model": self.selected_model,
                "available_models": self.get_available_models(),
                "deepseek_config": {
                    "api_url": ai_config.get('DEEPSEEK_API_URL'),
                    "model": ai_config.get('DEEPSEEK_MODEL'),
                    "api_key": ai_config.get('DEEPSEEK_API_KEY', '')[:10] + "..." if ai_config.get('DEEPSEEK_API_KEY') else None
                },
                "qwen_config": {
                    "api_url": ai_config.get('QWEN_API_URL'),
                    "model": ai_config.get('QWEN_MODEL'),
                    "api_key": ai_config.get('QWEN_API_KEY', '')[:10] + "..." if ai_config.get('QWEN_API_KEY') else None
                }
            }
        except Exception as e:
            logger.error(f"获取模型配置失败: {e}")
            return {
                "selected_model": self.selected_model,
                "available_models": self.get_available_models(),
                "error": str(e)
            }
    
    def test_models(self) -> Dict[str, Any]:
        """测试所有模型连接"""
        results = {}
        
        # 测试Deepseek
        try:
            deepseek_result = self.deepseek_service.test_connection()
            results["deepseek"] = deepseek_result
        except Exception as e:
            results["deepseek"] = {
                "success": False,
                "message": f"测试失败: {str(e)}"
            }
        
        # 测试QWEN模型
        try:
            from app.ai.qwen_service import qwen_service
            qwen_result = qwen_service.test_connection()
            results["qwen"] = qwen_result
        except Exception as e:
            results["qwen"] = {
                "success": False,
                "message": f"测试失败: {str(e)}"
            }
        
        return results

# 全局AI服务实例
ai_service = AIService()

def get_ai_service():
    """获取AI服务实例"""
    return ai_service