"""
统一AI分析服务
==============

提供统一的AI分析接口，支持：
1. 多种分析类型（股票、MACD、技术指标等）
2. 多种AI模型（DeepSeek、QWEN等）
3. 流式和非流式输出
4. 统一的错误处理

作者: 股票分析大师团队
版本: v1.0
创建时间: 2025-01-25
"""

import logging
from typing import Dict, Any, Optional, AsyncGenerator, Union, List
from datetime import datetime
from sqlalchemy.orm import Session
from enum import Enum

from app.core.config_manager import ConfigManager

logger = logging.getLogger(__name__)


class AnalysisType(Enum):
    """分析类型枚举"""
    STOCK_COMPREHENSIVE = "comprehensive"
    STOCK_TECHNICAL = "technical"
    STOCK_FUNDAMENTAL = "fundamental"
    MACD_ANALYSIS = "macd"
    MARKET_SENTIMENT = "sentiment"


class AIModel(Enum):
    """AI模型枚举"""
    DEEPSEEK = "deepseek"
    QWEN = "qwen"


class UnifiedAIService:
    """统一AI分析服务"""

    def __init__(self):
        self.config_manager = ConfigManager()
        self.services = {}  # 使用延迟导入
        self.logger = logging.getLogger(__name__)
        self.logger.info("统一AI分析服务初始化完成")

    def _get_services(self):
        """延迟获取服务实例，避免循环导入"""
        if not self.services:
            from app.ai.deepseek_service import deepseek_service
            from app.ai.qwen_service import qwen_service
            self.services = {
                AIModel.DEEPSEEK: deepseek_service,
                AIModel.QWEN: qwen_service
            }
        return self.services
    
    async def analyze(
        self,
        analysis_type: AnalysisType,
        target_data: Dict[str, Any],
        model: AIModel = AIModel.DEEPSEEK,
        stream: bool = False,
        db: Optional[Session] = None
    ) -> Union[Dict[str, Any], AsyncGenerator[str, None]]:
        """
        统一分析接口
        
        Args:
            analysis_type: 分析类型
            target_data: 目标数据
            model: AI模型
            stream: 是否流式输出
            db: 数据库会话
            
        Returns:
            分析结果或流式生成器
        """
        try:
            services = self._get_services()
            service = services[model]
            
            if analysis_type == AnalysisType.STOCK_COMPREHENSIVE:
                return await self._analyze_stock_comprehensive(
                    service, target_data, stream, db
                )
            elif analysis_type == AnalysisType.STOCK_TECHNICAL:
                return await self._analyze_stock_technical(
                    service, target_data, stream, db
                )
            elif analysis_type == AnalysisType.STOCK_FUNDAMENTAL:
                return await self._analyze_stock_fundamental(
                    service, target_data, stream, db
                )
            elif analysis_type == AnalysisType.MACD_ANALYSIS:
                return await self._analyze_macd(
                    service, target_data, stream, db
                )
            elif analysis_type == AnalysisType.MARKET_SENTIMENT:
                return await self._analyze_market_sentiment(
                    service, target_data, stream, db
                )
            else:
                raise ValueError(f"不支持的分析类型: {analysis_type}")
            
        except Exception as e:
            self.logger.error(f"AI分析失败: {e}")
            if stream:
                async def error_stream():
                    yield f"分析失败: {str(e)}"
                return error_stream()
            else:
                return {
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
    
    async def _analyze_stock_comprehensive(
        self, service, target_data: Dict[str, Any], 
        stream: bool, db: Optional[Session]
    ):
        """综合分析"""
        if stream:
            return service.analyze_stock_stream(
                stock_code=target_data.get('stock_code'),
                stock_data=target_data.get('stock_data'),
                stock_name=target_data.get('stock_name'),
                analysis_type="comprehensive"
            )
        else:
            return await service.analyze_stock(
                stock_code=target_data.get('stock_code'),
                stock_data=target_data.get('stock_data'),
                stock_name=target_data.get('stock_name'),
                analysis_type="comprehensive",
                db=db
            )
    
    async def _analyze_stock_technical(
        self, service, target_data: Dict[str, Any], 
        stream: bool, db: Optional[Session]
    ):
        """技术分析"""
        if stream:
            return service.analyze_stock_stream(
                stock_code=target_data.get('stock_code'),
                stock_data=target_data.get('stock_data'),
                stock_name=target_data.get('stock_name'),
                analysis_type="technical"
            )
        else:
            return await service.analyze_stock(
                stock_code=target_data.get('stock_code'),
                stock_data=target_data.get('stock_data'),
                stock_name=target_data.get('stock_name'),
                analysis_type="technical",
                db=db
            )
    
    async def _analyze_stock_fundamental(
        self, service, target_data: Dict[str, Any], 
        stream: bool, db: Optional[Session]
    ):
        """基本面分析"""
        if stream:
            return service.analyze_stock_stream(
                stock_code=target_data.get('stock_code'),
                stock_data=target_data.get('stock_data'),
                stock_name=target_data.get('stock_name'),
                analysis_type="fundamental"
            )
        else:
            return await service.analyze_stock(
                stock_code=target_data.get('stock_code'),
                stock_data=target_data.get('stock_data'),
                stock_name=target_data.get('stock_name'),
                analysis_type="fundamental",
                db=db
            )
    
    async def _analyze_macd(
        self, service, target_data: Dict[str, Any], 
        stream: bool, db: Optional[Session]
    ):
        """MACD分析"""
        # MACD特定分析逻辑
        try:
            if hasattr(service, 'analyze_macd'):
                if stream:
                    return service.analyze_macd_stream(
                        macd_data=target_data.get('macd_data'),
                        stock_code=target_data.get('stock_code'),
                        stock_name=target_data.get('stock_name')
                    )
                else:
                    return await service.analyze_macd(
                        macd_data=target_data.get('macd_data'),
                        stock_code=target_data.get('stock_code'),
                        stock_name=target_data.get('stock_name'),
                        db=db
                    )
            else:
                # 回退到通用分析
                return await self._analyze_stock_technical(service, target_data, stream, db)
        except Exception as e:
            self.logger.error(f"MACD分析失败: {e}")
            if stream:
                async def error_stream():
                    yield f"MACD分析失败: {str(e)}"
                return error_stream()
            else:
                return {"error": str(e), "timestamp": datetime.now().isoformat()}
    
    async def _analyze_market_sentiment(
        self, service, target_data: Dict[str, Any], 
        stream: bool, db: Optional[Session]
    ):
        """市场情绪分析"""
        try:
            if hasattr(service, 'analyze_market_sentiment'):
                if stream:
                    return service.analyze_market_sentiment_stream(
                        market_data=target_data.get('market_data'),
                        analysis_type="sentiment"
                    )
                else:
                    return await service.analyze_market_sentiment(
                        market_data=target_data.get('market_data'),
                        analysis_type="sentiment",
                        db=db
                    )
            else:
                # 回退到综合分析
                return await self._analyze_stock_comprehensive(service, target_data, stream, db)
        except Exception as e:
            self.logger.error(f"市场情绪分析失败: {e}")
            if stream:
                async def error_stream():
                    yield f"市场情绪分析失败: {str(e)}"
                return error_stream()
            else:
                return {"error": str(e), "timestamp": datetime.now().isoformat()}
    
    def get_available_models(self) -> List[str]:
        """获取可用模型列表"""
        return [model.value for model in AIModel]
    
    def get_available_analysis_types(self) -> List[str]:
        """获取可用分析类型列表"""
        return [analysis_type.value for analysis_type in AnalysisType]


# 全局实例
unified_ai_service = UnifiedAIService()
