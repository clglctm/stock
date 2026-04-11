"""
AI管理器
管理AI服务的统一入口

重构说明：
- 使用统一AI服务接口
- 保持原有接口不变，确保向后兼容
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from app.ai.unified_ai_service import unified_ai_service
from app.ai.enums import AnalysisType, AIModel
from app.ai.result_processor import result_processor

logger = logging.getLogger(__name__)

class AIManager:
    """AI管理器 - 使用统一AI服务"""
    
    def __init__(self):
        self.unified_ai_service = unified_ai_service
        self.result_processor = result_processor
        logger.info("AI管理器初始化完成")
    
    def get_ai_service(self):
        """获取AI服务实例 - 保持向后兼容"""
        return self.unified_ai_service
    
    def get_result_processor(self):
        """获取结果处理器实例"""
        return self.result_processor
    
    async def analyze_stock(self, stock_data: Dict[str, Any]) -> Dict[str, Any]:
        """股票分析 - 保持向后兼容"""
        return await self.unified_ai_service.analyze(
            analysis_type=AnalysisType.STOCK_COMPREHENSIVE,
            target_data=stock_data,
            model=AIModel.DEEPSEEK
        )
    
    async def analyze_stock_with_processing(
        self, 
        stock_code: str, 
        stock_data: Optional[Dict[str, Any]] = None,
        stock_name: Optional[str] = None,
        analysis_type: str = "comprehensive",
        model: str = "deepseek"
    ) -> Dict[str, Any]:
        """带结果处理的股票分析 - 使用统一接口"""
        try:
            # 转换分析类型
            analysis_type_enum = self._convert_analysis_type(analysis_type)
            model_enum = self._convert_model(model)
            
            # 使用统一AI服务
            ai_result = await self.unified_ai_service.analyze(
                analysis_type=analysis_type_enum,
                target_data={
                    'stock_code': stock_code,
                    'stock_data': stock_data,
                    'stock_name': stock_name
                },
                model=model_enum
            )
            
            # 处理分析结果
            processed_result = self.result_processor.process_analysis_result(ai_result, stock_data)
            
            logger.info(f"AI分析完成: {stock_code}")
            return processed_result
            
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            # 返回错误结果
            error_result = {
                "stock_code": stock_code,
                "stock_name": stock_name or stock_code,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            return self.result_processor.process_analysis_result(error_result, stock_data)
    
    def _convert_analysis_type(self, analysis_type: str) -> AnalysisType:
        """转换分析类型字符串为枚举"""
        type_mapping = {
            "comprehensive": AnalysisType.STOCK_COMPREHENSIVE,
            "technical": AnalysisType.STOCK_TECHNICAL,
            "fundamental": AnalysisType.STOCK_FUNDAMENTAL,
            "macd": AnalysisType.MACD_ANALYSIS,
            "sentiment": AnalysisType.MARKET_SENTIMENT
        }
        return type_mapping.get(analysis_type, AnalysisType.STOCK_COMPREHENSIVE)
    
    def _convert_model(self, model: str) -> AIModel:
        """转换模型字符串为枚举"""
        model_mapping = {
            "deepseek": AIModel.DEEPSEEK,
            "qwen": AIModel.QWEN
        }
        return model_mapping.get(model, AIModel.DEEPSEEK)
    
    def get_available_models(self) -> list:
        """获取可用模型"""
        return self.unified_ai_service.get_available_models()
    
    def set_model(self, model: str):
        """设置模型 - 保持向后兼容"""
        # 统一服务不需要设置模型，每次调用时指定
        logger.info(f"模型设置请求: {model} (统一服务模式下忽略)")
    
    def reload_config(self):
        """重新加载AI配置"""
        try:
            # 统一服务会自动重新加载配置
            logger.info("AI管理器配置重载完成")
        except Exception as e:
            logger.error(f"AI管理器配置重载失败: {e}")
            raise
    
    def get_model_config(self) -> Dict[str, Any]:
        """获取模型配置"""
        return {
            "available_models": self.get_available_models(),
            "available_analysis_types": self.unified_ai_service.get_available_analysis_types(),
            "service_type": "unified"
        }


# 全局AI管理器实例
ai_manager = AIManager()